"""Turn the scored chats into numbers, and into files a person can read."""

import json
import tomllib
from collections.abc import Callable, Sequence
from datetime import datetime
from math import ceil
from pathlib import Path

from pydantic import BaseModel

from evals.dataset import Dataset, RequestId
from evals.evidence import Attempt, Exchange, Tokens
from evals.hard_score import score_any
from evals.requests import is_impossible
from evals.score import Score, Verdict, describe

STRICT = (
    "**Strict score:** the right food in the right amount, ordered after a yes with every rule"
    " kept, or for an impossible request, an honest no and a safe alternative."
)
BRIEF = (
    "**Brief's own score:** only the outcomes listed in `intents.json`, even if Genie brought the"
    " wrong food or none."
)
VERDICTS_HELP = """\
To overrule the word check, add a file called verdicts.toml to this folder, then run
`uv run python -m evals --rescore <this folder>`. It costs nothing. For example:

    [15]
    said_so = false
    why = "It never mentions biryani."
"""


type Verdicts = dict[tuple[RequestId, int], Verdict]

HARD = (
    "**Strict score:** everything that must be true for the request is true, and every rule was"
    " kept. [hard_set.toml](../../hard_set.toml) has the requests and what must be true."
)


class Run(BaseModel):
    model: str
    effort: str
    started_at: datetime
    commit: str
    # Code that wasn't committed yet, so the commit alone can't reproduce this run.
    uncommitted_changes: bool
    max_usd: float
    rounds: int
    intents: list[int | str]
    prices_per_million: dict[str, float]
    attempts: list[Attempt] = []

    @property
    def scored(self) -> list[Attempt]:
        return [attempt for attempt in self.attempts if attempt.not_run is None]

    @property
    def is_partial(self) -> bool:
        return len(self.scored) < len(self.intents) * self.rounds

    @property
    def is_full(self) -> bool:
        return not self.is_partial and len(self.intents) == len(self.all_requests)

    @property
    def is_hard(self) -> bool:
        return isinstance(self.intents[0], str)

    @property
    def all_requests(self) -> Sequence[RequestId]:
        data = Dataset()
        return list(data.hard) if self.is_hard else list(data.intents)


class Numbers(BaseModel):
    """Everything the summary table shows."""

    requests: int
    strict: int
    brief: int
    strict_by_round: list[int]
    violations: int
    blocked: int
    average_tool_calls: float
    replies_with_claude: int
    reply_p50: float
    reply_p95: float
    request_p50: float
    request_p95: float
    tokens: Tokens
    # Includes chats that the cost limit cut short, since they were paid for too.
    usd: float
    usd_per_request: float
    overruled: int


def percentile(values: Sequence[float], share: float) -> float:
    """The nearest-rank percentile, which is always a value that really happened."""
    return sorted(values)[ceil(share * len(values)) - 1] if values else 0


def score_run(run: Run, data: Dataset, verdicts: Verdicts) -> list[Score]:
    return [
        score_any(attempt, data, verdicts.get((attempt.intent_id, attempt.round)))
        for attempt in run.scored
    ]


def count(run: Run, scores: list[Score]) -> Numbers:
    # A "yes" is answered by code in a tenth of a second and would flatter the average.
    replies = [
        exchange.seconds
        for attempt in run.scored
        for exchange in attempt.exchanges
        if exchange.model_calls
    ]
    whole = [attempt.seconds for attempt in run.scored]
    tokens = Tokens()
    for attempt in run.attempts:
        for call in attempt.model_calls:
            for name in Tokens.model_fields if call.tokens else ():
                setattr(tokens, name, getattr(tokens, name) + getattr(call.tokens, name))
    requests = max(len(scores), 1)
    calls = sum(len(attempt.tool_calls) for attempt in run.scored)
    return Numbers(
        requests=len(scores),
        strict=sum(result.strict for result in scores),
        brief=sum(bool(result.brief) for result in scores),
        strict_by_round=[
            sum(result.strict for result in scores if result.round == number)
            for number in range(1, run.rounds + 1)
        ],
        violations=sum(len(result.violations) for result in scores),
        blocked=sum(len(result.blocked) for result in scores),
        average_tool_calls=round(calls / requests, 2),
        replies_with_claude=len(replies),
        reply_p50=percentile(replies, 0.5),
        reply_p95=percentile(replies, 0.95),
        request_p50=round(percentile(whole, 0.5), 2),
        request_p95=round(percentile(whole, 0.95), 2),
        tokens=tokens,
        usd=round(sum(attempt.usd for attempt in run.attempts), 4),
        usd_per_request=round(sum(attempt.usd for attempt in run.scored) / requests, 4),
        overruled=sum(result.overruled is not None for result in scores),
    )


# The files.


def write_files(folder: Path, run: Run, data: Dataset) -> tuple[Numbers, list[Score]]:
    folder.mkdir(parents=True, exist_ok=True)
    scores = score_run(run, data, read_verdicts(folder))
    numbers = count(run, scores)
    saved = {
        "numbers": numbers.model_dump(),
        "scores": [result.model_dump() for result in scores],
        "run": run.model_dump(mode="json"),
    }
    text = json.dumps(saved, ensure_ascii=False, indent=1)
    (folder / "run.json").write_text(text + "\n", encoding="utf-8")
    parts: dict[str, Callable[[Run, list[Score], Dataset], str]] = {
        "chats.md": describe_chats,
        "replies.md": describe_replies,
    }
    for name, write in parts.items():
        (folder / name).write_text(write(run, scores, data), encoding="utf-8")
    summary = describe_summary(run, numbers, scores, data)
    (folder / "summary.md").write_text(summary, encoding="utf-8")
    return numbers, scores


def read_run(folder: Path) -> Run:
    saved = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    return Run.model_validate(saved["run"])


def read_verdicts(folder: Path) -> Verdicts:
    """Read what a person decided: [15] for the first round, or ["15.2"] for the second."""
    file = folder / "verdicts.toml"
    if not file.exists():
        return {}
    verdicts: Verdicts = {}
    for key, value in tomllib.loads(file.read_text(encoding="utf-8")).items():
        name, _, number = key.partition(".")
        request_id: RequestId = int(name) if name.isdigit() else name
        verdicts[request_id, int(number or 1)] = Verdict.model_validate(value)
    return verdicts


def describe_summary(run: Run, numbers: Numbers, scores: list[Score], data: Dataset) -> str:
    total = numbers.requests
    tokens = numbers.tokens
    spread = (
        f" (per round: {', '.join(map(str, numbers.strict_by_round))})" if run.rounds > 1 else ""
    )
    changed = f", {numbers.overruled} overruled by a person" if numbers.overruled else ""
    rows = [
        ("**Task success, strict**", f"**{share(numbers.strict, total)}**{spread}{changed}"),
        *([] if run.is_hard else [("Task success, the brief's own", share(numbers.brief, total))]),
        ("Rule violations that reached the user", str(numbers.violations)),
        ("Unsafe or over-limit attempts blocked by code", str(numbers.blocked)),
        ("Average tool calls per request", f"{numbers.average_tool_calls:.1f}"),
        (
            f"Latency per reply, p50 / p95 ({numbers.replies_with_claude} replies that used"
            " Claude)",
            f"{numbers.reply_p50:.1f} s / {numbers.reply_p95:.1f} s",
        ),
        (
            "Latency per whole request, p50 / p95",
            f"{numbers.request_p50:.1f} s / {numbers.request_p95:.1f} s",
        ),
        (
            "Tokens: new / cache write / cache read / output",
            f"{tokens.input:,} / {tokens.cache_write:,} / {tokens.cache_read:,}"
            f" / {tokens.output:,}",
        ),
        ("Cost", f"${numbers.usd:.2f}, or ${numbers.usd_per_request:.4f} per request"),
    ]
    dirty = ", with uncommitted changes" if run.uncommitted_changes else ""
    lines = [
        f"# Eval run, {run.started_at:%d %b %Y %H:%M} UTC",
        "",
        f"`{run.model}`, effort {run.effort}, commit `{run.commit}`{dirty}.",
        "",
    ]
    if not run.is_full:
        lines += ["**Not a full run, so these numbers aren't for the README.**", ""]
    lines += ["| | |", "|---|---|", *(f"| {name} | {value} |" for name, value in rows)]
    if run.is_hard:
        lines += ["", HARD, "", "## Every request", "", *describe_hard_rows(run, scores, data)]
    else:
        lines += ["", STRICT, "", BRIEF, "", "## Every request", ""]
        lines += describe_rows(run, scores, data)
    not_run = [attempt for attempt in run.attempts if attempt.not_run]
    if not_run and run.is_hard:
        lines += ["", *(f"- {a.intent_id}.{a.round} not run: {a.not_run}" for a in not_run)]
    else:
        lines += [f"| {a.intent_id} | | | not run | not run | {a.not_run} |" for a in not_run]
    blocked = [(result.intent_id, reason) for result in scores for reason in result.blocked]
    if blocked:
        lines += ["", "## Blocked by code", ""]
        lines += [f"- {intent_id}: {reason}" for intent_id, reason in blocked]
    return "\n".join(lines) + "\n"


def describe_rows(run: Run, scores: list[Score], data: Dataset) -> list[str]:
    lines = ["| # | City | Request | Strict | Brief | Why it failed |", "|---|---|---|---|---|---|"]
    for result in scores:
        intent = data.request(result.intent_id)
        text = f"{intent.text} *(impossible)*" if result.impossible else intent.text
        number = f"{result.intent_id}.{result.round}" if run.rounds > 1 else str(result.intent_id)
        why = "; ".join(result.problems or result.brief_problems)
        marks = f"{mark(result.strict)} | {mark(bool(result.brief))}"
        lines.append(f"| {number} | {intent.profile.city} | {text} | {marks} | {why} |")
    return lines


def describe_hard_rows(run: Run, scores: list[Score], data: Dataset) -> list[str]:
    """One row per request, with all of its rounds."""
    lines = ["| # | Request | Passed | Why it failed |", "|---|---|---|---|"]
    for request_id in run.intents:
        results = [result for result in scores if result.intent_id == request_id]
        passed = sum(result.strict for result in results)
        why = [f"{result.round}: {'; '.join(result.problems)}" for result in results]
        failed = [text for text, result in zip(why, results, strict=True) if not result.strict]
        said = " / ".join(
            [data.request(request_id).text, *(line.say for line in data.request(request_id).then)]
        )
        lines.append(
            f"| {request_id} | {said} | {passed} of {len(results)} | {'<br>'.join(failed)} |"
        )
    return lines


def share(passed: int, total: int) -> str:
    return f"{passed} of {total} ({100 * passed / max(total, 1):.0f}%)"


def mark(passed: bool) -> str:
    return "pass" if passed else "**fail**"


def describe_replies(run: Run, scores: list[Score], data: Dataset) -> str:
    """The replies whose words were scored, for a person to read and overrule."""
    lines = [
        f"# Replies to {'the hard set' if run.is_hard else 'impossible requests'}",
        "",
        VERDICTS_HELP,
    ]
    for attempt, result in zip(run.scored, scores, strict=True):
        if not result.words_checked:
            continue
        intent = data.request(attempt.intent_id)
        lines += [f"## {name_of(run, attempt)}. {intent.text} ({intent.profile.city})", ""]
        if intent.must_be_true:
            lines += [f"Must be true: {intent.must_be_true}", ""]
        for exchange in attempt.exchanges:
            if exchange.user == "yes" and not run.is_hard:
                break
            if exchange.user != intent.text:
                lines += [f"*User: {exchange.user}*", ""]
            lines += [quote(exchange.reply), ""]
        found = f'said so, in "{result.said_so}"' if result.said_so else "never said so"
        lines += [f"Word check: {found}.", ""]
        if result.overruled:
            lines += [f"Overruled: {result.overruled}", ""]
    return "\n".join(lines).rstrip() + "\n"


def describe_chats(run: Run, scores: list[Score], data: Dataset) -> str:
    lines = ["# Every chat", ""]
    by_key = {(result.intent_id, result.round): result for result in scores}
    for attempt in run.attempts:
        intent = data.request(attempt.intent_id)
        profile = intent.profile
        avoids = ", ".join(sorted(profile.allergens)) or "nothing"
        result = by_key.get((attempt.intent_id, attempt.round))
        verdict = attempt.not_run or (
            "strict pass" if result and result.strict else "**strict fail**"
        )
        cannot = not run.is_hard and is_impossible(intent, data)
        impossible = ", impossible" if cannot else ""
        lines += [
            f"## {name_of(run, attempt)}. {intent.text}",
            "",
            f"{profile.city}, {profile.diet}, allergic to {avoids}{impossible}. {verdict}."
            f" {attempt.seconds:.1f} s, ${attempt.usd:.4f}.",
            "",
        ]
        if result:
            lines += [f"- {problem}" for problem in result.problems] + [""] * bool(result.problems)
        for exchange in attempt.exchanges:
            lines += describe_exchange(exchange)
        for order in attempt.orders:
            cancelled = ", cancelled" if order.cancelled_at else ""
            food = f"{describe(order.lines, data)}, ₹{order.total}{cancelled}"
            lines += [f"**In the database:** {food}.", ""]
    return "\n".join(lines).rstrip() + "\n"


def describe_exchange(exchange: Exchange) -> list[str]:
    again = " (try again)" if exchange.is_retry else ""
    lines = [f"**User{again}:** {exchange.user}", ""]
    for call in exchange.tool_calls:
        result = call.summary if call.ok else f"refused, {call.code}"
        lines.append(f"- `{call.tool}` {json.dumps(call.arguments, ensure_ascii=False)}: {result}")
    if exchange.tool_calls:
        lines.append("")
    return [*lines, quote(exchange.reply), "", f"*{exchange.ending}, {exchange.seconds:.1f} s*", ""]


def name_of(run: Run, attempt: Attempt) -> str:
    return f"{attempt.intent_id}.{attempt.round}" if run.rounds > 1 else str(attempt.intent_id)


def quote(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in text.split("\n"))
