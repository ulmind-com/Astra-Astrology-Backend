"""The words of the notifications, in English, Bangla and Hindi.

Every text here is ours. Warnings stay gentle: what to take slowly, never what
will go wrong, and nothing about death, illness or a marriage ending.
"""

from __future__ import annotations

from datetime import date, datetime

from app.services.push.person import Lang

T = dict[str, str]


def _t(en: str, bn: str, hi: str) -> T:
    return {"en": en, "bn": bn, "hi": hi}


# ------------------------------------------------------------ dates and times
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_MONTHS: dict[str, tuple[str, ...]] = {
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"),
    "bn": ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর",
           "নভেম্বর", "ডিসেম্বর"),
    "hi": ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"),
}  # fmt: skip
#: (from this hour, what the part of the day is called)
_PARTS = {
    "bn": ((0, "রাত"), (4, "ভোর"), (6, "সকাল"), (12, "দুপুর"), (16, "বিকেল"), (18, "সন্ধ্যা"), (20, "রাত")),
    "hi": ((0, "रात"), (4, "सुबह"), (12, "दोपहर"), (16, "शाम"), (20, "रात")),
}


def digits(value: object, lang: Lang) -> str:
    """Bangla has its own digits. Hindi keeps 1, 2, 3, as the client asked."""
    return str(value).translate(_BN_DIGITS) if lang == "bn" else str(value)


def on_date(day: date, lang: Lang, *, year: bool = False) -> str:
    text = f"{day.day} {_MONTHS[lang][day.month - 1]}" + (f" {day.year}" if year else "")
    return digits(text, lang)


def clock(moment: datetime, lang: Lang) -> str:
    hour, minute = moment.hour, moment.minute
    short = f"{hour % 12 or 12}:{minute:02d}"
    if lang == "en":
        return f"{short} {'AM' if hour < 12 else 'PM'}"
    part = [name for start, name in _PARTS[lang] if hour >= start][-1]
    return f"{part} {digits(short, lang)}"


_TODAY = _t("today", "আজ", "आज")


def span(start: datetime, end: datetime | None, today: date, lang: Lang) -> str:
    """A window of time. When any of it falls on another day, both sides name theirs.

    The day is a date, not "yesterday" or "tomorrow": "kal" means either.
    """

    def named(moment: datetime) -> str:
        day = _TODAY[lang] if moment.date() == today else on_date(moment.date(), lang)
        return f"{day}, {clock(moment, lang)}"

    if end is None:
        return clock(start, lang) if start.date() == today else named(start)
    if start.date() == end.date():
        first = clock(start, lang) if start.date() == today else named(start)
        last = clock(end, lang)
    else:
        first, last = named(start), named(end)
    return {
        "en": f"{first} to {last}",
        "bn": f"{first} থেকে {last}",
        "hi": f"{first} से {last}",
    }[lang]


# ------------------------------------------------------------- the daily note
DAILY_TITLES: tuple[T, ...] = (
    _t("How will your day go, {sign}?", "আপনার {sign} রাশির দিনটি আজ কেমন যাবে?", "आपकी {sign} राशि का आज का दिन कैसा रहेगा?"),
    _t("Today for you, {sign}", "{sign} রাশি: আজ আপনার দিন কেমন কাটবে?", "{sign} राशि: आज आपका दिन कैसा बीतेगा?"),
    _t("Your {sign} horoscope for today", "আজকের রাশিফল: আপনার {sign} রাশি", "आज का राशिफल: आपकी {sign} राशि"),
)  # fmt: skip

#: By the house the Moon is in today, counted from the Moon sign.
DAILY_LINES: dict[int, T] = {
    1: _t(
        "The Moon is in your own sign: energy and feelings both run high. Start something good, and decide calmly.",
        "চাঁদ আজ আপনার নিজের রাশিতে। উৎসাহ ও আবেগ দুই-ই বেশি থাকবে; ভালো কাজ শুরু করুন, সিদ্ধান্ত নিন শান্ত মনে।",
        "चंद्रमा आज आपकी अपनी राशि में है। उत्साह और भावनाएं दोनों तेज़ रहेंगी; अच्छा काम शुरू करें, निर्णय शांत मन से लें।",
    ),
    2: _t(
        "A good day to plan money and talk things over with family. Kind words will help you most.",
        "টাকাপয়সার হিসাব ও পরিবারের সঙ্গে কথা বলার ভালো দিন। মিষ্টি কথাই আজ বেশি কাজে দেবে।",
        "पैसों की योजना और परिवार से बातचीत के लिए अच्छा दिन है। मीठे बोल आज सबसे ज़्यादा काम आएंगे।",
    ),
    3: _t(
        "Courage is with you today. Good for calls, short trips and the work you have been putting off.",
        "আজ সাহস আপনার সঙ্গে। ফোন, ছোট যাত্রা বা ফেলে রাখা কাজ সেরে ফেলার ভালো দিন।",
        "आज साहस आपके साथ है। बातचीत, छोटी यात्रा और टाले हुए काम निपटाने के लिए अच्छा दिन है।",
    ),
    4: _t(
        "The mind may be a little tender today. Give time to home and rest, and let small worries pass.",
        "মন আজ একটু নরম থাকতে পারে। ঘর ও বিশ্রামকে সময় দিন, ছোট দুশ্চিন্তা ধরে রাখবেন না।",
        "मन आज थोड़ा भावुक रह सकता है। घर और आराम को समय दें, छोटी चिंताओं को जाने दें।",
    ),
    5: _t(
        "Ideas come easily today. Good for study, creative work and time with the people you love.",
        "আজ মাথায় ভালো ভাবনা আসবে। পড়াশোনা, সৃজনশীল কাজ ও প্রিয়জনের সঙ্গে সময় কাটানোর দিন।",
        "आज अच्छे विचार आएंगे। पढ़ाई, रचनात्मक काम और अपनों के साथ समय बिताने का दिन है।",
    ),
    6: _t(
        "A strong day for clearing pending work and facing competition. Steady effort pays.",
        "জমে থাকা কাজ শেষ করা ও প্রতিযোগিতায় নামার জোরালো দিন। নিয়ম মেনে চললে ফল পাবেন।",
        "रुके काम निपटाने और प्रतियोगिता का सामना करने के लिए मज़बूत दिन है। नियम से चलेंगे तो फल मिलेगा।",
    ),
    7: _t(
        "Good for your partner, partnerships and meeting people. Working together goes further today.",
        "সঙ্গী, অংশীদারি ও মানুষের সঙ্গে দেখা করার ভালো দিন। একসঙ্গে করা কাজ আজ বেশি এগোবে।",
        "जीवनसाथी, साझेदारी और लोगों से मिलने के लिए अच्छा दिन है। मिलकर किया काम आज ज़्यादा आगे बढ़ेगा।",
    ),
    8: _t(
        "A day to go gently. Keep big decisions and arguments for later; prayer and rest suit it well.",
        "আজ ধীরে চলার দিন। বড় সিদ্ধান্ত ও তর্ক পরে রাখুন; প্রার্থনা ও বিশ্রাম আজ ভালো।",
        "आज धीरे चलने का दिन है। बड़े निर्णय और बहस बाद के लिए रखें; प्रार्थना और आराम आज अच्छे हैं।",
    ),
    9: _t(
        "Fortune leans your way. Good for elders' advice, worship and long-term plans.",
        "ভাগ্য আজ আপনার দিকে। গুরুজনের পরামর্শ, পূজা ও দীর্ঘদিনের পরিকল্পনার ভালো দিন।",
        "भाग्य आज आपकी ओर है। बड़ों की सलाह, पूजा और लंबी योजनाओं के लिए अच्छा दिन है।",
    ),
    10: _t(
        "Your work can be noticed today. Take the lead and finish what matters most first.",
        "আজ আপনার কাজ চোখে পড়তে পারে। দায়িত্ব নিন, সবচেয়ে জরুরি কাজটা আগে শেষ করুন।",
        "आज आपके काम पर ध्यान जा सकता है। ज़िम्मेदारी लें और सबसे ज़रूरी काम पहले पूरा करें।",
    ),
    11: _t(
        "One of the Moon's best places for you. Good for income, friends and asking for what you want.",
        "চাঁদ আজ আপনার জন্য খুব ভালো জায়গায়। আয়, বন্ধু ও মনের ইচ্ছা নিয়ে এগোনোর ভালো দিন।",
        "चंद्रमा आज आपके लिए बहुत अच्छे स्थान पर है। आय, मित्रों और मन की इच्छा पर आगे बढ़ने का अच्छा दिन है।",
    ),
    12: _t(
        "Watch spending today and sleep on time. Quiet work and prayer go well.",
        "আজ খরচে নজর রাখুন ও সময়মতো ঘুমোন। নিরিবিলি কাজ ও প্রার্থনা ভালো হবে।",
        "आज खर्च पर नज़र रखें और समय पर सोएं। शांत काम और प्रार्थना अच्छे रहेंगे।",
    ),
}
STAR_GOOD = _t(
    "From your birth star {star}, today is favourable.",
    "আপনার জন্মনক্ষত্র {star} থেকে আজকের দিনটি অনুকূল।",
    "आपके जन्म नक्षत्र {star} से आज का दिन अनुकूल है।",
)
STAR_SLOW = _t(
    "From your birth star {star}, take big decisions slowly today.",
    "আপনার জন্মনক্ষত্র {star} অনুযায়ী আজ বড় সিদ্ধান্তে একটু সময় নিন।",
    "आपके जन्म नक्षत्र {star} के अनुसार आज बड़े निर्णयों में थोड़ा समय लें।",
)
LUCKY = _t(
    "Lucky colour: {colour} · Number: {number}",
    "শুভ রং: {colour} · শুভ সংখ্যা: {number}",
    "शुभ रंग: {colour} · शुभ अंक: {number}",
)
LUCKY_TIME = _t("Good time: {span}", "শুভ সময়: {span}", "शुभ समय: {span}")

# For a person whose Moon sign is not known.
OPEN_TITLE = _t("Today's horoscope is ready", "আজকের রাশিফল দেখে নিন", "आज का राशिफल देखें")
OPEN_LINE = _t(
    "The Moon is in {sign} today. See how the day looks for your sign.",
    "চাঁদ আজ {sign} রাশিতে। আপনার রাশির দিনটি কেমন যাবে দেখুন।",
    "चंद्रमा आज {sign} राशि में है। देखिए आपकी राशि का दिन कैसा रहेगा।",
)
ASK_DETAILS = _t(
    "Add your birth details to get your own sign here every day.",
    "জন্ম তথ্য দিলে রোজ এখানে আপনার নিজের রাশির কথা জানাব।",
    "जन्म विवरण जोड़ें, तो रोज़ यहां आपकी अपनी राशि की बात बताएंगे।",
)
ASK_TIME = _t(
    "The Moon changed sign on the day you were born. Add your birth time to know your sign for certain.",
    "আপনার জন্মের দিনে চাঁদ রাশি বদলেছিল। নিজের রাশি নিশ্চিত জানতে জন্মের সময়টি দিন।",
    "आपके जन्म के दिन चंद्रमा ने राशि बदली थी। अपनी राशि पक्की जानने के लिए जन्म का समय जोड़ें।",
)

# ---------------------------------------------------------------- holy days
HOLY_TITLE = _t("Today is {name}", "আজ {name}", "आज {name}")
#: In this order; "needs place" ones hang on the local sunrise.
TIME_LABELS: dict[str, T] = {
    "eclipse": _t("Eclipse", "গ্রহণ", "ग्रहण"),
    "sutak": _t("Sutak", "সূতক", "सूतक"),
    "tithi": _t("Tithi", "তিথি", "तिथि"),
    "ingress": _t("Sankranti", "সংক্রান্তির ক্ষণ", "संक्रांति का क्षण"),
    "punya": _t("Punya kaal", "পুণ্যকাল", "पुण्यकाल"),
    "puja": _t("Puja time", "পূজার সময়", "पूजा का समय"),
    "parana": _t("Break the fast", "পারণ", "पारण"),
}
ANYWHERE = frozenset({"tithi", "ingress"})
DO_TODAY = _t("Today: {what}", "আজ করুন: {what}", "आज करें: {what}")
ALSO_TODAY = _t("Also today: {names}", "আজ আরও আছে: {names}", "आज यह भी है: {names}")
HOLY_GOOD = _t(
    "The Moon also favours your {sign} sign today.",
    "চাঁদও আজ আপনার {sign} রাশির অনুকূলে।",
    "चंद्रमा भी आज आपकी {sign} राशि के अनुकूल है।",
)
HOLY_QUIET = _t(
    "For your {sign} sign, worship and charity suit today better than new ventures.",
    "আপনার {sign} রাশির জন্য আজ নতুন কাজের চেয়ে পূজা ও দান বেশি ভালো।",
    "आपकी {sign} राशि के लिए आज नए काम से ज़्यादा पूजा और दान अच्छे हैं।",
)

# ----------------------------------------------------------------- own chart
EASY_REMEDY = _t("Simple remedy: {what}", "সহজ উপায়: {what}", "सरल उपाय: {what}")
DASHA_TITLES: dict[str, T] = {
    "md": _t("Your {planet} Mahadasha begins today", "আজ থেকে আপনার {planet} মহাদশা শুরু", "आज से आपकी {planet} महादशा शुरू"),
    "ad": _t("Your {planet} Antardasha begins today", "আজ থেকে আপনার {planet} অন্তর্দশা শুরু", "आज से आपकी {planet} अंतर्दशा शुरू"),
    "pd": _t("Your {planet} Pratyantardasha begins today", "আজ থেকে আপনার {planet} প্রত্যন্তর্দশা শুরু", "आज से आपकी {planet} प्रत्यंतर्दशा शुरू"),
}  # fmt: skip
DASHA_UNTIL = _t(
    "It runs until {end}. See what it means for you.",
    "চলবে {end} পর্যন্ত। আপনার জন্য এর অর্থ কী, দেখে নিন।",
    "यह {end} तक चलेगी। आपके लिए इसका अर्थ देखें।",
)
DASHA_WITHIN = _t(
    "It runs until {end}, within your {planet} Mahadasha.",
    "চলবে {end} পর্যন্ত, আপনার {planet} মহাদশার মধ্যে।",
    "यह {end} तक चलेगी, आपकी {planet} महादशा के भीतर।",
)
MOVE_TITLE = _t(
    "{planet} enters {sign} today",
    "আজ {planet} {sign} রাশিতে প্রবেশ করছে",
    "आज {planet} {sign} राशि में प्रवेश कर रहा है",
)
MOVE_GOOD = _t(
    "For your {own} sign this is a helpful place: {area}.",
    "আপনার {own} রাশির জন্য জায়গাটি সহায়ক: {area}।",
    "आपकी {own} राशि के लिए यह स्थान सहायक है: {area}।",
)
MOVE_SLOW = _t(
    "For your {own} sign it asks for patience here: {area}.",
    "আপনার {own} রাশির জন্য এখানে একটু ধৈর্য দরকার: {area}।",
    "आपकी {own} राशि के लिए यहां थोड़ा धैर्य चाहिए: {area}।",
)
SADE_SATI: dict[int, T] = {
    12: _t("This is the first phase of Sade Sati: simple living and steady work carry you well.",
           "এটি সাড়ে সাতির প্রথম পর্ব: সংযম ও নিয়মিত পরিশ্রমই এখন সবচেয়ে বড় ভরসা।",
           "यह साढ़े साती का पहला चरण है: सादगी और नियमित मेहनत ही अब सबसे बड़ा सहारा है।"),
    1: _t("This is the middle phase of Sade Sati: look after yourself and take one step at a time.",
          "এটি সাড়ে সাতির মধ্য পর্ব: নিজের যত্ন নিন, এক পা এক পা করে এগোন।",
          "यह साढ़े साती का मध्य चरण है: अपना ध्यान रखें और एक-एक कदम बढ़ें।"),
    2: _t("This is the last phase of Sade Sati: save money and speak gently.",
          "এটি সাড়ে সাতির শেষ পর্ব: সঞ্চয় করুন ও কথা বলুন নরম করে।",
          "यह साढ़े साती का अंतिम चरण है: बचत करें और नरमी से बोलें।"),
    4: _t("This is a Shani Dhaiya: give home and rest their time.",
          "এটি শনির ঢাইয়া: ঘর ও বিশ্রামকে সময় দিন।",
          "यह शनि की ढैया है: घर और आराम को समय दें।"),
    8: _t("This is a Shani Dhaiya: avoid haste and keep to your routine.",
          "এটি শনির ঢাইয়া: তাড়াহুড়ো এড়িয়ে নিয়মে চলুন।",
          "यह शनि की ढैया है: जल्दबाज़ी से बचें और नियम से चलें।"),
}  # fmt: skip
AREAS: dict[int, T] = {
    1: _t("yourself and your routine", "নিজের শরীর-মন ও রোজকার নিয়ম", "आप स्वयं और आपकी दिनचर्या"),
    2: _t("money and family", "টাকাপয়সা ও পরিবার", "धन और परिवार"),
    3: _t("courage and effort", "সাহস ও উদ্যোগ", "साहस और प्रयास"),
    4: _t("home and peace of mind", "ঘর ও মনের শান্তি", "घर और मन की शांति"),
    5: _t("learning and creativity", "পড়াশোনা ও সৃজনশীলতা", "पढ़ाई और रचनात्मकता"),
    6: _t("daily work and competition", "রোজকার কাজ ও প্রতিযোগিতা", "रोज़ का काम और प्रतियोगिता"),
    7: _t("your partner and partnerships", "জীবনসঙ্গী ও অংশীদারি", "जीवनसाथी और साझेदारी"),
    8: _t("sudden changes", "হঠাৎ বদল", "अचानक बदलाव"),
    9: _t("fortune and faith", "ভাগ্য ও ধর্ম", "भाग्य और धर्म"),
    10: _t("work and position", "কাজ ও পদমর্যাদা", "काम और पद"),
    11: _t("income and wishes", "আয় ও ইচ্ছাপূরণ", "आय और इच्छाएं"),
    12: _t("spending and rest", "খরচ ও বিশ্রাম", "खर्च और आराम"),
}
ASHTAMA_TITLE = _t(
    "Chandrashtama begins for {sign} today",
    "আজ থেকে {sign} রাশির চন্দ্রাষ্টম",
    "आज से {sign} राशि का चंद्राष्टम",
)
ASHTAMA_LINE = _t(
    "The Moon is in the 8th sign from yours: {span}. Take it slowly, leave big decisions and arguments for later. "
    "It passes by itself.",
    "চাঁদ থাকবে আপনার রাশি থেকে অষ্টমে: {span}। এই সময় ধীরে চলুন, বড় সিদ্ধান্ত ও তর্ক পরে রাখুন। "
    "এটি নিজে থেকেই কেটে যায়।",
    "चंद्रमा आपकी राशि से अष्टम में रहेगा: {span}। इस समय धीरे चलें, बड़े निर्णय और बहस बाद के लिए रखें। "
    "यह अपने आप बीत जाता है।",
)
STAR_DAY_TITLE = _t(
    "The Moon is in your birth star {star} today",
    "আজ চাঁদ আপনার জন্মনক্ষত্রে: {star}",
    "चंद्रमा आज आपके जन्म नक्षत्र {star} में है",
)
STAR_DAY_LINE = _t(
    "It comes about once in 27 days: {span}. A good time for your own prayer, charity and elders' blessings; "
    "start risky new things another day.",
    "প্রায় ২৭ দিনে একবার আসে: {span}। নিজের ইষ্টপূজা, দান ও গুরুজনের আশীর্বাদ নেওয়ার ভালো সময়; "
    "ঝুঁকির নতুন কাজ অন্য দিনে রাখুন।",
    "यह लगभग 27 दिन में एक बार आता है: {span}। अपनी पूजा, दान और बड़ों के आशीर्वाद का अच्छा समय है; "
    "जोखिम वाले नए काम किसी और दिन रखें।",
)
REMEDY_DAY_TITLE = _t(
    "{day}: a good day for your {planet} remedy",
    "আজ {day}: আপনার {planet} গ্রহের উপায় করার ভালো দিন",
    "आज {day}: आपके {planet} ग्रह के उपाय का अच्छा दिन",
)
REMEDY_DAY_LINE = _t(
    "{planet} is the lord of your running Antardasha.",
    "আপনার এখন {planet} অন্তর্দশা চলছে।",
    "आपकी अभी {planet} अंतर्दशा चल रही है।",
)
