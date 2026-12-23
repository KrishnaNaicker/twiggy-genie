"""Run the sample requests through the real Genie, on this machine, and score them.

    uv run python -m evals                          all 40 requests with Sonnet
    uv run python -m evals --intents 1,5,34         only these
    uv run python -m evals --hard                   the 14 harder requests instead
    uv run python -m evals --model haiku            another model
    uv run python -m evals --repeat 3               every request three times
    uv run python -m evals --rescore <folder>       score a saved run again, for free

It needs Docker for the database and ANTHROPIC_API_KEY in .env. It costs real money, so it stops
before --max-usd is exceeded.
"""

import argparse
import asyncio
import logging
import resource
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from app.agent.model import PRICES, Model
from evals.chat import ACCOUNT_REFUSED, have_chat
from evals.dataset import Dataset, RequestId
from evals.evidence import Attempt
from evals.report import Run, read_run, score_run, write_files
from evals.server import EFFORT, MODELS, open_server
from evals.user import load_lines

RESULTS = Path(__file__).with_name("results")
NOISY_LOGGERS = ("uvicorn.access", "httpx", "httpx2", "mcp", "app")
NOT_STARTED = "The cost limit was reached before this chat."


def parse_arguments(arguments: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m evals", description=__doc__.split("\n")[0])
    parser.add_argument("--intents", type=read_ids, metavar="IDS")
    parser.add_argument("--hard", action="store_true")
    parser.add_argument("--model", choices=sorted(MODELS), default="sonnet")
    parser.add_argument("--max-usd", type=positive, default=1.5, help="stop before this (1.50)")
    parser.add_argument("--repeat", type=int, choices=range(1, 11), default=1, metavar="1-10")
    parser.add_argument("--rescore", type=Path, metavar="FOLDER")
    chosen = parser.parse_args(arguments)
    if chosen.intents is None:
        chosen.intents = list(Dataset().hard if chosen.hard else Dataset().intents)
    return chosen


def read_ids(text: str) -> list[RequestId]:
    """Read "1,5,34" or "h1,h5". The two sets are scored differently, so they don't mix."""
    data = Dataset()
    names = {part.strip() for part in text.split(",")}
    for known in (data.intents, data.hard):
        chosen: list[RequestId] = [request_id for request_id in known if str(request_id) in names]
        if len(chosen) == len(names):
            return chosen
    raise argparse.ArgumentTypeError("give numbers such as 1,5,34, or h1,h5 from the hard set")


def positive(text: str) -> float:
    try:
        amount = float(text)
    except ValueError:
        amount = 0
    if not 0 < amount < float("inf"):
        raise argparse.ArgumentTypeError("give an amount above 0, such as 1.50")
    return amount


async def play(
    run: Run, folder: Path, *, model: str, stand_in: Model | None = None, data: Dataset
) -> None:
    """Have every chat, one at a time so that none slows another down. Save after each."""
    lines = load_lines()
    spent = 0.0
    async with open_server(model=model, max_usd=run.max_usd, stand_in=stand_in) as server:
        for name in NOISY_LOGGERS:
            logging.getLogger(name).setLevel(logging.WARNING)
        for number in range(1, run.rounds + 1):
            for intent_id in run.intents:
                if server.recorder.account_refused:
                    skipped = Attempt(intent_id=intent_id, round=number, not_run=ACCOUNT_REFUSED)
                    run.attempts.append(skipped)
                    continue
                if spent + server.most_a_call_costs > run.max_usd:
                    skipped = Attempt(intent_id=intent_id, round=number, not_run=NOT_STARTED)
                    run.attempts.append(skipped)
                    continue
                attempt = await have_chat(server, data.request(intent_id), lines)
                attempt.round = number
                spent += attempt.usd
                run.attempts.append(attempt)
                write_files(folder, run, data)
                print(describe_progress(run, attempt, spent, data), flush=True)
    write_files(folder, run, data)


def describe_progress(run: Run, attempt: Attempt, spent: float, data: Dataset) -> str:
    text = data.request(attempt.intent_id).text[:40]
    if attempt.not_run:
        result = "stopped"
    else:
        [latest] = score_run(run.model_copy(update={"attempts": [attempt]}), data, {})
        result = "pass" if latest.strict else f"FAIL: {'; '.join(latest.problems)}"
    return f"{attempt.intent_id:>2} {text:<40} {attempt.seconds:5.1f} s  ${spent:.3f}  {result}"


def git(*arguments: str) -> str:
    return subprocess.run(  # noqa: S603 - fixed commands, with nothing from outside
        ["git", *arguments],  # noqa: S607
        cwd=RESULTS.parent,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def main() -> None:
    chosen = parse_arguments()
    data = Dataset()
    if chosen.rescore:
        write_files(chosen.rescore, read_run(chosen.rescore), data)
        print((chosen.rescore / "summary.md").read_text(encoding="utf-8"))
        return
    run = Run(
        model=MODELS[chosen.model],
        effort=EFFORT,
        started_at=datetime.now(UTC),
        commit=git("rev-parse", "--short", "HEAD"),
        uncommitted_changes=bool(git("status", "--porcelain", "--untracked-files=no")),
        max_usd=chosen.max_usd,
        rounds=chosen.repeat,
        intents=chosen.intents,
        prices_per_million=PRICES[MODELS[chosen.model]]._asdict(),
    )
    kind = f"{chosen.model}-hard" if run.is_hard else chosen.model
    folder = RESULTS / f"{run.started_at:%Y-%m-%d-%H%M}-{kind}-{run.commit}"
    asyncio.run(play(run, folder, model=chosen.model, data=data))
    print()
    print((folder / "summary.md").read_text(encoding="utf-8"))
    most_memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    print(f"Saved in {folder}. The run used at most {most_memory} MB of memory.")


if __name__ == "__main__":
    main()
