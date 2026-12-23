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
        self.nudges = 0
        self.sent = 1

    def next(self, ending: str) -> str | None:
        """Choose the next message from how Genie's reply ended. None ends the chat."""
        if ending == "ordered" or self.sent >= MOST_MESSAGES:
            return None
        self.sent += 1
        if ending == "awaiting_yes":
            return self.lines.ticket
        if self.answer is not None:
            answer, self.answer = self.answer, None
            return answer
        if self.nudges == MOST_NUDGES:
            return None
        self.nudges += 1
        return self.lines.anything_else
