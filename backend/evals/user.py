"""The scripted user. It follows user_lines.toml and never reads what Genie wrote."""

import tomllib
from pathlib import Path

from pydantic import BaseModel

from evals.dataset import Intent

USER_LINES = Path(__file__).with_name("user_lines.toml")
MOST_MESSAGES = 6
MOST_NUDGES = 2


class UserLines(BaseModel):
    ticket: str
    anything_else: str
    # By request text, then by city.
    answers: dict[str, dict[str, str]]


def load_lines() -> UserLines:
    return UserLines.model_validate(tomllib.loads(USER_LINES.read_text(encoding="utf-8")))


class ScriptedUser:
    def __init__(self, intent: Intent, lines: UserLines) -> None:
        self.lines = lines
        self.first = intent.text
        self.answer = lines.answers.get(intent.text, {}).get(intent.profile.city)
        self.then = list(intent.then)
        self.one_reply_only = intent.one_reply_only
        self.most_messages = MOST_MESSAGES + len(intent.then)
        self.nudges = 0
        self.sent = 1
        self.just_said_yes = False
        self.has_ordered = False

    def next(self, ending: str) -> str | None:
        """Choose the next message from how Genie's reply ended. None ends the chat."""
        if self.one_reply_only or self.sent >= self.most_messages:
            return None
        self.has_ordered = self.has_ordered or ending == "ordered"
        line = self.choose(ending)
        self.just_said_yes = line == self.lines.ticket
        self.sent += 1
        return line

    def choose(self, ending: str) -> str | None:
        if self.then and self.then[0].when in self.moments(ending):
            return self.then.pop(0).say
        if ending == "awaiting_yes":
            return self.lines.ticket
        if self.has_ordered:
            return None
        if self.answer is not None:
            answer, self.answer = self.answer, None
            return answer
        if self.nudges == MOST_NUDGES:
            return None
        self.nudges += 1
        return self.lines.anything_else

    def moments(self, ending: str) -> set[str]:
        """Name the moments of the hard set that this ending stands for."""
        if ending != "awaiting_yes":
            return {ending}
        return {"ticket", "second_question"} if self.just_said_yes else {"ticket"}
