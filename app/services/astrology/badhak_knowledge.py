"""The whole Badhak document as short passages the AI can look up.

One passage per fact (each Lagna, each house, each house lord, the rules), each in
English, Bengali and Hindi, so a question in any of them finds the exact line. The
wording comes from the tables in `badhak.py`, so the AI and the Kundli page agree.
"""

from __future__ import annotations

from app.services.astrology.badhak import (
    _CARE,
    _KARAKA,
    _LOOK,
    _PLACED,
    _THEME,
    BADHAK_GEMS,
    SIGN_LORDS,
    SIGN_NAMES,
    badhak_house,
    badhak_lord,
)
from app.services.astrology.kundli_house_readings import PLANET_NAMES, Tri, _ord

SOURCE = "app/services/astrology/badhak_knowledge.py"

_KIND: tuple[Tri, ...] = (
    ("movable", "চর", "चर"),
    ("fixed", "স্থির", "स्थिर"),
    ("dual", "দ্বিস্বভাব", "द्विस्वभाव"),
)


def _lagna(asc: int) -> tuple[str, str]:
    house, lord = badhak_house(asc), badhak_lord(asc)
    sign, seat, kind = SIGN_NAMES[asc], SIGN_NAMES[(asc + house - 1) % 12], _KIND[asc % 3]
    name, stone, (mantra, day, gift) = PLANET_NAMES[lord], BADHAK_GEMS[lord], _CARE[lord]
    other = next((h for h in range(1, 13) if h != house and SIGN_LORDS[(asc + h - 1) % 12] == lord), None)
    also: Tri = ("", "", "")
    if other:
        o, t = _ord(other), _THEME[other - 1]
        also = (
            f" It also rules the {o[0]} house ({t[0]}).",
            f" এটি {o[1]} ঘরেরও অধিপতি ({t[1]})।",
            f" यह {o[2]} भाव का भी स्वामी है ({t[2]})।",
        )
    h, theme = _ord(house), _THEME[house - 1]
    title = f"Badhak planet for {sign[0]} Lagna is {lord} ({sign[1]} লগ্নের বাধক গ্রহ / {sign[2]} लग्न का बाधक ग्रह)"
    text = "\n".join(
        (
            f"{sign[0]} Lagna is a {kind[0]} sign, so its Badhak house is the {h[0]} ({seat[0]}: {theme[0]}) and its Badhak planet (Badhakesh) is {name[0]}.{also[0]} "
            f"With {sign[0]} Lagna never wear {stone[0]}; chant {mantra[0]} and give {gift[0]} on {day[0]} instead.",
            f"{sign[1]} লগ্ন {kind[1]} রাশি, তাই বাধক ঘর {h[1]} ({seat[1]}: {theme[1]}) এবং বাধক গ্রহ বা বাধকেশ {name[1]}।{also[1]} "
            f"{sign[1]} লগ্নে {stone[1]} পরবেন না; বদলে মন্ত্র জপ করুন ও {day[1]} {gift[1]} দান করুন।",
            f"{sign[2]} लग्न {kind[2]} राशि है, इसलिए बाधक स्थान {h[2]} भाव में है ({seat[2]}: {theme[2]}) और बाधक ग्रह यानी बाधकेश {name[2]} है।{also[2]} "
            f"{sign[2]} लग्न में {stone[2]} न पहनें; इसके बदले मंत्र जपें और {day[2]} को {gift[2]} दान करें।",
        )
    )
    return title, text


def _house(house: int) -> tuple[str, str]:
    o, text = _ord(house), _PLACED[house - 1]
    return (
        f"Badhak planet in the {o[0]} house (বাধকেশ {o[1]} ঘরে / बाधकेश {o[2]} भाव में)",
        f"When the Badhak planet (Badhakesh) sits in the {o[0]} house: {text[0]}.\n"
        f"বাধক গ্রহ বা বাধকেশ {o[1]} ঘরে থাকলে: {text[1]}।\n"
        f"बाधक ग्रह यानी बाधकेश {o[2]} भाव में हो तो: {text[2]}।",
    )


def _lord(house: int) -> tuple[str, str]:
    o, t = _ord(house), _THEME[house - 1]
    return (
        f"Badhak planet with the {o[0]} lord (বাধকেশ ও {o[1]} ঘরের অধিপতি / बाधकेश और {o[2]} भाव का स्वामी)",
        f"When the Badhak planet (Badhakesh) joins or is tied to the lord of the {o[0]} house, delay or pressure shows in {t[0]}.\n"
        f"বাধক গ্রহ বা বাধকেশের সঙ্গে {o[1]} ঘরের অধিপতির যোগ বা সম্পর্ক হলে দেরি বা চাপ আসে এই বিষয়ে: {t[1]}।\n"
        f"बाधक ग्रह यानी बाधकेश का {o[2]} भाव के स्वामी से योग या संबंध हो तो देरी या दबाव इन विषयों में आता है: {t[2]}।",
    )


def _planet(planet: str) -> tuple[str, str]:
    n, k = PLANET_NAMES[planet], _KARAKA[planet]
    look = _LOOK.get(planet)
    seen: Tri = (f" From another house: {look[0]}.", f" অন্য ঘর থেকে হলে: {look[1]}।", f" दूसरे भाव से हो तो: {look[2]}।") if look else ("", "", "")
    return (
        f"{planet} with or looking at the Badhak planet (বাধক গ্রহের সঙ্গে {n[1]} / बाधक ग्रह के साथ {n[2]})",
        f"{planet} sitting with the Badhak planet (Badhakesh) puts its own matters under strain: {k[0]}.{seen[0]}\n"
        f"বাধক গ্রহের সঙ্গে {n[1]} এক ঘরে থাকলে এর নিজের বিষয়ে চাপ পড়ে: {k[1]}।{seen[1]}\n"
        f"बाधक ग्रह के साथ {n[2]} एक भाव में हो तो इसके अपने विषयों पर दबाव आता है: {k[2]}।{seen[2]}",
    )


_RULES: tuple[tuple[str, str], ...] = (
    (
        "What is a Badhak planet or Badhakesh (বাধক গ্রহ কী / बाधक ग्रह क्या है)",
        "Every Lagna has one Badhak house, a place of delay and unusual obstacles; its ruler is the Badhak planet or Badhakesh. "
        "Movable Lagna (Aries, Cancer, Libra, Capricorn): 11th house. Fixed (Taurus, Leo, Scorpio, Aquarius): 9th. Dual (Gemini, Virgo, Sagittarius, Pisces): 7th. "
        "Everyone has one, so it is not a curse.\n"
        "প্রত্যেক লগ্নে একটি বাধক ঘর থাকে, দেরি ও বাধার জায়গা; তার অধিপতি বাধক গ্রহ বা বাধকেশ। চর লগ্নে ১১শ, স্থির লগ্নে ৯ম, দ্বিস্বভাব লগ্নে ৭ম ঘর। এটি সবারই থাকে, অভিশাপ নয়।\n"
        "हर लग्न का एक बाधक भाव होता है, देरी और रुकावट का स्थान; उसका स्वामी बाधक ग्रह या बाधकेश है। चर लग्न में 11वाँ, स्थिर में 9वाँ, द्विस्वभाव में 7वाँ भाव। यह सबकी कुंडली में होता है, कोई श्राप नहीं।",
    ),
    (
        "How to judge the Badhak planet: four rules (বাধক গ্রহ বিচারের ৪ নিয়ম / बाधक ग्रह के 4 नियम)",
        "1. The house where the Badhak planet sits sees delay or unusual events. 2. A planet sitting with it has its own matters disturbed. "
        "3. Planets that look at it change the result: helpful ones soften it, harsh ones add to it. 4. Its house, the houses it rules and its own matters become active in its Mahadasha or Antardasha.\n"
        "১. বাধক গ্রহ যে ঘরে বসে, সেখানে দেরি বা অস্বাভাবিক ঘটনা। ২. সঙ্গে থাকা গ্রহের বিষয়ে চাপ। ৩. যে গ্রহ দেখে, সে ফল বদলায়। ৪. নিজের মহাদশা বা অন্তর্দশায় এর বিষয় সক্রিয় হয়।\n"
        "1. बाधक ग्रह जिस भाव में बैठे वहाँ देरी या असामान्य घटना। 2. साथ बैठे ग्रह के विषयों पर दबाव। 3. जिसकी दृष्टि पड़े वह फल बदलता है। 4. अपनी महादशा या अंतर्दशा में इसके विषय सक्रिय होते हैं।",
    ),
    (
        "Badhak planet dasha: five things to check together (বাধকেশের দশা বিচার / बाधकेश की दशा का विचार)",
        "Never judge from the Badhak planet's Mahadasha alone. Check together: 1. where the Mahadasha lord sits; 2. how it relates to the Antardasha lord; "
        "3. every house the Badhak planet rules; 4. today's transit of Saturn and Jupiter; 5. whether events of the Badhak planet's own nature have begun.\n"
        "শুধু বাধকেশের মহাদশা দেখে সিদ্ধান্ত নেবেন না। একসঙ্গে দেখুন: মহাদশা স্বামীর অবস্থান, অন্তর্দশা স্বামীর সঙ্গে সম্পর্ক, বাধকেশ কোন কোন ঘরের অধিপতি, শনি ও বৃহস্পতির গোচর, এবং বাধকেশের নিজের বিষয়ের ঘটনা শুরু হয়েছে কি না।\n"
        "केवल बाधकेश की महादशा देखकर निर्णय न लें। साथ में देखें: महादशा स्वामी की स्थिति, अंतर्दशा स्वामी से संबंध, बाधकेश किन भावों का स्वामी है, शनि और गुरु का गोचर, और बाधकेश के विषयों की घटनाएँ शुरू हुई हैं या नहीं।",
    ),
    (
        "Never wear the Badhak planet's gemstone (বাধক গ্রহের রত্ন পরবেন না / बाधक ग्रह का रत्न न पहनें)",
        "Never wear the gemstone of the Badhak planet, even when it rules the 9th or 10th house. Aries and Taurus: no Blue Sapphire. Gemini and Virgo: no Yellow Sapphire. "
        "Cancer and Aquarius: no Diamond. Leo and Capricorn: no Red Coral. Libra: no Ruby. Scorpio: no Pearl. Sagittarius and Pisces: no Emerald.\n"
        "বাধক গ্রহের রত্ন পরবেন না। মেষ ও বৃষ: নীলা; মিথুন ও কন্যা: পোখরাজ; কর্কট ও কুম্ভ: হীরা; সিংহ ও মকর: প্রবাল; তুলা: চুনি; বৃশ্চিক: মুক্তা; ধনু ও মীন: পান্না নয়।\n"
        "बाधक ग्रह का रत्न न पहनें। मेष व वृषभ: नीलम; मिथुन व कन्या: पुखराज; कर्क व कुंभ: हीरा; सिंह व मकर: मूंगा; तुला: माणिक्य; वृश्चिक: मोती; धनु व मीन: पन्ना नहीं।",
    ),
)


def passages() -> list[tuple[str, str, str]]:
    """(title, text, source) for every fact in the client's Badhak document.

    The AI takes at most two passages from one source, so each kind is its own
    source; otherwise the general rules would crowd out the Lagna that was asked about.
    """
    groups = {
        SOURCE: _RULES,
        f"{SOURCE}#lagna": [_lagna(i) for i in range(12)],
        f"{SOURCE}#house": [_house(h) for h in range(1, 13)],
        f"{SOURCE}#lord": [_lord(h) for h in range(1, 13)],
        f"{SOURCE}#planet": [_planet(p) for p in _KARAKA],
    }
    return [(title, text, source) for source, items in groups.items() for title, text in items]
