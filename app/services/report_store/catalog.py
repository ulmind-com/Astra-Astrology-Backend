"""The report catalogue: default products, lookups and the shapes clients see.

Default products are inserted once, **inactive**, with suggested prices. Nothing
is sold until an admin has checked the price and switched a product on. A
product an admin has edited is never overwritten by these defaults.
"""

from __future__ import annotations

from typing import Any

from loguru import logger

from app.core.exceptions import NotFoundError
from app.models.report_store import (
    FaqItem,
    LocalizedList,
    LocalizedText,
    ReportProduct,
    ReportTemplate,
)
from app.schemas.report_store import (
    AdminReportProductOut,
    FaqOut,
    ReportProductOut,
)


def _t(en: str, bn: str, hi: str) -> LocalizedText:
    return LocalizedText(en=en, bn=bn, hi=hi)


def _l(en: list[str], bn: list[str], hi: list[str]) -> LocalizedList:
    return LocalizedList(en=en, bn=bn, hi=hi)


_COMMON_FAQ = [
    FaqItem(
        question=_t(
            "How is the report made?",
            "রিপোর্ট কীভাবে তৈরি হয়?",
            "रिपोर्ट कैसे बनती है?",
        ),
        answer=_t(
            "DivinLink's Vedic engine calculates your chart from your exact date, time and place "
            "of birth (NASA JPL ephemeris, Lahiri ayanamsa) and writes the report from our "
            "astrologers' rule books. It is not written by hand.",
            "আপনার জন্মের সঠিক তারিখ, সময় ও স্থান থেকে DivinLink-এর বৈদিক ইঞ্জিন আপনার কুণ্ডলী গণনা করে "
            "(নাসা জেপিএল এফিমেরিস, লাহিড়ী অয়নাংশ) এবং আমাদের জ্যোতিষীদের নিয়মগ্রন্থ অনুযায়ী রিপোর্ট লেখে। "
            "এটি হাতে লেখা নয়।",
            "आपके जन्म की सही तारीख, समय और स्थान से DivinLink का वैदिक इंजन आपकी कुंडली की गणना करता है "
            "(नासा जेपीएल एफ़ेमेरिस, लाहिड़ी अयनांश) और हमारे ज्योतिषियों के नियम-ग्रंथों के अनुसार रिपोर्ट लिखता है। "
            "यह हाथ से नहीं लिखी जाती।",
        ),
    ),
    FaqItem(
        question=_t(
            "When and where will I get it?",
            "রিপোর্ট কখন ও কোথায় পাব?",
            "रिपोर्ट कब और कहाँ मिलेगी?",
        ),
        answer=_t(
            "Usually within a few minutes of payment. It appears in My Reports on the website "
            "and the app, and we email you when it is ready.",
            "সাধারণত পেমেন্টের কয়েক মিনিটের মধ্যে। ওয়েবসাইট ও অ্যাপের 'আমার রিপোর্ট'-এ পাবেন, "
            "আর তৈরি হলেই আমরা ইমেল করে জানাব।",
            "आमतौर पर भुगतान के कुछ मिनटों में। यह वेबसाइट और ऐप के 'मेरी रिपोर्ट' में मिलेगी, "
            "और तैयार होते ही हम ईमेल से बताएँगे।",
        ),
    ),
    FaqItem(
        question=_t(
            "What if the report cannot be made?",
            "রিপোর্ট তৈরি না হলে কী হবে?",
            "रिपोर्ट न बन पाए तो क्या होगा?",
        ),
        answer=_t(
            "We try twice. If it still fails, the full amount is refunded to your original "
            "payment method automatically.",
            "আমরা দু'বার চেষ্টা করি। তবুও না হলে পুরো টাকা আপনার পেমেন্টের মাধ্যমেই নিজে থেকে ফেরত যায়।",
            "हम दो बार कोशिश करते हैं। फिर भी न बने तो पूरी राशि आपके भुगतान माध्यम में अपने-आप वापस हो जाती है।",
        ),
    ),
]


#: Coins a default product costs until an admin changes it (1 coin = ₹1 by default).
DEFAULT_COINS = 50


def _default_products() -> list[ReportProduct]:
    return [
        ReportProduct(
            slug="kundli-report",
            template=ReportTemplate.KUNDLI,
            title=_t("Complete Kundli Report", "সম্পূর্ণ কুণ্ডলী রিপোর্ট", "सम्पूर्ण कुंडली रिपोर्ट"),
            subtitle=_t(
                "Your whole life, chapter by chapter, from your exact birth chart",
                "আপনার সঠিক জন্মছক থেকে জীবনের প্রতিটি অধ্যায়",
                "आपकी सटीक जन्मकुंडली से जीवन का हर अध्याय",
            ),
            description=_t(
                "A detailed Vedic birth-chart report: who you are, career and money, marriage, "
                "health, the dasha you are in now and a 12-month roadmap, with every calculation "
                "behind it.",
                "বিস্তারিত বৈদিক জন্মকুণ্ডলী রিপোর্ট: আপনার স্বভাব, কর্ম ও অর্থ, বিবাহ, স্বাস্থ্য, "
                "এখন চলা দশা এবং আগামী ১২ মাসের পথনির্দেশ, সঙ্গে প্রতিটি গণনা।",
                "विस्तृत वैदिक जन्मकुंडली रिपोर्ट: आपका स्वभाव, करियर और धन, विवाह, स्वास्थ्य, "
                "अभी चल रही दशा और अगले 12 महीनों का मार्गदर्शन, साथ में हर गणना।",
            ),
            whats_inside=_l(
                [
                    "Your personality, career, wealth, marriage and health, chapter by chapter",
                    "The Mahadasha and Antardasha you are in now, with live transits",
                    "A 12-month roadmap with Sade Sati and upcoming planet changes",
                    "Lagna, Chalit, divisional (Shodashvarga) and Jaimini charts",
                    "Planet strength: Shadbala, Ashtakavarga, dignities and aspects",
                    "Remedies: Lal Kitab safeguards, mantras and gemstones",
                ],
                [
                    "আপনার স্বভাব, কর্ম, অর্থ, বিবাহ ও স্বাস্থ্য — অধ্যায় ধরে",
                    "এখন চলা মহাদশা ও অন্তর্দশা, সঙ্গে চলতি গোচর",
                    "সাড়ে সাতি ও আসন্ন গ্রহ পরিবর্তনসহ ১২ মাসের পথনির্দেশ",
                    "লগ্ন, চলিত, ষোড়শবর্গ ও জৈমিনী চার্ট",
                    "গ্রহবল: ষড়বল, অষ্টকবর্গ, অবস্থা ও দৃষ্টি",
                    "প্রতিকার: লাল কিতাবের নিয়ম, মন্ত্র ও রত্ন",
                ],
                [
                    "आपका स्वभाव, करियर, धन, विवाह और स्वास्थ्य — अध्याय दर अध्याय",
                    "अभी चल रही महादशा और अंतर्दशा, साथ में वर्तमान गोचर",
                    "साढ़े साती और आने वाले ग्रह परिवर्तनों सहित 12 महीनों का मार्गदर्शन",
                    "लग्न, चलित, षोडशवर्ग और जैमिनी चार्ट",
                    "ग्रह बल: षड्बल, अष्टकवर्ग, अवस्था और दृष्टि",
                    "उपाय: लाल किताब के नियम, मंत्र और रत्न",
                ],
            ),
            faq=list(_COMMON_FAQ),
            price_paise=79_900,
            price_coins=DEFAULT_COINS,
            sort=10,
        ),
        ReportProduct(
            slug="lal-kitab-report",
            template=ReportTemplate.LAL_KITAB,
            title=_t(
                "Lal Kitab Kundli & Varshphal Report",
                "লাল কিতাব কুণ্ডলী ও বর্ষফল রিপোর্ট",
                "लाल किताब कुंडली और वर्षफल रिपोर्ट",
            ),
            subtitle=_t(
                "The 1952 Lal Kitab reading of your chart, with its remedies",
                "১৯৫২ সালের লাল কিতাব অনুযায়ী আপনার কুণ্ডলী ও প্রতিকার",
                "1952 की लाल किताब के अनुसार आपकी कुंडली और उपाय",
            ),
            description=_t(
                "Your Lal Kitab birth chart and this year's Varshphal, read by the rules of the "
                "1952 Lal Kitab, with karmic debts and the remedies that matter most for you.",
                "১৯৫২ সালের লাল কিতাবের নিয়মে আপনার জন্মছক ও এই বছরের বর্ষফল, কর্মফল ঋণ "
                "এবং আপনার জন্য সবচেয়ে জরুরি প্রতিকার।",
                "1952 की लाल किताब के नियमों से आपकी जन्मकुंडली और इस वर्ष का वर्षफल, कर्म ऋण "
                "और आपके लिए सबसे ज़रूरी उपाय।",
            ),
            whats_inside=_l(
                [
                    "Lal Kitab birth chart (Teva) and this year's Varshphal chart",
                    "12 monthly charts for the year",
                    "Every planet's house reading: pakka ghar, sleeping and blind planets",
                    "Karmic debts (Pitri, Matri and others) with their signs",
                    "Your top remedies, with do's and don'ts",
                    "Sources and conventions used",
                ],
                [
                    "লাল কিতাব জন্মছক (টেবা) ও এই বছরের বর্ষফল ছক",
                    "বছরের ১২টি মাসিক ছক",
                    "প্রতিটি গ্রহের ঘর-বিচার: পাকা ঘর, ঘুমন্ত ও অন্ধ গ্রহ",
                    "কর্মফল ঋণ (পিতৃ, মাতৃ ইত্যাদি) ও তার লক্ষণ",
                    "আপনার প্রধান প্রতিকার, করণীয় ও বর্জনীয়",
                    "ব্যবহৃত সূত্র ও নিয়ম",
                ],
                [
                    "लाल किताब जन्मकुंडली (टेवा) और इस वर्ष का वर्षफल चार्ट",
                    "वर्ष की 12 मासिक कुंडलियाँ",
                    "हर ग्रह का भाव-विचार: पक्का घर, सोए और अंधे ग्रह",
                    "कर्म ऋण (पितृ, मातृ आदि) और उनके लक्षण",
                    "आपके प्रमुख उपाय, क्या करें और क्या न करें",
                    "प्रयुक्त स्रोत और नियम",
                ],
            ),
            faq=list(_COMMON_FAQ),
            price_paise=89_900,
            price_coins=DEFAULT_COINS,
            sort=20,
        ),
        ReportProduct(
            slug="kundli-milan-report",
            template=ReportTemplate.MILAN,
            couple=True,
            title=_t(
                "Kundli Milan (Marriage Match) Report",
                "কুণ্ডলী মিলন (বিবাহ যোটক) রিপোর্ট",
                "कुंडली मिलान (विवाह) रिपोर्ट",
            ),
            subtitle=_t(
                "36-guna matching, Manglik and every dosha, for both of you",
                "৩৬ গুণ মিলন, মাঙ্গলিক ও প্রতিটি দোষ — দুজনের জন্য",
                "36 गुण मिलान, मांगलिक और हर दोष — दोनों के लिए",
            ),
            description=_t(
                "Both birth charts side by side, Ashtakoot (36 guna) and Dashakoot matching, "
                "Manglik by house and by aspect, Nadi, Bhakoot, Vedha and Rajju doshas with their "
                "cancellations, and what the match means for your married life.",
                "দুজনের জন্মছক পাশাপাশি, অষ্টকূট (৩৬ গুণ) ও দশকূট মিলন, ঘর ও দৃষ্টি ধরে মাঙ্গলিক, "
                "নাড়ী, ভকূট, বেধ ও রজ্জু দোষ ও তাদের পরিহার, এবং বিবাহিত জীবনে এর অর্থ।",
                "दोनों की जन्मकुंडली साथ-साथ, अष्टकूट (36 गुण) और दशकूट मिलान, भाव और दृष्टि से मांगलिक, "
                "नाड़ी, भकूट, वेध और रज्जु दोष और उनका परिहार, और वैवाहिक जीवन में इसका अर्थ।",
            ),
            whats_inside=_l(
                [
                    "Both charts side by side: planets, Lagna, Chalit and Moon charts",
                    "Ashtakoot (36 guna) and Dashakoot, koota by koota",
                    "Manglik dosha for each of you, by house and by aspect",
                    "Nadi, Bhakoot, Vedha and Rajju doshas with cancellations",
                    "Current dasha of both and marriage timing",
                    "Married-life outlook and remedies",
                ],
                [
                    "দুজনের ছক পাশাপাশি: গ্রহ, লগ্ন, চলিত ও চন্দ্র ছক",
                    "অষ্টকূট (৩৬ গুণ) ও দশকূট — প্রতিটি কূট আলাদা করে",
                    "দুজনের মাঙ্গলিক দোষ — ঘর ও দৃষ্টি ধরে",
                    "নাড়ী, ভকূট, বেধ ও রজ্জু দোষ ও পরিহার",
                    "দুজনের চলতি দশা ও বিবাহের সময়",
                    "বিবাহিত জীবনের সম্ভাবনা ও প্রতিকার",
                ],
                [
                    "दोनों की कुंडली साथ-साथ: ग्रह, लग्न, चलित और चंद्र चार्ट",
                    "अष्टकूट (36 गुण) और दशकूट — हर कूट अलग से",
                    "दोनों का मांगलिक दोष — भाव और दृष्टि से",
                    "नाड़ी, भकूट, वेध और रज्जु दोष और परिहार",
                    "दोनों की चल रही दशा और विवाह का समय",
                    "वैवाहिक जीवन की संभावना और उपाय",
                ],
            ),
            faq=list(_COMMON_FAQ),
            price_paise=89_900,
            price_coins=DEFAULT_COINS,
            sort=30,
        ),
        ReportProduct(
            slug="varshphal-2027",
            template=ReportTemplate.VARSHPHAL,
            template_options={"year": 2027},
            title=_t("Varshphal 2027 Report", "বর্ষফল ২০২৭ রিপোর্ট", "वर्षफल 2027 रिपोर्ट"),
            subtitle=_t(
                "Your 2027, month by month",
                "আপনার ২০২৭ — মাস ধরে",
                "आपका 2027 — महीने दर महीने",
            ),
            description=_t(
                "Your Tajika annual charts for 2027, the Year Lord and Muntha, a month-by-month "
                "outlook from the Mudda dasha and transits, the dates Saturn, Jupiter and Rahu "
                "change sign, and remedies for the year.",
                "২০২৭ সালের তাজিক বর্ষকুণ্ডলী, বর্ষেশ ও মুন্থা, মুদ্দা দশা ও গোচর থেকে মাস ধরে ফল, "
                "শনি, বৃহস্পতি ও রাহুর রাশি পরিবর্তনের তারিখ, এবং বছরের প্রতিকার।",
                "2027 की ताजिक वर्षकुंडली, वर्षेश और मुंथा, मुद्दा दशा और गोचर से महीने दर महीने फल, "
                "शनि, बृहस्पति और राहु के राशि परिवर्तन की तारीखें, और वर्ष के उपाय।",
            ),
            whats_inside=_l(
                [
                    "Your Tajika annual chart (Varsha Pravesh), Year Lord and Muntha",
                    "Month-by-month outlook for January to December 2027",
                    "Mudda dasha periods with their dates",
                    "Saturn, Jupiter and Rahu-Ketu sign changes and Sade Sati status",
                    "Sahams for career, wealth, marriage and health",
                    "Remedies and lucky day, colour and number for the year",
                ],
                [
                    "তাজিক বর্ষকুণ্ডলী (বর্ষপ্রবেশ), বর্ষেশ ও মুন্থা",
                    "জানুয়ারি থেকে ডিসেম্বর ২০২৭ — মাস ধরে ফল",
                    "মুদ্দা দশার সময়কাল ও তারিখ",
                    "শনি, বৃহস্পতি ও রাহু-কেতুর রাশি পরিবর্তন ও সাড়ে সাতি",
                    "কর্ম, অর্থ, বিবাহ ও স্বাস্থ্যের সহম",
                    "বছরের প্রতিকার এবং শুভ দিন, রং ও সংখ্যা",
                ],
                [
                    "ताजिक वर्षकुंडली (वर्षप्रवेश), वर्षेश और मुंथा",
                    "जनवरी से दिसंबर 2027 — महीने दर महीने फल",
                    "मुद्दा दशा की अवधि और तारीखें",
                    "शनि, बृहस्पति और राहु-केतु के राशि परिवर्तन और साढ़े साती",
                    "करियर, धन, विवाह और स्वास्थ्य के सहम",
                    "वर्ष के उपाय और शुभ दिन, रंग और अंक",
                ],
            ),
            faq=list(_COMMON_FAQ),
            price_paise=89_900,
            price_coins=DEFAULT_COINS,
            sort=90,
        ),
        ReportProduct(
            slug="numerology-report",
            template=ReportTemplate.NUMEROLOGY,
            title=_t(
                "Complete Numerology Report", "সম্পূর্ণ নিউমেরোলজি রিপোর্ট", "सम्पूर्ण अंक ज्योतिष रिपोर्ट"
            ),
            subtitle=_t(
                "Name, mobile numbers, Lo Shu grid, business, vehicle & bank luck",
                "নাম, মোবাইল নম্বর, লো শু গ্রিড, ব্যবসা, গাড়ি ও ব্যাংকের সম্পূর্ণ সংখ্যাতত্ত্ব",
                "नाम, मोबाइल नंबर, लो शु ग्रिड, व्यवसाय, वाहन और बैंक का सम्पूर्ण विश्लेषण",
            ),
            description=_t(
                "A complete Vedic & Chaldean numerology dossier: your 3-1-9 Lo Shu grid, "
                "Mulank, Bhagyank, Kua & Personal Year, full name + calling names analysis and lucky spelling fixes, "
                "primary & compared mobile numbers, 45-year numerology dasha timeline, optional business brand fit, "
                "vehicle plate & bank account audit, and remedies for missing numbers.",
                "সম্পূর্ণ বৈদিক ও ক্যালডিয়ান নিউমেরোলজি রিপোর্ট: আপনার ৩-১-৯ লো শু গ্রিড, মূলাঙ্ক, ভাগ্যাঙ্ক, কুয়া ও ব্যক্তিগত বর্ষ, "
                "মূল নাম ও ডাকনামের বিশ্লেষণ ও শুভ বানান সংশোধন, মোবাইল নম্বর ও একাধিক নম্বরের তুলনা, ৪৫ বছরের দশা চক্র, "
                "ব্যবসা/ব্র্যান্ড নাম, গাড়ি ও ব্যাংক অ্যাকাউন্ট অডিট এবং অনুপস্থিত সংখ্যার প্রতিকার।",
                "सम्पूर्ण वैदिक व कैल्डियन अंक ज्योतिष रिपोर्ट: आपका 3-1-9 लो शु ग्रिड, मूलांक, भाग्यांक, कुआ और व्यक्तिगत वर्ष, "
                "मूल नाम व उपनाम विश्लेषण और शुभ वर्तनी सुझाव, मोबाइल नंबर व मल्टी-सिम तुलना, 45-वर्षीय दशा चक्र, "
                "व्यवसाय/ब्रांड फिट, वाहन एवं बैंक नंबर ऑडिट और उपायों सहित।",
            ),
            whats_inside=_l(
                [
                    "Vedic 3-1-9 Lo Shu grid with repeated & missing numbers, planes and Golden/Silver Raj Yogas",
                    "Mulank, Bhagyank, Kua and personal year, with lucky days, colours and directions",
                    "Name & calling names numerology: Chaldean total, letter profiles, sounds and spelling corrections",
                    "Primary mobile analysis + side-by-side comparison of your extra mobile numbers",
                    "Optional Business/Brand name fit, Vehicle plate & Bank account wealth audit",
                    "Numerology dasha: running Mahadasha/Antardasha and full 45-year cycle with dates",
                    "Remedies: Beej mantra, charity, gemstone, rudraksha and crystals",
                ],
                [
                    "বৈদিক ৩-১-৯ লো শু গ্রিড — পুনরাবৃত্ত ও অনুপস্থিত সংখ্যা, স্তর ও সুবর্ণ/রৌপ্য রাজযোগ",
                    "মূলাঙ্ক, ভাগ্যাঙ্ক, কুয়া ও ব্যক্তিগত বর্ষ — শুভ দিন, রং ও দিকনির্দেশ",
                    "নাম ও ডাকনাম সংখ্যাতত্ত্ব: ক্যালডিয়ান যোগফল, অক্ষরের গুণ, ধ্বনি ও শুভ বানান",
                    "প্রাথমিক মোবাইল বিশ্লেষণ + একাধিক মোবাইল নম্বরের তুলনামূলক স্কোর",
                    "ঐচ্ছিক ব্যবসা/ব্র্যান্ড নাম, গাড়ির নম্বর ও ব্যাংক অ্যাকাউন্টের শুভত্ব বিচার",
                    "নিউমেরোলজি দশা: চলতি দশা ও তারিখসহ ৪৫ বছরের সম্পূর্ণ চক্র",
                    "প্রতিকার: বীজ মন্ত্র, দান, রত্ন, রুদ্রাক্ষ ও ক্রিস্টাল",
                ],
                [
                    "वैदिक 3-1-9 लो शु ग्रिड — दोहराए व अनुपस्थित अंक, तल और सुवर्ण/रजत राजयोग",
                    "मूलांक, भाग्यांक, कुआ और व्यक्तिगत वर्ष — शुभ दिन, रंग और दिशा",
                    "नाम व उपनाम अंक ज्योतिष: कैल्डियन योग, अक्षर गुण, ध्वनि व शुभ वर्तनी सुधार",
                    "प्रमुख मोबाइल विश्लेषण + अतिरिक्त मोबाइल नंबरों की तुलनात्मक रैंकिंग",
                    "वैकल्पिक व्यवसाय/ब्रांड नाम, वाहन प्लेट व बैंक खाता धन-प्रवाह ऑडिट",
                    "अंक दशा: चल रही दशा और तारीखों सहित 45-वर्षीय चक्र",
                    "उपाय: बीज मंत्र, दान, रत्न, रुद्राक्ष और क्रিস্টल",
                ],
            ),
            faq=[
                FaqItem(
                    question=_t(
                        "What do I need to give?",
                        "কী কী তথ্য দিতে হবে?",
                        "क्या जानकारी देनी होगी?",
                    ),
                    answer=_t(
                        "Your full name as you use it, date of birth and 10-digit mobile number are essential. "
                        "You can also optionally add calling names, extra mobile numbers to compare, a business name, vehicle plate and bank account number.",
                        "আপনার পুরো নাম, জন্মতারিখ ও ১০ অঙ্কের মোবাইল নম্বর মূলত প্রয়োজন। "
                        "চাইলে অতিরিক্ত হিসেবে ডাকনাম, তুলনার জন্য অন্য মোবাইল নম্বর, ব্যবসার নাম, গাড়ির নম্বর ও ব্যাংক অ্যাকাউন্ট নম্বরও যোগ করতে পারবেন।",
                        "आपका पूरा नाम, जन्म तिथि और 10 अंकों का मोबाइल नंबर मुख्य रूप से आवश्यक हैं। "
                        "आप चाहें तो वैकल्पिक रूप से उपनाम, तुलना के लिए अतिरिक्त मोबाइल नंबर, व्यवसाय नाम, वाहन संख्या और बैंक खाता नंबर भी जोड़ सकते हैं।",
                    ),
                ),
                FaqItem(
                    question=_t(
                        "How is the report made?", "রিপোর্ট কীভাবে তৈরি হয়?", "रिपोर्ट कैसे बनती है?"
                    ),
                    answer=_t(
                        "DivinLink's numerology engine works out every number from the Chaldean "
                        "and Vedic rules our numerologists use. It is not written by hand.",
                        "আমাদের সংখ্যাতত্ত্ববিদদের ব্যবহৃত ক্যালডিয়ান ও বৈদিক নিয়ম মেনে DivinLink-এর "
                        "নিউমেরোলজি ইঞ্জিন প্রতিটি সংখ্যা গণনা করে। এটি হাতে লেখা নয়।",
                        "हमारे अंक ज्योतिषियों के कैल्डियन और वैदिक नियमों के अनुसार DivinLink का "
                        "अंक ज्योतिष इंजन हर अंक की गणना करता है। यह हाथ से नहीं लिखी जाती।",
                    ),
                ),
                _COMMON_FAQ[1],
            ],
            allow_unknown_time=True,
            price_paise=0,
            price_coins=DEFAULT_COINS,
            sort=40,
        ),
    ]


async def ensure_default_products() -> int:
    """Inserts default products whose slug does not exist yet. Returns how many."""
    added = 0
    for product in _default_products():
        if await ReportProduct.find_one(ReportProduct.slug == product.slug) is not None:
            continue
        try:
            await product.insert()
            added += 1
        except Exception:  # noqa: BLE001 - another instance inserted it first
            logger.debug("Report product {} already present", product.slug)
    # Keep legacy varshphal-2027 retired from active public storefront listings
    # while leaving historical orders readable/downloadable.
    await ReportProduct.find(
        ReportProduct.slug == "varshphal-2027",
        ReportProduct.active == True,  # noqa: E712
    ).update({"$set": {"active": False}})
    if added:
        logger.info("Report Store: added {} default product(s), inactive until priced", added)
    return added


async def list_active() -> list[ReportProduct]:
    return await ReportProduct.find(ReportProduct.active == True).sort("sort").to_list()  # noqa: E712


async def get_active(slug: str) -> ReportProduct:
    product = await ReportProduct.find_one(ReportProduct.slug == slug)
    if product is None or not product.active:
        raise NotFoundError("This report is not available.", error_code="report_not_found")
    return product


def product_options(product: ReportProduct) -> dict[str, Any]:
    """The template options a buyer may see (nothing internal)."""
    if product.template == ReportTemplate.VARSHPHAL:
        return {"year": int(product.template_options.get("year") or 0)}
    return {}


def product_out(product: ReportProduct, lang: str) -> ReportProductOut:
    mrp = (
        product.mrp_paise if product.mrp_paise and product.mrp_paise > product.price_paise else None
    )
    return ReportProductOut(
        slug=product.slug,
        template=product.template.value,
        title=product.title.get(lang),
        subtitle=product.subtitle.get(lang),
        description=product.description.get(lang),
        whats_inside=product.whats_inside.get(lang),
        faq=[FaqOut(question=f.question.get(lang), answer=f.answer.get(lang)) for f in product.faq],
        price_paise=product.price_paise,
        mrp_paise=mrp,
        price_coins=product.price_coins,
        languages=product.languages,
        couple=product.couple,
        allow_unknown_time=product.allow_unknown_time,
        delivery_minutes=product.delivery_minutes,
        cover_image_url=product.cover_image_url,
        sample_pages=product.sample_pages,
        options=product_options(product),
    )


def admin_product_out(product: ReportProduct) -> AdminReportProductOut:
    return AdminReportProductOut(
        id=str(product.id),
        slug=product.slug,
        template=product.template.value,
        template_options=product.template_options,
        title=product.title.model_dump(),
        subtitle=product.subtitle.model_dump(),
        description=product.description.model_dump(),
        whats_inside=product.whats_inside.model_dump(),
        faq=[f.model_dump() for f in product.faq],
        price_paise=product.price_paise,
        mrp_paise=product.mrp_paise,
        price_coins=product.price_coins,
        languages=product.languages,
        couple=product.couple,
        allow_unknown_time=product.allow_unknown_time,
        delivery_minutes=product.delivery_minutes,
        cover_image_url=product.cover_image_url,
        sample_pages=product.sample_pages,
        active=product.active,
        sort=product.sort,
        updated_at=product.updated_at,
    )
