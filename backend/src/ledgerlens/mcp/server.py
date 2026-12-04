"""Official SDK v1 thin stdio adapter. Diagnostic output belongs on stderr."""

from mcp.server.fastmcp import FastMCP

from ledgerlens.repository.db import engine
from ledgerlens.tools.schemas import (
    AggregateArgs,
    CompareArgs,
    GetArgs,
    ListArgs,
    SearchArgs,
)
from ledgerlens.tools.service import Tools

mcp = FastMCP("LedgerLens")


def dispatch(name, args):
    return Tools(engine()).dispatch(name, args)


@mcp.tool()
def aggregate_complaints(args: AggregateArgs):
    return dispatch("aggregate_complaints", args.model_dump(mode="json"))


@mcp.tool()
def compare_periods(args: CompareArgs):
    return dispatch("compare_periods", args.model_dump(mode="json"))


@mcp.tool()
def search_narratives(args: SearchArgs):
    return dispatch("search_narratives", args.model_dump(mode="json"))


@mcp.tool()
def get_complaint(args: GetArgs):
    return dispatch("get_complaint", args.model_dump(mode="json"))


@mcp.tool()
def list_complaints(args: ListArgs):
    return dispatch("list_complaints", args.model_dump(mode="json"))


if __name__ == "__main__":
    mcp.run(transport="stdio")
