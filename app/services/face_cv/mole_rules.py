"""Mole (til) locations and their readings.

Source: the client's moleology document, MOL in
`Resource Documents/FACE-READING-CANON.md` §4 (`moleology-til-shastra-hi.pdf`,
delivered 3 Dec 2026). It gives 37 rows, which split into the 43 locations
below wherever the document reads the right and left (or upper and lower)
side differently.

The *rules* (which location means what, for men and for women) are the
client's. Every sentence here is written fresh, as the project's licence rule
requires. `status` is "draft" until the client's astrologer approves the table
(canon §10.3, question Q2); the API reports it so the app can say so.

Sides are always the person's own (anatomical) right and left.

Anchors place each location on the MediaPipe face mesh. An anchor is either
`(landmark, du, dv)`, a landmark shifted by `du` along the face's
right-to-left axis and `dv` down its vertical axis (both in face widths), or
`("lerp", a, b, t)`, the point `t` of the way from landmark `a` to `b`.
`auto=False` locations (the ears) lie outside the face mesh: the detector
never reports them, but a user can tap them.
"""

from __future__ import annotations

from typing import Any

from app.data.face_course_moles import MONEY_POINTS, POINTS, ZONE_POINT

RULES_VERSION = "mol-2026-12-03.v1"
RULES_STATUS = "draft"  # becomes "approved" once the client's astrologer signs off

# (id, group, side, auto, anchors, names{en,bn,hi}, male{en,bn,hi}, female{en,bn,hi}, MOL page)
_ROWS: list[tuple] = [
    # ---- Forehead (MOL fig. 1, points 1–6) -----------------------------
    (
        "forehead_center",
        "forehead",
        "center",
        True,
        [(151, 0, 0)],
        ("Centre of forehead", "কপালের মাঝখান", "माथे के बीच"),
        (
            "Leadership and ambition, with responsibility arriving early in life.",
            "নেতৃত্ব ও উচ্চাকাঙ্ক্ষা; অল্প বয়সেই দায়িত্ব আসে।",
            "नेतृत्व और महत्वाकांक्षा; कम उम्र में ही ज़िम्मेदारी आती है।",
        ),
        (
            "Self-reliance, intuition and a thoughtful, deep mind.",
            "আত্মনির্ভরতা, অন্তর্দৃষ্টি ও গভীর চিন্তাশীল মন।",
            "आत्मनिर्भरता, अंतर्ज्ञान और गहरा चिंतनशील मन।",
        ),
        3,
    ),
    (
        "forehead_right",
        "forehead",
        "right",
        True,
        [(108, 0, 0)],
        ("Right side of forehead", "কপালের ডান দিক", "माथे का दायाँ भाग"),
        (
            "Career openings, confidence and steady finances.",
            "কর্মজীবনে সুযোগ, আত্মবিশ্বাস ও আর্থিক স্থিরতা।",
            "करियर के अवसर, आत्मविश्वास और आर्थिक स्थिरता।",
        ),
        (
            "Social standing and an early start to career success.",
            "সামাজিক সম্মান ও কর্মজীবনে প্রথম দিকেই সাফল্য।",
            "सामाजिक प्रतिष्ठा और करियर में जल्दी सफलता।",
        ),
        3,
    ),
    (
        "forehead_left",
        "forehead",
        "left",
        True,
        [(337, 0, 0)],
        ("Left side of forehead", "কপালের বাম দিক", "माथे का बायाँ भाग"),
        (
            "Success that comes through sustained effort and hard experience.",
            "নিরন্তর পরিশ্রম ও অভিজ্ঞতার মধ্য দিয়ে আসা সাফল্য।",
            "लगातार मेहनत और अनुभव से मिलने वाली सफलता।",
        ),
        (
            "A creative nature; a deep, flat mark here points to personal challenges.",
            "সৃজনশীল স্বভাব; গাঢ় ও সমতল তিল হলে ব্যক্তিগত বাধা নির্দেশ করে।",
            "रचनात्मक स्वभाव; गहरा और सपाट तिल व्यक्तिगत चुनौतियाँ दर्शाता है।",
        ),
        3,
    ),
    (
        "forehead_hairline",
        "forehead",
        "center",
        True,
        [(10, 0, 0.04), (109, 0, 0.04), (338, 0, 0.04)],
        ("Near the hairline", "চুলের রেখার কাছে", "हेयरलाइन के पास"),
        (
            "Travel, a change of place and changes in way of life.",
            "ভ্রমণ, স্থান পরিবর্তন ও জীবনধারায় বদল।",
            "यात्रा, स्थान परिवर्तन और जीवनशैली में बदलाव।",
        ),
        (
            "Settling away from family or birthplace, with chances to travel.",
            "পরিবার বা জন্মস্থান থেকে দূরে বসবাস ও ভ্রমণের সুযোগ।",
            "परिवार या जन्मस्थान से दूर बसना और यात्रा के अवसर।",
        ),
        3,
    ),
    (
        "forehead_upper",
        "forehead",
        "center",
        True,
        [("lerp", 10, 151, 0.5)],
        ("Upper forehead", "কপালের উপরের অংশ", "माथे का ऊपरी भाग"),
        (
            "High aims, far-sighted thinking and ambition.",
            "উঁচু লক্ষ্য, দূরদর্শী চিন্তা ও উচ্চাকাঙ্ক্ষা।",
            "ऊँचे लक्ष्य, दूरदर्शी सोच और महत्वाकांक्षा।",
        ),
        (
            "Leadership and the confidence to decide independently.",
            "নেতৃত্বের ক্ষমতা ও স্বাধীনভাবে সিদ্ধান্ত নেওয়ার আত্মবিশ্বাস।",
            "नेतृत्व क्षमता और स्वतंत्र निर्णय लेने का आत्मविश्वास।",
        ),
        3,
    ),
    (
        "forehead_lower",
        "forehead",
        "center",
        True,
        [("lerp", 151, 9, 0.6)],
        ("Lower forehead", "কপালের নিচের অংশ", "माथे का निचला भाग"),
        (
            "Practical thinking and quick decisions.",
            "বাস্তববুদ্ধি ও দ্রুত সিদ্ধান্ত নেওয়ার ক্ষমতা।",
            "व्यावहारिक सोच और तुरंत निर्णय लेने की क्षमता।",
        ),
        (
            "Decisions led by feeling, and sensitivity in relationships.",
            "আবেগ দিয়ে সিদ্ধান্ত এবং সম্পর্কে সংবেদনশীলতা।",
            "भावना से लिए गए निर्णय और रिश्तों में संवेदनशीलता।",
        ),
        3,
    ),
    # ---- Eyebrows (MOL p.4 A) ------------------------------------------
    (
        "eyebrow_right",
        "eyebrow",
        "right",
        True,
        [(105, 0, 0), (66, 0, 0)],
        ("Right eyebrow", "ডান ভ্রু", "दाईं भौंह"),
        (
            "Financial opportunity and an active working life.",
            "আর্থিক সুযোগ ও কর্মব্যস্ত জীবন।",
            "आर्थिक अवसर और सक्रिय कार्यजीवन।",
        ),
        (
            "Prosperity and happiness in family life.",
            "সমৃদ্ধি ও পারিবারিক সুখ।",
            "समृद्धि और पारिवारिक सुख।",
        ),
        4,
    ),
    (
        "eyebrow_left",
        "eyebrow",
        "left",
        True,
        [(334, 0, 0), (296, 0, 0)],
        ("Left eyebrow", "বাম ভ্রু", "बाईं भौंह"),
        (
            "An emotional, sensitive temperament.",
            "আবেগপ্রবণ ও সংবেদনশীল মেজাজ।",
            "भावुक और संवेदनशील स्वभाव।",
        ),
        ("A gentle, sensitive nature.", "কোমল ও সংবেদনশীল প্রকৃতি।", "कोमल और संवेदनशील प्रकृति।"),
        4,
    ),
    (
        "between_brows",
        "eyebrow",
        "center",
        True,
        [("lerp", 9, 168, 0.35)],
        ("Between the eyebrows", "দুই ভ্রুর মাঝখান", "दोनों भौंहों के बीच"),
        (
            "Concentration, intelligence and a balanced life.",
            "একাগ্রতা, বুদ্ধিমত্তা ও ভারসাম্যপূর্ণ জীবন।",
            "एकाग्रता, बुद्धिमत्ता और संतुलित जीवन।",
        ),
        (
            "Good judgement, intuition and clear sight.",
            "সুবিবেচনা, অন্তর্দৃষ্টি ও স্পষ্ট দৃষ্টিভঙ্গি।",
            "समझदारी, अंतर्ज्ञान और स्पष्ट दृष्टि।",
        ),
        4,
    ),
    (
        "brow_inner",
        "eyebrow",
        "center",
        True,
        [(107, 0, 0), (336, 0, 0)],
        ("Inner end of an eyebrow", "ভ্রুর ভেতরের প্রান্ত", "भौंह का अंदरूनी हिस्सा"),
        ("A deep attachment to family.", "পরিবারের প্রতি গভীর টান।", "परिवार से गहरा लगाव।"),
        (
            "Close family bonds and mutual support.",
            "পরিবারের সঙ্গে নিবিড় বন্ধন ও সহযোগিতা।",
            "परिवार से गहरा जुड़ाव और सहयोग।",
        ),
        4,
    ),
    (
        "brow_outer",
        "eyebrow",
        "center",
        True,
        [(70, 0, 0), (300, 0, 0)],
        ("Outer end of an eyebrow", "ভ্রুর বাইরের প্রান্ত", "भौंह का बाहरी हिस्सा"),
        (
            "Travel and a wide circle of contacts.",
            "ভ্রমণ ও বিস্তৃত পরিচিতির পরিধি।",
            "यात्रा और व्यापक सामाजिक संपर्क।",
        ),
        ("Social ties and friendship.", "সামাজিক সম্পর্ক ও বন্ধুত্ব।", "सामाजिक संबंध और मित्रता।"),
        4,
    ),
    (
        "brow_above",
        "eyebrow",
        "center",
        True,
        [(105, 0, -0.06), (334, 0, -0.06)],
        ("Just above an eyebrow", "ভ্রুর ঠিক উপরে", "भौंह के ठीक ऊपर"),
        ("Ambition.", "উচ্চাকাঙ্ক্ষা।", "महत्वाकांक्षा।"),
        ("Confidence.", "আত্মবিশ্বাস।", "आत्मविश्वास।"),
        4,
    ),
    (
        "brow_below",
        "eyebrow",
        "center",
        True,
        [("lerp", 105, 159, 0.45), ("lerp", 334, 386, 0.45)],
        ("Just below an eyebrow", "ভ্রুর ঠিক নিচে", "भौंह के ठीक नीचे"),
        ("Emotional depth.", "আবেগের গভীরতা।", "भावनात्मक गहराई।"),
        ("Sensitivity.", "সংবেদনশীলতা।", "संवेदनशीलता।"),
        4,
    ),
    # ---- Eyes (MOL p.5 B) ----------------------------------------------
    (
        "eyelid_upper",
        "eye",
        "center",
        True,
        [(159, 0, -0.025), (386, 0, -0.025)],
        ("Upper eyelid", "চোখের উপরের পাতা", "ऊपरी पलक"),
        ("A thoughtful mind.", "চিন্তাশীল মন।", "विचारशील मन।"),
        ("A rich imagination.", "সমৃদ্ধ কল্পনাশক্তি।", "समृद्ध कल्पनाशीलता।"),
        5,
    ),
    (
        "eyelid_lower",
        "eye",
        "center",
        True,
        [(145, 0, 0.022), (374, 0, 0.022)],
        ("Lower eyelid", "চোখের নিচের পাতা", "निचली पलक"),
        ("An emotional temperament.", "আবেগপ্রবণ মেজাজ।", "भावुक स्वभाव।"),
        ("Strong emotional attachment.", "গভীর মানসিক টান।", "गहरा भावनात्मक लगाव।"),
        5,
    ),
    (
        "under_eye_right",
        "eye",
        "right",
        True,
        [(145, 0, 0.07)],
        ("Under the right eye", "ডান চোখের নিচে", "दाईं आँख के नीचे"),
        (
            "Responsibility and devotion in relationships.",
            "সম্পর্কে দায়িত্ববোধ ও নিষ্ঠা।",
            "रिश्तों में ज़िम्मेदारी और समर्पण।",
        ),
        ("An emotional, sensitive nature.", "আবেগপ্রবণ ও সংবেদনশীল স্বভাব।", "भावुक और संवेदनशील स्वभाव।"),
        5,
    ),
    (
        "under_eye_left",
        "eye",
        "left",
        True,
        [(374, 0, 0.07)],
        ("Under the left eye", "বাম চোখের নিচে", "बाईं आँख के नीचे"),
        ("Sensitivity and a soft heart.", "সংবেদনশীলতা ও কোমল হৃদয়।", "संवेदनशीलता और कोमल हृदय।"),
        ("Emotional depth and empathy.", "আবেগের গভীরতা ও সহমর্মিতা।", "भावनात्मक गहराई और सहानुभूति।"),
        5,
    ),
    (
        "eye_outer_right",
        "eye",
        "right",
        True,
        [(33, -0.055, 0)],
        ("Outer corner of the right eye", "ডান চোখের বাইরের কোণ", "दाईं आँख का बाहरी कोना"),
        ("Good social ties and honesty.", "ভালো সামাজিক সম্পর্ক ও সততা।", "अच्छे सामाजिक संबंध और ईमानदारी।"),
        ("Charm and easy conversation.", "আকর্ষণ ও সহজ আলাপচারিতা।", "आकर्षण और सहज बातचीत।"),
        5,
    ),
    (
        "eye_outer_left",
        "eye",
        "left",
        True,
        [(263, 0.055, 0)],
        ("Outer corner of the left eye", "বাম চোখের বাইরের কোণ", "बाईं आँख का बाहरी कोना"),
        ("Deep emotional experiences.", "গভীর মানসিক অভিজ্ঞতা।", "गहरे भावनात्मक अनुभव।"),
        ("Love and sensitivity.", "প্রেম ও সংবেদনশীলতা।", "प्रेम और संवेदनशीलता।"),
        5,
    ),
    # ---- Nose (MOL p.5 A) ----------------------------------------------
    (
        "nose_root",
        "nose",
        "center",
        True,
        [(168, 0, 0)],
        ("Top of the nose bridge", "নাকের গোড়া", "नाक की जड़"),
        (
            "Ambition and a hard-working nature.",
            "উচ্চাকাঙ্ক্ষা ও পরিশ্রমী স্বভাব।",
            "महत्वाकांक्षा और मेहनती स्वभाव।",
        ),
        ("Confidence and clear goals.", "আত্মবিশ্বাস ও স্পষ্ট লক্ষ্য।", "आत्मविश्वास और स्पष्ट लक्ष्य।"),
        5,
    ),
    (
        "nose_middle",
        "nose",
        "center",
        True,
        [("lerp", 197, 195, 0.5)],
        ("Middle of the nose", "নাকের মাঝখান", "नाक के बीच"),
        (
            "Careful, considered money decisions.",
            "ভেবেচিন্তে নেওয়া আর্থিক সিদ্ধান্ত।",
            "सोच-समझकर लिए गए आर्थिक निर्णय।",
        ),
        (
            "Practical thinking and a talent for managing.",
            "বাস্তববুদ্ধি ও পরিচালনার দক্ষতা।",
            "व्यावहारिक सोच और प्रबंधन क्षमता।",
        ),
        5,
    ),
    (
        "nose_tip",
        "nose",
        "center",
        True,
        [(4, 0, 0), (1, 0, 0)],
        ("Tip of the nose", "নাকের ডগা", "नाक की नोक"),
        (
            "Haste, and a tendency for expenses to rise.",
            "তাড়াহুড়ো এবং খরচ বেড়ে যাওয়ার প্রবণতা।",
            "जल्दबाज़ी और खर्च बढ़ने की प्रवृत्ति।",
        ),
        (
            "Charm, with a habit of spending.",
            "আকর্ষণ, সঙ্গে খরচের অভ্যাস।",
            "आकर्षण, साथ में खर्च करने की आदत।",
        ),
        5,
    ),
    (
        "nose_right",
        "nose",
        "right",
        True,
        [(6, -0.05, 0.04)],
        ("Right side of the nose", "নাকের ডান পাশ", "नाक की दाईं तरफ"),
        (
            "Opportunity and a good flow of money.",
            "সুযোগ ও অর্থের ভালো প্রবাহ।",
            "अवसर और धन का अच्छा प्रवाह।",
        ),
        ("Financial independence.", "আর্থিক স্বাধীনতা।", "आर्थिक स्वतंत्रता।"),
        5,
    ),
    (
        "nose_left",
        "nose",
        "left",
        True,
        [(6, 0.05, 0.04)],
        ("Left side of the nose", "নাকের বাম পাশ", "नाक की बाईं तरफ"),
        ("Financial ups and downs.", "আর্থিক ওঠানামা।", "आर्थिक उतार-चढ़ाव।"),
        ("A tendency to spend.", "খরচ করার প্রবণতা।", "खर्च करने की प्रवृत्ति।"),
        5,
    ),
    (
        "nostril_right",
        "nose",
        "right",
        True,
        [(98, -0.035, 0)],
        ("Beside the right nostril", "ডান নাসারন্ধ্রের পাশে", "दाएँ नथुने के पास"),
        ("An active, energetic nature.", "সক্রিয় ও কর্মঠ স্বভাব।", "सक्रिय और ऊर्जावान स्वभाव।"),
        ("A sociable nature.", "মিশুকে স্বভাব।", "मिलनसार स्वभाव।"),
        5,
    ),
    (
        "nostril_left",
        "nose",
        "left",
        True,
        [(327, 0.035, 0)],
        ("Beside the left nostril", "বাম নাসারন্ধ্রের পাশে", "बाएँ नथुने के पास"),
        ("An emotional nature.", "আবেগপ্রবণ স্বভাব।", "भावुक स्वभाव।"),
        ("A sensitive nature.", "সংবেদনশীল স্বভাব।", "संवेदनशील स्वभाव।"),
        5,
    ),
    # ---- Cheeks and ears (MOL pp.5–6 B) ----------------------------------
    (
        "cheek_right",
        "cheek",
        "right",
        True,
        [(205, 0, 0)],
        ("Right cheek", "ডান গাল", "दायाँ गाल"),
        (
            "Confidence and influence at work.",
            "আত্মবিশ্বাস ও কর্মক্ষেত্রে প্রভাব।",
            "आत्मविश्वास और कार्यक्षेत्र में प्रभाव।",
        ),
        ("Social standing and respect.", "সামাজিক মর্যাদা ও সম্মান।", "सामाजिक प्रतिष्ठा और सम्मान।"),
        5,
    ),
    (
        "cheek_left",
        "cheek",
        "left",
        True,
        [(425, 0, 0)],
        ("Left cheek", "বাম গাল", "बायाँ गाल"),
        ("Sensitivity and serious thought.", "সংবেদনশীলতা ও গভীর চিন্তা।", "संवेदनशीलता और गंभीर विचार।"),
        ("An emotional, artistic nature.", "আবেগপ্রবণ ও শিল্পমনস্ক স্বভাব।", "भावुक और कलात्मक स्वभाव।"),
        5,
    ),
    (
        "cheek_upper",
        "cheek",
        "center",
        True,
        [(50, 0, -0.02), (280, 0, -0.02)],
        ("Upper cheek", "গালের উপরের অংশ", "गाल का ऊपरी भाग"),
        ("Ambition.", "উচ্চাকাঙ্ক্ষা।", "महत्वाकांक्षा।"),
        ("Popularity.", "জনপ্রিয়তা।", "लोकप्रियता।"),
        6,
    ),
    (
        "cheek_lower",
        "cheek",
        "center",
        True,
        [(205, 0, 0.1), (425, 0, 0.1)],
        ("Lower cheek", "গালের নিচের অংশ", "गाल का निचला भाग"),
        ("A sense of responsibility.", "দায়িত্ববোধ।", "ज़िम्मेदारी की भावना।"),
        ("Attachment to family.", "পরিবারের প্রতি টান।", "परिवार से लगाव।"),
        6,
    ),
    (
        "cheek_near_ear",
        "cheek",
        "center",
        True,
        [(234, 0.07, 0.02), (454, -0.07, 0.02)],
        ("Cheek near the ear", "কানের কাছে গালে", "कान के पास गाल पर"),
        ("Networking, contacts and travel.", "যোগাযোগ, পরিচিতি ও ভ্রমণ।", "संपर्क, नेटवर्किंग और यात्रा।"),
        ("Social ties and cooperation.", "সামাজিক সম্পর্ক ও সহযোগিতা।", "सामाजिक संबंध और सहयोग।"),
        6,
    ),
    (
        "ear_right",
        "ear",
        "right",
        False,
        [(234, -0.06, 0)],
        ("Right ear", "ডান কান", "दायाँ कान"),
        ("Intelligence.", "বুদ্ধিমত্তা।", "बुद्धिमत्ता।"),
        ("Good sense.", "সুবুদ্ধি।", "समझदारी।"),
        6,
    ),
    (
        "ear_left",
        "ear",
        "left",
        False,
        [(454, 0.06, 0)],
        ("Left ear", "বাম কান", "बायाँ कान"),
        ("Sensitivity.", "সংবেদনশীলতা।", "संवेदनशीलता।"),
        ("Intuition.", "অন্তর্দৃষ্টি।", "अंतर्ज्ञान।"),
        6,
    ),
    (
        "earlobe",
        "ear",
        "center",
        False,
        [(132, -0.05, 0.03), (361, 0.05, 0.03)],
        ("Earlobe", "কানের লতি", "कान की लौ"),
        (
            "Prosperity and an easy early life.",
            "সমৃদ্ধি ও সহজ প্রথম জীবন।",
            "समृद्धि और सहज प्रारंभिक जीवन।",
        ),
        ("Good fortune and financial security.", "সৌভাগ্য ও আর্থিক নিরাপত্তা।", "सौभाग्य और आर्थिक सुरक्षा।"),
        6,
    ),
    (
        "behind_ear",
        "ear",
        "center",
        False,
        [(234, -0.13, 0.02), (454, 0.13, 0.02)],
        ("Behind the ear", "কানের পেছনে", "कान के पीछे"),
        (
            "A private nature and plans kept to oneself.",
            "নিজস্ব স্বভাব ও গোপন পরিকল্পনা।",
            "निजी स्वभाव और गुप्त योजनाएँ।",
        ),
        ("Privacy and self-restraint.", "গোপনীয়তা ও আত্মসংযম।", "गोपनीयता और आत्मसंयम।"),
        6,
    ),
    # ---- Lips, chin, jaw (MOL p.6) -------------------------------------
    (
        "upper_lip",
        "mouth",
        "center",
        True,
        [(0, 0, 0), (37, 0, 0), (267, 0, 0), ("lerp", 2, 0, 0.5)],
        ("Upper lip", "উপরের ঠোঁট", "ऊपरी होंठ"),
        (
            "A gift for conversation, charm and a love of good food.",
            "কথা বলার দক্ষতা, আকর্ষণ ও ভালো খাবারের প্রতি টান।",
            "बातचीत की कला, आकर्षण और अच्छे भोजन का शौक।",
        ),
        (
            "Sociable, attractive and well spoken.",
            "মিশুকে, আকর্ষণীয় ও বাকপটু।",
            "मिलनसार, आकर्षक और वाकपटु।",
        ),
        6,
    ),
    (
        "lower_lip",
        "mouth",
        "center",
        True,
        [(17, 0, 0), (84, 0, 0), (314, 0, 0)],
        ("Lower lip", "নিচের ঠোঁট", "निचला होंठ"),
        (
            "Good taste and an interest in the arts.",
            "রুচিবোধ ও শিল্পের প্রতি আগ্রহ।",
            "अच्छी रुचि और कला में दिलचस्पी।",
        ),
        ("Creativity and a sense of beauty.", "সৃজনশীলতা ও সৌন্দর্যবোধ।", "रचनात्मकता और सौंदर्यबोध।"),
        6,
    ),
    (
        "lip_corner",
        "mouth",
        "center",
        True,
        [(61, -0.025, 0), (291, 0.025, 0)],
        ("Corner of the mouth", "ঠোঁটের কোণে", "होंठ के कोने पर"),
        (
            "Communication skills and a head for business.",
            "যোগাযোগ দক্ষতা ও ব্যবসায়িক বুদ্ধি।",
            "संवाद कौशल और व्यापारिक समझ।",
        ),
        ("A friendly, popular nature.", "বন্ধুসুলভ ও জনপ্রিয় স্বভাব।", "मिलनसार और लोकप्रिय स्वभाव।"),
        6,
    ),
    (
        "below_lip",
        "mouth",
        "center",
        True,
        [("lerp", 17, 152, 0.35)],
        ("Just below the lower lip", "নিচের ঠোঁটের ঠিক নিচে", "होंठ के ठीक नीचे"),
        ("Practical thinking and restraint.", "বাস্তববুদ্ধি ও সংযম।", "व्यावहारिक सोच और संयम।"),
        ("Care for the family.", "পরিবারের প্রতি যত্নশীলতা।", "परिवार की देखभाल।"),
        6,
    ),
    (
        "chin_center",
        "chin",
        "center",
        True,
        [("lerp", 17, 152, 0.72)],
        ("Centre of the chin", "চিবুকের মাঝখান", "ठोड़ी के बीच"),
        (
            "Strong will and a stable later life.",
            "দৃঢ় ইচ্ছাশক্তি ও স্থির উত্তরজীবন।",
            "दृढ़ इच्छाशक्ति और स्थिर उत्तरार्ध।",
        ),
        (
            "Stability, patience and a balanced life.",
            "স্থিরতা, ধৈর্য ও ভারসাম্যপূর্ণ জীবন।",
            "स्थिरता, धैर्य और संतुलित जीवन।",
        ),
        6,
    ),
    (
        "chin_right",
        "chin",
        "right",
        True,
        [(152, -0.11, -0.05)],
        ("Right side of the chin", "চিবুকের ডান দিক", "ठोड़ी के दाईं ओर"),
        ("Responsibility in career.", "কর্মজীবনে দায়িত্ব।", "करियर में ज़िम्मेदारी।"),
        ("Financial stability.", "আর্থিক স্থিরতা।", "आर्थिक स्थिरता।"),
        6,
    ),
    (
        "chin_left",
        "chin",
        "left",
        True,
        [(152, 0.11, -0.05)],
        ("Left side of the chin", "চিবুকের বাম দিক", "ठोड़ी के बाईं ओर"),
        ("Change and struggle.", "পরিবর্তন ও সংগ্রাম।", "बदलाव और संघर्ष।"),
        ("Deep emotional experiences.", "গভীর মানসিক অভিজ্ঞতা।", "गहरे भावनात्मक अनुभव।"),
        6,
    ),
    (
        "jaw",
        "chin",
        "center",
        True,
        [(172, 0.02, 0), (397, -0.02, 0), (136, 0.02, 0), (365, -0.02, 0)],
        ("Jaw", "চোয়াল", "जबड़ा"),
        (
            "Staying power when things get hard.",
            "কঠিন পরিস্থিতিতেও টিকে থাকার শক্তি।",
            "कठिन परिस्थितियों में टिके रहने की दृढ़ता।",
        ),
        ("Self-reliance and resolve.", "আত্মনির্ভরতা ও সংকল্প।", "आत्मनिर्भरता और संकल्प शक्ति।"),
        6,
    ),
]


def _pack(t: tuple) -> dict[str, str]:
    return {"en": t[0], "bn": t[1], "hi": t[2]}


MOLE_ZONES: dict[str, dict[str, Any]] = {
    r[0]: {
        "id": r[0],
        "group": r[1],
        "side": r[2],
        "auto": r[3],
        "anchors": r[4],
        "name": _pack(r[5]),
        "male": _pack(r[6]),
        "female": _pack(r[7]),
        "source": f"MOL p.{r[8]}",
    }
    for r in _ROWS
}

# right <-> left counterpart for every sided zone, used when a photo is mirrored
MIRROR: dict[str, str] = {}
for _zid, _z in MOLE_ZONES.items():
    if _z["side"] == "right":
        _other = _zid.replace("right", "left")
        if _other in MOLE_ZONES:
            MIRROR[_zid] = _other
            MIRROR[_other] = _zid

# Mole qualities (MOL pp.6–7) — added to the location reading.
QUALITY_TEXT: dict[str, dict[str, str]] = {
    "black": {
        "en": "A dark, clearly edged mark is read as resolve and courage.",
        "bn": "স্পষ্ট কিনারার গাঢ় তিল দৃঢ় সংকল্প ও সাহস নির্দেশ করে।",
        "hi": "स्पष्ट किनारे वाला गहरा तिल दृढ़ संकल्प और साहस दर्शाता है।",
    },
    "brown": {
        "en": "A brown mark leans the reading toward balance and practicality.",
        "bn": "বাদামি তিল ভারসাম্য ও বাস্তববুদ্ধির দিকে ইঙ্গিত দেয়।",
        "hi": "भूरा तिल संतुलन और व्यावहारिकता की ओर संकेत करता है।",
    },
    "red": {
        "en": "A reddish mark adds energy and enthusiasm.",
        "bn": "লালচে তিল উদ্যম ও উৎসাহ যোগ করে।",
        "hi": "लाल तिल ऊर्जा और उत्साह जोड़ता है।",
    },
    "twin": {
        "en": (
            "Two marks together suggest a two-sided nature or two chances at once; "
            "results tend to come mixed and later."
        ),
        "bn": "পাশাপাশি দুটি তিল দ্বৈত স্বভাব বা একসঙ্গে দুটি সুযোগ বোঝায়; ফল মিশ্র ও দেরিতে আসে।",
        "hi": "पास-पास दो तिल दोहरे स्वभाव या एक साथ दो अवसरों का संकेत हैं; फल मिला-जुला और देर से मिलता है।",
    },
}

MEDICAL_TEXT = {
    "en": (
        "The size, edge or colour of this mark is one a dermatologist should look at. "
        "We don't read it."
    ),
    "bn": "এই দাগের আকার, কিনারা বা রং একজন চর্মরোগ বিশেষজ্ঞকে দেখানো উচিত। আমরা এটির ফল বলি না।",
    "hi": "इस निशान का आकार, किनारा या रंग किसी त्वचा विशेषज्ञ को दिखाना चाहिए। हम इसका फल नहीं बताते।",
}

COSMETIC_TEXT = {
    "en": (
        "This looks like a bindi or tilak, so it isn't read as a mole. "
        "Mark it as a mole if it is one."
    ),
    "bn": "এটি টিপ বা তিলক বলে মনে হচ্ছে, তাই তিল হিসেবে পড়া হয়নি। এটি তিল হলে চিহ্নিত করুন।",
    "hi": "यह बिंदी या तिलक जैसा दिखता है, इसलिए इसे तिल नहीं माना गया। अगर यह तिल है तो चिह्नित करें।",
}

POLARITY_LABEL = {
    "favourable": {"en": "Favourable side", "bn": "শুভ দিক", "hi": "शुभ पक्ष"},
    "mixed": {"en": "Mixed", "bn": "মিশ্র", "hi": "मिश्रित"},
    "neutral": {"en": "Centre line", "bn": "মধ্যরেখা", "hi": "मध्य रेखा"},
}


def polarity_for(side: str, gender: str) -> str:
    """Traditional Samudrika side rule (MOL p.2): right favours men, left women."""
    if side == "center":
        return "neutral"
    favoured = "left" if gender == "female" else "right"
    return "favourable" if side == favoured else "mixed"


def chart_text(point: str | None, gender: str, colour: str | None) -> tuple[str, str, str] | None:
    """The numbered chart's words for a mole at `point`, or None off the chart."""
    row = POINTS.get(point or "")
    if row is None:
        return None
    key = "f" if gender == "female" and "f" in row else "m" if gender != "female" and "m" in row else "b"
    if key not in row or row[key][0].startswith(("No special result", "A neutral point")):
        return None
    parts = [row[key]]
    shade = {"black": "black", "red": "red"}.get(colour or "")
    if shade and f"{key}.{shade}" in row:
        parts.append(row[f"{key}.{shade}"])
    return tuple(" ".join(part[i] for part in parts) for i in range(3))  # type: ignore[return-value]


def interpret(
    zone_id: str,
    gender: str,
    *,
    colour: str | None = None,
    twin: bool = False,
    medical_flag: bool = False,
    cosmetic_suspect: bool = False,
    mirrored: bool = False,
    chart_point: str | None = None,
) -> dict[str, Any] | None:
    """Reading for one mole. `mirrored` swaps right and left first.

    `chart_point` is the numbered point of the course's chart the mole lies on
    ("" when it lies on none). Left out, or on a mirrored photo, the point
    usual for the place is used.
    """
    if mirrored:
        zone_id = MIRROR.get(zone_id, zone_id)
        if chart_point != "":
            chart_point = None
    if chart_point is None:
        chart_point = ZONE_POINT.get(zone_id, "")
    zone = MOLE_ZONES.get(zone_id)
    if zone is None:
        return None
    gender = "female" if gender == "female" else "male"
    polarity = polarity_for(zone["side"], gender)

    def text(lang: str) -> str:
        if medical_flag:
            return MEDICAL_TEXT[lang]
        if cosmetic_suspect:
            return COSMETIC_TEXT[lang]
        parts = [zone[gender][lang]]
        if colour in QUALITY_TEXT:
            parts.append(QUALITY_TEXT[colour][lang])
        if twin:
            parts.append(QUALITY_TEXT["twin"][lang])
        return " ".join(parts)

    readable = not medical_flag and not cosmetic_suspect
    chart = chart_text(chart_point, gender, colour) if readable else None
    return {
        "zone_id": zone_id,
        "group": zone["group"],
        "side": zone["side"],
        "name_en": zone["name"]["en"],
        "name_bn": zone["name"]["bn"],
        "name_hi": zone["name"]["hi"],
        "interpretation_en": text("en"),
        "interpretation_bn": text("bn"),
        "interpretation_hi": text("hi"),
        "polarity": polarity if readable else "neutral",
        "polarity_label": POLARITY_LABEL[polarity if readable else "neutral"],
        # kept for older clients: true unless the side rule makes it mixed
        "is_auspicious": readable and polarity != "mixed",
        "readable": readable,
        "medical_flag": medical_flag,
        "cosmetic_suspect": cosmetic_suspect,
        "colour": colour,
        "twin": twin,
        "gender_used": gender,
        "source": zone["source"],
        "rules_version": RULES_VERSION,
        "rules_status": RULES_STATUS,
        # The client's numbered mole chart: a second reading for the exact point.
        "chart_point": chart_point or None,
        "chart_money": chart_point in MONEY_POINTS,
        "chart_en": chart[0] if chart else "",
        "chart_bn": chart[1] if chart else "",
        "chart_hi": chart[2] if chart else "",
    }
