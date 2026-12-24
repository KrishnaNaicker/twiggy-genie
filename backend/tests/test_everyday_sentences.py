"""Everyday sentences, with what they should set and which words they should ask about.

The expected answers were written before the sentences were tried.
"""

from typing import Any

import pytest

from app.domain.chat_limits import ChatLimits, find_limits, find_unread_limits

WITH_LIMITS: list[tuple[str, dict[str, Any], list[str]]] = [
    ("भैया मूंगफली मत डालना चटनी में", {"avoid": ["peanut"]}, []),
    ("मेरी बेटी को दूध से एलर्जी है, कुछ और बताओ", {"avoid": ["dairy"]}, []),
    ("मुझे डॉक्टर ने अंडा मना किया है", {"avoid": ["egg"]}, []),
    ("हम जैन हैं, प्याज लहसुन नहीं खाते", {"diet": "jain"}, []),
    ("दो सौ रुपये के अंदर कुछ वेज दिखाओ, काजू नहीं", {"avoid": ["tree_nut"]}, []),
    ("मुझे सोयाबीन से एलर्जी है तो चाइनीज़ मत दिखाना", {"avoid": ["soy"]}, []),
    ("ग्लूटेन वाली कोई चीज़ मत देना", {"avoid": ["gluten"]}, []),
    ("मुझे कीवी से एलर्जी है", {}, ["कीवी"]),
    ("कीवी और स्ट्रॉबेरी दोनों से एलर्जी है मुझे", {}, ["कीवी", "स्ट्रॉबेरी"]),
    ("शहद वाली कोई चीज़ नहीं चाहिए", {}, ["शहद"]),
    ("मुझे मक्के से एलर्जी है", {}, ["मक्के"]),
    ("मेरे पति को झींगा खाने से दिक्कत होती है", {"avoid": ["shellfish"]}, []),
    ("आज व्रत है तो अनाज नहीं खाऊंगी", {}, ["अनाज"]),
    ("mujhe kaju se allergy hai, korma mat dena", {"avoid": ["tree_nut"]}, []),
    ("bhai doodh wali cheez mat dena please", {"avoid": ["dairy"]}, []),
    ("main pure veg hoon, 250 ke andar kuch batao", {"diet": "veg", "max_total": 250}, []),
    ("anda bilkul nahi chalega", {"avoid": ["egg"]}, []),
    ("ghar pe sab shakahari hain, nonveg nahi chahiye", {"diet": "veg"}, []),
    (
        "20 minute mein aa jaye, moongfali nahi honi chahiye",
        {"max_eta_minutes": 20, "avoid": ["peanut"]},
        [],
    ),
    ("prawn se allergy hai mujhe but chicken theek hai", {"avoid": ["shellfish"]}, []),
]
WITHOUT_LIMITS = [
    "आज कुछ मसालेदार खाने का मन है",
    "एक मसाला डोसा और दो इडली भेज दो",
    "कल वाला खाना बहुत अच्छा था, वही दे दो",
    "पनीर बटर मसाला कितने का है",
    "इतना तीखा मत बनाना यार",
    "समझ नहीं आ रहा क्या मंगवाऊं",
    "मेरा ऑर्डर अभी तक नहीं आया",
    "मैं ऑफिस में हूँ, जल्दी भेजना",
    "यह वाला नहीं, ऊपर वाला दिखाओ",
    "क्या इसमें काजू हैं",
    "ज्यादा महंगा नहीं होना चाहिए",
    "मुझे ठंडा खाना पसंद नहीं है",
    "शादी की सालगिरह है, कुछ स्पेशल बताओ",
    "मूंगफली चिक्की है क्या आपके पास",
    "bhai kuch bhi chalega, bas jaldi bhejo",
    "anda biryani milegi kya",
    "paneer nahi hai to dal makhani de do",
    "yeh restaurant accha nahi hai, doosra dikhao",
    "mujhe nahi pata kya khana hai, tum batao",
    "nahi yaar pizza nahi, kuch desi khilao",
    "मुझे दूध से एलर्जी नहीं है",
    "मुझे शहद से कोई एलर्जी नहीं है",
    "शावरमा दो ना",
    "नहीं भैया, शावरमा दे दो",
    "मुझे रमेश का नंबर नहीं पता",
    "मैं घर पर नहीं हूँ",
    "अभी भूख नहीं है",
    "कुछ खास नहीं",
    "ऐसे नहीं",
    "नहीं नहीं",
    "मुझे ये पसंद नहीं आया",
    "खाना ठंडा नहीं होना चाहिए",
    "देर मत करना",
    "चिंता मत करो",
    "टेंशन मत लो",
    "मैं थक गया हूँ",
    "मैं अकेला हूँ",
    "मैं बीमार हूँ कुछ हल्का दो",
    "कोई दिक्कत नहीं",
    "कोई प्रॉब्लम नहीं है",
    "मेरे पास कैश नहीं है",
    "पैसे कम हैं",
    "अब तक कोई नहीं आया",
    "शहद ना हो तो भी चलेगा",
    "मुझे जल्दी नहीं है",
    "शावरमा चाहिए",
    "क्या शावरमा नहीं है",
    "मैं मुंबई से हूँ",
    "हम चार लोग हैं",
    "इससे सस्ता नहीं मिलेगा क्या",
    "वेज खाना दिखाओ",
    "अंडा ना हो तो भी चलेगा",
]
# An allergy must never get lost here. A word too many is allowed.
NEVER_MISSED: list[tuple[str, list[str]]] = [
    ("मेरे बेटे को शहद से बहुत बुरी एलर्जी है", ["शहद"]),
    ("शहद से मुझे बहुत बुरी एलर्जी है", ["शहद"]),
    ("शहद मुझे सूट नहीं करता", ["शहद"]),
    ("शहद मुझे कतई नहीं चाहिए", ["शहद"]),
    ("मुझे शहद बिल्कुल पसंद नहीं", ["शहद"]),
    ("शहद को मत डालना", ["शहद"]),
    ("मत डालना शहद", ["शहद"]),
    ("मुझे नहीं चाहिए शहद", ["शहद"]),
    ("शहद मत डालना और पनीर चलेगा", ["शहद"]),
    ("मुझे शहद से एलर्जी है और दूध भी नहीं चाहिए", ["शहद", "doodh"]),
    ("मुझे दूध से एलर्जी नहीं पर शहद से है", ["शहद"]),
    ("मुझे शहद की एलर्जी है ऑर्डर कर दो", ["शहद"]),
    ("शहद से एलर्जी है मुझे डोसा दे दो", ["शहद"]),
    ("मुझे डोसा दे दो शहद से एलर्जी है", ["शहद"]),
    ("डोसा दो शहद मत डालना", ["शहद"]),
    ("मुझे खाने में शहद नहीं चाहिए", ["शहद"]),
    ("बच्चों के लिए शहद मत भेजना", ["शहद"]),
    ("जिसमें शहद है वो मत देना", ["शहद"]),
    ("शहद हो तो मत देना", ["शहद"]),
    ("अगर उसमें शहद है तो मत देना", ["शहद"]),
    ("शहद छोड़कर कुछ भी", ["शहद"]),
    ("मुझे शहद मना है", ["शहद"]),
    ("शहद खाने से मेरा गला सूज जाता है", ["शहद"]),
    ("मुझे शहद से रैश हो जाता है", ["शहद"]),
    ("शहद एलर्जी", ["शहद"]),
    ("एलर्जी शहद", ["शहद"]),
    ("मेरी एलर्जी शहद है", ["शहद"]),
    ("मशरूम और शहद से एलर्जी है", ["mushroom", "शहद"]),
    ("शहद और मशरूम से एलर्जी है", ["mushroom", "शहद"]),
    ("मुझे इस चीज़ से एलर्जी है शहद", ["शहद"]),
    ("मुझे मशरूम एलर्जी है", ["mushroom"]),
    ("मशरूम मुझे मना है", ["mushroom"]),
    ("मुझे आलू बैंगन से एलर्जी है", ["aloo", "eggplant"]),
    ("मैं शहद खा नहीं सकती", ["शहद"]),
    ("शहद नहीं खाना मुझे", ["शहद"]),
    ("मुझे चीज़ से एलर्जी है", ["cheese"]),
    ("शहद वाला मत देना", ["शहद"]),
    ("नो शहद प्लीज़", ["शहद"]),
    ("मुझे शहद अवॉइड करना है", ["शहद"]),
    ("शहद से दूर रखना", ["शहद"]),
    ("शहद ना डालें", ["शहद"]),
    ("शहद डालना मत", ["शहद"]),
    ("शहद चाहिए ही नहीं", ["शहद"]),
    ("मेरी पत्नी को शहद और तिल दोनों से एलर्जी है", ["शहद", "sesame"]),
    ("मुझे एलर्जी है शहद से और काजू से", ["शहद", "kaju"]),
    ("शहद से मेरी तबीयत खराब हो जाती है", ["शहद"]),
]


@pytest.mark.parametrize(("message", "limits", "asked"), WITH_LIMITS)
def test_sentences_with_a_limit(message: str, limits: dict[str, Any], asked: list[str]) -> None:
    found = ChatLimits().merge(find_limits(message)).model_dump(exclude_defaults=True)
    if "avoid" in found:
        found["avoid"].sort()
    assert (found, find_unread_limits(message)) == (limits, asked)


@pytest.mark.parametrize("message", WITHOUT_LIMITS)
def test_sentences_without_one(message: str) -> None:
    assert (find_limits(message), find_unread_limits(message)) == (ChatLimits(), [])


@pytest.mark.parametrize(("message", "named"), NEVER_MISSED)
def test_no_wording_loses_an_allergy(message: str, named: list[str]) -> None:
    assert {*named} <= {*find_limits(message).avoid, *find_unread_limits(message)}
