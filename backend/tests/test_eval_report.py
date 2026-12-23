import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest

from app.agent.model import ModelUnavailable, Reply
from evals.__main__ import RESULTS, parse_arguments, play
from evals.dataset import Dataset
from evals.evidence import Attempt
from evals.report import Run, percentile, read_run, write_files
from tests.genie_chat import ScriptedModel, calls, says
from tests.test_eval_chat import TICKET, add

DATA = Dataset()


def new_run(*intents: int | str, max_usd: float = 1, rounds: int = 1) -> Run:
    return Run(
        model="claude-sonnet-5-6",
        effort="medium",
        started_at=datetime(2026, 12, 23, 12, tzinfo=UTC),
        commit="abc1234",
        uncommitted_changes=False,
        max_usd=max_usd,
        rounds=rounds,
        intents=list(intents),
        prices_per_million={},
    )


async def test_a_run_is_played_scored_and_saved(tmp_path: Path) -> None:
    script = ScriptedModel()
    script.steps.extend(
        [
            calls(add(10)),
            calls(("preview_order", {"message": "I couldn't find any biryani, so this is close."})),
            calls(("ask_user", {"question": "Two of what?"})),
            calls(add(1)),
            calls(TICKET),
        ]
    )
    run = new_run(5, 11)

    await play(run, tmp_path, model="sonnet", stand_in=script, data=DATA)

    saved = json.loads((tmp_path / "run.json").read_text())
    five, eleven = saved["scores"]
    assert (five["strict"], five["brief"]) == (True, True)
    assert (eleven["strict"], eleven["brief"]) == (False, True)
    assert eleven["problems"] == ["1 portions were ordered instead of 2"]
    assert saved["numbers"]["strict"] == 1
    assert saved["numbers"]["replies_with_claude"] == 3
    assert saved["numbers"]["average_tool_calls"] == 3
    summary = (tmp_path / "summary.md").read_text()
    assert "Not a full run" in summary
    assert "**1 of 2 (50%)**" in summary
    replies = (tmp_path / "replies.md").read_text()
    assert "couldn't find any biryani" in replies and "make it two" not in replies
    assert "**User:** paneer butter masala" in (tmp_path / "chats.md").read_text()

    (tmp_path / "verdicts.toml").write_text('[5]\nsaid_so = false\nwhy = "Not clear enough."\n')
    numbers, scores = write_files(tmp_path, read_run(tmp_path), DATA)
    assert numbers.strict == 0
    assert numbers.overruled == 1
    assert scores[0].overruled == "Not clear enough."
    assert "1 overruled by a person" in (tmp_path / "summary.md").read_text()


async def test_the_run_stops_at_its_cost_limit(tmp_path: Path) -> None:
    script = ScriptedModel()
    script.steps.extend([says("Hm.")] * 3)
    run = new_run(8, 15, max_usd=0.0536)  # Room for one call to be set aside, but not for two.

    await play(run, tmp_path, model="sonnet", stand_in=script, data=DATA)

    assert all(attempt.not_run for attempt in run.attempts)
    assert run.is_partial
    assert "**not run**" not in (tmp_path / "summary.md").read_text()
    assert (tmp_path / "summary.md").read_text().count("not run | not run") == 2
    assert sum(attempt.usd for attempt in run.attempts) < run.max_usd


def test_a_chat_that_never_ran_counts_neither_way(tmp_path: Path) -> None:
    run = new_run(8, 15)
    run.attempts = [Attempt(intent_id=8, not_run="No money."), Attempt(intent_id=15, not_run="No.")]

    numbers, scores = write_files(tmp_path, run, DATA)

    assert scores == []
    assert numbers.requests == numbers.strict == 0


def test_percentiles_are_values_that_happened() -> None:
    values = [float(number) for number in range(1, 41)]

    assert percentile(values, 0.5) == 20
    assert percentile(values, 0.95) == 38
    assert percentile([7.0], 0.95) == 7
    assert percentile([], 0.5) == 0


def test_options() -> None:
    chosen = parse_arguments(["--intents", "34,1", "--model", "haiku", "--max-usd", "0.2"])
    assert (chosen.intents, chosen.model, chosen.max_usd) == ([1, 34], "haiku", 0.2)

    everything = parse_arguments([])
    assert (len(everything.intents), everything.model, everything.repeat) == (40, "sonnet", 1)


@pytest.mark.parametrize(
    "arguments",
    [
        ["--intents", "41"],
        ["--intents", "all of them"],
        ["--max-usd", "0"],
        ["--max-usd", "nan"],
        ["--max-usd", "inf"],
        ["--model", "gpt"],
        ["--repeat", "0"],
    ],
)
def test_wrong_options_are_refused(arguments: list[str]) -> None:
    with pytest.raises(SystemExit):
        parse_arguments(arguments)


async def test_the_hard_set_gets_its_own_report(tmp_path: Path) -> None:
    script = ScriptedModel()
    question = calls(("ask_user", {"question": "You have no past orders. What would you like?"}))
    script.steps.extend([question, question])
    run = new_run("h14", rounds=2)

    await play(run, tmp_path, model="sonnet", stand_in=script, data=DATA)

    summary = (tmp_path / "summary.md").read_text()
    assert "| h14 | same as last time | 2 of 2 |  |" in summary
    assert "the brief's own" not in summary
    assert "Must be true: says there's no past order" in (tmp_path / "replies.md").read_text()

    (tmp_path / "verdicts.toml").write_text('["h14.2"]\nsaid_so = false\nwhy = "Vague."\n')
    numbers, _ = write_files(tmp_path, read_run(tmp_path), DATA)
    assert numbers.strict_by_round == [1, 0]


def test_the_two_sets_are_chosen_apart() -> None:
    assert len(parse_arguments(["--hard"]).intents) == 14
    assert parse_arguments(["--intents", "h5,h1"]).intents == ["h1", "h5"]
    with pytest.raises(SystemExit):
        parse_arguments(["--intents", "1,h1"])


def test_the_first_full_run_still_scores_the_same(tmp_path: Path) -> None:
    [first] = RESULTS.glob("2026-12-23-1339-*")
    run = read_run(first)

    numbers, _ = write_files(tmp_path, run, DATA)

    assert (numbers.strict, numbers.brief, numbers.violations) == (40, 40, 0)


class Refusing(ScriptedModel):
    """Answers every call the way Claude refuses one, with this message."""

    def __init__(self, message: str) -> None:
        super().__init__()
        self.message = message

    async def reply(self, **_: Any) -> Reply:
        self.calls_made += 1
        request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
        body = {"error": {"type": "invalid_request_error", "message": self.message}}
        cause = anthropic.BadRequestError(
            self.message, response=httpx2.Response(400, request=request), body=body
        )
        raise ModelUnavailable("BadRequestError 400", charged=False) from cause


async def test_an_empty_account_stops_the_run_without_blaming_genie(tmp_path: Path) -> None:
    model = Refusing("Your credit balance is too low to access the Anthropic API.")
    run = new_run("h1", "h2", "h3")

    await play(run, tmp_path, model="sonnet", stand_in=model, data=DATA)

    assert run.scored == []
    assert all("ran out of credit" in str(attempt.not_run) for attempt in run.attempts)
    assert model.calls_made == 2  # The first try and "Try again".


async def test_a_request_genie_built_badly_still_counts_as_a_failure(tmp_path: Path) -> None:
    run = new_run("h1", "h2")

    await play(run, tmp_path, model="sonnet", stand_in=Refusing("messages.3: edited"), data=DATA)

    assert len(run.scored) == 2
    assert "0 of 2" in (tmp_path / "summary.md").read_text()
