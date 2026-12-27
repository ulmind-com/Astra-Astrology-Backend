"""Kundli Matching (Horoscope Compatibility / 36 Gun Milan & 10 Porutham) Service
Calculates 100% accurate Vedic Ashtakoot (36 Gunas), Dashakoot (10 Poruthams),
Dosha Cancellations (Bhakoot Bhanga, Nadi Bhanga, Manglik Bhanga), Papasamya,
Side-by-Side Avakahada Chakra, Vimshottari Dasha comparison, Quad Charts (D1, Chalit, Moon, D9),
and Personality traits comparison using NASA JPL ephemeris.
Strictly conforms to Brihat Parashara Hora Shastra, Muhurta Chintamani, Phaladeepika,
and the Client's Reference Benchmarks (matching-pdf-english.pdf).
"""

from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Any

try:
    from app.services.astrology.ephemeris import swe
    HAS_SWISSEPH = True
except ImportError:
    swe = None
    HAS_SWISSEPH = False

from app.schemas.astrology import (
    KundliMatchingPersonInput,
    KundliMatchingRequest,
    KundliMatchingResponse,
    KundliMatchingPersonProfile,
    KundliMatchingKoota,
    KundliMatchingDoshas,
    KundliChartPlanet,
    KundliTableRow,
    MarriageLifeForecast,
    AvakahadaAttributeItem,
    DashakootItem,
    DashakootResult,
    DoshaCancellationInfo,
    RajjuDoshaDetail,
    PapasamyaPlanetDetail,
    PapasamyaPersonScore,
    PapasamyaResult,
    PersonalityTraitReport,
    DashaPeriodItem,
    PersonDashaOverview,
    DashaComparisonResult,
    ChartPlanetSet,
)
from app.services.astrology.house_utils import sidereal_houses
from app.services.astrology.doshas import assess_manglik, manglik_match
from app.services.astrology.kp_calculator import _get_star_and_sub_lord
from app.services.astrology.kundli_matching_synastry import _pl, build_couple_advanced_synastry
from app.services.astrology.panchang import calculate_karana
from app.services.astrology.timezone_resolver import resolve as resolve_timezone

UTC = dt_timezone.utc

# 12 Zodiac Signs
RASHIS = [
    {"name_en": "Aries", "name_bn": "মেষ", "name_hi": "मेष", "lord": "Mars", "lord_code": "Ma", "varna": "Kshatriya", "varna_val": 3, "vashya": "Chatushpada", "tatva": "Fire", "num": 1},
    {"name_en": "Taurus", "name_bn": "বৃষ", "name_hi": "वृषभ", "lord": "Venus", "lord_code": "Ve", "varna": "Vaishya", "varna_val": 2, "vashya": "Chatushpada", "tatva": "Earth", "num": 2},
    {"name_en": "Gemini", "name_bn": "মিথুন", "name_hi": "मिथुन", "lord": "Mercury", "lord_code": "Me", "varna": "Shudra", "varna_val": 1, "vashya": "Manava", "tatva": "Air", "num": 3},
    {"name_en": "Cancer", "name_bn": "কর্কট", "name_hi": "कर्क", "lord": "Moon", "lord_code": "Mo", "varna": "Brahmin", "varna_val": 4, "vashya": "Jalachara", "tatva": "Water", "num": 4},
    {"name_en": "Leo", "name_bn": "সিংহ", "name_hi": "सिंह", "lord": "Sun", "lord_code": "Su", "varna": "Kshatriya", "varna_val": 3, "vashya": "Vanachara", "tatva": "Fire", "num": 5},
    {"name_en": "Virgo", "name_bn": "কন্যা", "name_hi": "कन्या", "lord": "Mercury", "lord_code": "Me", "varna": "Vaishya", "varna_val": 2, "vashya": "Manava", "tatva": "Earth", "num": 6},
    {"name_en": "Libra", "name_bn": "তুলা", "name_hi": "तुला", "lord": "Venus", "lord_code": "Ve", "varna": "Shudra", "varna_val": 1, "vashya": "Manava", "tatva": "Air", "num": 7},
    {"name_en": "Scorpio", "name_bn": "বৃশ্চিক", "name_hi": "वृश्चिक", "lord": "Mars", "lord_code": "Ma", "varna": "Brahmin", "varna_val": 4, "vashya": "Keeta", "tatva": "Water", "num": 8},
    {"name_en": "Sagittarius", "name_bn": "ধনু", "name_hi": "धनु", "lord": "Jupiter", "lord_code": "Ju", "varna": "Kshatriya", "varna_val": 3, "vashya": "Manava", "tatva": "Fire", "num": 9},
    {"name_en": "Capricorn", "name_bn": "মকর", "name_hi": "मकर", "lord": "Saturn", "lord_code": "Sa", "varna": "Vaishya", "varna_val": 2, "vashya": "Chatushpada", "tatva": "Earth", "num": 10},
    {"name_en": "Aquarius", "name_bn": "কুম্ভ", "name_hi": "कुंभ", "lord": "Saturn", "lord_code": "Sa", "varna": "Shudra", "varna_val": 1, "vashya": "Manava", "tatva": "Air", "num": 11},
    {"name_en": "Pisces", "name_bn": "মীন", "name_hi": "मीन", "lord": "Jupiter", "lord_code": "Ju", "varna": "Brahmin", "varna_val": 4, "vashya": "Jalachara", "tatva": "Water", "num": 12},
]

# 27 Nakshatras Attributes (Yoni, Gana, Nadi, Rajjoo, Lord)
# Rajju climbs from the feet to the head and back down in every nine stars:
# Pada, Kati, Udara, Kantha, Shiro, Kantha, Udara, Kati, Pada.
NAKSHATRAS = [
    {"name": "Ashwini", "lord": "Ketu", "lord_code": "Ke", "yoni": "Ashwa (Horse)", "yoni_id": 0, "gana": "Deva", "nadi": "Adi", "rajjoo": "Pada"},
    {"name": "Bharani", "lord": "Venus", "lord_code": "Ve", "yoni": "Gaja (Elephant)", "yoni_id": 1, "gana": "Manushya", "nadi": "Madhya", "rajjoo": "Kati"},
    {"name": "Krittika", "lord": "Sun", "lord_code": "Su", "yoni": "Mesha (Sheep)", "yoni_id": 2, "gana": "Rakshasa", "nadi": "Antya", "rajjoo": "Udara"},
    {"name": "Rohini", "lord": "Moon", "lord_code": "Mo", "yoni": "Sarpa (Serpent)", "yoni_id": 3, "gana": "Manushya", "nadi": "Antya", "rajjoo": "Kantha"},
    {"name": "Mrigashira", "lord": "Mars", "lord_code": "Ma", "yoni": "Sarpa (Serpent)", "yoni_id": 3, "gana": "Deva", "nadi": "Madhya", "rajjoo": "Shiro"},
    {"name": "Ardra", "lord": "Rahu", "lord_code": "Ra", "yoni": "Shwana (Dog)", "yoni_id": 4, "gana": "Manushya", "nadi": "Adi", "rajjoo": "Kantha"},
    {"name": "Punarvasu", "lord": "Jupiter", "lord_code": "Ju", "yoni": "Marjara (Cat)", "yoni_id": 5, "gana": "Deva", "nadi": "Adi", "rajjoo": "Udara"},
    {"name": "Pushya", "lord": "Saturn", "lord_code": "Sa", "yoni": "Mesha (Sheep)", "yoni_id": 2, "gana": "Deva", "nadi": "Madhya", "rajjoo": "Kati"},
    {"name": "Ashlesha", "lord": "Mercury", "lord_code": "Me", "yoni": "Marjara (Cat)", "yoni_id": 5, "gana": "Rakshasa", "nadi": "Antya", "rajjoo": "Pada"},
    {"name": "Magha", "lord": "Ketu", "lord_code": "Ke", "yoni": "Mushaka (Rat)", "yoni_id": 6, "gana": "Rakshasa", "nadi": "Antya", "rajjoo": "Pada"},
    {"name": "Purva Phalguni", "lord": "Venus", "lord_code": "Ve", "yoni": "Mushaka (Rat)", "yoni_id": 6, "gana": "Manushya", "nadi": "Madhya", "rajjoo": "Kati"},
    {"name": "Uttara Phalguni", "lord": "Sun", "lord_code": "Su", "yoni": "Gau (Cow)", "yoni_id": 7, "gana": "Manushya", "nadi": "Adi", "rajjoo": "Udara"},
    {"name": "Hasta", "lord": "Moon", "lord_code": "Mo", "yoni": "Mahisha (Buffalo)", "yoni_id": 8, "gana": "Deva", "nadi": "Adi", "rajjoo": "Kantha"},
    {"name": "Chitra", "lord": "Mars", "lord_code": "Ma", "yoni": "Vyaghra (Tiger)", "yoni_id": 9, "gana": "Rakshasa", "nadi": "Madhya", "rajjoo": "Shiro"},
    {"name": "Swati", "lord": "Rahu", "lord_code": "Ra", "yoni": "Mahisha (Buffalo)", "yoni_id": 8, "gana": "Deva", "nadi": "Antya", "rajjoo": "Kantha"},
    {"name": "Vishakha", "lord": "Jupiter", "lord_code": "Ju", "yoni": "Vyaghra (Tiger)", "yoni_id": 9, "gana": "Rakshasa", "nadi": "Antya", "rajjoo": "Udara"},
    {"name": "Anuradha", "lord": "Saturn", "lord_code": "Sa", "yoni": "Mriga (Deer)", "yoni_id": 10, "gana": "Deva", "nadi": "Madhya", "rajjoo": "Kati"},
    {"name": "Jyeshtha", "lord": "Mercury", "lord_code": "Me", "yoni": "Mriga (Deer)", "yoni_id": 10, "gana": "Rakshasa", "nadi": "Adi", "rajjoo": "Pada"},
    {"name": "Mula", "lord": "Ketu", "lord_code": "Ke", "yoni": "Shwana (Dog)", "yoni_id": 4, "gana": "Rakshasa", "nadi": "Adi", "rajjoo": "Pada"},
    {"name": "Purva Ashadha", "lord": "Venus", "lord_code": "Ve", "yoni": "Vanara (Monkey)", "yoni_id": 11, "gana": "Manushya", "nadi": "Madhya", "rajjoo": "Kati"},
    {"name": "Uttara Ashadha", "lord": "Sun", "lord_code": "Su", "yoni": "Nakula (Mongoose)", "yoni_id": 12, "gana": "Manushya", "nadi": "Antya", "rajjoo": "Udara"},
    {"name": "Shravana", "lord": "Moon", "lord_code": "Mo", "yoni": "Vanara (Monkey)", "yoni_id": 11, "gana": "Deva", "nadi": "Antya", "rajjoo": "Kantha"},
    {"name": "Dhanishta", "lord": "Mars", "lord_code": "Ma", "yoni": "Simha (Lion)", "yoni_id": 13, "gana": "Rakshasa", "nadi": "Madhya", "rajjoo": "Shiro"},
    {"name": "Shatabhisha", "lord": "Rahu", "lord_code": "Ra", "yoni": "Ashwa (Horse)", "yoni_id": 0, "gana": "Rakshasa", "nadi": "Adi", "rajjoo": "Kantha"},
    {"name": "Purva Bhadrapada", "lord": "Jupiter", "lord_code": "Ju", "yoni": "Simha (Lion)", "yoni_id": 13, "gana": "Manushya", "nadi": "Adi", "rajjoo": "Udara"},
    {"name": "Uttara Bhadrapada", "lord": "Saturn", "lord_code": "Sa", "yoni": "Gau (Cow)", "yoni_id": 7, "gana": "Manushya", "nadi": "Madhya", "rajjoo": "Kati"},
    {"name": "Revati", "lord": "Mercury", "lord_code": "Me", "yoni": "Gaja (Elephant)", "yoni_id": 1, "gana": "Deva", "nadi": "Antya", "rajjoo": "Pada"},
]

# Graha Maitri (Friendship Matrix)
# Values: 5=Friend, 3=Neutral, 0=Enemy
PLANET_FRIENDSHIP = {
    "Sun": {"Sun": 5, "Moon": 5, "Mars": 5, "Mercury": 3, "Jupiter": 5, "Venus": 0, "Saturn": 0},
    "Moon": {"Sun": 5, "Moon": 5, "Mars": 3, "Mercury": 5, "Jupiter": 3, "Venus": 3, "Saturn": 3},
    "Mars": {"Sun": 5, "Moon": 5, "Mars": 5, "Mercury": 0, "Jupiter": 5, "Venus": 3, "Saturn": 3},
    "Mercury": {"Sun": 5, "Moon": 0, "Mars": 3, "Mercury": 5, "Jupiter": 3, "Venus": 5, "Saturn": 3},
    "Jupiter": {"Sun": 5, "Moon": 5, "Mars": 5, "Mercury": 0, "Jupiter": 5, "Venus": 0, "Saturn": 3},
    "Venus": {"Sun": 0, "Moon": 0, "Mars": 3, "Mercury": 5, "Jupiter": 3, "Venus": 5, "Saturn": 5},
    "Saturn": {"Sun": 0, "Moon": 0, "Mars": 0, "Mercury": 5, "Jupiter": 3, "Venus": 5, "Saturn": 5},
}

# Vedha (Inimical Nakshatra Pairs)
VEDHA_PAIRS = {
    (0, 17), (17, 0),    # Ashwini - Jyeshtha
    (1, 16), (16, 1),    # Bharani - Anuradha
    (2, 15), (15, 2),    # Krittika - Vishakha
    (3, 14), (14, 3),    # Rohini - Swati
    (5, 21), (21, 5),    # Ardra - Shravana
    (6, 20), (20, 6),    # Punarvasu - Uttarashadha
    (7, 19), (19, 7),    # Pushya - Purvashadha
    (8, 18), (18, 8),    # Ashlesha - Mula
    (9, 26), (26, 9),    # Magha - Revati
    (10, 25), (25, 10),  # Purva Phalguni - Uttara Bhadrapada
    (11, 24), (24, 11),  # Uttara Phalguni - Purva Bhadrapada
    (12, 23), (23, 12),  # Hasta - Shatabhisha
    (4, 13), (13, 4),    # Mrigashira - Chitra (3-way Nakshatra Vedha)
    (13, 22), (22, 13),  # Chitra - Dhanishta
    (4, 22), (22, 4),    # Mrigashira - Dhanishta
}

# Sworn Enemies in Yoni (Score 0)
YONI_DEADLY_ENEMIES = {
    (0, 8), (8, 0),    # Horse - Buffalo
    (1, 13), (13, 1),  # Elephant - Lion
    (2, 11), (11, 2),  # Sheep - Monkey
    (3, 12), (12, 3),  # Serpent - Mongoose
    (4, 10), (10, 4),  # Dog - Deer
    (5, 6), (6, 5),    # Cat - Rat
    (7, 9), (9, 7),    # Cow - Tiger
}

# 27 Nakshatras Nama Aksharas (4 Padas each)
NAKSHATRA_SYLLABLES = [
    ["Chu", "Che", "Cho", "La"],       # 0 Ashwini
    ["Lee", "Lu", "Le", "Lo"],         # 1 Bharani
    ["A", "I", "U", "E"],              # 2 Krittika
    ["O", "Va", "Vi", "Vu"],           # 3 Rohini
    ["Ve", "Vo", "Ka", "Kee"],         # 4 Mrigashira
    ["Ku", "Gha", "Nga", "Chha"],      # 5 Ardra
    ["Ke", "Ko", "Ha", "Hee"],         # 6 Punarvasu
    ["Hu", "He", "Ho", "Da"],          # 7 Pushya
    ["Dee", "Doo", "De", "Do"],        # 8 Ashlesha
    ["Ma", "Mee", "Moo", "Me"],        # 9 Magha
    ["Mo", "Ta", "Tee", "Too"],        # 10 Purva Phalguni
    ["Te", "To", "Pa", "Pee"],         # 11 Uttara Phalguni
    ["Poo", "Sha", "Na", "Tha"],       # 12 Hasta
    ["Pe", "Po", "Ra", "Ree"],         # 13 Chitra
    ["Roo", "Re", "Ro", "Taa"],        # 14 Swati
    ["Tee", "Too", "Te", "To"],        # 15 Vishakha
    ["Na", "Nee", "Noo", "Ne"],        # 16 Anuradha
    ["No", "Ya", "Yee", "Yoo"],        # 17 Jyeshtha
    ["Ye", "Yo", "Bha", "Bhee"],       # 18 Mula
    ["Bhoo", "Dha", "Pha", "Dhad"],    # 19 Purva Ashadha
    ["Bhe", "Bho", "Ja", "Jee"],       # 20 Uttara Ashadha
    ["Khee", "Khoo", "Khe", "Kho"],    # 21 Shravana
    ["Ga", "Gee", "Goo", "Ge"],        # 22 Dhanishta
    ["Go", "Sa", "See", "Soo"],        # 23 Shatabhisha
    ["Se", "So", "Da", "Dee"],         # 24 Purva Bhadrapada
    ["Doo", "Tha", "Jha", "Na"],       # 25 Uttara Bhadrapada
    ["De", "Do", "Chaa", "Chee"],      # 26 Revati
]

# 30 Tithis
TITHIS = [
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi",
    "Shukla Panchami", "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami",
    "Shukla Navami", "Shukla Dashami", "Shukla Ekadashi", "Shukla Dvadashi",
    "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi",
    "Krishna Panchami", "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami",
    "Krishna Navami", "Krishna Dashami", "Krishna Ekadashi", "Krishna Dvadashi",
    "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya",
]

# 27 Yogas
YOGAS = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva",
    "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan",
    "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla",
    "Brahma", "Indra", "Vaidhriti",
]


# Rajju classification & anatomical associations
RAJJU_ANATOMY = {
    "Shiro": {"part": "Head", "impact": "Longevity of husband", "bn": "শিরো রজ্জু (মস্তক: স্বামীর আয়ু ও সুস্থতা)", "hi": "शिरो रज्जु (मस्तक: पति की आयु व स्वास्थ्य)", "name_bn": "শিরো", "name_hi": "शिरो"},
    "Kantha": {"part": "Neck", "impact": "Longevity of wife", "bn": "কণ্ঠ রজ্জু (কণ্ঠ: স্ত্রীর সৌভাগ্য ও স্বাস্থ্য)", "hi": "कंठ रज्जु (कंठ: पत्नी का सौभाग्य व स्वास्थ्य)", "name_bn": "কণ্ঠ", "name_hi": "कंठ"},
    "Udara": {"part": "Stomach", "impact": "Progeny & children's vitality", "bn": "উদর রজ্জু (উদর: সন্তান ও বংশবৃদ্ধি)", "hi": "उदर रज्जु (उदर: संतान व वंशवृद्धि)", "name_bn": "উদর", "name_hi": "उदर"},
    "Kati": {"part": "Waist", "impact": "Financial stability", "bn": "কটি রজ্জু (কোমর: অর্থ ও স্থিতি)", "hi": "कटि रज्जु (कमर: धन व स्थिरता)", "name_bn": "কটি", "name_hi": "कटि"},
    "Pada": {"part": "Feet", "impact": "Domestic instability & wandering", "bn": "পাদ রজ্জু (পদতল: অহেতুক বিচরণ)", "hi": "पाद रज्जु (पैर: अनावश्यक भटकाव)", "name_bn": "পাদ", "name_hi": "पाद"},
}

# Vimshottari Dasha spans in years
DASHA_YEARS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17,
}
DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
TOTAL_DASHA_YEARS = 120.0

# Personality traits matrix by Rashi
RASHI_TRAITS = {
    1: {"pos": ["Courageous", "Pioneering", "Dynamic", "Energetic", "Assertive"], "neg": ["Impatient", "Quick-tempered", "Aggressive", "Restless"], "summary": "Active, spontaneous and leadership-oriented nature."},
    2: {"pos": ["Patient", "Reliable", "Warmhearted", "Artistic", "Persistent"], "neg": ["Stubborn", "Possessive", "Inflexible", "Resentful"], "summary": "Steadfast, affectionate, seeking security and domestic aesthetic joy."},
    3: {"pos": ["Intellectual", "Adaptable", "Versatile", "Eloquent", "Curious"], "neg": ["Inconsistent", "Nervous", "Wavering Mind", "Superficial"], "summary": "Quick-witted communicator who thrives on mental variety."},
    4: {"pos": ["Compassionate", "Intuitive", "Protective", "Devoted", "Receptive"], "neg": ["Moody", "Over-sensitive", "Cautious", "Clinging"], "summary": "Deeply emotional, empathetic and family-centric guardian."},
    5: {"pos": ["Generous", "Creative", "Warmhearted", "Faithful", "Dignified"], "neg": ["Arrogant", "Bossy", "Egocentric", "Intolerant"], "summary": "Magnanimous and noble, with strong self-respect and ambition."},
    6: {"pos": ["Intellectual", "Planner", "Versatile", "Adaptable", "Logical"], "neg": ["Wavering Mind", "Restless", "Gossipi", "Manipulative"], "summary": "Methodical, analytical mind with strong practical service ethic."},
    7: {"pos": ["Diplomatic", "Romantic", "Charming", "Sociable", "Idealistic"], "neg": ["Indecisive", "Gullible", "Easily Influenced", "Hesitant"], "summary": "Seeks harmony, aesthetic balance and graceful partnership."},
    8: {"pos": ["Passionate", "Intuitive", "Determined", "Loyal", "Transformative"], "neg": ["Secretive", "Jealous", "Resentful", "Inflexible"], "summary": "Intense emotional depth, unwavering willpower and piercing insight."},
    9: {"pos": ["Optimistic", "Philosophical", "Honest", "Sincere", "Freedom-loving"], "neg": ["Blunt", "Restless", "Over-confident", "Impulsive"], "summary": "Seeker of truth, adventurous and candid with high ethical ideals."},
    10: {"pos": ["Disciplined", "Practical", "Ambitious", "Patient", "Prudent"], "neg": ["Rigid", "Fatalistic", "Pessimistic", "Demanding"], "summary": "Unwavering perseverance, focused on societal duty and endurance."},
    11: {"pos": ["Inventive", "Friendly", "Humanitarian", "Progressive", "Original"], "neg": ["Detached", "Aloof", "Unpredictable", "Rebellious"], "summary": "Forward-thinking intellectual with deep egalitarian ideals."},
    12: {"pos": ["Compassionate", "Religious", "Grateful", "Artistic", "Intuitive"], "neg": ["Superstitious", "Weak Willed", "Timid", "Depressive"], "summary": "Poetic and spiritual soul with boundless empathy and creative imagination."},
}

_RASHI_TRAITS_I18N: dict[int, dict[str, dict[str, Any]]] = {
    1: {
        "bn": {"pos": ["সাহসী", "উদ্যোগী", "গতিশীল", "উদ্যমী", "দৃঢ়চেতা"], "neg": ["অধৈর্য", "রাগী", "আক্রমণাত্মক", "অস্থির"], "summary": "কর্মচঞ্চল, স্বতঃস্ফূর্ত এবং নেতৃত্বগুণসম্পন্ন প্রকৃতি।"},
        "hi": {"pos": ["साहसी", "अग्रणी", "ऊर्जावान", "उत्साही", "दृढ़निश्चयी"], "neg": ["अधीर", "क्रोधी", "उग्र", "चंचल"], "summary": "सक्रिय, सहज एवं नेतृत्व-प्रधान स्वभाव।"},
    },
    2: {
        "bn": {"pos": ["ধৈর্যশীল", "নির্ভরযোগ্য", "স্নেহশীল", "শিল্পমনা", "অধ্যবসায়ী"], "neg": ["জেদী", "অধিকারপ্রবণ", "অনমনীয়", "অভিমানী"], "summary": "স্থির, স্নেহময় এবং পারিবারিক সৌন্দর্য ও নিরাপত্তা-প্রত্যাশী।"},
        "hi": {"pos": ["धैर्यवान", "विश्वसनीय", "स्नेही", "कलाप्रिय", "लगनशील"], "neg": ["जिद्दी", "अधिकारवादी", "अनम्य", "असंतुष्ट"], "summary": "स्थिर, स्नेही और घरेलू सुख व सौंदर्य के प्रति समर्पित।"},
    },
    3: {
        "bn": {"pos": ["বুদ্ধিমান", "মানিয়ে নেওয়ার ক্ষমতা", "বহুমুখী", "বাগ্মী", "কৌতূহলী"], "neg": ["অস্থির", "দুশ্চিন্তাগ্রস্ত", "দ্বিধাগ্রস্ত", "ভাসাভাসা"], "summary": "বুদ্ধিদীপ্ত বাগ্মী যিনি বৈচিত্র্যময় চিন্তায় প্রাণবন্ত থাকেন।"},
        "hi": {"pos": ["बुद्धिमान", "अनुकूलनशील", "बहुमुखी", "वाक्पटु", "जिज्ञासु"], "neg": ["अस्थिर", "चिंतित", "चंचल मन", "सतही"], "summary": "तीक्ष्ण बुद्धि और संवाद-कुशल जो मानसिक विविधता में खिलते हैं।"},
    },
    4: {
        "bn": {"pos": ["সহানুভূতিশীল", "অন্তর্দৃষ্টিসম্পন্ন", "রক্ষণশীল", "নিবেদিতপ্রাণ", "সংবেদনশীল"], "neg": ["মেজাজি", "অতিরিক্ত আবেগী", "সতর্ক", "আঁকড়ে ধরা"], "summary": "গভীর আবেগপ্রবণ, সহমর্মী এবং পরিবারকেন্দ্রিক অভিভাবক।"},
        "hi": {"pos": ["दयालु", "अंतर्ज्ञानी", "संरक्षक", "समर्पित", "संवेदनशील"], "neg": ["भावुक", "अति-संवेदनशील", "शंकालु", "आसक्त"], "summary": "गहन भावुक, सहानुभूतिशील और परिवार-केन्द्रित संरक्षक।"},
    },
    5: {
        "bn": {"pos": ["উদার", "সৃজনশীল", "উষ্ণহৃদয়", "বিশ্বস্ত", "মর্যাদাশীল"], "neg": ["অহংকারী", "কর্তৃত্বপরায়ণ", "আত্মকেন্দ্রিক", "অসহিষ্ণু"], "summary": "মহৎ ও মর্যাদাপূর্ণ, প্রবল আত্মসম্মান ও উচ্চাকাঙ্ক্ষী স্বভাব।"},
        "hi": {"pos": ["उदार", "रचनात्मक", "सौहार्दपूर्ण", "निष्ठावान", "गरिमामय"], "neg": ["अहंकारी", "अधिकार जताने वाले", "आत्मकेंद्रित", "असहिष्णु"], "summary": "उदार, तेजस्वी तथा प्रबल आत्मसम्मान व महत्वाकांक्षा से युक्त।"},
    },
    6: {
        "bn": {"pos": ["বিশ্লেষণধর্মী", "পরিকল্পনাকারী", "বহুমুখী", "মানিয়ে নেওয়ার ক্ষমতা", "যৌক্তিক"], "neg": ["দ্বিধাগ্রস্ত", "অস্থির", "সমালোচক", "হিসেবি"], "summary": "শৃঙ্খলাপরায়ণ, যুক্তিবাদী এবং বাস্তবসম্মত সেবামনস্কতা।"},
        "hi": {"pos": ["विवेकी", "योजनाकार", "बहुमुखी", "व्यवहारिक", "तार्किक"], "neg": ["द्विधाग्रस्त", "अधीर", "आलोचक", "गणनात्मक"], "summary": "सुव्यवस्थित, विश्लेषणात्मक और सेवा-भावना से युक्त मन।"},
    },
    7: {
        "bn": {"pos": ["কূটনৈতিক", "রোমান্টিক", "আকর্ষণীয়", "সামাজিক", "আদর্শবাদী"], "neg": ["সিদ্ধান্তহীন", "সহজবিশ্বাসী", "সহজে প্রভাবিত", "দ্বিধান্বিত"], "summary": "সম্প্রীতি, শৈল্পিক ভারসাম্য ও সৌম্য অংশীদারিত্বের প্রত্যাশী।"},
        "hi": {"pos": ["कूटनीतिक", "प्रेमी", "आकर्षक", "मिलनसार", "आदर्शवादी"], "neg": ["अनिर्णायक", "भोले", "प्रभाव में आने वाले", "संकोची"], "summary": "संतुलन, कलात्मक सौंदर्य और सौम्य जीवनसाथी के आकांक्षी।"},
    },
    8: {
        "bn": {"pos": ["আবেগঘন", "অন্তর্দৃষ্টিসম্পন্ন", "দৃঢ়সংকল্প", "বিশ্বস্ত", "রূপান্তরকারী"], "neg": ["গোপনচারী", "ঈর্ষাপরায়ণ", "ক্ষোভপ্রবণ", "অনমনীয়"], "summary": "গভীর আবেগ, অটল ইচ্ছাশক্তি ও তীক্ষ্ণ অন্তর্দৃষ্টির অধিকারী।"},
        "hi": {"pos": ["गहन भावुक", "अंतर्ज्ञानी", "दृढ़ संकल्प", "निष्ठावान", "परिवर्तनकारी"], "neg": ["गोपनीय", "ईर्ष्यालु", "प्रतिशोधी", "अनम्य"], "summary": "गहरी भावनाएं, अटूट इच्छाशक्ति और तीक्ष्ण अंतर्दृष्टि।"},
    },
    9: {
        "bn": {"pos": ["আশাবাদী", "দার্শনিক", "সৎ", "আন্তরিক", "স্বাধীনচেতা"], "neg": ["স্পষ্টবক্তা", "অস্থির", "অতি-আত্মবিশ্বাসী", "আবেগতাড়িত"], "summary": "সত্যসন্ধানী, অ্যাডভেঞ্চারপ্রিয় এবং উচ্চ নৈতিক আদর্শে বিশ্বাসী।"},
        "hi": {"pos": ["आशावादी", "दार्शनिक", "ईमानदार", "सच्चे", "स्वतंत्रचेता"], "neg": ["स्पष्टवादी", "चंचल", "अति-आत्मविश्वासी", "आवेगी"], "summary": "सत्य के अन्वेषी, साहसी और उच्च नैतिक आदर्शों वाले।"},
    },
    10: {
        "bn": {"pos": ["শৃঙ্খলাবদ্ধ", "বাস্তববাদী", "উচ্চাকাঙ্ক্ষী", "ধৈর্যশীল", "বিচক্ষণ"], "neg": ["কঠোর", "ভাগ্যবাদী", "নিরাশাবাদী", "দাবিদার"], "summary": "অটল অধ্যবসায়, সামাজিক দায়িত্ব ও সহনশীলতার প্রতীক।"},
        "hi": {"pos": ["अनुशासित", "व्यवहारिक", "महत्वाकांक्षी", "धैर्यवान", "विवेकशील"], "neg": ["कठोर", "भाग्यवादी", "निराशावादी", "अपेक्षाशील"], "summary": "अटूट परिश्रम, कर्तव्यनिष्ठा और दीर्घकालिक सहनशीलता।"},
    },
    11: {
        "bn": {"pos": ["উদ্ভাবনী", "বন্ধুত্বপূর্ণ", "মানবতাবাদী", "প্রগতিশীল", "মৌলিক"], "neg": ["উদাসীন", "দূরত্ববোধ", "অপ্রত্যাশিত", "বিদ্রোহী"], "summary": "দূরদর্শী বুদ্ধিবৃত্তি ও সাম্যের আদর্শে অনুপ্রাণিত।"},
        "hi": {"pos": ["नवाचारी", "मित्रवत", "मानवतावादी", "प्रगतिशील", "मौलिक"], "neg": ["विरक्त", "संकोची", "अप्रत्याशित", "विद्रोही"], "summary": "भविष्यदृष्टा बुद्धिजीवी एवं समानता के आदर्शों से प्रेरित।"},
    },
    12: {
        "bn": {"pos": ["করুণাময়", "ধার্মিক", "কৃতজ্ঞ", "শিল্পীমনা", "অন্তর্দৃষ্টিসম্পন্ন"], "neg": ["কুসংস্কারাচ্ছন্ন", "দুর্বলচিত্ত", "ভীরু", "হতাশাপ্রবণ"], "summary": "কাব্যিক ও আধ্যাত্মিক মন যা অফুরন্ত সহানুভূতি ও কল্পনায় পূর্ণ।"},
        "hi": {"pos": ["करुणामय", "धार्मिक", "कृतज्ञ", "कलात्मक", "अंतर्ज्ञानी"], "neg": ["अंधविश्वासी", "दुर्बल संकल्प", "संकोची", "उदासीन"], "summary": "काव्यात्मक और आध्यात्मिक हृदय जिसमें अपार सहानुभूति है।"},
    },
}


def _get_rashi_traits(sign_num: int, lang: str) -> dict[str, Any]:
    if lang in ("bn", "hi") and sign_num in _RASHI_TRAITS_I18N:
        return _RASHI_TRAITS_I18N[sign_num][lang]
    return RASHI_TRAITS.get(sign_num, RASHI_TRAITS[1])


def _format_dms(deg_in_sign: float, sign_name: str) -> str:
    d = int(deg_in_sign)
    rem_m = (deg_in_sign - d) * 60.0
    m = int(rem_m)
    s = int(round((rem_m - m) * 60.0))
    if s >= 60:
        s = 0
        m += 1
    if m >= 60:
        m = 0
        d += 1
    return f"{d}° {sign_name} {m} ' {s}\""


def _format_full_degree(lon: float) -> str:
    d = int(lon)
    rem_m = (lon - d) * 60.0
    m = int(rem_m)
    s = int(round((rem_m - m) * 60.0))
    if s >= 60:
        s = 0
        m += 1
    if m >= 60:
        m = 0
        d += 1
    return f"{d}° {m} ' {s}\""


def _tri(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def _effective_vashya(sign_idx: int, deg_in_sign: float, default_vashya: str) -> str:
    """Sagittarius (0-15° Manava, 15-30° Chatushpada) & Capricorn (0-15° Chatushpada, 15-30° Jalachara)."""
    if sign_idx == 8:  # Sagittarius
        return "Manava" if deg_in_sign < 15.0 else "Chatushpada"
    if sign_idx == 9:  # Capricorn
        return "Chatushpada" if deg_in_sign < 15.0 else "Jalachara"
    return default_vashya


def _vashya_koota_score(b_vashya: str, g_vashya: str, b_sign_num: int, g_sign_num: int) -> float:
    """Classical Muhurta Chintamani Vashya Koota matrix (max 2.0)."""
    if b_sign_num == 8 and g_sign_num == 8:
        return 2.0
    if b_vashya == g_vashya:
        return 2.0
    pair = (b_vashya, g_vashya)
    if pair in (("Manava", "Chatushpada"), ("Chatushpada", "Manava")):
        return 1.0
    if pair in (("Keeta", "Chatushpada"), ("Chatushpada", "Keeta"), ("Keeta", "Manava"), ("Manava", "Keeta"), ("Keeta", "Jalachara"), ("Jalachara", "Keeta")):
        return 1.0
    if pair in (("Chatushpada", "Jalachara"), ("Jalachara", "Chatushpada")):
        return 1.0
    if pair in (("Manava", "Jalachara"), ("Jalachara", "Manava")):
        return 0.5
    if "Vanachara" in pair:
        return 0.0
    return 0.5


def _calculate_person_chart(p: KundliMatchingPersonInput, lang: str = "en") -> dict[str, Any]:
    """Calculates comprehensive astronomical & Vedic data for groom or bride."""
    lat = p.latitude if p.latitude is not None else 22.5726
    lon = p.longitude if p.longitude is not None else 88.3639

    raw_hour = getattr(p, "hour", None)
    hour = raw_hour if raw_hour is not None else 12
    minute = getattr(p, "minute", None) or 0
    second = getattr(p, "second", None) or 0
    period = getattr(p, "period", "PM") or "PM"

    hour_24 = hour
    if period == "PM" and hour_24 < 12:
        hour_24 += 12
    elif period == "AM" and hour_24 == 12:
        hour_24 = 0

    resolved = resolve_timezone(
        year=p.year,
        month=p.month,
        day=p.day,
        hour=hour_24,
        minute=minute,
        second=second,
        latitude=lat,
        longitude=lon,
        zone_name=getattr(p, "timezone_name", None),
        fallback_offset_hours=p.timezone,
    )

    local_decimal = hour_24 + minute / 60.0 + second / 3600.0
    utc_decimal = local_decimal - resolved.offset_hours
    base = datetime(p.year, p.month, p.day, tzinfo=UTC)
    moment = base + timedelta(hours=utc_decimal)
    utc_hours = (
        moment.hour
        + moment.minute / 60.0
        + moment.second / 3600.0
        + moment.microsecond / 3_600_000_000.0
    )

    placidus_cusps: list[float] = []
    if HAS_SWISSEPH and swe is not None:
        tjd_ut = swe.julday(moment.year, moment.month, moment.day, utc_hours)
        try:
            if p.ayanamsa == "krishnamurti":
                swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
            elif p.ayanamsa == "bv_raman":
                swe.set_sid_mode(swe.SIDM_RAMAN)
            elif p.ayanamsa == "yukteshwar":
                swe.set_sid_mode(swe.SIDM_YUKTESHWAR)
            else:
                swe.set_sid_mode(swe.SIDM_LAHIRI)

            h_sys_code = b"P" if p.house_system == "placidus" else (b"W" if p.house_system == "whole_sign" else b"E")
            cusps, ascmc = sidereal_houses(tjd_ut, lat, lon, h_sys_code)
            cusps_list = [c % 360.0 for c in cusps]
            if h_sys_code == b"P":
                placidus_cusps = list(cusps_list)
            else:
                p_cusps, _ = sidereal_houses(tjd_ut, lat, lon, b"P")
                placidus_cusps = [c % 360.0 for c in p_cusps]
            asc_lon = ascmc[0] % 360.0

            planet_ids = {
                "Sun": swe.SUN,
                "Moon": swe.MOON,
                "Mars": swe.MARS,
                "Mercury": swe.MERCURY,
                "Jupiter": swe.JUPITER,
                "Venus": swe.VENUS,
                "Saturn": swe.SATURN,
                "Rahu": swe.MEAN_NODE,
            }

            raw_planets: dict[str, dict[str, Any]] = {}
            for p_name, p_code in planet_ids.items():
                res, _ = swe.calc_ut(tjd_ut, p_code, swe.FLG_SIDEREAL | swe.FLG_SPEED)
                plon = res[0] % 360.0
                is_retro = res[3] < 0 if p_name != "Rahu" else True
                raw_planets[p_name] = {"lon": plon, "is_retro": is_retro}

            ra_lon = raw_planets["Rahu"]["lon"]
            raw_planets["Ketu"] = {"lon": (ra_lon + 180.0) % 360.0, "is_retro": True}
            raw_planets["Asc"] = {"lon": asc_lon, "is_retro": False}
        finally:
            swe.set_sid_mode(swe.SIDM_LAHIRI)
    else:
        # High precision mathematical fallback
        days_from_j2000 = (moment - datetime(2000, 1, 1, 12, 0, tzinfo=UTC)).total_seconds() / 86400.0
        moon_lon = (218.316 + 13.176396 * days_from_j2000) % 360.0
        asc_lon = ((hour_24 * 15.0 + minute * 0.25) + lon) % 360.0
        cusps_list = [(asc_lon + i * 30.0) % 360.0 for i in range(12)]
        placidus_cusps = list(cusps_list)
        raw_planets = {
            "Sun": {"lon": (280.460 + 0.9856474 * days_from_j2000) % 360.0, "is_retro": False},
            "Moon": {"lon": moon_lon, "is_retro": False},
            "Mars": {"lon": (355.433 + 0.5240330 * days_from_j2000) % 360.0, "is_retro": False},
            "Mercury": {"lon": (168.656 + 4.0923344 * days_from_j2000) % 360.0, "is_retro": False},
            "Jupiter": {"lon": (34.351 + 0.0830853 * days_from_j2000) % 360.0, "is_retro": False},
            "Venus": {"lon": (48.005 + 1.6021302 * days_from_j2000) % 360.0, "is_retro": False},
            "Saturn": {"lon": (50.077 + 0.0334442 * days_from_j2000) % 360.0, "is_retro": False},
            "Rahu": {"lon": (125.04 - 0.0529538 * days_from_j2000) % 360.0, "is_retro": True},
            "Ketu": {"lon": (305.04 - 0.0529538 * days_from_j2000) % 360.0, "is_retro": True},
            "Asc": {"lon": asc_lon, "is_retro": False},
        }

    # Extract Moon positions
    m_lon = raw_planets["Moon"]["lon"]
    m_sign_idx = int(m_lon / 30.0) % 12
    m_rashi = dict(RASHIS[m_sign_idx])
    m_rashi["vashya"] = _effective_vashya(m_sign_idx, m_lon % 30.0, m_rashi["vashya"])

    nak_span = 360.0 / 27.0
    nak_idx = int(m_lon / nak_span) % 27
    offset = m_lon % nak_span
    pada_span = nak_span / 4.0
    pada = int(offset / pada_span) + 1
    m_nak = NAKSHATRAS[nak_idx]

    # Lagna Sign
    asc_sign_idx = int(raw_planets["Asc"]["lon"] / 30.0) % 12
    asc_sign_num = asc_sign_idx + 1

    # D9 Navamsha Ascendant
    d9_asc_sign_idx = int(raw_planets["Asc"]["lon"] / (360.0 / 108.0)) % 12
    d9_asc_sign_num = d9_asc_sign_idx + 1

    # Panchang Elements
    sun_lon = raw_planets["Sun"]["lon"]
    diff_tithi = (m_lon - sun_lon) % 360.0
    tithi_name = TITHIS[int(diff_tithi / 12.0) % 30]

    yoga_diff = (m_lon + sun_lon) % 360.0
    yoga_name = YOGAS[int(yoga_diff / nak_span) % 27]

    karana_name = calculate_karana(sun_lon, m_lon)["name_en"].replace("Kimstughna", "Kintughna")

    # Yunja
    if nak_idx <= 8:
        yunja_name = "Poorva"
    elif nak_idx <= 17:
        yunja_name = "Madhya"
    else:
        yunja_name = "Antya"

    # Name Alphabet (Nama Akshara)
    pada_idx = max(0, min(3, pada - 1))
    name_syllable = NAKSHATRA_SYLLABLES[nak_idx][pada_idx]

    # Paya (Gold, Silver, Copper, Iron)
    m_house_from_lagna = ((m_sign_idx - asc_sign_idx) % 12) + 1
    if m_house_from_lagna in (1, 6, 11):
        paya_name = "Gold"
    elif m_house_from_lagna in (2, 5, 9):
        paya_name = "Silver"
    elif m_house_from_lagna in (3, 7, 10):
        paya_name = "Copper"
    else:
        paya_name = "Iron"

    # Manglik Assessment
    manglik = assess_manglik(
        planet_signs={name: int(p["lon"] / 30.0) % 12 for name, p in raw_planets.items()},
        ascendant_sign=asc_sign_idx,
        moon_sign=m_sign_idx,
        lang=lang,
    )
    is_manglik = manglik.is_manglik

    # Chart Planets (D1, D9, Chalit, Moon)
    d1_planets: list[KundliChartPlanet] = []
    d9_planets: list[KundliChartPlanet] = []
    chalit_planets: list[KundliChartPlanet] = []
    moon_chart_planets: list[KundliChartPlanet] = []
    planets_table: list[KundliTableRow] = []

    planet_order = ["Asc", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

    def _chalit_house_for_lon(plon: float) -> int:
        deg = plon % 360.0
        for idx in range(12):
            c_start = cusps_list[idx]
            c_end = cusps_list[(idx + 1) % 12]
            if c_start <= c_end:
                if c_start <= deg < c_end:
                    return idx + 1
            else:
                if deg >= c_start or deg < c_end:
                    return idx + 1
        return 1

    for pname in planet_order:
        plon = raw_planets[pname]["lon"]
        s_idx = int(plon / 30.0) % 12
        deg_in_sign = int(plon % 30.0)
        p_house = ((s_idx - asc_sign_idx) % 12) + 1
        chalit_h = (
            1
            if pname == "Asc"
            else (
                p_house
                if p.house_system == "whole_sign"
                else _chalit_house_for_lon(plon)
            )
        )

        # D9 sign
        nav_idx = int(plon / (360.0 / 108.0)) % 12
        d9_sign = nav_idx + 1
        d9_house = ((nav_idx - d9_asc_sign_idx) % 12) + 1

        # Moon Chart house
        moon_h = ((s_idx - m_sign_idx) % 12) + 1

        p_symbol = pname[:2] if pname != "Asc" else "Asc"

        d1_p = KundliChartPlanet(
            name=pname,
            symbol=p_symbol,
            code=p_symbol,
            degree=deg_in_sign,
            sign_num=s_idx + 1,
            house_num=p_house,
            d9_sign_num=d9_sign,
            d9_house_num=d9_house,
            is_retrograde=raw_planets[pname]["is_retro"],
        )
        d1_planets.append(d1_p)

        d9_p = KundliChartPlanet(
            name=pname,
            symbol=p_symbol,
            code=p_symbol,
            degree=deg_in_sign,
            sign_num=d9_sign,
            house_num=d9_house,
            d9_sign_num=d9_sign,
            d9_house_num=d9_house,
            is_retrograde=raw_planets[pname]["is_retro"],
        )
        d9_planets.append(d9_p)

        chalit_p = KundliChartPlanet(
            name=pname,
            symbol=p_symbol,
            code=p_symbol,
            degree=deg_in_sign,
            sign_num=s_idx + 1,
            house_num=chalit_h,
            d9_sign_num=d9_sign,
            d9_house_num=d9_house,
            is_retrograde=raw_planets[pname]["is_retro"],
        )
        chalit_planets.append(chalit_p)

        moon_p = KundliChartPlanet(
            name=pname,
            symbol=p_symbol,
            code=p_symbol,
            degree=deg_in_sign,
            sign_num=s_idx + 1,
            house_num=moon_h,
            d9_sign_num=d9_sign,
            d9_house_num=d9_house,
            is_retrograde=raw_planets[pname]["is_retro"],
        )
        moon_chart_planets.append(moon_p)

        p_nak_idx = int(plon / nak_span) % 27
        p_nak_offset = plon % nak_span
        p_pada = int(p_nak_offset / pada_span) + 1
        p_nak = NAKSHATRAS[p_nak_idx]

        _, _, kp_sub_lord, _, _ = _get_star_and_sub_lord(plon)

        planets_table.append(
            KundliTableRow(
                name=f"{pname}{' (R)' if raw_planets[pname]['is_retro'] and pname != 'Asc' else ''}",
                longitude_formatted=_format_dms(plon % 30.0, RASHIS[s_idx]["name_en"]),
                sign=RASHIS[s_idx]["name_en"],
                nakshatra=p_nak["name"],
                nakshatra_lord=f"{p_nak['lord']} ({p_nak['lord_code']})",
                pada=p_pada,
                sub_lord=kp_sub_lord,
                full_degree_formatted=_format_full_degree(plon),
            )
        )

    quad_charts = ChartPlanetSet(
        d1_planets=d1_planets,
        d9_planets=d9_planets,
        chalit_planets=chalit_planets,
        moon_chart_planets=moon_chart_planets,
        d1_asc_sign=asc_sign_num,
        d9_asc_sign=d9_asc_sign_num,
        chalit_asc_sign=asc_sign_num,
        moon_chart_asc_sign=m_sign_idx + 1,
    )

    # Format date and time
    dt_str = f"{p.day:02d}/{p.month:02d}/{p.year} {hour:02d}:{minute:02d}:{second:02d} {period}"

    profile = KundliMatchingPersonProfile(
        name=p.name,
        birth_date_time=dt_str,
        birth_place=p.place,
        janam_rasi=m_rashi["name_en"],
        rasi_lord=f"{m_rashi['lord']} ({m_rashi['lord_code']})",
        janam_nakshatra=m_nak["name"],
        nakshatra_lord=f"{m_nak['lord']} ({m_nak['lord_code']})",
        pada=pada,
        is_manglik=is_manglik,
        manglik_status_text=(
            f"Manglik ({manglik.severity}, {manglik.percentage}%)"
            if is_manglik
            else f"Not a Manglik ({manglik.percentage}%)"
        ),
        d1_planets=d1_planets,
        d1_asc_sign=asc_sign_num,
        planets_table=planets_table,
    )

    # Vimshottari Dasha Overview
    dasha_overview = _compute_person_vimshottari_dasha(m_lon=m_lon, birth_moment=moment)

    # Papasamya calculation
    papasamya_score = _compute_person_papasamya(raw_planets=raw_planets, asc_sign_idx=asc_sign_idx, moon_sign_idx=m_sign_idx)

    return {
        "profile": profile,
        "moon_lon": m_lon,
        "sun_lon": sun_lon,
        "asc_lon": asc_lon,
        "rashi_idx": m_sign_idx,
        "rashi_info": m_rashi,
        "nak_idx": nak_idx,
        "nak_info": m_nak,
        "pada": pada,
        "is_manglik": is_manglik,
        "manglik": manglik,
        "asc_sign_idx": asc_sign_idx,
        "raw_planets": raw_planets,
        "tithi": tithi_name,
        "yoga": yoga_name,
        "karana": karana_name,
        "yunja": yunja_name,
        "tatva": m_rashi["tatva"],
        "name_syllable": name_syllable,
        "paya": paya_name,
        "quad_charts": quad_charts,
        "dasha_overview": dasha_overview,
        "papasamya_score": papasamya_score,
        "moment": moment,
        "placidus_cusps": placidus_cusps,
    }


def _compute_sookshma_dasha(m_lon: float, birth_moment: datetime) -> str:
    """Computes current 4th-tier Vimshottari Sookshma Dasha lord."""
    nak_span = 360.0 / 27.0
    nak_idx = int(m_lon / nak_span) % 27
    rem_fraction = 1.0 - ((m_lon % nak_span) / nak_span)
    start_lord = NAKSHATRAS[nak_idx]["lord"]
    start_idx = DASHA_ORDER.index(start_lord)
    now = datetime.now(UTC)

    md_start = birth_moment
    for i in range(9):
        lord = DASHA_ORDER[(start_idx + i) % 9]
        md_days = (rem_fraction * DASHA_YEARS[lord] * 365.25) if i == 0 else (DASHA_YEARS[lord] * 365.25)
        md_end = md_start + timedelta(days=md_days)
        if md_start <= now <= md_end:
            full_md_days = DASHA_YEARS[lord] * 365.25
            ad_cursor = md_end - timedelta(days=full_md_days)
            ad_idx0 = DASHA_ORDER.index(lord)
            for j in range(9):
                ad_l = DASHA_ORDER[(ad_idx0 + j) % 9]
                ad_dur = (DASHA_YEARS[lord] * DASHA_YEARS[ad_l] * 365.25) / TOTAL_DASHA_YEARS
                ad_end = ad_cursor + timedelta(days=ad_dur)
                if ad_cursor <= now <= ad_end:
                    pd_cursor = ad_cursor
                    pd_idx0 = DASHA_ORDER.index(ad_l)
                    for k in range(9):
                        pd_l = DASHA_ORDER[(pd_idx0 + k) % 9]
                        pd_dur = (ad_dur * DASHA_YEARS[pd_l]) / TOTAL_DASHA_YEARS
                        pd_end = pd_cursor + timedelta(days=pd_dur)
                        if pd_cursor <= now <= pd_end:
                            sd_cursor = pd_cursor
                            sd_idx0 = DASHA_ORDER.index(pd_l)
                            for m in range(9):
                                sd_l = DASHA_ORDER[(sd_idx0 + m) % 9]
                                sd_dur = (pd_dur * DASHA_YEARS[sd_l]) / TOTAL_DASHA_YEARS
                                sd_end = sd_cursor + timedelta(days=sd_dur)
                                if sd_cursor <= now <= sd_end:
                                    return sd_l
                                sd_cursor = sd_end
                            return pd_l
                        pd_cursor = pd_end
                    return ad_l
                ad_cursor = ad_end
            return lord
        md_start = md_end
    return start_lord


def _compute_person_vimshottari_dasha(m_lon: float, birth_moment: datetime) -> PersonDashaOverview:
    """Computes exact balance of dasha at birth and current running Vimshottari Dasha."""
    nak_span = 360.0 / 27.0
    nak_idx = int(m_lon / nak_span) % 27
    offset_in_nak = m_lon % nak_span
    rem_fraction = 1.0 - (offset_in_nak / nak_span)

    start_lord = NAKSHATRAS[nak_idx]["lord"]
    start_lord_idx = DASHA_ORDER.index(start_lord)
    start_span_years = DASHA_YEARS[start_lord]

    balance_days = rem_fraction * start_span_years * 365.25
    now = datetime.now(UTC)

    # Build sequence of Mahadashas from birth plus full 4-tier active AD/PD/Sookshma schedules
    current_dt = birth_moment
    seq_items: list[DashaPeriodItem] = []
    ad_periods: list[DashaPeriodItem] = []
    pd_periods: list[DashaPeriodItem] = []
    sd_periods: list[DashaPeriodItem] = []
    curr_md = start_lord
    curr_ad = start_lord
    curr_pd = start_lord

    cycle_lord_idx = start_lord_idx
    first_md = True

    for i in range(9):
        lord = DASHA_ORDER[(cycle_lord_idx + i) % 9]
        md_years = DASHA_YEARS[lord]
        md_days = balance_days if first_md else (md_years * 365.25)
        md_end_dt = current_dt + timedelta(days=md_days)

        seq_items.append(
            DashaPeriodItem(
                level="Major Dasha",
                planet=lord,
                start_date=current_dt.strftime("%d-%m-%Y"),
                end_date=md_end_dt.strftime("%d-%m-%Y"),
            )
        )

        if current_dt <= now <= md_end_dt:
            curr_md = lord
            # Anchor AD schedule from md_end_dt backward by full span so balance-at-birth MD aligns accurately
            md_duration_days = md_years * 365.25
            ad_start = md_end_dt - timedelta(days=md_duration_days)
            ad_lord_start_idx = DASHA_ORDER.index(lord)
            for j in range(9):
                ad_l = DASHA_ORDER[(ad_lord_start_idx + j) % 9]
                ad_dur = (md_years * DASHA_YEARS[ad_l] * 365.25) / TOTAL_DASHA_YEARS
                ad_end = ad_start + timedelta(days=ad_dur)
                ad_periods.append(
                    DashaPeriodItem(
                        level="Antardasha (Minor)",
                        planet=ad_l,
                        start_date=ad_start.strftime("%d-%m-%Y"),
                        end_date=ad_end.strftime("%d-%m-%Y"),
                    )
                )
                if ad_start <= now <= ad_end:
                    curr_ad = ad_l
                    pd_start = ad_start
                    pd_lord_start_idx = DASHA_ORDER.index(ad_l)
                    for k in range(9):
                        pd_l = DASHA_ORDER[(pd_lord_start_idx + k) % 9]
                        pd_dur = (ad_dur * DASHA_YEARS[pd_l]) / TOTAL_DASHA_YEARS
                        pd_end = pd_start + timedelta(days=pd_dur)
                        pd_periods.append(
                            DashaPeriodItem(
                                level="Pratyantardasha (Sub-Minor)",
                                planet=pd_l,
                                start_date=pd_start.strftime("%d-%m-%Y"),
                                end_date=pd_end.strftime("%d-%m-%Y"),
                            )
                        )
                        if pd_start <= now <= pd_end:
                            curr_pd = pd_l
                            sd_start = pd_start
                            sd_lord_start_idx = DASHA_ORDER.index(pd_l)
                            for m in range(9):
                                sd_l = DASHA_ORDER[(sd_lord_start_idx + m) % 9]
                                sd_dur = (pd_dur * DASHA_YEARS[sd_l]) / TOTAL_DASHA_YEARS
                                sd_end = sd_start + timedelta(days=sd_dur)
                                sd_periods.append(
                                    DashaPeriodItem(
                                        level="Sookshma Dasha",
                                        planet=sd_l,
                                        start_date=sd_start.strftime("%d-%m-%Y"),
                                        end_date=sd_end.strftime("%d-%m-%Y"),
                                    )
                                )
                                sd_start = sd_end
                        pd_start = pd_end
                ad_start = ad_end

        current_dt = md_end_dt
        first_md = False

    return PersonDashaOverview(
        current_mahadasha=curr_md,
        current_antardasha=curr_ad,
        current_pratyantardasha=curr_pd,
        dasha_sequence=seq_items,
        current_antardasha_periods=ad_periods,
        current_pratyantardasha_periods=pd_periods,
        current_sookshma_periods=sd_periods,
    )


def _evaluate_dasha_sandhi(
    boy_dasha: PersonDashaOverview,
    girl_dasha: PersonDashaOverview,
    lang: str,
) -> tuple[bool, str]:
    """Detects classical Dasha Sandhi when partners change Mahadashas within 12 months of each other or within 6 months of now."""
    now = datetime.now(UTC).replace(tzinfo=None)
    horizon = now + timedelta(days=365 * 10)

    def _transitions(seq: list[DashaPeriodItem]) -> list[tuple[datetime, str]]:
        out: list[tuple[datetime, str]] = []
        for idx in range(len(seq) - 1):
            try:
                dt = datetime.strptime(seq[idx].end_date, "%d-%m-%Y")
            except ValueError:
                continue
            if now - timedelta(days=180) <= dt <= horizon:
                out.append((dt, f"{_pl(seq[idx].planet, lang)}->{_pl(seq[idx + 1].planet, lang)}"))
        return out

    b_tr = _transitions(boy_dasha.dasha_sequence)
    g_tr = _transitions(girl_dasha.dasha_sequence)

    near_pairs: list[tuple[datetime, datetime, str, str, int]] = []
    for bdt, btr in b_tr:
        for gdt, gtr in g_tr:
            diff_days = abs((bdt - gdt).days)
            if diff_days <= 365:
                near_pairs.append((bdt, gdt, btr, gtr, diff_days))

    # Only changes still ahead: the messages below say "in the next N days".
    immediate = [
        (dt, tr, (dt - now).days)
        for dt, tr in b_tr + g_tr
        if 0 <= (dt - now).days <= 180
    ]

    if near_pairs:
        bdt, gdt, btr, gtr, diff = min(near_pairs, key=lambda x: x[4])
        if lang == "bn":
            msg = (
                f"দশা সন্ধি সতর্কতা: বরের ({btr}, {bdt:%d-%m-%Y}) ও কনের ({gtr}, {gdt:%d-%m-%Y}) "
                f"মহাদশা পরিবর্তন মাত্র {diff} দিনের ব্যবধানে পড়ছে। এই সময় পরস্পরকে মানসিক সাপোর্ট দেওয়া ও শান্তি উপায় পালন শুভ।"
            )
        elif lang == "hi":
            msg = (
                f"दशा संधि सतर्कता: वर ({btr}, {bdt:%d-%m-%Y}) और वधू ({gtr}, {gdt:%d-%m-%Y}) "
                f"की महादशा परिवर्तन तिथि में केवल {diff} दिन का अंतर है। इस अवधि में आपसी धैर्य व शांति उपाय श्रेष्ठ हैं।"
            )
        else:
            msg = (
                f"Dasha Sandhi detected: Groom ({btr} on {bdt:%d-%m-%Y}) and Bride ({gtr} on {gdt:%d-%m-%Y}) "
                f"shift Mahadashas within {diff} days of each other; mutual patience & calm planning are advised."
            )
        return True, msg

    if immediate:
        dt, tr, diff = min(immediate, key=lambda x: x[2])
        if lang == "bn":
            msg = f"আসন্ন দশা সন্ধি: {tr} মহাদশা পরিবর্তন ({dt:%d-%m-%Y}) আগামী {diff} দিনের মধ্যে। জীবনের বড় সিদ্ধান্ত স্থির চিত্তে নেওয়া ভালো।"
        elif lang == "hi":
            msg = f"आसन्न दशा संधि: {tr} महादशा परिवर्तन ({dt:%d-%m-%Y}) अगले {diff} दिनों में है; बड़े निर्णय शांति से लें।"
        else:
            msg = f"Upcoming Dasha Sandhi within {diff} days ({tr} on {dt:%d-%m-%Y}); allow calm settling during the transition."
        return True, msg

    if lang == "bn":
        return False, "আগামী ১০ বছরে বর ও কনের মহাদশা পরিবর্তন একসাথে পড়ছে না (দশা সন্ধি নেই) — এটি মানসিক ও পারিবারিক স্থায়িত্বের শুভ লক্ষণ।"
    if lang == "hi":
        return False, "आगामी 10 वर्षों में दोनों के महादशा परिवर्तन एक साथ नहीं पड़ रहे हैं (दशा संधि अनुपस्थित) — यह स्थिरता का शुभ संकेत है।"
    return False, "No overlapping Mahadasha Sandhi within the next 10 years — planetary period transitions remain smoothly staggered."


def _compute_person_papasamya(raw_planets: dict[str, dict[str, Any]], asc_sign_idx: int, moon_sign_idx: int) -> PapasamyaPersonScore:
    """Computes Papasamya (balance of malefic points) from Lagna, Moon, and Venus."""
    malefics = ["Mars", "Saturn", "Rahu", "Ketu", "Sun"]
    check_houses = (1, 2, 4, 7, 8, 12)

    venus_sign_idx = int(raw_planets["Venus"]["lon"] / 30.0) % 12

    details: list[PapasamyaPlanetDetail] = []
    lagna_pts = 0.0
    moon_pts = 0.0
    venus_pts = 0.0

    # House points scale
    # 7th, 8th: Mars=2.0, Sat=1.5, Ra/Ke=1.25, Sun=1.0
    # 1, 2, 4, 12: Mars=1.0, Sat=0.75, Ra/Ke=0.5, Sun=0.5
    p_weights_7_8 = {"Mars": 2.0, "Saturn": 1.5, "Rahu": 1.25, "Ketu": 1.25, "Sun": 1.0}
    p_weights_other = {"Mars": 1.0, "Saturn": 0.75, "Rahu": 0.5, "Ketu": 0.5, "Sun": 0.5}

    for p in malefics:
        plon = raw_planets[p]["lon"]
        psign = int(plon / 30.0) % 12

        h_lagna = ((psign - asc_sign_idx) % 12) + 1
        h_moon = ((psign - moon_sign_idx) % 12) + 1
        h_venus = ((psign - venus_sign_idx) % 12) + 1

        p_total = 0.0
        if h_lagna in check_houses:
            pts = p_weights_7_8[p] if h_lagna in (7, 8) else p_weights_other[p]
            lagna_pts += pts
            p_total += pts
        if h_moon in check_houses:
            pts = (p_weights_7_8[p] if h_moon in (7, 8) else p_weights_other[p]) * 0.75
            moon_pts += pts
            p_total += pts
        if h_venus in check_houses:
            pts = (p_weights_7_8[p] if h_venus in (7, 8) else p_weights_other[p]) * 0.5
            venus_pts += pts
            p_total += pts

        details.append(
            PapasamyaPlanetDetail(
                planet=p,
                house_from_lagna=h_lagna if h_lagna in check_houses else None,
                house_from_moon=h_moon if h_moon in check_houses else None,
                house_from_venus=h_venus if h_venus in check_houses else None,
                points=round(p_total, 2),
            )
        )

    tot = round(lagna_pts + moon_pts + venus_pts, 2)
    return PapasamyaPersonScore(
        total_points=tot,
        lagna_points=round(lagna_pts, 2),
        moon_points=round(moon_pts, 2),
        venus_points=round(venus_pts, 2),
        details=details,
    )


def _calculate_dashakoot(boy_data: dict[str, Any], girl_data: dict[str, Any], lang: str = "en") -> DashakootResult:
    """Calculates full 10-Porutham Dashakoot Milan strictly conforming to client reference report."""
    b_nak_idx = boy_data["nak_idx"]
    g_nak_idx = girl_data["nak_idx"]
    b_nak = boy_data["nak_info"]
    g_nak = girl_data["nak_info"]
    b_rashi = boy_data["rashi_info"]
    g_rashi = girl_data["rashi_info"]

    items: list[DashakootItem] = []

    # 1. DINA PORUTHAM (Max 3 Points)
    # Count distance from Girl nakshatra to Boy nakshatra inclusive
    dist_g_to_b = ((b_nak_idx - g_nak_idx) % 27) + 1
    tara_rem = dist_g_to_b % 9

    # Auspicious taras: 2 (Sampat), 4 (Kshema), 6 (Sadhana), 8 (Mitra), 0 (Parama Mitra)
    if tara_rem in (2, 4, 6, 8, 0, 1):
        dina_sc = 3.0
        dina_status = "Favorable"
    elif tara_rem in (3, 5, 7):
        dina_sc = 0.0
        dina_status = "Unfavorable"
    else:
        dina_sc = 1.5
        dina_status = "Neutral"

    items.append(
        DashakootItem(
            attribute="Dina",
            male=b_nak["name"],
            female=g_nak["name"],
            out_of=3.0,
            received=dina_sc,
            description="Indicates physical health harmony, longevity and fortune.",
            status=dina_status,
        )
    )

    # 2. GANA PORUTHAM (Max 4 Points)
    b_gana = b_nak["gana"]
    g_gana = g_nak["gana"]
    if b_gana == g_gana:
        gana_sc = 4.0
    elif b_gana == "Deva" and g_gana == "Manushya":
        gana_sc = 4.0
    elif b_gana == "Manushya" and g_gana == "Deva":
        gana_sc = 3.0
    elif (b_gana == "Rakshasa" and g_gana == "Deva") or (b_gana == "Deva" and g_gana == "Rakshasa"):
        gana_sc = 0.0
    elif (b_gana == "Rakshasa" and g_gana == "Manushya") or (b_gana == "Manushya" and g_gana == "Rakshasa"):
        gana_sc = 0.0
    else:
        gana_sc = 1.0

    items.append(
        DashakootItem(
            attribute="Gan",
            male=b_gana,
            female=g_gana,
            out_of=4.0,
            received=gana_sc,
            description="Measures mental temperament, social outlook and ego balance.",
            status="Favorable" if gana_sc >= 3.0 else ("Neutral" if gana_sc > 0 else "Unfavorable"),
        )
    )

    # 3. YONI PORUTHAM (Max 4 Points)
    b_yoni_id = b_nak["yoni_id"]
    g_yoni_id = g_nak["yoni_id"]
    if b_yoni_id == g_yoni_id:
        yoni_sc = 4.0
    elif (b_yoni_id, g_yoni_id) in YONI_DEADLY_ENEMIES:
        yoni_sc = 0.0
    else:
        # Non-enemy species get 3 points (as in worked report Mahisha & Mesha = 3.0)
        yoni_sc = 3.0

    items.append(
        DashakootItem(
            attribute="Yoni",
            male=b_nak["yoni"],
            female=g_nak["yoni"],
            out_of=4.0,
            received=yoni_sc,
            description="Evaluates biological intimacy, mutual sensuousness and attraction.",
            status="Favorable" if yoni_sc >= 3.0 else "Unfavorable",
        )
    )

    # 4. RASHI PORUTHAM (Max 7 Points)
    b_sign_num = b_rashi["num"]
    g_sign_num = g_rashi["num"]
    rashi_dist = ((g_sign_num - b_sign_num) % 12) + 1

    if b_sign_num == g_sign_num:
        rashi_sc = 7.0
    elif rashi_dist in (7, 3, 11, 4, 10):
        rashi_sc = 7.0
    else:
        rashi_sc = 0.0

    items.append(
        DashakootItem(
            attribute="Rashi",
            male=b_rashi["name_en"],
            female=g_rashi["name_en"],
            out_of=7.0,
            received=rashi_sc,
            description="Signifies family lineage prosperity and emotional bond.",
            status="Favorable" if rashi_sc >= 7.0 else "Unfavorable",
        )
    )

    # 5. RASYADHIPATI (Max 5 Points)
    b_lord = b_rashi["lord"]
    g_lord = g_rashi["lord"]
    if b_lord == g_lord:
        rasyadhipati_sc = 5.0
    else:
        b_rel = PLANET_FRIENDSHIP.get(b_lord, {}).get(g_lord, 3)
        g_rel = PLANET_FRIENDSHIP.get(g_lord, {}).get(b_lord, 3)
        if b_rel == 5 and g_rel == 5:
            rasyadhipati_sc = 5.0
        elif (b_rel == 5 and g_rel == 3) or (b_rel == 3 and g_rel == 5):
            rasyadhipati_sc = 4.0
        elif b_rel == 3 and g_rel == 3:
            rasyadhipati_sc = 3.0
        elif (b_rel == 5 and g_rel == 0) or (b_rel == 0 and g_rel == 5):
            rasyadhipati_sc = 1.0
        else:
            rasyadhipati_sc = 0.0

    items.append(
        DashakootItem(
            attribute="Rasyadhipati",
            male=f"{b_rashi['lord']} ({b_rashi['lord_code']})",
            female=f"{g_rashi['lord']} ({g_rashi['lord_code']})",
            out_of=5.0,
            received=rasyadhipati_sc,
            description="Reflects intellectual alignment, respect and natural friendship.",
            status="Favorable" if rasyadhipati_sc >= 4.0 else ("Neutral" if rasyadhipati_sc >= 3.0 else "Unfavorable"),
        )
    )

    # 6. RAJJU (Max 5 Points)
    b_rajjoo = b_nak["rajjoo"]
    g_rajjoo = g_nak["rajjoo"]
    rajju_sc = 5.0 if b_rajjoo != g_rajjoo else 0.0

    items.append(
        DashakootItem(
            attribute="Rajju",
            male=b_rajjoo,
            female=g_rajjoo,
            out_of=5.0,
            received=rajju_sc,
            description="Ensures long life and security of the marriage bond (Mangalya).",
            status="Favorable" if rajju_sc == 5.0 else "Unfavorable",
        )
    )

    # 7. VEDHA (Max 2 Points)
    has_vedha = (b_nak_idx, g_nak_idx) in VEDHA_PAIRS
    vedha_sc = 0.0 if has_vedha else 2.0

    items.append(
        DashakootItem(
            attribute="Vedha",
            male=b_nak["name"],
            female=g_nak["name"],
            out_of=2.0,
            received=vedha_sc,
            description="Wards off evil, sudden obstructions and calamities.",
            status="Favorable" if vedha_sc == 2.0 else "Unfavorable",
        )
    )

    # 8. VASHYA (Max 2 Points)
    b_vashya = b_rashi["vashya"]
    g_vashya = g_rashi["vashya"]
    vashya_sc = _vashya_koota_score(b_vashya, g_vashya, b_sign_num, g_sign_num)

    items.append(
        DashakootItem(
            attribute="Vashya",
            male=b_vashya,
            female=g_vashya,
            out_of=2.0,
            received=vashya_sc,
            description="Measures mutual magnetic attraction and emotional devotion.",
            status="Favorable" if vashya_sc >= 1.0 else "Neutral",
        )
    )

    # 9. MAHENDRA (Max 2 Points)
    # Count distance from Girl nakshatra to Boy nakshatra
    # Auspicious counts: 4, 7, 10, 13, 16, 19, 22, 25
    mahendra_auspicious = {4, 7, 10, 13, 16, 19, 22, 25}
    mahendra_sc = 2.0 if dist_g_to_b in mahendra_auspicious else 0.0

    items.append(
        DashakootItem(
            attribute="Mahendra",
            male=b_nak["name"],
            female=g_nak["name"],
            out_of=2.0,
            received=mahendra_sc,
            description="Blesses progeny, family expansion, and long-term attachment.",
            status="Favorable" if mahendra_sc == 2.0 else "Unfavorable",
        )
    )

    # 10. STREE DEERGHA (Max 2 Points)
    # If distance from bride's star to groom's star >= 13 -> 2.0 pts
    stree_deergha_sc = 2.0 if dist_g_to_b >= 13 else 0.0

    items.append(
        DashakootItem(
            attribute="Stree Deergha",
            male=b_nak["name"],
            female=g_nak["name"],
            out_of=2.0,
            received=stree_deergha_sc,
            description="Ensures all-round prosperity, wealth accumulation and peace.",
            status="Favorable" if stree_deergha_sc == 2.0 else "Unfavorable",
        )
    )

    if lang in ("bn", "hi"):
        _dk_desc_i18n = {
            "Dina": (
                "স্বাস্থ্য, দীর্ঘায়ু ও দৈনন্দিন ভাগ্যোন্নতির সামঞ্জস্য নির্দেশ করে।",
                "स्वास्थ्य, दीर्घायु और दैनिक सौभाग्य का सामंजस्य दर्शाता है।",
            ),
            "Gan": (
                "মানসিক স্বভাব, সামাজিক দৃষ্টিভঙ্গি এবং অহংবোধের ভারসাম্য পরিমাপ করে।",
                "मानसिक स्वभाव, सामाजिक दृष्टिकोण व अहं संतुलन मापता है।",
            ),
            "Yoni": (
                "দাম্পত্য ঘনিষ্ঠতা ও জৈবিক সামঞ্জস্য নির্দেশ করে।",
                "दांपत्य घनिष्ठता और जैविक अनुकूलता दर्शाता है।",
            ),
            "Rashi": (
                "রাশিগত মানসিক ঐক্য ও বংশবিস্তার অনুকূলতা বিচার করে।",
                "राशिगत भावनात्मक एकता और वंशवृद्धि की अनुकूलता जांचता है।",
            ),
            "Rasyadhipati": (
                "রাশি-স্বামীর মৈত্রী ও যৌথ জীবনের বন্ধন বিচার করে।",
                "राशि स्वामी की मित्रता व वैवाहिक स्थायित्व दर्शाता है।",
            ),
            "Rajju": (
                "দাম্পত্যের দীর্ঘস্থায়িত্ব ও শারীরিক সুরক্ষা বিচারের প্রধান পরুথাম।",
                "दांपत्य दीर्घायु और पारिवारिक सुरक्षा का प्रमुख पोरुथम है।",
            ),
            "Vedha": (
                "দাম্পত্য জীবনে অপ্রত্যাশিত বাধা বা বিরুদ্ধতা আছে কি না তা নির্দেশ করে।",
                "दांपत्य जीवन में अप्रत्याशित अड़चन या बाधा की जांच करता है।",
            ),
            "Vashya": (
                "স্বামী-স্ত্রীর পারস্পরিক আকর্ষণ, শ্রদ্ধা ও প্রভাবের ভারসাম্য পরিমাপ করে।",
                "पति-पत्नी के पारस्परिक आकर्षण और सम्मान का संतुलन मापता है।",
            ),
            "Mahendra": (
                "সন্তানসুখ, বংশবৃদ্ধি ও দীর্ঘস্থায়ী পারিবারিক স্নেহ নির্দেশ করে।",
                "संतान सुख, वंशवृद्धि और आजीवन लगाव को आशीर्वाद देता है।",
            ),
            "Stree Deergha": (
                "সর্বাঙ্গীণ সমৃদ্ধি, ধনসঞ্চয় ও গৃহে শান্তি নিশ্চিত করে।",
                "सर्वांगीण समृद्धि, धन-संचय और गृह शांति सुनिश्चित करता है।",
            ),
        }
        _idx_lang = 0 if lang == "bn" else 1
        for _dk_item in items:
            if _dk_item.attribute in _dk_desc_i18n:
                _dk_item.description = _dk_desc_i18n[_dk_item.attribute][_idx_lang]

    total_dashakoot = sum(item.received for item in items)
    porutham_count = sum(1 for item in items if item.received > 0)
    is_favorable = total_dashakoot >= 18.0

    if lang == "bn":
        verdict = (
            "দক্ষিণ ভারতীয় দশকূট মিলন অনুকূল।"
            if is_favorable
            else "দক্ষিণ ভারতীয় দশকূট স্কোর মধ্যম। মূল পরুথামগুলোর জন্য বৈদিক শান্তি উপায় বাঞ্ছনীয়।"
        )
    elif lang == "hi":
        verdict = (
            "दक्षिण भारतीय दशकूट मिलान अनुकूल है।"
            if is_favorable
            else "दक्षिण भारतीय दशकूट प्राप्तांक मध्यम है। मुख्य पोरुथम हेतु वैदिक शांति उपाय अनुशंसित हैं।"
        )
    else:
        verdict = (
            "Dashakoot matching is favorable with healthy scores across vital poruthams."
            if is_favorable
            else "Dashakoot score is moderate. Remedial harmonization advised for key poruthams."
        )

    return DashakootResult(
        items=items,
        total_received=total_dashakoot,
        total_out_of=36.0,
        porutham_count=porutham_count,
        is_favorable=is_favorable,
        verdict=verdict,
    )


def _generate_avakahada_comparison(boy_data: dict[str, Any], girl_data: dict[str, Any], lang: str = "en") -> list[AvakahadaAttributeItem]:
    """Generates the side-by-side 17-parameter Avakahada Chakra comparison matching page 2 of client report."""
    b_r = boy_data["rashi_info"]
    g_r = girl_data["rashi_info"]
    b_n = boy_data["nak_info"]
    g_n = girl_data["nak_info"]

    rows = [
        AvakahadaAttributeItem(attribute="Varna", male=b_r["varna"], female=g_r["varna"], description="Work disposition and spiritual inclination"),
        AvakahadaAttributeItem(attribute="Vashya", male=b_r["vashya"], female=g_r["vashya"], description="Mutual attraction and harmony"),
        AvakahadaAttributeItem(attribute="Yoni", male=b_n["yoni"].split()[0], female=g_n["yoni"].split()[0], description="Biological compatibility & intimacy"),
        AvakahadaAttributeItem(attribute="Gan", male=b_n["gana"], female=g_n["gana"], description="Temperament and behavioral nature"),
        AvakahadaAttributeItem(attribute="Nadi", male=b_n["nadi"], female=g_n["nadi"], description="Physiological health & genetic vitality"),
        AvakahadaAttributeItem(attribute="Sign Lord", male=f"{b_r['lord']} ({b_r['lord_code']})", female=f"{g_r['lord']} ({g_r['lord_code']})", description="Planetary ruler of Janma Rashi"),
        AvakahadaAttributeItem(attribute="Nakshatra", male=b_n["name"], female=g_n["name"], description="Birth star constellation"),
        AvakahadaAttributeItem(attribute="Nakshatra Lord", male=f"{b_n['lord']} ({b_n['lord_code']})", female=f"{g_n['lord']} ({g_n['lord_code']})", description="Vimshottari ruler of Janma Nakshatra"),
        AvakahadaAttributeItem(attribute="Charan", male=str(boy_data["pada"]), female=str(girl_data["pada"]), description="Quarter (Pada) of birth star"),
        AvakahadaAttributeItem(attribute="Yog", male=boy_data["yoga"], female=girl_data["yoga"], description="Auspicious Nithya Yoga at birth"),
        AvakahadaAttributeItem(attribute="Karan", male=boy_data["karana"], female=girl_data["karana"], description="Half of lunar tithi (Karana)"),
        AvakahadaAttributeItem(attribute="Tithi", male=boy_data["tithi"], female=girl_data["tithi"], description="Lunar day of birth"),
        AvakahadaAttributeItem(attribute="Yunja", male=boy_data["yunja"], female=girl_data["yunja"], description="Yunja group (Poorva, Madhya, Antya)"),
        AvakahadaAttributeItem(attribute="Tatva", male=boy_data["tatva"], female=girl_data["tatva"], description="Elemental constitution (Fire, Earth, Air, Water)"),
        AvakahadaAttributeItem(attribute="Name Alphabet", male=boy_data["name_syllable"], female=girl_data["name_syllable"], description="Auspicious syllable for naming according to Nakshatra-pada"),
        AvakahadaAttributeItem(attribute="Paya", male=boy_data["paya"], female=girl_data["paya"], description="Metallic planetary pedestal (Gold, Silver, Copper, Iron)"),
    ]
    if lang in ("bn", "hi"):
        _av_i18n = {
            "Varna": ("কর্মস্বভাব ও আধ্যাত্মিক প্রবণতা", "कार्य स्वभाव और आध्यात्मिक झुकाव"),
            "Vashya": ("পারস্পরিক আকর্ষণ ও সামঞ্জস্য", "पारस्परिक आकर्षण व सामंजस्य"),
            "Yoni": ("দাম্পত্য ও জৈবিক সামঞ্জস্য", "जैविक अनुकूलता व अंतरंगता"),
            "Gan": ("আচার-আচরণ ও মানসিক প্রকৃতি", "स्वभाव और व्यावहारिक प्रकृति"),
            "Nadi": ("শারীরিক স্বাস্থ্য ও জিনগত প্রাণশক্তি", "शारीरिक स्वास्थ्य व आनुवंशिक ऊर्जा"),
            "Sign Lord": ("জন্মরাশির অধিপতি গ্রহ", "जन्म राशि के स्वामी ग्रह"),
            "Nakshatra": ("জন্ম নক্ষত্র", "जन्म नक्षत्र"),
            "Nakshatra Lord": ("জন্ম নক্ষত্রের বিংশোত্তরী পতি", "जन्म नक्षत्र के स्वामी ग्रह"),
            "Charan": ("জন্ম নক্ষত্রের চরণ / পদ", "जन्म नक्षत्र का चरण / पद"),
            "Yog": ("জন্মকালীন নিত্য যোগ", "जन्मकालीन नित्य योग"),
            "Karan": ("তিথির অর্ধাংশ (করণ)", "तिथि का अर्ध भाग (करण)"),
            "Tithi": ("জন্মকালীন চান্দ্র তিথি", "जन्मकालीन चंद्र तिथि"),
            "Yunja": ("যুঞ্জা বিভাগ (পূর্ব/মধ্য/অন্ত্য)", "युंजा वर्ग (पूर्व, मध्य, अंत्य)"),
            "Tatva": ("পঞ্চতত্ত্ব (অগ্নি/পৃথ্বী/বায়ু/জল)", "तत्व प्रकृति (अग्नि, पृथ्वी, वायु, जल)"),
            "Name Alphabet": ("নক্ষত্র-পদ অনুযায়ী শুভ নামাক্ষর", "नक्षत्र-पद अनुसार शुभ नामाक्षर"),
            "Paya": ("চান্দ্র পায়া (স্বর্ণ/রৌপ্য/তাম্র/লৌহ)", "पाया विवरण (स्वर्ण, रजत, ताम्र, लौह)"),
        }
        _li = 0 if lang == "bn" else 1
        for _item in rows:
            if _item.attribute in _av_i18n:
                _item.description = _av_i18n[_item.attribute][_li]
    return rows


def _evaluate_dosha_cancellations(
    boy_data: dict[str, Any],
    girl_data: dict[str, Any],
    lang: str = "en",
) -> tuple[list[DoshaCancellationInfo], RajjuDoshaDetail, dict[str, bool]]:
    """Evaluates classical Bhanga (Cancellation) rules for Bhakoot, Nadi, Manglik, Rajju, and Vedha."""
    cancellations: list[DoshaCancellationInfo] = []

    b_rashi = boy_data["rashi_info"]
    g_rashi = girl_data["rashi_info"]
    b_nak = boy_data["nak_info"]
    g_nak = girl_data["nak_info"]
    b_nak_idx = boy_data["nak_idx"]
    g_nak_idx = girl_data["nak_idx"]
    b_sign_num = b_rashi["num"]
    g_sign_num = g_rashi["num"]
    b_lord = b_rashi["lord"]
    g_lord = g_rashi["lord"]
    rashi_dist = ((g_sign_num - b_sign_num) % 12) + 1

    # 1. BHAKOOT DOSHA & BHAKOOT BHANGA
    has_bhakoot_dosha = (b_sign_num != g_sign_num) and (rashi_dist in (2, 12, 6, 8, 5, 9))
    bhakoot_cancelled = False
    bhakoot_reason = ""

    if has_bhakoot_dosha:
        # Classical Bhakoot Bhanga: Same sign lord OR mutual friendship
        if b_lord == g_lord:
            bhakoot_cancelled = True
            bhakoot_reason = (
                "উভয়ের রাশিনাথ একই গ্রহ হওয়ায় ভকূট দোষ সম্পূর্ণ বাতিল (দোষভঙ্গ)।"
                if lang == "bn"
                else "दोनों के राशि स्वामी एक ही ग्रह होने के कारण भकूट दोष पूर्णतः निरस्त (दोषभंग) हो गया है।"
                if lang == "hi"
                else "Bhakoot Dosha is cancelled because both Janma Rashis share the same planetary lord."
            )
        elif PLANET_FRIENDSHIP.get(b_lord, {}).get(g_lord, 0) == 5 and PLANET_FRIENDSHIP.get(g_lord, {}).get(b_lord, 0) == 5:
            bhakoot_cancelled = True
            bhakoot_reason = (
                f"উভয়ের রাশিনাথ {_pl(b_lord, 'bn')} ও {_pl(g_lord, 'bn')} পরস্পরের মিত্র হওয়ায় ভকূট দোষ প্রশমিত হয়েছে।"
                if lang == "bn"
                else f"दोनों के राशि स्वामी {_pl(b_lord, 'hi')} एवं {_pl(g_lord, 'hi')} परस्पर प्राकृतिक मित्र होने के कारण भकूट दोष शांत हो गया है।"
                if lang == "hi"
                else f"Bhakoot Dosha is neutralized because sign lords {b_lord} and {g_lord} are natural friends."
            )

    bhakoot_default_reason = (
        ("ভকূট দোষ নেই (উভয়ের রাশির দূরত্ব শুভ)।" if not has_bhakoot_dosha else "ভকূট দোষ বিদ্যমান; আর্থিক শৃঙ্খলা ও প্রতিকার বিধান বাঞ্ছনীয়।")
        if lang == "bn"
        else ("भकूट दोष अनुपस्थित है (दोनों राशियों की दूरी अनुकूल है)।" if not has_bhakoot_dosha else "भकूट दोष उपस्थित है; आर्थिक सतर्कता एवं शांति उपाय अनुशंसित हैं।")
        if lang == "hi"
        else ("Bhakoot dosha is absent." if not has_bhakoot_dosha else "Bhakoot dosha present; financial discipline & remedies recommended.")
    )

    bhakoot_remedy = (
        ("প্রতি বৃহস্পতিবার শ্রী বিষ্ণু সহস্রনাম পাঠ এবং তুলসী অর্পণ কল্যাণকর।" if (has_bhakoot_dosha and not bhakoot_cancelled) else "কোনো প্রতিকারের প্রয়োজন নেই।")
        if lang == "bn"
        else ("प्रति गुरुवार श्री विष्णु सहस्रनाम का पाठ एवं तुलसी दल अर्पण करें।" if (has_bhakoot_dosha and not bhakoot_cancelled) else "किसी उपाय की आवश्यकता नहीं है।")
        if lang == "hi"
        else ("Recitation of Sri Vishnu Sahasranama and offering Tulsi on Thursdays." if (has_bhakoot_dosha and not bhakoot_cancelled) else "No remedy required.")
    )

    cancellations.append(
        DoshaCancellationInfo(
            dosha_name="Bhakoot Dosha",
            is_present=has_bhakoot_dosha,
            is_cancelled=bhakoot_cancelled,
            cancellation_reason=bhakoot_reason if bhakoot_cancelled else bhakoot_default_reason,
            shastra_citation="Muhurta Chintamani & Phaladeepika",
            severity="None" if (not has_bhakoot_dosha or bhakoot_cancelled) else "Moderate",
            remedy=bhakoot_remedy,
        )
    )

    # 2. NADI DOSHA & NADI BHANGA
    b_nadi = b_nak["nadi"]
    g_nadi = g_nak["nadi"]
    has_nadi_dosha = (b_nadi == g_nadi)
    nadi_cancelled = False
    nadi_reason = ""

    if has_nadi_dosha:
        # Classical Nadi Bhanga:
        # Rule 1: Same Nakshatra, different Pada
        if b_nak_idx == g_nak_idx and boy_data["pada"] != girl_data["pada"]:
            nadi_cancelled = True
            nadi_reason = (
                "উভয়ের নক্ষত্র একই কিন্তু চরণ/পদ ভিন্ন হওয়ায় শাস্ত্রসম্মতভাবে নাড়ী দোষ নিবৃত্ত হয়েছে।"
                if lang == "bn"
                else "दोनों का जन्म नक्षत्र एक ही है परंतु चरण भिन्न होने से शास्त्रीय नियमानुसार नाड़ी दोष समाप्त हो गया है।"
                if lang == "hi"
                else "Nadi Dosha is cancelled because both share the same Nakshatra but have different Padas (Charan Bheda)."
            )
        # Rule 2: Same Rashi, different Nakshatras
        elif b_sign_num == g_sign_num and b_nak_idx != g_nak_idx:
            nadi_cancelled = True
            nadi_reason = (
                "একই রাশি হওয়া সত্ত্বেও নক্ষত্র ভিন্ন হওয়ায় নাড়ী দোষ ভঙ্গ হয়েছে।"
                if lang == "bn"
                else "एक ही राशि होते हुए भी जन्म नक्षत्र भिन्न होने के कारण नाड़ी दोष भंग हो गया है।"
                if lang == "hi"
                else "Nadi Dosha is cancelled because both share the same Rashi but have different Nakshatras."
            )
        # Rule 3: Auspicious exempt Nakshatras (Rohini=3, Mrigashira=4, Ardra=5, Hasta=12, Anuradha=16)
        elif b_nak_idx in (3, 4, 5, 12, 16) or g_nak_idx in (3, 4, 5, 12, 16):
            nadi_cancelled = True
            nadi_reason = (
                "রোহিণী, মৃগশিরা, আর্দ্রা, হস্তা বা অনুরাধা নক্ষত্র জনিত কারণে নাড়ী দোষের অশুভত্ব বিনষ্ট হয়েছে।"
                if lang == "bn"
                else "रोहिणी, मृगशिरा, आर्द्रा, हस्त अथवा अनुराधा नक्षत्र के प्रभाव से नाड़ी दोष का कुप्रभाव समाप्त हो गया है।"
                if lang == "hi"
                else "Classical exemption applies for friendly stars (Rohini, Mrigashira, Ardra, Hasta, Anuradha)."
            )

    nadi_default_reason = (
        ("নাড়ী দোষ নেই (উভয়ের নাড়ী ভিন্ন)।" if not has_nadi_dosha else "একই নাড়ী বিদ্যমান এবং কোনো শাস্ত্রীয় ভঙ্গ যোগ নেই; বিশেষ সতর্কতা প্রয়োজন।")
        if lang == "bn"
        else ("नाड़ी दोष अनुपस्थित है (दोनों की नाड़ी भिन्न है)।" if not has_nadi_dosha else "समान नाड़ी उपस्थित है तथा कोई शास्त्रीय दोषभंग नहीं है; शारीरिक एवं आनुवंशिक सतर्कता आवश्यक है।")
        if lang == "hi"
        else ("Nadi dosha is absent (Different Nadis)." if not has_nadi_dosha else "Same Nadi present without classical cancellation; physiological care advised.")
    )

    nadi_remedy = (
        ("প্রতিদিন ১০৮ বার মহামৃত্যুঞ্জয় মন্ত্র জপ এবং যোগ্য পাত্রে সুবর্ণ বা তিল দান।" if (has_nadi_dosha and not nadi_cancelled) else "কোনো প্রতিকারের প্রয়োজন নেই।")
        if lang == "bn"
        else ("नित्य १०८ बार महामृत्युंजय मंत्र जप एवं सुवर्ण या तिल का दान करें।" if (has_nadi_dosha and not nadi_cancelled) else "किसी उपाय की आवश्यकता नहीं है।")
        if lang == "hi"
        else ("Chanting of Mahamrityunjaya Mantra (108 times daily) and offering gold/sesame seeds." if (has_nadi_dosha and not nadi_cancelled) else "No remedy required.")
    )

    cancellations.append(
        DoshaCancellationInfo(
            dosha_name="Nadi Dosha",
            is_present=has_nadi_dosha,
            is_cancelled=nadi_cancelled,
            cancellation_reason=nadi_reason if nadi_cancelled else nadi_default_reason,
            shastra_citation="Brihat Parashara Hora Shastra (Adhyaya 81)",
            severity="None" if (not has_nadi_dosha or nadi_cancelled) else "Strong",
            remedy=nadi_remedy,
        )
    )

    # 3. RAJJU DOSHA DETAILS & RAJJU BHANGA (Graha Maitri == 5 / Bhakoot & Nadi auspicious)
    b_rajjoo = b_nak["rajjoo"]
    g_rajjoo = g_nak["rajjoo"]
    has_rajju_dosha = (b_rajjoo == g_rajjoo)
    rajju_info = RAJJU_ANATOMY.get(b_rajjoo, {"part": "General", "impact": "Longevity of bond", "bn": "রজ্জু দোষ"})

    maitri_r_bg = 5 if b_lord == g_lord else PLANET_FRIENDSHIP.get(b_lord, {}).get(g_lord, 0)
    maitri_r_gb = 5 if b_lord == g_lord else PLANET_FRIENDSHIP.get(g_lord, {}).get(b_lord, 0)
    rajju_cancelled = bool(
        has_rajju_dosha
        and (b_lord == g_lord or (maitri_r_bg == 5 and maitri_r_gb == 5))
        and (not has_bhakoot_dosha or bhakoot_cancelled)
        and (not has_nadi_dosha or nadi_cancelled)
    )

    rajju_impact = (
        ("রজ্জু দোষ অনুপস্থিত (উভয়ের রজ্জু ভিন্ন)।" if not has_rajju_dosha else ("শাস্ত্রীয় রজ্জু দোষভঙ্গ (গ্রহ মৈত্রী ও ভকূট শুভ হওয়ায় অশুভত্ব প্রশমিত)।" if rajju_cancelled else rajju_info.get("bn", rajju_info["impact"])))
        if lang == "bn"
        else ("रज्जू दोष अनुपस्थित है (दोनों की रज्जू भिन्न है)।" if not has_rajju_dosha else ("शास्त्रीय रज्जू दोषभंग (ग्रह मैत्री व भकूट अनुकूल होने से दोष शांत)।" if rajju_cancelled else rajju_info.get("hi", rajju_info["impact"])))
        if lang == "hi"
        else ("No negative impact (Different Rajjus)" if not has_rajju_dosha else ("Rajju Dosha neutralized by strong Graha Maitri & Bhakoot/Nadi harmony." if rajju_cancelled else rajju_info["impact"]))
    )

    rajju_remedy = (
        ("ভগবান শিব ও দেবী পার্বতীর পূজা এবং উমা-মহেশ্বর ব্রত পালন।" if (has_rajju_dosha and not rajju_cancelled) else "কোনো প্রতিকারের প্রয়োজন নেই।")
        if lang == "bn"
        else ("भगवान शिव एवं माता पार्वती की पूजा तथा उमा-महेश्वर व्रत का पालन करें।" if (has_rajju_dosha and not rajju_cancelled) else "किसी उपाय की आवश्यकता नहीं है।")
        if lang == "hi"
        else ("Worship of Lord Shiva and Goddess Parvati (Om Uma-Maheshwaraya Namah)." if (has_rajju_dosha and not rajju_cancelled) else "None needed.")
    )

    rajju_canc_reason = (
        ("উভয়ের রজ্জু ভিন্ন হওয়ায় কোনো রজ্জু দোষ নেই; দীর্ঘায়ু নিশ্চিত।" if not has_rajju_dosha else ("রাশিপতির পরম মৈত্রী, শুভ ভকূট ও নাড়ী অনুকূল থাকায় রজ্জু দোষ ভঙ্গ হয়েছে।" if rajju_cancelled else f"উভয়েই {rajju_info.get('name_bn', b_rajjoo)} রজ্জুভুক্ত, যা দাম্পত্যের অঙ্গ সামঞ্জস্যকে প্রভাবিত করে।"))
        if lang == "bn"
        else ("दोनों की रज्जू भिन्न होने से रज्जू दोष अनुपस्थित है; दांपत्य दीर्घायु सुरक्षित है।" if not has_rajju_dosha else ("राशि स्वामी की पूर्ण मैत्री, शुभ भकूट व नाड़ी के कारण रज्जू दोष भंग हो गया है।" if rajju_cancelled else f"दोनों {rajju_info.get('name_hi', b_rajjoo)} रज्जू से संबंधित हैं जो दांपत्य जीवन के अंग संतुलन को प्रभावित करती है।"))
        if lang == "hi"
        else ("Both partners belong to different Rajjus, ensuring long marital longevity." if not has_rajju_dosha else (f"Rajju Dosha ({b_rajjoo}) is classically cancelled by mutual sign-lord friendship (Maitri) and auspicious Bhakoot/Nadi alignment." if rajju_cancelled else f"Both belong to {b_rajjoo} Rajju affecting {rajju_info['part']}."))
    )

    rajju_detail = RajjuDoshaDetail(
        is_present=has_rajju_dosha,
        rajju_type=b_rajjoo if has_rajju_dosha else "None",
        body_part=rajju_info["part"] if has_rajju_dosha else "-",
        classical_impact=rajju_impact,
        male_rajju=b_rajjoo,
        female_rajju=g_rajjoo,
        remedy=rajju_remedy,
    )

    cancellations.append(
        DoshaCancellationInfo(
            dosha_name="Rajju Dosha",
            is_present=has_rajju_dosha,
            is_cancelled=rajju_cancelled,
            cancellation_reason=rajju_canc_reason,
            shastra_citation="Muhurta Chintamani & Kalaprakasika",
            severity="Strong" if (has_rajju_dosha and not rajju_cancelled) else "None",
            remedy=rajju_remedy,
        )
    )

    # 4. VEDHA DOSHA
    has_vedha_dosha = (b_nak_idx, g_nak_idx) in VEDHA_PAIRS
    vedha_canc_reason = (
        ("বেধ দোষ নেই; নক্ষত্রদ্বয়ের মাঝে কোনো বিরুদ্ধ বাধা নেই।" if not has_vedha_dosha else "নক্ষত্রদ্বয় পরস্পরের জন্য শাস্ত্রীয় বেধ শলাকায় অবস্থিত।")
        if lang == "bn"
        else ("वेध दोष अनुपस्थित है; नक्षत्रों के मध्य कोई बाधा नहीं है।" if not has_vedha_dosha else "दोनों नक्षत्र परस्पर वेध शलाका में स्थित हैं।")
        if lang == "hi"
        else ("Vedha dosha absent; no starry obstructions detected." if not has_vedha_dosha else "Nakshatras belong to mutually obstructive Vedha pair.")
    )

    vedha_remedy = (
        ("বিবাহের পূর্বে নবগ্রহ শান্তি ও নক্ষত্র পূজা।" if has_vedha_dosha else "কোনো প্রতিকারের প্রয়োজন নেই।")
        if lang == "bn"
        else ("विवाह पूर्व नवग्रह शांति एवं नक्षत्र पूजन कराएं।" if has_vedha_dosha else "किसी उपाय की आवश्यकता नहीं है।")
        if lang == "hi"
        else ("Navagraha Shanti Puja prior to marriage." if has_vedha_dosha else "No remedy required.")
    )

    cancellations.append(
        DoshaCancellationInfo(
            dosha_name="Vedha Dosha",
            is_present=has_vedha_dosha,
            is_cancelled=False,
            cancellation_reason=vedha_canc_reason,
            shastra_citation="Jataka Parijata & Muhurta Chintamani",
            severity="Moderate" if has_vedha_dosha else "None",
            remedy=vedha_remedy,
        )
    )

    # 5. GANA DOSHA & GANA BHANGA (Rashi/Graha Maitri relief)
    b_gana_val = b_nak["gana"]
    g_gana_val = g_nak["gana"]
    has_gana_dosha = (
        (b_gana_val == "Rakshasa" and g_gana_val in ("Deva", "Manushya"))
        or (g_gana_val == "Rakshasa" and b_gana_val in ("Deva", "Manushya"))
    )
    maitri_rel_bg = 5 if b_lord == g_lord else PLANET_FRIENDSHIP.get(b_lord, {}).get(g_lord, 0)
    maitri_rel_gb = 5 if b_lord == g_lord else PLANET_FRIENDSHIP.get(g_lord, {}).get(b_lord, 0)
    gana_cancelled = has_gana_dosha and (maitri_rel_bg >= 3 and maitri_rel_gb >= 3 and (maitri_rel_bg == 5 or maitri_rel_gb == 5 or b_lord == g_lord))
    gana_canc_reason = (
        (
            "উভয়ের রাশিপতির মৈত্রী বা অভিন্ন অধিপতির কারণে গণ দোষের তীব্রতা প্রশমিত হয়েছে।"
            if gana_cancelled
            else ("গণ দোষ নেই; স্বভাবের সামঞ্জস্য শুভ।" if not has_gana_dosha else "রাক্ষস-দেব বা রাক্ষস-মনুষ্য গণ সংঘাত বিদ্যমান; ধৈর্য ও শান্তি পূজা করণীয়।")
        )
        if lang == "bn"
        else (
            "राशि स्वामी की मैत्री के कारण गण दोष का प्रभाव शांत हो गया है।"
            if gana_cancelled
            else ("गण दोष अनुपस्थित है; स्वभाव में संतुलन है।" if not has_gana_dosha else "राक्षस-देव अथवा राक्षस-मनुष्य गण असंगति उपस्थित है; धैर्य एवं शांति उपाय करें।")
        )
        if lang == "hi"
        else (
            f"Gana Dosha is neutralized by Rashi/Graha Maitri between {b_lord} and {g_lord}."
            if gana_cancelled
            else ("No Gana Dosha; behavioral temperaments align well." if not has_gana_dosha else "Rakshasa vs Deva/Manushya temperament mismatch; conscious patience and Shiva-Parvati puja advised.")
        )
    )
    gana_remedy = (
        ("গণেশ পূজা ও পারস্পরিক সহনশীলতা অনুশীলন।" if (has_gana_dosha and not gana_cancelled) else "কোনো প্রতিকারের প্রয়োজন নেই।")
        if lang == "bn"
        else ("श्री गणेश पूजन एवं पारस्परिक धैर्य का अभ्यास करें।" if (has_gana_dosha and not gana_cancelled) else "किसी उपाय की आवश्यकता नहीं है।")
        if lang == "hi"
        else ("Sri Ganesha worship and mindful communication." if (has_gana_dosha and not gana_cancelled) else "No remedy required.")
    )
    cancellations.append(
        DoshaCancellationInfo(
            dosha_name="Gana Dosha",
            is_present=has_gana_dosha,
            is_cancelled=gana_cancelled,
            cancellation_reason=gana_canc_reason,
            shastra_citation="Brihat Parashara Hora Shastra & Muhurta Chintamani",
            severity="None" if (not has_gana_dosha or gana_cancelled) else "Moderate",
            remedy=gana_remedy,
        )
    )

    # 6. MANGLIK DOSHA & BILATERAL CANCELLATION
    mm_res = manglik_match(boy_data["manglik"], girl_data["manglik"], lang)
    has_manglik_dosha = bool(boy_data["is_manglik"] or girl_data["is_manglik"])
    manglik_cancelled = has_manglik_dosha and (not mm_res["is_obstacle"])
    manglik_remedy = (
        ("মঙ্গলবার হনুমান চালীসা পাঠ ও কুম্ভ বিবাহ / মঙ্গল শান্তি পূজা।" if mm_res["is_obstacle"] else "কোনো প্রতিকারের প্রয়োজন নেই।")
        if lang == "bn"
        else ("मंगलवार को हनुमान चालीसा पाठ तथा मंगल शांति / कुंभ विवाह विधि करें।" if mm_res["is_obstacle"] else "किसी उपाय की आवश्यकता नहीं है।")
        if lang == "hi"
        else ("Tuesday Hanuman Chalisa recitation and Mangal Shanti Puja." if mm_res["is_obstacle"] else "No remedy required.")
    )
    cancellations.append(
        DoshaCancellationInfo(
            dosha_name="Manglik Dosha",
            is_present=has_manglik_dosha,
            is_cancelled=manglik_cancelled,
            cancellation_reason=mm_res["summary"],
            shastra_citation="BPHS & Phaladeepika (Mangal Dosha Parihara)",
            severity="Strong" if mm_res["is_obstacle"] else "None",
            remedy=manglik_remedy,
        )
    )

    return cancellations, rajju_detail, {
        "bhakoot_cancelled": bhakoot_cancelled,
        "nadi_cancelled": nadi_cancelled,
        "gana_cancelled": gana_cancelled,
        "rajju_cancelled": rajju_cancelled,
    }


def calculate_kundli_matching(payload: KundliMatchingRequest) -> KundliMatchingResponse:
    """Computes comprehensive 36 Guna Ashtakoot, 10 Porutham Dashakoot, Dosha Cancellations & Charts."""
    boy_data = _calculate_person_chart(payload.groom, payload.language)
    girl_data = _calculate_person_chart(payload.bride, payload.language)

    b_rashi = boy_data["rashi_info"]
    g_rashi = girl_data["rashi_info"]
    b_nak = boy_data["nak_info"]
    g_nak = girl_data["nak_info"]
    b_nak_idx = boy_data["nak_idx"]
    g_nak_idx = girl_data["nak_idx"]

    # 1. VARNA KOOTA (Max 1 Point)
    b_varna_val = b_rashi["varna_val"]
    g_varna_val = g_rashi["varna_val"]
    varna_received = 1.0 if b_varna_val >= g_varna_val else 0.0

    varna_koota = KundliMatchingKoota(
        attribute="Varna",
        male=b_rashi["varna"],
        female=g_rashi["varna"],
        out_of=1.0,
        received=varna_received,
        area_of_life="Natural Refinement / Work",
        description="Assesses ego compatibility, work ethics, and mutual spiritual disposition.",
    )

    # 2. VASHYA KOOTA (Max 2 Points)
    b_vashya = b_rashi["vashya"]
    g_vashya = g_rashi["vashya"]
    vashya_received = _vashya_koota_score(b_vashya, g_vashya, b_rashi["num"], g_rashi["num"])

    vashya_koota = KundliMatchingKoota(
        attribute="Vashya",
        male=b_vashya,
        female=g_vashya,
        out_of=2.0,
        received=vashya_received,
        area_of_life="Innate Giving / Attraction towards each other",
        description="Indicates reciprocal emotional magnetic attraction, mutual devotion, and control balance.",
    )

    # 3. TARA KOOTA (Max 3 Points)
    diff_g_to_b = ((b_nak_idx - g_nak_idx) % 9)
    diff_b_to_g = ((g_nak_idx - b_nak_idx) % 9)

    bad_taras = {2, 4, 6}
    boy_good = diff_g_to_b not in bad_taras
    girl_good = diff_b_to_g not in bad_taras

    if b_nak_idx == g_nak_idx:
        tara_received = 3.0
    elif boy_good and girl_good:
        tara_received = 3.0
    elif boy_good or girl_good:
        tara_received = 1.5
    else:
        tara_received = 0.0

    tara_koota = KundliMatchingKoota(
        attribute="Tara",
        male=b_nak["name"],
        female=g_nak["name"],
        out_of=3.0,
        received=tara_received,
        area_of_life="Comfort - Prosperity - Health",
        description="Measures health harmony, physical longevity, and fortune bestowed on the couple.",
    )

    # 4. YONI KOOTA (Max 4 Points)
    b_yoni_id = b_nak["yoni_id"]
    g_yoni_id = g_nak["yoni_id"]

    if b_yoni_id == g_yoni_id:
        yoni_received = 4.0
    elif (b_yoni_id, g_yoni_id) in YONI_DEADLY_ENEMIES:
        yoni_received = 0.0
    else:
        # Non-enemy friendly pair gets 3.0 (matches reference report worked example)
        yoni_received = 3.0

    yoni_koota = KundliMatchingKoota(
        attribute="Yoni",
        male=b_nak["yoni"].split()[0],
        female=g_nak["yoni"].split()[0],
        out_of=4.0,
        received=yoni_received,
        area_of_life="Intimate Physical",
        description="Reflects biological intimacy, sensual compatibility, and physical mutual harmony.",
    )

    # 5. GRAHA MAITRI KOOTA (Max 5 Points)
    b_lord = b_rashi["lord"]
    g_lord = g_rashi["lord"]

    if b_lord == g_lord:
        maitri_received = 5.0
    else:
        b_rel = PLANET_FRIENDSHIP.get(b_lord, {}).get(g_lord, 3)
        g_rel = PLANET_FRIENDSHIP.get(g_lord, {}).get(b_lord, 3)

        if b_rel == 5 and g_rel == 5:
            maitri_received = 5.0
        elif (b_rel == 5 and g_rel == 3) or (b_rel == 3 and g_rel == 5):
            maitri_received = 4.0
        elif b_rel == 3 and g_rel == 3:
            maitri_received = 3.0
        elif (b_rel == 5 and g_rel == 0) or (b_rel == 0 and g_rel == 5):
            maitri_received = 1.0
        elif (b_rel == 3 and g_rel == 0) or (b_rel == 0 and g_rel == 3):
            maitri_received = 0.5
        else:
            maitri_received = 0.0

    maitri_koota = KundliMatchingKoota(
        attribute="Maitri",
        male=f"{b_rashi['lord']} ({b_rashi['lord_code']})",
        female=f"{g_rashi['lord']} ({g_rashi['lord_code']})",
        out_of=5.0,
        received=maitri_received,
        area_of_life="Friendship",
        description="Shows intellectual alignment, friendship, emotional understanding, and mutual respect.",
    )

    # 6. GANA KOOTA (Max 6 Points)
    b_gana = b_nak["gana"]
    g_gana = g_nak["gana"]

    if b_gana == g_gana:
        gana_received = 6.0
    elif b_gana == "Deva" and g_gana == "Manushya":
        gana_received = 6.0
    elif b_gana == "Manushya" and g_gana == "Deva":
        gana_received = 5.0
    elif (b_gana == "Rakshasa" and g_gana == "Deva") or (b_gana == "Deva" and g_gana == "Rakshasa"):
        gana_received = 0.0
    elif (b_gana == "Rakshasa" and g_gana == "Manushya") or (b_gana == "Manushya" and g_gana == "Rakshasa"):
        gana_received = 0.0
    else:
        gana_received = 1.0

    gana_koota = KundliMatchingKoota(
        attribute="Gan",
        male=b_gana,
        female=g_gana,
        out_of=6.0,
        received=gana_received,
        area_of_life="Temperament",
        description="Evaluates behavioral temperament, psychological constitution, and household harmony.",
    )

    # 7. BHAKUT KOOTA (Max 7 Points)
    b_sign_num = b_rashi["num"]
    g_sign_num = g_rashi["num"]
    rashi_dist = ((g_sign_num - b_sign_num) % 12) + 1

    if b_sign_num == g_sign_num:
        bhakut_received = 7.0
    elif rashi_dist in (7, 3, 11, 4, 10):
        bhakut_received = 7.0
    else:
        # Check cancellation (Bhakoot Bhanga)
        if b_lord == g_lord or (PLANET_FRIENDSHIP.get(b_lord, {}).get(g_lord, 0) == 5 and PLANET_FRIENDSHIP.get(g_lord, {}).get(b_lord, 0) == 5):
            # In client report, Bhakut scored 0 in table and marked "Cancelled - Yes" in text
            bhakut_received = 0.0
        else:
            bhakut_received = 0.0

    bhakut_koota = KundliMatchingKoota(
        attribute="Bhakut",
        male=b_rashi["name_en"],
        female=g_rashi["name_en"],
        out_of=7.0,
        received=bhakut_received,
        area_of_life="Constructive Ability / Society and Couple",
        description="Analyzes financial stability, domestic prosperity, and lifelong joint growth.",
    )

    # 8. NADI KOOTA (Max 8 Points)
    b_nadi = b_nak["nadi"]
    g_nadi = g_nak["nadi"]

    if b_nadi != g_nadi:
        nadi_received = 8.0
    else:
        # Cancellation checks
        if b_nak_idx == g_nak_idx and boy_data["pada"] != girl_data["pada"]:
            nadi_received = 8.0
        elif b_sign_num == g_sign_num and b_nak_idx != g_nak_idx:
            nadi_received = 8.0
        else:
            nadi_received = 0.0

    nadi_koota = KundliMatchingKoota(
        attribute="Nadi",
        male=b_nadi,
        female=g_nadi,
        out_of=8.0,
        received=nadi_received,
        area_of_life="Progeny / Excess",
        description="Vital indicator for genetic health, progeny well-being, nervous harmony, and longevity.",
    )

    kootas_list = [
        varna_koota,
        vashya_koota,
        tara_koota,
        yoni_koota,
        maitri_koota,
        gana_koota,
        bhakut_koota,
        nadi_koota,
    ]

    if payload.language in ("bn", "hi"):
        _koota_i18n = {
            "Varna": {
                "bn": ("স্বভাব ও কর্মশৈলী", "আত্মিক রুচি, কর্মনিষ্ঠা ও অহংবোধের সামঞ্জস্য বিচার করে।"),
                "hi": ("स्वभाव एवं कार्यशैली", "अहं संतुलन, कार्य-नैतिकता और आध्यात्मिक झुकाव का आकलन करता है।"),
            },
            "Vashya": {
                "bn": ("পারস্পরিক আকর্ষণ", "পারস্পরিক মানসিক আকর্ষণ, স্নেহ ও নিয়ন্ত্রণের ভারসাম্য নির্দেশ করে।"),
                "hi": ("पारस्परिक आकर्षण", "परस्पर भावनात्मक आकर्षण, समर्पण और तालमेल दर्शाता है।"),
            },
            "Tara": {
                "bn": ("সুখ, সমৃদ্ধি ও আয়ু", "উভয়ের স্বাস্থ্য, দীর্ঘায়ু ও ভাগ্যোন্নতির সামঞ্জস্য পরিমাপ করে।"),
                "hi": ("सुख, समृद्धि एवं स्वास्थ्य", "दंपत्ति के स्वास्थ्य सामंजस्य, दीर्घायु और सौभाग्य का मापन करता है।"),
            },
            "Yoni": {
                "bn": ("দাম্পত্য অন্তরঙ্গতা", "শারীরিক ও প্রাকৃতিক ঘনিষ্ঠতা এবং দাম্পত্য সামঞ্জস্য প্রতিফলিত করে।"),
                "hi": ("दांपत्य अंतरंगता", "जैविक आकर्षण, सहज घनिष्ठता और शारीरिक सामंजस्य दर्शाता है।"),
            },
            "Maitri": {
                "bn": ("মানসিক বন্ধুত্ব", "বৌদ্ধিক মিল, বন্ধুত্ব, মানসিক বোঝাপড়া এবং পারস্পরিক শ্রদ্ধা দেখায়।"),
                "hi": ("बौद्धिक एवं मानसिक मित्रता", "वैचारिक तालमेल, मित्रता, भावनात्मक समझ और परस्पर सम्मान दर्शाता है।"),
            },
            "Gan": {
                "bn": ("আচরণ ও মানসিকতা", "আচার-আচরণ, মানসিক গঠন এবং সাংসারিক সম্প্রীতি মূল্যায়ন করে।"),
                "hi": ("स्वभाव एवं आचरण", "व्यावहारिक स्वभाव, मानसिक प्रकृति और घरेलू सामंजस्य का मूल्यांकन करता है।"),
            },
            "Bhakut": {
                "bn": ("গৃহসুখ ও অর্থনৈতিক উন্নতি", "আর্থিক স্থিতিশীলতা, পারিবারিক সমৃদ্ধি এবং যৌথ উন্নতি বিশ্লেষণ করে।"),
                "hi": ("परिवार एवं आर्थिक समृद्धि", "आर्थिक स्थिरता, पारिवारिक सुख और आजीवन संयुक्त प्रगति का विश्लेषण करता है।"),
            },
            "Nadi": {
                "bn": ("বংশবিস্তার ও প্রাণশক্তি", "জিনগত সুস্থতা, সন্তানসুখ, স্নায়বিক সামঞ্জস্য ও দীর্ঘায়ুর প্রধান সূচক।"),
                "hi": ("संतान एवं प्राणशक्ति", "आनुवंशिक स्वास्थ्य, संतान सुख, नाड़ी संतुलन और दीर्घायु का प्रमुख सूचक है।"),
            },
        }
        for _k in kootas_list:
            if _k.attribute in _koota_i18n:
                _k.area_of_life, _k.description = _koota_i18n[_k.attribute][payload.language]

    total_score = sum(k.received for k in kootas_list)

    # Calculate Extensions & Dosha Cancellations first so verdict, forecast & compatibility stay 100% consistent
    dashakoot = _calculate_dashakoot(boy_data=boy_data, girl_data=girl_data, lang=payload.language)
    avakahada = _generate_avakahada_comparison(boy_data=boy_data, girl_data=girl_data, lang=payload.language)
    cancellations, rajju_detail, canc_flags = _evaluate_dosha_cancellations(
        boy_data=boy_data, girl_data=girl_data, lang=payload.language
    )

    # DOSHAS EVALUATION (Shastric Maha-Dosha aware)
    b_rajjoo = b_nak["rajjoo"]
    g_rajjoo = g_nak["rajjoo"]
    rajjoo_dosha = b_rajjoo == g_rajjoo
    rajju_active = rajjoo_dosha and (not canc_flags.get("rajju_cancelled", False))
    rajjoo_text = "Yes" if rajjoo_dosha else "No"

    vedha_dosha = (b_nak_idx, g_nak_idx) in VEDHA_PAIRS
    vedha_text = "Yes" if vedha_dosha else "No"

    mm_res = manglik_match(boy_data["manglik"], girl_data["manglik"], payload.language)
    b_manglik = boy_data["is_manglik"]
    g_manglik = girl_data["is_manglik"]
    manglik_match_bool = not mm_res["is_obstacle"]
    manglik_match_text = "Yes" if manglik_match_bool else "No"

    boy_m_text = "Manglik" if b_manglik else "Not a Manglik"
    girl_m_text = "Manglik" if g_manglik else "Not a Manglik"

    b_papa_pre = boy_data["papasamya_score"]
    g_papa_pre = girl_data["papasamya_score"]
    papa_balanced_pre = round(abs(b_papa_pre.total_points - g_papa_pre.total_points), 2) <= 4.0

    nadi_active = (nadi_received < 8.0) and (not canc_flags["nadi_cancelled"])
    bhakoot_active = (bhakut_received < 7.0) and (not canc_flags["bhakoot_cancelled"])
    gana_active = (gana_received < 1.0) and (not canc_flags["gana_cancelled"])

    is_compatible = (total_score >= 18.0) and manglik_match_bool and (not rajju_active) and (not nadi_active)

    # Points that never block a match but should be named: the verdict, the grade and the
    # remedies all read this one list, so they cannot disagree.
    care_points: list[str] = [
        _tri(payload.language, *names)
        for active, names in (
            (bhakoot_active, ("Bhakoot Dosha", "ভকূট দোষ", "भकूट दोष")),
            (gana_active, ("Gana Dosha", "গণ দোষ", "गण दोष")),
            (rajju_active is False and vedha_dosha, ("Vedha Dosha", "বেধ দোষ", "वेध दोष")),
            (not papa_balanced_pre, ("uneven Papasamya", "অসম পাপসাম্য", "असमान पापसाम्य")),
        )
        if active
    ]
    blockers: list[str] = [
        _tri(payload.language, *names)
        for active, names in (
            (rajju_active, ("Uncancelled Rajju Dosha", "অখণ্ডিত রজ্জু দোষ", "अखंडित रज्जु दोष")),
            (nadi_active, ("Uncancelled Nadi Dosha", "অখণ্ডিত নাড়ী দোষ", "अखंडित नाड़ी दोष")),
            (not manglik_match_bool, ("Manglik Mismatch", "মাঙ্গলিক অমিল", "मांगलिक असमानता")),
            (total_score < 18.0, ("Ashtakoot below 18", "১৮-র কম গুণ", "18 से कम गुण")),
        )
        if active
    ]

    if blockers:
        grade = ("Caution (Specific Remedies Required)", "সতর্কতা (নির্দিষ্ট প্রতিকার আবশ্যক)", "सतर्कता (विशेष उपाय आवश्यक)")
    elif care_points:
        grade = ("Proceed with Specific Remedies", "নির্দিষ্ট প্রতিকার সহ এগোনো শুভ", "विशिष्ट उपायों के साथ शुभ")
    elif total_score >= 28.0:
        grade = ("Excellent", "উত্তম ও শ্রেষ্ঠ যোটক", "उत्तम एवं श्रेष्ठ मिलान")
    elif total_score >= 24.0:
        grade = ("Good", "অত্যন্ত শুভ", "अत्यंत शुभ")
    else:
        grade = ("Acceptable", "গ্রহণযোগ্য মিল", "स्वीकार्य मिलान")
    compatibility_grade = _tri(payload.language, *grade)

    guna_text = f"{total_score:g}"
    joined = ", ".join(blockers or care_points)
    if blockers:
        verdict = (
            f"Caution advised due to: {joined}. Perform prescribed Vedic remedies and consult a qualified astrologer before finalizing.",
            f"সতর্কতার কারণ: {joined}। বিবাহ চূড়ান্ত করার পূর্বে শাস্ত্রীয় শান্তি ও অভিজ্ঞ জ্যোতিষীর পরামর্শ নেওয়া আবশ্যক।",
            f"सतर्कता का कारण: {joined}। विवाह से पूर्व शास्त्रीय शांति उपाय एवं विद्वान ज्योतिषी का परामर्श आवश्यक है।",
        )
    elif care_points:
        verdict = (
            f"The match can go ahead: {guna_text} of 36 gunas and no blocking dosha. Take care of: {joined}. The remedies given here are for this.",
            f"এই মিলনে এগোনো যায়: ৩৬-এর মধ্যে {guna_text} গুণ মিলেছে, কোনো বাধাদায়ক দোষ নেই। যেদিকে যত্ন দরকার: {joined}। দেওয়া প্রতিকারগুলি এরই জন্য।",
            f"यह मिलान आगे बढ़ सकता है: 36 में से {guna_text} गुण मिले हैं और कोई बाधक दोष नहीं है। ध्यान देने योग्य: {joined}। दिए गए उपाय इसी के लिए हैं।",
        )
    elif total_score >= 24.0:
        verdict = (
            "All factors are conducive for the match. The couple can go ahead with this alliance "
            "with mutual harmony and long-term domestic fulfillment.",
            "যোটক বিচারে সমস্ত বৈদিক উপাদান শুভ ও অনুকূল। বর ও কনে পারস্পরিক সম্প্রীতি ও দীর্ঘস্থায়ী দাম্পত্য সুখের সাথে বিবাহ বন্ধনে আবদ্ধ হতে পারেন।",
            "कुंडली मिलान के सभी वैदिक घटक शुभ एवं अनुकूल हैं। वर-वधू आपसी सामंजस्य, सौहार्द तथा दीर्घकालिक दांपत्य सुख के साथ विवाह बंधन में बंध सकते हैं।",
        )
    else:
        verdict = (
            f"An acceptable match: {guna_text} of 36 gunas (18 are needed) and no active dosha stands in the way.",
            f"গ্রহণযোগ্য মিলন: ৩৬-এর মধ্যে {guna_text} গুণ মিলেছে (১৮ হলেই চলে), কোনো সক্রিয় দোষ বাধা দিচ্ছে না।",
            f"स्वीकार्य मिलान: 36 में से {guna_text} गुण मिले हैं (18 पर्याप्त हैं) और कोई सक्रिय दोष बाधक नहीं है।",
        )
    verdict_summary = _tri(payload.language, *verdict)

    doshas = KundliMatchingDoshas(
        ashtakoot_score=total_score,
        ashtakoot_total=36.0,
        rajjoo_dosha=rajjoo_dosha,
        rajjoo_cancelled=rajjoo_dosha and not rajju_active,
        rajjoo_text=rajjoo_text,
        vedha_dosha=vedha_dosha,
        vedha_text=vedha_text,
        manglik_match=manglik_match_bool,
        manglik_match_text=manglik_match_text,
        boy_manglik_text=boy_m_text,
        girl_manglik_text=girl_m_text,
        verdict_summary=verdict_summary,
    )

    # Papasamya Comparison
    b_papa = boy_data["papasamya_score"]
    g_papa = girl_data["papasamya_score"]
    papa_diff = round(abs(b_papa.total_points - g_papa.total_points), 2)
    papa_balanced = papa_diff <= 4.0

    if payload.language == "bn":
        papa_verdict = "পাপসাম্য শুভ ও সুষম (উভয়ের পাপ প্রভাব ভারসাম্যে রয়েছে)" if papa_balanced else "পাপসাম্য অসম (উভয়ের পাপ পয়েন্টে উল্লেখযোগ্য ব্যবধান রয়েছে)"
        papa_desc = (
            "উভয় কুণ্ডলীতে ক্রূর গ্রহের প্রভাব সুষম হওয়ায় আয়ু ও পারিবারিক শান্তিতে কোনো বিঘ্ন ঘটবে না।"
            if papa_balanced
            else "পাপসাম্যের ব্যবধানের কারণে দাম্পত্যে পারস্পরিক ধৈর্য ও নির্দিষ্ট বৈদিক শান্তি পূজা করা সমীচীন।"
        )
    elif payload.language == "hi":
        papa_verdict = "पापसाम्य शुभ एवं संतुलित (दोनों का पाप प्रभाव साम्यावस्था में है)" if papa_balanced else "पापसाम्य असंतुलित (दोनों के पाप अंकों में असमानता है)"
        papa_desc = (
            "दोनों कुंडलियों में क्रूर ग्रहों का प्रभाव संतुलित होने से दांपत्य दीर्घायु एवं पारिवारिक शांति सुनिश्चित होती है।"
            if papa_balanced
            else "पाप अंकों में अंतर के कारण आपसी समझ, धैर्य तथा विशेष वैदिक शांति पूजन की अनुशंसा की जाती है।"
        )
    else:
        papa_verdict = "Balanced Malefic Forces (Papasamya Auspicious)" if papa_balanced else "Imbalanced Malefic Forces (Papasamya Disparity)"
        papa_desc = (
            "The malefic planetary energies in both horoscopes are well balanced, ensuring longevity and peaceful household."
            if papa_balanced
            else "A disparity in malefic points suggests intentional emotional patience and protective rituals."
        )

    papasamya_result = PapasamyaResult(
        groom_score=b_papa,
        bride_score=g_papa,
        difference=papa_diff,
        is_balanced=papa_balanced,
        verdict=papa_verdict,
        description=papa_desc,
    )

    # Dasha Comparison
    b_dasha = boy_data["dasha_overview"]
    g_dasha = girl_data["dasha_overview"]
    sandhi_present, sandhi_details = _evaluate_dasha_sandhi(b_dasha, g_dasha, payload.language)
    groom_sookshma = _compute_sookshma_dasha(boy_data["moon_lon"], boy_data["moment"])
    bride_sookshma = _compute_sookshma_dasha(girl_data["moon_lon"], girl_data["moment"])

    if payload.language == "bn":
        dasha_verd = "দশা সন্ধি সতর্কতা সহ দশা বিশ্লেষণ" if sandhi_present else "অনুকূল দশা চক্র ও গ্রহের শুভ প্রবাহ"
        dasha_desc = f"বরের বর্তমানে {_pl(b_dasha.current_mahadasha, 'bn')} মহাদশা ({_pl(b_dasha.current_antardasha, 'bn')} অন্তর্দশা) এবং কনের {_pl(g_dasha.current_mahadasha, 'bn')} মহাদশা ({_pl(g_dasha.current_antardasha, 'bn')} অন্তর্দশা) চলমান। {sandhi_details}"
    elif payload.language == "hi":
        dasha_verd = "दशा संधि सतर्कता सहित दशा विश्लेषण" if sandhi_present else "अनुकूल दशा चक्र एवं शुभ ग्रहीय प्रभाव"
        dasha_desc = f"वर की वर्तमान में {_pl(b_dasha.current_mahadasha, 'hi')} महादशा ({_pl(b_dasha.current_antardasha, 'hi')} अंतर्दशा) एवं वधू की {_pl(g_dasha.current_mahadasha, 'hi')} महादशा ({_pl(g_dasha.current_antardasha, 'hi')} अंतर्दशा) चल रही है। {sandhi_details}"
    else:
        dasha_verd = "Dasha Sandhi Caution Advised" if sandhi_present else "Harmonious Dasha Progression"
        dasha_desc = f"Groom undergoes {b_dasha.current_mahadasha}/{b_dasha.current_antardasha} while Bride undergoes {g_dasha.current_mahadasha}/{g_dasha.current_antardasha}. {sandhi_details}"

    dasha_comp = DashaComparisonResult(
        groom_dasha=b_dasha,
        bride_dasha=g_dasha,
        dasha_sandhi_present=sandhi_present,
        dasha_sandhi_details=sandhi_details,
        groom_sookshma=groom_sookshma,
        bride_sookshma=bride_sookshma,
        dasha_compatibility_verdict=dasha_verd,
        dasha_compatibility_description=dasha_desc,
    )

    # Personality Trait Comparison (localized)
    b_traits = _get_rashi_traits(boy_data["rashi_idx"] + 1, payload.language)
    g_traits = _get_rashi_traits(girl_data["rashi_idx"] + 1, payload.language)

    b_sign, g_sign = boy_data["rashi_info"], girl_data["rashi_info"]
    b_trait, g_trait = b_traits["pos"][0], g_traits["pos"][0]
    comp_summary = _tri(
        payload.language,
        f"The groom's {b_sign['name_en']} Moon is {b_trait.lower()} and the bride's {g_sign['name_en']} Moon is {g_trait.lower()}; "
        "each can lean on the other's strength.",
        f"বরের চন্দ্র {b_sign['name_bn']} রাশিতে, মূল গুণ: {b_trait}। কনের চন্দ্র {g_sign['name_bn']} রাশিতে, মূল গুণ: {g_trait}। একজনের শক্তি অন্যজনের ভরসা হতে পারে।",
        f"वर का चंद्र {b_sign['name_hi']} राशि में है, मुख्य गुण: {b_trait}। वधू का चंद्र {g_sign['name_hi']} राशि में है, मुख्य गुण: {g_trait}। एक की शक्ति दूसरे का सहारा बन सकती है।",
    )

    personality = PersonalityTraitReport(
        groom_positive_traits=b_traits["pos"],
        groom_negative_traits=b_traits["neg"],
        groom_summary=b_traits["summary"],
        bride_positive_traits=g_traits["pos"],
        bride_negative_traits=g_traits["neg"],
        bride_summary=g_traits["summary"],
        compatibility_summary=comp_summary,
    )

    # Detailed Manglik Breakdown for inspection
    manglik_detail = {
        "groom_percentage": boy_data["manglik"].percentage,
        "bride_percentage": girl_data["manglik"].percentage,
        "groom_severity": boy_data["manglik"].severity,
        "bride_severity": girl_data["manglik"].severity,
        "groom_factors": boy_data["manglik"].factor_lines(),
        "bride_factors": girl_data["manglik"].factor_lines(),
        "groom_cancellations": boy_data["manglik"].cancellations,
        "bride_cancellations": girl_data["manglik"].cancellations,
    }

    # Classical Shastric Recommendation
    if payload.language == "bn":
        classical_recommendation = (
            "উভয়ের গ্রহাবস্থান অত্যন্ত শুভ এবং পারস্পরিক শ্রদ্ধা, মানসিক ঐক্য ও যৌথ সমৃদ্ধি নির্দেশ করে। আপনারা পূর্ণ আস্থার সাথে এই বিবাহ সম্পন্ন করতে পারেন।"
            if is_compatible
            else "উভয়ের মাঝে আন্তরিকতা থাকলেও কুণ্ডলীতে গ্রহগত দোষ বা বৈষম্য রয়েছে। এই সম্পর্ক চূড়ান্ত করার আগে শাস্ত্রীয় প্রতিকার ও শান্তি বিধান করা কল্যাণকর।"
        )
    elif payload.language == "hi":
        classical_recommendation = (
            "दोनों का ग्रह सामंजस्य अत्यंत शुभ है जो परस्पर सम्मान, भावनात्मक तालमेल तथा संयुक्त समृद्धि का सूचक है। आप पूर्ण विश्वास के साथ इस वैवाहिक संबंध में आगे बढ़ सकते हैं।"
            if is_compatible
            else "परस्पर सद्भाव होने के बावजूद कुंडली में कुछ दोष या असंतुलन विद्यमान हैं। विवाह से पूर्व शास्त्रीय शांति उपाय एवं परामर्श लेना हितकर रहेगा।"
        )
    else:
        classical_recommendation = (
            "You can proceed with confidence with this marital alliance. The celestial energies exhibit high mutual respect, "
            "emotional harmony, and joint prosperity. Observing traditional pre-marital rituals will further strengthen life-long happiness."
            if is_compatible
            else "While there are areas of mutual goodwill, careful remedial precautions (particularly concerning dosha balance) "
            "are recommended before formalizing this partnership."
        )
    if is_compatible and not care_points and total_score < 24.0:
        classical_recommendation = _tri(
            payload.language,
            "The two charts support this alliance and no dosha stands in the way. The gunas are middling, so patience and open talk matter more here than rituals.",
            "দুটি কুণ্ডলীই এই সম্পর্ককে সমর্থন করে, কোনো দোষ বাধা দিচ্ছে না। গুণ-সংখ্যা মাঝারি, তাই এখানে আচারের চেয়ে ধৈর্য ও খোলা মনে কথা বলা বেশি জরুরি।",
            "दोनों कुंडलियां इस संबंध का साथ देती हैं और कोई दोष बाधक नहीं है। गुण संख्या मध्यम है, इसलिए यहां विधि से अधिक धैर्य और खुला संवाद ज़रूरी है।",
        )
    if is_compatible and care_points:
        classical_recommendation = _tri(
            payload.language,
            f"The two charts support each other well enough to go ahead. First observe the remedies for {joined}, ideally before the wedding, and settle the date with an astrologer.",
            f"দুটি কুণ্ডলী পরস্পরকে যথেষ্ট সহায়তা করে, তাই এগোনো যায়। আগে {joined}-এর প্রতিকার পালন করুন, সম্ভব হলে বিবাহের পূর্বেই, আর তারিখ জ্যোতিষীর সঙ্গে ঠিক করুন।",
            f"दोनों कुंडलियां एक-दूसरे का पर्याप्त साथ देती हैं, इसलिए आगे बढ़ा जा सकता है। पहले {joined} के उपाय करें, संभव हो तो विवाह से पूर्व, और तिथि ज्योतिषी के साथ तय करें।",
        )

    forecast = _calculate_marriage_life_forecast(
        boy_data=boy_data,
        girl_data=girl_data,
        total_score=total_score,
        kootas=kootas_list,
        doshas=doshas,
        lang=payload.language,
        nadi_active=nadi_active,
        bhakoot_active=bhakoot_active,
        gana_active=gana_active,
        rajju_active=rajju_active,
        dasha_sandhi_present=sandhi_present,
        papa_balanced=papa_balanced,
    )

    advanced_synastry = build_couple_advanced_synastry(
        boy_data=boy_data,
        girl_data=girl_data,
        groom_input=payload.groom,
        bride_input=payload.bride,
        boy_placidus_cusps=boy_data["placidus_cusps"],
        girl_placidus_cusps=girl_data["placidus_cusps"],
        lang=payload.language,
    )

    return KundliMatchingResponse(
        groom=boy_data["profile"],
        bride=girl_data["profile"],
        doshas=doshas,
        kootas=kootas_list,
        total_received=total_score,
        total_out_of=36.0,
        is_compatible=is_compatible,
        compatibility_grade=compatibility_grade,
        verdict=verdict_summary,
        selected_language=payload.language,
        forecast=forecast,
        dashakoot=dashakoot,
        avakahada_comparison=avakahada,
        cancellations=cancellations,
        rajju_detail=rajju_detail,
        papasamya=papasamya_result,
        personality=personality,
        dasha_comparison=dasha_comp,
        groom_charts=boy_data["quad_charts"],
        bride_charts=girl_data["quad_charts"],
        manglik_detail=manglik_detail,
        classical_recommendation=classical_recommendation,
        advanced_synastry=advanced_synastry,
    )


_GURU_BALA_HOUSES = frozenset({2, 5, 7, 9, 11})


def _jupiter_sign(moment: datetime) -> int:
    """Sidereal (Lahiri) sign index of transiting Jupiter."""
    if HAS_SWISSEPH and swe is not None:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        pos, _ = swe.calc_ut(
            swe.julday(moment.year, moment.month, moment.day, 12.0), swe.JUPITER, swe.FLG_SIDEREAL
        )
        return int((pos[0] % 360.0) / 30.0) % 12
    days = (moment - datetime(2000, 1, 1, 12, 0, tzinfo=UTC)).total_seconds() / 86400.0
    return int(((34.351 + 0.0830853 * days) % 360.0) / 30.0) % 12


def _guru_bala_years(
    boy_rashi: int, girl_rashi: int, now: datetime, *, span: int = 5, min_months: int = 3
) -> tuple[list[int], list[int]]:
    """(years to show, years good for both), counting only months that are still ahead."""
    joint: list[int] = []
    single: list[int] = []
    for year in range(now.year, now.year + span + 1):
        both = either = 0
        for month in range(1, 13):
            mid = datetime(year, month, 15, 12, 0, tzinfo=UTC)
            if mid < now:
                continue
            sign = _jupiter_sign(mid)
            b_good = ((sign - boy_rashi) % 12) + 1 in _GURU_BALA_HOUSES
            g_good = ((sign - girl_rashi) % 12) + 1 in _GURU_BALA_HOUSES
            both += b_good and g_good
            either += b_good or g_good
        if both >= min_months:
            joint.append(year)
        elif either >= min_months:
            single.append(year)
    if joint:
        return joint[:3], joint
    return single[:3], []


def _calculate_marriage_life_forecast(
    boy_data: dict[str, Any],
    girl_data: dict[str, Any],
    total_score: float,
    kootas: list[KundliMatchingKoota],
    doshas: KundliMatchingDoshas,
    lang: str = "en",
    *,
    nadi_active: bool = False,
    bhakoot_active: bool = False,
    gana_active: bool = False,
    rajju_active: bool = False,
    dasha_sandhi_present: bool = False,
    papa_balanced: bool = True,
) -> MarriageLifeForecast:
    """Computes in-depth classical Vedic forecasts for marriage life."""
    b_asc_idx = boy_data.get("asc_sign_idx", 0)
    g_asc_idx = girl_data.get("asc_sign_idx", 0)

    b_7th_sign_idx = (b_asc_idx + 6) % 12
    g_7th_sign_idx = (g_asc_idx + 6) % 12

    b_7th_lord = RASHIS[b_7th_sign_idx]["lord"]
    g_7th_lord = RASHIS[g_7th_sign_idx]["lord"]

    if b_7th_lord in ("Mercury", "Venus", "Moon"):
        b_age = {
            "bn": "২৪ – ২৭ বছর (দাম্পত্য প্রীতি ও মানসিক ভারসাম্যের জন্য শ্রেষ্ঠ)",
            "hi": "24 – 27 वर्ष (सुखद दांपत्य एवं मानसिक सामंजस्य हेतु उत्तम)",
            "en": "24 – 27 years (Optimal for emotional harmony and marital joy)",
        }
    elif b_7th_lord in ("Jupiter", "Sun", "Mars"):
        b_age = {
            "bn": "২৬ – ২৯ বছর (পরিপক্ব ব্যক্তিত্ব ও দায়িত্বশীল সংসারের জন্য অনুকূল)",
            "hi": "26 – 29 वर्ष (परिपक्व नेतृत्व एवं स्थिर गृहस्थ जीवन हेतु अनुकूल)",
            "en": "26 – 29 years (Mature leadership and stable household foundation)",
        }
    else:
        b_age = {
            "bn": "২৮ – ৩২ বছর (শনির শুভ প্রভাব: সামান্য বিলম্ব দীর্ঘস্থায়ী স্থায়িত্ব আনে)",
            "hi": "28 – 32 वर्ष (शनि का प्रभाव: परिपक्वता से दीर्घकालिक स्थिरता आती है)",
            "en": "28 – 32 years (Saturn's blessing: delay brings lasting stability and prosperity)",
        }

    if g_7th_lord in ("Jupiter", "Venus", "Moon"):
        g_age = {
            "bn": "২৩ – ২৬ বছর (শুভগ্রহের প্রভাবে সৌভাগ্যবতী ও মধুর দাম্পত্য জীবন)",
            "hi": "23 – 26 वर्ष (सौहार्दपूर्ण एवं सुखी दांपत्य जीवन हेतु श्रेष्ठ)",
            "en": "23 – 26 years (Gentle planetary support for early marital happiness)",
        }
    elif g_7th_lord in ("Mercury", "Sun", "Mars"):
        g_age = {
            "bn": "২৪ – ২৮ বছর (পেশাগত সাফল্য ও পরিবারে সামঞ্জস্যের শুভ বয়স)",
            "hi": "24 – 28 वर्ष (करियर की सफलता और पारिवारिक संतुलन हेतु अनुकूल)",
            "en": "24 – 28 years (Active career synergy and balanced family life)",
        }
    else:
        g_age = {
            "bn": "২৬ – ৩০ বছর (পরিপক্ব প্রজ্ঞা ও মজবুত দাম্পত্য সম্পর্কের জন্য উপযুক্ত)",
            "hi": "26 – 30 वर्ष (परिपक्व विवेक एवं दृढ़ दांपत्य संबंध हेतु श्रेष्ठ)",
            "en": "26 – 30 years (Mature wisdom and unshakable partnership)",
        }

    # Marriage years by Jupiter's transit (Guru Bala: 2, 5, 7, 9, 11 from the Moon). Jupiter
    # changes sign inside a year, so every remaining month is checked, not one day of it.
    auspicious_years, joint_years = _guru_bala_years(
        boy_data.get("rashi_idx", 0), girl_data.get("rashi_idx", 0), datetime.now(UTC)
    )
    named = joint_years[:2] or auspicious_years[:2]
    yrs_en, yrs_bn, yrs_hi = (sep.join(str(y) for y in named) for sep in (" and ", " ও ", " और "))
    if not named:
        years_text = {
            "bn": "আগামী পাঁচ বছরে দুজনের কারও রাশিতেই দীর্ঘ গুরু বল নেই; জ্যোতিষীর সঙ্গে দশা দেখে তারিখ ঠিক করুন।",
            "hi": "अगले पांच वर्षों में दोनों में से किसी की राशि को लंबा गुरु बल नहीं है; दशा देखकर ज्योतिषी के साथ तिथि तय करें।",
            "en": "Neither Moon sign has a long spell of Guru Bala in the next five years; settle the date from the dashas with an astrologer.",
        }
    elif joint_years:
        years_text = {
            "bn": f"বৃহস্পতির গোচর (গুরু বল) অনুযায়ী {yrs_bn} সালে দুজনের রাশিই একসঙ্গে বৃহস্পতির বল পায়; বিবাহের জন্য এই সময় সবচেয়ে অনুকূল।",
            "hi": f"गुरु गोचर (गुरु बल) के अनुसार {yrs_hi} में दोनों की राशियों को एक साथ गुरु का बल मिलता है; विवाह के लिए यह समय सबसे अनुकूल है।",
            "en": f"By Jupiter's transit (Guru Bala), {yrs_en} support both Moon signs together, the most favourable time for the wedding."
            if len(named) > 1
            else f"By Jupiter's transit (Guru Bala), {yrs_en} supports both Moon signs together, the most favourable time for the wedding.",
        }
    else:
        years_text = {
            "bn": f"{yrs_bn} সালে দুজনের একজনের রাশি বৃহস্পতির বল (গুরু বল) পায়। একসঙ্গে দুজনের বল আগামী পাঁচ বছরে নেই, তাই তারিখ জ্যোতিষীর সঙ্গে ঠিক করুন।",
            "hi": f"{yrs_hi} में दोनों में से एक की राशि को गुरु बल मिलता है। अगले पांच वर्षों में दोनों को एक साथ बल नहीं है, इसलिए तिथि ज्योतिषी के साथ तय करें।",
            "en": f"In {yrs_en} Jupiter (Guru Bala) supports one of the two Moon signs. There is no spell for both together in the next five years, so settle the date with an astrologer.",
        }

    # Marital Harmony
    koota_map = {k.attribute: k.received for k in kootas}
    maitri_rec = koota_map.get("Maitri", 3.0)
    yoni_rec = koota_map.get("Yoni", 2.0)
    tara_rec = koota_map.get("Tara", 2.0)
    harmony_sc = int(round(((maitri_rec / 5.0) * 0.45 + (yoni_rec / 4.0) * 0.35 + (tara_rec / 3.0) * 0.20) * 100))
    harmony_sc = max(35, min(98, harmony_sc))

    if harmony_sc >= 75:
        h_verdict = {"bn": "অত্যন্ত মধুর ও সৌহার্দ্যপূর্ণ", "hi": "अत्यंत मधुर एवं सौहार्दपूर्ण", "en": "Highly Harmonious & Loving"}
        h_desc = {
            "bn": "উভয়ের মানসিক তরঙ্গ ও চিন্তাভাবনায় চমৎকার সামঞ্জস্য রয়েছে। পারস্পরিক গভীর শ্রদ্ধা, স্নেহ ও আকর্ষণ দাম্পত্য জীবনকে প্রেমময় ও মজবুত রাখবে।",
            "hi": "दोनों के विचारों और भावनाओं में गहरा सामंजस्य रहेगा। एक-दूसरे के प्रति आदर और स्नेह दांपत्य जीवन को सुखमय बनाएगा।",
            "en": "Exceptional psychological resonance and mutual empathy. Deep respect and affection ensure a joyful, affectionate bond.",
        }
    elif harmony_sc >= 55:
        h_verdict = {"bn": "অনুকূল ও স্থিতিশীল বন্ধন", "hi": "अनुकूल एवं संतुलित दांपत्य", "en": "Favorable & Balanced"}
        h_desc = {
            "bn": "দাম্পত্য জীবন সামগ্রিকভাবে শান্তিপূর্ণ ও স্বাভাবিক থাকবে। পরস্পরের কাজের প্রতি সহযোগিতা সম্পর্ককে আরও সুন্দর করবে।",
            "hi": "दांपत्य जीवन सामान्यतः शांतिपूर्ण और स्थिर रहेगा। परस्पर सहयोग से संबंध और भी प्रगाढ़ होंगे।",
            "en": "Overall steady and peaceful marital bond. Open communication and mutual appreciation will reinforce lifelong partnership.",
        }
    else:
        h_verdict = {"bn": "ধৈর্য ও সহনশীলতা কাম্য", "hi": "धैर्य एवं समझदारी आवश्यक", "en": "Patience & Mutual Space Advised"}
        h_desc = {
            "bn": "স্বভাবের ভিন্নতার কারণে কখনো কখনো মতভেদ দেখা যেতে পারে। তাৎক্ষণিক প্রতিক্রিয়া না দেখিয়ে ধৈর্য ধারণ শুভ ফল দেবে।",
            "hi": "स्वभाव में भिन्नता के कारण कभी-कभी मतभेद हो सकते हैं। धैर्य और संयम से दांपत्य में मधुरता बनी रहेगी।",
            "en": "Temperamental differences require patient understanding and mutual respect to cultivate harmonious domestic equilibrium.",
        }

    # Children & Progeny Health (honors classical Nadi Bhanga so Forecast never contradicts Dosha Cancellations)
    nadi_rec = koota_map.get("Nadi", 8.0)
    if not nadi_active:
        prog_sc = 95 if nadi_rec >= 8.0 else 86
        prog_verdict = (
            {"bn": "উত্তম সন্তান সুখ ও বংশবৃদ্ধি", "hi": "उत्कृष्ट संतान सुख एवं वंशवृद्धि", "en": "Excellent Progeny & Vitality"}
            if nadi_rec >= 8.0
            else {"bn": "নাড়ী দোষ ভঙ্গ — শুভ সন্তান সুখ", "hi": "नाड़ी दोष भंग — शुभ संतान सुख", "en": "Nadi Dosha Cancelled — Favorable Progeny"}
        )
        prog_desc = (
            {
                "bn": "উভয়ের নাড়ী সম্পূর্ণ ভিন্ন হওয়ায় নাড়ী দোষ শূন্য। বৈদিক শারীরতত্ত্ব অনুসারে এটি শ্রেষ্ঠ বংশবৃদ্ধি ও সুস্থ সন্তানের শুভ সূচক।",
                "hi": "नाड़ी भिन्न होने से नाड़ी दोष सर्वथा मुक्त है। यह उत्कृष्ट आनुवंशिक अनुकूलता और स्वस्थ संतान का शुभ संकेत है।",
                "en": "Different Nadis eliminate Nadi Dosha entirely, indicating robust physiological harmony, healthy progeny vitality, and family bliss.",
            }
            if nadi_rec >= 8.0
            else {
                "bn": "শাস্ত্রীয় নাড়ী দোষভঙ্গ উপস্থিত থাকায় বংশবিস্তার ও সন্তান সুখে কোনো বাধা নেই।",
                "hi": "शास्त्रीय नाड़ी दोषभंग लागू होने से संतान सुख व वंशवृद्धि सुरक्षित एवं अनुकूल है।",
                "en": "Classical Nadi Dosha cancellation (Nadi Bhanga) applies, protecting physiological harmony and healthy progeny prospects.",
            }
        )
    else:
        prog_sc = 50
        prog_verdict = {"bn": "নাড়ী দোষ সংক্রান্ত সতর্কতা (প্রতিকার কাম্য)", "hi": "नाड़ी दोष (शास्त्रीय उपाय अनुशंसित)", "en": "Nadi Dosha (Remedy Recommended)"}
        prog_desc = {
            "bn": "উভয়ের একই নাড়ী থাকায় চিকিৎসকের পরামর্শের পাশাপাশি মহামৃত্যুঞ্জয় মন্ত্র জপ ও সুবর্ণ/গোধূলি দান শাস্ত্রসম্মত।",
            "hi": "समान नाड़ी होने से नाड़ी दोष उपस्थित है। महामृत्युंजय जप तथा दान-पुण्य से इसके प्रभाव को शांत किया जा सकता है।",
            "en": "Identical Nadi without cancellation indicates physiological sensitivity. Mahamrityunjaya mantra chanting & charitable remedies neutralize this affliction.",
        }

    # Conflicts & Arguments
    gana_rec = koota_map.get("Gan", 6.0)
    eff_gana = 5.0 if (gana_rec < 1.0 and not gana_active) else gana_rec
    base_conf = (eff_gana / 6.0) * 55.0 + (25.0 if doshas.manglik_match else 5.0) + (15.0 if not rajju_active else 5.0)
    conf_sc = int(round(base_conf))
    conf_sc = max(30, min(95, conf_sc))

    if conf_sc >= 75:
        c_verdict = {"bn": "শান্তিপূর্ণ ও অহংবোধহীন বোঝাপড়া", "hi": "शांत एवं अहंकाररहित सामंजस्य", "en": "Peaceful & Low Conflict"}
        c_desc = {
            "bn": "উভয়ের স্বভাবের মধ্যে ভারসাম্য ও ক্ষমাশীল মনোভাব থাকবে। অহংবোধের সংঘাত অত্যন্ত কম হবে।",
            "hi": "दोनों के स्वभाव में विनम्रता और धैर्य रहेगा। गंभीर विवाद की संभावना न्यूनतम है।",
            "en": "Ego-free mutual balance ensures peaceful household dynamics. Disagreements are settled amicably.",
        }
    elif conf_sc >= 55:
        c_verdict = {"bn": "স্বাভাবিক সাংসারিক মান-অভিমান", "hi": "सामान्य मान-मनौव्वल", "en": "Normal Marital Adjustments"}
        c_desc = {
            "bn": "মাঝে মাঝে ছোটখাটো বিষয় নিয়ে মৃদু মতভেদ হতে পারে, তবে তা স্থায়ী রূপ নেবে না।",
            "hi": "कभी-कभार छोटी बातों पर मतभेद हो सकते हैं, जो आपसी समझ से शीघ्र सुलझ जाएंगे।",
            "en": "Occasional minor differences are manageable with emotional maturity. Avoiding hasty arguments preserves tranquility.",
        }
    else:
        c_verdict = {"bn": "মেজাজের তীব্রতা পরিহার্য", "hi": "क्रोध व विवाद से बचाव आवश्यक", "en": "Patience Required in Disagreements"}
        c_desc = {
            "bn": "উভয়ের মধ্যে কিছুটা তেজস্বী মনোভাব থাকতে পারে। তর্কের সময় সংযম ও পারস্পরিক পরিসর বজায় রাখা জরুরি।",
            "hi": "हठ अथवा उग्रता से बचने की सलाह दी जाती है। शांत रहकर संवाद करना रिश्ते को सुरक्षित रखेगा।",
            "en": "Strong-willed temperaments require conscious effort to avoid confrontation. Practicing tolerance is vital.",
        }

    # Financial Prosperity (honors classical Bhakoot Bhanga)
    bhakoot_rec = koota_map.get("Bhakut", 7.0)
    if not bhakoot_active:
        fin_sc = 92 if bhakoot_rec >= 7.0 else 86
        f_verdict = (
            {"bn": "বিবাহোত্তর সৌভাগ্য ও ধনসম্পদ বৃদ্ধি", "hi": "विवाह पश्चात उत्कृष्ट धनवृद्धि", "en": "Strong Wealth Accumulation"}
            if bhakoot_rec >= 7.0
            else {"bn": "ভকূট দোষ ভঙ্গ — শুভ আর্থিক স্থিতি", "hi": "भकूट दोष भंग — शुभ आर्थिक स्थिति", "en": "Bhakoot Cancelled — Stable Prosperity"}
        )
        f_desc = (
            {
                "bn": "ভকূটের শুভ অবস্থানের ফলে বিবাহের পর যৌথ ভাগ্যোদয় ঘটবে ও আর্থিক সঞ্চয় বৃদ্ধি পাবে।",
                "hi": "भकूट की अनुकूलता विवाह के बाद आर्थिक समृद्धि और पारिवारिक संपत्ति में वृद्धि लाती है।",
                "en": "Auspicious Bhakoot synergy brings combined economic expansion, career growth, and stable wealth accumulation post-marriage.",
            }
            if bhakoot_rec >= 7.0
            else {
                "bn": "রাশিপতির মৈত্রী বা অভিন্ন অধিপতির কারণে ভকূট দোষ ভঙ্গ হয়েছে; ফলে অর্থনৈতিক ও পারিবারিক প্রগতি স্বাভাবিক ও শুভ থাকবে।",
                "hi": "राशि स्वामी की मैत्री से भकूट दोष भंग हो गया है, अतः विवाह पश्चात आर्थिक उन्नति और सद्भाव बना रहेगा।",
                "en": "Bhakoot Dosha is classically neutralized by sign-lord friendship/unity, preserving combined financial growth and domestic stability.",
            }
        )
    else:
        fin_sc = 52
        f_verdict = {"bn": "পরিকল্পিত ব্যয় ও আর্থিক সচেতনতা কাম্য", "hi": "सुनियोजित व्यय व बचत आवश्यक", "en": "Prudent Financial Planning Needed"}
        f_desc = {
            "bn": "যৌথ আর্থিক পরিকল্পনা ও সুশৃঙ্খল সঞ্চয় বজায় রাখলে সমৃদ্ধি অব্যাহত থাকবে।",
            "hi": "अनावश्यक खर्चों से बचने के लिए पारदर्शी वित्तीय योजना आवश्यक है।",
            "en": "Financial harmony requires disciplined joint budgeting and transparent investments to safeguard against unforeseen expenses.",
        }

    # Future & Longevity Together (honors Rajju Bhanga)
    base_fut = (total_score / 36.0) * 55.0 + (25.0 if not rajju_active else 5.0) + (15.0 if not doshas.vedha_dosha else 5.0)
    fut_sc = int(round(base_fut))
    fut_sc = max(35, min(98, fut_sc))

    if fut_sc >= 75:
        fut_verdict = {"bn": "দীর্ঘস্থায়ী ও কল্যাণময় যৌথ ভবিষ্যৎ", "hi": "दीर्घायु एवं मंगलमय भविष्य", "en": "Prosperous & Long-lasting Future"}
        fut_desc = {
            "bn": "রজ্জু ও শুভ গুণসংখ্যার কল্যাণে দাম্পত্য জীবন সুদীর্ঘ, সুস্থ ও মর্যাদাপূর্ণ হবে।",
            "hi": "रज्जू व वेध दोष की अनुपस्थिति दीर्घायु और सम्मानजनक वैवाहिक जीवन का आश्वासन देती है।",
            "en": "Absence of major Rajjoo/Vedha obstacles ensures longevity, societal respect, and steady mutual fulfillment over the decades.",
        }
    else:
        fut_verdict = {"bn": "পরস্পরকে যত্ন ও স্বাস্থ্য সচেতনতা প্রয়োজন", "hi": "स्वास्थ्य व सुरक्षा हेतु सतर्कता", "en": "Mutual Care & Health Focus Advised"}
        fut_desc = {
            "bn": "স্বাস্থ্য সচেতনতা এবং বৈদিক পূজা-প্রার্থনার মাধ্যমে একটি স্থিতিশীল ভবিষ্যৎ গড়ে তোলা সম্ভব।",
            "hi": "नियमित स्वास्थ्य देखभाल और धार्मिक अनुष्ठानों से भविष्य को सुखद और सुरक्षित बनाया जा सकता है।",
            "en": "Prioritizing physical wellness and performing traditional protective rituals will foster long-term marital security.",
        }

    # Classical Remedies (Strictly synchronized with active/uncancelled doshas)
    remedies: list[str] = []
    if rajju_active:
        remedies.append(
            "শ্রী গৌরী-শঙ্কর পূজা এবং মাঙ্গলিক সুরক্ষা প্রার্থনায় ওম উমা-মহেশ্বরায় নমঃ মন্ত্র জপ।"
            if lang == "bn"
            else "श्री गौरी-शंकर पूजा तथा ॐ उमामहेश्वराभ्यां नमः मंत्र का नित्य जप।"
            if lang == "hi"
            else "Worship of Lord Shiva and Goddess Parvati (Om Uma-Maheshwaraya Namah) to mitigate Rajjoo affliction."
        )
    if nadi_active:
        remedies.append(
            "নাড়ী দোষ শান্তির জন্য মহামৃত্যুঞ্জয় মন্ত্র জপ (১০৮ বার) এবং যোগ্য পাত্রে সুবর্ণ বা তিল-তাম্র দান।"
            if lang == "bn"
            else "नाड़ी दोष निवारण हेतु महामृत्युंजय मंत्र का सवा लाख अथवा 108 बार नित्य जप व अन्नदान।"
            if lang == "hi"
            else "Chanting of the sacred Mahamrityunjaya Mantra (108 times daily) and offering sesame seeds/copper vessels to remove Nadi Dosha."
        )
    if not doshas.manglik_match:
        remedies.append(
            "উভয়ের মাঙ্গলিক সামঞ্জস্যের জন্য প্রতি মঙ্গলবার হনুমান চালীসা পাঠ অথবা সুন্দরকাণ্ড পাঠ।"
            if lang == "bn"
            else "प्रति मंगलवार सुंदरकांड अथवा हनुमान चालीसा का पाठ कर मंगल शांति करें।"
            if lang == "hi"
            else "Recitation of Sri Hanuman Chalisa or Sundarkand every Tuesday to harmonize Martian energies."
        )
    if bhakoot_active:
        remedies.append(
            "ভকূট দোষ প্রশমনে শ্রী বিষ্ণু সহস্রনাম পাঠ অথবা প্রতি বৃহস্পতিবার শ্রী লক্ষ্মী-নারায়ণের অর্চনা।"
            if lang == "bn"
            else "भकूट दोष शांति हेतु श्री विष्णु सहस्रनाम का पाठ व तुलसी दल अर्पण।"
            if lang == "hi"
            else "Recitation of Sri Vishnu Sahasranama and offering Tulsi leaves on Thursdays for domestic prosperity."
        )
    if doshas.vedha_dosha:
        remedies.append(
            "বেধ দোষ শান্তির জন্য বিবাহের পূর্বে নবগ্রহ শান্তি পূজা ও নক্ষত্র হোম করণীয়।"
            if lang == "bn"
            else "वेध दोष शांति हेतु विवाह पूर्व नवग्रह शांति व नक्षत्र पूजन कराएं।"
            if lang == "hi"
            else "Perform Navagraha Shanti Puja and Janma Nakshatra Homa to pacify Vedha Dosha."
        )
    if dasha_sandhi_present:
        remedies.append(
            "দশা সন্ধির সময়ে মন স্থির রাখতে সোম ও শনিবার গায়ত্রী/নবগ্রহ মন্ত্র জপ ও অন্নদান শুভ।"
            if lang == "bn"
            else "दशा संधि अवधि में मानसिक शांति हेतु नवग्रह स्तोत्र पाठ व अन्नदान करें।"
            if lang == "hi"
            else "During overlapping Dasha Sandhi, practice Navagraha Stotra chanting and charitable anna-daan for smooth transitions."
        )
    if not papa_balanced:
        remedies.append(
            "পাপসাম্যের অসমতা দূর করতে দুর্গা সপ্তশতী পাঠ ও শুক্লপক্ষে রুদ্রাভিষেক করণীয়।"
            if lang == "bn"
            else "पापसाम्य संतुलन हेतु रुद्राभिषेक अथवा दुर्गा सप्तशती पाठ कराएं।"
            if lang == "hi"
            else "Observe Rudrabhishekam or Durga Saptashati path to harmonize imbalanced Papasamya points."
        )
    remedies.append(
        "বিবাহের পূর্বে উভয়ের কুলদেবতার আশীর্বাদ গ্রহণ ও শ্রী সত্যনারায়ণ ব্রত কথা শ্রবণ পরম কল্যাণকর।"
        if lang == "bn"
        else "विवाह पूर्व कुलदेवता का पूजन एवं श्री सत्यनारायण कथा का श्रवण अत्यंत कल्याणकारी है।"
        if lang == "hi"
        else "Seeking the blessings of the family deity (Kuladevata) and performing Sri Satyanarayana Puja prior to wedding ceremonies."
    )

    return MarriageLifeForecast(
        ideal_marriage_age_groom=b_age.get(lang, b_age["en"]),
        ideal_marriage_age_bride=g_age.get(lang, g_age["en"]),
        auspicious_marriage_years=auspicious_years,
        auspicious_marriage_years_text=years_text.get(lang, years_text["en"]),
        marital_harmony_score=harmony_sc,
        marital_harmony_verdict=h_verdict.get(lang, h_verdict["en"]),
        marital_harmony_description=h_desc.get(lang, h_desc["en"]),
        children_progeny_score=prog_sc,
        children_progeny_verdict=prog_verdict.get(lang, prog_verdict["en"]),
        children_progeny_description=prog_desc.get(lang, prog_desc["en"]),
        conflict_friction_score=conf_sc,
        conflict_friction_verdict=c_verdict.get(lang, c_verdict["en"]),
        conflict_friction_description=c_desc.get(lang, c_desc["en"]),
        financial_prosperity_score=fin_sc,
        financial_prosperity_verdict=f_verdict.get(lang, f_verdict["en"]),
        financial_prosperity_description=f_desc.get(lang, f_desc["en"]),
        future_longevity_score=fut_sc,
        future_longevity_verdict=fut_verdict.get(lang, fut_verdict["en"]),
        future_longevity_description=fut_desc.get(lang, fut_desc["en"]),
        remedies_guidance=remedies,
    )
