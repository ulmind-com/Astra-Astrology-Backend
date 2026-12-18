"""45-Devta Vastu Purusha Mandala & Gramarambha (City/Town Vastu Compatibility).

Sources from the client's Resource Documents:
* 45 Energy Fields / Devtas & directional mapping:
  `vastu-a0df3a72402320df.txt` (pages 6-10).
* Gramarambha (Kakini, Muhurta Chintamani, Vastu Pradeepa):
  *Essentials of Vastu* (`vastu-606123a3cc7abcd8.txt`, pages 1-3).
"""

from __future__ import annotations

from app.schemas.vastu import DevtaInfo, GramarambhaMethodResult, GramarambhaResponse

T3 = tuple[str, str, str]  # (en, bn, hi)
_IDX = {"en": 0, "bn": 1, "hi": 2}


def _norm_lang(lang: str | None) -> str:
    val = (lang or "bn").lower().strip()
    return val if val in _IDX else "bn"


def _p(t: T3, lang: str) -> str:
    return t[_IDX[_norm_lang(lang)]]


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
    if c0 in "td":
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
