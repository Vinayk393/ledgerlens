import asyncio
import uuid
from datetime import date

from fastapi import APIRouter, FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, tuple_
from sqlalchemy.exc import SQLAlchemyError

from ledgerlens.agent.input_scope import validate_question_scope
from ledgerlens.agent.runtime import Agent, Settings
from ledgerlens.api.schemas import (
    ApiErrorDetail,
    ApiErrorResponse,
    ComplaintCursorQuery,
    ComplaintItem,
    ComplaintPageResponse,
    HealthV1Response,
    QuestionV1,
    decode_cursor,
    encode_cursor,
)
from ledgerlens.ingestion.fetch import ROOT
from ledgerlens.repository.db import engine
from ledgerlens.repository.models import Complaint as C
from ledgerlens.tools.schemas import (
    AggregateArgs,
    CompareArgs,
    Filters,
    GetArgs,
    ListArgs,
    SearchArgs,
)
from ledgerlens.tools.service import Tools

app = FastAPI(title="LedgerLens", version="1.0.0")


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


def _error_payload(
    *,
    code: str,
    err_type: str,
    message: str,
    request: Request,
    detail: object = None,
    details: object = None,
) -> dict:
    request_id = getattr(getattr(request, "state", None), "request_id", None)
    body = ApiErrorResponse(
        detail=detail if detail is not None else message,
        error=ApiErrorDetail(
            code=code,
            type=err_type,
            message=message,
            request_id=request_id,
            details=details,
        ),
    )
    return body.model_dump(mode="json")


@app.exception_handler(SQLAlchemyError)
async def database_unavailable(request: Request, exc: SQLAlchemyError):
    # Do not expose driver strings, SQL parameters or connection details.
    msg = "The local research database is unavailable. Start PostgreSQL and confirm the frozen snapshot is imported."
    return JSONResponse(
        status_code=503,
        content=_error_payload(
            code="database_unavailable",
            err_type="database_unavailable",
            message=msg,
            request=request,
            detail=msg,
        ),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"loc": list(err.get("loc", ())), "msg": err.get("msg"), "type": err.get("type")}
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=_error_payload(
            code="validation_error",
            err_type="RequestValidationError",
            message="Request validation failed.",
            request=request,
            detail=errors,
            details=errors,
        ),
    )


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    code_map = {
        400: "bad_request",
        404: "not_found",
        409: "conflict",
        422: "unprocessable_entity",
        499: "client_closed_request",
        503: "service_unavailable",
    }
    msg = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(
            code=code_map.get(exc.status_code, f"http_{exc.status_code}"),
            err_type="http_error",
            message=msg,
            request=request,
            detail=exc.detail,
        ),
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=_error_payload(
            code="internal_error",
            err_type="internal_error",
            message="Internal server error.",
            request=request,
            detail="Internal server error.",
        ),
    )


def invoke(name, args):
    try:
        return Tools(engine()).dispatch(name, args.model_dump(mode="json"))
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.post("/tools/aggregate_complaints")
def aggregate(args: AggregateArgs):
    return invoke("aggregate_complaints", args)


@app.post("/tools/compare_periods")
def compare(args: CompareArgs):
    return invoke("compare_periods", args)


@app.post("/tools/search_narratives")
def search(args: SearchArgs):
    return invoke("search_narratives", args)


@app.post("/tools/get_complaint")
def get(args: GetArgs):
    return invoke("get_complaint", args)


@app.post("/tools/list_complaints")
def list_records(args: ListArgs):
    return invoke("list_complaints", args)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    model: str = "qwen3:4b"

    @field_validator("question")
    @classmethod
    def supported_scope(cls, value):
        return validate_question_scope(value)


async def _run_investigate(question: str, model: str, request: Request):
    try:
        settings = Settings(model=model)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    task = asyncio.create_task(Agent(Tools(engine()), settings).run(question))
    try:
        while not task.done():
            if await request.is_disconnected():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                raise HTTPException(
                    499, "Client disconnected; run cancellation checkpointed"
                )
            await asyncio.sleep(0.2)
        try:
            return await task
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
    finally:
        if not task.done():
            task.cancel()


@app.post("/investigate")
async def investigate(args: Question, request: Request):
    return await _run_investigate(args.question, args.model, request)


# ---------------------------------------------------------------------------
# Versioned /v1/ API with cursor pagination & strict Pydantic v2 contracts
# ---------------------------------------------------------------------------

v1 = APIRouter(prefix="/v1", tags=["v1"])


@v1.get("/health", response_model=HealthV1Response)
def health_v1():
    tools = Tools(engine())
    return HealthV1Response(status="ok", snapshot_id=tools.snapshot_id)


def _query_complaints_page(query: ComplaintCursorQuery) -> ComplaintPageResponse:
    tools = Tools(engine())
    clauses = tools.where(query.filters)
    if query.cursor is not None:
        try:
            cursor_date, cursor_id = decode_cursor(query.cursor)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        clauses.append(
            tuple_(C.date_received, C.complaint_id) > (cursor_date, cursor_id)
        )
    stmt = (
        select(
            C.snapshot_id,
            C.complaint_id,
            C.date_received,
            C.product,
            C.sub_product,
            C.issue,
            C.sub_issue,
            C.company,
            C.state,
            C.company_response,
            C.timely,
            C.submitted_via,
        )
        .where(*clauses)
        .order_by(C.date_received.asc(), C.complaint_id.asc())
        .limit(query.limit + 1)
    )
    with engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()

    has_more = len(rows) > query.limit
    page_rows = rows[: query.limit]
    items = [ComplaintItem(**dict(r)) for r in page_rows]
    next_cursor = (
        encode_cursor(items[-1].date_received, items[-1].complaint_id)
        if has_more and items
        else None
    )
    return ComplaintPageResponse(
        snapshot_id=tools.snapshot_id,
        items=items,
        limit=query.limit,
        has_more=has_more,
        next_cursor=next_cursor,
    )


@v1.post("/complaints/query", response_model=ComplaintPageResponse)
def query_complaints_v1(query: ComplaintCursorQuery):
    return _query_complaints_page(query)


@v1.get("/complaints", response_model=ComplaintPageResponse)
def list_complaints_v1(
    start: date = Query(default=date(2024, 1, 1)),
    end: date = Query(default=date(2026, 1, 1)),
    state: str | None = Query(default=None, min_length=2, max_length=80),
    company: str | None = Query(default=None, min_length=1, max_length=300),
    issue: str | None = Query(default=None, min_length=1, max_length=300),
    cursor: str | None = Query(default=None, max_length=256),
    limit: int = Query(default=25, ge=1, le=100),
):
    try:
        filters = Filters(
            start=start, end=end, state=state, company=company, issue=issue
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _query_complaints_page(
        ComplaintCursorQuery(filters=filters, cursor=cursor, limit=limit)
    )


@v1.get("/complaints/{complaint_id}", response_model=ComplaintItem)
def get_complaint_v1(
    complaint_id: str = Path(pattern=r"^\d{1,12}$"),
):
    tools = Tools(engine())
    with engine().connect() as conn:
        row = (
            conn.execute(
                select(
                    C.snapshot_id,
                    C.complaint_id,
                    C.date_received,
                    C.product,
                    C.sub_product,
                    C.issue,
                    C.sub_issue,
                    C.company,
                    C.state,
                    C.company_response,
                    C.timely,
                    C.submitted_via,
                ).where(C.snapshot_id == tools.snapshot_id, C.complaint_id == complaint_id)
            )
            .mappings()
            .first()
        )
    if row is None:
        raise HTTPException(404, f"Complaint {complaint_id} not found in snapshot.")
    return ComplaintItem(**dict(row))


@v1.post("/tools/aggregate_complaints")
def aggregate_v1(args: AggregateArgs):
    return invoke("aggregate_complaints", args)


@v1.post("/tools/compare_periods")
def compare_v1(args: CompareArgs):
    return invoke("compare_periods", args)


@v1.post("/tools/search_narratives")
def search_v1(args: SearchArgs):
    return invoke("search_narratives", args)


@v1.post("/tools/get_complaint")
def get_v1(args: GetArgs):
    return invoke("get_complaint", args)


@v1.post("/tools/list_complaints")
def list_records_v1(args: ListArgs):
    return invoke("list_complaints", args)


@v1.post("/investigate")
async def investigate_v1(args: QuestionV1, request: Request):
    return await _run_investigate(args.question, args.model, request)


app.include_router(v1)


# Same-origin local question workspace. Static Vercel output has no API routes.
app.mount(
    "/",
    StaticFiles(directory=ROOT / "frontend/out", html=True, check_dir=False),
    name="workspace",
)
