"""Lal Kitab rule tables, each one traced to its source.

Every table here is data, not code, so a reviewer can check it line by line
against the book. The source for the framework rules is the English
translation of the 1952 Lal Kitab by Pt. Beni Madhav Goswami and
Pt. Laxmi Kant Vashisth ("Lal Kitab (Red Book of Astrology) with remedies").
Page numbers below are that book's printed page numbers. The house-wise
remedies and precautions come from the client's own documents and live in
lal_kitab_data.py; nothing here replaces them.

Conventions used across the module:
* Houses are numbered 1-12 with the Ascendant as house 1. Signs play no part
  in Lal Kitab: house 1 is treated as Aries, house 2 as Taurus, and so on
  (Goswami p.87 "Chart of Mutual Relationship, Lordship ...").
* Planet ids are the lowercase English names used everywhere else in the app.
"""

from __future__ import annotations

PLANETS: tuple[str, ...] = (
    "sun",
    "moon",
    "mars",
    "mercury",
    "jupiter",
    "venus",
    "saturn",
    "rahu",
    "ketu",
)

PLANET_NAMES: dict[str, dict[str, str]] = {
    "sun": {"en": "Sun", "bn": "সূর্য", "hi": "सूर्य"},
    "moon": {"en": "Moon", "bn": "চন্দ্র", "hi": "चन्द्र"},
    "mars": {"en": "Mars", "bn": "মঙ্গল", "hi": "मंगल"},
    "mercury": {"en": "Mercury", "bn": "বুধ", "hi": "बुध"},
    "jupiter": {"en": "Jupiter", "bn": "বৃহস্পতি", "hi": "बृहस्पति"},
    "venus": {"en": "Venus", "bn": "শুক্র", "hi": "शुक्र"},
    "saturn": {"en": "Saturn", "bn": "শনি", "hi": "शनि"},
    "rahu": {"en": "Rahu", "bn": "রাহু", "hi": "राहु"},
    "ketu": {"en": "Ketu", "bn": "কেতু", "hi": "केतु"},
}

# ------------------------------------------------------------------ Pakka ghar
# Goswami p.69 "Fixed H. of Planets" (a): H1 Sun, H2 Jupiter, H3 Mars, H4 Moon,
# H5 Jupiter, H6 Ketu, H7 Venus and Mercury, H8 Mars and Saturn, H9 Jupiter,
# H10 Saturn, H11 Jupiter, H12 Rahu. (b) adds that Mercury shares No.6 with
# Ketu and Jupiter shares No.12 with Rahu. The first house in each tuple is the
# planet's main pakka ghar as Lal Kitab practice names it.
FIXED_HOUSES: dict[str, tuple[int, ...]] = {
    "sun": (1,),
    "moon": (4,),
    "mars": (3, 8),
    "mercury": (7, 6),
    "jupiter": (2, 5, 9, 11, 12),
    "venus": (7,),
    "saturn": (8, 10),
    "rahu": (12,),
    "ketu": (6,),
}

# House lord when house 1 is read as Aries (p.87, column "Ruling Planet").
HOUSE_SIGN_LORD: dict[int, str] = {
    1: "mars",
    2: "venus",
    3: "mercury",
    4: "moon",
    5: "sun",
    6: "mercury",
    7: "venus",
    8: "mars",
    9: "jupiter",
    10: "saturn",
    11: "saturn",
    12: "jupiter",
}

# ------------------------------------------------------- Exalted / debilitated
# p.87 chart, columns "Planet of exaltation" and "Planet of debilitation".
# Notes on p.88: nothing is debilitated in H2, nothing is exalted or
# debilitated in H5 or H11, and nothing is exalted in H8.
EXALTED_IN: dict[str, tuple[int, ...]] = {
    "sun": (1,),
    "moon": (2,),
    "mars": (10,),
    "mercury": (6,),
    "jupiter": (4,),
    "venus": (12,),
    "saturn": (7,),
    "rahu": (3, 6),
    "ketu": (9, 12),
}
DEBILITATED_IN: dict[str, tuple[int, ...]] = {
    "sun": (7,),
    "moon": (8,),
    "mars": (4,),
    "mercury": (12,),
    "jupiter": (10,),
    "venus": (6,),
    "saturn": (1,),
    "rahu": (9, 12),
    "ketu": (3, 6),
}

# ------------------------------------------------------ Friendship and enmity
# p.71 table 12 "Mutual Friendship and Enmity of Planets". Each row is read
# from the point of view of the planet that names it, so the relation can be
# one-sided (p.71-72 note i: Moon and Venus are even, but Venus counts Moon an
# enemy, and so on).
# Saturn's printed enemy cell shows only Moon; Sun and Mars are added because
# the same book says "Sun is enemy of Saturn" (p.70 §9) and "Saturn is
# inimical to Mars" (p.71 note i).
# Moon's enemy cell reads "Full eclipse with Ketu, partial eclipse with
# Rahu", and Sun's "full eclipse with Rahu, partial eclipse with Ketu"; Ketu's
# own row calls Sun even, so Sun-Ketu stays even and is marked as an eclipse.
RELATIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "jupiter": {
        "friends": ("sun", "mars", "moon"),
        "even": ("rahu", "ketu", "saturn"),
        "enemies": ("venus", "mercury"),
    },
    "sun": {
        "friends": ("jupiter", "mars", "moon"),
        "even": ("mercury", "ketu"),
        "enemies": ("venus", "saturn", "rahu"),
    },
    "moon": {
        "friends": ("sun", "mercury"),
        "even": ("venus", "saturn", "mars", "jupiter"),
        "enemies": ("ketu", "rahu"),
    },
    "venus": {
        "friends": ("saturn", "mercury", "ketu"),
        "even": ("mars", "jupiter"),
        "enemies": ("sun", "moon", "rahu"),
    },
    "mars": {
        "friends": ("sun", "moon", "jupiter"),
        "even": ("venus", "saturn", "rahu"),
        "enemies": ("mercury", "ketu"),
    },
    "mercury": {
        "friends": ("sun", "venus", "rahu"),
        "even": ("saturn", "ketu", "mars", "jupiter"),
        "enemies": ("moon",),
    },
    "saturn": {
        "friends": ("mercury", "venus", "rahu"),
        "even": ("ketu", "jupiter"),
        "enemies": ("moon", "sun", "mars"),
    },
    "rahu": {
        "friends": ("mercury", "saturn", "ketu"),
        "even": ("jupiter", "moon"),
        "enemies": ("sun", "venus", "mars"),
    },
    "ketu": {
        "friends": ("venus", "rahu"),
        "even": ("jupiter", "saturn", "mercury", "sun"),
        "enemies": ("moon", "mars"),
    },
}

# Eclipses named in the same table (p.71).
ECLIPSES: dict[frozenset[str], str] = {
    frozenset({"sun", "rahu"}): "full",
    frozenset({"sun", "ketu"}): "partial",
    frozenset({"moon", "ketu"}): "full",
    frozenset({"moon", "rahu"}): "partial",
}

# --------------------------------------------------------------------- Aspects
# p.118-121 "Planetary Aspect". Arrows start from H1, 2, 3, 4, 5, 6 and 8 and
# end in H7, 6, 9 and 11, 10, 9, 12 and 2. Strength follows the house the
# aspect comes from: 1, 4, 7, 10 full (100%); 3, 5, 9, 11 half (50%);
# 2, 6, 8, 12 a quarter (25%) - except that No.8 "aspects H.No.2 with 100%
# aspect" from behind (p.121). An aspect works one way only: the aspecting
# planet affects the aspected one, never the reverse.
ASPECTS: tuple[tuple[int, int, int], ...] = (
    (1, 7, 100),
    (2, 6, 25),
    (3, 9, 50),
    (3, 11, 50),
    (4, 10, 100),
    (5, 9, 50),
    (6, 12, 25),
    (8, 2, 100),
)

# ----------------------------------------------- House-to-house relationships
# p.125-127. Each is "the house N-th from this one", counted inclusively.
# Mutual assistance (Yog Drishti, 1 to 5): planets help the planets 5th from
# them, friends or not. Confrontation (Takkar, 1 to 8): planets 8th from each
# other harm each other, friends or not. Foundation (1 to 9): planets 9th
# from each other support each other. Deception (1 to 10): the 10th from a
# house decides whether its result doubles for good or ill.
HOUSE_RELATIONS: dict[str, int] = {
    "mutual_assistance": 5,
    "confrontation": 8,
    "foundation": 9,
    "deception": 10,
}

# ------------------------------------------------- Dormant houses and planets
# p.115-116 "Dormant Fixed Houses or Dormant Planets". The planet that wakes
# each dormant house. The same planets appear as "Fate raising" in the p.87
# chart.
HOUSE_AWAKENER: dict[int, str] = {
    1: "mars",
    2: "moon",
    3: "mercury",
    4: "moon",
    5: "sun",
    6: "rahu",
    7: "venus",
    8: "moon",
    9: "jupiter",
    10: "saturn",
    11: "jupiter",
    12: "ketu",
}

# "If there is no planet in house A, the planets of house B would be dormant."
# Each entry is (blank house, dormant house, page).
BLANK_HOUSE_MAKES_DORMANT: tuple[tuple[int, int, str], ...] = (
    (10, 2, "p.117"),  # "If there is no planet in H.No.10 - planets of H.No.02 would be dormant"
    (2, 10, "p.117"),  # "If there is no planet in H.No.02 - planets of H.No.10 would be dormant"
    (2, 9, "p.117"),  # "If there is no planet in H.No.02 - planets of H.No.09 would be dormant"
    (6, 2, "p.101"),  # "If No.6 is blank, planets of No.2, and 12 remain dormant"
    (6, 12, "p.101"),
    (1, 7, "p.102"),  # "If No.1 is blank, No.7 becomes dormant"
    (
        7,
        2,
        "p.94",
    ),  # Fixed house 2: a planet in the 2nd "if H.No.7 in Chart is blank, it becomes dormant"
)

# ----------------------------------------------------------------------- Debts
# p.134-135 "Kinds of Debts / Placement of Planets / Symptoms of Debts", with
# p.136 "Second Degree Debt" for the enemy lists. A debt shows when any of
# the listed planets sits in any of the listed houses (the houses of the
# planet whose root is cut). Debts are read from the birth chart only; the
# annual chart "would have no concern with it" (p.137).
# Father's debt: the table names Venus and Mercury; p.132 adds Rahu ("Rahu is
# considered as the silencer of Jupiter ... it would reflect burden of
# Father's Debt"). Self debt: p.136 names Venus, Rahu and Ketu in No.5.
# Debt to Gods: p.135 names Moon, p.136 names Moon and Mars in No.6.
DEBTS: tuple[dict, ...] = (
    {
        "id": "pitri",
        "root": "jupiter",
        "houses": (2, 5, 9, 12),
        "planets": ("venus", "mercury", "rahu"),
        "source": "p.132, p.134",
        "name": {"en": "Father's debt (Pitri Rin)", "bn": "পিতৃ ঋণ", "hi": "पितृ ऋण"},
        "remedy": {
            "en": "Collect one rupee from every blood relative and give the whole sum to a temple on a single day. Look after any temple or peepal tree near the family house.",
            "bn": "রক্তের সম্পর্কের প্রত্যেক সদস্যের কাছ থেকে এক টাকা করে নিয়ে একই দিনে সব টাকা মন্দিরে দান করুন। বাড়ির কাছের মন্দির বা অশ্বত্থ গাছের যত্ন নিন।",
            "hi": "खून के रिश्ते वाले हर सदस्य से एक रुपया लेकर पूरी राशि एक ही दिन मंदिर में दान करें। घर के पास के मंदिर या पीपल की सेवा करें।",
        },
    },
    {
        "id": "swa",
        "root": "sun",
        "houses": (5,),
        "planets": ("venus", "rahu", "ketu"),
        "source": "p.134, p.136",
        "name": {"en": "Self debt (Swa Rin)", "bn": "স্ব ঋণ", "hi": "स्व ऋण"},
        "remedy": {
            "en": "Hold a yagna (havan) paid for in equal shares by every blood relative.",
            "bn": "রক্তের সম্পর্কের সবাই সমান ভাগে খরচ দিয়ে একটি যজ্ঞ (হবন) করান।",
            "hi": "खून के रिश्ते वाले सभी सदस्यों के बराबर हिस्से से एक यज्ञ (हवन) कराएँ।",
        },
    },
    {
        "id": "matri",
        "root": "moon",
        "houses": (4,),
        "planets": ("ketu",),
        "source": "p.134, p.136",
        "name": {"en": "Mother's debt (Matri Rin)", "bn": "মাতৃ ঋণ", "hi": "मातृ ऋण"},
        "remedy": {
            "en": "Take an equal piece of silver from every blood relative and put it all into a flowing river on the same day.",
            "bn": "রক্তের সম্পর্কের প্রত্যেকের কাছ থেকে সমান পরিমাণ রুপো নিয়ে একই দিনে বহতা নদীতে ভাসিয়ে দিন।",
            "hi": "खून के रिश्ते वाले हर सदस्य से बराबर चाँदी लेकर एक ही दिन बहती नदी में प्रवाहित करें।",
        },
    },
    {
        "id": "stri",
        "root": "venus",
        "houses": (2, 7),
        "planets": ("sun", "rahu", "moon"),
        "source": "p.134, p.136",
        "name": {"en": "Debt to wife (Stri Rin)", "bn": "স্ত্রী ঋণ", "hi": "स्त्री ऋण"},
        "remedy": {
            "en": "Feed 100 healthy cows on one day, the cost shared equally by the whole family.",
            "bn": "পরিবারের সবাই সমান ভাগে খরচ দিয়ে একই দিনে ১০০টি সুস্থ গরুকে খাওয়ান।",
            "hi": "पूरे परिवार के बराबर खर्च से एक ही दिन 100 स्वस्थ गायों को भोजन कराएँ।",
        },
    },
    {
        "id": "bandhu",
        "root": "mars",
        "houses": (1, 8),
        "planets": ("mercury", "ketu"),
        "source": "p.134, p.136",
        "name": {"en": "Debt to relatives (Bandhu Rin)", "bn": "আত্মীয় ঋণ", "hi": "संबंधी ऋण"},
        "remedy": {
            "en": "Collect one rupee from every family member and give it to a physician or craftsman to do some work free of charge for others.",
            "bn": "পরিবারের প্রত্যেকের কাছ থেকে এক টাকা করে নিয়ে কোনো চিকিৎসক বা কারিগরকে দিন, যাতে তিনি অন্যদের জন্য বিনা পয়সায় কাজ করেন।",
            "hi": "परिवार के हर सदस्य से एक रुपया लेकर किसी वैद्य या कारीगर को दें, ताकि वह दूसरों का कुछ काम मुफ़्त करे।",
        },
    },
    {
        "id": "behen",
        "root": "mercury",
        "houses": (3, 6),
        "planets": ("moon",),
        "source": "p.135, p.136",
        "name": {"en": "Debt to daughter or sister", "bn": "বোন ও কন্যা ঋণ", "hi": "बहन-बेटी ऋण"},
        "remedy": {
            "en": "Take one yellow cowrie from every blood relative, burn them to ash and put the ash into a river on the same day.",
            "bn": "রক্তের সম্পর্কের প্রত্যেকের কাছ থেকে একটি হলুদ কড়ি নিয়ে পুড়িয়ে ছাই করুন এবং একই দিনে নদীতে ভাসিয়ে দিন।",
            "hi": "खून के रिश्ते वाले हर सदस्य से एक पीली कौड़ी लेकर जलाकर राख करें और उसी दिन नदी में प्रवाहित करें।",
        },
    },
    {
        "id": "nirdayi",
        "root": "saturn",
        "houses": (10, 11),
        "planets": ("sun", "moon", "mars"),
        "source": "p.135, p.136",
        "name": {"en": "Atrocious debt (Nirdayi Rin)", "bn": "নির্দয় ঋণ", "hi": "निर्दयी ऋण"},
        "remedy": {
            "en": "Feed 100 fish in different places, or 100 labourers, on one day at the whole family's equal expense.",
            "bn": "পরিবারের সবার সমান খরচে একই দিনে বিভিন্ন জায়গায় ১০০টি মাছকে, অথবা ১০০ জন শ্রমিককে খাওয়ান।",
            "hi": "पूरे परिवार के बराबर खर्च से एक ही दिन अलग-अलग जगह 100 मछलियों को, या 100 मज़दूरों को भोजन दें।",
        },
    },
    {
        "id": "ajanma",
        "root": "rahu",
        "houses": (12,),
        "planets": ("sun", "venus", "mars"),
        "source": "p.135, p.136",
        "name": {"en": "Debt to the unborn (Ajanma Rin)", "bn": "অজন্মা ঋণ", "hi": "अजन्मा ऋण"},
        "remedy": {
            "en": "Take one coconut from every blood relative and put them all into a river on one day.",
            "bn": "রক্তের সম্পর্কের প্রত্যেকের কাছ থেকে একটি করে নারকেল নিয়ে একই দিনে নদীতে ভাসিয়ে দিন।",
            "hi": "खून के रिश्ते वाले हर सदस्य से एक नारियल लेकर एक ही दिन नदी में प्रवाहित करें।",
        },
    },
    {
        "id": "daivik",
        "root": "ketu",
        "houses": (6,),
        "planets": ("moon", "mars"),
        "source": "p.135, p.136",
        "name": {"en": "Debt to gods and nature (Daivik Rin)", "bn": "দৈব ঋণ", "hi": "दैवीय ऋण"},
        "remedy": {
            "en": "Feed good food to 100 dogs on one day, the cost shared equally by every family member.",
            "bn": "পরিবারের প্রত্যেকের সমান খরচে একই দিনে ১০০টি কুকুরকে ভালো খাবার দিন।",
            "hi": "परिवार के हर सदस्य के बराबर खर्च से एक ही दिन 100 कुत्तों को अच्छा भोजन दें।",
        },
    },
)

DEBT_REMEDY_RULES: dict[str, str] = {
    "en": "Every blood relative should share in the remedy. Do one remedy at a time: 40 or 43 days, a short break, then the next (p.133, p.145).",
    "bn": "রক্তের সম্পর্কের সবাইকে প্রতিকারে অংশ নিতে হবে। একসঙ্গে একটির বেশি প্রতিকার নয়: ৪০ বা ৪৩ দিন, কয়েক দিনের বিরতি, তারপর পরেরটি (পৃ. ১৩৩, ১৪৫)।",
    "hi": "खून के सभी रिश्तेदार उपाय में हिस्सा लें। एक समय में एक ही उपाय: 40 या 43 दिन, कुछ दिन का विराम, फिर अगला (पृ. 133, 145)।",
}

# ---------------------------------------------------------- Kinds of chart
# p.208 "Kinds of Horoscopes" and p.80-81 §27-29.
# Blind combinations, note (a) on p.208: two planets together in one house.
BLIND_COMBINATIONS: tuple[tuple[str, str], ...] = (
    ("jupiter", "moon"),
    ("mars", "mercury"),
    ("venus", "jupiter"),
    ("venus", "sun"),
    ("venus", "moon"),
    ("venus", "rahu"),
    ("saturn", "sun"),
    ("saturn", "moon"),
    ("saturn", "rahu"),
    ("rahu", "sun"),
    ("rahu", "moon"),
    ("rahu", "mars"),
    ("rahu", "jupiter"),
    ("ketu", "sun"),
    ("ketu", "moon"),
    ("ketu", "mars"),
)

# ------------------------------------------------------- 35-year cycle
# p.77 §20 "35 (Thirtyfive) Year Circulation": the order runs from birth and
# repeats, three times in a 120-year life (p.78 b).
CYCLE_35: tuple[tuple[str, int], ...] = (
    ("jupiter", 6),
    ("sun", 2),
    ("moon", 1),
    ("venus", 3),
    ("mars", 6),
    ("mercury", 2),
    ("saturn", 6),
    ("rahu", 6),
    ("ketu", 3),
)

# ------------------------------------------------------- Birthday planet
# p.78 §22 and p.79 §24: the planet of the weekday of birth, the day running
# from sunrise to sunrise. It is the "fortune-raising planet" and its effect
# is "doubtful" and can be remedied.
WEEKDAY_PLANET: tuple[str, ...] = (
    "moon",
    "mars",
    "mercury",
    "jupiter",
    "venus",
    "saturn",
    "sun",
)  # Monday first, as Python's date.weekday() counts

# ------------------------------------------------------- Varshphal matrix
# p.755-758 "Table for Annual Chart": "numbers shown from 1 to 12 are the
# twelve houses of the natal chart and numbers from 1 to 100 are the age of
# the native". Row N gives, for a planet in natal house h (position h-1),
# the house it occupies in the annual chart of year N. Transcribed from the
# page images and read twice. Every row is a permutation of 1-12. Book
# example (p.755): at age 33 natal H1 goes to H12, H2 stays in H2.
VARSHPHAL_MATRIX: dict[int, tuple[int, ...]] = {
    1: (1, 9, 10, 3, 5, 2, 11, 7, 6, 12, 4, 8),
    2: (4, 1, 12, 9, 3, 7, 5, 6, 2, 8, 10, 11),
    3: (9, 4, 1, 2, 8, 3, 10, 5, 7, 11, 12, 6),
    4: (3, 8, 4, 1, 10, 9, 6, 11, 5, 7, 2, 12),
    5: (11, 3, 8, 4, 1, 5, 9, 2, 12, 6, 7, 10),
    6: (5, 12, 3, 8, 4, 11, 2, 9, 1, 10, 6, 7),
    7: (7, 6, 9, 5, 12, 4, 1, 10, 11, 2, 8, 3),
    8: (2, 7, 6, 12, 9, 10, 3, 1, 8, 5, 11, 4),
    9: (12, 2, 7, 6, 11, 1, 8, 4, 10, 3, 5, 9),
    10: (10, 11, 2, 7, 6, 12, 4, 8, 3, 1, 9, 5),
    11: (8, 5, 11, 10, 7, 6, 12, 3, 9, 4, 1, 2),
    12: (6, 10, 5, 11, 2, 8, 7, 12, 4, 9, 3, 1),
    13: (1, 5, 10, 8, 11, 6, 7, 2, 12, 3, 9, 4),
    14: (4, 1, 3, 2, 5, 7, 8, 11, 6, 12, 10, 9),
    15: (9, 4, 1, 6, 8, 5, 2, 7, 11, 10, 12, 3),
    16: (3, 9, 4, 1, 12, 8, 6, 5, 2, 7, 11, 10),
    17: (11, 3, 9, 4, 1, 10, 5, 6, 7, 8, 2, 12),
    18: (5, 11, 6, 9, 4, 1, 12, 8, 10, 2, 3, 7),
    19: (7, 10, 11, 3, 9, 4, 1, 12, 8, 5, 6, 2),
    20: (2, 7, 5, 12, 3, 9, 10, 1, 4, 6, 8, 11),
    21: (12, 2, 8, 5, 10, 3, 9, 4, 1, 11, 7, 6),
    22: (10, 12, 2, 7, 6, 11, 3, 9, 5, 1, 4, 8),
    23: (8, 6, 12, 10, 7, 2, 11, 3, 9, 4, 1, 5),
    24: (6, 8, 7, 11, 2, 12, 4, 10, 3, 9, 5, 1),
    25: (1, 6, 10, 3, 2, 8, 7, 4, 11, 5, 12, 9),
    26: (4, 1, 3, 8, 6, 7, 2, 11, 12, 9, 5, 10),
    27: (9, 4, 1, 5, 10, 11, 12, 7, 6, 8, 2, 3),
    28: (3, 9, 4, 1, 11, 5, 6, 8, 7, 2, 10, 12),
    29: (11, 3, 9, 4, 1, 6, 8, 2, 10, 12, 7, 5),
    30: (5, 11, 8, 9, 4, 1, 3, 12, 2, 10, 6, 7),
    31: (7, 5, 11, 12, 9, 4, 1, 10, 8, 6, 3, 2),
    32: (2, 7, 5, 11, 3, 12, 10, 6, 4, 1, 9, 8),
    33: (12, 2, 6, 10, 8, 3, 9, 1, 5, 7, 4, 11),
    34: (10, 12, 2, 7, 5, 9, 11, 3, 1, 4, 8, 6),
    35: (8, 10, 12, 6, 7, 2, 4, 5, 9, 3, 11, 1),
    36: (6, 8, 7, 2, 12, 10, 5, 9, 3, 11, 1, 4),
    37: (1, 3, 10, 6, 9, 12, 7, 5, 11, 2, 4, 8),
    38: (4, 1, 3, 8, 6, 5, 2, 7, 12, 10, 11, 9),
    39: (9, 4, 1, 12, 8, 2, 10, 11, 6, 3, 5, 7),
    40: (3, 9, 4, 1, 11, 8, 6, 12, 2, 5, 7, 10),
    41: (11, 7, 9, 4, 1, 6, 8, 2, 10, 12, 3, 5),
    42: (5, 11, 8, 9, 12, 1, 3, 4, 7, 6, 10, 2),
    43: (7, 5, 11, 2, 3, 4, 1, 10, 8, 9, 12, 6),
    44: (2, 10, 5, 3, 4, 9, 12, 8, 1, 7, 6, 11),
    45: (12, 2, 6, 5, 10, 7, 9, 1, 3, 11, 8, 4),
    46: (10, 12, 2, 7, 5, 3, 11, 6, 4, 8, 9, 1),
    47: (8, 6, 12, 10, 7, 11, 4, 9, 5, 1, 2, 3),
    48: (6, 8, 7, 11, 2, 10, 5, 3, 9, 4, 1, 12),
    49: (1, 7, 10, 6, 12, 2, 8, 4, 11, 9, 3, 5),
    50: (4, 1, 8, 3, 6, 12, 5, 11, 2, 7, 10, 9),
    51: (9, 4, 1, 2, 8, 3, 12, 6, 7, 10, 5, 11),
    52: (3, 9, 4, 1, 11, 7, 2, 12, 5, 8, 6, 10),
    53: (11, 10, 7, 4, 1, 6, 3, 9, 12, 5, 8, 2),
    54: (5, 11, 3, 9, 4, 1, 6, 2, 10, 12, 7, 8),
    55: (7, 5, 11, 8, 3, 9, 1, 10, 6, 4, 2, 12),
    56: (2, 3, 5, 11, 9, 4, 10, 1, 8, 6, 12, 7),
    57: (12, 2, 6, 5, 10, 8, 9, 7, 4, 11, 1, 3),
    58: (10, 12, 2, 7, 5, 11, 4, 8, 3, 1, 9, 6),
    59: (8, 6, 12, 10, 7, 5, 11, 3, 9, 2, 4, 1),
    60: (6, 8, 9, 12, 2, 10, 7, 5, 1, 3, 11, 4),
    61: (1, 11, 10, 6, 12, 2, 4, 7, 8, 9, 5, 3),
    62: (4, 1, 6, 8, 3, 12, 2, 10, 9, 5, 7, 11),
    63: (9, 4, 1, 2, 8, 6, 12, 11, 7, 3, 10, 5),
    64: (3, 9, 4, 1, 6, 8, 7, 12, 5, 2, 11, 10),
    65: (11, 2, 9, 4, 1, 5, 8, 3, 10, 12, 6, 7),
    66: (5, 10, 3, 9, 2, 1, 6, 8, 11, 7, 12, 4),
    67: (7, 5, 11, 3, 10, 4, 1, 9, 12, 6, 8, 2),
    68: (2, 3, 5, 11, 9, 7, 10, 1, 6, 8, 4, 12),
    69: (12, 8, 7, 5, 11, 3, 9, 4, 1, 10, 2, 6),
    70: (10, 12, 2, 7, 5, 11, 3, 6, 4, 1, 9, 8),
    71: (8, 6, 12, 10, 7, 9, 11, 5, 2, 4, 3, 1),
    72: (6, 7, 8, 12, 4, 10, 5, 2, 3, 11, 1, 9),
    73: (1, 4, 10, 6, 12, 11, 7, 8, 2, 5, 9, 3),
    74: (4, 2, 3, 8, 6, 12, 1, 11, 7, 10, 5, 9),
    75: (9, 10, 1, 3, 8, 6, 2, 7, 5, 4, 12, 11),
    76: (3, 9, 6, 1, 2, 8, 5, 12, 11, 7, 10, 4),
    77: (11, 3, 9, 4, 1, 2, 8, 10, 12, 6, 7, 5),
    78: (5, 11, 4, 9, 7, 1, 6, 2, 10, 12, 3, 8),
    79: (7, 5, 11, 2, 9, 4, 12, 6, 3, 1, 8, 10),
    80: (2, 8, 5, 11, 4, 7, 10, 3, 1, 9, 6, 12),
    81: (12, 1, 7, 5, 11, 10, 9, 4, 8, 3, 2, 6),
    82: (10, 12, 2, 7, 5, 3, 4, 9, 6, 8, 11, 1),
    83: (8, 6, 12, 10, 3, 5, 11, 1, 9, 2, 4, 7),
    84: (6, 7, 8, 12, 10, 9, 3, 5, 4, 11, 1, 2),
    85: (1, 3, 10, 6, 12, 2, 8, 11, 5, 4, 9, 7),
    86: (4, 1, 8, 3, 6, 12, 11, 2, 7, 9, 10, 5),
    87: (9, 4, 1, 7, 3, 8, 12, 5, 2, 6, 11, 10),
    88: (3, 9, 4, 1, 8, 10, 2, 7, 12, 5, 6, 11),
    89: (11, 10, 9, 4, 1, 6, 7, 12, 3, 8, 5, 2),
    90: (5, 11, 6, 9, 4, 1, 3, 8, 10, 2, 7, 12),
    91: (7, 5, 11, 2, 10, 4, 6, 9, 8, 3, 12, 1),
    92: (2, 7, 5, 11, 9, 3, 10, 4, 1, 12, 8, 6),
    93: (12, 8, 7, 5, 2, 11, 9, 1, 6, 10, 3, 4),
    94: (10, 12, 2, 8, 11, 5, 4, 6, 9, 7, 1, 3),
    95: (8, 6, 12, 10, 5, 7, 1, 3, 4, 11, 2, 9),
    96: (6, 2, 3, 12, 7, 9, 5, 10, 11, 1, 4, 8),
    97: (1, 9, 10, 6, 12, 2, 7, 5, 3, 4, 8, 11),
    98: (4, 1, 6, 8, 10, 12, 11, 2, 9, 7, 3, 5),
    99: (9, 4, 1, 2, 6, 8, 12, 11, 5, 3, 10, 7),
    100: (3, 10, 8, 1, 5, 7, 6, 12, 2, 9, 11, 4),
}


# ------------------------------------------------------------------ Artificial planets (Masnui grah)
# 1952 Lal Kitab (Goswami translation): p.68 table "Planets, Colours, Artificial Combination";
# p.158 remedy component rule; p.178 effects table.
ARTIFICIAL_PLANETS: tuple[dict[str, Any], ...] = (
    {
        "acts_as": "jupiter",
        "pair": ("sun", "venus"),
        "variant": None,
        "detectable": True,
        "note": {
            "en": "In hollow condition (p.68)",
            "bn": "ফাঁপা বা শূন্য অবস্থায় (পৃ. ৬৮)",
            "hi": "खोखली अवस्था में (पृ. 68)",
        },
        "source": "p.68, p.178",
    },
    {
        "acts_as": "sun",
        "pair": ("mercury", "venus"),
        "variant": None,
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "moon",
        "pair": ("sun", "jupiter"),
        "variant": None,
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "venus",
        "pair": ("rahu", "ketu"),
        "variant": None,
        "detectable": False,  # Rahu & Ketu are always 7 houses apart in natal/annual charts
        "note": {
            "en": "Reference entry only: Rahu and Ketu are always 7 houses apart so they never share a house.",
            "bn": "কেবল রেফারেন্স: রাহু ও কেতু সর্বদা ৭ ঘর দূরে থাকে, তাই এক ঘরে বসে না।",
            "hi": "केवल संदर्भ हेतु: राहु और केतु सदा 7 घर दूर रहते हैं, अतः एक घर में नहीं बैठते।",
        },
        "source": "p.68",
    },
    {
        "acts_as": "mars",
        "pair": ("sun", "mercury"),
        "variant": "positive",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "mars",
        "pair": ("sun", "saturn"),
        "variant": "negative",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "mercury",
        "pair": ("jupiter", "rahu"),
        "variant": None,
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "saturn",
        "pair": ("venus", "jupiter"),
        "variant": "ketu_like",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "saturn",
        "pair": ("mercury", "mars"),
        "variant": "rahu_like",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "rahu",
        "pair": ("mars", "saturn"),
        "variant": "exalted",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "rahu",
        "pair": ("sun", "saturn"),
        "variant": "debilitated",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "ketu",
        "pair": ("venus", "saturn"),
        "variant": "exalted",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
    {
        "acts_as": "ketu",
        "pair": ("moon", "saturn"),
        "variant": "debilitated",
        "detectable": True,
        "note": None,
        "source": "p.68, p.178",
    },
)

ARTIFICIAL_VARIANT_LABELS: dict[str, dict[str, str]] = {
    "positive": {"en": "Positive", "bn": "শুভ (নেক)", "hi": "शुभ (नेक)"},
    "negative": {"en": "Negative", "bn": "অশুভ (বদ)", "hi": "अशुभ (बद)"},
    "ketu_like": {"en": "Ketu-like", "bn": "কেতু-সদৃশ", "hi": "केतु-समान"},
    "rahu_like": {"en": "Rahu-like", "bn": "রাহু-সদৃশ", "hi": "राहु-समान"},
    "exalted": {"en": "Exalted", "bn": "উচ্চ", "hi": "उच्च"},
    "debilitated": {"en": "Debilitated", "bn": "নীচ", "hi": "नीच"},
}

ARTIFICIAL_REMEDY_NOTE: dict[str, str] = {
    "en": "If an artificial planet acts malefically, direct the remedy toward whichever component planet causes the trouble (p.158).",
    "bn": "কৃত্রিম গ্রহ অশুভ ফল দিলে দুই উপাদান গ্রহের মধ্যে যেটি সমস্যার কারণ, প্রতিকার সেটির দিকেই নির্দেশিত হয় (পৃ. ১৫৮)।",
    "hi": "यदि कृत्रिम ग्रह अशुभ फल दे, तो दोनों घटकों में से जो ग्रह कष्ट दे रहा हो, उपाय उसी का किया जाता है (पृ. 158)।",
}


# ------------------------------------------------------------------ Planet attributes
# 1952 Lal Kitab (Goswami translation): colours p.68; gender/kind & time of effect p.174;
# neuter planets domain of action p.178; p.174 rule 7 (colour correspondence).
PLANET_ATTRIBUTES_NOTE: dict[str, str] = {
    "en": "Each planet acts through its colour on things of that colour (p.174 rule 7).",
    "bn": "প্রতিটি গ্রহ তার নিজের রঙের মাধ্যমে সেই রঙের বস্তুর ওপর কাজ করে (পৃ. ১৭৪ সূত্র ৭)।",
    "hi": "प्रत्येक ग्रह अपने रंग के माध्यम से उसी रंग की वस्तुओं पर कार्य करता है (पृ. 174 नियम 7)।",
}

PLANET_ATTRIBUTES: dict[str, dict[str, Any]] = {
    "jupiter": {
        "colour": {"en": "Yellow", "bn": "হলুদ", "hi": "पीला"},
        "kind": {"en": "Male", "bn": "পুরুষ", "hi": "पुरुष"},
        "time_of_effect": {"en": "Day", "bn": "দিন", "hi": "दिन"},
        "acts_on": None,
        "source": "p.68, p.174",
    },
    "sun": {
        "colour": {"en": "Bright, copper-like", "bn": "উজ্জ্বল তাম্রবর্ণ", "hi": "चमकीला ताम्रवर्ण"},
        "kind": {"en": "Male", "bn": "পুরুষ", "hi": "पुरुष"},
        "time_of_effect": {"en": "Day", "bn": "দিন", "hi": "दिन"},
        "acts_on": None,
        "source": "p.68, p.174",
    },
    "mars": {
        "colour": {
            "en": "Blood red (positive), rusty red (negative)",
            "bn": "রক্তলাল (শুভ), মরচে-লাল (অশুভ)",
            "hi": "रक्त लाल (शुभ), ज़ंग-सा लाल (अशुभ)",
        },
        "kind": {"en": "Male", "bn": "পুরুষ", "hi": "पुरुष"},
        "time_of_effect": {"en": "Day", "bn": "দিন", "hi": "दिन"},
        "acts_on": None,
        "source": "p.68, p.174",
    },
    "moon": {
        "colour": {"en": "Milky white", "bn": "দুধ-সাদা", "hi": "दूधिया सफ़ेद"},
        "kind": {"en": "Female", "bn": "স্ত্রী", "hi": "स्त्री"},
        "time_of_effect": {"en": "Night", "bn": "রাত", "hi": "रात"},
        "acts_on": None,
        "source": "p.68, p.174",
    },
    "venus": {
        "colour": {"en": "Curd white", "bn": "দই-সাদা", "hi": "दही-सा सफ़ेद"},
        "kind": {"en": "Female", "bn": "স্ত্রী", "hi": "स्त्री"},
        "time_of_effect": {"en": "Night", "bn": "রাত", "hi": "रात"},
        "acts_on": None,
        "source": "p.68, p.174",
    },
    "mercury": {
        "colour": {"en": "Green", "bn": "সবুজ", "hi": "हरा"},
        "kind": {"en": "Neuter", "bn": "নপুংসক (উভয়)", "hi": "नपुंसक"},
        "time_of_effect": {
            "en": "Twilight (morning/evening)",
            "bn": "সন্ধ্যা ও ভোর (সন্ধিক্ষণ)",
            "hi": "संध्याकाल (सुबह/शाम)",
        },
        "acts_on": {"en": "Plants", "bn": "উদ্ভিদ ও গাছপালা", "hi": "वनस्पति और पौधे"},
        "source": "p.68, p.174, p.178",
    },
    "saturn": {
        "colour": {"en": "Black", "bn": "কালো", "hi": "काला"},
        "kind": {"en": "Neuter", "bn": "নপুংসক (উভয়)", "hi": "नपुंसक"},
        "time_of_effect": {"en": "Twilight", "bn": "সন্ধিক্ষণ", "hi": "संध्याकाल"},
        "acts_on": {"en": "Minerals", "bn": "খনিজ পদার্থ", "hi": "खनिज पदार्थ"},
        "source": "p.68, p.174, p.178",
    },
    "rahu": {
        "colour": {"en": "Blue", "bn": "নীল", "hi": "नीला"},
        "kind": {"en": "Neuter", "bn": "নপুংসক (উভয়)", "hi": "नपुंसक"},
        "time_of_effect": {"en": "Twilight", "bn": "সন্ধিক্ষণ", "hi": "संध्याकाल"},
        "acts_on": {
            "en": "The movement of the mind",
            "bn": "মনের গতি ও প্রবাহ",
            "hi": "मन की गति",
        },
        "source": "p.68, p.174, p.178",
    },
    "ketu": {
        "colour": {
            "en": "Black and white mixed (like cat's eye)",
            "bn": "সাদা-কালো মিশ্রিত (বিড়ালচোখির মতো)",
            "hi": "काला-सफ़ेद मिश्रित (लहसुनिया जैसा)",
        },
        "kind": {"en": "Neuter", "bn": "নপুংসক (উভয়)", "hi": "नपुंसक"},
        "time_of_effect": {"en": "Twilight", "bn": "সন্ধিক্ষণ", "hi": "संध्याकाल"},
        "acts_on": {
            "en": "The movement of the feet",
            "bn": "পায়ের চলাচল",
            "hi": "पैरों की गति",
        },
        "source": "p.68, p.174, p.178",
    },
}
