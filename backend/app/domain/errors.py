from typing import Any


class RuleError(Exception):
    """A request that broke one of Twiggy's rules, worded for the assistant or person to act on."""

    def __init__(self, code: str, message: str, **details: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details
