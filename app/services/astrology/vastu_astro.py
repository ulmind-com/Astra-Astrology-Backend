"""AstroVastu from the owner's birth chart (Advanced Vastu by Deepak Rajput, pages 20-25).

Method in the book: each element owns three signs (Fire: Aries, Leo,
Sagittarius; Earth: Taurus, Virgo, Capricorn; Air: Gemini, Libra, Aquarius;
Water: Cancer, Scorpio, Pisces) and each sign is a third (33.33%) of its
element. An element whose signs hold the chart's planets scores high; the book
asks for at least 60% and says the weak elements should be boosted in the house.
Balancing does not remove the chart's doshas but raises the house's positivity.

The book's worked example also shows partial values (15%) without saying how
they are reached, so only occupancy is scored here, and the reply says so.
"""

from __future__ import annotations

from app.schemas.astrology import KundliCalculateRequest
from app.schemas.vastu import AstroVastuChartResponse, AstroVastuElement, AstroVastuSign
from app.services.astrology import vastu_audit as va
from app.services.astrology.vastu_engine import ZONE_METADATA

T3 = tuple[str, str, str]
_IDX = {"en": 0, "bn": 1, "hi": 2}
PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
PLANET_LABEL: dict[str, T3] = {
    "Sun": ("Sun", "রবি", "सूर्य"), "Moon": ("Moon", "চন্দ্র", "चंद्र"), "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"), "Jupiter": ("Jupiter", "বৃহস্পতি", "बृहस्पति"), "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"), "Rahu": ("Rahu", "রাহু", "राहु"), "Ketu": ("Ketu", "কেতু", "केतु"),
}
SIGN_LABEL: list[T3] = [
    ("Aries", "মেষ", "मेष"), ("Taurus", "বৃষ", "वृषभ"), ("Gemini", "মিথুন", "मिथुन"), ("Cancer", "কর্কট", "कर्क"),
    ("Leo", "সিংহ", "सिंह"), ("Virgo", "কন্যা", "कन्या"), ("Libra", "তুলা", "तुला"), ("Scorpio", "বৃশ্চিক", "वृश्चिक"),
    ("Sagittarius", "ধনু", "धनु"), ("Capricorn", "মকর", "मकर"), ("Aquarius", "কুম্ভ", "कुंभ"), ("Pisces", "মীন", "मीन"),
]
ELEMENTS: dict[str, tuple[T3, tuple[int, int, int], str]] = {
    "fire": (("Fire", "অগ্নি", "अग्नि"), (1, 5, 9), "Fire"),
    "earth": (("Earth", "পৃথিবী", "पृथ्वी"), (2, 6, 10), "Earth"),
    "air": (("Air", "বায়ু", "वायु"), (3, 7, 11), "Air"),
    "water": (("Water", "জল", "जल"), (4, 8, 12), "Water"),
}
# Remedy types from the book (pages 23-25) that strengthen each element.
BOOST: dict[str, list[T3]] = {
    "fire": [
        ("Light a cow-ghee lamp in the morning and a sesame (til) oil lamp in the evening.",
         "সকালে গাওয়া ঘিয়ের প্রদীপ ও সন্ধ্যায় তিল তেলের প্রদীপ জ্বালান।",
         "सुबह गाय के घी का दीपक और शाम को तिल के तेल का दीपक जलाएँ।"),
        ("Keep a red bulb lit in the South-East zone.", "দক্ষিণ-পূর্ব জোনে লাল বাল্ব জ্বালিয়ে রাখুন।",
         "दक्षिण-पूर्व ज़ोन में लाल बल्ब जलाकर रखें।"),
        ("Metal therapy: a copper triangle helix in the South-East.", "ধাতু থেরাপি: দক্ষিণ-পূর্বে তামার ত্রিকোণ হেলিক্স।",
         "धातु थेरेपी: दक्षिण-पूर्व में तांबे का त्रिकोण हेलिक्स।"),
    ],
    "earth": [
        ("Keep the South-West heavy and closed; place pictures of mountains in the South, South-West or West.",
         "দক্ষিণ-পশ্চিম ভারী ও বন্ধ রাখুন; দক্ষিণ, দক্ষিণ-পশ্চিম বা পশ্চিমে পাহাড়ের ছবি রাখুন।",
         "दक्षिण-पश्चिम भारी और बंद रखें; दक्षिण, दक्षिण-पश्चिम या पश्चिम में पहाड़ों के चित्र लगाएँ।"),
        ("Metal therapy: lead square pyramids in the South and South-West.",
         "ধাতু থেরাপি: দক্ষিণ ও দক্ষিণ-পশ্চিমে সিসার বর্গাকার পিরামিড।",
         "धातु थेरेपी: दक्षिण और दक्षिण-पश्चिम में सीसे के वर्गाकार पिरामिड।"),
        ("Burn camphor in the centre of the house in the evening.", "সন্ধ্যায় বাড়ির কেন্দ্রে কর্পূর জ্বালান।",
         "शाम को घर के केंद्र में कपूर जलाएँ।"),
    ],
    "air": [
        ("Plant therapy: keep auspicious plants such as tulsi, neem or turmeric; avoid thorny plants like cactus.",
         "উদ্ভিদ থেরাপি: তুলসী, নিম বা হলুদের মতো শুভ গাছ রাখুন; ক্যাকটাসের মতো কাঁটাগাছ এড়িয়ে চলুন।",
         "पौधा थेरेपी: तुलसी, नीम या हल्दी जैसे शुभ पौधे रखें; कैक्टस जैसे काँटेदार पौधे न रखें।"),
        ("Keep fresh flowers in the East-North-East zone.", "পূর্ব-উত্তর-পূর্ব জোনে তাজা ফুল রাখুন।",
         "पूर्व-उत्तर-पूर्व ज़ोन में ताज़े फूल रखें।"),
        ("Keep the East open and free of clutter.", "পূর্ব দিক খোলা ও জঞ্জালমুক্ত রাখুন।",
         "पूर्व दिशा खुली और अव्यवस्था से मुक्त रखें।"),
    ],
    "water": [
        ("Mirror therapy: a mirror on the North or East wall (mirror symbolises water).",
         "আয়না থেরাপি: উত্তর বা পূর্বের দেওয়ালে আয়না (আয়না জলের প্রতীক)।",
         "दर्पण थेरेपी: उत्तर या पूर्व की दीवार पर दर्पण (दर्पण जल का प्रतीक है)।"),
        ("Picture therapy: water, white horses or scenery in the North, North-East or East.",
         "ছবি থেরাপি: উত্তর, উত্তর-পূর্ব বা পূর্বে জল, সাদা ঘোড়া বা প্রাকৃতিক দৃশ্যের ছবি।",
         "चित्र थेरेपी: उत्तर, उत्तर-पूर्व या पूर्व में जल, सफ़ेद घोड़े या प्राकृतिक दृश्य के चित्र।"),
        ("Metal therapy: silver in the North.", "ধাতু থেরাপি: উত্তরে রূপা।", "धातु थेरेपी: उत्तर में चाँदी।"),
    ],
}


def _p(t: T3, lang: str) -> str:
    return t[_IDX[lang]]


def _zones_of(element_key: str) -> list[str]:
    word = ELEMENTS[element_key][2]
    return [code for code, z in ZONE_METADATA.items() if word in z["element"]]


def element_balance(planet_signs: dict[str, int], lang: str) -> list[AstroVastuElement]:
    out = []
    for key, (label, signs, _word) in ELEMENTS.items():
        rows = []
        for s in signs:
            names = [_p(PLANET_LABEL[p], lang) for p, sn in planet_signs.items() if sn == s]
            rows.append(AstroVastuSign(sign_num=s, sign=_p(SIGN_LABEL[s - 1], lang), planets=names,
                                       percent=33.33 if names else 0.0))
        occupied = sum(1 for r in rows if r.planets)
        pct = 100.0 if occupied == 3 else round(occupied * 33.33, 2)
        weak = pct < 60
        out.append(AstroVastuElement(
            element=key, label=_p(label, lang), signs=rows, percent=min(pct, 100.0),
            status="weak" if weak else "strong",
            zones=_zones_of(key),
            remedies=[_p(b, lang) for b in BOOST[key]] if weak else [],
        ))
    return out


def analyse(payload: KundliCalculateRequest, language: str = "bn") -> AstroVastuChartResponse:
    from app.services.astrology.kundli_service import calculate_kundli

    lang = va.norm_lang(language)
    k = calculate_kundli(payload)
    planet_signs = {p.name: p.sign_num for p in k.d1_planets if p.name in PLANETS}
    elements = element_balance(planet_signs, lang)
    weak = [e.label for e in elements if e.status == "weak"]
    if weak:
        summary = _p((
            f"The chart is weak in {', '.join(weak)}. Boost these elements in the house through the zones and remedies shown; this raises the house's positivity, though it does not remove the chart's own doshas.",
            f"কুণ্ডলীতে {', '.join(weak)} তত্ত্ব দুর্বল। দেখানো জোন ও প্রতিকার দিয়ে বাড়িতে এই তত্ত্বগুলো শক্তিশালী করুন; এতে বাড়ির ইতিবাচকতা বাড়ে, যদিও কুণ্ডলীর নিজস্ব দোষ দূর হয় না।",
            f"कुंडली में {', '.join(weak)} तत्व कमज़ोर है। दिखाए गए ज़ोन और उपायों से घर में इन तत्वों को मज़बूत करें; इससे घर की सकारात्मकता बढ़ती है, हालाँकि कुंडली के अपने दोष दूर नहीं होते।",
        ), lang)
    else:
        summary = _p((
            "Every element is at 60% or more in the chart; keep the house balanced as it is.",
            "কুণ্ডলীতে প্রতিটি তত্ত্ব ৬০% বা তার বেশি; বাড়ির বর্তমান ভারসাম্য বজায় রাখুন।",
            "कुंडली में हर तत्व 60% या अधिक है; घर का वर्तमान संतुलन बनाए रखें।",
        ), lang)

    md = ad = ""
    lagna_lord = bhagya_lord = ""
    sign_ruler = {
        1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon",
        5: "Sun", 6: "Mercury", 7: "Venus", 8: "Mars",
        9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
    }
    asc_sn = getattr(k, "asc_sign_num", None)
    if isinstance(asc_sn, int) and 1 <= asc_sn <= 12:
        lagna_lord = sign_ruler[asc_sn]
        bhagya_sign = ((asc_sn - 1 + 8) % 12) + 1
        bhagya_lord = sign_ruler[bhagya_sign]

    rules = []
    if k.current_dasha:
        md, ad = k.current_dasha.mahadasha_lord, k.current_dasha.antardasha_lord
    for lord in dict.fromkeys([x for x in (md, ad, lagna_lord, bhagya_lord) if x]):
        rules += va.astrovastu_rules(lord.lower(), lang)
    return AstroVastuChartResponse(
        elements=elements,
        weak_elements=weak,
        summary=summary,
        mahadasha_lord=_p(PLANET_LABEL[md], lang) if md in PLANET_LABEL else md,
        antardasha_lord=_p(PLANET_LABEL[ad], lang) if ad in PLANET_LABEL else ad,
        lagna_lord=_p(PLANET_LABEL[lagna_lord], lang) if lagna_lord in PLANET_LABEL else lagna_lord,
        bhagya_lord=_p(PLANET_LABEL[bhagya_lord], lang) if bhagya_lord in PLANET_LABEL else bhagya_lord,
        dasha_rules=rules,
        method_note=_p((
            "Method from the client's Advanced Vastu (Deepak Rajput): each sign is a third of its element and counts when a planet occupies it; an element needs at least 60%.",
            "ক্লায়েন্টের অ্যাডভান্সড বাস্তু (দীপক রাজপুত) অনুযায়ী পদ্ধতি: প্রতিটি রাশি তার তত্ত্বের এক-তৃতীয়াংশ এবং কোনো গ্রহ থাকলে গণ্য হয়; প্রতিটি তত্ত্ব অন্তত ৬০% হওয়া উচিত।",
            "क्लाइंट की एडवांस्ड वास्तु (दीपक राजपूत) के अनुसार विधि: हर राशि अपने तत्व का एक-तिहाई है और ग्रह होने पर गिनी जाती है; हर तत्व कम से कम 60% होना चाहिए।",
        ), lang),
        language=lang,
    )
