import argparse
import asyncio
import json

from ledgerlens.agent.input_scope import validate_question_scope
from ledgerlens.agent.runtime import Agent, Settings
from ledgerlens.repository.db import engine
from ledgerlens.tools.service import Tools

p = argparse.ArgumentParser()
p.add_argument("question")
p.add_argument("--model", choices=["qwen3:4b", "qwen3:8b"], default="qwen3:4b")
args = p.parse_args()
try:
    validate_question_scope(args.question)
except ValueError as exc:
    p.error(str(exc))
r = asyncio.run(Agent(Tools(engine()), Settings(model=args.model)).run(args.question))
print(
    json.dumps(
        {
            k: r.get(k)
            for k in [
                "id",
                "status",
                "final",
                "error",
                "elapsed_ms",
                "token_usage",
                "memory",
            ]
        },
        indent=2,
        allow_nan=False,
    )
)
