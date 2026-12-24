"""Rules added from the client's palm notes, with their three languages side by side.

palm_rules_seed.py appends SEED to the rule set and palm_rules_i18n.py merges
BN_HI into its table, so a rule here can never be missing a translation.
"""

from __future__ import annotations

from typing import Any

from app.data.foreign_travel_text import VERDICTS
from app.models.palm_reading import PalmFeature, Requirement

GEOMETRY = [Requirement.GEOMETRY.value]
LIFE = [Requirement.GEOMETRY.value, Requirement.LIFE_LINE.value]

SEED: list[dict[str, Any]] = []
BN_HI: dict[str, tuple[str, str, str, str]] = {}


def _add(
    feature: PalmFeature,
    option: str,
    metric: str,
    test: str | float,
    area: str,
    source: str,
    priority: int,
    label: tuple[str, str, str],
    meaning: tuple[str, str, str],
    requires: list[str] = GEOMETRY,
) -> None:
    condition: dict[str, Any] = {"metric": metric}
    condition["equals" if isinstance(test, str) else "min"] = test
    SEED.append(
        {
            "feature": feature.value,
            "option": option,
            "label": label[0],
            "conditions": [condition],
            "requires": list(requires),
            "meaning": meaning[0],
            "area": area,
            "source": source,
            "priority": priority,
        }
    )
    BN_HI[option] = (label[1], meaning[1], label[2], meaning[2])


# --- Foreign travel: one rule per verdict, so the finding always agrees with the card.
for _key, _source in (
    ("settlement", "Earth line.docx #3"),
    ("work_abroad", "Arun Pandit e-book; Earth line.docx #6"),
    ("travel_return", "Earth line.docx #4"),
    ("frequent_travel", "Arun Pandit e-book; Rahul Sharma notes"),
    ("short_trip", "Rahul Sharma notes"),
    ("home_rooted", "Rahul Sharma notes"),
):
    _add(
        PalmFeature.FOREIGN_TRAVEL, f"travel_{_key}", "foreign_travel_verdict", _key,
        "Travel", _source, 10, *VERDICTS[_key],
    )

# --- Earth line paths #1, #2 and #6, which the scan reported without any rule.
_add(
    PalmFeature.LIFE_LINE, "earth_modest_path", "earth_variation", "1_modest_venus", "Vitality",
    "Earth line.docx #1", 6,
    ("Compact Earth Line (Path #1)", "সংযত পৃথ্বীরেখা (পথ #১)", "संयत जीवन रेखा (पथ #1)"),
    ("The Earth Line stays close to the thumb. It suits a modest, careful life near familiar people; confidence and income grow as you widen your circle step by step.",
     "জীবনরেখা বৃদ্ধাঙ্গুষ্ঠের কাছাকাছি থেকেছে। চেনা মানুষের মধ্যে সংযত ও সতর্ক জীবন এর সঙ্গে মেলে; ধীরে ধীরে পরিধি বাড়ালে আত্মবিশ্বাস ও আয় বাড়ে।",
     "जीवन रेखा अंगूठे के पास रहती है। परिचित लोगों के बीच संयत और सावधान जीवन इससे मेल खाता है; धीरे-धीरे दायरा बढ़ाने से आत्मविश्वास और आय बढ़ती है।"),
    LIFE,
)
_add(
    PalmFeature.LIFE_LINE, "earth_city_path", "earth_variation", "2_city_ketu_sanyas", "Vitality",
    "Earth line.docx #2", 8,
    ("Extended Earth Line (Path #2)", "প্রসারিত পৃথ্বীরেখা (পথ #২)", "विस्तृत जीवन रेखा (पथ #2)"),
    ("The Earth Line runs far down towards the wrist. It suggests a larger life than the family's starting point, with a turn towards pilgrimage and inner life in later years.",
     "জীবনরেখা মণিবন্ধের দিকে অনেকটা নেমেছে। পরিবারের শুরুর অবস্থার চেয়ে বড় জীবন এবং শেষ বয়সে তীর্থ ও আধ্যাত্মিকতার দিকে ঝোঁকের ইঙ্গিত দেয়।",
     "जीवन रेखा मणिबंध की ओर काफ़ी नीचे तक जाती है। यह परिवार की शुरुआती स्थिति से बड़े जीवन और बाद के वर्षों में तीर्थ व अध्यात्म की ओर झुकाव का संकेत है।"),
    LIFE,
)
_add(
    PalmFeature.LIFE_LINE, "earth_fate_shift", "earth_variation", "6_fate_supported_shift", "Vitality",
    "Earth line.docx #6", 12,
    ("Earth Line Carried by the Fire Line (Path #6)", "অগ্নিরেখায় ধরা পৃথ্বীরেখা (পথ #৬)", "भाग्य रेखा से सँभली जीवन रेखा (पथ #6)"),
    ("The Earth Line breaks and the Fire Line carries it on. Life can widen into distant places or change altogether, and support is present during the change.",
     "জীবনরেখা ভেঙেছে এবং ভাগ্যরেখা তাকে এগিয়ে নিয়েছে। জীবন দূরদেশে প্রসারিত হতে পারে বা পুরো বদলে যেতে পারে; পরিবর্তনের সময়ে সহায়তাও থাকে।",
     "जीवन रेखा टूटी है और भाग्य रेखा उसे आगे ले जाती है। जीवन दूर देश तक फैल सकता है या पूरी तरह बदल सकता है; बदलाव के समय सहारा भी रहता है।"),
    LIFE,
)

# --- The seven remaining patterns of Loops.docx.
for _option, _metric, _area, _label, _meaning in (
    ("loop_rhythm_active", "loop_loop_rhythm", "Temperament",
     ("Loop of Rhythm (Music in the Body)", "ছন্দ কুণ্ডল (শরীরে সঙ্গীত)", "ताल कुंडल (शरीर में संगीत)"),
     ("A pattern at the base of Venus goes with musical talent and a physical feel for beat, as in drummers, tabla players and dancers.",
      "শুক্র পর্বতের গোড়ার এই চিহ্ন সঙ্গীত প্রতিভা ও শরীরে তালের অনুভূতির সঙ্গে যুক্ত, যেমন ঢোল বা তবলাবাদক ও নৃত্যশিল্পীদের থাকে।",
      "शुक्र पर्वत के आधार का यह चिह्न संगीत प्रतिभा और शरीर में ताल की समझ से जुड़ा है, जैसे ढोल या तबला वादकों और नर्तकों में होती है।")),
    ("loop_nature_outer_active", "loop_loop_nature_outer", "Temperament",
     ("Loop of Nature, Outer (Hands-on with Nature)", "প্রকৃতি কুণ্ডল, বহির্মুখী (প্রকৃতির সঙ্গে সরাসরি যোগ)", "प्रकृति कुंडल, बाह्य (प्रकृति से सीधा जुड़ाव)"),
     ("You enjoy nature by taking part: gardening, animals, forests and outdoor work restore you.",
      "আপনি প্রকৃতিকে সরাসরি যুক্ত হয়ে উপভোগ করেন: বাগান, প্রাণী, বন ও খোলা জায়গার কাজ আপনাকে সতেজ করে।",
      "आप प्रकृति का आनंद उसमें भाग लेकर लेते हैं: बाग़वानी, पशु, वन और खुले में काम आपको तरोताज़ा करते हैं।")),
    ("loop_nature_inner_active", "loop_loop_nature_inner", "Temperament",
     ("Loop of Nature, Inner (Quiet Admirer)", "প্রকৃতি কুণ্ডল, অন্তর্মুখী (নীরব অনুরাগী)", "प्रकृति कुंडल, आंतरिक (शांत प्रशंसक)"),
     ("You love nature from a distance: views, photographs and calm places please you more than rough outdoor work.",
      "আপনি দূর থেকে প্রকৃতি ভালোবাসেন: কঠিন বাইরের কাজের চেয়ে দৃশ্য, ছবি ও শান্ত জায়গা বেশি ভালো লাগে।",
      "आप प्रकृति को दूर से चाहते हैं: कठिन बाहरी काम से अधिक दृश्य, चित्र और शांत स्थान अच्छे लगते हैं।")),
    ("loop_mystery_active", "loop_loop_mystery", "Spirituality",
     ("Loop of Mystery (Deep Research)", "রহস্য কুণ্ডল (গভীর গবেষণা)", "रहस्य कुंडल (गहरी खोज)"),
     ("A pattern low on the Moon mount goes with tantra, hidden subjects, deep research and life in the sea.",
      "চন্দ্র পর্বতের নিচের এই চিহ্ন তন্ত্র, গূঢ় বিষয়, গভীর গবেষণা ও সামুদ্রিক জীবনের প্রতি আকর্ষণের সঙ্গে যুক্ত।",
      "चंद्र पर्वत के निचले भाग का यह चिह्न तंत्र, गूढ़ विषय, गहरी खोज और समुद्री जीवन में रुचि से जुड़ा है।")),
    ("loop_composite_moon_active", "loop_composite_moon", "Temperament",
     ("Double Loop on the Moon Mount (Two Points of View)", "চন্দ্র পর্বতে দ্বৈত কুণ্ডল (দুই দৃষ্টিভঙ্গি)", "चंद्र पर्वत पर दोहरा कुंडल (दो दृष्टिकोण)"),
     ("You see both sides of a question, which helps in psychology and counselling. Moods can swing, so keep a steady routine and talk to someone you trust when you feel low.",
      "আপনি কোনো প্রশ্নের দুই দিকই দেখেন, যা মনস্তত্ত্ব ও পরামর্শের কাজে সাহায্য করে। মেজাজ ওঠানামা করতে পারে; নিয়মিত রুটিন রাখুন এবং মন খারাপ হলে বিশ্বস্ত কারও সঙ্গে কথা বলুন।",
      "आप किसी प्रश्न के दोनों पक्ष देखते हैं, जो मनोविज्ञान और परामर्श में सहायक है। मन की दशा बदल सकती है; नियमित दिनचर्या रखें और मन उदास हो तो भरोसेमंद व्यक्ति से बात करें।")),
    ("loop_whorl_moon_active", "loop_whorl_moon", "Temperament",
     ("Whorl on the Moon Mount (Private Researcher)", "চন্দ্র পর্বতে চক্র (নিভৃত গবেষক)", "चंद्र पर्वत पर चक्र (एकांतप्रिय शोधकर्ता)"),
     ("You are self-contained and private, and do your best work alone on a subject you can go deep into.",
      "আপনি আত্মনির্ভর ও গোপনীয়তাপ্রিয়; গভীরে যাওয়া যায় এমন বিষয়ে একা কাজ করলে সবচেয়ে ভালো ফল পান।",
      "आप आत्मनिर्भर और निजता पसंद हैं; जिस विषय में गहराई तक जा सकें, उस पर अकेले काम करके सबसे अच्छा परिणाम पाते हैं।")),
    ("loop_whorl_venus_active", "loop_whorl_venus", "Travel",
     ("Whorl on the Venus Mount (Wanderer)", "শুক্র পর্বতে চক্র (ভবঘুরে মন)", "शुक्र पर्वत पर चक्र (घुमक्कड़ मन)"),
     ("You are drawn to wandering and to homes or ways of living that others find unusual.",
      "ঘুরে বেড়ানো এবং অন্যদের চোখে অন্যরকম ঘর বা জীবনযাপন আপনাকে টানে।",
      "घूमना और दूसरों को अलग लगने वाला घर या जीवन-ढंग आपको आकर्षित करता है।")),
    ("loop_arch_moon_active", "loop_arch_moon", "Temperament",
     ("Arch on the Moon Mount (Silent Carer)", "চন্দ্র পর্বতে চাপ (নীরব সেবক)", "चंद्र पर्वत पर मेहराब (मौन सेवाभावी)"),
     ("You care for people with your hands and your time, as nurses and midwives do, but keep your own feelings unsaid. Say them sometimes.",
      "নার্স বা ধাত্রীর মতো আপনি হাতের কাজ ও সময় দিয়ে মানুষের যত্ন নেন, কিন্তু নিজের অনুভূতি বলেন না। মাঝে মাঝে বলুন।",
      "नर्स या दाई की तरह आप अपने हाथों और समय से लोगों की सेवा करते हैं, पर अपनी भावनाएँ नहीं कहते। कभी-कभी कह दें।")),
):
    _add(PalmFeature.DERMATOGLYPHIC_LOOPS, _option, _metric, 0.5, _area, "Loops.docx", 9, _label, _meaning)

# --- Marriage cards the scan can report but which had no rule.
for _card, _image, _label, _meaning in (
    (2, "IMG_2727.jpg",
     ("Marriage Line Bending to the Heart Line [Card 2]", "হৃদয়রেখার দিকে নামা বিবাহ রেখা [কার্ড ২]", "हृदय रेखा की ओर झुकती विवाह रेखा [कार्ड 2]"),
     ("Hurt feelings may be kept inside for too long. Speak early and gently, and take care of each other's health.",
      "কষ্টের কথা অনেক দিন চেপে রাখার প্রবণতা থাকতে পারে। আগেভাগে নরমভাবে কথা বলুন এবং একে অন্যের স্বাস্থ্যের যত্ন নিন।",
      "मन की चोट लंबे समय तक दबी रह सकती है। जल्दी और नरमी से बात करें तथा एक-दूसरे के स्वास्थ्य का ध्यान रखें।")),
    (3, "IMG_2726.jpg",
     ("Bar Across the Marriage Line [Card 3]", "বিবাহ রেখায় আড়াআড়ি রেখা [কার্ড ৩]", "विवाह रेखा पर आड़ी रेखा [कार्ड 3]"),
     ("Marriage or engagement may meet a delay or a family's hesitation at first. Patience and open talks usually clear it.",
      "বিয়ে বা বাগদানে শুরুতে দেরি বা পরিবারের দ্বিধা আসতে পারে। ধৈর্য ও খোলামেলা আলোচনায় সাধারণত তা কেটে যায়।",
      "विवाह या सगाई में शुरू में देरी या परिवार की हिचक आ सकती है। धैर्य और खुली बातचीत से यह प्रायः दूर हो जाती है।")),
    (4, "IMG_2725.jpg",
     ("Fork at the Start of the Marriage Line [Card 4]", "বিবাহ রেখার শুরুতে দ্বিশাখা [কার্ড ৪]", "विवाह रेखा के आरंभ में दो शाखाएँ [कार्ड 4]"),
     ("The first years together may need adjustment. Differences settle as each learns to give the other room.",
      "একসঙ্গে থাকার প্রথম কয়েক বছর মানিয়ে নেওয়া লাগতে পারে। একে অন্যকে জায়গা দিতে শিখলে মতভেদ কমে।",
      "साथ के पहले कुछ वर्षों में तालमेल बिठाना पड़ सकता है। एक-दूसरे को जगह देने से मतभेद घटते हैं।")),
    (5, "IMG_2724.jpg",
     ("Moon Line Pressing the Fate Line [Card 5]", "ভাগ্যরেখায় চন্দ্ররেখার চাপ [কার্ড ৫]", "भाग्य रेखा पर चंद्र रेखा का दबाव [कार्ड 5]"),
     ("A close relationship can pull at work or money decisions. Keep love and finance as two separate talks.",
      "ঘনিষ্ঠ সম্পর্ক কাজ বা টাকার সিদ্ধান্তে টান ফেলতে পারে। ভালোবাসা ও অর্থের কথা আলাদা করে বলুন।",
      "नज़दीकी रिश्ता काम या पैसे के फ़ैसलों पर असर डाल सकता है। प्रेम और धन की बात अलग-अलग करें।")),
    (9, "IMG_2720.jpg",
     ("Fork at the End of the Marriage Line [Card 9]", "বিবাহ রেখার শেষে দ্বিশাখা [কার্ড ৯]", "विवाह रेखा के अंत में दो शाखाएँ [कार्ड 9]"),
     ("Two partners with their own ways and ambitions. Give each other space and keep one fixed time each week together.",
      "দুজনের নিজস্ব পথ ও লক্ষ্য থাকে। একে অন্যকে জায়গা দিন এবং সপ্তাহে একটি নির্দিষ্ট সময় একসঙ্গে কাটান।",
      "दोनों के अपने रास्ते और लक्ष्य होते हैं। एक-दूसरे को जगह दें और सप्ताह में एक तय समय साथ बिताएँ।")),
    (10, "IMG_2719.jpg",
     ("Island on the Marriage Line [Card 10]", "বিবাহ রেখায় দ্বীপ [কার্ড ১০]", "विवाह रेखा पर द्वीप [कार्ड 10]"),
     ("A period of distance or worry about the partner's health is possible, followed by closeness again. Stay in touch and do not delay a check-up.",
      "কিছু সময় দূরত্ব বা সঙ্গীর স্বাস্থ্য নিয়ে চিন্তা আসতে পারে, পরে আবার ঘনিষ্ঠতা ফেরে। যোগাযোগ রাখুন ও ডাক্তার দেখাতে দেরি করবেন না।",
      "कुछ समय दूरी या साथी के स्वास्थ्य की चिंता संभव है, फिर निकटता लौटती है। संपर्क बनाए रखें और जाँच में देरी न करें।")),
):
    _add(
        PalmFeature.MARRIAGE_RELATIONSHIPS, f"marriage_card_{_card}_active", f"marriage_card_{_card}", 0.5,
        "Relationships", f"{_image} (Card {_card})", 8, _label, _meaning,
    )

# --- The remaining natures of "Nature through palm", matched on the archetype the
#     scan itself chose, so this finding and the nature card always agree.
for _option, _title, _number, _label, _meaning in (
    ("archetype_restless_pioneer", "The Restless Pioneer", "#1",
     ("Restless and Dynamic Nature", "অস্থির ও গতিশীল স্বভাব", "बेचैन और गतिशील स्वभाव"),
     ("You start things quickly and dislike waiting. Regular exercise and one clear goal turn this drive into results.",
      "আপনি দ্রুত কাজ শুরু করেন, অপেক্ষা পছন্দ করেন না। নিয়মিত ব্যায়াম ও একটি স্পষ্ট লক্ষ্য এই শক্তিকে ফলে বদলে দেয়।",
      "आप जल्दी काम शुरू करते हैं और प्रतीक्षा पसंद नहीं करते। नियमित व्यायाम और एक स्पष्ट लक्ष्य इस ऊर्जा को परिणाम में बदलते हैं।")),
    ("archetype_fun_loving", "The Fun-Loving Bon Vivant", "#2",
     ("Fun-Loving Nature", "আমুদে স্বভাব", "मौज-मस्ती पसंद स्वभाव"),
     ("You enjoy food, company and lightness, and people relax around you. Watch comfort spending and heavy meals.",
      "আপনি খাওয়া, সঙ্গ ও হালকা মেজাজ উপভোগ করেন; আপনার কাছে মানুষ স্বচ্ছন্দ থাকে। আরামের খরচ ও ভারী খাবারে নজর রাখুন।",
      "आप भोजन, संगति और हल्के माहौल का आनंद लेते हैं; लोग आपके पास सहज रहते हैं। आराम के ख़र्च और भारी भोजन पर ध्यान दें।")),
    ("archetype_intuitive", "The High Intuitive Visionary", "#3",
     ("Intuitive Nature", "অন্তর্দৃষ্টিসম্পন্ন স্বভাব", "अंतर्ज्ञानी स्वभाव"),
     ("You sense people and situations before the facts arrive. Trust the feeling, then check it before acting.",
      "তথ্য আসার আগেই আপনি মানুষ ও পরিস্থিতি টের পান। অনুভূতিকে মানুন, তবে কাজের আগে যাচাই করুন।",
      "तथ्य आने से पहले ही आप लोगों और स्थिति को भाँप लेते हैं। अनुभूति पर भरोसा करें, पर कार्य से पहले जाँच लें।")),
    ("archetype_diplomatic", "The Diplomatic Counselor", "#5",
     ("Diplomatic Nature", "কূটনৈতিক স্বভাব", "कूटनीतिक स्वभाव"),
     ("You keep peace and choose words well, so people bring you their disputes. Say your own view clearly too.",
      "আপনি শান্তি রাখেন ও কথা বেছে বলেন, তাই মানুষ বিবাদ নিয়ে আপনার কাছে আসে। নিজের মতও স্পষ্ট বলুন।",
      "आप शांति रखते हैं और शब्द सोचकर चुनते हैं, इसलिए लोग विवाद लेकर आपके पास आते हैं। अपना मत भी साफ़ कहें।")),
    ("archetype_obsessive", "The Obsessive Perfectionist", "#6",
     ("Exacting Nature", "খুঁতখুঁতে ও একাগ্র স্বভাব", "बारीकी पसंद स्वभाव"),
     ("You hold on to a subject until it is perfect. That makes fine work; learn also when a thing is good enough.",
      "নিখুঁত না হওয়া পর্যন্ত আপনি বিষয় ছাড়েন না। এতে কাজ চমৎকার হয়; কখন যথেষ্ট হয়েছে সেটাও শিখুন।",
      "जब तक काम पूर्ण न हो, आप उसे नहीं छोड़ते। इससे काम उत्तम बनता है; कब पर्याप्त है, यह भी सीखें।")),
    ("archetype_languages", "The Polyglot Communicator", "#7",
     ("Gift for Language", "ভাষার প্রতিভা", "भाषा की प्रतिभा"),
     ("You learn languages and explain ideas easily. Writing, teaching, trade and work with foreign clients suit you.",
      "আপনি সহজে ভাষা শেখেন ও ভাবনা বোঝাতে পারেন। লেখা, শিক্ষকতা, ব্যবসা ও বিদেশি গ্রাহকের কাজ আপনার উপযোগী।",
      "आप भाषाएँ सहज सीखते और विचार समझाते हैं। लेखन, शिक्षण, व्यापार और विदेशी ग्राहकों का काम आपके अनुकूल है।")),
    ("archetype_materialistic", "The Materialistic Builder", "#9",
     ("Practical, Wealth-Building Nature", "বাস্তববাদী ও সম্পদ গড়ার স্বভাব", "व्यावहारिक, धन बनाने वाला स्वभाव"),
     ("You trust what can be counted and build security patiently. Leave time for people as well as property.",
      "যা গোনা যায় তাতেই আপনার ভরসা, ধৈর্য ধরে নিরাপত্তা গড়েন। সম্পত্তির পাশাপাশি মানুষের জন্যও সময় রাখুন।",
      "जो गिना जा सके उसी पर आपका भरोसा है और आप धैर्य से सुरक्षा बनाते हैं। संपत्ति के साथ लोगों को भी समय दें।")),
    ("archetype_flexible", "The Flexible Chameleon", "#10",
     ("Flexible Nature", "নমনীয় স্বভাব", "लचीला स्वभाव"),
     ("You adapt quickly to new people, work and places. Keep one long-term aim so that change adds up.",
      "নতুন মানুষ, কাজ ও জায়গার সঙ্গে আপনি দ্রুত মানিয়ে নেন। একটি দীর্ঘমেয়াদি লক্ষ্য রাখুন, যাতে পরিবর্তন কাজে লাগে।",
      "आप नए लोगों, काम और जगह में जल्दी ढल जाते हैं। एक दीर्घकालिक लक्ष्य रखें ताकि बदलाव काम आएँ।")),
    ("archetype_rebellious", "The Rebellious Edge", "#12",
     ("Independent, Rebellious Nature", "স্বাধীনচেতা ও বিদ্রোহী স্বভাব", "स्वतंत्र और विद्रोही स्वभाव"),
     ("You question rules and go your own way. Used well this creates new paths; choose lawful ways and avoid needless fights.",
      "আপনি নিয়মকে প্রশ্ন করেন ও নিজের পথে চলেন। ঠিকভাবে কাজে লাগালে নতুন পথ তৈরি হয়; আইনসম্মত উপায় বাছুন ও অকারণ বিবাদ এড়ান।",
      "आप नियमों पर प्रश्न करते और अपने रास्ते चलते हैं। सही उपयोग से नए रास्ते बनते हैं; क़ानूनी तरीक़े चुनें और बेवजह झगड़े से बचें।")),
    ("archetype_caring", "The Compassionate Healer", "#13",
     ("Caring Nature", "যত্নশীল স্বভাব", "सेवाभावी स्वभाव"),
     ("You notice pain in others and want to help. Healing, teaching and care work suit you; rest before you are empty.",
      "আপনি অন্যের কষ্ট টের পান ও সাহায্য করতে চান। চিকিৎসা, শিক্ষা ও সেবার কাজ উপযোগী; নিঃশেষ হওয়ার আগে বিশ্রাম নিন।",
      "आप दूसरों का दर्द समझते और मदद करना चाहते हैं। चिकित्सा, शिक्षण और सेवा का काम अनुकूल है; थकने से पहले विश्राम लें।")),
    ("archetype_ambitious", "The Ambitious Sovereign", "#14",
     ("Ambitious Nature", "উচ্চাকাঙ্ক্ষী স্বভাব", "महत्वाकांक्षी स्वभाव"),
     ("You aim high and take charge. Listening to people below you will carry you further than command alone.",
      "আপনার লক্ষ্য উঁচু এবং আপনি দায়িত্ব নেন। শুধু আদেশের চেয়ে নিচের মানুষদের কথা শুনলে আরও এগোবেন।",
      "आपका लक्ष्य ऊँचा है और आप नेतृत्व लेते हैं। केवल आदेश से अधिक, नीचे के लोगों की बात सुनना आपको आगे ले जाएगा।")),
    ("archetype_artistic", "The Artistic Creator", "#15",
     ("Artistic Nature", "শিল্পীসুলভ স্বভাব", "कलात्मक स्वभाव"),
     ("Beauty, music and design feed you. Give your art fixed hours, and let someone help with accounts.",
      "সৌন্দর্য, সঙ্গীত ও নকশা আপনাকে প্রাণ দেয়। শিল্পের জন্য নির্দিষ্ট সময় রাখুন, হিসাবপত্রে কারও সাহায্য নিন।",
      "सौंदर्य, संगीत और डिज़ाइन आपको ऊर्जा देते हैं। कला को निश्चित समय दें और हिसाब-किताब में किसी की मदद लें।")),
    ("archetype_confident", "The Self-Confident Leader", "#16",
     ("Confident Nature", "আত্মবিশ্বাসী স্বভাব", "आत्मविश्वासी स्वभाव"),
     ("You stay calm when others panic, and people follow that. Keep learning when things are easy.",
      "অন্যরা ঘাবড়ালেও আপনি শান্ত থাকেন, তাই মানুষ আপনাকে মানে। সহজ সময়েও শেখা চালিয়ে যান।",
      "दूसरों के घबराने पर भी आप शांत रहते हैं, इसलिए लोग आपका अनुसरण करते हैं। आसान समय में भी सीखते रहें।")),
    ("archetype_contemplative", "The Contemplative Deep Thinker", "",
     ("Thoughtful Nature", "চিন্তাশীল স্বভাব", "विचारशील स्वभाव"),
     ("You think long before you speak and prefer meaning to applause. Too many options can confuse you, so write them down and decide.",
      "আপনি কথা বলার আগে অনেক ভাবেন, প্রশংসার চেয়ে অর্থ খোঁজেন। বেশি বিকল্পে দ্বিধা আসতে পারে; লিখে নিয়ে সিদ্ধান্ত নিন।",
      "आप बोलने से पहले बहुत सोचते हैं और प्रशंसा से अधिक अर्थ चाहते हैं। अधिक विकल्प उलझा सकते हैं; लिखकर निर्णय लें।")),
    ("archetype_ascetic", "The Detached Ascetic Sage", "#8",
     ("Detached, Spiritual Nature", "নিরাসক্ত ও আধ্যাত্মিক স্বভাব", "विरक्त और आध्यात्मिक स्वभाव"),
     ("You need little and look inward. Pilgrimage and meditation strengthen you; keep worldly duties up to date as well.",
      "আপনার প্রয়োজন অল্প, দৃষ্টি অন্তরের দিকে। তীর্থ ও ধ্যান আপনাকে শক্তি দেয়; সংসারের দায়িত্বও ঠিক রাখুন।",
      "आपकी ज़रूरतें कम हैं और दृष्टि भीतर की ओर है। तीर्थ और ध्यान आपको बल देते हैं; सांसारिक कर्तव्य भी पूरे रखें।")),
    ("archetype_intense", "The Passionate Intensity Seeker", "#4, #11",
     ("Intense Emotional Nature", "তীব্র আবেগের স্বভাব", "तीव्र भावनात्मक स्वभाव"),
     ("You feel strongly and want a clear answer in love and work. When jealousy or a sense of lack rises, pause and ask before you assume.",
      "আপনার অনুভূতি তীব্র; ভালোবাসা ও কাজে স্পষ্ট উত্তর চান। ঈর্ষা বা অভাববোধ এলে ধরে নেওয়ার আগে থেমে জিজ্ঞেস করুন।",
      "आपकी भावनाएँ तीव्र हैं; प्रेम और काम में साफ़ उत्तर चाहते हैं। ईर्ष्या या कमी का भाव उठे तो मान लेने से पहले रुककर पूछें।")),
    ("archetype_focused", "The Laser-Focused Scholar", "",
     ("Concentrated Mind", "একাগ্র মন", "एकाग्र मन"),
     ("You can stay with one subject for hours, which favours research and higher study. Take breaks to rest the eyes and mind.",
      "আপনি ঘণ্টার পর ঘণ্টা এক বিষয়ে থাকতে পারেন, যা গবেষণা ও উচ্চশিক্ষায় সহায়ক। চোখ ও মনকে বিশ্রাম দিতে বিরতি নিন।",
      "आप घंटों एक विषय पर टिक सकते हैं, जो शोध और उच्च शिक्षा में सहायक है। आँखों और मन को विश्राम देने के लिए विराम लें।")),
):
    _add(
        PalmFeature.TEMPERAMENT_ARCHETYPE, _option, "archetype_name", _title, "Temperament",
        f"Nature through palm.docx {_number}".strip(), 16, _label, _meaning,
    )

#: Readable names for the measurements these rules cite.
METRIC_NAMES: dict[str, tuple[str, str, str]] = {
    "earth variation": ("Life line path", "জীবনরেখার পথ", "जीवन रेखा का पथ"),
    "foreign travel verdict": ("Travel signs show", "ভ্রমণ চিহ্নের ফল", "यात्रा चिह्नों का फल"),
    "loop loop rhythm": ("Loop of Rhythm", "ছন্দ কুণ্ডল", "ताल कुंडल"),
    "loop loop nature outer": ("Loop of Nature (outer)", "প্রকৃতি কুণ্ডল (বহির্মুখী)", "प्रकृति कुंडल (बाह्य)"),
    "loop loop nature inner": ("Loop of Nature (inner)", "প্রকৃতি কুণ্ডল (অন্তর্মুখী)", "प्रकृति कुंडल (आंतरिक)"),
    "loop loop mystery": ("Loop of Mystery", "রহস্য কুণ্ডল", "रहस्य कुंडल"),
    "loop composite moon": ("Double loop on Moon", "চন্দ্রে দ্বৈত কুণ্ডল", "चंद्र पर दोहरा कुंडल"),
    "loop whorl moon": ("Whorl on Moon", "চন্দ্রে চক্র", "चंद्र पर चक्र"),
    "loop whorl venus": ("Whorl on Venus", "শুক্রে চক্র", "शुक्र पर चक्र"),
    "loop arch moon": ("Arch on Moon", "চন্দ্রে চাপ", "चंद्र पर मेहराब"),
    "marriage card 2": ("Marriage Card 2", "বিবাহ কার্ড ২", "विवाह कार्ड 2"),
    "marriage card 3": ("Marriage Card 3", "বিবাহ কার্ড ৩", "विवाह कार्ड 3"),
    "marriage card 4": ("Marriage Card 4", "বিবাহ কার্ড ৪", "विवाह कार्ड 4"),
    "marriage card 10": ("Marriage Card 10", "বিবাহ কার্ড ১০", "विवाह कार्ड 10"),
}

VALUE_WORDS: dict[str, tuple[str, str, str]] = {
    "1_modest_venus": ("close to the thumb (#1)", "বৃদ্ধাঙ্গুষ্ঠের কাছে (#১)", "अंगूठे के पास (#1)"),
    "2_city_ketu_sanyas": ("long, towards the wrist (#2)", "দীর্ঘ, মণিবন্ধমুখী (#২)", "लंबी, मणिबंध की ओर (#2)"),
    "3_foreign_settlement": ("towards the Moon mount (#3)", "চন্দ্র পর্বতমুখী (#৩)", "चंद्र पर्वत की ओर (#3)"),
    "4_return_homeland": ("returns to Venus (#4)", "শুক্রে ফেরা (#৪)", "शुक्र की ओर वापसी (#4)"),
    "5_short_vitality_fertility": ("short (#5)", "ছোট (#৫)", "छोटी (#5)"),
    "6_fate_supported_shift": ("carried by the fate line (#6)", "ভাগ্যরেখায় ধরা (#৬)", "भाग्य रेखा से सँभली (#6)"),
    **{key: title for key, (title, _text) in VERDICTS.items()},
    **{entry["conditions"][0]["equals"]: (entry["label"], BN_HI[entry["option"]][0], BN_HI[entry["option"]][2])
       for entry in SEED if entry["feature"] == PalmFeature.TEMPERAMENT_ARCHETYPE.value},
}
