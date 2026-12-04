import asyncio

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import SQLAlchemyError

from ledgerlens.agent.input_scope import validate_question_scope
from ledgerlens.agent.runtime import Agent, Settings
from ledgerlens.ingestion.fetch import ROOT
from ledgerlens.repository.db import engine
from ledgerlens.tools.schemas import (
    AggregateArgs,
    CompareArgs,
    GetArgs,
    ListArgs,
    SearchArgs,
)
from ledgerlens.tools.service import Tools

app = FastAPI(title="LedgerLens", version="0.1.0")


@app.exception_handler(SQLAlchemyError)
async def database_unavailable(request: Request, exc: SQLAlchemyError):
    # Do not expose driver strings, SQL parameters or connection details.
    return JSONResponse(
        status_code=503,
        content={
            "detail": "The local research database is unavailable. Start PostgreSQL and confirm the frozen snapshot is imported.",
            "error": {"type": "database_unavailable"},
        },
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


@app.post("/investigate")
async def investigate(args: Question, request: Request):
    try:
        settings = Settings(model=args.model)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    task = asyncio.create_task(Agent(Tools(engine()), settings).run(args.question))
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


# Same-origin local question workspace. Static Vercel output has no API routes.
app.mount(
    "/",
    StaticFiles(directory=ROOT / "frontend/out", html=True, check_dir=False),
    name="workspace",
)
