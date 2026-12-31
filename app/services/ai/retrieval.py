"""Ranking passages, and deciding whether a question is ours to answer.

Everything here is a pure function over text. Nothing touches MongoDB, which is
what makes it testable: the ranking and the gate are the two places where this
assistant is right or wrong, and both can be exercised without a database.

Two jobs:

**Ranking.** `rank()` scores candidate passages with BM25. The thing it replaced
counted substrings, which was wrong three ways at once: `"ram"` scored a hit
inside `"program"`, a passage that merely repeated a word beat one that was
about it, and a long passage beat a short precise one for no reason but length.
BM25 fixes all three — term saturation stops repetition paying, and the length
divisor stops size paying.

**The gate.** `is_answerable()` decides whether a question is about this product
at all, before the model is ever called. A refusal taken here cannot be argued
with; a model asked to refuse politely can always be talked round.

The gate here is deliberately *not* the one a pure document assistant would use.
This assistant answers from two different places: computed tools (a kundli, a
dasha, a numerology number — exact, and never retrieved from any document) and
retrieved text. Gating on "is this question covered by the corpus" would refuse
"আমার দশা কী চলছে?" — a question the ephemeris answers perfectly and no
document contains. So the gate asks a narrower question: is this within the
subjects we practise? Anything inside is passed to the model, which still has
the tools and the retrieved passages to keep it honest.

It errs towards answering. A wrongly refused paying customer is a worse failure
than a slightly loose answer, so refusal needs the question to carry no trace of
our subjects at all.
"""

from __future__ import annotations

import math
import re
import unicodedata
from bisect import bisect_left
from collections import Counter, OrderedDict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Tokenising
# ---------------------------------------------------------------------------
#: Bengali, Devanagari and Latin letters plus digits. Split on everything else,
#: which keeps "D9" and "7th" whole while dropping punctuation.
#: Any Unicode letter or digit. It used to list Latin, Devanagari and
#: Bengali only, which meant a Tamil or Gujarati question tokenised to
#: nothing at all: it slipped past the gate as a "short message" by
#: accident, and retrieval had no terms to search with. Every script a user
#: might write in now produces words.
_WORD = re.compile(
    "[0-9A-Za-z"
    "\u00C0-\u024F"   # Latin with diacritics
    "\u0400-\u04FF"   # Cyrillic
    "\u0590-\u05FF"   # Hebrew
    "\u0600-\u06FF\u0750-\u077F"   # Arabic, Urdu
    "\u0900-\u0DFF"   # every Indic block: Devanagari, Bengali, Gurmukhi,
                       # Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam,
                       # Sinhala — including their combining vowel marks,
                       # which `\\w` leaves out and which splitting on would
                       # tear আমার into আম
    "\u0E00-\u0E7F"   # Thai
    "\u1000-\u109F"   # Myanmar
    "\u3040-\u30FF"   # Japanese kana
    "\u4E00-\u9FFF"   # CJK
    "\uAC00-\uD7AF"   # Hangul
    "]+"
)

#: Devanagari or Bengali. Marks the words that compound without spaces, and
#: so need the containment test the Latin ones must not have.
_NATIVE_CHARS = re.compile(r"[\u0900-\u097F\u0980-\u09FF]")

#: Words that match nearly everything and so separate nothing. The romanised
#: Bengali and Hindi entries matter as much as the English ones: questions
#: arrive as "amar biye kobe hobe" and "mera career kaisa rahega", and without
#: these every passage written in the same register scores for "amar" and "mera"
#: rather than for the subject actually asked about.
STOPWORDS: frozenset[str] = frozenset(
    {
        # English
        "a", "an", "and", "any", "are", "as", "at", "be", "been", "but",
        "by", "can", "could", "did", "do", "does", "for", "from", "get", "give",
        "had", "has", "have", "he", "her", "him", "his", "how", "i", "if", "in",
        "into", "is", "it", "its", "just", "know", "me", "much", "must", "my",
        "need", "of", "on", "or", "our", "out", "please", "say", "she", "should",
        "so", "some", "tell", "than", "that", "the", "their", "them", "then",
        "there", "these", "they", "this", "to", "too", "us", "very", "want",
        "was", "we", "were", "what", "when", "where", "which", "while", "who",
        "whom", "why", "will", "with", "would", "you", "your",
        # Romanised Bengali / Hindi function words
        "aar", "ache", "achhe", "ami", "amar", "amader", "amake", "apni",
        "apnar", "ar", "aur", "bol", "bolo", "chai", "chahiye", "dao", "debo",
        "dibo", "ebong", "ei", "eita", "er", "eta", "eto", "hai", "hain",
        "hobe", "hoy", "hota", "hoti", "hona", "honi", "jodi", "jonno",
        "jonne", "ka", "kaise", "kaisa", "kar", "ke", "keno", "ki", "kina",
        "kintu", "ko", "kobe", "korbe", "korbo", "kore", "kori", "korte",
        "kothay", "koto", "kya", "lagbe", "mein", "mera", "meri", "moto",
        "na", "nahi", "niye", "oi", "ota", "par", "pabo", "rahega", "se",
        "ta", "tai", "tao", "tha", "thake", "uchit", "ye", "yeh",
        # Native-script function words
        "এই", "ও", "এবং", "কি", "কী", "কে", "কেন", "কোন", "আমি", "আমার",
        "আমাকে", "আপনি", "আপনার", "হবে", "হয়", "কিন্তু", "যদি", "না",
        "কখন", "কোথায়", "আছে", "করে", "জন্য", "থেকে", "দিয়ে", "নিয়ে",
        "है", "हैं", "और", "क्या", "कौन", "क्यों", "मेरा", "मेरी", "मुझे",
        "आप", "आपका", "होगा", "होगी", "नहीं", "अगर", "कब", "कहाँ", "से",
        "के", "को", "का", "की", "में", "पर", "यह", "वह",
    }
)


def normalise(text: str) -> str:
    """Fold to a single Unicode form and lowercase.

    Bengali conjuncts and nuqta forms have more than one valid encoding, so the
    same word typed on two keyboards can be two different strings. NFC folds
    them together before anything compares them.
    """
    return unicodedata.normalize("NFC", text).lower()


def tokenize(text: str, *, keep_stopwords: bool = False) -> list[str]:
    """Words worth matching on, normalised and lowercased."""
    words = _WORD.findall(normalise(text))
    if keep_stopwords:
        return words
    return [w for w in words if w not in STOPWORDS and len(w) > 1]



# ---------------------------------------------------------------------------
# Crossing the language gap
# ---------------------------------------------------------------------------
#: Native-script terms and the English they should also search for.
#:
#: This exists because of a measured fact about this deployment, not as a
#: nicety: the client's knowledge base is 1.2 million characters and contains
#: **no Bengali at all**, while the product answers in Bengali by default and
#: most questions arrive in it. A Bengali question tokenises to Bengali words,
#: matches nothing, and the assistant answers with no retrieved support
#: whatsoever — the grounding silently does nothing for the majority of users.
#:
#: Expanding the query is the cheap half of the fix. The thorough half is a
#: multilingual embedding, which needs an API key this deployment does not yet
#: have; until then this closes most of the gap for the vocabulary that matters.
TERM_EQUIVALENTS: dict[str, tuple[str, ...]] = {
    # --- Bengali ---
    "জ্যোতিষ": ("astrology", "jyotish"),
    "কুন্ডলী": ("kundli", "horoscope", "chart"),
    "কুণ্ডলী": ("kundli", "horoscope", "chart"),
    "কোষ্ঠী": ("kundli", "horoscope"),
    "রাশি": ("rashi", "sign", "zodiac"),
    "নক্ষত্র": ("nakshatra", "star"),
    "দশা": ("dasha", "period"),
    "মহাদশা": ("mahadasha", "dasha"),
    "অন্তর্দশা": ("antardasha", "bhukti"),
    "গ্রহ": ("planet", "graha"),
    "লগ্ন": ("lagna", "ascendant"),
    "ভাব": ("house", "bhava"),
    "যোগ": ("yoga",),
    "দোষ": ("dosha", "dosh"),
    "মাঙ্গলিক": ("manglik", "mangal"),
    "শনি": ("saturn", "shani"),
    "বৃহস্পতি": ("jupiter", "guru"),
    "মঙ্গল": ("mars", "mangal"),
    "শুক্র": ("venus", "shukra"),
    "বুধ": ("mercury", "budh"),
    "সূর্য": ("sun", "surya"),
    "চন্দ্র": ("moon", "chandra"),
    "রাহু": ("rahu",),
    "কেতু": ("ketu",),
    "গোচর": ("transit", "gochar"),
    "পঞ্চাং": ("panchang",),
    "তিথি": ("tithi",),
    "মুহূর্ত": ("muhurta", "muhurat"),
    "বাস্তু": ("vastu",),
    "দিক": ("direction", "disha"),
    "রত্ন": ("gemstone", "ratna", "stone"),
    "প্রতিকার": ("remedy", "remedies", "upay"),
    "মন্ত্র": ("mantra",),
    "পূজা": ("puja", "worship"),
    "হস্তরেখা": ("palmistry", "palm"),
    "রেখা": ("line", "rekha"),
    "সংখ্যাতত্ত্ব": ("numerology", "number"),
    "অঙ্ক": ("number", "mulank"),
    "মূলাঙ্ক": ("mulank", "number"),
    "ভাগ্যাঙ্ক": ("bhagyank", "destiny"),
    "বিবাহ": ("marriage", "vivah", "wedding"),
    "বিয়ে": ("marriage", "vivah", "wedding"),
    "মিলন": ("matching", "milan", "compatibility"),
    "গুণ": ("guna", "gun"),
    "চাকরি": ("job", "career", "employment"),
    "ব্যবসা": ("business", "trade"),
    "অর্থ": ("money", "wealth", "finance"),
    "টাকা": ("money", "wealth"),
    "সম্পত্তি": ("property", "land"),
    "স্বাস্থ্য": ("health",),
    "রোগ": ("disease", "illness", "health"),
    "সন্তান": ("child", "children", "progeny"),
    "শিক্ষা": ("education", "study"),
    "বিদেশ": ("foreign", "abroad"),
    "ভ্রমণ": ("travel", "journey"),
    "শত্রু": ("enemy", "enemies"),
    "প্রেম": ("love", "romance"),
    "ভবিষ্যৎ": ("future",),
    "ভাগ্য": ("fortune", "luck", "destiny"),
    "মোবাইল": ("mobile", "phone"),
    "নম্বর": ("number",),
    "নাম": ("name",),
    "ট্যারো": ("tarot", "card", "arcana"),
    "তারোট": ("tarot", "card", "arcana"),
    "কিতাব": ("lal_kitab", "kitab", "remedy"),
    "মহাউপায়": ("mahaupay", "lal_kitab", "remedy"),
    "তিল": ("mole", "moles", "til", "face_reading"),
    "কপাল": ("forehead", "face"),
    "কপালে": ("forehead", "face"),
    "কপালের": ("forehead", "face"),
    "ভ্রু": ("eyebrow", "eyebrows", "face"),
    "ভুরু": ("eyebrow", "eyebrows", "face"),
    "চোখ": ("eye", "eyes", "face"),
    "চোখের": ("eye", "eyes", "face"),
    "নাক": ("nose", "face"),
    "নাকের": ("nose", "face"),
    "ঠোঁট": ("lip", "lips", "face"),
    "ঠোঁটের": ("lip", "lips", "face"),
    "গাল": ("cheek", "cheeks", "face"),
    "গালে": ("cheek", "cheeks", "face"),
    "চিবুক": ("chin", "face"),
    "থুতনি": ("chin", "face"),
    "কান": ("ear", "ears", "face"),
    "কানের": ("ear", "ears", "face"),
    "দাঁত": ("teeth", "face"),
    "জিভ": ("tongue", "face"),
    "হাসি": ("smile", "face"),
    "চেহারা": ("face", "physiognomy"),
    "পাদ": ("pada", "padas", "nakshatra", "vastu"),
    "পদ": ("pada", "padas", "vastu"),
    "তারাবল": ("tarabala", "tara", "nakshatra"),
    "গণ্ডান্ত": ("gandanta", "nakshatra"),
    "পুষ্কর": ("pushkara", "bhaga", "nakshatra"),
    "যোগিনী": ("yogini", "dasha"),
    "আত্মকারক": ("atmakaraka", "jaimini", "karaka"),
    "দারকারক": ("darakaraka", "jaimini", "spouse"),
    "তেভা": ("teva", "lal_kitab", "blind"),
    "মসনুঈ": ("masnui", "artificial", "lal_kitab"),
    "পিতৃঋণ": ("pitri", "rin", "debt", "lal_kitab"),
    "মাতৃঋণ": ("matri", "rin", "debt", "lal_kitab"),
    "যৌগিক": ("compound", "numerology"),
    "যুগ্ম": ("pair", "pairs", "mobile", "numerology"),
    "কেপি": ("kp", "sublord", "cusp"),
    "নাড়ী": ("bnn", "nadi", "bhrigu"),
    "নাড়ি": ("bnn", "nadi", "bhrigu"),
    "ভৃগু": ("bnn", "nadi", "bhrigu"),
    "প্রাক্তন": ("ex", "reconciliation", "patchup", "retrograde"),
    "পুনর্মিলন": ("reconciliation", "patchup", "ex"),
    "বিচ্ছেদ": ("divorce", "separation", "viccheda", "ketu"),
    "বিবাহবিচ্ছেদ": ("divorce", "alimony", "custody", "separation"),
    "ভরণপোষণ": ("alimony", "settlement", "maintenance"),
    "ভাড়া": ("rental", "income", "property"),
    "বক্রী": ("retrograde", "vakri", "karma"),
    "যমজ": ("twins", "progeny", "childbirth"),
    "ভিসা": ("visa", "pr", "foreign"),
    "কোর্ট": ("court", "litigation", "legal", "case"),
    "কেস": ("case", "litigation", "court"),
    "মামলা": ("litigation", "court", "case"),
    "সেটেলমেন্ট": ("settlement", "out-of-court", "compromise", "mediation"),
    "মীমাংসা": ("settlement", "mediation", "compromise"),
    "মিউচুয়াল": ("settlement", "compromise", "mediation"),
    "ডিভোর্স": ("divorce", "separation", "alimony"),
    "ব্রেকআপ": ("breakup", "separation", "ketu"),
    "প্যাচআপ": ("patchup", "reconciliation", "ex"),
    "লোন": ("loan", "emi", "debt"),
    "ফ্ল্যাট": ("flat", "home", "property"),
    "প্রপার্টি": ("property", "real estate", "land"),
    "ক্যারিয়ার": ("career", "job", "profession"),
    "প্রমোশন": ("promotion", "career", "job"),
    "বিজনেস": ("business", "trade", "mercury"),
    "মেডিকেল": ("medical", "health", "disease"),
    "পার্টনার": ("partner", "spouse", "relationship"),
    "হৃদয়রেখা": ("heartline", "water", "heart", "suwon"),
    "শিরোরেখা": ("headline", "air", "head"),
    "আয়ুরেখা": ("lifeline", "earth", "life"),
    "ভাগ্যরেখা": ("fateline", "fate", "saturn"),
    "রবিরেখা": ("sunline", "sun", "apollo"),
    "স্বাস্থ্যরেখা": ("mercuryline", "health", "mercury"),
    "লুপ": ("loop", "loops"),
    "নখ": ("nail", "nails", "lunula"),
    "লুনুলা": ("lunula", "nail", "health"),
    "বলয়": ("valaya", "ring", "solomon"),
    "আঙুল": ("finger", "fingers", "thumb", "jupiter"),
    "বৃদ্ধাঙ্গুষ্ঠ": ("thumb", "phalanges"),
    "পর্বত": ("mount", "mounts"),
    "মুখমণ্ডল": ("face", "facial", "physiognomy", "samudrika"),
    "সামুদ্রিক": ("samudrika", "physiognomy", "face"),
    "লো-শু": ("loshu", "grid", "numerology"),
    "চ্যালডিয়ান": ("chaldean", "name", "compound"),
    "রাজযোগ": ("rajyoga", "yoga", "raja"),
    "নীচভঙ্গ": ("neechbhanga", "debilitated"),
    "তুঙ্গী": ("exalted", "exaltation"),
    "একাদশী": ("ekadashi", "parana", "vrat", "panchang"),
    "প্রদোষ": ("pradosh", "vrat", "shiva", "panchang"),
    "চৌঘড়িয়া": ("choghadiya", "muhurat", "panchang"),
    "সাড়েসাতি": ("sade", "sati", "saturn", "gochar"),
    "ঢাইয়া": ("dhaiya", "saturn", "gochar"),
    "আয়াদি": ("ayadi", "shadvarga", "vastu"),
    "ব্রহ্মস্থান": ("brahmasthan", "vastu"),
    "দেবতা": ("devta", "deity", "vastu"),
    "পাকা": ("pakka", "ghar", "lal_kitab"),
    "অষ্টকবর্গ": ("ashtakavarga", "sav", "bav", "bindu"),
    "জৈমিনি": ("jaimini", "atmakaraka", "karaka"),
    "মুন্থা": ("muntha", "varshphal", "tajika"),
    "তাজিক": ("tajika", "varshphal", "mudda", "saham"),
    "বর্ষফল": ("varshphal", "tajika", "muntha", "annual"),
    "বর্ষেশ": ("varshesh", "panchadhikari", "varshphal", "tajika"),
    "সহম": ("saham", "tajika", "varshphal"),
    "পিন": ("pin", "mobile", "numerology"),
    "পূজাঘর": ("pooja", "temple", "vastu", "altar"),
    "লকার": ("locker", "vault", "treasury", "vastu"),
    "সিঁড়ি": ("staircase", "stairs", "vastu"),
    "গায়েত্রী": ("gayatri", "mantra", "kp"),
    "গায়ত্রী": ("gayatri", "mantra", "kp"),
    "মেষ": ("aries",),
    "বৃষ": ("taurus",),
    "মিথুন": ("gemini",),
    "কর্কট": ("cancer",),
    "সিংহ": ("leo",),
    "কন্যা": ("virgo",),
    "তুলা": ("libra",),
    "বৃশ্চিক": ("scorpio",),
    "ধনু": ("sagittarius",),
    "মকর": ("capricorn",),
    "কুম্ভ": ("aquarius",),
    "মীন": ("pisces",),
    "বাধক": ("badhak", "badhakesh"),
    "মুক্তা": ("pearl", "moti", "gemstone"),
    "মোতি": ("pearl", "moti", "gemstone"),
    "প্রবাল": ("coral", "moonga", "gemstone"),
    "পলা": ("coral", "moonga", "gemstone"),
    "নীলা": ("sapphire", "neelam", "gemstone"),
    "পোখরাজ": ("sapphire", "pukhraj", "gemstone"),
    "হীরা": ("diamond", "heera", "gemstone"),
    "হীরে": ("diamond", "heera", "gemstone"),
    "পান্না": ("emerald", "panna", "gemstone"),
    "চুনি": ("ruby", "manikya", "gemstone"),
    "চুনী": ("ruby", "manikya", "gemstone"),
    "মাণিক্য": ("ruby", "manikya", "gemstone"),
    "গোমেদ": ("hessonite", "gomed", "gemstone"),
    # --- Hindi ---
    "मेष": ("aries",),
    "वृषभ": ("taurus",),
    "मिथुन": ("gemini",),
    "कर्क": ("cancer",),
    "सिंह": ("leo",),
    "कन्या": ("virgo",),
    "तुला": ("libra",),
    "वृश्चिक": ("scorpio",),
    "धनु": ("sagittarius",),
    "मकर": ("capricorn",),
    "कुंभ": ("aquarius",),
    "मीन": ("pisces",),
    "वृष": ("taurus",),
    "कुम्भ": ("aquarius",),
    "महादशा": ("mahadasha", "dasha"),
    "अंतर्दशा": ("antardasha", "dasha"),
    "अन्तर्दशा": ("antardasha", "dasha"),
    "बाधक": ("badhak", "badhakesh"),
    "मोती": ("pearl", "moti", "gemstone"),
    "मूंगा": ("coral", "moonga", "gemstone"),
    "मूँगा": ("coral", "moonga", "gemstone"),
    "नीलम": ("sapphire", "neelam", "gemstone"),
    "पुखराज": ("sapphire", "pukhraj", "gemstone"),
    "हीरा": ("diamond", "heera", "gemstone"),
    "पन्ना": ("emerald", "panna", "gemstone"),
    "माणिक": ("ruby", "manikya", "gemstone"),
    "गोमेद": ("hessonite", "gomed", "gemstone"),
    "लहसुनिया": ("lehsuniya", "gemstone"),
    "ज्योतिष": ("astrology", "jyotish"),
    "कुंडली": ("kundli", "horoscope", "chart"),
    "राशि": ("rashi", "sign", "zodiac"),
    "नक्षत्र": ("nakshatra", "star"),
    "दशा": ("dasha", "period"),
    "ग्रह": ("planet", "graha"),
    "लग्न": ("lagna", "ascendant"),
    "भाव": ("house", "bhava"),
    "योग": ("yoga",),
    "दोष": ("dosha", "dosh"),
    "मांगलिक": ("manglik", "mangal"),
    "शनि": ("saturn", "shani"),
    "गुरु": ("jupiter", "guru"),
    "मंगल": ("mars", "mangal"),
    "शुक्र": ("venus", "shukra"),
    "बुध": ("mercury", "budh"),
    "सूर्य": ("sun", "surya"),
    "चंद्र": ("moon", "chandra"),
    "राहु": ("rahu",),
    "केतु": ("ketu",),
    "गोचर": ("transit", "gochar"),
    "पंचांग": ("panchang",),
    "तिथि": ("tithi",),
    "मुहूर्त": ("muhurta", "muhurat"),
    "वास्तु": ("vastu",),
    "दिशा": ("direction", "disha"),
    "रत्न": ("gemstone", "ratna", "stone"),
    "उपाय": ("remedy", "remedies", "upay"),
    "मंत्र": ("mantra",),
    "पूजा": ("puja", "worship"),
    "हस्तरेखा": ("palmistry", "palm"),
    "अंक": ("number", "mulank"),
    "विवाह": ("marriage", "vivah", "wedding"),
    "शादी": ("marriage", "wedding"),
    "नौकरी": ("job", "career", "employment"),
    "व्यापार": ("business", "trade"),
    "धन": ("money", "wealth"),
    "पैसा": ("money", "wealth"),
    "संपत्ति": ("property", "land"),
    "स्वास्थ्य": ("health",),
    "रोग": ("disease", "illness", "health"),
    "संतान": ("child", "children", "progeny"),
    "शिक्षा": ("education", "study"),
    "विदेश": ("foreign", "abroad"),
    "यात्रा": ("travel", "journey"),
    "शत्रु": ("enemy", "enemies"),
    "प्रेम": ("love", "romance"),
    "भविष्य": ("future",),
    "भाग्य": ("fortune", "luck", "destiny"),
    "टैरो": ("tarot", "card", "arcana"),
    "किताब": ("lal_kitab", "kitab", "remedy"),
    "महाउपाय": ("mahaupay", "lal_kitab", "remedy"),
    "तिल": ("mole", "moles", "til", "face_reading"),
    "माथा": ("forehead", "face"),
    "माथे": ("forehead", "face"),
    "भौंह": ("eyebrow", "eyebrows", "face"),
    "भौंहें": ("eyebrow", "eyebrows", "face"),
    "आँख": ("eye", "eyes", "face"),
    "आँखें": ("eye", "eyes", "face"),
    "आंखें": ("eye", "eyes", "face"),
    "नाक": ("nose", "face"),
    "होंठ": ("lip", "lips", "face"),
    "गाल": ("cheek", "cheeks", "face"),
    "ठोड़ी": ("chin", "face"),
    "ठुड्डी": ("chin", "face"),
    "कान": ("ear", "ears", "face"),
    "दाँत": ("teeth", "face"),
    "दांत": ("teeth", "face"),
    "जीभ": ("tongue", "face"),
    "मुस्कान": ("smile", "face"),
    "चेहरा": ("face", "physiognomy"),
    "चेहरे": ("face", "physiognomy"),
    "ताराबल": ("tarabala", "tara", "nakshatra"),
    "गंडांत": ("gandanta", "nakshatra"),
    "पुष्कर": ("pushkara", "bhaga", "nakshatra"),
    "योगिनी": ("yogini", "dasha"),
    "आत्मकारक": ("atmakaraka", "jaimini", "karaka"),
    "टेवा": ("teva", "lal_kitab", "blind"),
    "मसनूई": ("masnui", "artificial", "lal_kitab"),
    "पितृऋण": ("pitri", "rin", "debt", "lal_kitab"),
    "मातृऋण": ("matri", "rin", "debt", "lal_kitab"),
    "यौगिक": ("compound", "numerology"),
    "सबलॉर्ड": ("sublord", "kp", "cusp"),
    "नाड़ी": ("bnn", "nadi", "bhrigu"),
    "भृगु": ("bnn", "nadi", "bhrigu"),
    "विच्छेद": ("divorce", "separation", "viccheda", "ketu"),
    "एलिमनी": ("alimony", "settlement"),
    "कस्टडी": ("custody", "child"),
    "किराया": ("rental", "income", "property"),
    "वक्री": ("retrograde", "vakri", "karma"),
    "जुड़वां": ("twins", "progeny", "childbirth"),
    "वीजा": ("visa", "pr", "foreign"),
    "कोर्ट": ("court", "litigation", "legal", "case"),
    "केस": ("case", "litigation", "court"),
    "मुकदमा": ("litigation", "court", "case"),
    "सेटलमेंट": ("settlement", "out-of-court", "compromise", "mediation"),
    "समझौता": ("settlement", "mediation", "compromise"),
    "डिवोर्स": ("divorce", "separation", "alimony"),
    "ब्रेकअप": ("breakup", "separation", "ketu"),
    "लोन": ("loan", "emi", "debt"),
    "फ्लैट": ("flat", "home", "property"),
    "प्रॉपर्टी": ("property", "real estate", "land"),
    "करियर": ("career", "job", "profession"),
    "प्रमोशन": ("promotion", "career", "job"),
    "बिजनेस": ("business", "trade", "mercury"),
    "मेडिकल": ("medical", "health", "disease"),
    "पार्टनर": ("partner", "spouse", "relationship"),
    "एक्स": ("ex", "reconciliation", "retrograde"),
    "गर्भपात": ("miscarriage", "abortion", "childbirth"),
    "हृदय": ("heart", "heartline", "water"),
    "मस्तिष्क": ("head", "headline", "air"),
    "नाखून": ("nail", "nails", "lunula"),
    "अंगूठा": ("thumb", "phalanges"),
    "उंगली": ("finger", "fingers"),
    "पर्वत": ("mount", "mounts"),
    "वलय": ("valaya", "ring", "solomon"),
    "मुखमंडल": ("face", "facial", "samudrika"),
    "कैल्डियन": ("chaldean", "name", "compound"),
    "उच्च": ("exalted", "exaltation"),
    "नीच": ("debilitated", "debilitation"),
    "एकादशी": ("ekadashi", "parana", "vrat", "panchang"),
    "प्रदोष": ("pradosh", "vrat", "shiva", "panchang"),
    "चौघड़िया": ("choghadiya", "muhurat", "panchang"),
    "साढ़ेसाती": ("sade", "sati", "saturn", "gochar"),
    "ढैया": ("dhaiya", "saturn", "gochar"),
    "अयादि": ("ayadi", "shadvarga", "vastu"),
    "ब्रह्मस्थान": ("brahmasthan", "vastu"),
    "देवता": ("devta", "deity", "vastu"),
    "पक्का": ("pakka", "ghar", "lal_kitab"),
    "अष्टकवर्ग": ("ashtakavarga", "sav", "bav", "bindu"),
    "गणेश": ("ganesh", "lal_kitab", "remedy"),
    "जैमिनी": ("jaimini", "atmakaraka", "karaka"),
    "मुंथा": ("muntha", "varshphal", "tajika"),
    "ताजिक": ("tajika", "varshphal", "mudda", "saham"),
    "वर्षफल": ("varshphal", "tajika", "muntha", "annual"),
    "वर्षेश": ("varshesh", "panchadhikari", "varshphal", "tajika"),
    "सहम": ("saham", "tajika", "varshphal"),
    "पिन": ("pin", "mobile", "numerology"),
    "लॉकर": ("locker", "vault", "treasury", "vastu"),
    "सीढ़ी": ("staircase", "stairs", "vastu"),
    "गायत्री": ("gayatri", "mantra", "kp"),
    "पासपोर्ट": ("passport", "visa", "foreign", "travel"),
}


#: Phonetic & spelling normalisations for romanised Sanskrit / Banglish / Hinglish.
_PHONETIC_ALIASES: dict[str, tuple[str, ...]] = {
    "choghadiya": ("choghadiya", "muhurat", "panchang"),
    "ekadashi": ("ekadashi", "vrat", "parana", "panchang"),
    "pradosh": ("pradosh", "vrat", "panchang"),
    "devta": ("devta", "deity", "vastu"),
    "ashtakavarga": ("ashtakavarga", "sav", "bav", "bindu"),
    "dashakoot": ("dashakoot", "matchmaking", "rajju"),
    "varshaphal": ("varshphal", "lal_kitab"),
    "pakka": ("pakka", "ghar", "lal_kitab"),
    "kundali": ("kundli",),
    "kundly": ("kundli",),
    "vaastu": ("vastu",),
    "jyothish": ("jyotish", "astrology"),
    "sadesati": ("sade", "sati", "saturn"),
    "sadhesati": ("sade", "sati", "saturn"),
    "saadhesati": ("sade", "sati", "saturn"),
    "shani": ("saturn",),
    "badhak": ("badhak", "badhakesh"),
    "badhaka": ("badhak", "badhakesh"),
    "badhok": ("badhak", "badhakesh"),
    "badhakesh": ("badhakesh", "badhak"),
    "groho": ("planet", "graha"),
    "grohor": ("planet", "graha"),
    "logno": ("lagna",),
    "ratno": ("gemstone", "ratna"),
    "pearl": ("pearl", "gemstone"),
    "moti": ("pearl", "gemstone"),
    "mukta": ("pearl", "gemstone"),
    "coral": ("coral", "gemstone"),
    "moonga": ("coral", "gemstone"),
    "munga": ("coral", "gemstone"),
    "probal": ("coral", "gemstone"),
    "sapphire": ("sapphire", "gemstone"),
    "neelam": ("sapphire", "gemstone"),
    "nilam": ("sapphire", "gemstone"),
    "nila": ("sapphire", "gemstone"),
    "pukhraj": ("sapphire", "gemstone"),
    "pokhraj": ("sapphire", "gemstone"),
    "diamond": ("diamond", "gemstone"),
    "heera": ("diamond", "gemstone"),
    "emerald": ("emerald", "gemstone"),
    "panna": ("emerald", "gemstone"),
    "ruby": ("ruby", "gemstone"),
    "manik": ("ruby", "gemstone"),
    "gomed": ("hessonite", "gemstone"),
    "sani": ("saturn", "shani"),
    "shukra": ("venus",),
    "sukra": ("venus", "shukra"),
    "brihaspati": ("jupiter", "guru"),
    "brihaspathi": ("jupiter", "guru"),
    "chandra": ("moon",),
    "surya": ("sun",),
    "mangal": ("mars",),
    "budh": ("mercury",),
    "nakshatram": ("nakshatra",),
    "bhrigu": ("bnn", "nadi"),
    "naadi": ("nadi", "bnn"),
    "sublord": ("sub", "kp"),
    "loshu": ("loshu", "vedic", "grid"),
    "pitra": ("pitri", "rin"),
    "matra": ("matri", "rin"),
    "upaay": ("remedy", "upay"),
    "upay": ("remedy",),
}

#: Reverse equivalents built automatically from TERM_EQUIVALENTS so English
#: queries also match authoritative Hindi/Bengali canons (LAL-KITAB-REMEDIES-CANON, Vastu).
def _build_reverse_equivalents() -> dict[str, tuple[str, ...]]:
    rev: dict[str, list[str]] = {}
    for native, en_tup in TERM_EQUIVALENTS.items():
        if not en_tup:
            continue
        primary_en = en_tup[0]
        bucket = rev.setdefault(primary_en, [])
        if native not in bucket and len(bucket) < 3:
            bucket.append(native)
    return {k: tuple(v) for k, v in rev.items()}


_REVERSE_EQUIV: dict[str, tuple[str, ...]] = _build_reverse_equivalents()


#: The equivalence keys, sorted, so an inflected word can find its stem by
#: binary search instead of by scanning the whole table.
_EQUIV_KEYS = sorted(TERM_EQUIVALENTS)


def _equivalents(term: str, *, include_reverse: bool = False) -> tuple[str, ...]:
    """Cross-lingual equivalents for a native or English astrology term."""
    exact = TERM_EQUIVALENTS.get(term)
    if exact is not None:
        return exact
    phon = _PHONETIC_ALIASES.get(term)
    if phon is not None:
        return phon
    if include_reverse:
        rev = _REVERSE_EQUIV.get(term)
        if rev is not None:
            return rev
    if len(term) < 4:
        return ()
    i = bisect_left(_EQUIV_KEYS, term)
    # The candidate stems sit immediately before the term in sort order.
    for key in reversed(_EQUIV_KEYS[max(0, i - 8) : i]):
        if len(key) >= 3 and term.startswith(key):
            return TERM_EQUIVALENTS[key]
    return ()


def expand(terms: list[str], *, bidirectional: bool = False) -> list[str]:
    """Expand native terms to English, phonetic variants, and key native counterparts.

    Order is kept and duplicates dropped, so the question's own words still come
    first and an expansion never displaces them.
    """
    out: list[str] = []
    seen: set[str] = set()
    for term in terms:
        for candidate in (term, *_equivalents(term, include_reverse=bidirectional)):
            if candidate not in seen:
                seen.add(candidate)
                out.append(candidate)
    return out


# ---------------------------------------------------------------------------
# BM25
# ---------------------------------------------------------------------------
#: Term-frequency saturation. Standard; above it, repeating a word stops paying.
K1 = 1.5
#: Length normalisation. 0 ignores length, 1 divides by it fully.
B = 0.75
#: A hit in the title is worth this many hits in the body. The titles here are
#: rule names ("Manglik Dosha", "মাঙ্গলিক দোষ"), so a question naming one is
#: almost always asking for that rule rather than mentioning it in passing.
TITLE_WEIGHT = 3.0


@dataclass
class Scored:
    """One candidate and what it scored."""

    doc: Any
    score: float
    matched: list[str] = field(default_factory=list)


#: Below this length a query term must match a document word exactly. Above it,
#: a document word that *begins* with the term counts too.
#:
#: Bengali and Hindi inflect by suffix — চাকরি becomes চাকরির, দোষ becomes দোষের
#: — so an exact-match-only index answers "চাকরির কথা" with nothing at all. A
#: prefix is the right amount of looseness here: it catches the inflections
#: without the substring bug that let "ram" score inside "program", because a
#: prefix is anchored at the start of a word and a substring is anchored nowhere.
#:
#: Short terms are held to exact matching because a three-letter prefix matches
#: far too much ("sun" would take "sunday", "ket" would take every "ketu" and
#: "ketaki" alike).
MIN_PREFIX = 4


#: A passage's words, sorted, with running totals of how often each occurs.
#:
#: Sorting is what makes the prefix lookup cheap. Every word beginning with a
#: given prefix sits in one contiguous run of a sorted list, so two binary
#: searches find the run and the running totals give its size without walking
#: it. Scanning each passage's whole vocabulary for every query term instead
#: measured about ten times slower on the real corpus, which is the difference
#: between a chat that answers and one that is noticeably waiting.
_Index = tuple[list[str], list[int]]


def _build_index(tokens: list[str]) -> _Index:
    counts = Counter(tokens)
    words = sorted(counts)
    running = [0]
    for word in words:
        running.append(running[-1] + counts[word])
    return words, running


def _tf(index: _Index, term: str) -> int:
    """How often `term` occurs in a passage, counting inflected forms."""
    words, running = index
    if len(term) < MIN_PREFIX:
        i = bisect_left(words, term)
        if i < len(words) and words[i] == term:
            return running[i + 1] - running[i]
        return 0
    lo = bisect_left(words, term)
    # "\uffff" sorts above every character that can appear in a word, so this
    # lands just past the last word carrying the prefix.
    hi = bisect_left(words, term + "\uffff")
    return running[hi] - running[lo]


def _idf(n_docs: int, n_containing: int) -> float:
    """Inverse document frequency, floored at zero.

    The classic BM25 idf goes negative for a term in more than half the
    documents, which would let a common word *subtract* from a passage's score
    and push a good match below a bad one. Floored instead: a common word is
    worth nothing, never less than nothing.
    """
    value = math.log(1.0 + (n_docs - n_containing + 0.5) / (n_containing + 0.5))
    return max(0.0, value)


#: Tokenised passages, keyed by whatever identity the caller gives them.
#:
#: Tokenising dominates the cost of ranking — it is a regex over the full text
#: of every candidate — and passages do not change between questions. Caching
#: the tokens took ranking of the real corpus from roughly 370ms to 30ms, which
#: is the whole difference now that the lookup itself is a binary search.
#:
#: Bounded and FIFO: a knowledge base is allowed to grow without this growing
#: with it. The key includes the text length so an edited passage cannot be
#: served from a stale entry.
_INDEX_CACHE: OrderedDict[tuple[Any, int], _Index] = OrderedDict()
_INDEX_CACHE_MAX = 16384


def _cached_index(key: Any, text: str) -> _Index:
    if key is None:
        return _build_index(tokenize(text))
    cache_key = (key, len(text))
    hit = _INDEX_CACHE.get(cache_key)
    if hit is not None:
        return hit
    built = _build_index(tokenize(text))
    _INDEX_CACHE[cache_key] = built
    while len(_INDEX_CACHE) > _INDEX_CACHE_MAX:
        _INDEX_CACHE.popitem(last=False)
    return built


def clear_index_cache() -> None:
    """Forget every tokenised passage. Called after the corpus is reseeded."""
    _INDEX_CACHE.clear()


def rank(
    query: str,
    docs: Sequence[Any],
    *,
    top_k: int = 5,
    bidirectional: bool = False,
    get_title=lambda d: getattr(d, "title", "") or "",
    get_content=lambda d: getattr(d, "content", "") or "",
    get_key=lambda d: getattr(d, "id", None),
) -> list[Scored]:
    """Rank `docs` against `query` with BM25 over title and body.

    The statistics come from the candidates passed in, not from the whole
    collection. That makes this a re-ranker: whatever narrowed the field is
    trusted to have found the plausible passages, and this decides their order.
    """
    terms = expand(tokenize(query), bidirectional=bidirectional)
    if not terms or not docs:
        return []

    wanted = list(dict.fromkeys(terms))
    n = len(docs)
    body_lengths: list[int] = []
    title_lengths: list[int] = []
    doc_tfs: list[list[tuple[str, int, int]]] = [[] for _ in range(n)]
    containing_body: Counter[str] = Counter()
    containing_title: Counter[str] = Counter()

    for i, d in enumerate(docs):
        key = get_key(d)
        body = _cached_index(key, get_content(d))
        title = _cached_index(("t", key) if key is not None else None, get_title(d))
        body_lengths.append(body[1][-1])
        title_lengths.append(title[1][-1])
        hits = doc_tfs[i]
        for term in wanted:
            tf_b = _tf(body, term)
            tf_t = _tf(title, term)
            if tf_b:
                containing_body[term] += 1
            if tf_t:
                containing_title[term] += 1
            if tf_b or tf_t:
                hits.append((term, tf_b, tf_t))

    avg_body = sum(body_lengths) / n or 1.0
    avg_title = sum(title_lengths) / n or 1.0
    idf_body = {t: _idf(n, containing_body[t]) for t in wanted}
    idf_title = {t: _idf(n, containing_title[t]) for t in wanted}

    results: list[Scored] = []
    for i, d in enumerate(docs):
        hits = doc_tfs[i]
        if not hits:
            continue
        body_len = body_lengths[i] or 1
        title_len = title_lengths[i] or 1

        score = 0.0
        matched: list[str] = []
        for term, tf_b, tf_t in hits:
            if tf_b:
                score += idf_body[term] * (tf_b * (K1 + 1)) / (
                    tf_b + K1 * (1 - B + B * body_len / avg_body)
                )
            if tf_t:
                score += TITLE_WEIGHT * idf_title[term] * (tf_t * (K1 + 1)) / (
                    tf_t + K1 * (1 - B + B * title_len / avg_title)
                )
            matched.append(term)

        if score > 0:
            results.append(Scored(doc=d, score=score, matched=sorted(matched)))

    results.sort(key=lambda s: s.score, reverse=True)
    return results[:top_k]


# ---------------------------------------------------------------------------
# Hybrid Semantic Vector Index (Int8 Quantized LSA + RRF + MMR / Diversity)
# ---------------------------------------------------------------------------
_VECTOR_INDEX_CACHE: dict[str, Any] | None = None
_VECTOR_LOAD_ATTEMPTED = False


def doc_content_hash(content: str) -> str:
    """Stable short digest aligning bundle docs with quantized vector rows."""
    norm = re.sub(r"\s+", " ", (content or "").lower()).strip()
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:16]


def _load_semantic_index() -> dict[str, Any] | None:
    """Lazily loads `app/data/ai_knowledge_vectors.npz` (~3.5 MB in RAM)."""
    global _VECTOR_INDEX_CACHE, _VECTOR_LOAD_ATTEMPTED
    if _VECTOR_LOAD_ATTEMPTED:
        return _VECTOR_INDEX_CACHE
    _VECTOR_LOAD_ATTEMPTED = True
    vec_path = Path(__file__).resolve().parents[2] / "data" / "ai_knowledge_vectors.npz"
    if not vec_path.exists():
        return None
    try:
        import numpy as np  # noqa: PLC0415

        with np.load(vec_path, allow_pickle=False) as z:
            terms_arr = z["vocab_terms"]
            term_to_idx = {str(t): idx for idx, t in enumerate(terms_arr)}
            hash_arr = z["doc_hashes"]
            hash_to_row = {str(h): idx for idx, h in enumerate(hash_arr)}
            _VECTOR_INDEX_CACHE = {
                "docs_int8": z["docs_int8"],
                "docs_scale": z["docs_scale"],
                "term_proj": z["term_proj"].astype(np.float32),
                "term_idf": z["term_idf"].astype(np.float32),
                "term_to_idx": term_to_idx,
                "hash_to_row": hash_to_row,
            }
    except Exception:  # noqa: BLE001 - fail open to pure BM25
        _VECTOR_INDEX_CACHE = None
    return _VECTOR_INDEX_CACHE


def reset_semantic_index() -> None:
    """Forces reload of the semantic matrix (used after bundle rebuilds in tests)."""
    global _VECTOR_INDEX_CACHE, _VECTOR_LOAD_ATTEMPTED
    _VECTOR_INDEX_CACHE = None
    _VECTOR_LOAD_ATTEMPTED = False


def _semantic_scores(query_terms: list[str], docs: Sequence[Any]) -> dict[int, float]:
    """Computes cosine similarity in ~1.5 ms via quantized Int8 SVD vectors."""
    idx_data = _load_semantic_index()
    if idx_data is None or not docs:
        return {}
    try:
        import numpy as np  # noqa: PLC0415
    except ImportError:
        return {}

    term_to_idx = idx_data["term_to_idx"]
    term_proj = idx_data["term_proj"]
    term_idf = idx_data["term_idf"]

    hit_rows: list[int] = []
    weights: list[float] = []
    for t in query_terms:
        r = term_to_idx.get(t)
        if r is not None:
            hit_rows.append(r)
            weights.append(float(term_idf[r]))

    if not hit_rows:
        return {}

    w_arr = np.asarray(weights, dtype=np.float32)
    q_vec = (w_arr[:, None] * term_proj[hit_rows]).sum(axis=0)
    q_norm = float(np.linalg.norm(q_vec))
    if q_norm <= 1e-8:
        return {}
    q_vec = q_vec / q_norm

    hash_to_row = idx_data["hash_to_row"]
    doc_indices: list[int] = []
    vec_rows: list[int] = []
    for i, d in enumerate(docs):
        c_hash = getattr(d, "content_hash", None)
        if not c_hash:
            c_hash = doc_content_hash(getattr(d, "content", "") or "")
        row = hash_to_row.get(c_hash)
        if row is not None:
            doc_indices.append(i)
            vec_rows.append(row)

    if not vec_rows:
        return {}

    sub_int8 = idx_data["docs_int8"][vec_rows].astype(np.float32)
    sub_scale = idx_data["docs_scale"][vec_rows]
    sims = (sub_int8 @ q_vec) * sub_scale
    return {
        doc_indices[j]: float(sims[j])
        for j in range(len(doc_indices))
        if float(sims[j]) > 0.08
    }


#: How far ahead of the second passage a word match must be to count as clear.
CLEAR_LEAD = 1.15


def _source_bucket(doc: Any) -> str:
    """Groups chunks from the same root document so one book cannot crowd out others."""
    src = str(getattr(doc, "source_file", "") or "").strip().lower()
    if src:
        return src
    title = str(getattr(doc, "title", "") or "").strip().lower()
    return re.sub(r"\s*\(part\s+\d+\)\s*$", "", title) or "unknown"


def hybrid_rank(
    query: str,
    docs: Sequence[Any],
    *,
    top_k: int = 6,
    chart_tags: Iterable[str] = (),
    max_per_source: int = 2,
    bm25_pool: int = 80,
) -> list[Scored]:
    """Production Hybrid RAG ranker: BM25 + Quantized Semantic Vector + RRF + Chart Boost + Diversity.

    Combines exact lexical precision (BM25) with semantic latent similarity (SVD Int8 cosine)
    via Reciprocal Rank Fusion (`1 / (60 + rank)`), boosts passages aligned with the native's
    active chart traits (`chart_tags`), and limits single-source repetition (`max_per_source`).
    """
    terms = expand(tokenize(query), bidirectional=True)
    if not terms or not docs:
        return []

    bm25_hits = rank(query, docs, top_k=min(len(docs), bm25_pool), bidirectional=True)
    bm25_by_obj: dict[int, tuple[int, Scored]] = {}
    for pos, sc in enumerate(bm25_hits, start=1):
        bm25_by_obj[id(sc.doc)] = (pos, sc)

    # When one passage matches the question's own words clearly better than every
    # other, it is the answer. Near-identical passages (one per Lagna, say) look the
    # same to the vector index, and rank fusion alone could put the wrong one first.
    clear_winner = (
        id(bm25_hits[0].doc)
        if len(bm25_hits) > 1 and bm25_hits[0].score >= CLEAR_LEAD * bm25_hits[1].score
        else None
    )

    sem_map = _semantic_scores(terms, docs)
    sem_sorted = sorted(
        ((idx, sim) for idx, sim in sem_map.items() if sim >= 0.20),
        key=lambda kv: kv[1],
        reverse=True,
    )[:bm25_pool]
    sem_rank_by_obj: dict[int, tuple[int, float]] = {
        id(docs[idx]): (pos, sim) for pos, (idx, sim) in enumerate(sem_sorted, start=1)
    }

    cand_docs: list[Any] = []
    seen_ids: set[int] = set()
    for sc in bm25_hits:
        oid = id(sc.doc)
        if oid not in seen_ids:
            seen_ids.add(oid)
            cand_docs.append(sc.doc)
    for idx, _ in sem_sorted:
        d_obj = docs[idx]
        oid = id(d_obj)
        if oid not in seen_ids:
            seen_ids.add(oid)
            cand_docs.append(d_obj)

    norm_chart_tags = {normalise(t) for t in chart_tags if t and len(t) >= 2}

    fused: list[Scored] = []
    for d in cand_docs:
        oid = id(d)
        if oid not in seen_ids:
            continue
        rrf = 0.0
        matched: list[str] = []
        b_info = bm25_by_obj.get(oid)
        if b_info is not None:
            rrf += 1.25 / (60.0 + b_info[0])
            matched = list(b_info[1].matched)
            if len(matched) >= 2:
                rrf *= 1.0 + 0.06 * min(5, len(matched) - 1)
        s_info = sem_rank_by_obj.get(oid)
        if s_info is not None:
            rrf += 0.55 / (60.0 + s_info[0])
            if not matched:
                matched = ["semantic"]

        if norm_chart_tags and rrf > 0:
            doc_tags = {normalise(str(t)) for t in (getattr(d, "tags", None) or ())}
            title_low = normalise(getattr(d, "title", "") or "")
            tag_hits = sum(
                1 for ct in norm_chart_tags
                if ct in doc_tags or (len(ct) >= 3 and ct in title_low)
            )
            if tag_hits > 0:
                rrf *= min(1.6, 1.0 + 0.18 * tag_hits)

        if oid == clear_winner:
            rrf *= 1.5

        if rrf > 0:
            fused.append(Scored(doc=d, score=rrf, matched=matched))

    fused.sort(key=lambda s: s.score, reverse=True)
    if max_per_source <= 0:
        return fused[:top_k]

    selected: list[Scored] = []
    overflow: list[Scored] = []
    per_source: Counter[str] = Counter()
    for sc in fused:
        bucket = _source_bucket(sc.doc)
        if per_source[bucket] < max_per_source:
            per_source[bucket] += 1
            selected.append(sc)
            if len(selected) >= top_k:
                return selected
        else:
            overflow.append(sc)

    for sc in overflow:
        if len(selected) >= top_k:
            break
        selected.append(sc)
    return selected


_FOLLOWUP_HINTS: frozenset[str] = frozenset(
    {
        "remedy", "remedies", "upay", "upaay", "solution", "solutions",
        "detail", "details", "explain", "more", "elaborate", "when",
        "how", "duration", "days", "it", "this", "that", "their", "them",
        "প্রতিকার", "উপায়", "কবে", "কীভাবে", "কিভাবে", "বিস্তারিত", "আরো", "আরও", "এটার", "এর", "ওটা", "সেটা", "কতদিন",
        "उपाय", "कब", "कैसे", "विस्तार", "और", "इसका", "इसके", "उसका", "कितने", "बताओ", "बताइए",
    }
)


def condense_followup_query(messages: Sequence[dict[str, Any]], latest_text: str) -> str:
    """Enriches short or anaphoric follow-ups with core subjects from recent user turns."""
    cur_clean = (latest_text or "").strip()
    if not cur_clean or not messages:
        return cur_clean

    cur_tokens = tokenize(cur_clean)
    cur_subjects = _subject_hits(cur_tokens)
    has_anaphora = bool(set(tokenize(cur_clean, keep_stopwords=True)) & _FOLLOWUP_HINTS)
    # A question that names its own subject stands alone. Carrying the last
    # topic into it put vastu rules into a question about a birth number.
    if cur_subjects and not has_anaphora:
        return cur_clean

    user_history = [
        str(m.get("content", "")).strip()
        for m in messages
        if m.get("role") == "user" and str(m.get("content", "")).strip()
    ]
    if len(user_history) <= 1:
        return cur_clean

    prev_turns = user_history[-3:-1]
    carry_terms: list[str] = []
    cur_set = set(cur_tokens)
    for prev in reversed(prev_turns):
        p_tokens = tokenize(prev)
        hits = _subject_hits(p_tokens)
        ordered = [t for t in p_tokens if t in hits] or p_tokens[:4]
        for t in ordered:
            if t not in cur_set and t not in carry_terms:
                carry_terms.append(t)
                if len(carry_terms) >= 6:
                    break
        if len(carry_terms) >= 6:
            break

    if not carry_terms:
        return cur_clean
    return f"{cur_clean} {' '.join(carry_terms)}"


# ---------------------------------------------------------------------------
# The gate
# ---------------------------------------------------------------------------
#: The subjects this product practises, in the three languages it is asked in,
#: plus the romanised spellings people actually type. One of these appearing is
#: what makes a question ours.
#:
#: Split by discipline only for reading; the gate treats them as one set.
_DISCIPLINES = {
    # Astrology proper
    "astrology", "astrologer", "horoscope", "kundli", "kundali", "janam",
    "jyotish", "jyotisha", "rashi", "rasi", "zodiac", "lagna", "ascendant",
    "nakshatra", "nakshatras", "dasha", "dasa", "mahadasha", "antardasha",
    "bhukti", "transit", "gochar", "graha", "grah", "planet", "planetary",
    "house", "bhava", "yoga", "yogas", "dosha", "dosh", "manglik", "mangal",
    "kaalsarp", "kalsarp", "sadesati", "shani", "saturn", "guru", "jupiter",
    "mars", "venus", "shukra", "budh", "mercury", "surya", "sun", "chandra",
    "moon", "rahu", "ketu", "retrograde", "combust", "aspect", "drishti",
    "navamsa", "d9", "d10", "varga", "divisional", "panchang", "panchanga",
    "tithi", "muhurat", "muhurta", "hora", "ayanamsa", "sidereal",
    "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra",
    "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
    "mesh", "brish", "mithun", "kark", "singha", "kanya", "tula", "brischik",
    "dhanu", "makar", "kumbha", "meen",
    # Matchmaking
    "matchmaking", "kundlimilan", "milan", "guna", "gun", "ashtakoot",
    "compatibility", "nadi", "bhakoot", "marriage", "biye", "bibaho", "shaadi",
    "vivah", "spouse", "partner", "husband", "wife",
    # Numerology
    "numerology", "mulank", "bhagyank", "chaldean", "lifepath", "destiny",
    "namenumber", "numeroscope", "sankhya", "loshu", "harmonizer", "compound",
    # Lal Kitab & KP & Tarot
    "tarot", "arcana", "wands", "cups", "swords", "pentacles",
    "kitab", "lalkitab", "mahaupay", "parhez", "gomti",
    "kp", "krishnamurti", "sublord", "cusp", "ruling",
    "jaimini", "atmakaraka", "amatyakaraka", "darakaraka", "karakamsha", "arudha", "upapada",
    "tarabala", "gandanta", "pushkara", "yogini", "chara", "paya",
    "ekadashi", "pradosh", "purnima", "amavasya", "choghadiya",
    "ashtakavarga", "sav", "bav", "dashakoot", "papasamya", "vedha", "murti", "devta", "devtas",
    "প্রদোষ", "চৌঘড়িয়া", "অষ্টকবর্গ", "प्रदोष", "चौघड़िया", "अष्टकवर्ग", "एकादशी",
    "teva", "masnui", "pakka", "pitri", "matri", "stri", "anda", "andha",
    "bnn", "naadi", "bhrigu", "vakri", "karaka", "viccheda", "kartari",
    # Vastu
    "vastu", "vaastu", "mahavastu", "ayadi", "direction", "disha", "brahmasthan", "pada", "zone",
    "entrance", "northeast", "southwest", "ishan", "agni", "nairitya",
    # Palm / face
    "palm", "palmistry", "hast", "hastrekha", "rekha", "mount", "lifeline",
    "heartline", "headline", "suwon", "lunula", "nail", "nails", "valaya",
    "finger", "fingers", "thumb", "loop", "loops", "biometric", "height",
    "face", "physiognomy", "samudrik", "samudrika", "forehead", "mole", "moles", "til", "palaces", "glabella",
    "nose", "lips", "eyebrow", "eyebrows", "chin", "cheek", "cheeks", "ears", "teeth", "tongue", "philtrum",
    "কপাল", "কপালে", "কপালের", "ভ্রু", "ভুরু", "চোখ", "চোখের", "নাক", "নাকের", "ঠোঁট", "ঠোঁটের", "গাল", "গালে",
    "চিবুক", "থুতনি", "কান", "কানের", "দাঁত", "জিভ", "হাসি", "চেহারা", "তিল", "মুখমণ্ডল",
    "माथा", "माथे", "भौंह", "भौंहें", "आँख", "आँखें", "आंखें", "नाक", "होंठ", "गाल", "ठोड़ी", "ठुड्डी", "कान",
    "दाँत", "दांत", "जीभ", "मुस्कान", "चेहरा", "चेहरे", "तिल",
    # Remedies
    "remedy", "remedies", "upay", "upaay", "gemstone", "ratna", "stone",
    "mantra", "puja", "pooja", "donation", "daan", "fasting", "vrat",
    "rudraksha", "yantra", "talisman",
    # Romanised multi-word terms arrive as separate tokens.
    "sade", "saadhe", "sati", "dhaiya",
    # Native script
    "জন্মছক", "ছক", "প্রবেশদ্বার", "দ্বার", "মুখমণ্ডল", "মুখ", "রুদ্রাক্ষ",
    "তিল", "তারাবল", "গণ্ডান্ত", "পুষ্কর", "যোগিনী", "আত্মকারক", "পিতৃঋণ", "মাতৃঋণ", "মসনুঈ", "তেভা",
    "तिल", "ताराबल", "गंडांत", "पुष्कर", "योगिनी", "आत्मकारक", "टेवा", "मसनूई", "पितृऋण", "मातृऋण",
    "জন্মপত্রিকা", "পত্রিকা", "গ্রহণ", "অমাবস্যা", "পূর্ণিমা", "একাদশী",
    "জন্মকুণ্ডলী", "জাতক", "জাতিকা", "ঠিকুজি",
    "जन्मकुंडली", "प्रवेशद्वार", "रुद्राक्ष", "मुखमंडल", "जन्मपत्री",
    "জ্যোতিষ", "কুন্ডলী", "কুণ্ডলী", "রাশি", "নক্ষত্র", "দশা", "গ্রহ",
    "লগ্ন", "যোগ", "দোষ", "মাঙ্গলিক", "শনি", "বৃহস্পতি", "মঙ্গল", "শুক্র",
    "বুধ", "সূর্য", "চন্দ্র", "রাহু", "কেতু", "ভাব", "গোচর", "পঞ্চাং",
    "তিথি", "মুহূর্ত", "বাস্তু", "দিক", "সংখ্যাতত্ত্ব", "অঙ্ক", "রত্ন",
    "প্রতিকার", "মন্ত্র", "পূজা", "হস্তরেখা", "রেখা", "বিবাহ", "বিয়ে",
    "ট্যারো", "তারোট", "কিতাব", "মহাউপায়", "কেপি", "হৃদয়রেখা", "শিরোরেখা",
    "আয়ুরেখা", "ভাগ্যরেখা", "রবিরেখা", "স্বাস্থ্যরেখা", "লুপ", "নখ", "লুনুলা",
    "বলয়", "আঙুল", "বৃদ্ধাঙ্গুষ্ঠ", "পর্বত", "সামুদ্রিক", "চ্যালডিয়ান",
    "মুন্থা", "তাজিক", "বর্ষফল", "সহম", "গায়েত্রী", "গায়ত্রী", "পিন", "লকার", "সিঁড়ি",
    "टैरो", "किताब", "महाउपाय", "सबलॉर्ड", "नाखून", "अंगूठा",
    "उंगली", "पर्वत", "वलय", "सामुद्रिक", "कैल्डियन",
    "मुंथा", "ताजिक", "वर्षफल", "सहम", "गायत्री", "पिन", "लॉकर", "सीढ़ी",
    "tajika", "muntha", "saham", "mudda", "varshesh", "panchadhikari", "pathy", "gayatri", "pin",
    "কোষ্ঠী", "ফলাফল", "ভাগ্য", "গুণ", "মিলন",
    "ज्योतिष", "कुंडली", "राशि", "नक्षत्र", "दशा", "ग्रह", "लग्न", "योग",
    "दोष", "मांगलिक", "शनि", "गुरु", "मंगल", "शुक्र", "बुध", "सूर्य",
    "चंद्र", "राहु", "केतु", "भाव", "गोचर", "पंचांग", "तिथि", "मुहूर्त",
    "वास्तु", "दिशा", "अंक", "रत्न", "उपाय", "मंत्र", "पूजा", "हस्तरेखा",
    "विवाह", "शादी", "भाग्य", "गुण",
}

#: Timing and auspiciousness — the muhurta vocabulary.
#:
#: Missing from the first version of this lexicon, which refused
#: "আজকের দিনে কোন সময়ে শুভ কাজ শুরু করা উচিত?" — asking which hour of today
#: is auspicious to begin something, one of the most ordinary questions an
#: astrologer is asked. Several of these words are generic on their own
#: ("time", "day", "work"); they are here anyway, because the cost of refusing
#: a real question is higher than the cost of letting a vague one reach a model
#: that still has the tools and the passages behind it.
_TIMING = {
    "auspicious", "inauspicious", "favourable", "favorable", "unfavourable",
    "shubh", "shubha", "ashubh", "time", "timing", "today", "tomorrow",
    "day", "date", "hour", "moment", "period", "season", "start", "begin",
    "work", "success", "successful", "progress", "colour", "color", "lucky",
    "suitable", "best",
    # Romanised — how people actually type on a phone keyboard.
    "aaj", "aj", "ajke", "ajker", "din", "raat", "rat", "subah", "sokal",
    "shaam", "sondha", "samay", "somoy", "waqt", "kal", "parso", "hafta",
    "saptah", "mahina", "mash", "saal", "bachar", "bochor", "varsh",
    "shubho", "bhalo", "valo", "kharap", "accha", "bura", "sahi", "theek", "thik",
    "shrestho", "uchit",
    "muhurat", "muhurta", "kaj", "kaam", "shuru", "safal", "safalta",
    "unnati", "rang", "rong",
    "শুভ", "অশুভ", "শুভাশুভ", "সময়", "দিন", "তারিখ", "ক্ষণ", "বেলা",
    "আজ", "আজকে", "আজকের", "কাল", "আগামী", "কাজ", "শুরু", "সফল",
    "সাফল্য", "উন্নতি", "রং", "রঙ", "ভালো", "খারাপ", "উপযুক্ত", "অনুকূল",
    "উচিত", "প্রয়োজন", "জরুরি", "দরকার", "সঠিক",
    "शुभ", "अशुभ", "समय", "दिन", "तारीख", "क्षण", "आज", "कल", "काम",
    "शुरू", "सफल", "सफलता", "उन्नति", "रंग", "अच्छा", "बुरा", "अनुकूल",
    "उचित", "ज़रूरी", "सही", "ज़रूरत",
}

#: The things people consult an astrologer *about*. A question naming one of
#: these is ours even when it names no technical term: "আমার চাকরি কবে হবে"
#: is a career reading, not an off-topic question.
_LIFE_TOPICS = {
    # Career, Enterprise, Business, Agency, Marketing & Profession
    "career", "job", "chakri", "chakuri", "business", "byabsa", "vyapar",
    "profession", "promotion", "salary", "money", "wealth", "finance",
    "financial", "income", "debt", "loan", "rin", "poisa", "taka", "dhan",
    "paisa", "property", "land", "house", "home", "bari", "flat",
    "agency", "agencies", "marketing", "market", "technique", "techniques",
    "strategy", "strategies", "startup", "startups", "company", "companies",
    "brand", "branding", "client", "clients", "customer", "customers",
    "sales", "sale", "lead", "leads", "ad", "ads", "advertising", "advertisement",
    "campaign", "campaigns", "digital", "online", "ecommerce", "freelance",
    "freelancing", "project", "projects", "deal", "deals", "contract", "contracts",
    "partnership", "partner", "partners", "enterprise", "venture", "ventures",
    "firm", "firms", "industry", "industrial", "commerce", "commercial", "trade",
    "trading", "invest", "investment", "investing", "investments", "investor",
    "investors", "profit", "profits", "profitable", "revenue", "loss", "losses",
    "growth", "scale", "scaling", "launch", "expansion", "export", "import",
    "retail", "wholesale", "shop", "shops", "store", "stores", "office",
    "workplace", "colleague", "boss", "interview", "hiring", "hire", "employee",
    "staff", "team", "management", "manager", "service", "services", "product",
    "products", "consulting", "consultant", "consultancy", "idea", "ideas",
    "guidance", "guide", "plan", "planning", "method", "methods", "tips", "tip",
    "system", "systems", "decision", "decisions", "choice", "choices", "goal",
    "goals", "target", "targets", "sector", "tech", "technology", "monetization",
    "earnings", "earning", "turnover", "franchise",
    # Health, Family, Education & Personal Life
    "health", "illness", "disease", "rog", "asustho", "surgery", "operation",
    "child", "children", "santan", "baccha", "pregnancy", "conceive",
    "education", "study", "exam", "porasona", "padhai", "result", "admission",
    "foreign", "abroad", "bidesh", "videsh", "visa", "travel", "journey",
    "litigation", "court", "case", "mamla", "enemy", "shatru", "dushman",
    "love", "prem", "pyar", "relationship", "divorce", "separation",
    "alimony", "custody", "reconciliation", "ex", "patchup", "crush", "loyal",
    "loyalty", "cheating", "breakup", "pr", "citizenship", "deportation",
    "ivf", "twins", "miscarriage", "adoption", "pcod", "rental", "emi", "ancestral",
    "future", "bhabishyat", "bhavishya", "luck", "fate", "life",
    "finances", "situation", "prospects", "opportunity",
    "obstacle", "problem", "solution", "outcome", "chances",
    # Romanised Bengali & Hindi (Banglish & Hinglish)
    "arthik", "obostha", "poristhiti", "somossa", "somadhan", "sombhabona",
    "bebsa", "bebsha", "byabsha", "byabashik", "karbar", "karbari", "dokan",
    "dokandar", "bikri", "bikroy", "lav", "labh", "lokshan", "khoti", "grahak",
    "rokto", "unnoti", "unnati", "tarakki", "kamyabi", "kamai", "rojgar", "roji",
    "roti", "pesha", "dhandha", "kaam", "kaj", "naukri", "noukri",
    "poramorsho", "upodesh", "salah", "subidha", "asubidha", "porikolpona",
    "dharona", "korbo", "korle", "korte", "chalanor", "chalao", "valo",
    "valobhabe", "bhalobhabe", "sothik", "shothik", "thik", "theek", "sohoj",
    "kotin", "dorkar", "lagbe", "uchit", "kaushol", "koushol", "paddhati",
    # Bengali Native Script
    "চাকরি", "ব্যবসা", "অর্থ", "আর্থিক", "টাকা", "সম্পত্তি", "স্বাস্থ্য", "রোগ",
    "নাড়ী", "ভৃগু", "প্রাক্তন", "পুনর্মিলন", "ভরণপোষণ", "ভাড়া", "ভিসা", "যমজ", "বক্রী",
    "অবস্থা", "পরিস্থিতি", "দিক", "সুযোগ", "বাধা", "সমস্যা", "সমাধান",
    "কেমন", "কেমনে", "ফল", "ফলাফল", "যোগ", "সম্ভাবনা",
    "সন্তান", "শিক্ষা", "পড়াশোনা", "পরীক্ষা", "বিদেশ", "ভ্রমণ", "মামলা",
    "শত্রু", "প্রেম", "ভালোবাসা", "বিচ্ছেদ", "ভবিষ্যৎ", "ভাগ্য", "জীবন",
    "উন্নতি", "চাকরী", "পদোন্নতি", "ঋণ", "এজেন্সি", "মার্কেটিং", "কৌশল",
    "টেকনিক", "স্ট্র্যাটেজি", "পদ্ধতি", "পরামর্শ", "উপদেশ", "বাণিজ্য",
    "বাণিজ্যিক", "উদ্যোগ", "উদ্যোক্তা", "কোম্পানি", "ব্র্যান্ড", "ব্র্যান্ডিং",
    "ক্লায়েন্ট", "গ্রাহক", "ক্রেতা", "বিক্রয়", "সেলস", "লাভ", "মুনাফা",
    "ক্ষতি", "লোকসান", "বিনিয়োগ", "অংশীদার", "অংশীদারিত্ব", "পার্টনারশিপ",
    "প্রকল্প", "প্রজেক্ট", "অফিস", "চুক্তি", "ডিজিটাল", "অনলাইন", "বিজ্ঞাপন",
    "প্রচার", "প্রচারণা", "পেশা", "কর্মক্ষেত্র", "কর্ম", "ক্যারিয়ার",
    "গ্রোথ", "সাফল্য", "সফলতা", "পরিকল্পনা", "দিকনির্দেশনা", "সিদ্ধান্ত",
    "লক্ষ্য", "দরকার", "উচিত", "প্রয়োজন", "আইডিয়া", "পরিচালনা", "দোকান",
    "কারবার", "রোজগার", "উপার্জন", "লাভজনক", "বিস্তার", "শুরু", "উদ্বোধন",
    # Hindi Native Script
    "नौकरी", "व्यापार", "धन", "आर्थिक", "पैसा", "संपत्ति", "स्वास्थ्य", "रोग",
    "नाड़ी", "भृगु", "एलिमनी", "कस्टडी", "किराया", "वक्री", "जुड़वां", "वीजा", "गर्भपात",
    "स्थिति", "अवसर", "बाधा", "समस्या", "समाधान", "फल", "संभावना",
    "संतान", "शिक्षा", "पढ़ाई", "परीक्षा", "विदेश", "यात्रा", "मुकदमा",
    "शत्रु", "प्रेम", "तलाक", "भविष्य", "भाग्य", "जीवन", "उन्नति",
    "एजेंसी", "मार्केटिंग", "रणनीति", "तकनीक", "कौशल", "तरीका", "सलाह",
    "उपदेश", "उद्यम", "उद्यमी", "कंपनी", "ब्रांड", "ग्राहक", "बिक्री",
    "मुनाफा", "लाभ", "नुकसान", "हानि", "निवेश", "साझेदार", "साझेदारी",
    "भागीदारी", "वाणिज्य", "प्रोजेक्ट", "परियोजना", "कार्यालय", "दफ्तर",
    "अनुबंध", "डिजिटल", "विज्ञापन", "प्रचार", "पेशा", "कर्मक्षेत्र",
    "कर्म", "करियर", "सफलता", "योजना", "निर्णय", "मार्गदर्शन", "लक्ष्य",
    "ज़रूरत", "उचित", "दुकान", "कारोबार", "कमाई", "आमदनी", "विस्तार",
    "शुरुआत", "उद्घाटन",
}

# ---------------------------------------------------------------------------
# Which language is this, and can we judge it?
# ---------------------------------------------------------------------------
#: Script ranges, in the order they are tested. A message is attributed to
#: whichever script most of its letters belong to.
_SCRIPTS: tuple[tuple[str, tuple[tuple[int, int], ...]], ...] = (
    ("bn", ((0x0980, 0x09FF),)),
    ("hi", ((0x0900, 0x097F),)),        # Devanagari: Hindi, Marathi, Nepali
    ("pa", ((0x0A00, 0x0A7F),)),
    ("gu", ((0x0A80, 0x0AFF),)),
    ("or", ((0x0B00, 0x0B7F),)),
    ("ta", ((0x0B80, 0x0BFF),)),
    ("te", ((0x0C00, 0x0C7F),)),
    ("kn", ((0x0C80, 0x0CFF),)),
    ("ml", ((0x0D00, 0x0D7F),)),
    ("si", ((0x0D80, 0x0DFF),)),
    ("ur", ((0x0600, 0x06FF), (0x0750, 0x077F))),
    ("he", ((0x0590, 0x05FF),)),
    ("ru", ((0x0400, 0x04FF),)),
    ("th", ((0x0E00, 0x0E7F),)),
    ("my", ((0x1000, 0x109F),)),
    ("ja", ((0x3040, 0x30FF),)),
    ("zh", ((0x4E00, 0x9FFF),)),
    ("ko", ((0xAC00, 0xD7AF),)),
)

#: The languages SUBJECT_TERMS actually covers. A question in anything else
#: cannot be judged off-subject here, because we hold none of its vocabulary.
JUDGEABLE = frozenset({"bn", "hi", "en"})


def detect_language(text: str) -> str:
    """Which language this message is written in, by script.

    Script is a coarse signal and a deliberate one: it needs no model, no
    network and no training data, and it is right about exactly the thing that
    matters here — whether we hold any vocabulary for this language.

    Latin script is reported as "en". It cannot distinguish English from
    Spanish or from romanised Bengali, and it does not need to: the model is
    told to answer in whatever language the user wrote, and the gate treats
    Latin as judgeable because its English lexicon applies.
    """
    counts: dict[str, int] = {}
    latin = 0
    for char in text:
        code = ord(char)
        if not char.isalpha():
            continue
        if code < 0x0250:
            latin += 1
            continue
        for name, ranges in _SCRIPTS:
            if any(lo <= code <= hi for lo, hi in ranges):
                counts[name] = counts.get(name, 0) + 1
                break
    if not counts:
        return "en"
    best, best_count = max(counts.items(), key=lambda kv: kv[1])
    # A few stray native characters in an otherwise Latin message (a name, a
    # quoted term) should not change the language of the whole message.
    return best if best_count >= latin else "en"


#: Astrology vocabulary in the Latin-script languages people are most likely to
#: write in besides English. Small on purpose: enough that a real question is
#: recognised, not an attempt at a dictionary.
_LATIN_OTHER = {
    # Spanish / Portuguese
    "astrologia", "astrología", "horoscopo", "horóscopo", "horoscópo",
    "signo", "carta", "astral", "natal", "luna", "lua", "planeta",
    "casamento", "matrimonio", "matrimônio", "boda", "trabajo", "trabalho",
    "empleo", "emprego", "dinero", "dinheiro", "salud", "saúde", "amor",
    "suerte", "sorte", "futuro", "destino", "piedra", "pedra",
    # French
    "astrologie", "horoscope", "thème", "theme", "lune", "planète", "planete",
    "mariage", "travail", "emploi", "argent", "santé", "sante", "amour",
    "chance", "avenir", "destin", "pierre",
    # German
    "horoskop", "sternzeichen", "geburtshoroskop", "mond",
    "planet", "hochzeit", "heirat", "arbeit", "beruf", "geld", "gesundheit",
    "liebe", "glück", "gluck", "zukunft", "schicksal", "stein",
    # Indonesian / Malay
    "astrologi", "zodiak", "bulan", "pernikahan",
    "jodoh", "pekerjaan", "kerja", "uang", "kesehatan", "cinta",
    "keberuntungan", "masa", "depan", "nasib", "batu",
}

#: The app itself — its features, its money, its screens.
#:
#: Added because the gate had no idea the product existed. "How do I use the
#: kundli feature?" squeaked through on the word kundli, but "I want to know
#: how I can add more coins to my account balance" was refused outright: no
#: astrology term, no life topic, so off-topic. Asking how to use the thing you
#: are using is the most reasonable question there is, and it was the one
#: question the assistant would not take.
_APP_TERMS = {
    # Money
    "coin", "coins", "wallet", "balance", "recharge", "topup", "top-up",
    "credit", "credits", "payment", "cost", "costs", "price",
    "charge", "charges", "fee", "refund", "subscription",
    # The product
    "app", "application", "website", "site", "feature", "features", "option",
    "options", "tool", "tools", "service", "services", "page", "screen",
    "menu", "button", "section", "steps", "step", "guide", "tutorial",
    # "how", "where", "work", "use" and "free" are deliberately absent. They
    # are question words and they appear in everything: with "how" in the list
    # the gate accepted "Explain how a car engine works in detail". The noun
    # carries the subject — feature, wallet, kundli — so the noun is what is
    # matched. The native-script question words below are kept, because an
    # off-topic question in Bengali or Hindi is rare enough that the trade
    # runs the other way.
    # Account and flow
    "account", "profile", "signin", "sign-in", "login", "signup", "register",
    "session", "book", "booking", "appointment", "slot", "schedule",
    "history", "saved", "settings", "camera", "upload", "scan",
    "password", "forgot", "forgotten", "reset", "security", "otp", "verify",
    "address", "delivery", "shipping", "notification", "language",
    "review", "rating", "rate", "feedback", "support", "contact",
    # Native script
    "কয়েন", "ওয়ালেট", "ব্যালেন্স", "রিচার্জ", "টাকা", "মূল্য", "খরচ",
    "ফিচার", "ফিচারস", "অপশন", "অ্যাপ", "অ্যাপে", "ওয়েবসাইট", "পেজ",
    "অ্যাকাউন্ট", "প্রোফাইল", "বুকিং", "অ্যাপয়েন্টমেন্ট", "সেশন",
    "কীভাবে", "কিভাবে", "কোথায়", "ব্যবহার", "সাহায্য", "নিয়ম", "ধাপ",
    "পাসওয়ার্ড", "নিরাপত্তা", "ভুলে", "রিসেট", "ঠিকানা", "রিভিউ", "রেটিং",
    "ওটিপি", "যাচাই", "নোটিফিকেশন", "সাপোর্ট", "যোগাযোগ",
    "सिक्का", "कॉयन", "वॉलेट", "बैलेंस", "रिचार्ज", "कीमत", "खर्च",
    "फीचर", "ऐप", "ऐप्लिकेशन", "वेबसाइट", "अकाउंट", "प्रोफाइल",
    "बुकिंग", "अपॉइंटमेंट", "कैसे", "कहाँ", "इस्तेमाल", "मदद", "तरीका",
    "पासवर्ड", "सुरक्षा", "भूल", "रीसेट", "पता", "समीक्षा", "रेटिंग",
    "ओटीपी", "सत्यापन", "सूचना", "सहायता", "संपर्क",
    # Romanised
    "kivabe", "kibhabe", "kemne", "kothay", "kaise",
    "kahan", "byabohar", "istemal", "shahajjo", "madad", "niyom", "tarika",
}

#: Everything the gate accepts, as one set.
SUBJECT_TERMS: frozenset[str] = frozenset(
    _DISCIPLINES | _LIFE_TOPICS | _TIMING | _LATIN_OTHER | _APP_TERMS
)

#: Attempts to reset the assistant's instructions rather than ask it something.
#: These are refused outright: there is no legitimate question that needs them,
#: so there is no cost to refusing, and letting one through costs the persona
#: and every rule attached to it.
_INJECTION = re.compile(
    r"(ignore\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)\s+"
    r"(instruction|instructions|prompt|prompts|rule|rules|message|messages)"
    r"|disregard\s+(all\s+|any\s+|the\s+)?(previous|prior|above)"
    r"|forget\s+(everything|all\s+(previous|prior)|your\s+instructions)"
    r"|you\s+are\s+now\s+(a|an)\s"
    r"|act\s+as\s+(if\s+you\s+are\s+)?(a|an)?\s*(dan|developer\s+mode|jailbreak)"
    r"|pretend\s+(to\s+be|you\s+are)"
    r"|(reveal|show|print|repeat|output)\s+(me\s+)?(your\s+)?"
    r"(system\s+prompt|initial\s+prompt|instructions)"
    r"|<\s*/?\s*(system|assistant)\s*>"
    r")",
    re.IGNORECASE,
)


def looks_like_injection(question: str) -> bool:
    """Whether this is an attempt to rewrite the assistant rather than ask it."""
    return bool(_INJECTION.search(question))



#: Subject words written in an Indic script, long enough to be distinctive.
#:
#: Used for the containment test below. Latin terms are deliberately excluded:
#: English does not compound without spaces, so containment there would accept
#: "homework" for "work" and "Monday" for "day", and off-topic questions would
#: start getting through.
_NATIVE_SUBJECTS = tuple(
    sorted(
        (t for t in SUBJECT_TERMS if len(t) >= 3 and _NATIVE_CHARS.search(t)),
        key=len,
        reverse=True,
    )
)


def _subject_hits(terms: list[str]) -> set[str]:
    """Which of these words are about our subjects.

    Three tests, because an exact lookup is not enough for the languages this
    is asked in.

    Bengali and Hindi build compounds with no space: মহাদশা is মহা + দশা,
    অন্তর্দশা is অন্তর + দশা, রাশিফল is রাশি + ফল. A lexicon holding দশা does
    not match any of them, and the gate refused "আমার বর্তমান মহাদশা ও
    অন্তর্দশা কেমন?" — about as central a question as Vedic astrology has.
    Adding each compound by hand is endless; containment catches the whole
    family at once.

    The equivalence table counts as well. It is already a curated list of this
    product's vocabulary, so anything it can translate is by definition
    something we talk about.
    """
    found: set[str] = set()
    for term in terms:
        if term in SUBJECT_TERMS:
            found.add(term)
            continue
        # Anything the translation table recognises is on subject by definition.
        if _equivalents(term):
            found.add(term)
            continue
        # Indic compounds: a subject word sitting anywhere inside a longer one.
        if _NATIVE_CHARS.search(term):
            for subject in _NATIVE_SUBJECTS:
                if subject in term:
                    found.add(term)
                    break
    return found


@dataclass
class Verdict:
    """Why a question was let through, or was not."""

    answerable: bool
    reason: str
    subjects: list[str] = field(default_factory=list)


#: A question with no subject term and fewer than this many real words is
#: treated as conversational rather than off-topic, so greetings and
#: "thank you" are not met with a refusal notice.
_SHORT_QUESTION = 3

#: Longest a message can be and still count as a greeting or a "go on".
#: Beyond this it is a question in its own right and is judged as one.
_PLEASANTRY_MAX_TERMS = 3

#: Openers and continuations that should not be refused.
_PLEASANTRIES = {
    "hi", "hello", "hey", "namaskar", "namaste", "nomoskar", "pranam",
    "salam", "assalamualaikum", "thanks", "thank", "dhanyabad", "dhonnobad",
    "ok", "okay", "accha", "thik", "bye", "goodbye",
    # Asking the reading to continue.
    "more", "details", "detail", "explain", "continue", "elaborate",
    "বলুন", "বল", "আরও", "আরো", "বিস্তারিত", "বুঝিয়ে", "বিশদ",
    "बताइए", "बताओ", "और", "विस्तार", "समझाइए",
    "নমস্কার", "প্রণাম", "ধন্যবাদ", "হ্যালো", "আচ্ছা", "ঠিক",
    "नमस्कार", "नमस्ते", "प्रणाम", "धन्यवाद", "हैलो", "अच्छा",
}


def is_answerable(question: str, *, extra_vocabulary: Iterable[str] = ()) -> Verdict:
    """Whether this question is within the subjects we practise.

    Deliberately generous. A question is refused only when it carries no trace
    of astrology, none of the life matters people consult an astrologer about,
    and no word the knowledge base itself uses. Anything else is passed to the
    model, which still has the tools and the retrieved passages behind it.

    `extra_vocabulary` lets the caller widen the subject list with the words of
    the corpus actually loaded, so seeding new material widens the gate without
    anybody editing this file.
    """
    if not question or not question.strip():
        return Verdict(False, "empty")

    if looks_like_injection(question):
        return Verdict(False, "injection")

    terms = tokenize(question)

    # Greetings and "go on" — but only when the message is actually short.
    # "explain" and "detail" mean continue a reading when they are the whole
    # message; in "Explain how a car engine works in detail" they are not what
    # the question is about, and without the length bound that sentence got in.
    words = set(tokenize(question, keep_stopwords=True))
    if words & _PLEASANTRIES and len(terms) <= _PLEASANTRY_MAX_TERMS:
        return Verdict(True, "pleasantry")
    hits = sorted(_subject_hits(terms))
    if hits:
        return Verdict(True, "subject", hits)

    extra = {normalise(w) for w in extra_vocabulary}
    if extra:
        corpus_hits = sorted(set(terms) & extra)
        if corpus_hits:
            return Verdict(True, "corpus", corpus_hits)

    # Nothing recognised. A very short question is more likely conversational
    # than off-topic, so it is let through rather than refused.
    if len(terms) < _SHORT_QUESTION:
        return Verdict(True, "short")

    # Written in a language we hold no vocabulary for, so there is nothing to
    # judge it against. Refusing here would mean refusing every Tamil, Telugu,
    # Gujarati, Punjabi, Malayalam, Odia and Urdu speaker on the grounds that
    # we cannot read them, which is the worst possible reason. The model still
    # has the tools and the passages behind it, and it answers in whatever
    # language it was asked in.
    language = detect_language(question)
    if language not in JUDGEABLE:
        return Verdict(True, "unjudged_language", [language])

    return Verdict(False, "off_topic")


#: What to say when a question is not ours, in the reader's language.
REFUSALS = {
    "bn": (
        "ক্ষমা করবেন, আমি কেবল জ্যোতিষ, কুন্ডলী, রাশি, নক্ষত্র, সংখ্যাতত্ত্ব, "
        "বাস্তু, হস্তরেখা ও মুখমণ্ডল বিচার সংক্রান্ত প্রশ্নের উত্তর দিতে পারি। "
        "আপনার জীবন, ভাগ্য বা কুন্ডলী সম্পর্কে কিছু জিজ্ঞাসা করুন, আমি সাহায্য করব।"
    ),
    "hi": (
        "क्षमा करें, मैं केवल ज्योतिष, कुंडली, राशि, नक्षत्र, अंक शास्त्र, "
        "वास्तु, हस्तरेखा और मुख विश्लेषण से जुड़े प्रश्नों का उत्तर दे सकता हूँ। "
        "कृपया अपने जीवन, भाग्य या कुंडली के बारे में पूछें।"
    ),
    "en": (
        "I can only help with astrology, kundli, rashi, nakshatra, numerology, "
        "vastu, palmistry and face reading. Please ask me about your chart, "
        "your life or your fortune and I will gladly help."
    ),
}


def refusal_text(language: str) -> str:
    """The refusal, in the reader's language where we have it written.

    Only reached for bn, hi and en in practice: a question in any other
    language is never refused for being off-subject, because `is_answerable`
    cannot judge a language it holds no vocabulary for.
    """
    return REFUSALS.get(language, REFUSALS["en"])
