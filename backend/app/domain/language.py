"""Tell whether a chat is in English or in Hinglish, from the user's own words."""

import re
from typing import Literal

from app.domain.consent import is_clear_yes
from app.domain.hindi import has_hindi

type Language = Literal["en", "hinglish"]

WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")
# Words that nobody writes in an English sentence. "Do", "main", "to", "is", "me", "par", "tak",
# "the" and "hi" are English words too, so they can't be in here, nor "mein" and "daal", which are
# also food.
HINGLISH_WORDS = """
hai hain hoon hun kya kyu kyun kyon kaise kaisa kaun kaunsa kitna kitne kitni kab kahan
kuch kuchh koi mujhe mujhko humein hume humko mera meri mere apna apni aap aapka aapki tum
yeh woh wo isko usko isme ismein usme iska uska aur lekin magar agar phir fir bhi sirf bas
chahiye chahie chaiye chahta chahti milega milegi khana khaana khata khati khaun khaenge
khilao pasand bhook bhookh accha acha achha achhi teekha tikha teekhi meetha mitha halka
jaldi zyada jyada thoda thodi bahut bohot bina andar neeche wala wali wale karna karo kardo
dedo dena dalna daalna dikhao batao bhejo mangwa badal badlo hatao hata
ke ki ka ko se nahi nahin nhi mat abhi baad roz aaj kal raat subah dopahar shaam
"""
# On their own these answer a question, and say nothing about the language.
SHORT_ANSWERS = """
nahi nahin nhi mat abhi karo kardo bas haan han ha ji ok okay yes no theek thik bhai yaar please
"""
# Everyday words of an English sentence. One can stray into Hinglish, so it takes two.
ENGLISH_WORDS = """
i i'm i'd i'll im my the a an this that it it's is are was does can could would will what which
where when how why who and but with without for from of in on at under some something anything want
need like have get give show find make add remove change swap order please you your me we our not
don't no any more less than there
"""
HINGLISH = set(HINGLISH_WORDS.split())
ANSWERS = set(SHORT_ANSWERS.split())
ENGLISH = set(ENGLISH_WORDS.split())


def find_language(message: str, current: Language) -> Language:
    """Switch only on a clear sign, so "haan", "ok", "2" or "paneer tikka" changes nothing."""
    if is_clear_yes(message):
        return current
    if has_hindi(message):
        return "hinglish"
    words = WORD.findall(message.lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'"))
    if all(word in ANSWERS for word in words):
        return current
    hinglish = sum(word in HINGLISH for word in words)
    english = sum(word in ENGLISH for word in words)
    if hinglish:
        # Both can be in one message. "What is the taste of kala namak ka chaat" is mostly English.
        return "hinglish" if hinglish >= english else current
    return "en" if english >= 2 else current
