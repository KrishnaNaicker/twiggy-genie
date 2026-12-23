"""The saved conversation, in the exact form the model gets it.

Claude refuses a chat whose earlier messages were edited, so messages are only ever added.
"""

import json
from typing import Any

type Message = dict[str, Any]

STATE_OPENS, STATE_CLOSES = "<twiggy_state>", "</twiggy_state>"


def user_message(text: str, state: dict[str, Any] | None = None) -> Message:
    """Put the user's own words last. The state before them comes from the app."""
    blocks = [text_block(text)]
    if state is not None:
        # Dish names are in here, so none of them may be able to close the tag.
        body = json.dumps(state, ensure_ascii=False).replace("<", "\\u003c")
        blocks.insert(0, text_block(f"{STATE_OPENS}{body}{STATE_CLOSES}"))
    return {"role": "user", "content": blocks}


def assistant_message(text: str) -> Message:
    return {"role": "assistant", "content": [text_block(text)]}


def tool_result(call_id: str, body: dict[str, Any], *, is_error: bool = False) -> dict[str, Any]:
    text = json.dumps(body, ensure_ascii=False)
    result = {"type": "tool_result", "tool_use_id": call_id, "content": text}
    return result | ({"is_error": True} if is_error else {})


def text_block(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def text_of(content: list[dict[str, Any]]) -> str:
    return "\n\n".join(block["text"] for block in content if block["type"] == "text")


def last_question(messages: list[Message]) -> str | None:
    """Return Genie's question if its last turn ended by asking one."""
    if len(messages) < 2:
        return None
    calls, results = messages[-2]["content"], messages[-1]["content"]
    shown = {
        result["tool_use_id"]
        for result in results
        if result["type"] == "tool_result" and not result.get("is_error")
    }
    asked = [
        call["input"]["question"]
        for call in calls
        if call["type"] == "tool_use" and call["name"] == "ask_user" and call["id"] in shown
    ]
    return str(asked[0]) if asked else None


def last_words(messages: list[Message]) -> str | None:
    """Return what Genie said last, which is what a bare "yes" answers.

    None means that its last reply broke off, so nobody knows what the user was reading.
    """
    if question := last_question(messages):
        return question
    if not messages or messages[-1]["role"] != "assistant":
        return None
    return text_of(messages[-1]["content"])


def without_thinking(messages: list[Message]) -> list[Message]:
    """Drop saved reasoning, which Claude only accepts back under the prompt that produced it."""
    thinking = {"thinking", "redacted_thinking"}
    return [
        message
        | {"content": [block for block in message["content"] if block["type"] not in thinking]}
        for message in messages
    ]


def user_texts(messages: list[Message]) -> list[str]:
    """Return the user's own words, without the state that the app puts before them."""
    return [message["content"][-1]["text"] for message in messages if is_from_user(message)]


def is_from_user(message: Message) -> bool:
    kind: str = message["content"][-1]["type"]
    return message["role"] == "user" and kind == "text"


def readable(messages: list[Message]) -> list[dict[str, str]]:
    """List what each side said, for showing a saved chat again."""
    shown = []
    for index, message in enumerate(messages):
        if message["role"] == "user":
            text = "".join(user_texts([message]))
        else:
            asked = last_question(messages[index : index + 2])
            text = "\n\n".join(part for part in (text_of(message["content"]), asked) if part)
        if text:
            shown.append({"role": message["role"], "text": text})
    return shown
