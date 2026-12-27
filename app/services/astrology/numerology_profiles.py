"""The nine number profiles and the nine year readings, from the client's `NEW NUMRO`.

Every value here comes from that file. Where it leaves a field blank (some
unlucky colours and numbers) the field stays empty; nothing is filled in.
Texts are (English, Bengali, Hindi).
"""

from typing import Any

T = tuple[str, str, str]

# Lucky years are ages. Dates are days of the month.
PROFILE_FACTS: dict[int, dict[str, Any]] = {
    1: {
        "colors": ["Brown", "Yellow", "Red", "Golden"],
        "unlucky_colors": ["Black"],
        "lucky_numbers": [1, 2, 3, 4, 5, 7, 9],
        "unlucky_numbers": [6, 8],
        "beej_mantra": "ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः",
        "jap_count": 6000,
        "lucky_days": ["Sunday", "Thursday", "Monday"],
        "lucky_months": ["January", "March", "May", "July", "October"],
        "lucky_dates": [1, 10, 19, 28],
        "lucky_years": [10, 28, 37, 46],
    },
    2: {
        "colors": ["White", "Cream", "Green", "Yellow", "Orange", "Pink", "Light Blue"],
        "unlucky_colors": ["Black", "Red"],
        "lucky_numbers": [1, 2, 3, 5, 6, 7],
        "unlucky_numbers": [8, 9],
        "beej_mantra": "ॐ श्रां श्रीं श्रौं सः चंद्रमसे नमः",
        "jap_count": 13000,
        "lucky_days": ["Sunday", "Monday"],
        "lucky_months": ["February", "April", "August", "November"],
        "lucky_dates": [2, 11, 20, 29],
        "lucky_years": [11, 29, 38, 47],
    },
    3: {
        "colors": ["Yellow", "Golden", "Pink", "Orange", "Violet", "Sandal", "Blue"],
        "unlucky_colors": [],
        "lucky_numbers": [1, 2, 3, 5, 7, 9],
        "unlucky_numbers": [6],
        "beej_mantra": "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः",
        "jap_count": 10000,
        "lucky_days": ["Thursday", "Friday", "Tuesday"],
        "lucky_months": ["March", "May", "June", "July", "September", "December"],
        "lucky_dates": [3, 6, 9, 12, 15, 18, 21, 24, 27, 30],
        "lucky_years": [12, 30, 39, 48],
    },
    4: {
        "colors": ["Electric Blue", "White", "Grey", "Light Blue", "Yellow", "Sandal", "Mixed"],
        "unlucky_colors": ["Black", "Red"],
        "lucky_numbers": [1, 4, 5, 6],
        "unlucky_numbers": [],
        "beej_mantra": "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः",
        "jap_count": 18000,
        "lucky_days": ["Sunday", "Monday", "Friday"],
        "lucky_months": ["February", "April", "August"],
        "lucky_dates": [2, 4, 8, 13, 16, 20, 22, 26, 31],
        "lucky_years": [13, 31, 40, 49],
    },
    5: {
        "colors": ["Green", "Yellow", "Blue", "White", "Pink"],
        "unlucky_colors": [],
        "lucky_numbers": [1, 5, 6, 9],
        "unlucky_numbers": [],
        "beej_mantra": "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः",
        "jap_count": 9000,
        "lucky_days": ["Thursday", "Saturday"],
        "lucky_months": ["January", "March", "May", "July"],
        "lucky_dates": [5, 10, 14, 19, 23, 25, 28],
        "lucky_years": [14, 32, 41, 50],
    },
    6: {
        "colors": ["Emerald", "Blue", "Light Blue", "White", "Silver", "Golden", "Rose", "Orange"],
        "unlucky_colors": [],
        "lucky_numbers": [5, 6, 9],
        "unlucky_numbers": [3],
        "beej_mantra": "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः",
        "jap_count": 16000,
        "lucky_days": ["Friday", "Tuesday"],
        "lucky_months": ["June", "September"],
        "lucky_dates": [6, 9, 15, 18, 24],
        "lucky_years": [15, 24, 33, 42, 51],
    },
    7: {
        "colors": ["White", "Silver", "Light Yellow", "Light Blue", "Light Green", "Brown"],
        "unlucky_colors": [],
        "lucky_numbers": [1, 2, 3, 5, 6, 7],
        "unlucky_numbers": [8, 9],
        "beej_mantra": "ॐ स्रां स्रीं स्रौं सः केतवे नमः",
        "jap_count": 7000,
        "lucky_days": ["Saturday", "Thursday"],
        "lucky_months": ["January", "March", "May", "July"],
        "lucky_dates": [7, 14, 16, 25, 28],
        "lucky_years": [16, 25, 34, 43, 52],
    },
    8: {
        "colors": ["Dark Blue", "Black"],
        "unlucky_colors": ["Red"],
        "lucky_numbers": [5, 6, 8],
        "unlucky_numbers": [1, 2, 4],
        "beej_mantra": "ॐ प्रां प्रीं प्रौं सः शनये नमः",
        "jap_count": 23000,
        "lucky_days": ["Monday", "Wednesday"],
        "lucky_months": ["February", "April", "August"],
        "lucky_dates": [4, 8, 16, 17, 26],
        "lucky_years": [17, 26, 35, 44, 53],
    },
    9: {
        "colors": ["Pink", "Red"],
        "unlucky_colors": [],
        "lucky_numbers": [1, 3, 5, 6, 9],
        "unlucky_numbers": [],
        "beej_mantra": "ॐ क्रां क्रीं क्रौं सः भौमाय नमः",
        "jap_count": 10000,
        "lucky_days": ["Tuesday", "Friday"],
        "lucky_months": ["March", "June", "September"],
        "lucky_dates": [9, 15, 18, 24, 27],
        "lucky_years": [18, 27, 36, 45, 54],
    },
}

# The planet yantras are one magic square, raised by a fixed step per planet.
_YANTRA_BASE = ((6, 1, 8), (7, 5, 3), (2, 9, 4))
_YANTRA_STEP = {1: 0, 2: 1, 9: 2, 5: 3, 3: 4, 6: 5, 8: 6, 4: 7, 7: 8}


def yantra(number: int) -> list[list[int]]:
    """The 3x3 yantra of the number's planet. Every line has the same total."""
    step = _YANTRA_STEP[number]
    return [[cell + step for cell in row] for row in _YANTRA_BASE]


MULANK_TEXT: dict[int, dict[str, T]] = {
    1: {
        "deity": ("Lord Surya", "সূর্য দেব", "सूर्य देव"),
        "metal": ("Gold, copper", "সোনা, তামা", "सोना, तांबा"),
        "direction": ("East", "পূর্ব", "पूर्व"),
        "gemstone": ("Ruby", "চুনি (মানিক্য)", "माणिक्य"),
        "items": (
            "Red cloth, saffron, wheat and ghee",
            "লাল কাপড়, জাফরান, গম ও ঘি",
            "लाल वस्त्र, केसर, गेहूँ और घी",
        ),
        "daan": (
            "Wheat, red cloth, red flowers and sandalwood",
            "গম, লাল কাপড়, লাল ফুল ও চন্দন",
            "गेहूँ, लाल कपड़े, लाल फूल और चंदन",
        ),
        "health": (
            "Blood disorders, fits from too much heat, high blood pressure, heart and eye trouble, spine ailments, brain fever and lung complaints.",
            "রক্তের রোগ, অতিরিক্ত গরমে খিঁচুনি, উচ্চ রক্তচাপ, হৃদরোগ, চোখের রোগ, মেরুদণ্ডের সমস্যা, মস্তিষ্ক জ্বর ও ফুসফুসের সমস্যা।",
            "रक्त के रोग, अधिक गर्मी से दौरे, उच्च रक्तचाप, हृदय और नेत्र रोग, रीढ़ की तकलीफ, मस्तिष्क ज्वर और फेफड़ों की समस्या।",
        ),
        "profession": (
            "You like change and rarely stay in one job for long. Power and computer sector, fire and solar industries, export-import, promotion, survey, photography, commission agency, gems and jewellery, research, teaching, writing, music, science, library work, astrology, numerology, architecture, politics, medicine (heart or eye), TV and film, electrical work, engineering and design.",
            "আপনি পরিবর্তন ভালোবাসেন, এক কাজে বেশি দিন থাকতে চান না। বিদ্যুৎ ও কম্পিউটার ক্ষেত্র, আগুন ও সৌর শিল্প, আমদানি-রপ্তানি, প্রচার, জরিপ, ফটোগ্রাফি, কমিশন এজেন্সি, রত্ন ও গয়না, গবেষণা, শিক্ষকতা, লেখালেখি, সংগীত, বিজ্ঞান, গ্রন্থাগার, জ্যোতিষ, সংখ্যাতত্ত্ব, স্থাপত্য, রাজনীতি, চিকিৎসা (হৃদ্‌রোগ বা চোখ), টিভি ও সিনেমা, বৈদ্যুতিক কাজ, ইঞ্জিনিয়ারিং ও ডিজাইন।",
            "आप बदलाव पसंद करते हैं और एक काम में लंबे समय तक नहीं टिकते। पावर और कंप्यूटर क्षेत्र, अग्नि व सौर उद्योग, आयात-निर्यात, प्रचार, सर्वेक्षण, फोटोग्राफी, कमीशन एजेंसी, रत्न-आभूषण, अनुसंधान, अध्यापन, लेखन, संगीत, विज्ञान, पुस्तकालय, ज्योतिष, अंकशास्त्र, वास्तुकला, राजनीति, चिकित्सा (हृदय या नेत्र), टीवी-फिल्म, इलेक्ट्रिकल, इंजीनियरिंग और डिजाइन।",
        ),
    },
    2: {
        "deity": ("Lord Shiva and Chandra", "শিব ও চন্দ্রদেব", "भगवान शिव और चंद्र देव"),
        "metal": ("Silver", "রূপা", "चांदी"),
        "direction": ("North-West", "উত্তর-পশ্চিম (বায়ু কোণ)", "उत्तर-पश्चिम (वायव्य)"),
        "gemstone": ("Pearl", "মুক্তা", "मोती"),
        "items": (
            "Conch, camphor, rice and curd",
            "শাঁখ, কর্পূর, চাল ও দই",
            "शंख, कपूर, चावल और दही",
        ),
        "daan": (
            "Conch, camphor, rice and curd",
            "শাঁখ, কর্পূর, চাল ও দই",
            "शंख, कपूर, चावल और दही",
        ),
        "health": (
            "Stomach trouble, uterus, chest or breast complaints, nervous system, kidneys, the left eye, mouth ulcers and watery eyes.",
            "পেটের সমস্যা, জরায়ু, বুক বা স্তনের সমস্যা, স্নায়ুতন্ত্র, কিডনি, বাঁ চোখ, মুখের ঘা ও চোখ দিয়ে জল পড়া।",
            "पेट की समस्या, गर्भाशय, छाती या स्तन की तकलीफ, तंत्रिका तंत्र, किडनी, बाईं आंख, मुंह के छाले और आंखों से पानी आना।",
        ),
        "profession": (
            "Journalism, teaching, literature, music, arts, acting, petroleum, chemicals, water transport, sea food, dairy, pharmacy, dentistry, medicine, nursing, politics, hospitality, consultancy, radio and television, lab work, banking, book-keeping, secretarial work, pearls and gems, computers, management, luxury goods, cosmetics, perfume, food, hotels, farm supplies, construction, travel agency and export-import.",
            "সাংবাদিকতা, শিক্ষকতা, সাহিত্য, সংগীত, শিল্পকলা, অভিনয়, পেট্রোলিয়াম, রাসায়নিক, জলপরিবহণ, সামুদ্রিক খাদ্য, দুগ্ধজাত ব্যবসা, ওষুধ, দন্তচিকিৎসা, চিকিৎসা, নার্সিং, রাজনীতি, আতিথেয়তা, পরামর্শ, রেডিও ও টেলিভিশন, ল্যাবের কাজ, ব্যাংকিং, হিসাবরক্ষণ, সচিবের কাজ, মুক্তা ও রত্ন, কম্পিউটার, ম্যানেজমেন্ট, বিলাসদ্রব্য, প্রসাধনী, সুগন্ধি, খাদ্য, হোটেল, কৃষি সরবরাহ, নির্মাণ, ট্রাভেল এজেন্সি ও আমদানি-রপ্তানি।",
            "पत्रकारिता, अध्यापन, साहित्य, संगीत, कला, अभिनय, पेट्रोलियम, रसायन, जल परिवहन, सी-फूड, डेयरी, केमिस्ट, दंत चिकित्सा, चिकित्सा, नर्सिंग, राजनीति, आतिथ्य, परामर्श, रेडियो-टेलीविजन, लैब कार्य, बैंकिंग, बहीखाता, सचिव कार्य, मोती-रत्न, कंप्यूटर, प्रबंधन, विलासिता की वस्तुएं, सौंदर्य प्रसाधन, इत्र, खाद्य, होटल, कृषि आपूर्ति, निर्माण, ट्रैवल एजेंसी और आयात-निर्यात।",
        ),
    },
    3: {
        "deity": ("Lord Vishnu and Guru", "ভগবান বিষ্ণু ও গুরু", "भगवान विष्णु और गुरु"),
        "metal": ("Gold", "সোনা", "सोना"),
        "direction": ("North-East", "উত্তর-পূর্ব (ঈশান কোণ)", "उत्तर-पूर्व (ईशान)"),
        "gemstone": (
            "Topaz (pukhraj), zircon or amethyst",
            "পোখরাজ, জারকন বা অ্যামেথিস্ট",
            "पुखराज, जिरकॉन या एमेथिस्ट",
        ),
        "items": (
            "Turmeric, books, chana dal and ghee",
            "হলুদ, বই, ছোলার ডাল ও ঘি",
            "हल्दी, पुस्तक, चना दाल और घी",
        ),
        "daan": (
            "Gold, topaz, peas, yellow things, yellow cloth and yellow flowers",
            "সোনা, পোখরাজ, মটর, হলুদ জিনিস, হলুদ কাপড় ও হলুদ ফুল",
            "सोना, पुखराज, मटर, पीली वस्तुएं, पीले कपड़े और पीले फूल",
        ),
        "health": (
            "Arthritis and joint pain, skin inflammation, eczema and allergy, asthma, liver, stomach and digestion, acidity and gas, jaundice, piles, hernia, paralysis, overweight and breathing trouble.",
            "বাত ও গাঁটের ব্যথা, ত্বকের প্রদাহ, একজিমা ও অ্যালার্জি, হাঁপানি, লিভার, পেট ও হজম, অম্বল ও গ্যাস, জন্ডিস, অর্শ, হার্নিয়া, পক্ষাঘাত, স্থূলতা ও শ্বাসকষ্ট।",
            "गठिया व जोड़ों का दर्द, त्वचा की सूजन, एक्जिमा व एलर्जी, दमा, यकृत, पेट व पाचन, एसिडिटी व गैस, पीलिया, बवासीर, हर्निया, पक्षाघात, मोटापा और सांस की तकलीफ।",
        ),
        "profession": (
            "Banking, accounts, chartered accountancy, finance, shares, insurance, teaching, coaching and colleges, writing, music, arts, architecture, sales, toys, sports goods, advisory work, design, advertising, cloth and book shops, hotels, administration, judiciary and law, civil service, diplomacy, philosophy, religion, police, navy and air force, medicine, nursing, ministry and spiritual work.",
            "ব্যাংকিং, হিসাব, চার্টার্ড অ্যাকাউন্ট্যান্সি, ফিনান্স, শেয়ার, বিমা, শিক্ষকতা, কোচিং ও কলেজ, লেখালেখি, সংগীত, শিল্পকলা, স্থাপত্য, বিক্রয়, খেলনা, খেলার সামগ্রী, উপদেষ্টার কাজ, ডিজাইন, বিজ্ঞাপন, কাপড় ও বইয়ের দোকান, হোটেল, প্রশাসন, বিচার ও আইন, সিভিল সার্ভিস, কূটনীতি, দর্শন, ধর্ম, পুলিশ, নৌ ও বিমান বাহিনী, চিকিৎসা, নার্সিং, মন্ত্রিত্ব ও আধ্যাত্মিক কাজ।",
            "बैंकिंग, लेखा, चार्टर्ड अकाउंटेंसी, वित्त, शेयर, बीमा, अध्यापन, कोचिंग व कॉलेज, लेखन, संगीत, कला, वास्तुकला, बिक्री, खिलौने, खेल सामग्री, सलाहकार सेवा, डिजाइन, विज्ञापन, कपड़े व किताबों की दुकान, होटल, प्रशासन, न्याय व कानून, सिविल सेवा, कूटनीति, दर्शन, धर्म, पुलिस, नौसेना व वायु सेना, चिकित्सा, नर्सिंग, मंत्री पद और आध्यात्मिक कार्य।",
        ),
    },
    4: {
        "deity": ("Goddess Saraswati", "মা সরস্বতী", "माँ सरस्वती"),
        "metal": ("Lead", "সিসা", "सीसा"),
        "direction": ("South-West", "দক্ষিণ-পশ্চিম (নৈঋত কোণ)", "दक्षिण-पश्चिम (नैऋत्य)"),
        "gemstone": (
            "Hessonite (gomed) or black agate",
            "গোমেদ বা কালো আকিক",
            "गोमेद या काला हकीक",
        ),
        "items": (
            "Blanket, oil, sesame and urad",
            "কম্বল, তেল, তিল ও মাষকলাই",
            "कंबल, तेल, तिल और उड़द",
        ),
        "daan": (
            "Lead, hessonite, seven kinds of grain, coconut and blue or blue-black cloth",
            "সিসা, গোমেদ, সাত রকম শস্য, নারকেল ও নীল বা নীল-কালো কাপড়",
            "सीसा, गोमेद, सप्तधान्य, नारियल और नीला या नीला-काला कपड़ा",
        ),
        "health": (
            "Skin allergy, lung trouble, tuberculosis, anaemia, bone weakness, swelling, back pain, headache, kidney and bladder, low mood and mental strain, stomach trouble and acidity.",
            "ত্বকের অ্যালার্জি, ফুসফুসের সমস্যা, যক্ষ্মা, রক্তাল্পতা, হাড়ের দুর্বলতা, ফোলা, পিঠে ব্যথা, মাথাব্যথা, কিডনি ও মূত্রাশয়, বিষণ্নতা ও মানসিক চাপ, পেটের রোগ ও অম্বল।",
            "त्वचा की एलर्जी, फेफड़ों की तकलीफ, तपेदिक, एनीमिया, हड्डियों की कमजोरी, सूजन, पीठ दर्द, सिरदर्द, किडनी व मूत्राशय, अवसाद व मानसिक तनाव, पेट के रोग और एसिडिटी।",
        ),
        "profession": (
            "Engineering, science, law, new technology, mechanical and electrical work, building contracts, accounts, computers, design, teaching, architecture, store keeping, farming, tailoring, technician work, hotel management, stock exchange, forest service, manufacturing, politics, cement, railways, mining, leather goods, pharmaceuticals, transport, automobiles, gas agency, tobacco, metaphysics and photography.",
            "ইঞ্জিনিয়ারিং, বিজ্ঞান, আইন, নতুন প্রযুক্তি, যান্ত্রিক ও বৈদ্যুতিক কাজ, নির্মাণ ঠিকাদারি, হিসাব, কম্পিউটার, ডিজাইন, শিক্ষকতা, স্থাপত্য, স্টোর কিপিং, কৃষি, দর্জির কাজ, টেকনিশিয়ান, হোটেল ম্যানেজমেন্ট, স্টক এক্সচেঞ্জ, বন বিভাগ, উৎপাদন, রাজনীতি, সিমেন্ট, রেল, খনি, চামড়ার সামগ্রী, ওষুধ শিল্প, পরিবহণ, অটোমোবাইল, গ্যাস এজেন্সি, তামাক, অধিবিদ্যা ও ফটোগ্রাফি।",
            "इंजीनियरिंग, विज्ञान, वकालत, नई तकनीक, मैकेनिकल व इलेक्ट्रिकल कार्य, भवन निर्माण ठेकेदारी, लेखा, कंप्यूटर, डिजाइन, अध्यापन, वास्तुकला, स्टोर कीपिंग, खेती, दर्जी कार्य, तकनीशियन, होटल प्रबंधन, स्टॉक एक्सचेंज, वन सेवा, निर्माण उद्योग, राजनीति, सीमेंट, रेलवे, खनन, चमड़े का सामान, फार्मा, ट्रांसपोर्ट, ऑटोमोबाइल, गैस एजेंसी, तंबाकू, मेटाफिजिक्स और फोटोग्राफी।",
        ),
    },
    5: {
        "deity": ("Lakshmi-Narayan", "লক্ষ্মী-নারায়ণ", "लक्ष्मी-नारायण"),
        "metal": ("Gold, brass, bronze", "সোনা, পিতল, কাঁসা", "सोना, पीतल, कांसा"),
        "direction": ("North", "উত্তর", "उत्तर"),
        "gemstone": ("Emerald", "পান্না", "पन्ना"),
        "items": (
            "Whole moong, musk, green cloth and ghee",
            "গোটা মুগ, কস্তুরী, সবুজ কাপড় ও ঘি",
            "साबुत मूंग, कस्तूरी, हरा वस्त्र और घी",
        ),
        "daan": (
            "Bronze and bronze vessels, emerald, whole green moong, green cloth and green vegetables",
            "কাঁসা ও কাঁসার বাসন, পান্না, গোটা সবুজ মুগ, সবুজ কাপড় ও সবুজ সবজি",
            "कांसा और कांसे के बर्तन, पन्ना, साबुत हरी मूंग, हरे कपड़े और हरी सब्जियां",
        ),
        "health": (
            "Nerve disorders and nervous breakdown, paralysis, lung and breathing trouble, illness from a change of diet, brain, kidneys, tongue, skin, thyroid and throat.",
            "স্নায়ুর রোগ ও স্নায়বিক বিপর্যয়, পক্ষাঘাত, ফুসফুস ও শ্বাসের সমস্যা, খাদ্যাভ্যাস বদলে অসুখ, মস্তিষ্ক, কিডনি, জিভ, ত্বক, থাইরয়েড ও গলার সমস্যা।",
            "तंत्रिका विकार व नर्वस ब्रेकडाउन, पक्षाघात, फेफड़ों व सांस की समस्या, आहार बदलने से बीमारी, मस्तिष्क, किडनी, जीभ, त्वचा, थायरॉयड और गले की समस्या।",
        ),
        "profession": (
            "Any work with the public or trade, and work of the mind rather than hard labour. Public relations, sales, management in transport and tourism, entertainment, sports events, acting and film, commission business without investment, contract work, paper trade, newspaper reporting, communication, banking, insurance and mathematics.",
            "মানুষ বা ব্যবসার সঙ্গে যুক্ত যেকোনো কাজ, আর শারীরিক পরিশ্রমের বদলে বুদ্ধির কাজ। জনসংযোগ, বিক্রয়, পরিবহণ ও পর্যটনে ম্যানেজমেন্ট, বিনোদন, খেলার আয়োজন, অভিনয় ও সিনেমা, বিনা পুঁজির কমিশন ব্যবসা, চুক্তিভিত্তিক কাজ, কাগজের ব্যবসা, সংবাদপত্রের রিপোর্টার, যোগাযোগ, ব্যাংকিং, বিমা ও গণিত।",
            "जनता या व्यापार से जुड़ा कोई भी काम, और शारीरिक श्रम की जगह बुद्धि का काम। जनसंपर्क, सेल्स, परिवहन व पर्यटन में प्रबंधन, मनोरंजन, खेल आयोजन, अभिनय व फिल्म, बिना निवेश का कमीशन व्यवसाय, अनुबंध कार्य, कागज का व्यवसाय, समाचार पत्र रिपोर्टर, संचार, बैंकिंग, बीमा और गणित।",
        ),
    },
    6: {
        "deity": ("Goddess Lakshmi", "মা লক্ষ্মী", "माँ लक्ष्मी"),
        "metal": ("Platinum", "প্লাটিনাম", "प्लेटिनम"),
        "direction": ("South-East", "দক্ষিণ-পূর্ব (অগ্নি কোণ)", "दक्षिण-पूर्व (आग्नेय)"),
        "gemstone": ("Diamond, opal or zircon", "হীরা, ওপাল বা জারকন", "हीरा, ओपल या जरकन"),
        "items": (
            "Sugar candy, curd-rice, white cloth and milk",
            "মিছরি, দই-ভাত, সাদা কাপড় ও দুধ",
            "मिश्री, दही-चावल, श्वेत वस्त्र और दूध",
        ),
        "daan": (
            "Sugar candy, curd-rice, white cloth and milk",
            "মিছরি, দই-ভাত, সাদা কাপড় ও দুধ",
            "मिश्री, दही-चावल, श्वेत वस्त्र और दूध",
        ),
        "health": (
            "Heart trouble, throat, kidneys, neck, nose, lungs and chest, blood disorders, uterus and breast complaints in women, urinary infection, teeth, sciatica and influenza.",
            "হৃদ্‌রোগ, গলা, কিডনি, ঘাড়, নাক, ফুসফুস ও বুক, রক্তের সমস্যা, মহিলাদের জরায়ু ও স্তনের সমস্যা, মূত্রনালির সংক্রমণ, দাঁত, সায়াটিকা ও ইনফ্লুয়েঞ্জা।",
            "हृदय की समस्या, गला, किडनी, गर्दन, नाक, फेफड़े व छाती, रक्त की समस्या, महिलाओं में गर्भाशय व स्तन की तकलीफ, मूत्र संक्रमण, दांत, साइटिका और इन्फ्लूएंजा।",
        ),
        "profession": (
            "Luxury goods, warehousing, hotels, clubs, apartments and parks, zoology, mining, sailing, irrigation, fashion, acting, photography, film, TV and media, music schools, writing, restaurants and catering, interior design, architecture, jewellery, foreign currency, food production, bakery, dairy, farming, social work, watch repair, fine arts, perfume, flooring, brokerage, fancy stores, flowers, beauty parlours, paint and cosmetics.",
            "বিলাসদ্রব্য, গুদামজাতকরণ, হোটেল, ক্লাব, অ্যাপার্টমেন্ট ও পার্ক, প্রাণিবিদ্যা, খনি, নৌচালনা, সেচ, ফ্যাশন, অভিনয়, ফটোগ্রাফি, সিনেমা, টিভি ও মিডিয়া, সংগীত বিদ্যালয়, লেখালেখি, রেস্তোরাঁ ও ক্যাটারিং, ইন্টিরিয়র ডিজাইন, স্থাপত্য, গয়না, বৈদেশিক মুদ্রা, খাদ্য উৎপাদন, বেকারি, দুগ্ধ ব্যবসা, কৃষি, সমাজসেবা, ঘড়ি মেরামত, চারুকলা, সুগন্ধি, মেঝের কাজ, ব্রোকারেজ, ফ্যান্সি স্টোর, ফুল, বিউটি পার্লার, রং ও প্রসাধনী।",
            "विलासिता की वस्तुएं, वेयरहाउसिंग, होटल, क्लब, अपार्टमेंट व पार्क, प्राणीशास्त्र, खनन, नौकायन, सिंचाई, फैशन, अभिनय, फोटोग्राफी, फिल्म, टीवी व मीडिया, संगीत विद्यालय, लेखन, रेस्तरां व कैटरिंग, इंटीरियर डिजाइन, वास्तुकला, आभूषण, विदेशी मुद्रा, खाद्य उत्पादन, बेकरी, डेयरी, कृषि, सामाजिक कार्य, घड़ी सुधार, ललित कला, इत्र, फ्लोरिंग, ब्रोकरेज, फैंसी स्टोर, फूल, ब्यूटी पार्लर, पेंट और सौंदर्य प्रसाधन।",
        ),
    },
    7: {
        "deity": ("Lord Ganesha", "ভগবান গণেশ", "भगवान गणेश"),
        "metal": ("Mixed metal", "মিশ্র ধাতু", "मिश्रित धातु"),
        "direction": ("South-West", "দক্ষিণ-পশ্চিম (নৈঋত কোণ)", "दक्षिण-पश्चिम (नैऋत्य)"),
        "gemstone": ("Cat's eye", "ক্যাটস আই (বৈদূর্যমণি)", "लहसुनिया"),
        "items": (
            "Two-coloured blanket, black and white sesame, musk and a flag",
            "দুই রঙের কম্বল, কালো ও সাদা তিল, কস্তুরী ও পতাকা",
            "दोरंगा कंबल, काले-सफेद तिल, कस्तूरी और ध्वजा",
        ),
        "daan": (
            "Two-coloured blanket, black and white sesame, musk and a flag",
            "দুই রঙের কম্বল, কালো ও সাদা তিল, কস্তুরী ও পতাকা",
            "दोरंगा कंबल, काले-सफेद तिल, कस्तूरी और ध्वजा",
        ),
        "health": (
            "Skin allergy, rash and itching, pox, irritability and mental strain, sweating, epidemics and cholera, worms, poisonous bites, kidneys, miscarriage, bad dreams, gas, loose motion and stomach pain.",
            "ত্বকের অ্যালার্জি, ফুসকুড়ি ও চুলকানি, বসন্ত, খিটখিটে মেজাজ ও মানসিক চাপ, ঘামের সমস্যা, মহামারি ও কলেরা, কৃমি, বিষাক্ত কামড়, কিডনি, গর্ভপাত, দুঃস্বপ্ন, গ্যাস, পেট খারাপ ও পেটব্যথা।",
            "त्वचा की एलर्जी, रैशेज व खुजली, चेचक, चिड़चिड़ापन व मानसिक तनाव, पसीने की समस्या, महामारी व हैजा, कीड़ों के रोग, जहरीले काटने, किडनी, गर्भपात, बुरे सपने, गैस, दस्त और पेट दर्द।",
        ),
        "profession": (
            "Diplomacy, arts, music, cinema, photo studio, film, poetry, writing, advisory work, philosophy, counselling, detective and secret services, driving, rubber, archaeology, medicine, liquids, hospitals, nursing, occult science and astrology.",
            "কূটনীতি, শিল্পকলা, সংগীত, সিনেমা হল, ফটো স্টুডিও, চলচ্চিত্র, কবিতা, লেখালেখি, উপদেষ্টার কাজ, দর্শন, কাউন্সেলিং, গোয়েন্দা ও গুপ্ত সেবা, গাড়ি চালানো, রাবার, প্রত্নতত্ত্ব, চিকিৎসা, তরল পদার্থের ব্যবসা, হাসপাতাল, নার্সিং, গুপ্তবিদ্যা ও জ্যোতিষ।",
            "राजदूत कार्य, कला, संगीत, सिनेमा हॉल, फोटो स्टूडियो, फिल्म, कविता, लेखन, सलाहकार, दर्शन, काउंसलिंग, जासूसी व गुप्त सेवाएं, ड्राइविंग, रबर, पुरातत्व, चिकित्सा, तरल पदार्थ, अस्पताल, नर्सिंग, गुह्य विज्ञान और ज्योतिष।",
        ),
    },
    8: {
        "deity": ("Lord Bhairav and Shani Dev", "ভৈরব ও শনি দেব", "भैरव और शनि देव"),
        "metal": ("Iron", "লোহা", "लोहा"),
        "direction": ("West", "পশ্চিম", "पश्चिम"),
        "gemstone": ("Blue sapphire", "নীলা", "नीलम"),
        "items": (
            "Khadga (sword), mustard, black sesame and black cloth",
            "খড়্গ, সর্ষে, কালো তিল ও কালো কাপড়",
            "खड्ग, सरसों, काला तिल और काला वस्त्र",
        ),
        "daan": (
            "Give to the elderly and the disabled, and feed crows and dogs",
            "বয়স্ক ও প্রতিবন্ধীদের দান করুন, কাক ও কুকুরকে খাওয়ান",
            "बुजुर्गों और दिव्यांगों को दान दें, कौवों और कुत्तों को भोजन कराएं",
        ),
        "health": (
            "Nerve trouble, legs and varicose veins, piles, teeth, liver, bile and intestines, anaemia, stomach pain, gastric trouble, skin, bones, hair and gout.",
            "স্নায়ুর সমস্যা, পা ও ভেরিকোজ শিরা, অর্শ, দাঁত, লিভার, পিত্ত ও অন্ত্র, রক্তাল্পতা, পেটব্যথা, গ্যাসের সমস্যা, ত্বক, হাড়, চুল ও গেঁটে বাত।",
            "तंत्रिका रोग, पैरों की समस्या व वैरिकोज वेन्स, बवासीर, दांत, यकृत, पित्त व आंतें, एनीमिया, पेट दर्द, गैस, त्वचा, हड्डी, बाल और गठिया।",
        ),
        "profession": (
            "Good at chemistry, physics, medicine and mathematics, with a feel for occult matters. Commerce, management, chartered accountancy, law, real estate, mining, timber, oil and fuel, farming, iron, steel and brass, bricks, cement, sanitary work, coal, poultry, fertiliser and pesticide, gas agency, printing, publishing, engineering, science, social work and public speaking.",
            "রসায়ন, পদার্থবিদ্যা, চিকিৎসা ও গণিতে দক্ষ, গুপ্তবিদ্যার বোধও থাকে। বাণিজ্য, ম্যানেজমেন্ট, চার্টার্ড অ্যাকাউন্ট্যান্সি, আইন, রিয়েল এস্টেট, খনি, কাঠ, তেল ও জ্বালানি, কৃষি, লোহা, ইস্পাত ও পিতল, ইট, সিমেন্ট, স্যানিটারি কাজ, কয়লা, পোলট্রি, সার ও কীটনাশক, গ্যাস এজেন্সি, ছাপাখানা, প্রকাশনা, ইঞ্জিনিয়ারিং, বিজ্ঞান, সমাজসেবা ও জনবক্তৃতা।",
            "रसायन, भौतिकी, चिकित्सा और गणित में निपुण, तांत्रिक विषयों की समझ। वाणिज्य, प्रबंधन, सीए, वकालत, रियल एस्टेट, खनन, लकड़ी, तेल व ईंधन, कृषि, लोहा, स्टील व पीतल, ईंट, सीमेंट, सेनेटरी कार्य, कोयला, मुर्गी पालन, उर्वरक व कीटनाशक, गैस एजेंसी, प्रिंटिंग, प्रकाशन, इंजीनियरिंग, विज्ञान, सामाजिक कार्य और जन वक्ता।",
        ),
    },
    9: {
        "deity": ("Lord Hanuman", "হনুমানজি", "हनुमान जी"),
        "metal": ("Copper", "তামা", "तांबा"),
        "direction": ("South", "দক্ষিণ", "दक्षिण"),
        "gemstone": ("Red coral or agate", "লাল প্রবাল বা আকিক", "मूंगा या हकीक"),
        "items": (
            "Red cloth, saffron, red sandalwood, sindoor, masoor dal, ghee and jaggery",
            "লাল কাপড়, জাফরান, রক্তচন্দন, সিঁদুর, মসুর ডাল, ঘি ও গুড়",
            "लाल वस्त्र, केसर, लाल चंदन, सिंदूर, मसूर दाल, घी और गुड़",
        ),
        "daan": (
            "Red masoor dal, red cloth, jaggery, sindoor and red flowers",
            "লাল মসুর ডাল, লাল কাপড়, গুড়, সিঁদুর ও লাল ফুল",
            "लाल मसूर दाल, लाल कपड़े, गुड़, सिंदूर और लाल फूल",
        ),
        "health": (
            "Heart trouble, fevers, kidneys and urinary infection, burns, injuries, fractures and accidents, blood poisoning, surgery, cuts and bleeding, and ulcers.",
            "হৃদ্‌রোগ, জ্বর, কিডনি ও মূত্রনালির সংক্রমণ, পোড়া, আঘাত, হাড় ভাঙা ও দুর্ঘটনা, রক্তে বিষক্রিয়া, অস্ত্রোপচার, কাটাছেঁড়া ও রক্তপাত, এবং আলসার।",
            "हृदय रोग, बुखार, किडनी व मूत्र संक्रमण, आग से घाव, चोट, फ्रैक्चर व दुर्घटना, रक्त विष, सर्जरी, कटना-छिलना व रक्तस्राव, और अल्सर।",
        ),
        "profession": (
            "Police, army and security, politics, medicine and surgery, pharmacy, iron and steel, civil, mechanical and electrical work, film, photography, law, teaching and lecturing, art, writing, acting, painting, design, preaching, publishing, entertainment, direction, restaurants, tourism, contracts, electronics, sports, metals, food trade, schools, plywood, hardware, chemicals and gas agency.",
            "পুলিশ, সেনা ও নিরাপত্তা, রাজনীতি, চিকিৎসা ও সার্জারি, ওষুধ, লোহা ও ইস্পাত, সিভিল, যান্ত্রিক ও বৈদ্যুতিক কাজ, সিনেমা, ফটোগ্রাফি, আইন, শিক্ষকতা ও অধ্যাপনা, শিল্প, লেখালেখি, অভিনয়, চিত্রকলা, ডিজাইন, ধর্মপ্রচার, প্রকাশনা, বিনোদন, পরিচালনা, রেস্তোরাঁ, পর্যটন, চুক্তির কাজ, ইলেকট্রনিক্স, খেলাধুলা, ধাতু, খাদ্য ব্যবসা, স্কুল, প্লাইউড, হার্ডওয়্যার, রাসায়নিক ও গ্যাস এজেন্সি।",
            "पुलिस, सेना व सुरक्षा, राजनीति, चिकित्सा व सर्जरी, केमिस्ट, लोहा-इस्पात, सिविल, मैकेनिकल व इलेक्ट्रिकल कार्य, फिल्म, फोटोग्राफी, वकालत, अध्यापन व व्याख्याता, कला, लेखन, अभिनय, चित्रकारी, डिजाइन, धर्म प्रचार, प्रकाशन, मनोरंजन, निर्देशन, रेस्तरां, पर्यटन, अनुबंध, इलेक्ट्रॉनिक्स, खेल, धातु, खाद्य व्यवसाय, स्कूल, प्लाईवुड, हार्डवेयर, रसायन और गैस एजेंसी।",
        ),
    },
}

YEAR_TEXT: dict[int, T] = {
    1: (
        "Troubles that ran for years begin to ease. You feel lucky, and officers and government people help you. Health of mind and body improves. Planned work in job or business brings big success, and important good changes arrive. New contacts will help later. An excellent year for study, writing, competitive exams, starting a business or buying machinery.",
        "কয়েক বছরের পুরোনো সমস্যা কমতে শুরু করে। নিজেকে ভাগ্যবান মনে হয়, অফিসার ও সরকারি মানুষের সাহায্য মেলে। শরীর ও মনের স্বাস্থ্য ভালো হয়। চাকরি বা ব্যবসায় পরিকল্পনা করে কাজ করলে বড় সাফল্য আসে, জীবনে ভালো ও গুরুত্বপূর্ণ বদল আসে। নতুন পরিচয় পরে কাজে লাগে। পড়াশোনা, লেখালেখি, প্রতিযোগিতামূলক পরীক্ষা, নতুন ব্যবসা শুরু বা যন্ত্রপাতি কেনার জন্য চমৎকার বছর।",
        "कई वर्षों की परेशानियां कम होने लगती हैं। आप भाग्यशाली महसूस करते हैं, अधिकारियों और सरकारी लोगों से मदद मिलती है। मन और शरीर का स्वास्थ्य सुधरता है। नौकरी या व्यापार में योजना से काम करने पर बड़ी सफलता मिलती है और जीवन में अच्छे बदलाव आते हैं। नए संपर्क आगे काम आते हैं। पढ़ाई, लेखन, प्रतियोगी परीक्षा, नया व्यापार या मशीन खरीदने के लिए उत्तम वर्ष।",
    ),
    2: (
        "Your personal charm grows and you make new friends who help later. Worry and tension ease. You become more practical, though feelings stay strong. Gains from property and a new house or flat are possible. Patience and good planning improve your life.",
        "ব্যক্তিগত আকর্ষণ বাড়ে, এমন নতুন বন্ধু হয় যারা পরে সাহায্য করে। চিন্তা ও চাপ কমে। আবেগ থাকলেও আপনি আরও বাস্তববাদী হন। জমি-বাড়ি থেকে লাভ এবং নতুন বাড়ি বা ফ্ল্যাট পাওয়ার যোগ থাকে। ধৈর্য ও ভালো পরিকল্পনায় জীবনের অবস্থা ভালো হয়।",
        "व्यक्तिगत आकर्षण बढ़ता है और ऐसे नए मित्र बनते हैं जो आगे मदद करते हैं। चिंता और तनाव कम होता है। भावुकता के साथ आप अधिक व्यावहारिक बनते हैं। संपत्ति से लाभ और नया घर या फ्लैट मिलने का योग है। धैर्य और अच्छी योजना से जीवन की स्थिति सुधरती है।",
    ),
    3: (
        "Knowledge and practical wisdom grow. It is time to finish old, stuck projects. Money, respect and fame come to you. Especially good for writers and speakers. A good time for promotion and for starting a new business. Business people should be careful before signing papers and contracts.",
        "জ্ঞান ও বাস্তব বুদ্ধি বাড়ে। আটকে থাকা পুরোনো কাজ শেষ করার সময়। অর্থলাভ, সম্মান ও খ্যাতি আসে। লেখক ও বক্তাদের জন্য বিশেষ শুভ। চাকরিতে পদোন্নতি ও নতুন ব্যবসা শুরুর জন্য ভালো সময়। তবে ব্যবসায়ীরা কাগজপত্র বা চুক্তিতে সই করার আগে সাবধান থাকুন।",
        "ज्ञान और व्यावहारिक बुद्धि बढ़ती है। रुके हुए पुराने काम पूरे करने का समय है। धन लाभ, मान-सम्मान और प्रसिद्धि मिलती है। लेखकों और वक्ताओं के लिए विशेष शुभ। नौकरी में प्रमोशन और नया व्यवसाय शुरू करने के लिए अच्छा समय। व्यवसायी कागजात या अनुबंध पर हस्ताक्षर से पहले सतर्क रहें।",
    ),
    4: (
        "You meet difficulties and obstacles, but success comes in the end. Money becomes steadier and sources of income grow. Buying a new house or property is possible. Very good for marriage, or for a partner or child coming into your life. Also good for travel and for spiritual or religious work.",
        "বাধা ও কষ্ট পেরিয়ে শেষে সাফল্য আসে। আর্থিক স্থিরতা বাড়ে, আয়ের উৎস বাড়ে। নতুন বাড়ি বা সম্পত্তি কেনার যোগ তৈরি হয়। বিয়ে, জীবনসঙ্গী বা সন্তান লাভের জন্য খুব শুভ বছর। ভ্রমণ এবং আধ্যাত্মিক বা ধর্মীয় কাজের জন্যও ভালো।",
        "कठिनाइयों और बाधाओं के बाद अंत में सफलता मिलती है। आर्थिक स्थिरता और आय के स्रोत बढ़ते हैं। नया घर या संपत्ति खरीदने का योग बनता है। विवाह, जीवनसाथी या संतान प्राप्ति के लिए बहुत शुभ वर्ष। यात्रा और आध्यात्मिक या धार्मिक कार्यों के लिए भी उत्तम।",
    ),
    5: (
        "A year of success, steady money and a wider circle of friends. Very good for business people, partnerships and foreign travel. A memorable year for people in media, communication, writing, arts, acting and journalism. A good time to enter competitions and take a calculated risk.",
        "সাফল্য, আর্থিক স্থিরতা ও বন্ধুর সংখ্যা বাড়ার বছর। ব্যবসায়ী, পার্টনারশিপ ও বিদেশ যাত্রার জন্য খুব ভালো সময়। মিডিয়া, যোগাযোগ, লেখালেখি, শিল্প, অভিনয় ও সাংবাদিকতার মানুষদের জন্য স্মরণীয় বছর। প্রতিযোগিতায় অংশ নেওয়া ও ঝুঁকি নেওয়ার জন্য অনুকূল সময়।",
        "सफलता, आर्थिक स्थिरता और मित्रों का दायरा बढ़ने का वर्ष। व्यवसायियों, पार्टनरशिप और विदेश यात्रा के लिए बहुत अच्छा समय। मीडिया, संचार, लेखन, कला, अभिनय और पत्रकारिता से जुड़े लोगों के लिए यादगार वर्ष। प्रतियोगिता में भाग लेने और जोखिम उठाने के लिए अनुकूल समय।",
    ),
    6: (
        "Family bonds grow sweeter and troubles at home end. The best year for romance, love and having a child. Special gains for interior designers, artists, musicians, film makers, jewellers and perfume traders. You spend on decoration, fun and comforts. The jobless find work, and a pay rise or unexpected money is possible.",
        "পারিবারিক সম্পর্ক মধুর হয়, ঘরের অশান্তি কাটে। রোমান্স, প্রেম ও সন্তান লাভের জন্য উত্তম বছর। ইন্টিরিয়র ডিজাইনার, শিল্পী, সংগীতজ্ঞ, চলচ্চিত্র নির্মাতা, গয়না ও সুগন্ধি ব্যবসায়ীদের বিশেষ লাভ। সাজসজ্জা, বিনোদন ও আরামের জিনিসে খরচ হয়। বেকারদের চাকরি মেলে, বেতন বৃদ্ধি বা হঠাৎ অর্থলাভের যোগ থাকে।",
        "पारिवारिक संबंध मधुर होते हैं और घरेलू परेशानियां दूर होती हैं। रोमांस, प्रेम और संतान प्राप्ति के लिए उत्तम वर्ष। इंटीरियर डिजाइनर, कलाकार, संगीतकार, फिल्म निर्माता, ज्वैलर्स और इत्र व्यापारियों को विशेष लाभ। सजावट, मनोरंजन और आराम की चीजों पर खर्च होता है। बेरोजगारों को नौकरी, वेतन वृद्धि या अप्रत्याशित धन लाभ का योग है।",
    ),
    7: (
        "Some misunderstandings, confusion or business trouble (more work, less profit) can come. Yet court cases go your way. An excellent year for healers, astrologers and people in occult work. Be careful in love so your name is not harmed. Patience and hope remove every obstacle.",
        "কিছু ভুল বোঝাবুঝি, মানসিক দ্বিধা বা ব্যবসায় অসুবিধা (কাজ বেশি, লাভ কম) আসতে পারে। তবে কোর্ট-কাছারির মামলায় সাফল্য মেলে। হিলার, জ্যোতিষী ও গুপ্তবিদ্যার মানুষদের জন্য দারুণ বছর। প্রেমে সাবধান থাকুন, যাতে বদনাম না হয়। ধৈর্য ও আশা রাখলে সব বাধা কেটে যায়।",
        "कुछ गलतफहमियां, मानसिक उलझन या व्यापार में कठिनाई (काम ज्यादा, मुनाफा कम) आ सकती है। फिर भी कोर्ट-कचहरी के मामलों में सफलता मिलती है। हीलर्स, ज्योतिषियों और गुप्त विद्या से जुड़े लोगों के लिए बेहतरीन वर्ष। प्रेम संबंधों में सावधान रहें ताकि बदनामी न हो। धैर्य और आशा से सभी बाधाएं दूर होती हैं।",
    ),
    8: (
        "Very good for politicians, social workers and the iron and steel trade. A chance to start a new venture comes. You win over enemies and in legal cases. Time to stand on your own feet and use your full ability. Health can be weaker: avoid tension and excitement, and choose food that keeps the blood clean.",
        "রাজনীতিক, সমাজকর্মী এবং লোহা-ইস্পাত শিল্পের মানুষদের জন্য খুব শুভ। নতুন উদ্যোগ শুরু করার সুযোগ আসে। শত্রু ও আইনি মামলায় জয় হয়। স্বনির্ভর হওয়া ও নিজের ক্ষমতা পুরো কাজে লাগানোর সময়। স্বাস্থ্য দুর্বল থাকতে পারে: চাপ ও উত্তেজনা এড়ান, রক্ত পরিষ্কার রাখে এমন খাবারে নজর দিন।",
        "राजनेताओं, सामाजिक कार्यकर्ताओं और लोहा-स्टील उद्योग से जुड़े लोगों के लिए बहुत शुभ। नया उद्यम शुरू करने का अवसर मिलता है। दुश्मनों और कानूनी मुकदमों में विजय होती है। आत्मनिर्भर बनने और अपनी पूरी क्षमता लगाने का समय है। स्वास्थ्य कमजोर रह सकता है: तनाव और उत्तेजना से बचें, रक्त शुद्ध रखने वाला खान-पान रखें।",
    ),
    9: (
        "A year of wishes coming true, success and good fortune. Officers and government people give special support and respect. You win in contests and competitions. Sudden big money can come from a lottery, inheritance or another source. Avoid too much doubt and stubborn perfectionism.",
        "ইচ্ছাপূরণ, সাফল্য ও সৌভাগ্যের বছর। অফিসার ও সরকারি মানুষের কাছ থেকে বিশেষ সাহায্য ও সম্মান মেলে। প্রতিযোগিতা ও লড়াইয়ে জয় হয়। লটারি, উত্তরাধিকার বা অন্য পথে হঠাৎ বড় অর্থলাভ হতে পারে। অতিরিক্ত সন্দেহ ও সবকিছু নিখুঁত করার জেদ এড়িয়ে চলুন।",
        "इच्छाओं की पूर्ति, सफलता और सौभाग्य का वर्ष। अधिकारियों और सरकारी लोगों से विशेष सहयोग और सम्मान मिलता है। प्रतियोगिता और मुकाबलों में जीत होती है। लॉटरी, विरासत या अन्य माध्यम से अचानक बड़ा धन लाभ हो सकता है। अधिक संदेह और हर चीज में परफेक्शन की जिद से बचें।",
    ),
}

WEEKDAY_NUMBER = (2, 9, 5, 3, 6, 8, 1)
"""Planet number of each weekday, Monday first."""
