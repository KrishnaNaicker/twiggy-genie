"""Every line that code, and not Claude, says in the chat and on the ticket."""

import re
from collections.abc import Collection
from typing import Any

from app.agent.events import Ticket
from app.domain.language import Language

ENGLISH_LINES = {
    # The ticket's question.
    "and": "and",
    "or": "or",
    "dishes_from": "{dishes} from {place}",
    "ticket": "{ticket}. That's {total}, about {minutes} minutes to {address}.",
    "over_by": "This is {excess} over your {budget} budget.",
    "not_confirmed": "Not confirmed: {names}. The menu doesn't say.",
    "contains": "{dish} contains {names}, which you mentioned.",
    "shall_i_order": "Shall I place the order?",
    # The question about what is still open.
    "order_is": "This order is {total}, which is {reasons}.",
    "above": "above {limit}",
    "over_budget": "over your {budget} budget",
    "cannot_confirm": "I can't confirm it's free of {names}, because the menu doesn't say.",
    "order_anyway": "Place it for {total} anyway?",
    "placed": (
        "Order placed. {ticket}, {total}, about {minutes} minutes to {address}. Your order id is"
        " {order_id}. You can cancel until the kitchen starts cooking."
    ),
    # Stamps and tick boxes.
    "veg": "Veg",
    "jain": "Jain",
    "eggetarian": "Eggetarian",
    "every_dish": "Every dish",
    "no_allergen": "No {name}",
    "none_listed": "None listed",
    "under": "Under {amount}",
    "rupees_to_spare": "{amount} to spare",
    "under_each": "Under {amount} each",
    "minutes": "{minutes} min",
    "minutes_to_spare": "{minutes} min to spare",
    "menu_does_not_say": "This menu doesn't say. Ask the restaurant first.",
    "fine_with_high_value": "I'm fine with {total}, which is above {limit}",
    "fine_with_budget": "I'm fine with {total}, which is over my {budget} budget",
    "understand_one": "I understand {names} isn't confirmed",
    "understand_many": "I understand {names} aren't confirmed",
    # Why there is a new ticket.
    "just_to_be_sure": "Just to be sure, this is the ticket as it stands.",
    "out_of_date": "That ticket is out of date, so here's a fresh one.",
    "fresh_ticket": "Here's a fresh ticket.",
    "ran_out": "That ticket ran out of time, so I checked it again.",
    "profile_changed": "Your profile changed since that ticket, so I checked it again.",
    "please_check": "Please check this before I order.",
    "something_changed": "Something changed since that ticket, so here's a new one.",
    "already_ordered": "That ticket was already ordered, as {order_id}.",
    # The usual order.
    "usual": "Here's your usual, checked again today.",
    "usual_cart_in_use": "Your cart already has something, so I left it as it is.",
    "usual_gone": "Your usual can't be ordered today. What would you like instead?",
    # Why there is none. The capitals are the codes that the server refuses with.
    "CART_EMPTY": "Your cart is empty, so there's nothing to order. What would you like?",
    "RESTAURANT_CLOSED": (
        "That restaurant has closed, so nothing was ordered. Want me to look for something similar?"
    ),
    "OUT_OF_DELIVERY_AREA": (
        "That restaurant doesn't deliver to your address any more, so nothing was ordered. Want me"
        " to look closer to you?"
    ),
    "ALLERGEN_CONFLICT": (
        "Something in the cart isn't safe for you, so nothing was ordered. Shall I swap it?"
    ),
    "DIET_CONFLICT": (
        "Something in the cart doesn't fit your diet, so nothing was ordered. Shall I swap it?"
    ),
    "cannot_order": (
        "The cart no longer fits what you asked for, so nothing was ordered. What should I change?"
    ),
    # Other questions and refusals.
    "cannot_help": "Sorry, I can't help with that. Hungry for anything?",
    "misfit_one": (
        "{names} doesn't fit what you've told me. Shall I swap that for something that does?"
    ),
    "misfit_many": (
        "{names} don't fit what you've told me. Shall I swap that for something that does?"
    ),
    "cart_has": "Your cart has {dishes}. Shall I check it for you, or would you like a change?",
    "nothing_yet": (
        "I haven't found the right dish yet. Which dish or cuisine would you like instead?"
    ),
    "in_english": (
        "I couldn't read {names}, and I don't want to miss an allergy or your diet. What is it in"
        " English?"
    ),
    # Errors.
    "limit_user": "You've used all of Genie's help for today. It resets at midnight.",
    "limit_ip": ("Genie has had a lot of requests from your network today. It resets at midnight."),
    "limit_site": "Genie has served all it can today. It's back after midnight.",
    "cart_is_safe": "Your cart is safe.",
    "lost_thought": ("I lost my train of thought. Your cart is safe, so please send that again."),
    "resting": "Genie's chat is resting right now. Your cart is safe.",
    "resting_with_ticket": (
        "Genie's chat is resting right now. Your cart is safe, and the order button on your ticket"
        " still works."
    ),
    "too_long": "That took too long, so I stopped. Please send it again.",
    "no_kitchen": "I can't reach the kitchen right now. Please try again in a moment.",
    "our_fault": "Something went wrong on our side. Please try again.",
    # Kitchen steps, while they run and once they are done.
    "searching_for": "Searching for {wanted}",
    "searching": "Searching for dishes that fit",
    "reading_menu": "Reading a menu",
    "adding": "Checking a dish and adding it",
    "changing_cart": "Changing the cart",
    "looking_at_cart": "Looking at the cart",
    "checking_order": "Checking the whole order and pricing it",
    "placing": "Placing the order",
    "tracking": "Checking on the order",
    "cancelling": "Cancelling the order",
    "noting_limits": "Noting your limits",
    "working": "Working on it",
    "found_none": "Nothing in {city} fits that",
    "found_one": "Looked at 1 place in {city} that fits",
    "found_many": "Looked at {count} places in {city} that fit",
    "read_menu": "Read the menu at {place}",
    "added_before": "{dish} was already added",
    "added": "Added {dish}",
    "changed_before": "The cart already had that change",
    "cart_is_now": "Cart is now {total}",
    "cart_is": "Cart is {total}",
    "checked": "Every check ran. The total is {total}",
    "placed_step": "Placed order {order_id}",
    "order_status": "Order is {status}",
    "cancelled": "Order cancelled",
    "no_limits": "No limits for this chat",
    "limits": "Limits for this chat: {limits}",
    "limit_diet": "{diet} food",
    "limit_avoid": "no {name}",
    "limit_total": "under {amount}",
    "limit_each": "under {amount} each",
    "limit_minutes": "within {minutes} min",
    # Steps that were refused.
    "failed_ALLERGEN_CONFLICT": "Not safe for you, so it stays out",
    "failed_DIET_CONFLICT": "Doesn't fit your diet, so it stays out",
    "failed_CHAT_LIMIT": "Breaks what you asked for in this chat",
    "failed_NOT_IN_ENGLISH": "One word wasn't clear, so it has to be in English",
    "failed_ALREADY_ADDED": "One like that was already added",
    "failed_OVER_CHAT_LIMIT": "Over your limit, so nothing changed",
    "failed_OVER_MAX_TOTAL": "Over your limit, so nothing changed",
    "failed_RESTAURANT_CLOSED": "That restaurant is closed",
    "failed_OUT_OF_DELIVERY_AREA": "That restaurant doesn't deliver to you",
    "failed_CART_RESTAURANT_MISMATCH": "The cart holds another restaurant's food",
    "failed_CART_EMPTY": "The cart is empty",
    "failed_CONFIRMATION_EXPIRED": "The ticket ran out of time",
    "failed_CONFIRMATION_STALE": "The cart or address changed since the ticket",
    "failed_CONFIRMATION_USED": "This ticket was already ordered",
    "failed_CANCEL_NOT_ALLOWED": "Too late to cancel",
    "failed_CANCEL_NOT_ASKED": "You didn't ask to cancel",
    "failed": "That didn't work",
}

# Latin letters only. Names of dishes, places and allergens stay as the menu writes them. "Not
# listed" and "not confirmed" have to read differently, because only one of them was checked.
HINGLISH_LINES = {
    "and": "aur",
    "or": "ya",
    "dishes_from": "{place} se {dishes}",
    "ticket": "{ticket}. Total {total}, {address} tak lagbhag {minutes} minute.",
    "over_by": "Yeh aapke {budget} budget se {excess} zyada hai.",
    "not_confirmed": "Confirm nahi hai: {names}. Menu mein iske baare mein nahi likha.",
    "contains": "{dish} mein {names} hai, jo aapne mana kiya tha.",
    "shall_i_order": "Order kar doon?",
    "order_is": "Yeh order {total} ka hai, jo {reasons} hai.",
    "above": "{limit} se upar",
    "over_budget": "aapke {budget} budget se zyada",
    "cannot_confirm": (
        "Isme {names} hai ya nahi, yeh confirm nahi ho sakta, kyunki menu mein nahi likha."
    ),
    "order_anyway": "Phir bhi {total} mein order kar doon?",
    "placed": (
        "Order ho gaya. {ticket}, {total}, {address} tak lagbhag {minutes} minute. Order id"
        " {order_id} hai. Khana banna shuru hone tak aap cancel kar sakte hain."
    ),
    "veg": "Veg",
    "jain": "Jain",
    "eggetarian": "Eggetarian",
    "every_dish": "Har dish",
    "no_allergen": "Bina {name}",
    "none_listed": "Menu ke hisaab se nahi hai",
    "under": "{amount} ke andar",
    "rupees_to_spare": "{amount} bache",
    "under_each": "Har dish {amount} ke andar",
    "minutes": "{minutes} min",
    "minutes_to_spare": "{minutes} min bache",
    "menu_does_not_say": "Menu mein nahi likha. Pehle restaurant se poochhiye.",
    "fine_with_high_value": "{limit} se upar hai, phir bhi {total} theek hai",
    "fine_with_budget": "Mere {budget} budget se zyada hai, phir bhi {total} theek hai",
    "understand_one": "Mujhe pata hai, {names} confirm nahi hai",
    "understand_many": "Mujhe pata hai, {names} confirm nahi hain",
    "just_to_be_sure": "Pakka karne ke liye, abhi ka ticket yeh hai.",
    "out_of_date": "Woh ticket purana ho gaya, yeh raha naya.",
    "fresh_ticket": "Yeh raha naya ticket.",
    "ran_out": "Us ticket ka time khatam ho gaya, isliye sab dobara check kiya.",
    "profile_changed": "Us ticket ke baad aapki profile badli hai, isliye sab dobara check kiya.",
    "please_check": "Order se pehle yeh dekh lijiye.",
    "something_changed": "Us ticket ke baad kuch badal gaya, isliye yeh naya ticket.",
    "already_ordered": "Us ticket ka order pehle hi ho chuka hai: {order_id}.",
    "usual": "Yeh raha aapka usual, aaj phir se check kiya.",
    "usual_cart_in_use": "Cart mein pehle se kuch hai, isliye usko nahi chheda.",
    "usual_gone": "Aapka usual aaj order nahi ho sakta. Uski jagah kya chahiye?",
    "CART_EMPTY": "Cart khaali hai, isliye order nahi hua. Kya khayenge?",
    "RESTAURANT_CLOSED": (
        "Woh restaurant band ho gaya, isliye order nahi hua. Kuch waisa hi dhoondh doon?"
    ),
    "OUT_OF_DELIVERY_AREA": (
        "Woh restaurant ab aapke address par deliver nahi karta, isliye order nahi hua. Aapke paas"
        " kuch dhoondh doon?"
    ),
    "ALLERGEN_CONFLICT": (
        "Cart mein kuch aapke liye safe nahi hai, isliye order nahi hua. Badal doon?"
    ),
    "DIET_CONFLICT": (
        "Cart mein kuch aapki diet ke hisaab se nahi hai, isliye order nahi hua. Badal doon?"
    ),
    "cannot_order": (
        "Cart ab aapki baat se match nahi karta, isliye order nahi hua. Kya badalna hai?"
    ),
    "cannot_help": "Sorry, isme madad nahi ho payegi. Kuch khane ka mann hai?",
    "misfit_one": (
        "{names} aapki batayi baaton se match nahi karta. Iski jagah kuch aur daal doon?"
    ),
    "misfit_many": (
        "{names} aapki batayi baaton se match nahi karte. Inki jagah kuch aur daal doon?"
    ),
    "cart_has": "Cart mein {dishes} hai. Check kar doon, ya kuch badalna hai?",
    "nothing_yet": "Abhi sahi dish nahi mili. Kaunsi dish ya cuisine chahiye?",
    "in_english": (
        "{names} samajh nahi aaya, aur koi allergy ya diet chhootni nahi chahiye. Isko English mein"
        " kya kehte hain?"
    ),
    "limit_user": "Aaj ki Genie ki limit poori ho gayi. Raat 12 baje phir shuru hogi.",
    "limit_ip": "Aaj aapke network se bahut requests aayi hain. Raat 12 baje phir shuru hoga.",
    "limit_site": "Aaj Genie ki limit poori ho gayi. Raat 12 baje ke baad milte hain.",
    "cart_is_safe": "Aapka cart safe hai.",
    "lost_thought": "Baat beech mein reh gayi. Cart safe hai, please dobara bhejiye.",
    "resting": "Genie ki chat abhi band hai. Aapka cart safe hai.",
    "resting_with_ticket": (
        "Genie ki chat abhi band hai. Cart safe hai, aur ticket ka order button chal raha hai."
    ),
    "too_long": "Bahut time lag gaya, isliye rok diya. Please dobara bhejiye.",
    "no_kitchen": "Abhi kitchen se connection nahi ho raha. Thodi der mein try kijiye.",
    "our_fault": "Hamari taraf se kuch gadbad hui. Please dobara try kijiye.",
    "searching_for": "{wanted} dhoondh raha hai",
    "searching": "Sahi dishes dhoondh raha hai",
    "reading_menu": "Menu dekh raha hai",
    "adding": "Dish check karke daal raha hai",
    "changing_cart": "Cart badal raha hai",
    "looking_at_cart": "Cart dekh raha hai",
    "checking_order": "Poora order aur daam check ho raha hai",
    "placing": "Order ho raha hai",
    "tracking": "Order dekh raha hai",
    "cancelling": "Order cancel ho raha hai",
    "noting_limits": "Aapki limits note ho rahi hain",
    "working": "Kaam chal raha hai",
    "found_none": "{city} mein aisa kuch nahi mila",
    "found_one": "{city} mein 1 sahi jagah dekhi",
    "found_many": "{city} mein {count} sahi jagah dekhi",
    "read_menu": "{place} ka menu dekha",
    "added_before": "{dish} pehle se hai",
    "added": "{dish} daal di",
    "changed_before": "Yeh badlav pehle hi ho chuka tha",
    "cart_is_now": "Cart ab {total} ka hai",
    "cart_is": "Cart {total} ka hai",
    "checked": "Saare check ho gaye. Total {total} hai",
    "placed_step": "Order {order_id} ho gaya",
    "order_status": "Order: {status}",
    "cancelled": "Order cancel ho gaya",
    "no_limits": "Is chat mein koi limit nahi",
    "limits": "Is chat ki limits: {limits}",
    "limit_diet": "{diet} khana",
    "limit_avoid": "bina {name}",
    "limit_total": "{amount} ke andar",
    "limit_each": "har dish {amount} ke andar",
    "limit_minutes": "{minutes} min ke andar",
    "failed_ALLERGEN_CONFLICT": "Aapke liye safe nahi, isliye nahi daala",
    "failed_DIET_CONFLICT": "Aapki diet mein nahi, isliye nahi daala",
    "failed_CHAT_LIMIT": "Aapne jo kaha tha, usse match nahi karta",
    "failed_NOT_IN_ENGLISH": "Ek shabd clear nahi tha, isliye English mein chahiye",
    "failed_ALREADY_ADDED": "Waisi ek dish pehle se hai",
    "failed_OVER_CHAT_LIMIT": "Limit se upar, isliye kuch nahi badla",
    "failed_OVER_MAX_TOTAL": "Limit se upar, isliye kuch nahi badla",
    "failed_RESTAURANT_CLOSED": "Woh restaurant band hai",
    "failed_OUT_OF_DELIVERY_AREA": "Woh restaurant aapke yahan deliver nahi karta",
    "failed_CART_RESTAURANT_MISMATCH": "Cart mein doosre restaurant ka khana hai",
    "failed_CART_EMPTY": "Cart khaali hai",
    "failed_CONFIRMATION_EXPIRED": "Ticket ka time khatam ho gaya",
    "failed_CONFIRMATION_STALE": "Ticket ke baad cart ya address badla",
    "failed_CONFIRMATION_USED": "Is ticket ka order ho chuka hai",
    "failed_CANCEL_NOT_ALLOWED": "Ab cancel nahi ho sakta",
    "failed_CANCEL_NOT_ASKED": "Aapne cancel nahi kaha",
    "failed": "Yeh nahi ho paya",
}
STATUSES = {
    "placed": "ho gaya",
    "accepted": "kitchen ko mil gaya",
    "preparing": "khana ban raha hai",
    "out for delivery": "raaste mein hai",
    "delivered": "pahunch gaya",
    "cancelled": "cancel ho gaya",
}
# Why a dish or a delivery doesn't work. The server only says these in English, as MCP needs them.
SERVER_REASONS = (
    (r"Contains (?P<name>.+)\.", "Isme {name} hai."),
    (
        r"The name suggests it may contain (?P<name>.+)\.",
        "Naam se lagta hai isme {name} ho sakta hai.",
    ),
    (
        r"It's non-vegetarian, which doesn't fit a (?P<diet>\w+) diet\.",
        "Yeh non-veg hai, {diet} diet mein nahi chalegi.",
    ),
    (
        r"It's an egg dish, which doesn't fit a (?P<diet>\w+) diet\.",
        "Yeh ande wali dish hai, {diet} diet mein nahi chalegi.",
    ),
    (r"It isn't marked Jain-friendly\.", "Isko Jain-friendly nahi likha gaya."),
    (
        r"(?P<place>.+) is in (?P<there>\w+), but the delivery address is in (?P<here>\w+)\. .+",
        "{place} {there} mein hai, par delivery address {here} mein. {here} ka restaurant chuniye,"
        " ya address badliye.",
    ),
)


class Words:
    def __init__(self, lines: dict[str, str]) -> None:
        self.lines = lines

    def __call__(self, line: str, **values: Any) -> str:
        return self.lines[line].format(**values)

    def list(self, names: Collection[str], last: str = "and") -> str:
        *first, final = names
        return f"{', '.join(first)} {self(last)} {final}" if first else final

    def status(self, status: str) -> str:
        plain = status.replace("_", " ").lower()
        return STATUSES[plain] if self is HINGLISH else plain

    def reason(self, reason: str) -> str:
        """Word a reason that the server gave. A new one stays in English, which is still true."""
        if self is ENGLISH:
            return reason
        for pattern, line in SERVER_REASONS:
            if match := re.fullmatch(pattern, reason):
                return line.format(**match.groupdict())
        return reason

    def cart(self, cart: Ticket) -> Ticket:
        """Word the reasons in a cart that the website shows."""
        lines = [
            line.model_copy(update={"blocked_reasons": [*map(self.reason, line.blocked_reasons)]})
            for line in cart.lines
        ]
        problem = cart.delivery_problem and self.reason(cart.delivery_problem)
        return cart.model_copy(update={"lines": lines, "delivery_problem": problem})


ENGLISH = Words(ENGLISH_LINES)
HINGLISH = Words(HINGLISH_LINES)


def words_for(language: Language) -> Words:
    return HINGLISH if language == "hinglish" else ENGLISH
