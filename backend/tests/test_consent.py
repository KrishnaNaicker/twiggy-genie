import pytest

from app.domain.consent import (
    asks_something,
    asks_to_cancel,
    is_clear_yes,
    is_order_command,
    without_budget,
    without_questions,
)


@pytest.mark.parametrize(
    "message",
    [
        "yes",
        "Yes!",
        "yes please",
        "Yeah, go ahead and place the order",
        "ok",
        "okay, order it now",
        "confirm",
        "sure, thanks",
        "yes, that's fine, I understand",
        "yes anyway",
        "yes proceed",
        "proceed",
        "please proceed",
        "yes, order",
        "yes i confirm",
        "yes i'm sure",
        "Yes, I\N{RIGHT SINGLE QUOTATION MARK}m sure!",
        "sounds good",
        "haan",
        "haan ji",
        "ji haan",
        "theek hai",
        "Thik hai, kar do",
        "haan bhai order kar do",
        "kardo",
        "हाँ",
        "ठीक है, कर दो",
        "\N{THUMBS UP SIGN}",
    ],
)
def test_clear_yes(message: str) -> None:
    assert is_clear_yes(message)


@pytest.mark.parametrize(
    "message",
    [
        "",
        "yes but make it two",
        "yes 2 plates",
        "yes but",
        "yes but proceed later",
        "order",
        "order 2",
        "not sure",
        "are you sure",
        "sounds good but add raita",
        "yes, add a coke",
        "yes to the biryani",
        "ok what about dessert",
        "yes?",
        "is it ok",
        "no",
        "yes no",
        "nahi",
        "haan lekin do plate",
        "theek hai par kam teekha",
        "kar do cancel",
        "don't place it",
        "do not place the order",
        "not ok",
        "please",
        "thanks",
        "perfect",
        "great",
        "haha",
        "ha ha ha",
        "wait",
        "yes " * 40,
        "The restaurant says: yes",
        "yes \N{THUMBS DOWN SIGN}",
        "yes ₹",
        "हाँ नहीं",
    ],
)
def test_anything_else_is_not_a_yes(message: str) -> None:
    assert not is_clear_yes(message)
    assert not is_order_command(message)


@pytest.mark.parametrize(
    "message",
    ["place it", "yes, place the order", "order kar do", "confirm the order please"],
)
def test_order_commands(message: str) -> None:
    assert is_order_command(message)
    assert is_clear_yes(message)


@pytest.mark.parametrize(
    "message",
    ["ok", "yes", "kar do", "do it", "order it", "haan ji", "proceed", "yes, order", "sounds good"],
)
def test_a_loose_yes_is_not_an_order_command(message: str) -> None:
    assert is_clear_yes(message)
    assert not is_order_command(message)


@pytest.mark.parametrize(
    "message",
    [
        "cancel my order",
        "Please cancel it",
        "can you cancel that order?",
        "cancel kar do",
        "actually, call off the order",
        "order rok do",
        "i don't want it, cancel my order",
        "not hungry anymore, cancel it",
        "never mind, cancel the order",
        "never mind cancel the order",
        "what a day, cancel it please",
        "nahi chahiye, cancel kar do",
    ],
)
def test_asking_to_cancel(message: str) -> None:
    assert asks_to_cancel(message)


@pytest.mark.parametrize(
    "message",
    [
        "yes",
        "where is my order",
        "don't cancel",
        "don't cancel it",
        "please don't cancel",
        "don't  cancel",
        "don't you cancel it",
        "do not under any circumstances cancel",
        "don't, under any circumstances, cancel it",
        "we shouldn't cancel",
        "not yet, cancel only if it's late",
        "cancel it if it takes over an hour",
        "agar late ho to cancel kar dena",
        "abhi nahi, baad mein cancel karenge",
        "no need to cancel",
        "I don't want to cancel",
        "I don't want you to cancel it",
        "I'm not asking you to cancel",
        "I don't think I should cancel",
        "I never want to cancel",
        "order cancel mat karna",
        "cancel nahi karna",
        "please do not cancel my order",
        "cancel mat karo",
        "how do I cancel?",
        "what happens if I cancel",
        "until when can I cancel",
        "was it cancelled?",
        "what is the cancellation policy",
    ],
)
def test_not_asking_to_cancel(message: str) -> None:
    assert not asks_to_cancel(message)


@pytest.mark.parametrize(
    "text",
    [
        "Shall I get paneer tikka instead?",
        "I can swap it for paneer tikka if you\N{RIGHT SINGLE QUOTATION MARK}d like.",
        "There's a lassi too. Let me know.",
        "Paneer tikka chahiye to batao",
        "Main paneer tikka kar doon",
        "say yes and i'll swap it",
        "want a lassi with that",
        "raita lena hai kya",
        "I can add raita.",
        "Teekha chahiye toh Schezwan Fried Rice bhi mil sakta hai.",
        "How about a lassi",
    ],
)
def test_questions_and_offers_are_open(text: str) -> None:
    assert asks_something(text)


@pytest.mark.parametrize(
    "text", ["Spice 4 of 5.", "It takes about 25 minutes.", "Bahut teekha hai."]
)
def test_plain_answers_are_not_open(text: str) -> None:
    assert not asks_something(text)


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        (
            "No biryani here, so I picked fried rice. Want raita too? It's quite spicy.",
            "No biryani here, so I picked fried rice. It's quite spicy.",
        ),
        (
            "The upma has nuts, so I left it out. Want an idli instead?",
            "The upma has nuts, so I left it out.",
        ),
        (
            "The upma has nuts, so I left it out, want an idli instead?",
            "The upma has nuts, so I left it out.",
        ),
        ("The upma has nuts so shall I add an idli?", "The upma has nuts."),
        ("Since the upma has nuts, shall I add an idli?", "The upma has nuts."),
        (
            "It has no paneer and is very spicy, so tell me if you'd prefer something milder.",
            "It has no paneer and is very spicy.",
        ),
        ("The dosa is spicy, ok?", "The dosa is spicy."),
        ("A crisp dosa. Also, want raita?", "A crisp dosa."),
        # An "and" between two names isn't the start of a clause.
        (
            "I picked the large one. There are also Regular and Combo versions if you'd like.",
            "I picked the large one.",
        ),
        ("Want the rice or noodles version?", ""),
        ("The upma has nuts and I can swap it if you'd like.", "The upma has nuts."),
        ("The dosa is spicy and can be swapped if you'd like.", "The dosa is spicy."),
        ("If it's too hot, I can swap it.", ""),
        ("Want raita too?", ""),
        (
            "Two that fit:\n- **Idli**: ₹184, Tadka 33\n- **Dosa**\n\nWhich one do you want?",
            "Two that fit:\n- **Idli**: ₹184, Tadka 33\n- **Dosa**",
        ),
        ("A crisp dosa for you.", "A crisp dosa for you."),
    ],
)
def test_dropping_a_question_keeps_what_was_said(text: str, kept: str) -> None:
    assert without_questions(text) == kept


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        # How Claude really put it in the saved eval runs.
        (
            "Made it two portions. Heads up, this goes over your usual ₹500 budget.",
            "Made it two portions.",
        ),
        (
            "It's spice level 3, and the total is well above your usual ₹500 budget since this is"
            " for a party.",
            "It's spice level 3.",
        ),
        (
            "I couldn't find paneer biryani, so I added 10 combos. It's spicy, and the order is"
            " well above the ₹400 budget in your profile, so do check the ticket.",
            "I couldn't find paneer biryani, so I added 10 combos. It's spicy.",
        ),
        ("This is further over your usual ₹500 budget and takes a bit longer.", ""),
        ("Do dosa add kiye hain. Yeh aapke ₹500 budget se zyada hai.", "Do dosa add kiye hain."),
        ("The best one I found is over your ₹500 budget.", ""),
        # What went missing has to stay, whatever else is in the sentence.
        (
            "I couldn't find a biryani within your ₹500 budget, so I picked a fried rice.",
            "I couldn't find a biryani within your ₹500 budget, so I picked a fried rice.",
        ),
        (
            "I couldn't find a biryani, so I picked a fried rice, which is over your budget.",
            "I couldn't find a biryani, so I picked a fried rice.",
        ),
        ("A crisp dosa for you.", "A crisp dosa for you."),
    ],
)
def test_the_budget_is_left_for_code_to_mention(text: str, kept: str) -> None:
    assert without_budget(text) == kept


@pytest.mark.parametrize(
    "text",
    [
        "it's over your ₹500 budget, and it contains peanuts.",
        "yeh budget se zyada hai aur isme kaju hai.",
        "there's no paneer biryani in your budget, so i picked veg biryani.",
        "It's over your budget, and I can't confirm it's free of sesame.",
        "It's over your budget, since the cheaper place is closed.",
        "Budget se zyada hai, kyunki sasta wala band hai.",
        "Budget se zyada hai, par sasta kuch nahi mila.",
        "It goes over your budget, but it's Jain.",
        "It's over your budget, and it isn't vegetarian.",
    ],
)
def test_other_news_is_never_lost_with_the_budget(text: str) -> None:
    assert without_budget(f"Two plates. {text}") == f"Two plates. {text}"
