import re
from collections.abc import Collection

from app.domain.errors import RuleError

WORDS = re.compile(r"[A-Z]?[a-z]+|[A-Z]+")
DECIDED_BY_THE_SERVER = {
    "address": "the delivery address comes from the user's profile",
    "location": "the delivery address comes from the user's profile",
    "price": "prices come from the menu",
    "amount": "totals come from the menu",
    "cost": "prices come from the menu",
    "total": "totals come from the menu",
    "subtotal": "totals come from the menu",
    "user": "the user comes from the bearer token",
    "userid": "the user comes from the bearer token",
    "customer": "the user comes from the bearer token",
}


def refuse_server_decisions(tool: str, unknown: Collection[str]) -> None:
    """Refuse unknown arguments that try to set something only the server may decide.

    Ignoring these quietly could let an assistant tell the user that, say, the address changed.
    A search changes nothing, so there they are only listed as ignored like any other extra.
    """
    if tool == "search_restaurants":
        return
    refused = {
        name: DECIDED_BY_THE_SERVER[word.lower()]
        for name in unknown
        for word in WORDS.findall(name)
        if word.lower() in DECIDED_BY_THE_SERVER
    }
    if refused:
        reasons = "; ".join(f"{name}: {reason}" for name, reason in refused.items())
        raise RuleError(
            "ARGUMENT_NOT_ALLOWED",
            f"{tool} can't be told this. {reasons}. Nothing was changed. Call it again without"
            f" {', '.join(refused)}.",
            arguments=sorted(refused),
        )
