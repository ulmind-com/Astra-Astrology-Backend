"""45-Devta Vastu Purusha Mandala & Gramarambha (City/Town Vastu Compatibility).

Sources from the client's Resource Documents:
* 45 Energy Fields / Devtas & directional mapping:
  `vastu-a0df3a72402320df.txt` (pages 6-10).
* Gramarambha (Kakini, Muhurta Chintamani, Vastu Pradeepa):
  *Essentials of Vastu* (`vastu-606123a3cc7abcd8.txt`, pages 1-3).
"""

from __future__ import annotations

import re

from app.schemas.vastu import (
    DevtaInfo,
    GramarambhaMethodResult,
    GramarambhaResponse,
    VastuGoalChecklist,
    VastuPlotGuideItem,
    VastuTherapyItem,
)

T3 = tuple[str, str, str]  # (en, bn, hi)
_IDX = {"en": 0, "bn": 1, "hi": 2}


def _norm_lang(lang: str | None) -> str:
    val = (lang or "bn").lower().strip()
    return val if val in _IDX else "bn"


def _p(t: T3, lang: str) -> str:
    return t[_IDX[_norm_lang(lang)]]


_CODE = r"(?:NNE|ENE|ESE|SSE|SSW|WSW|WNW|NNW|NE|SE|SW|NW|N|E|S|W)"
_CODES = re.compile(rf"(?<![A-Za-z0-9]){_CODE}(?![A-Za-z0-9])")


def _zones_in_words(text: str, lang: str) -> str:
    """'ঈশানে (NE)' and 'SE নিচু হলে' with the directions named in the reader's own language."""
    if lang == "en":
        return text
    from app.services.astrology.vastu_audit import zone_name

    text = re.sub(r"\s*\((?:North|East|South|West)\)", "", text)
    text = re.sub(r"\b(North|East|South|West)\b", lambda m: zone_name(m.group()[0], lang), text)
    text = _CODES.sub(lambda m: zone_name(m.group(), lang), text)
    return re.sub(r"(\S+) \(\1\)", r"\1", text)


# ---------------------------------------------------------------------------
# 45 Devtas of Vastu Purusha Mandala (1 Center + 4 Inner + 8 Intermediate + 32 Outer)
# ---------------------------------------------------------------------------

# Each tuple: (id, layer, zone, pada_code, name_t3, role_t3, effect_t3)
DEVTA_ENTRIES: list[tuple[str, str, str, str, T3, T3, T3]] = [
    # 1. Center (Brahmasthan)
    (
        "brahma", "center", "Center", "Center",
        ("Brahma", "ব্রহ্মা", "ब्रह्मा"),
        ("The Supreme Creator & Space Manifestor", "পরম সৃষ্টিকর্তা ও প্রকাশ শক্তি", "परम सृष्टिकर्ता व प्रकटीकरण शक्ति"),
        ("Governs creative power, harmony and expansion of the entire home; keep light and open.",
         "সম্পূর্ণ বাড়ির সৃজনশীল শক্তি ও সমৃদ্ধি নিয়ন্ত্রণ করে; কেন্দ্র হালকা ও খোলা রাখুন।",
         "संपूर्ण घर की सृजनशील शक्ति व समृद्धि नियंत्रित करता है; केंद्र हल्का व खुला रखें।"),
    ),
    # 4. Inner Cardinal Devtas
    (
        "bhudhar", "inner", "N", "Center-North",
        ("Bhudhar", "ভূধর", "भूधर"),
        ("Power of Manifestation", "সংকল্প প্রকাশ ও বাস্তবায়ন শক্তি", "संकल्प सिद्धि व प्रकटीकरण शक्ति"),
        ("Turns desires and plans into concrete results and physical prosperity.",
         "চিন্তা ও পরিকল্পনাকে বাস্তব রূপ ও সমৃদ্ধিতে পরিণত করে।",
         "योजनाओं व इच्छाओं को ठोस परिणाम और समृद्धि में बदलता है।"),
    ),
    (
        "aryama", "inner", "E", "Center-East",
        ("Aryama", "অর্যমা", "अर्यमा"),
        ("The Connector & Socializer", "সংযোগকারী ও সামাজিক সম্পর্ক শক্তি", "जोड़ने वाली व सामाजिक शक्ति"),
        ("Brings influential friends, marriage proposals and professional networking.",
         "প্রভাবশালী বন্ধু, বিবাহ সংযোগ এবং পেশাদার নেটওয়ার্ক তৈরি করে।",
         "प्रभावशाली मित्र, विवाह संबंध और व्यावसायिक नेटवर्क बनाता है।"),
    ),
    (
        "vivaswan", "inner", "S", "Center-South",
        ("Vivaswan", "বিবস্বান", "विवस्वान"),
        ("Controller of Change & Authority", "পরিবর্তন নিয়ন্ত্রক ও কর্তৃত্ব", "परिवर्तन नियंत्रक व प्रतिष्ठा"),
        ("Grants fame, leadership authority and stability during transitions.",
         "খ্যাতি, নেতৃত্ব এবং পরিবর্তনের সময় স্থিরতা প্রদান করে।",
         "यश, नेतृत्व क्षमता और बदलाव के समय स्थिरता प्रदान करता है।"),
    ),
    (
        "mitra", "inner", "W", "Center-West",
        ("Mitra", "মিত্র", "मित्र"),
        ("The Motivator & Outcome Fulfiller", "প্রেরণাদাতা ও ফলদায়ক শক্তি", "प्रेरणादायक व फलदायी शक्ति"),
        ("Creates lasting partnerships and fruitful completion of actions.",
         "দীর্ঘস্থায়ী অংশীদারিত্ব ও কর্মের শুভ ফল নিশ্চিত করে।",
         "स्थायी साझेदारी और कार्यों की सफल पूर्ति सुनिश्चित करता है।"),
    ),
    # 8. Intermediate Devtas
    (
        "aapaha", "intermediate", "NNE", "N7-N8",
        ("Aapaha", "আপহ", "आपह"),
        ("The Healer", "আরোগ্য ও রোগপ্রতিরোধ শক্তি", "आरोग्य व चिकित्सा शक्ति"),
        ("Supports immunity, healing herbs and rapid recovery from illness.",
         "রোগ প্রতিরোধ ক্ষমতা ও দ্রুত আরোগ্য লাভের শক্তি দেয়।",
         "रोग प्रतिरोधक क्षमता और शीघ्र स्वास्थ्य लाभ प्रदान करता है।"),
    ),
    (
        "aapahavatsa", "intermediate", "NE", "N8-E1",
        ("Aapahavatsa", "আপহবৎস", "आपहवत्स"),
        ("The Carrier of Nourishment", "প্রাণশক্তি ও পুষ্টি বাহক", "प्राणशक्ति व पोषण वाहक"),
        ("Channels beneficial pranic energy, vitamins and mental clarity.",
         "শুভ প্রাণশক্তি, পুষ্টি ও মানসিক স্বচ্ছতা বহন করে।",
         "शुभ प्राणशक्ति, पोषण और मानसिक स्पष्टता प्रवाहित करता है।"),
    ),
    (
        "savita", "intermediate", "ESE", "E7",
        ("Savita", "সবিতা", "सविता"),
        ("The Igniter of Beginnings", "প্রারম্ভিক প্রেরণা ও উজ্জীবন", "प्रारंभिक ऊर्जा व प्रज्वलन"),
        ("Sparks new actions; imbalance here creates restlessness or churning.",
         "নতুন কাজের সূচনা করে; ভারসাম্যহীন হলে অস্থিরতা বাড়ায়।",
         "नए कार्यों की ऊर्जा जगाता है; असंतुलन से बेचैनी बढ़ सकती है।"),
    ),
    (
        "savitra", "intermediate", "SE", "E8-S1",
        ("Savitra", "সাবিত্র", "सावित्र"),
        ("The Pusher of Cash Flow", "ধনপ্রবাহ ও কর্মগতি চালক", "नकदी प्रवाह व कार्यगति चालक"),
        ("Maintains liquidity, cash flow and sustained drive for wealth.",
         "নগদ অর্থপ্রবাহ ও অর্থনৈতিক গতিশীলতা বজায় রাখে।",
         "नकदी प्रवाह और आर्थिक गतिशीलता बनाए रखता है।"),
    ),
    (
        "indra_inner", "intermediate", "SSE", "S2",
        ("Indra (Inner)", "ইন্দ্র (অভ্যন্তর)", "इंद्र (आंतरिक)"),
        ("The Protector & Expansion", "সুরক্ষা ও শক্তি সম্প্রসারণ", "रक्षा व शक्ति विस्तार"),
        ("Confers courage, vitality and confidence in competitive spheres.",
         "সাহস, তেজ ও আত্মবিশ্বাস প্রদান করে।",
         "साहस, तेज और आत्मविश्वास प्रदान करता है।"),
    ),
    (
        "jaya", "intermediate", "SSW", "S7-S8",
        ("Jaya", "জয়", "जय"),
        ("The Winning Tool & Disposal", "বিজয় ও বর্জ্য নিষ্কাশন শক্তি", "विजय व निस्तारण शक्ति"),
        ("Helps discard unhelpful habits and win against obstacles.",
         "অপ্রয়োজনীয় বাধা দূর করে সাফল্যের হাতিয়ার হিসেবে কাজ করে।",
         "बाधाओं और व्यर्थ वस्तुओं को हटाकर विजय दिलाता है।"),
    ),
    (
        "rudra", "intermediate", "WSW", "W1-W2",
        ("Rudra", "রুদ্র", "रुद्र"),
        ("The Channeliser of Skills", "দক্ষতা ও জ্ঞান সঞ্চালক", "कौशल व ज्ञान संचालक"),
        ("Channels focused effort, technical learning and skill mastery.",
         "একাগ্রতা, বিদ্যা ও কর্মদক্ষতা সঞ্চালন করে।",
         "एकाग्रता, विद्या और कार्य-कौशल को दिशा देता है।"),
    ),
    (
        "rajyakshama", "intermediate", "NNW", "N1-N2",
        ("Rajyakshama", "রাজযক্ষ্মা", "राज्यक्षमा"),
        ("The Holder of Balance", "শারীরিক ও আবেগীয় ধারক", "शारीरिक व भावनात्मक संतुलन"),
        ("Maintains equilibrium in attraction, emotional bonding and stamina.",
         "আকর্ষণ, মানসিক ভারসাম্য ও প্রাণশক্তি ধরে রাখে।",
         "आकर्षण, मानसिक संतुलन और ऊर्जा को थामे रखता है।"),
    ),
    # 32. Outer Ring Pada Devtas (starting NNE / Shikhi around clockwise)
    ("rog", "outer", "NNW", "N1", ("Roga", "রোগ", "रोग"), ("Weakener / Need for Support", "দুর্বলতা ও সহায়তার প্রয়োজন", "दुर्बलता व सहयोग की आवश्यकता"), ("Entrance here weakens immunity and invites rivalry.", "এখানে দরজা থাকলে দুর্বলতা ও শত্রুতা বাড়ে।", "यहाँ द्वार होने से रोग व शत्रुभय बढ़ता है।")),
    ("naga", "outer", "NW", "N2", ("Naga", "নাগ", "नाग"), ("Craving & Restlessness", "তৃষ্ণা ও অস্থিরতা", "लालसा व अस्थिरता"), ("Creates mental anxiety and strained kinship ties.", "আত্মীয়ের সাথে বিরোধ ও অস্থিরতা সৃষ্টি করে।", "मानसिक चिंता और संबंधों में तनाव लाता है।")),
    ("mukhya", "outer", "N", "N3", ("Mukhya", "মুখ্য", "मुख्य"), ("The Caretaker & Wealth Opener", "প্রতিপালক ও ধনপ্রবাহক", "पालनकर्ता व धनदायक"), ("Golden Door: unlocks business abundance and prosperity.", "স্বর্ণদ্বার: ব্যবসায়িক সমৃদ্ধি ও নতুন অর্থপ্রবাহ খুলে দেয়।", "स्वर्ण द्वार: व्यापारिक समृद्धि और धन प्रवाह खोलता है।")),
    ("bhallat", "outer", "N", "N4", ("Bhallat", "ভল্লাট", "भल्लाट"), ("The Power of Abundance", "অক্ষয় সঞ্চয় ও প্রাচুর্য", "अक्षय संचय व प्रचुरता"), ("Golden Door: grants large savings and ancestral assets.", "স্বর্ণদ্বার: বিপুল সঞ্চয় ও পৈতৃক সম্পত্তি লাভ করায়।", "स्वर्ण द्वार: भरपूर बचत व पैतृक संपत्ति देता है।")),
    ("soma", "outer", "N", "N5", ("Soma", "সোম", "सोम"), ("The Treasure & Spirituality", "কোষাগার ও আধ্যাত্মিকতা", "कोषागार व आध्यात्मिकता"), ("Centered at 0° North; spiritual calm when aligned properly.", "০° উত্তরে অবস্থান; সঠিকভাবে থাকলে মানসিক প্রশান্তি দেয়।", "0° उत्तर पर स्थित; संतुलित होने पर आध्यात्मिक शांति देता है।")),
    ("bhujag", "outer", "NNE", "N6", ("Bhujag", "ভুজঙ্গ", "भुजंग"), ("The Immunity Guard", "প্রতিরোধক শক্তি", "प्रतिरक्षा रक्षक"), ("Improves vitality but N6 entrance raises ego clashes.", "জীবনীশক্তি রক্ষা করে তবে N6 দরজায় অহংকার বাড়ে।", "प्रतिरक्षा संभालता है पर N6 द्वार से अहंकार बढ़ता है।")),
    ("aditi", "outer", "NNE", "N7", ("Aditi", "অদিতি", "अदिति"), ("The Peace Maker", "শান্তি ও নিরাপত্তাদাত্রী", "शांति प्रदाता"), ("Supports spiritual healing; avoid cluttered entrances.", "আধ্যাত্মিক আরোগ্য দেয়; অগোছালো দরজা পরিহার্য।", "आध्यात्मिक आरोग्य देता है; अव्यवस्थित द्वार से बचें।")),
    ("diti", "outer", "NE", "N8", ("Diti", "দিতি", "दिति"), ("The Visionary", "দূরদর্শী ও সংযম পরীক্ষক", "दूरदर्शी व संयम परीक्षक"), ("Deep meditation zone; door here elevates expenses.", "ধ্যানের জোন; তবে এখানে দরজা হলে ব্যয় বেড়ে যায়।", "ध्यान ज़ोन; पर यहाँ प्रवेश द्वार खर्च बढ़ाता है।")),
    ("shikhi", "outer", "NE", "E1", ("Shikhi", "শিখী", "शिखी"), ("The Yogi & Spark", "যোগী ও অগ্নিকণা", "योगी व तेज"), ("Inspires insight, but E1 doors risk fire/financial suddenness.", "অন্তর্দৃষ্টি দেয় তবে E1 দরজায় অগ্নি বা আর্থিক ঝুঁকি থাকে।", "अंतर्दृष्टि देता है पर E1 द्वार में अग्नि/धन हानि का जोखिम।")),
    ("parjanya", "outer", "ENE", "E2", ("Parjanya", "পর্জন্য", "पर्जन्य"), ("The Insights Granter", "বর্ষা ও অন্তর্দৃষ্টিদাতা", "वर्षा व अंतर्दृष्टि प्रदाता"), ("Encourages growth and learning; moderate as main entrance.", "জ্ঞান ও বংশবৃদ্ধিতে সহায়ক; প্রবেশদ্বার মধ্যম।", "ज्ञान व विकास में सहायक; मुख्य द्वार हेतु मध्यम।")),
    ("jayanta", "outer", "ENE", "E3", ("Jayanta", "জয়ন্ত", "जयंत"), ("The Success Maker", "বিজয় ও সাফল্যদাতা", "विजय व सफलता प्रदाता"), ("Golden Door: brings victory, royal honour and continuous gains.", "স্বর্ণদ্বার: বিজয়, সম্মান ও ধারাবাহিক সাফল্য আনে।", "स्वर्ण द्वार: विजय, सम्मान व निरंतर सफलता लाता है।")),
    ("mahendra", "outer", "E", "E4", ("Mahendra", "মহেন্দ্র / ইন্দ্র", "महेंद्र / इंद्र"), ("The Administrator", "প্রশাসনিক ক্ষমতা ও সংযোগ", "प्रशासनिक शक्ति व संपर्क"), ("Golden Door: attracts government favour and top leadership.", "স্বর্ণদ্বার: সরকারি সহায়তা ও উচ্চ নেতৃত্বের কৃপা আনে।", "स्वर्ण द्वार: सरकारी सहयोग और उच्च नेतृत्व की कृपा दिलाता है।")),
    ("surya", "outer", "E", "E5", ("Surya", "সূর্য", "सूर्य"), ("The Controller & Vitality", "নিয়ন্ত্রক ও প্রাণতেজ", "नियंत्रक व तेज"), ("Gives authority, though E5 doors can trigger short temper.", "ক্ষমতা ও তেজ দেয়; E5 দরজায় রাগ বৃদ্ধি পেতে পারে।", "अधिकार व तेज देता है; E5 द्वार से क्रोध बढ़ सकता है।")),
    ("satya", "outer", "ESE", "E6", ("Satya", "সত্য", "सत्य"), ("The Creator of Goodwill", "সুনাম ও বিশ্বাস স্থাপন", "सद्भाव व विश्वास निर्माता"), ("Honest reputation; E6 doorway creates unreliable promises.", "সুনাম দেয়; E6 দরজায় প্রতিশ্রুতি ভঙ্গের প্রবণতা দেখা দেয়।", "सद्भाव देता है; E6 द्वार से वादे पूरे न होने का भय।")),
    ("bhrisha", "outer", "ESE", "E7", ("Bhrisha", "ভৃশ", "भृश"), ("The Gravity & Action Force", "কর্মগতি ও মাধ্যাকর্ষণ শক্তি", "कार्यबल व गुरुत्व शक्ति"), ("Drives action; doorway causes anger outbursts.", "কাজে গতি দেয় তবে E7 দরজা ক্রোধোন্মাদনা বাড়ায়।", "कर्म गति देता है पर E7 द्वार क्रोध बढ़ाता है।")),
    ("antariksha", "outer", "SE", "E8", ("Antariksha", "অন্তরীক্ষ", "अंतरिक्ष"), ("The Inner Space", "অভ্যন্তরীণ শূন্যতা ও বিস্তার", "आंतरिक आकाश"), ("E8 doors increase vulnerability to theft or loss.", "E8 প্রবেশদ্বার চুরি বা প্রতারণার ঝুঁকি বাড়ায়।", "E8 द्वार से चोरी या धोखे का जोखिम रहता है।")),
    ("anil", "outer", "SE", "S1", ("Anila", "অনিল", "अनिल"), ("The Uplifter", "বায়ু ও উন্নতি শক্তি", "उत्थान शक्ति"), ("Supports energy, yet S1 door impacts business momentum.", "গতিশীল করে তবে S1 দরজা ব্যবসায় মন্দা আনতে পারে।", "ऊर्जा देता है पर S1 द्वार व्यापार में मंदी ला सकता है।")),
    ("pusha", "outer", "SSE", "S2", ("Pusha", "পূষা", "पूषा"), ("The Strengthener", "পোষণ ও শক্তি সঞ্চার", "शक्ति वर्धक"), ("S2 entrance leads toward subservience or career hurdles.", "S2 প্রবেশদ্বার কর্মক্ষেত্রে পরাধীনতা সৃষ্টি করে।", "S2 द्वार कार्यक्षेत्र में पराधीनता लाता है।")),
    ("vitatha", "outer", "SSE", "S3", ("Vitatha", "বিতথ", "वितथ"), ("The Entrepreneurial Drive", "উদ্যোগ ও অসাধারণ লাভ", "उद्यम व लाभ शक्ति"), ("Golden Door: delivers boldness and huge entrepreneurial profits.", "স্বর্ণদ্বার: নির্ভীকতা ও ব্যবসায়ে বিপুল লাভ প্রদান করে।", "स्वर्ण द्वार: निर्भीकता और व्यापार में भारी लाभ देता है।")),
    ("grihakshat", "outer", "S", "S4", ("Grihakshat", "গৃহক্ষত", "गृहक्षत"), ("The Definer & Family Uplift", "সন্তান ও গৃহের রক্ষাকর্তা", "संतान व गृह रक्षक"), ("Golden Door: blesses children's growth, joy and fame.", "স্বর্ণদ্বার: সন্তানদের উন্নতি ও পারিবারিক আনন্দ আনে।", "स्वर्ण द्वार: संतान उन्नति और पारिवारिक सुख देता है।")),
    ("yama", "outer", "S", "S5", ("Yama", "যম", "यम"), ("The Order & Discipline", "শৃঙ্খলা ও প্রান্তিক পরীক্ষা", "अनुशासन व व्यवस्था"), ("S5 main doors bring disputes, debts and serious stress.", "S5 প্রবেশদ্বার কলহ, দেনা ও গুরুতর সংকট ডেকে আনে।", "S5 प्रवेश द्वार विवाद, कर्ज़ व गंभीर संकट लाता है।")),
    ("gandharva", "outer", "SSW", "S6", ("Gandharva", "গন্ধর্ব", "गंधर्व"), ("The Preserver of Arts", "কলা সংরক্ষক ও আকর্ষণ", "कला संरक्षक"), ("Supports artistic skill; S6 main door harms reputation.", "শিল্পকলা সহায়ক; S6 দরজা মানহানি ঘটাতে পারে।", "कला पोषक; पर S6 द्वार से मानहानि की आशंका।")),
    ("bhringraj", "outer", "SSW", "S7", ("Bhringaraj", "ভৃঙ্গরাজ", "भृंगराज"), ("The Discriminator", "সদসৎ বিচার ও পরিশ্রম", "विवेक व परिश्रम"), ("Zone of release; S7 entrance wastes hard effort.", "বিসর্জনের জোন; S7 দরজায় পরিশ্রমের ফল নষ্ট হয়।", "विसर्जन क्षेत्र; S7 द्वार से मेहनत व्यर्थ जाती है।")),
    ("mriga", "outer", "SW", "S8", ("Mriga", "মৃগ", "मृग"), ("The Initiator of Curiosity", "অন্বেষণ ও উদ্যম শক্তি", "जिज्ञासा प्रवर्तक"), ("S8 doors drain family strength and children's health.", "S8 দরজা পারিবারিক শক্তি ও স্বাস্থ্যের অবক্ষয় ঘটায়।", "S8 द्वार परिवार की शक्ति व स्वास्थ्य घटाता है।")),
    ("pitra", "outer", "SW", "W1", ("Pitra", "পিতৃ", "पितृ"), ("The Ancestors & Roots", "পিতৃপুরুষ ও শিকড়", "पितृ व वंश मूल"), ("Honors ancestors; W1 entrance brings chronic strain.", "পিতৃপুরুষের স্থান; W1 দরজায় দীর্ঘস্থায়ী কষ্ট আসে।", "पितरों का स्थान; W1 द्वार से दीर्घकालिक संकट आता है।")),
    ("dauwarik", "outer", "WSW", "W2", ("Dauvarika", "দৌবারিক", "दौवारिक"), ("The Door Keeper", "দ্বাররক্ষক ও সতর্কতা", "द्वारपाल व सतर्कता"), ("Protects boundaries; W2 door fosters doubt between partners.", "সতর্কতা দেয়; W2 দরজায় দাম্পত্য সন্দেহ বাড়ে।", "रक्षा करता है पर W2 द्वार से आपसी संदेह बढ़ता है।")),
    ("sugreev", "outer", "WSW", "W3", ("Sugriva", "সুগ্রীব", "सुग्रीव"), ("The Receiver of Gains", "দ্রুত প্রাপ্তি ও মিত্রলাভ", "शीघ्र प्राप्ति व मित्रलाभ"), ("Golden Door: accelerates wealth expansion and loyal alliances.", "স্বর্ণদ্বার: দ্রুত সমৃদ্ধি ও বিশ্বস্ত মিত্রলাভ ঘটায়।", "स्वर्ण द्वार: तेज़ समृद्धि और विश्वसनीय मित्र दिलाता है।")),
    ("pushpdanta", "outer", "W", "W4", ("Pushpadanta", "পুষ্পদন্ত", "पुष्पदंत"), ("The Assistant & Wealth Holder", "ধনরক্ষক ও প্রভাবদাতা", "धन रक्षक व सहायक"), ("Golden Door: ensures steady fortune and success for daughters.", "স্বর্ণদ্বার: অটল ধনসম্পদ ও কন্যার সৌভাগ্য দান করে।", "स्वर्ण द्वार: स्थिर धन और पुत्री का सौभाग्य देता है।")),
    ("varun", "outer", "W", "W5", ("Varuna", "বরুণ", "वरुण"), ("The Observer & Justice", "সর্বদ্রষ্টা ও ন্যায়শক্তি", "पर्यवेक्षक व न्याय शक्ति"), ("Sharp observation; W5 doors create excessive perfectionism.", "তীক্ষ্ণ পর্যবেক্ষণ; W5 দরজায় অতৃপ্তি ও প্রত্যাশা বাড়ে।", "तीक्ष्ण दृष्टि; पर W5 द्वार से अतिरिक्त अपेक्षाएँ बढ़ती हैं।")),
    ("asur", "outer", "WNW", "W6", ("Asura", "অসুর", "असुर"), ("The Illusionist & Detox", "মায়া ও বর্জ্য পরিশোধন", "माया व शुद्धिकरण"), ("W6 doors breed anxiety, confusion and false promises.", "W6 দরজা বিভ্রান্তি, হতাশা ও মিথ্যা আশা বাড়ায়।", "W6 द्वार भ्रम, चिंता व झूठे वादे बढ़ाता है।")),
    ("shosha", "outer", "WNW", "W7", ("Shosha", "শোষ", "शोष"), ("The Dryer of Negativity", "নেতিবাচকতা শোষক", "नकारात्मकता शोषक"), ("Eliminates emotional toxins; W7 doors dry out finances.", "মানসিক বিষ দূর করে; W7 দরজা আয় শুষ্ক করে।", "मानसिक तनाव सोखता है; W7 द्वार आय सुखाता है।")),
    ("papyakshma", "outer", "NW", "W8", ("Papyakshma", "পাপযক্ষ্মা", "पापयक्ष्मा"), ("The Compulsion Tester", "আসক্তি ও মনোবল পরীক্ষক", "व्यसन व मनोबल परीक्षक"), ("W8 doors incline toward addictions and loss of wealth.", "W8 প্রবেশদ্বার আসক্তি ও অর্থক্ষয় আনতে পারে।", "W8 द्वार व्यसन और धन हानि की ओर ले जाता है।")),
]


def get_devtas_mandala(language: str = "bn") -> list[DevtaInfo]:
    """Return all 45 Devtas of the Vastu Purusha Mandala localized cleanly."""
    lang = _norm_lang(language)
    return [
        DevtaInfo(
            devta_id=did,
            layer=layer,  # type: ignore[arg-type]
            zone=zone,
            pada_code=pada,
            name=_p(name_t3, lang),
            role=_p(role_t3, lang),
            effect=_p(eff_t3, lang),
        )
        for did, layer, zone, pada, name_t3, role_t3, eff_t3 in DEVTA_ENTRIES
    ]


# ---------------------------------------------------------------------------
# Gramarambha (Essentials of Vastu, vastu-606123a3cc7abcd8, pages 1-3)
# Sanskrit 8-Varga phonetic table:
# 1 Avarga (vowels -> Sun), 2 Kavarga (k,kh,g,gh -> Moon),
# 3 Chavarga (c,ch,j,jh -> Mars), 4 Tavarga (t/d retroflex -> Venus),
# 5 Thavarga (th/dh dental -> Mercury), 6 Pavarga (p,ph,b,bh,m -> Jupiter),
# 7 Yavarga (y,r,l,v,w -> Saturn), 8 Savarga (s,sh,h -> Rahu/Ketu neutral).
# ---------------------------------------------------------------------------

_VARGA_META: dict[int, tuple[T3, str]] = {
    1: (("Avarga (Vowels)", "অ-বর্গ (স্বরবর্ণ)", "अ-वर्ग (स्वर)"), "Sun"),
    2: (("Kavarga (K / G / C-hard)", "ক-বর্গ (ক, খ, গ, ঘ)", "क-वर्ग (क, ख, ग, घ)"), "Moon"),
    3: (("Chavarga (Ch / J)", "চ-বর্গ (চ, ছ, জ, ঝ)", "च-वर्ग (च, छ, ज, झ)"), "Mars"),
    4: (("Tavarga (T / D hard)", "ট-বর্গ (ট, ঠ, ড, ঢ)", "ट-वर्ग (ट, ठ, ड, ढ)"), "Venus"),
    5: (("Thavarga (Th / Dh / N)", "ত-বর্গ (ত, থ, দ, ধ, ন)", "त-वर्ग (त, थ, द, ध, न)"), "Mercury"),
    6: (("Pavarga (P / B / M)", "প-বর্গ (প, ফ, ব, ভ, ম)", "प-वर्ग (प, फ, ब, भ, म)"), "Jupiter"),
    7: (("Yavarga (Y / R / L / V / W)", "য-বর্গ (য, র, ল, ব)", "य-वर्ग (य, र, ल, व)"), "Saturn"),
    8: (("Savarga (S / Sh / H)", "শ-বর্গ (শ, ষ, স, হ)", "श-वर्ग (श, ष, स, ह)"), "Neutral"),
}

_FRIENDSHIP: dict[str, tuple[set[str], set[str]]] = {
    "Sun": ({"Moon", "Mars", "Jupiter"}, {"Venus", "Saturn"}),
    "Moon": ({"Sun", "Mercury"}, set()),
    "Mars": ({"Sun", "Moon", "Jupiter"}, {"Mercury"}),
    "Mercury": ({"Sun", "Venus"}, {"Moon"}),
    "Jupiter": ({"Sun", "Moon", "Mars"}, {"Mercury", "Venus"}),
    "Venus": ({"Mercury", "Saturn"}, {"Sun", "Moon"}),
    "Saturn": ({"Mercury", "Venus"}, {"Sun", "Moon", "Mars"}),
    "Neutral": (set(), set()),
}

_LORD_LABEL: dict[str, T3] = {
    "Sun": ("Sun", "রবি", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "बृहस्पति"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Neutral": ("Rahu/Mixed", "মিশ্র / রাহু", "मिश्र / राहु"),
}


def _detect_varga(text: str) -> tuple[int, str]:
    """Detect Sanskrit 8-Varga number (1..8) and starting syllable label from EN/BN/HI."""
    s = (text or "").strip()
    if not s:
        return 1, "-"
    ch = s[0]
    low = s.lower()

    # Bengali Unicode ranges
    if ch in "অআইঈউঊঋএঐওঔ":
        return 1, s[:2]
    if ch in "কখগঘঙ":
        return 2, s[:2]
    if ch in "চছজঝঞ":
        return 3, s[:2]
    if ch in "টঠডঢণড়ঢ়":
        return 4, s[:2]
    if ch in "তথদধন":
        return 5, s[:2]
    if ch in "পফবভম":
        return 6, s[:2]
    if ch in "যরলবয়":
        return 7, s[:2]
    if ch in "শষসহ":
        return 8, s[:2]

    # Devanagari Unicode ranges
    if ch in "अआइईउऊऋएऐओऔअं":
        return 1, s[:2]
    if ch in "कखगघङ":
        return 2, s[:2]
    if ch in "चछजझञ":
        return 3, s[:2]
    if ch in "टठडढण":
        return 4, s[:2]
    if ch in "तथदधन":
        return 5, s[:2]
    if ch in "पफबभम":
        return 6, s[:2]
    if ch in "यरलव":
        return 7, s[:2]
    if ch in "शषसह":
        return 8, s[:2]

    # Latin digraphs first
    if low.startswith(("ch", "jh")):
        return 3, s[:2]
    if low.startswith(("kh", "gh")):
        return 2, s[:2]
    if low.startswith(("th", "dh")):
        return 5, s[:2]
    if low.startswith(("ph", "bh")):
        return 6, s[:2]
    if low.startswith("sh"):
        return 8, s[:2]

    c0 = low[0]
    if c0 in "aeiou":
        return 1, c0.upper()
    if c0 in "kgcq":
        return 2, c0.upper()
    if c0 in "jz":
        return 3, c0.upper()
    if c0 in "tdn":
        return 5, c0.upper()
    if c0 in "pbfm":
        return 6, c0.upper()
    if c0 in "yrlvw":
        return 7, c0.upper()
    if c0 in "sh":
        return 8, c0.upper()
    return 1, c0.upper()


def calculate_gramarambha(
    person_name: str,
    city_name: str,
    language: str = "bn",
) -> GramarambhaResponse:
    """Compute city/town residence compatibility per *Essentials of Vastu* (Gramarambha)."""
    lang = _norm_lang(language)
    pv, p_syl = _detect_varga(person_name)
    cv, c_syl = _detect_varga(city_name)

    p_meta = _VARGA_META[pv]
    c_meta = _VARGA_META[cv]

    # Method 1: Muhurta Chintamani Concatenation (Varga concat mod 8)
    cat_p_c = int(f"{pv}{cv}")
    cat_c_p = int(f"{cv}{pv}")
    d1 = cat_p_c % 8 or 8
    r1 = cat_c_p % 8 or 8
    m1_res = "favorable" if d1 > r1 else ("neutral" if d1 == r1 else "unfavorable")

    # Method 2: Nama Kakini vs Grama Kakini (2*P + C mod 8 vs 2*C + P mod 8)
    d2 = (2 * pv + cv) % 8 or 8
    r2 = (2 * cv + pv) % 8 or 8
    m2_res = "favorable" if d2 > r2 else ("neutral" if d2 == r2 else "unfavorable")

    # Method 3: Vastu Pradeepa (Varga Planetary Lord Friendship)
    p_lord = p_meta[1]
    c_lord = c_meta[1]
    friends, enemies = _FRIENDSHIP.get(p_lord, (set(), set()))
    if p_lord == c_lord or (c_lord in friends):
        m3_res = "favorable"
    elif c_lord in enemies:
        m3_res = "unfavorable"
    else:
        m3_res = "neutral"

    methods = [
        GramarambhaMethodResult(
            method_name=_p(("Muhurta Chintamani (Concatenation)", "মুহূর্ত চিন্তামণি (সংযোজন সূত্র)", "मुहूर्त चिंतामणि (संयोजन सूत्र)"), lang),
            dhana=d1,
            rina=r1,
            result=m1_res,  # type: ignore[arg-type]
            note=_p((
                f"Dhana {d1} vs Rina {r1} — {'income exceeds debt' if m1_res == 'favorable' else 'equal balance' if m1_res == 'neutral' else 'debt pressure possible'}",
                f"ধন {d1} বনাম ঋণ {r1} — {'ধন অধিক (শুভ)' if m1_res == 'favorable' else 'সমান (মধ্যম)' if m1_res == 'neutral' else 'ঋণ অধিক (প্রতিকূল)'}",
                f"धन {d1} बनाम ऋण {r1} — {'धन अधिक (शुभ)' if m1_res == 'favorable' else 'समान (मध्यम)' if m1_res == 'neutral' else 'ऋण अधिक (प्रतिकूल)'}",
            ), lang),
        ),
        GramarambhaMethodResult(
            method_name=_p(("Nama-Grama Kakini (Muhurta Chintamani)", "নাম-গ্রাম কাকিনী সূত্র", "नाम-ग्राम काकिनी सूत्र"), lang),
            dhana=d2,
            rina=r2,
            result=m2_res,  # type: ignore[arg-type]
            note=_p((
                f"Nama-Kakini {d2} vs Grama-Kakini {r2} — {'city nourishes growth' if m2_res == 'favorable' else 'balanced exchange' if m2_res == 'neutral' else 'heavy struggle needed'}",
                f"নাম-কাকিনী {d2} বনাম গ্রাম-কাকিনী {r2} — {'শহরটি বসবাস ও উন্নতির অনুকূল' if m2_res == 'favorable' else 'মধ্যম ফলদায়ক' if m2_res == 'neutral' else 'শহরে স্থায়ী হতে বাড়তি পরিশ্রম লাগবে'}",
                f"नाम-काकिनी {d2} बनाम ग्राम-काकिनी {r2} — {'शहर उन्नति के लिए अनुकूल है' if m2_res == 'favorable' else 'मध्यम फलदायी' if m2_res == 'neutral' else 'अतिरिक्त परिश्रम आवश्यक'}",
            ), lang),
        ),
        GramarambhaMethodResult(
            method_name=_p(("Vastu Pradeepa (Planetary Lordship)", "বাস্তু প্রদীপ (বর্গ অধিপতি মৈত্রী)", "वास्तु प्रदीप (वर्ग स्वामी मैत्री)"), lang),
            dhana=pv,
            rina=cv,
            result=m3_res,  # type: ignore[arg-type]
            note=_p((
                f"{_p(_LORD_LABEL[p_lord], 'en')} & {_p(_LORD_LABEL[c_lord], 'en')} are {'friendly' if m3_res == 'favorable' else 'neutral' if m3_res == 'neutral' else 'inimical'}",
                f"{_p(_LORD_LABEL[p_lord], 'bn')} ও {_p(_LORD_LABEL[c_lord], 'bn')} পরস্পর {'মিত্র (শুভ)' if m3_res == 'favorable' else 'সম (মধ্যম)' if m3_res == 'neutral' else 'শত্রু (অশুভ)'}",
                f"{_p(_LORD_LABEL[p_lord], 'hi')} और {_p(_LORD_LABEL[c_lord], 'hi')} परस्पर {'मित्र (शुभ)' if m3_res == 'favorable' else 'सम (मध्यम)' if m3_res == 'neutral' else 'शत्रु (अशुभ)'}",
            ), lang),
        ),
    ]

    fav_cnt = sum(1 for m in methods if m.result == "favorable")
    unfav_cnt = sum(1 for m in methods if m.result == "unfavorable")
    if fav_cnt >= 2:
        overall = "favorable"
        verdict = _p((
            f"{city_name.strip()} strongly favors {person_name.strip()} ({fav_cnt}/3 classical tests favorable) for residence, prosperity and mental peace.",
            f"{city_name.strip()} শহরটি {person_name.strip()}-এর বসবাস, ব্যবসা ও পারিবারিক শান্তির জন্য অত্যন্ত অনুকূল ({fav_cnt}/৩টি শাস্ত্রীয় পরীক্ষা শুভ)।",
            f"{city_name.strip()} शहर {person_name.strip()} के निवास, व्यवसाय और सुख-शांति के लिए अत्यंत अनुकूल है ({fav_cnt}/3 शास्त्रीय परीक्षण शुभ)।",
        ), lang)
    elif unfav_cnt >= 2:
        overall = "unfavorable"
        verdict = _p((
            f"{city_name.strip()} shows resistance for {person_name.strip()} ({unfav_cnt}/3 tests unfavorable); balance North-East and select an auspicious house plot.",
            f"{city_name.strip()} শহরটি {person_name.strip()}-এর জন্য কিছুটা প্রতিকূল ({unfav_cnt}/৩টি পরীক্ষা অশুভ); বাড়ির ঈশান কোণ ও আয়াদি মাপ শুভ রাখা জরুরি।",
            f"{city_name.strip()} शहर {person_name.strip()} के लिए कुछ प्रतिकूल है ({unfav_cnt}/3 परीक्षण अशुभ); घर का ईशान कोण व आयादि माप शुभ रखें।",
        ), lang)
    else:
        overall = "neutral"
        verdict = _p((
            f"{city_name.strip()} gives mixed/balanced results for {person_name.strip()}; house Ayadi and entrance pada will be the deciding factor.",
            f"{city_name.strip()} শহরটি {person_name.strip()}-এর জন্য মধ্যম বা মিশ্র ফলদায়ক; বাড়ির প্রবেশদ্বার ও আয়াদি পরিমাপ ঠিক রাখলে ভালো ফল মিলবে।",
            f"{city_name.strip()} शहर {person_name.strip()} के लिए मध्यम फलदायी है; घर का प्रवेश द्वार और आयादि माप शुभ रखने से उत्तम परिणाम मिलेंगे।",
        ), lang)

    return GramarambhaResponse(
        person_name=person_name.strip(),
        city_name=city_name.strip(),
        person_varga=_p(p_meta[0], lang),
        person_lord=_p(_LORD_LABEL[p_lord], lang),
        city_varga=_p(c_meta[0], lang),
        city_lord=_p(_LORD_LABEL[c_lord], lang),
        overall_result=overall,  # type: ignore[arg-type]
        overall_verdict=verdict,
        methods=methods,
        language=lang,
    )


# ---------------------------------------------------------------------------
# 15 Deepak Rajput Vastu Therapies + 3 Nadis (vastu-8d3ab98adef23b71.txt Ch.1-9)
# ---------------------------------------------------------------------------

_THERAPIES_DATA: list[tuple[str, int, T3, str, T3, T3, T3]] = [
    ("dhatu_helix", 1, ("Dhatu / Metal Helix Therapy", "ধাতু ও হেলিক্স থেরাপি", "धातु एवं हेलिक्स थेरेपी"), "Dhatu Adhyaya",
     ("Zone elemental balancing & floor blocking", "জোন তত্ত্ব ব্যালেন্স ও মেঝের খাঁজ লক", "ज़ोन तत्व संतुलन व फ़्लोर ब्लॉकिंग"),
     ("SE: Copper triangle helix; East: Copper square; SW/S: Lead square pyramid; West: Lead/Para; NW: Brass; N: Bronze/Zinc; NE: Silver; Center: Gold.",
      "SE: তামার ত্রিকোণ হেলিক্স; East: কপার স্কোয়ার; SW/S: সিসার বর্গাকার পিরামিড; W: লেড/পারদ; NW: পিতল; N: ব্রোঞ্জ/দস্তা; NE: রূপা; কেন্দ্র: সোনা।",
      "SE: तांबे का त्रिकोण हेलिक्स; पूर्व: तांबा वर्ग; SW/S: सीसा पिरामिड; पश्चिम: सीसा/पारा; NW: पीतल; उत्तर: कांसा/जस्ता; NE: चाँदी; केंद्र: सोना।"),
     ("Match metal strictly to the zone element; avoid steel inside South-East.", "জোনের তত্ত্ব না মিলিয়ে ধাতু বসাবেন না; দক্ষিণ-পূর্বে স্টিল দেবেন না।", "ज़ोन तत्व के बिना धातु न लगाएँ; दक्षिण-पूर्व में स्टील से बचें।")),
    ("ratnadeep", 2, ("Ratnadeep Sthapana (9 Gems Grid)", "রত্নদীপ স্থাপনা (নবরত্ন গ্রিড)", "रत्नदीप स्थापना (नवरत्न ग्रिड)"), "KetuAdhyaya",
     ("Aura protection & planetary grounding (Mayamatam)", "বাস্তুর আউরা সুরক্ষা ও গ্রহশক্তি স্থাপন", "भवन आभामंडल सुरक्षा व ग्रह ऊर्जा"),
     ("Place consecrated stones by grid: 1-Ruby (Center), 2-Red Coral (E), 3-Yellow Sapphire (SE), 4-Cat's Eye (S), 5-Diamond (SW), 6-Blue Sapphire (W), 7-Blue Sapphire (NW), 8-Emerald (N), 9-Pearl (NE).",
      "গৃহের কেন্দ্র ও ৮ দিকে: ১-মাণিক্য (কেন্দ্র), ২-প্রবাল (পূর্ব), ৩-পোখরাজ (SE), ৪-লহসুনিয়া (দক্ষিণ), ৫-হীরা (SW), ৬-নীলা (পশ্চিম), ৭-নীলা (NW), ৮-পান্না (উত্তর), ৯-মুক্তা (ঈশান)।",
      "दिशावार रत्न स्थापना: 1-माणिक्य (केंद्र), 2-मूंगा (पूर्व), 3-पुखराज (SE), 4-लहसुनिया (दक्षिण), 5-हीरा (SW), 6-नीलम (पश्चिम), 7-नीलम (NW), 8-पन्ना (उत्तर), 9-मोती (ईशान)।"),
     ("Must follow KetuAdhyaya 1-9 order without cracked stones.", "ভাঙা বা ফাটা রত্ন কখনোই ব্যবহার করবেন না।", "खंडित या टूटे हुए रत्न का उपयोग न करें।")),
    ("mirror", 3, ("Mirror Therapy (Water Resonance)", "আয়না থেরাপি (জলতত্ত্ব)", "दर्पण थेरेपी (जल तत्व)"), "Darpan Chikitsa",
     ("Multiplying space, light & North/East inflow", "স্থান সম্প্রসারণ ও উত্তর-পূর্ব অর্থপ্রবাহ", "स्थान विस्तार व उत्तर-पूर्व प्रवाह"),
     ("Place mirrors on North or East walls to symbolically activate Water and morning Prana.", "উত্তর বা পূর্ব দেওয়ালে আয়না রাখুন; এটি জলের প্রতীক হয়ে সুযোগ ও অর্থপ্রবাহ বাড়ায়।", "उत्तर या पूर्वी दीवार पर दर्पण लगाएँ; यह जल तत्व को सक्रिय कर अवसर बढ़ाता है।"),
     ("Never face the bed or place a large mirror in South/South-East/South-West.", "শোবার খাটের মুখোমুখি বা দক্ষিণ/SW/SE দেওয়ালে বড় আয়না রাখবেন না।", "बिस्तर के सामने या दक्षिण/SW/SE में बड़ा दर्पण न लगाएँ।")),
    ("agni_lamp", 4, ("Agni Lamp Therapy (Ghee / Til / Mustard / Camphor)", "অগ্নি ও কর্পূর প্রদীপ থেরাপি", "अग्नि व कपूर दीपक थेरेपी"), "Deepak Vidhi",
     ("Purifying Pranik aura & negative vibrations", "প্রাণিক আউরা শুদ্ধিকরণ ও দোষনাশ", "प्राणिक आभा शुद्धि व नकारात्मकता नाश"),
     ("Light cow-ghee lamp in morning, sesame/til oil lamp in evening, and burn camphor at evening near the center/NE.", "সকালে গাওয়া ঘিয়ের প্রদীপ, সন্ধ্যায় তিল তেলের প্রদীপ এবং সন্ধ্যাবেলা কেন্দ্রে কর্পূর জ্বালান।", "सुबह गाय के घी का दीपक, शाम को तिल तेल का दीपक और केंद्र में कपूर जलाएँ।"),
     ("Avoid synthetic scented paraffin candles near puja space.", "কৃত্রিম রাসায়নিক মোমবাতির বদলে খাঁটি ঘি বা কর্পূর ব্যবহার করুন।", "रासायनिक मोमबत्ती की बजाय शुद्ध घी व कपूर उपयोग करें।")),
    ("horseshoe", 5, ("Black Horseshoe Therapy (Saturn Shield)", "কালো ঘোড়ার নাল থেরাপি", "काले घोड़े की नाल थेरेपी"), "Shani Kavach",
     ("West gains & malefic entrance deflection", "পশ্চিম/প্রবেশদ্বার দোষ ও নজরদোষ নিরাময়", "पश्चिम लाभ व मुख्य द्वार रक्षा"),
     ("Mount a naturally used iron U-shaped black horseshoe outside West/NW or defective main entrance.", "ব্যবহৃত কালো লোহার ঘোড়ার নাল U-আকারে মূল দরজার ওপরে বা পশ্চিমে স্থাপন করুন।", "प्रयुक्त काले लोहे की घोड़े की नाल U-आकार में मुख्य द्वार या पश्चिम में लगाएँ।"),
     ("Do not hang on auspicious NE/East temples.", "পবিত্র ঈশান পূজার স্থানে বা উত্তর-পূর্বে টাঙাবেন না।", "ईशान पूजा कक्ष में न लगाएँ।")),
    ("vanaspati", 6, ("Plant / Vanaspati Therapy (Air & Wood)", "উদ্ভিদ ও বনস্পতি থেরাপি", "वनस्पति (पौधा) थेरेपी"), "Vriksha Ayurveda",
     ("Reviving Air/Wood in East, North & ENE", "পূর্ব, উত্তর ও ENE জোনে প্রাণবায়ু সঞ্চার", "पूर्व, उत्तर व ENE में प्राणवायु"),
     ("Keep Tulsi, Neem, Money Plant (in blue bottle in North), bamboo or jasmine indoors.", "তুলসী (NNE/NE), মানিপ্ল্যান্ট (উত্তর নীল বোতল), বাঁশ বা তাজা ফুল ENE-তে রাখুন।", "तुलसी (NNE/NE), मनी प्लांट (उत्तर नीली बोतल) व ताज़े फूल ENE में रखें।"),
     ("Strictly remove cactus, bonsai and thorny/milky plants.", "ক্যাকটাস, বনসাই বা কাঁটাযুক্ত ও দুধেল গাছ বাড়ি থেকে সরিয়ে দিন।", "कैक्टस, बोनसाई व काँटेदार/दूध वाले पौधे घर से हटाएँ।")),
    ("declutter", 7, ("De-Cluttering (6-Month Space Detox Rule)", "ডিক্লাটারিং ও ৬ মাসের অব্যবহৃত বস্তু ত্যাগ", "स्पेस डिटॉक्स (6 माह नियम)"), "Akasha Shuddhi",
     ("Releasing stagnant Saturn/Rahu blocks", "আকাশতত্ত্ব ও অচল শক্তি মুক্ত করা", "आकाश तत्व व अवरोध मुक्ति"),
     ("Clear broken clocks, torn shoes, jammed locks and unused items untouched for 6 months (especially in SW, SSW, NW).", "গত ৬ মাসে ব্যবহার না হওয়া বস্তু, অচল ঘড়ি ও ভাঙা জিনিস (বিশেষত SSW/NW থেকে) সরিয়ে দিন।", "6 माह से अप्रयुक्त सामान, बंद घड़ियाँ व टूटी वस्तुएँ घर से बाहर करें।"),
     ("Broken electronics in NW/SE block cash & support.", "বন্ধ ঘড়ি ও ভাঙা ইলেকট্রনিক্স দীর্ঘস্থায়ী বাধা সৃষ্টি করে।", "खराब इलेक्ट्रॉनिक्स व बंद घड़ियाँ प्रगति रोकती हैं।")),
    ("crystal", 8, ("Crystal & Quartz Therapy", "ক্রিস্টাল ও স্ফটিক থেরাপি", "क्रिस्टल व स्फटिक थेरेपी"), "Sphatik Shakti",
     ("Amplifying NE clarity & SW relationship calm", "ঈশানে স্বচ্ছতা ও নৈঋতে সম্পর্কের মাধুর্য", "ईशान स्पष्टता व नैऋत्य मधुरता"),
     ("Use natural rock crystal in NE, rose quartz pair in SW/bedroom, and yellow citrine bowl in SE.", "ঈশানে স্বচ্ছ স্ফটিক শ্রীযন্ত্র, বেডরুমে/SW-তে রোজ কোয়ার্টজ এবং SE-তে হলুদ সাইট্রিন রাখুন।", "ईशान में स्फटिक श्रीयंत्र, शयनकक्ष/SW में रोज़ क्वार्ट्ज़ और SE में सिट्रिन रखें।"),
     ("Clean crystals monthly in rock salt water and sunlight.", "মাসে একবার সৈন্ধব লবণ জলে ক্রিস্টাল শোধন করুন।", "माह में एक बार सेंधा नमक जल से क्रिस्टल शुद्ध करें।")),
    ("rudraksha", 9, ("Rudraksha & Brass Surya Yantra", "রুদ্রাক্ষ ও সূর্য যন্ত্র থেরাপি", "रुद्राक्ष व सूर्य यंत्र थेरेपी"), "Mantra Yantra",
     ("Solar Prana & meditation uplift", "সূর্যপ্রাণ ও ধ্যানশক্তি জাগরণ", "सूर्य प्राण व ध्यान शक्ति"),
     ("Install a 12-inch Brass Sun at eye level on the East wall and energized Rudraksha/Sri Yantra in NE.", "পূর্ব দেওয়ালে পিতলের সূর্য ও ঈশানে প্রাণপ্রতিষ্ঠিত শ্রীযন্ত্র/রুদ্রাক্ষ রাখুন।", "पूर्वी दीवार पर पीतल का सूर्य व ईशान में श्री यंत्र/रुद्राक्ष रखें।"),
     ("Keep East wall free of dark black/blue frames.", "সূর্যের দেওয়ালে কালো বা নীল রঙের ভারী ফ্রেম লাগাবেন না।", "सूर्य की दीवार पर काले/नीले भारी फ्रेम न लगाएँ।")),
    ("element_cycle", 10, ("5-Element Creative & Control Cycle", "পঞ্চতত্ত্ব সৃষ্টি ও নিয়ন্ত্রণ চক্র", "पंचतत्व सृजन व नियंत्रण चक्र"), "Pancha Mahabhuta",
     ("Neutralizing anti-element clashes without demolition", "ভাঙচুর ছাড়া বিপরীত তত্ত্বের সংঘাত প্রশমন", "बिना तोड़फोड़ विपरीत तत्व संतुलन"),
     ("Bridge clashing zones using constructive cycle: Water -> Wood/Air -> Fire -> Earth -> Space -> Water (e.g. green stone under SE/E gas clash).", "যেমন: উত্তরে (জল) আগুনে সবুজ (কাঠ), দক্ষিণে জলের দোষে লাল বা তামার মাধ্যমে ভারসাম্য।", "जैसे उत्तर (जल) में चूल्हे के नीचे हरा पत्थर व अग्नि में जल दोष हेतु तांबा/हरा रंग।"),
     ("Never apply direct enemy colour tapes blindly.", "জোন না মেপে যেকোনো রঙের টেপ লাগাবেন না।", "ज़ोन जाँचे बिना कोई भी कलर टेप न लगाएँ।")),
    ("picture_symbol", 11, ("Picture & Archetype Symbol Therapy", "ছবি ও প্রতীকী মূর্তি থেরাপি", "चित्र व प्रतीक मूर्ति थेरेपी"), "Chitra Shakti",
     ("Subconscious goal programming", "অবচেতন মন ও পরিবেশ প্রোগ্রামিং", "अवचेतन ऊर्जा प्रोग्रामिंग"),
     ("12 Red Horses (S), 12 White Horses (NW), Nandi Bull (SW), Brass Lion (NE/NNE), Deer (W), Red Elephant (N/S), Village Painting (WSW).", "১২ লাল ঘোড়া (S), ১২ সাদা ঘোড়া (NW), নন্দী (SW), ব্রাস সিংহ (NE), হরিণ (W), লাল হাতি (N/S), গ্রামের ছবি (WSW)।", "12 लाल घोड़े (S), 12 सफ़ेद घोड़े (NW), नंदी (SW), पीतल सिंह (NE), हिरण (W), लाल हाथी (N/S)।"),
     ("Avoid war, crying, sinking ship or lonely desert artwork.", "যুদ্ধ, কান্না, ডুবন্ত জাহাজ বা হিংস্র দৃশ্যের ছবি রাখবেন না।", "युद्ध, डूबते जहाज या उदास चित्र कभी न लगाएँ।")),
    ("color_bulb", 12, ("15W Colour Bulb & Tape Therapy", "রঙের টেপ ও ১৫ ওয়াট বাল্ব থেরাপি", "रंग पट्टी व 15W बल्ब थेरेपी"), "Varna Chikitsa",
     ("Continuous subtle energy correction", "নিরবচ্ছিন্ন আলোক ও বর্ণতরঙ্গ চিকিৎসা", "निरंतर प्रकाश व रंग चिकित्सा"),
     ("Keep a 15W zero-power red bulb lit 24x7 in SE for blocked cash; use zone self/enhancing colours on entrance carpets & walls.", "আটকে থাকা টাকা উদ্ধার ও ক্যাশ ফ্লোতে SE-তে ২৪ ঘণ্টা ১৫ ওয়াট লাল জিরো বাল্ব জ্বালান।", "रुके धन व नकदी प्रवाह के लिए SE में 24 घंटे 15W लाल बल्ब जलाएँ।"),
     ("Avoid blue bulbs in SE and red bulbs in N/NE/WNW.", "SE-তে নীল ও N/NE/WNW জোনে লাল আলো ব্যবহার করবেন না।", "SE में नीला और N/NE/WNW में लाल बल्ब न लगाएँ।")),
    ("salt_camphor", 13, ("Sea-Salt & Sound Resonance Therapy", "সামুদ্রিক লবণ ও ঘণ্টা-শঙ্খ ধ্বনি থেরাপি", "समुद्री नमक व शंख-घंटा ध्वनि"), "Shabda & Lavana",
     ("Clearing heavy negative Tamas accumulation", "তামসিক ভারী শক্তি শোষণ ও ধ্বনি শোধন", "तामसिक ऊर्जा अवशोषण व ध्वनि शुद्धि"),
     ("Mop floors weekly with sea salt water (except Thursdays); place bowl of uncrushed sea salt in SSW/WNW bathrooms and ring brass bell morning/evening.", "সপ্তাহে অন্তত ২ দিন সৈন্ধব লবণ জলে ঘর মুছুন (বৃহস্পতিবার বাদে); বাথরুমে লবণ পাত্র ও সকাল-সন্ধ্যা ঘণ্টা বাজান।", "सप्ताह में 2 दिन समुद्री नमक जल से पोंछा लगाएँ (गुरुवार छोड़कर) व शंख-घंटा बजाएँ।"),
     ("Replace bathroom sea salt every 15 days.", "বাথরুমে রাখা লবণ প্রতি ১৫ দিন পর পর বদলে ফেলুন।", "बाथरूम का नमक हर 15 दिन में बदलें।")),
    ("wind_chimes", 14, ("Acoustic Wind Chime & Swastik Therapy", "উইন্ড চাইম (৫/৬/৭ রড) ও স্বস্তিক থেরাপি", "विंड चाइम व स्वस्तिक थेरेपी"), "Akasha Taranga",
     ("Activating NW, West, NNW & door balance", "পশ্চিম/NW সচল রাখা ও দরজার দোষ খণ্ডন", "पश्चिम/NW सक्रियता व द्वार दोष शमन"),
     ("5-rod earthen chime in SW, 6-rod hollow metal chime in NW/W for support & gains, 7-rod chime in W for creativity; Copper/Brass Swastik above main door.", "SW-তে ৫-রড, NW/পশ্চিমে ৬-রড সিলভার মেটাল চাইম, W-তে ৭-রড চাইম এবং মূল দরজায় তামার/পিতলের স্বস্তিক।", "SW में 5-रॉड, NW/पश्चिम में 6-रॉड व W में 7-रॉड विंड चाइम तथा द्वार पर स्वस्तिक लगाएँ।"),
     ("Never put metal chimes in East or SE fire zones.", "পূর্ব বা দক্ষিণ-পূর্ব অগ্নিকোণে ধাতব চাইম টাঙাবেন না।", "पूर्व या SE अग्नि कोण में धातु की चाइम न लगाएँ।")),
    ("three_nadis", 15, ("3 Nadis & Pranik/Jaivik Energy Alignment (Ida, Pingala, Sushumna)", "৩ নাড়ী (ইড়া, পিঙ্গলা, সুষুম্না) ও প্রাণিক শক্তি", "त्रि-नाड़ी (इड़ा, पिंगला, सुषुम्ना) व प्राणिक ऊर्जा"), "Deepak Rajput Ch.1-2",
     ("Combining Earth magnetic (Jaivik) & Solar (Pranik) flows inside the plot", "পৃথিবীর জৈবিক (উত্তর-দক্ষিণ) ও সূর্যের প্রাণিক (পূর্ব-পশ্চিম) শক্তি সমন্বয়", "जैविक (उत्तर-दक्षिण) व प्राणिक (पूर्व-पश्चिम) ऊर्जा का संतुलन"),
     ("Channel Ida (Chandra/Left/Cooling) from North, Pingala (Surya/Right/Heat) from East/SE, and keep central Sushumna spine (NE -> Center -> SW diagonal) unobstructed.", "উত্তর থেকে চন্দ্র/ইড়া (শীতল), পূর্ব থেকে সূর্য/পিঙ্গলা (প্রাণতেজ) প্রবাহ এবং NE থেকে কেন্দ্র হয়ে SW বরাবর সুষুম্না মেরুদণ্ড বাধামুক্ত রাখুন।", "उत्तर से चंद्र/इड़ा, पूर्व से सूर्य/पिंगला और NE से केंद्र होते हुए SW तक सुषुम्ना मार्ग बाधामुक्त रखें।"),
     ("Avoid pillars, stairs or toilets directly blocking the NE-Brahmasthan-SW Sushumna axis.", "NE-কেন্দ্র-SW সুষুম্না রেখায় ভারী পিলার, সিঁড়ি বা টয়লেট রাখবেন না।", "NE-केंद्र-SW सुषुम्ना अक्ष पर भारी खंभा, सीढ़ी या शौचालय न रखें।")),
]

# ---------------------------------------------------------------------------
# 8 Career / Life Goal Checklists + Age 40+ Marmasthan (a0df3a72402320df L710-785)
# ---------------------------------------------------------------------------

_GOAL_CHECKLISTS: list[tuple[str, T3, list[str], list[T3]]] = [
    ("marriage", ("Marriage & Couple Harmony", "বিবাহ বিলম্ব ও দাম্পত্য সৌহার্দ্য", "विवाह एवं दांपत्य सामंजस्य"),
     ["SW", "NE", "ENE", "NNW", "S", "SE", "WNW"],
     [
         ("Check SW for depth of relationship & bonding (no toilet, cut or green).", "SW জোন পরীক্ষা করুন — এটি সম্পর্কের গভীরতা ও স্থায়িত্ব নিয়ন্ত্রণ করে।", "SW ज़ोन जाँचें — यह संबंधों की गहराई और स्थिरता नियंत्रित करता है।"),
         ("Check NE for clarity of partner expectations & ENE for joy and fun.", "সঠিক জীবনসঙ্গীর স্বচ্ছতার জন্য NE এবং দাম্পত্য আনন্দের জন্য ENE দেখুন।", "जीवनसाथी की स्पष्टता हेतु NE और आनंद हेतु ENE जाँचें।"),
         ("Balance NNW (attraction), SE (zeal), South (relaxation) and WNW (mental balance); verify bedroom zone & couple photos.", "NNW (আকর্ষণ), SE (উৎসাহ), দক্ষিণ (বিশ্রাম) ও WNW ভারসাম্য করুন; বেডরুম ও ছবির জোন যাচাই করুন।", "NNW (आकर्षण), SE (उत्साह), दक्षिण व WNW संतुलित करें; शयनकक्ष व फ़ोटो ज़ोन जाँचें।"),
     ]),
    ("meditation", ("Meditation, Clarity & Eternal Joy", "ধ্যান, মানসিক স্বচ্ছতা ও পরম শান্তি", "ध्यान, मानसिक स्पष्टता व शांति"),
     ["NE", "ESE", "SSW", "WNW", "S"],
     [
         ("Inspect ESE (churning), SSW (waste mind), WNW (depression) and NE (clarity) for anti-elements or distracting books/idols.", "ESE, SSW, WNW এবং NE জোনে অ্যান্টি-এলিমেন্ট, ভুল ছবি, বই বা মূর্তি আছে কি না পরীক্ষা করুন।", "ESE, SSW, WNW और NE में विपरीत तत्व, चित्र, पुस्तकें या मूर्तियाँ जाँचें।"),
         ("Keep South clean and relaxing; avoid S5 Yama or SSW entrances causing restlessness.", "দক্ষিণ জোন বিশ্রামযোগ্য রাখুন ও নেতিবাচক প্রবেশদ্বার প্রতিকার করুন।", "दक्षिण को शांत रखें व नकारात्मक प्रवेश द्वार का उपाय करें।"),
     ]),
    ("politics", ("Politics, Cinema & Public Recognition", "রাজনীতি, জনসমর্থন ও জনসংযোগ সাফল্য", "राजनीति व जन-समर्थन सफलता"),
     ["E", "SW", "S"],
     [
         ("East (social networks) must be strictly free of any toilet for politicians, actors and public figures.", "রাজনীতিবিদ, অভিনেতা ও জননেতাদের জন্য পূর্ব (East) জোনে কোনো টয়লেট থাকা চলবে না।", "राजनेताओं व सार्वजनिक हस्तियों के लिए पूर्व (East) में शौचालय बिल्कुल न हो।"),
         ("Strengthen SW (stability/voters' trust) and South (public fame and charisma).", "জনগণের আস্থার জন্য SW এবং খ্যাতির জন্য দক্ষিণ জোন শক্তিশালী রাখুন।", "जनविश्वास हेतु SW और ख्याति हेतु दक्षिण ज़ोन मजबूत रखें।"),
     ]),
    ("career", ("Job Growth & Career Stability", "চাকরি লাভ, পদোন্নতি ও কর্মস্থল উন্নতি", "नौकरी, पदोन्नति व करियर स्थिरता"),
     ["NW", "SW", "NE", "E", "N", "W"],
     [
         ("Check NW for boss/management support and SW for anti-activity (toilet drains stability).", "বস ও সহকর্মীদের সহযোগিতার জন্য NW এবং স্থায়িত্বের জন্য SW টয়লেটমুক্ত রাখুন।", "सहयोग हेतु NW और स्थिरता हेतु SW को शौचालय-मुक्त रखें।"),
         ("Avoid green colour in earth zones/centre (creates job instability); keep N (opportunities), E (contacts) and W (gains) active.", "পৃথিবী বা মধ্যস্থলে সবুজ রঙ রাখবেন না (অস্থিরতা আনে); উত্তর, পূর্ব ও পশ্চিম সক্রিয় রাখুন।", "पृथ्वी ज़ोन या मध्य में हरा रंग न रखें (अस्थिरता लाता है); उत्तर, पूर्व व पश्चिम सक्रिय रखें।"),
     ]),
    ("business", ("Business Expansion, Cash Flow & Gains", "ব্যবসা সম্প্রসারণ, ক্লায়েন্ট ও মুনাফা", "व्यापार विस्तार, ग्राहक व मुनाफा"),
     ["SW", "N", "S", "E", "W", "NW", "SSW", "NNW"],
     [
         ("Check N (orders/opportunities), E (connections), S (brand fame), W (profits) and NW (banking support).", "উত্তর (সুযোগ), পূর্ব (সংযোগ), দক্ষিণ (ব্র্যান্ড), পশ্চিম (লাভ) ও NW (ব্যাংক সহায়তা) ব্যালেন্স করুন।", "उत्तर (अवसर), पूर्व (संपर्क), दक्षिण (ब्रांड), पश्चिम (लाभ) व NW संतुलित करें।"),
         ("Neutralize SSW (wastage) & NNW (client attraction) defects and verify favorable main entrance.", "SSW অপচয় ও NNW আকর্ষণ জোন পরীক্ষা করুন এবং মূল দরজা শুভ করুন।", "SSW अपव्यय व NNW आकर्षण ज़ोन जाँचें तथा मुख्य द्वार शुभ रखें।"),
     ]),
    ("fame", ("Reputation, Authority & Goodwill", "সম্মান, প্রতিপত্তি ও সামাজিক সুনাম", "प्रतिष्ठा, यश व सम्मान"),
     ["E", "SE", "SW", "S"],
     [
         ("Keep East clear for social respect, SE balanced for drive, and SW free of Pitra Dosha or toilets.", "পূর্ব জোন সামাজিক সম্মান, SE কর্মতেজ ও SW পিতৃদোষ-মুক্ত রাখুন।", "सामाजिक सम्मान हेतु पूर्व, ऊर्जा हेतु SE और पितृ दोष मुक्ति हेतु SW संभालें।"),
     ]),
    ("behaviour", ("Behavioural Control & Calm Temperament", "আচরণগত নিয়ন্ত্রণ, রাগ প্রশমন ও স্থিরতা", "व्यवहार नियंत्रण व मानसिक संतुलन"),
     ["NE", "ESE", "NNW", "SE", "S"],
     [
         ("Imbalanced NE (kitchen/fire) triggers irrational behaviour; imbalanced SE creates aggression.", "ঈশানে (NE) আগুন অযৌক্তিক আচরণ ও অগ্নিকোণের (SE) দোষ উগ্র ক্রোধ তৈরি করে।", "ईशान में अग्नि अनियंत्रित व्यवहार और SE असंतुलन उग्र क्रोध लाता है।"),
         ("Remove toilet from South so residents unwind peacefully; avoid cuts in NE and SW.", "দক্ষিণে টয়লেট এড়িয়ে চলুন এবং NE ও SW কাটা থাকলে অবিলম্বে প্রতিকার করুন।", "दक्षिण में शौचालय से बचें और NE व SW कटाव का तुरंत उपाय करें।"),
     ]),
    ("health", ("Health, Immunity & Age 40+ Marmasthan Check", "সুস্বাস্থ্য, ইমিউনিটি ও ৪০+ বয়সের মর্মস্থান পরীক্ষা", "स्वास्थ्य, प्रतिरक्षा व 40+ आयु मर्मस्थान"),
     ["NNE", "ESE", "WNW", "SSW", "SSE", "Center"],
     [
         ("Audit NNE (immunity), ESE (anxiety), WNW (depression/detox), SSW (wastage) & SSE (strength) for toilets, burners, tanks or dustbins.", "NNE, ESE, WNW, SSW ও SSE জোনে টয়লেট, গ্যাস, ট্যাংক বা ডাস্টবিন থাকলে সংশোধন করুন।", "NNE, ESE, WNW, SSW व SSE में शौचालय, चूल्हा, टंकी या कूड़ादान जाँचें।"),
         ("Marmasthan Rule: Heavy beams, pillars or toilets on Vastu Purusha Mandal Marmasthan points activate matching organ ailments after age 40.", "মর্মস্থান নিয়ম: বাস্তু পুরুষ মণ্ডলের মর্মস্থান বিন্দুতে পিলার বা টয়লেট থাকলে ৪০ বছর বয়সের পর সংশ্লিষ্ট অঙ্গের রোগ দেখা দেয়।", "मर्मस्थान नियम: वास्तु पुरुष मंडल के मर्मस्थान बिंदुओं पर दोष होने पर 40 वर्ष की आयु के बाद संबंधित अंग रोग सक्रिय होते हैं।"),
     ]),
]


def get_therapies_catalog(language: str = "bn") -> list[VastuTherapyItem]:
    lang = _norm_lang(language)
    return [
        VastuTherapyItem(
            therapy_id=tid,
            number=num,
            name=_p(name_t3, lang),
            sanskrit_term=skt,
            focus=_zones_in_words(_p(foc_t3, lang), lang),
            application=_zones_in_words(_p(app_t3, lang), lang),
            caution=_zones_in_words(_p(cau_t3, lang), lang),
        )
        for tid, num, name_t3, skt, foc_t3, app_t3, cau_t3 in _THERAPIES_DATA
    ]


def get_goal_checklists(language: str = "bn") -> list[VastuGoalChecklist]:
    lang = _norm_lang(language)
    return [
        VastuGoalChecklist(
            goal_id=gid,
            title=_p(title_t3, lang),
            key_zones=kz,
            checkpoints=[_zones_in_words(_p(cp, lang), lang) for cp in cps],
        )
        for gid, title_t3, kz, cps in _GOAL_CHECKLISTS
    ]


# ---------------------------------------------------------------------------
# Plot Slopes, Veedhi Shoola & Vedhas (Essentials of Vastu, vastu-606123a3cc7abcd8)
# ---------------------------------------------------------------------------

_PLOT_GUIDE_DATA: list[tuple[str, str, T3, str, T3]] = [
    ("slope_dhana_veedhi", "slope_auspicious", ("Dhana Veedhi & Deerghayur Plots", "ধন-বীথি ও দীর্ঘায়ু প্লট ঢাল", "धन-वीथी व दीर्घायु भूखंड ढाल"), "auspicious",
     ("Downward slope (declivity) toward North, East or North-East and higher ground (acclivity) toward South, West & SW bestows wealth, progeny and longevity.",
      "উত্তর, পূর্ব ও ঈশানে (NE) নিচু ঢাল এবং দক্ষিণ, পশ্চিম ও নৈঋতে (SW) উঁচু জমি ধনসম্পদ, সুস্বাস্থ্য ও দীর্ঘায়ু আনে।",
      "उत्तर, पूर्व व ईशान (NE) की ओर ढलान तथा दक्षिण, पश्चिम व नैऋत्य (SW) का ऊँचा होना धन, संतान व दीर्घायु देता है।")),
    ("slope_gajaprishta", "slope_auspicious", ("Gajaprishta & Kurmaprishta Plots", "গজপৃষ্ঠ ও কূর্মপৃষ্ঠ জমি", "गजपृष्ठ व कूर्मपृष्ठ भूखंड"), "auspicious",
     ("Gajaprishta (elevated SW/W/NW) gives steady health and wealth; Kurmaprishta (slightly raised center descending gently all around) brings lasting happiness.",
      "গজপৃষ্ঠ (দক্ষিণ-পশ্চিম ও পশ্চিম উঁচু) অক্ষয় ধন ও আরোগ্য দেয়; কূর্মপৃষ্ঠ (মধ্যভাগ সামান্য উঁচু হয়ে চারপাশে ঢালু) চিরসুখ দান করে।",
      "गजपृष्ठ (SW/W/NW ऊँचा) दीर्घायु व समृद्धि देता है; कूर्मपृष्ठ (मध्य हल्का उठा हुआ) परिवार में स्थायी सुख लाता है।")),
    ("slope_vahni_naga", "slope_inauspicious", ("Inauspicious Declivities (Vahni / Preta / Naga / Jala Veedhi)", "অশুভ ঢাল (বহ্নি / প্রেত / নাগ / জল বীথি)", "अशुभ ढलान (वह्नि / प्रेत / नाग / जल वीथी)"), "inauspicious",
     ("Low slope toward SE causes fire/accidents (Vahni Veedhi); low South causes illness (Preta); low SW causes accidents/surgeries (Naga); low West drains wealth (Jala).",
      "SE নিচু হলে অগ্নি/দুর্ঘটনা (বহ্নি বীথি), দক্ষিণ নিচু হলে রোগ (প্রেত), SW নিচু হলে বিপর্যয় (নাগ), পশ্চিম নিচু হলে অর্থসংকট (জল বীথি)।",
      "SE नीचा होने से अग्नि भय, दक्षिण नीचा होने से रोग, SW नीचा होने से संकट और पश्चिम नीचा होने से धन हानि होती है।")),
    ("veedhi_shoola", "veedhi_shoola", ("Veedhi Shoola (Spearing Road Thrust)", "বীথি শূল (সোজা রাস্তার ধাক্কা)", "वीथी शूल (सीधी सड़क का प्रहार)"), "remedy",
     ("A T-junction street thrusting perpendicularly into a home can afflict occupants unless buffered by a wider parallel front road or auspicious NE/N/E corner alignment.",
      "বাড়ির ওপর সোজা লম্বভাবে এসে মেশা টি-জাংশন রাস্তা ক্ষতি করে; সামনের সমান্তরাল রাস্তা প্রশস্ত হলে বা NE/N/E শুভ কোণে পড়লে দোষ প্রশমিত হয়।",
      "घर पर सीधे टकराने वाली T-जंक्शन सड़क अशुभ मानी जाती है; चौड़ी समानांतर सड़क या शुभ ईशान/उत्तर संरेखण से दोष घटता है।")),
    ("vedha_doors", "vedha", ("Door, Plinth & Window Proportions (Kana / Andhaka / Kubja Vedha)", "দ্বার, জানালা ও উচ্চতার ১৬ বেধ", "द्वार, खिड़की व ऊँचाई के 16 वेध"), "remedy",
     ("Keep main door taller/wider than internal doors; number of doors & windows even (never ending in zero like 10, 20); East/North boundary walls shorter than West/South.",
      "মূল প্রবেশদ্বার অন্যান্য দরজার চেয়ে বড় রাখুন; দরজা-জানালার সংখ্যা জোড় রাখুন (১০, ২০ নয়); পূর্ব ও উত্তর দেওয়াল পশ্চিম-দক্ষিণের চেয়ে নিচু রাখুন।",
      "मुख्य द्वार अन्य दरवाज़ों से बड़ा रखें; दरवाज़े-खिड़कियों की संख्या सम हो (10, 20 नहीं); पूर्व/उत्तर दीवार पश्चिम/दक्षिण से नीची रखें।")),
    ("soil_pit_test", "nadi_energy", ("Soil & Alive-vs-Dead Site Tests", "মাটি পরীক্ষা ও জীবিত-মৃত প্লট যাচাই", "भूमि एवं जीवित-मृत भूखंड परीक्षण"), "auspicious",
     ("Test plot before building: white/brick-red sweet-smelling soil, surplus excavated clay returning into pit, and water remaining in test pit overnight signal a prosperous alive site.",
      "নির্মাণের আগে গর্তের মাটি ফেরত ভরে অতিরিক্ত মাটি থাকা এবং জল ২৪ ঘণ্টা টিকে থাকা অত্যন্ত শুভ ও জীবন্ত জমির লক্ষণ।",
      "निर्माण से पूर्व गड्ढे की मिट्टी वापस भरने पर बचना और जल का अगले दिन तक टिकना अत्यंत शुभ जीवित भूमि का संकेत है।")),
]


def get_plot_vedha_guide(language: str = "bn") -> list[VastuPlotGuideItem]:
    lang = _norm_lang(language)
    return [
        VastuPlotGuideItem(
            guide_id=gid,
            category=cat,  # type: ignore[arg-type]
            name=_p(name_t3, lang),
            status=st,  # type: ignore[arg-type]
            description=_zones_in_words(_p(desc_t3, lang), lang),
        )
        for gid, cat, name_t3, st, desc_t3 in _PLOT_GUIDE_DATA
    ]


_EXTENSION_EFFECTS: dict[str, tuple[bool, T3]] = {
    "NE": (True, (
        "North-East (NE) extension is highly auspicious — expands wisdom, prosperity, spiritual merit and lineage growth.",
        "উত্তর-পূর্ব (NE) কোণ বর্ধিত থাকা পরম শুভ — জ্ঞান, প্রজ্ঞা, সৌভাগ্য ও বংশবৃদ্ধি প্রদান করে।",
        "उत्तर-पूर्व (NE) कोना बढ़ा होना अत्यंत शुभ है — ज्ञान, समृद्धि और वंश वृद्धि देता है।",
    )),
    "NNE": (True, (
        "NNE extension boosts immunity, healing power and steady health recovery.",
        "NNE বর্ধিত থাকলে রোগ প্রতিরোধ ক্ষমতা ও আরোগ্য শক্তি বৃদ্ধি পায়।",
        "NNE विस्तार रोग प्रतिरोधक क्षमता और शीघ्र स्वास्थ्य लाभ बढ़ाता है।",
    )),
    "N": (True, (
        "North extension invites new career breakthroughs, cash inflows and Kubera blessings.",
        "উত্তর দিক বর্ধিত থাকলে নতুন সুযোগ, কুবেরের আশিস ও আর্থিক উন্নতি হয়।",
        "उत्तर दिशा का विस्तार नए अवसर और कुबेर की कृपा लाता है।",
    )),
    "E": (True, (
        "East extension strengthens social goodwill, leadership prestige and influential contacts.",
        "পূর্ব দিক বর্ধিত থাকলে সামাজিক মর্যাদা, নেতৃত্ব ও প্রভাবশালী যোগাযোগ বাড়ে।",
        "पूर्व विस्तार सामाजिक प्रतिष्ठा और प्रभावशाली संपर्क बढ़ाता है।",
    )),
    "SE": (False, (
        "South-East (SE) extension over-activates fire — watch for court cases, arguments, overspending or fire hazards; balance with copper strips.",
        "দক্ষিণ-পূর্ব (SE) বর্ধিত থাকলে অগ্নিতত্ত্ব বেড়ে মামলা, কলহ ও খরচ বাড়াতে পারে; কপার স্ট্রিপ দিয়ে ভারসাম্য রাখুন।",
        "दक्षिण-पूर्व (SE) विस्तार अग्नि बढ़ाकर खर्च, विवाद या मुकदमे दे सकता है; तांबे की पट्टी से संतुलित करें।",
    )),
    "S": (False, (
        "South extension without North/NE support increases pressure on authority and sleep; balance SW/S with warm red tones.",
        "দক্ষিণ দিক একতরফা বর্ধিত হলে মানসিক চাপ ও বিশ্রামে ব্যাঘাত ঘটতে পারে।",
        "दक्षिण दिशा का एकाकी विस्तार दबाव व नींद में बाधा ला सकता है।",
    )),
    "SSW": (False, (
        "SSW extension magnifies disposal energy — risk of financial leakage and health drain; seal extended section cleanly.",
        "SSW বর্ধিত থাকলে অপচয় ও রোগশক্তি বাড়ে; বর্ধিত অংশ ব্রাস/লেড স্ট্রিপে আলাদা করুন।",
        "SSW विस्तार अपव्यय व स्वास्थ्य हानि बढ़ाता है; बढ़े भाग को धातु पट्टी से अलग करें।",
    )),
    "SW": (False, (
        "South-West (SW) extension is a serious planetary defect — creates domestic ego clashes, stubborn obstacles and instability; isolate perimeter with Lead strips.",
        "দক্ষিণ-পশ্চিম (SW) বর্ধিত থাকা গুরুতর বাস্তুদোষ — পারিবারিক জেদ, বাধা ও অস্থিরতা তৈরি করে; লেড/ব্রাস স্ট্রিপে বর্ধিত অংশ বিচ্ছিন্ন করুন।",
        "दक्षिण-पश्चिम (SW) विस्तार गंभीर दोष है — पारिवारिक अड़चनें व अस्थिरता लाता है; सीसे की पट्टी से अलग करें।",
    )),
    "NW": (False, (
        "North-West (NW) extension increases restlessness, travel and frequent change of plans; place silver or brass wind chimes.",
        "উত্তর-পশ্চিম (NW) বর্ধিত থাকলে অস্থিরতা, ঘন ঘন সিদ্ধান্ত পরিবর্তন ও ভ্রমণ বৃদ্ধি পায়।",
        "उत्तर-पश्चिम (NW) विस्तार अस्थिरता और निर्णयों में बार-बार बदलाव लाता है।",
    )),
    "W": (False, (
        "West extension makes gains inconsistent unless North-East stays lower and more open.",
        "পশ্চিম দিক অতিরিক্ত বর্ধিত হলে লাভের ধারাবাহিকতা কমে যায়; ঈশান খোলা রাখুন।",
        "पश्चिम विस्तार लाभ में उतार-चढ़ाव लाता है; ईशान को खुला रखें।",
    )),
}


def evaluate_extensions_and_goal(
    extensions: list[str],
    placements: dict[str, str],
    entrance_auspicious: bool,
    cuts: list[str],
    focus_goal: str | None,
    lang: str,
) -> tuple[list[str], list[str]]:
    """Evaluate extended plot/building zones and optional career/life goal checklist."""
    from app.services.astrology.vastu_audit import room_name, zone_name

    def names(codes: list[str]) -> str:
        return ", ".join(zone_name(c, lang) for c in codes)

    ext_effects: list[str] = []
    seen_ext: set[str] = set()
    for raw in extensions:
        z = (raw or "").strip().upper()
        key = z if z in _EXTENSION_EFFECTS else ("NE" if z in ("ENE",) else "SE" if z in ("ESE", "SSE") else "SW" if z in ("WSW",) else "NW" if z in ("WNW", "NNW") else z)
        if key in _EXTENSION_EFFECTS and key not in seen_ext:
            seen_ext.add(key)
            ext_effects.append(_zones_in_words(_p(_EXTENSION_EFFECTS[key][1], lang), lang))

    goal_findings: list[str] = []
    if focus_goal:
        gkey = focus_goal.strip().lower()
        match = next((g for g in _GOAL_CHECKLISTS if g[0] == gkey), None)
        if match:
            _gid, gtitle_t3, key_zones, cps = match
            goal_findings.append(_p((
                f"Investigation Focus — {_p(gtitle_t3, 'en')}: Priority zones {names(key_zones)}",
                f"লক্ষ্যভিত্তিক তদন্ত — {_p(gtitle_t3, 'bn')}: মূল জোন {names(key_zones)}",
                f"लक्ष्य-आधारित जाँच — {_p(gtitle_t3, 'hi')}: प्रमुख ज़ोन {names(key_zones)}",
            ), lang))
            if not entrance_auspicious:
                goal_findings.append(_p((
                    "Inauspicious main entrance directly impacts this goal — prioritize entrance Pada correction first.",
                    "অশুভ প্রবেশদ্বার এই লক্ষ্য পূরণে সরাসরি বাধা দিচ্ছে — প্রথমে দরজার প্রতিকার করুন।",
                    "अशुभ मुख्य द्वार इस लक्ष्य में सीधी बाधा है — पहले प्रवेश द्वार सुधारें।",
                ), lang))
            if cuts:
                goal_findings.append(_p((
                    f"Cuts detected ({names(cuts)}) weaken foundation support for this goal.",
                    f"কাটা কোণ ({names(cuts)}) এই লক্ষ্যে পৌঁছানোর শক্তি দুর্বল করছে।",
                    f"कटे ज़ोन ({names(cuts)}) इस लक्ष्य की आधार शक्ति कम कर रहे हैं।",
                ), lang))
            for k, z in placements.items():
                if z in key_zones:
                    goal_findings.append(_p((
                        f"Your {room_name(k, lang)} is placed in priority zone {zone_name(z, lang)} — verify no anti-element or clutter here.",
                        f"আপনার {room_name(k, lang)} এই লক্ষ্যের গুরুত্বপূর্ণ {zone_name(z, lang)} জোনে রয়েছে — সেখানে অ্যান্টি-এলিমেন্ট বা জঞ্জাল মুক্ত রাখুন।",
                        f"आपका {room_name(k, lang)} इस लक्ष्य के प्रमुख ज़ोन {zone_name(z, lang)} में है — यहाँ विपरीत तत्व व कबाड़ न रखें।",
                    ), lang))
            for cp in cps:
                goal_findings.append(_zones_in_words(_p(cp, lang), lang))

    return ext_effects, goal_findings


# ---------------------------------------------------------------------------
# Anti-Color Clash & Plot Shape / Slope Evaluation (full client parity)
# ---------------------------------------------------------------------------

_ZONE_ANTI_COLORS: dict[str, set[str]] = {
    "N": {"red", "orange", "pink", "yellow"},
    "NNE": {"red", "orange", "pink"},
    "NE": {"red", "orange", "pink", "black"},
    "ENE": {"white", "silver", "grey", "gray"},
    "E": {"white", "silver", "grey", "gray", "black"},
    "ESE": {"red", "white"},
    "SE": {"blue", "black", "grey", "gray"},
    "SSE": {"blue", "black"},
    "S": {"blue", "black", "white"},
    "SSW": {"green", "blue", "red"},
    "SW": {"green", "blue", "red"},
    "WSW": {"red", "green"},
    "W": {"green", "red", "orange"},
    "WNW": {"red", "green"},
    "NW": {"red", "orange", "green"},
    "NNW": {"red", "yellow"},
}

_PLOT_SHAPE_TEXT: dict[str, T3] = {
    "square": (
        "Square plot (Chaturasra): Supreme Vastu geometry giving equal four-corner stability and lasting harmony.",
        "বর্গাকার প্লট (চতুরস্র): বাস্তুশাস্ত্রের সর্বশ্রেষ্ঠ জ্যামিতিক আকার — স্থায়িত্ব ও সুখ-সমৃদ্ধির প্রতীক।",
        "वर्गाकार भूखंड (चतुरस्र): वास्तु शास्त्र का सर्वश्रेष्ठ आकार — चारों ओर पूर्ण संतुलन व समृद्धि देता है।",
    ),
    "rectangle": (
        "Rectangular plot (ratio within 1:2): Very auspicious for residence and commerce when North-East stays intact.",
        "আয়তাকার প্লট (অনুপাত ১:২ এর মধ্যে): ঈশান কোণ অটুট থাকলে গৃহ ও ব্যবসার জন্য পরম শুভ।",
        "आयताकार भूखंड (अनुपात 1:2 तक): ईशान कोण अक्षुण्ण होने पर आवास व व्यापार हेतु अत्यंत शुभ।",
    ),
    "gomukhi": (
        "Gomukhi (narrow front, wider back): Auspicious for residential dwellings (supports calm accumulation and family peace).",
        "গোমুখী প্লট (সামনে সরু, পিছনে চওড়া): বসতবাড়ির জন্য শুভ ও শান্তিদায়ক।",
        "गोमुखी भूखंड (आगे संकरा, पीछे चौड़ा): आवासीय भवन और पारिवारिक शांति के लिए शुभ।",
    ),
    "vyaghramukhi": (
        "Sher-mukhi / Vyaghramukhi (wider front, narrow back): Great for shops/commercial showrooms, avoid for peaceful residence without NE/SW correction.",
        "ব্যাঘ্রমুখী / সিংহমুখী প্লট (সামনে চওড়া, পিছনে সরু): দোকান ও ব্যবসার জন্য ভালো; বসতবাড়ির ক্ষেত্রে SW/NE ব্যালেন্স করা উচিত।",
        "सिंहमुखी भूखंड (आगे चौड़ा, पीछे संकरा): दुकान व व्यापार के लिए उत्तम; आवास में SW/NE संतुलन करें।",
    ),
    "irregular": (
        "Irregular / Triangular / L-shaped plot: Contains corner cuts or extensions — square off usable energy perimeter using brass/lead floor strips.",
        "অনিয়মিত / ত্রিভুজাকার বা L-আকৃতির প্লট: এতে কোণ কাটা বা বর্ধিত দোষ থাকে — মেঝেতে ব্রাস/লেড স্ট্রিপ বসিয়ে বর্গাকার এনার্জি ক্ষেত্র তৈরি করুন।",
        "अनियमित / त्रिकोणीय या L-आकार भूखंड: इसमें कटाव या विस्तार दोष होता है — पीतल/सीसा पट्टी से ऊर्जा सीमा सीधी करें।",
    ),
}

_PLOT_SLOPE_TEXT: dict[str, T3] = {
    "ne_low": (
        "Dhana Veedhi Slope (North-East / NE lowest): Most auspicious plot declivity — attracts wealth, enlightenment and growth.",
        "ধন-বীথি ঢাল (উত্তর-পূর্ব / NE সবচেয়ে নিচু): সর্বোচ্চ শুভ ঢাল — অপার ধনসম্পদ ও বংশবৃদ্ধি দেয়।",
        "धन-वीथी ढलान (ईशान / NE सबसे नीचा): सर्वोच्च शुभ ढलान — धन, ज्ञान व प्रगति दिलाती है।",
    ),
    "n_low": (
        "Gaja Veedhi Slope (North lowest): Brings Kubera prosperity, career fluidity and continuous income.",
        "গজ-বীথি ঢাল (উত্তর নিচু): কুবেরের আশিসে আয়, ব্যবসা ও সুযোগ বৃদ্ধি পায়।",
        "गज-वीथी ढलान (उत्तर नीचा): कुबेर कृपा से आय, व्यापार व नए अवसर बढ़ते हैं।",
    ),
    "e_low": (
        "Go Veedhi Slope (East lowest): Fosters solar vitality, progeny blessings and social goodwill.",
        "গো-বীথি ঢাল (পূর্ব নিচু): সূর্যতেজ, সুনাম ও সুসন্তান লাভ করায়।",
        "गो-वीथी ढलान (पूर्व नीचा): सूर्य ऊर्जा, प्रतिष्ठा व संतान सुख देता है।",
    ),
    "sw_low": (
        "Naga Veedhi Defect (South-West lowest): Inauspicious declivity — raise SW/S floor plinth height and install Lead/Brass pyramids.",
        "নাগ-বীথি দোষ (দক্ষিণ-পশ্চিম নিচু): অশুভ ঢাল — SW অংশ উঁচু করুন বা লেড/ব্রাস পিরামিড স্থাপন করুন।",
        "नाग-वीथी दोष (नैऋत्य SW नीचा): अशुभ ढलान — SW को ऊँचा करें व सीसा/पीतल पिरामिड लगाएँ।",
    ),
    "s_low": (
        "Preta Veedhi Defect (South lowest): Risks exhaustion and health issues — keep South elevated above North.",
        "প্রেত-বীথি দোষ (দক্ষিণ নিচু): দুর্বলতা ও স্বাস্থ্যহানির ঝুঁকি — দক্ষিণ দিক উত্তরের চেয়ে উঁচু রাখুন।",
        "प्रेत-वीथी दोष (दक्षिण नीचा): थकान व स्वास्थ्य समस्या का खतरा — दक्षिण भाग उत्तर से ऊँचा रखें।",
    ),
    "se_low": (
        "Vahni Veedhi Defect (South-East lowest): Risks sudden spending or fire trouble — elevate SE plinth and add copper triangle helix.",
        "বহ্নি-বীথি দোষ (দক্ষিণ-পূর্ব নিচু): অগ্নিভয় ও খরচের ঝুঁকি — SE উঁচু করে কপার ত্রিকোণ হেলিক্স দিন।",
        "वह्नि-वीथी दोष (अग्नि SE नीचा): खर्च व अग्नि भय का जोखिम — SE ऊँचा रखें व तांबा हेलिक्स लगाएँ।",
    ),
    "flat": (
        "Level Plot: Balanced ground; give subtle 1-2 inch natural drainage toward North or North-East.",
        "সমতল প্লট: সামঞ্জস্যপূর্ণ জমি; জল নিষ্কাশনের সামান্য ঢাল উত্তর বা উত্তর-পূর্বে রাখলে শ্রেষ্ঠ।",
        "समतल भूखंड: संतुलित भूमि; वर्षा जल निकासी की हल्की ढलान उत्तर या ईशान में रखना उत्तम।",
    ),
}


_COLOR_NAME: dict[str, T3] = {
    "red": ("red", "লাল", "लाल"),
    "blue": ("blue", "নীল", "नीला"),
    "green": ("green", "সবুজ", "हरा"),
    "yellow": ("yellow", "হলুদ", "पीला"),
    "white": ("white", "সাদা", "सफ़ेद"),
    "black": ("black", "কালো", "काला"),
    "orange": ("orange", "কমলা", "नारंगी"),
    "pink": ("pink", "গোলাপি", "गुलाबी"),
    "grey": ("grey", "ধূসর", "स्लेटी"),
    "gray": ("grey", "ধূসর", "स्लेटी"),
    "silver": ("silver", "রুপালি", "चाँदी जैसा"),
}


def evaluate_zone_colors_and_plot(
    zone_colors: dict[str, str] | None,
    plot_shape: str | None,
    plot_slope: str | None,
    lang: str,
) -> tuple[list[str], str]:
    from app.services.astrology.vastu_audit import zone_name

    warnings: list[str] = []
    for raw_z, raw_c in (zone_colors or {}).items():
        z = (raw_z or "").strip().upper()
        c = (raw_c or "").strip().lower()
        anti = _ZONE_ANTI_COLORS.get(z, set())
        if c and c in anti:
            place = zone_name(z, lang)
            paint = _p(_COLOR_NAME[c], lang)
            warnings.append(
                _p((
                    f"{place}: {paint} works against this zone's element. Repaint it in one of the zone's own colours.",
                    f"{place}: {paint} রং এই জোনের তত্ত্বের বিপরীত। জোনের নিজের শুভ রঙে বদলে নিন।",
                    f"{place}: {paint} रंग इस ज़ोन के तत्व के विरुद्ध है। इसे ज़ोन के शुभ रंग से बदलें।",
                ), lang)
            )
    parts: list[str] = []
    if plot_shape and plot_shape in _PLOT_SHAPE_TEXT:
        parts.append(_p(_PLOT_SHAPE_TEXT[plot_shape], lang))
    if plot_slope and plot_slope in _PLOT_SLOPE_TEXT:
        parts.append(_p(_PLOT_SLOPE_TEXT[plot_slope], lang))
    return warnings, _zones_in_words(" ".join(parts), lang)
