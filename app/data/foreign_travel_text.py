"""Wording of the foreign-travel reading, in English, Bengali and Hindi.

Palm meanings come from the client's palmistry material (Earth line.docx, Jupiter
finger.docx, the Arun Pandit e-book, Rahul Sharma's notes and the class images);
chart meanings follow the client's reference on abroad travel and settlement. They
are written afresh here. Wording stays with "suggests" and "tends to": a sign is an
indication, never a visa decision.
"""

from __future__ import annotations

T3 = tuple[str, str, str]

#: id -> (title, what it suggests, source)
PALM_SIGNS: dict[str, tuple[T3, T3, str]] = {
    "life_moon_fork": (
        ("Life line branch towards the Moon mount", "জীবনরেখা থেকে চন্দ্র পর্বতের দিকে শাখা", "जीवन रेखा से चंद्र पर्वत की ओर शाखा"),
        ("The life line divides and one branch heads for the Moon mount. This is the clearest palm sign of settling far from the birthplace, while the other branch keeps the tie with home.",
         "জীবনরেখা ভাগ হয়ে একটি শাখা চন্দ্র পর্বতের দিকে গেছে। জন্মস্থান থেকে দূরে বা বিদেশে স্থায়ী হওয়ার এটাই হাতের সবচেয়ে স্পষ্ট চিহ্ন; অন্য শাখাটি দেশের সঙ্গে যোগ বজায় রাখে।",
         "जीवन रेखा बँटकर उसकी एक शाखा चंद्र पर्वत की ओर गई है। जन्मस्थान से दूर या विदेश में बसने का यह हाथ का सबसे स्पष्ट चिह्न है; दूसरी शाखा घर से जुड़ाव बनाए रखती है।"),
        "Earth line.docx #3; client palm images",
    ),
    "life_ends_moon": (
        ("Life line ends on the Moon mount", "জীবনরেখা চন্দ্র পর্বতে শেষ হয়েছে", "जीवन रेखा चंद्र पर्वत पर समाप्त"),
        ("The life line itself finishes on the Moon side of the palm. This suggests moving abroad, settling there and adapting to another culture.",
         "জীবনরেখা নিজেই হাতের চন্দ্রের দিকে গিয়ে শেষ হয়েছে। এটি বিদেশে গিয়ে বসবাস ও অন্য সংস্কৃতির সঙ্গে মানিয়ে নেওয়ার ইঙ্গিত দেয়।",
         "जीवन रेखा स्वयं हथेली के चंद्र भाग में जाकर समाप्त होती है। यह विदेश जाकर बसने और दूसरी संस्कृति में ढलने का संकेत है।"),
        "Earth line.docx #3",
    ),
    "life_returns_home": (
        ("Wide life line curving back to Venus", "প্রশস্ত জীবনরেখা শুক্রের দিকে ফিরে এসেছে", "चौड़ी जीवन रेखा शुक्र की ओर लौटती है"),
        ("The life line spreads wide and then turns back under the thumb. One may travel or live away, and tends to come back home.",
         "জীবনরেখা অনেকটা ছড়িয়ে আবার বৃদ্ধাঙ্গুষ্ঠের নিচে ফিরে এসেছে। দূরে যাওয়া বা থাকা হতে পারে, তবে শেষে নিজের জায়গায় ফেরার প্রবণতা থাকে।",
         "जीवन रेखा फैलकर फिर अंगूठे के नीचे लौट आती है। दूर जाना या रहना हो सकता है, पर अंत में घर लौटने की प्रवृत्ति रहती है।"),
        "Earth line.docx #4",
    ),
    "life_break_fate_cover": (
        ("Break in the life line covered by the fate line", "জীবনরেখার ফাঁক ভাগ্যরেখা ঢেকে রেখেছে", "जीवन रेखा का टूटा भाग भाग्य रेखा से ढका"),
        ("Where the life line breaks, the fate line runs beside it and carries it on. This points to a move to a distant place or a complete change of life, with support through the change.",
         "যেখানে জীবনরেখা ভেঙেছে, সেখানে পাশে ভাগ্যরেখা তাকে ধরে রেখেছে। এটি দূর দেশে যাওয়া বা জীবনের বড় পরিবর্তন এবং সেই সময়ে সহায়তা পাওয়ার ইঙ্গিত।",
         "जहाँ जीवन रेखा टूटी है, वहाँ साथ चलती भाग्य रेखा उसे सहारा देती है। यह दूर देश जाने या जीवन के बड़े बदलाव और उस समय सहारा मिलने का संकेत है।"),
        "Earth line.docx #6",
    ),
    "double_life_line": (
        ("Second line beside the life line", "জীবনরেখার পাশে দ্বিতীয় রেখা", "जीवन रेखा के साथ दूसरी रेखा"),
        ("A second line runs beside the life line. Classical palmistry connects it with repeated foreign journeys, or with living between two cultures.",
         "জীবনরেখার পাশে আরেকটি রেখা চলেছে। শাস্ত্রে একে একাধিকবার বিদেশ যাত্রা বা দুই সংস্কৃতির মধ্যে জীবনের সঙ্গে যুক্ত করা হয়।",
         "जीवन रेखा के साथ एक और रेखा चलती है। शास्त्र इसे बार-बार विदेश यात्रा या दो संस्कृतियों के बीच जीवन से जोड़ता है।"),
        "Arun Pandit e-book p.60; Earth line.docx",
    ),
    "travel_lines": (
        ("Travel lines on the edge of the Moon mount", "চন্দ্র পর্বতের কিনারায় ভ্রমণ রেখা", "चंद्र पर्वत के किनारे यात्रा रेखाएँ"),
        ("Short lines enter the Moon mount from the outer edge of the palm. Each one stands for an important journey; a longer line means a longer or more distant one.",
         "হাতের বাইরের কিনারা থেকে ছোট রেখা চন্দ্র পর্বতে ঢুকেছে। প্রতিটি রেখা একটি গুরুত্বপূর্ণ যাত্রা বোঝায়; রেখা যত লম্বা, যাত্রা তত দীর্ঘ বা দূরের।",
         "हथेली के बाहरी किनारे से छोटी रेखाएँ चंद्र पर्वत में आती हैं। हर रेखा एक महत्वपूर्ण यात्रा दर्शाती है; रेखा जितनी लंबी, यात्रा उतनी लंबी या दूर की।"),
        "Client palm diagrams (Travel Lines); Rahul Sharma notes",
    ),
    "fate_from_moon": (
        ("Fate line rising from the Moon mount", "ভাগ্যরেখা চন্দ্র পর্বত থেকে উঠেছে", "भाग्य रेखा चंद्र पर्वत से उठती है"),
        ("The fate line begins on the Moon mount. Success tends to come away from the birthplace, with many moves and gains through travel and the public.",
         "ভাগ্যরেখা চন্দ্র পর্বত থেকে শুরু হয়েছে। জন্মস্থানের বাইরে সাফল্য, অনেক ভ্রমণ ও পরিবর্তন এবং যাত্রা ও মানুষের মাধ্যমে লাভের ইঙ্গিত দেয়।",
         "भाग्य रेखा चंद्र पर्वत से शुरू होती है। जन्मस्थान से दूर सफलता, अनेक यात्राएँ व बदलाव तथा यात्रा और लोगों से लाभ का संकेत है।"),
        "Arun Pandit e-book p.86-87; client palm images",
    ),
    "chandra_rekha": (
        ("Moon line (Chandra Rekha)", "চন্দ্র রেখা", "चंद्र रेखा"),
        ("A line rises from the Moon mount towards the little finger. The e-book links it with money from abroad and better fortune after marriage. It also advises care during journeys on water.",
         "চন্দ্র পর্বত থেকে একটি রেখা কনিষ্ঠার দিকে উঠেছে। গ্রন্থে একে বিদেশ থেকে অর্থলাভ ও বিয়ের পর ভাগ্যোন্নতির সঙ্গে যুক্ত করা হয়েছে। জলপথে যাত্রায় সাবধান থাকার পরামর্শও আছে।",
         "चंद्र पर्वत से एक रेखा कनिष्ठा की ओर उठती है। ग्रंथ इसे विदेश से धन और विवाह के बाद भाग्योदय से जोड़ता है। जल मार्ग की यात्रा में सावधानी की सलाह भी है।"),
        "Arun Pandit e-book p.98-99",
    ),
    "chandra_triangle": (
        ("Triangle on the Moon line", "চন্দ্র রেখায় ত্রিভুজ", "चंद्र रेखा पर त्रिभुज"),
        ("A triangle touches the Moon line. The e-book names this as a sign of foreign travel.",
         "চন্দ্র রেখার গায়ে একটি ত্রিভুজ আছে। গ্রন্থে একে বিদেশ যাত্রার চিহ্ন বলা হয়েছে।",
         "चंद्र रेखा पर एक त्रिभुज है। ग्रंथ में इसे विदेश यात्रा का चिह्न बताया गया है।"),
        "Arun Pandit e-book p.116",
    ),
    "mercury_triangle": (
        ("Triangle on the Mercury mount", "বুধ পর্বতে ত্রিভুজ", "बुध पर्वत पर त्रिभुज"),
        ("A triangle sits below the little finger. It suggests business that reaches other countries.",
         "কনিষ্ঠার নিচে একটি ত্রিভুজ আছে। এটি দেশের পাশাপাশি বিদেশেও ব্যবসার ইঙ্গিত দেয়।",
         "कनिष्ठा के नीचे एक त्रिभुज है। यह देश के साथ विदेश में भी व्यापार का संकेत है।"),
        "Arun Pandit e-book p.116",
    ),
    "bracelet_to_moon": (
        ("Line from the wrist to the Moon mount", "মণিবন্ধ থেকে চন্দ্র পর্বতে রেখা", "मणिबंध से चंद्र पर्वत तक रेखा"),
        ("A line climbs from the wrist bracelets into the Moon mount. Classical palmistry reads it as a long journey.",
         "মণিবন্ধ থেকে একটি রেখা চন্দ্র পর্বতে উঠেছে। প্রচলিত হস্তরেখা শাস্ত্রে এটি দীর্ঘ যাত্রার চিহ্ন।",
         "मणिबंध से एक रेखा चंद्र पर्वत तक जाती है। पारंपरिक हस्तरेखा शास्त्र में यह लंबी यात्रा का चिह्न है।"),
        "Classical palmistry (bracelet lines)",
    ),
    "moon_cross": (
        ("Cross on the Moon mount", "চন্দ্র পর্বতে ক্রস", "चंद्र पर्वत पर क्रॉस"),
        ("Two short lines cross on the Moon mount. This warns of difficulty or worry in a journey, so prepare papers and plans well ahead.",
         "চন্দ্র পর্বতে দুটি ছোট রেখা একে অন্যকে কেটেছে। যাত্রায় অসুবিধা বা দুশ্চিন্তার সতর্কতা; কাগজপত্র ও পরিকল্পনা আগে থেকেই তৈরি রাখুন।",
         "चंद्र पर्वत पर दो छोटी रेखाएँ एक-दूसरे को काटती हैं। यात्रा में कठिनाई या चिंता की चेतावनी; काग़ज़ात और योजना पहले से तैयार रखें।"),
        "Client palm image (Cross on Moon mount)",
    ),
    "moon_grille": (
        ("Grille on the Moon mount", "চন্দ্র পর্বতে জাল চিহ্ন", "चंद्र पर्वत पर जाल"),
        ("Several short lines cross like a net on the Moon mount. A journey may satisfy less than hoped; go with clear aims and not from restlessness.",
         "চন্দ্র পর্বতে কয়েকটি ছোট রেখা জালের মতো কেটেছে। যাত্রা আশামতো তৃপ্তি না-ও দিতে পারে; অস্থিরতা থেকে নয়, স্পষ্ট উদ্দেশ্য নিয়ে যান।",
         "चंद्र पर्वत पर कई छोटी रेखाएँ जाल जैसी कटती हैं। यात्रा उम्मीद से कम संतोष दे सकती है; बेचैनी से नहीं, स्पष्ट उद्देश्य से जाएँ।"),
        "Client palm image (Grille on Moon mount)",
    ),
}

#: Signs in the client's material that a phone photo cannot settle. Shown as a list
#: to check by eye; they never add to the score.
CHECK_BY_EYE: list[tuple[T3, T3, str]] = [
    (("Fish sign on the Ketu or Moon mount", "কেতু বা চন্দ্র পর্বতে মাছ চিহ্ন", "केतु या चंद्र पर्वत पर मछली चिह्न"),
     ("Gains and respect at home and abroad; also work or settlement overseas.", "দেশে ও বিদেশে সম্মান ও লাভ; বিদেশে কাজ বা বসবাস।", "देश-विदेश में सम्मान व लाभ; विदेश में काम या निवास।"),
     "Arun Pandit e-book p.50, 103; client palm image"),
    (("Ring of Venus (arc below the middle two fingers)", "শুক্র বলয় (মাঝের দুই আঙুলের নিচে অর্ধচন্দ্র)", "शुक्र वलय (बीच की दो उंगलियों के नीचे चाप)"),
     ("Love of travel and curiosity about other cultures.", "ভ্রমণের নেশা ও অন্য সংস্কৃতির প্রতি আগ্রহ।", "यात्रा का शौक़ और दूसरी संस्कृतियों में रुचि।"),
     "Arun Pandit e-book p.107"),
    (("Mole on the Moon mount", "চন্দ্র পর্বতে তিল", "चंद्र पर्वत पर तिल"),
     ("Pull towards travel or living away from the birthplace.", "ভ্রমণ বা জন্মস্থান থেকে দূরে থাকার টান।", "यात्रा या जन्मस्थान से दूर रहने का आकर्षण।"),
     "Client palm image (Mole on Moon mount)"),
    (("Whorl (circular ridges) on the Venus mount", "শুক্র পর্বতে চক্র (গোল চামড়ার দাগ)", "शुक्र पर्वत पर चक्र (गोल त्वचा रेखाएँ)"),
     ("A wanderer's nature and an unconventional home.", "ভ্রমণপ্রিয় স্বভাব ও প্রথার বাইরে বাসস্থান।", "घुमक्कड़ स्वभाव और लीक से हटकर घर।"),
     "Loops.docx"),
    (("Life line missing or broken at its base on the passive hand", "নিষ্ক্রিয় হাতে জীবনরেখার গোড়া নেই বা ভাঙা", "निष्क्रिय हाथ में जीवन रेखा का आधार टूटा या अनुपस्थित"),
     ("A family that moved from its roots; often a first generation abroad.", "শিকড় ছেড়ে আসা পরিবার; প্রায়ই প্রবাসে প্রথম প্রজন্ম।", "जड़ों से दूर आया परिवार; अक्सर विदेश में पहली पीढ़ी।"),
     "Earth line.docx"),
    (("Clear Rahu line with nothing crossing it", "কাটাকুটি ছাড়া পরিষ্কার রাহু রেখা", "बिना कटी साफ़ राहु रेखा"),
     ("Respect in the country and abroad.", "দেশে ও বিদেশে সম্মান।", "देश और विदेश में सम्मान।"),
     "Arun Pandit e-book ch.10"),
    (("Sun and Mercury lines meeting", "সূর্য ও বুধ রেখার মিলন", "सूर्य और बुध रेखा का मिलन"),
     ("Trade that reaches beyond the country.", "দেশের বাইরেও ব্যবসা।", "देश के बाहर तक व्यापार।"),
     "Arun Pandit e-book p.99"),
    (("Square on the Mars mount", "মঙ্গল পর্বতে চতুর্ভুজ", "मंगल पर्वत पर वर्ग"),
     ("Keep every legal and immigration rule carefully.", "আইনি ও অভিবাসনের নিয়ম খুব সতর্কভাবে মানুন।", "क़ानूनी और आव्रजन नियमों का पूरी सावधानी से पालन करें।"),
     "Arun Pandit e-book p.46"),
]

LEVELS: dict[str, T3] = {
    "strong": ("Strong signs", "জোরালো চিহ্ন", "प्रबल संकेत"),
    "moderate": ("Moderate signs", "মাঝারি চিহ্ন", "मध्यम संकेत"),
    "mild": ("Mild signs", "হালকা চিহ্ন", "हल्के संकेत"),
    "low": ("No clear sign", "স্পষ্ট চিহ্ন নেই", "स्पष्ट संकेत नहीं"),
    "unreadable": ("Not readable in this photo", "এই ছবিতে পড়া যায়নি", "इस फ़ोटो में पढ़ा नहीं जा सका"),
}

VERDICTS: dict[str, tuple[T3, T3]] = {
    "settlement": (
        ("Settling abroad", "বিদেশে স্থায়ী বসবাস", "विदेश में बसना"),
        ("The life line itself turns towards the Moon mount, so the palm speaks of a long stay or settlement away from the birthplace, not only of trips.",
         "জীবনরেখা নিজেই চন্দ্র পর্বতের দিকে গেছে, তাই হাত শুধু বেড়ানো নয়, জন্মস্থান থেকে দূরে দীর্ঘ বসবাস বা স্থায়ী হওয়ার কথা বলে।",
         "जीवन रेखा स्वयं चंद्र पर्वत की ओर जाती है, इसलिए हाथ केवल यात्रा नहीं, जन्मस्थान से दूर लंबे निवास या बसने की बात करता है।"),
    ),
    "work_abroad": (
        ("Progress away from the birthplace", "জন্মস্থানের বাইরে উন্নতি", "जन्मस्थान से दूर उन्नति"),
        ("The palm links progress with distant places: work, business or a big change is more likely to carry you abroad than leisure.",
         "হাতে উন্নতির যোগ দূরের জায়গার সঙ্গে: বেড়ানোর চেয়ে কাজ, ব্যবসা বা জীবনের বড় পরিবর্তনই বিদেশে নিয়ে যাওয়ার সম্ভাবনা বেশি।",
         "हाथ उन्नति को दूर के स्थानों से जोड़ता है: घूमने से अधिक काम, व्यापार या बड़ा बदलाव विदेश ले जा सकता है।"),
    ),
    "travel_return": (
        ("Journeys, then home", "যাত্রা, তারপর দেশে ফেরা", "यात्राएँ, फिर घर वापसी"),
        ("Journeys or time away are shown, and the life line turns back towards home. Temporary stays suit this palm better than permanent settlement.",
         "যাত্রা বা কিছুকাল দূরে থাকার চিহ্ন আছে, আর জীবনরেখা আবার ঘরের দিকে ফিরেছে। স্থায়ী বসবাসের চেয়ে সাময়িক থাকাই এই হাতের সঙ্গে বেশি মেলে।",
         "यात्रा या कुछ समय दूर रहने के संकेत हैं, और जीवन रेखा घर की ओर लौटती है। स्थायी बसने से अधिक अस्थायी निवास इस हाथ से मेल खाता है।"),
    ),
    "frequent_travel": (
        ("Frequent journeys", "বারবার যাত্রা", "बार-बार यात्राएँ"),
        ("More than one journey is marked, without a sign that the home itself moves abroad.",
         "একাধিক যাত্রার চিহ্ন আছে, তবে বসতবাড়ি বিদেশে সরে যাওয়ার চিহ্ন নেই।",
         "एक से अधिक यात्राओं के चिह्न हैं, पर घर ही विदेश जाने का चिह्न नहीं है।"),
    ),
    "short_trip": (
        ("Occasional journeys", "মাঝে মাঝে যাত্রা", "कभी-कभी यात्राएँ"),
        ("One journey sign is visible. It supports a trip abroad, not by itself a settlement.",
         "একটি যাত্রা-চিহ্ন দেখা গেছে। এটি বিদেশ ভ্রমণকে সমর্থন করে, কিন্তু একা স্থায়ী বসবাস বোঝায় না।",
         "एक यात्रा चिह्न दिखा है। यह विदेश यात्रा का समर्थन करता है, पर अकेला बसने का संकेत नहीं।"),
    ),
    "home_rooted": (
        ("Rooted at home", "নিজের জায়গাতেই স্থিতি", "अपने स्थान पर स्थिरता"),
        ("The areas were clearly visible and no travel sign stood out. Journeys remain possible; the palm simply does not press for them.",
         "জায়গাগুলো পরিষ্কার দেখা গেছে, কিন্তু কোনো যাত্রা-চিহ্ন স্পষ্ট নয়। বিদেশ যাওয়া অসম্ভব নয়; হাতে তার জোরালো ইঙ্গিত নেই।",
         "भाग साफ़ दिखे, पर कोई यात्रा चिह्न उभरकर नहीं आया। विदेश जाना असंभव नहीं; हाथ में बस उसका प्रबल संकेत नहीं है।"),
    ),
    "unreadable": (
        ("Take the photo again", "আবার ছবি তুলুন", "फ़ोटो दोबारा लें"),
        ("The outer edge of the palm, the base of the life line or the wrist was outside the photo or unclear, so no result is given. Keep the whole hand with a little of the wrist in the frame, in even light.",
         "হাতের বাইরের কিনারা, জীবনরেখার গোড়া বা কব্জি ছবির বাইরে ছিল বা অস্পষ্ট, তাই কোনো ফল দেওয়া হয়নি। সমান আলোয় পুরো হাত ও কব্জির কিছুটা অংশ ফ্রেমে রেখে ছবি তুলুন।",
         "हथेली का बाहरी किनारा, जीवन रेखा का निचला भाग या कलाई फ़ोटो से बाहर या अस्पष्ट थी, इसलिए कोई परिणाम नहीं दिया गया। समान रोशनी में पूरा हाथ और थोड़ी कलाई फ़्रेम में रखें।"),
    ),
}

PURPOSES: dict[str, T3] = {
    "career": ("Career", "কর্মজীবন", "करियर"),
    "business": ("Business", "ব্যবসা", "व्यापार"),
    "study": ("Higher study", "উচ্চশিক্ষা", "उच्च शिक्षा"),
    "marriage": ("Marriage or partner", "বিবাহ বা জীবনসঙ্গী", "विवाह या जीवनसाथी"),
    "residence": ("Long-term residence", "দীর্ঘ বসবাস", "दीर्घकालिक निवास"),
    "fortune": ("Fortune through distant places", "দূরদেশে ভাগ্যোন্নতি", "दूर देश से भाग्योदय"),
}

PERIODS: dict[str, T3] = {
    "early": ("about age 20-30", "প্রায় ২০-৩০ বছর বয়সে", "लगभग 20-30 वर्ष की आयु में"),
    "middle": ("about age 30-45", "প্রায় ৩০-৪৫ বছর বয়সে", "लगभग 30-45 वर्ष की आयु में"),
    "later": ("after about age 45, or a permanent move", "প্রায় ৪৫ বছরের পরে, বা স্থায়ী স্থানান্তর", "लगभग 45 वर्ष के बाद, या स्थायी स्थानांतरण"),
}

DIRECTIONS: dict[str, T3] = {
    "rising": ("rises inward: a journey that brings gain", "ভিতরের দিকে উঠেছে: লাভজনক যাত্রা", "भीतर की ओर उठती है: लाभदायक यात्रा"),
    "level": ("runs level: a steady journey", "সোজা গেছে: স্বাভাবিক যাত্রা", "सीधी चलती है: सामान्य यात्रा"),
    "falling": ("falls inward: results may disappoint, plan the return too", "ভিতরের দিকে নেমেছে: ফল আশামতো না-ও হতে পারে, ফেরার পরিকল্পনাও রাখুন", "भीतर की ओर गिरती है: परिणाम उम्मीद से कम हो सकता है, वापसी की योजना भी रखें"),
}

CAUTIONS: dict[str, T3] = {
    "crossed_line": ("A travel line is cut by another line: expect a delay in papers or plans, so apply early.",
                     "একটি ভ্রমণ রেখা অন্য রেখায় কেটেছে: কাগজপত্র বা পরিকল্পনায় দেরি হতে পারে, আগে থেকে আবেদন করুন।",
                     "एक यात्रा रेखा दूसरी रेखा से कटी है: काग़ज़ात या योजना में देरी हो सकती है, पहले आवेदन करें।"),
    "falling_line": ("A travel line falls inward: check the job, course or contract carefully before leaving.",
                     "একটি ভ্রমণ রেখা নিচের দিকে নেমেছে: যাওয়ার আগে চাকরি, কোর্স বা চুক্তি ভালো করে যাচাই করুন।",
                     "एक यात्रा रेखा नीचे की ओर जाती है: जाने से पहले नौकरी, कोर्स या अनुबंध अच्छी तरह जाँचें।"),
    "moon_cross": ("The cross on the Moon mount asks for travel insurance and copies of every document.",
                   "চন্দ্র পর্বতের ক্রস ভ্রমণ বিমা ও সব কাগজের কপি রাখার পরামর্শ দেয়।",
                   "चंद्र पर्वत का क्रॉस यात्रा बीमा और हर दस्तावेज़ की प्रति रखने की सलाह देता है।"),
    "moon_grille": ("The grille on the Moon mount asks you to settle the purpose of the journey before spending on it.",
                    "চন্দ্র পর্বতের জাল চিহ্ন বলে, টাকা খরচের আগে যাত্রার উদ্দেশ্য স্থির করুন।",
                    "चंद्र पर्वत का जाल कहता है कि ख़र्च से पहले यात्रा का उद्देश्य तय करें।"),
    "water": ("Take extra care on boats, at sea and near deep water.",
              "নৌকা, সমুদ্র ও গভীর জলের কাছে বাড়তি সাবধানতা রাখুন।",
              "नाव, समुद्र और गहरे पानी के पास विशेष सावधानी रखें।"),
}

REMEDIES: dict[str, T3] = {
    "moon": ("For the Moon, which rules journeys: offer white flowers, rice or milk on Mondays and repeat \"Om Shram Shreem Shroum Sah Chandraya Namah\" 108 times.",
             "যাত্রার কারক চন্দ্রের জন্য: সোমবার সাদা ফুল, চাল বা দুধ দান করুন এবং ১০৮ বার জপ করুন \"ওঁ শ্রাং শ্রীং শ্রৌং সঃ চন্দ্রায় নমঃ\"।",
             "यात्रा के कारक चंद्र के लिए: सोमवार को सफ़ेद फूल, चावल या दूध दान करें और 108 बार जपें \"ॐ श्रां श्रीं श्रौं सः चंद्राय नमः\"।"),
    "papers": ("Practical step: apply early, keep every document in order and use only the official embassy or visa website.",
               "বাস্তব পদক্ষেপ: আগে আবেদন করুন, সব কাগজ গুছিয়ে রাখুন এবং শুধু দূতাবাস বা ভিসার সরকারি ওয়েবসাইট ব্যবহার করুন।",
               "व्यावहारिक क़दम: पहले आवेदन करें, सभी काग़ज़ात व्यवस्थित रखें और केवल दूतावास या वीज़ा की आधिकारिक वेबसाइट का उपयोग करें।"),
}

KUNDLI_RULES: dict[str, tuple[T3, T3]] = {
    "exchange_4_12": (
        ("4th and 12th lords exchange places", "৪র্থ ও ১২শ ভাবপতির স্থান বিনিময়", "4थे और 12वें भाव के स्वामियों का स्थान परिवर्तन"),
        ("Home and foreign land change places: a strong yoga for settling abroad.", "ঘর ও বিদেশের স্থান বিনিময়: বিদেশে স্থায়ী হওয়ার জোরালো যোগ।", "घर और विदेश का परिवर्तन: विदेश में बसने का प्रबल योग।")),
    "career_abroad": (
        ("4th and 12th lords both joined with the 10th lord", "৪র্থ ও ১২শ পতি দুজনেই ১০ম পতির সঙ্গে যুক্ত", "4थे और 12वें स्वामी दोनों 10वें स्वामी से जुड़े"),
        ("Work takes one abroad, and settlement can follow.", "কাজের সূত্রে বিদেশ যাত্রা, পরে স্থায়ী হওয়াও সম্ভব।", "काम के कारण विदेश यात्रा, आगे बसना भी संभव।")),
    "home_away_bond": (
        ("4th and 12th lords joined", "৪র্থ ও ১২শ পতি যুক্ত", "4थे और 12वें स्वामी जुड़े"),
        ("The home and distant lands are tied together, so living away for a time is supported.", "ঘর ও দূরদেশ পরস্পর যুক্ত, তাই কিছুকাল বাইরে থাকার সমর্থন আছে।", "घर और दूर देश आपस में जुड़े हैं, इसलिए कुछ समय बाहर रहने का समर्थन है।")),
    "lord4_dusthana": (
        ("4th lord in the 6th, 8th or 12th", "৪র্থ পতি ৬ষ্ঠ, ৮ম বা ১২শ ভাবে", "4थे भाव का स्वामी 6, 8 या 12वें भाव में"),
        ("One tends to leave the birthplace and build a home elsewhere.", "জন্মস্থান ছেড়ে অন্য কোথাও ঘর বাঁধার প্রবণতা।", "जन्मस्थान छोड़कर कहीं और घर बनाने की प्रवृत्ति।")),
    "lord9_in_12": (
        ("9th lord in the 12th", "৯ম পতি ১২শ ভাবে", "9वें भाव का स्वामी 12वें भाव में"),
        ("Fortune opens in a foreign land.", "বিদেশে ভাগ্য খোলে।", "विदेश में भाग्य खुलता है।")),
    "home_afflicted": (
        ("4th house pressed by Saturn, Mars or the nodes", "৪র্থ ভাবে শনি, মঙ্গল বা রাহু-কেতুর চাপ", "4थे भाव पर शनि, मंगल या राहु-केतु का दबाव"),
        ("Seen from the Lagna and confirmed from the Moon or Pada Lagna: circumstances push one away from the birthplace.", "লগ্ন থেকে, এবং চন্দ্র বা পদ লগ্ন থেকেও: পরিস্থিতি জন্মস্থান থেকে দূরে নিয়ে যায়।", "लग्न से, और चंद्र या पद लग्न से भी: परिस्थितियाँ जन्मस्थान से दूर ले जाती हैं।")),
    "moon_travel": (
        ("Moon well placed for journeys", "চন্দ্র যাত্রার অনুকূল স্থানে", "चंद्र यात्रा के अनुकूल स्थान पर"),
        ("The Moon is in the 9th, or strong or watery in a house of movement: travel is well supported.", "চন্দ্র ৯ম ভাবে, অথবা গতির ভাবে বলবান বা জল রাশিতে: যাত্রার ভালো সমর্থন।", "चंद्र 9वें भाव में, या गति के भाव में बलवान या जल राशि में: यात्रा का अच्छा समर्थन।")),
    "study_abroad": (
        ("5th house joined with the 12th", "৫ম ভাব ১২শ ভাবের সঙ্গে যুক্ত", "5वाँ भाव 12वें भाव से जुड़ा"),
        ("Study or training abroad is supported.", "বিদেশে পড়াশোনা বা প্রশিক্ষণের সমর্থন।", "विदेश में पढ़ाई या प्रशिक्षण का समर्थन।")),
    "nodes_12": (
        ("Rahu or Ketu in the 12th", "১২শ ভাবে রাহু বা কেতু", "12वें भाव में राहु या केतु"),
        ("The nodes on the house of foreign lands draw one to unfamiliar places.", "বিদেশের ভাবে রাহু-কেতু অচেনা জায়গার দিকে টানে।", "विदेश के भाव में राहु-केतु अनजान स्थानों की ओर खींचते हैं।")),
    "marriage_abroad": (
        ("7th house joined with the 9th or 12th", "৭ম ভাব ৯ম বা ১২শ ভাবের সঙ্গে যুক্ত", "7वाँ भाव 9वें या 12वें भाव से जुड़ा"),
        ("Marriage or a partner can be the reason for living away.", "বিবাহ বা জীবনসঙ্গী দূরে থাকার কারণ হতে পারে।", "विवाह या जीवनसाथी दूर रहने का कारण बन सकता है।")),
    "nodes_4": (
        ("Rahu or Ketu touching the 4th house or its lord", "৪র্থ ভাব বা তার পতির সঙ্গে রাহু-কেতু", "4थे भाव या उसके स्वामी से राहु-केतु का संबंध"),
        ("The hold of the birthplace is loosened.", "জন্মস্থানের টান আলগা হয়।", "जन्मस्थान की पकड़ ढीली होती है।")),
    "movable_kendra": (
        ("Most planets in movable signs in the angles", "বেশিরভাগ গ্রহ কেন্দ্রে চর রাশিতে", "अधिकांश ग्रह केंद्र में चर राशियों में"),
        ("A life of movement and change of place.", "চলাফেরা ও স্থান বদলের জীবন।", "गतिशीलता और स्थान बदलने का जीवन।")),
    "dispositor_link": (
        ("Moon's sign lord joined with the 9th or 12th", "চন্দ্র-রাশির পতি ৯ম বা ১২শ ভাবের সঙ্গে যুক্ত", "चंद्र राशि का स्वामी 9वें या 12वें भाव से जुड़ा"),
        ("The wish to go abroad finds support.", "বিদেশ যাওয়ার ইচ্ছা সমর্থন পায়।", "विदेश जाने की इच्छा को समर्थन मिलता है।")),
}

KUNDLI_STATUS: dict[str, T3] = {
    "needs_birth_date": ("Add your birth date, exact time and birthplace to see what your birth chart says about foreign travel.",
                         "জন্মকুণ্ডলী বিদেশ যাত্রা নিয়ে কী বলে তা দেখতে জন্মতারিখ, সঠিক সময় ও জন্মস্থান দিন।",
                         "जन्म कुंडली विदेश यात्रा के बारे में क्या कहती है, यह देखने के लिए जन्म तिथि, सही समय और जन्म स्थान दें।"),
    "needs_birth_time": ("The houses of the chart depend on the birth time. Add the exact time to see this part.",
                         "কুণ্ডলীর ভাব জন্মসময়ের ওপর নির্ভর করে। এই অংশ দেখতে সঠিক জন্মসময় দিন।",
                         "कुंडली के भाव जन्म समय पर निर्भर हैं। यह भाग देखने के लिए सही जन्म समय दें।"),
    "needs_birth_place": ("The rising sign depends on the birthplace. Choose your birthplace from the list to see this part.",
                          "লগ্ন জন্মস্থানের ওপর নির্ভর করে। এই অংশ দেখতে তালিকা থেকে জন্মস্থান বেছে নিন।",
                          "लग्न जन्म स्थान पर निर्भर है। यह भाग देखने के लिए सूची से जन्म स्थान चुनें।"),
    "unavailable": ("The birth-chart part could not be calculated this time. The palm result is not affected.",
                    "এবার জন্মকুণ্ডলীর অংশ গণনা করা যায়নি। হাতের ফলাফলে এর প্রভাব নেই।",
                    "इस बार जन्म कुंडली वाला भाग नहीं निकाला जा सका। हाथ के परिणाम पर इसका असर नहीं है।"),
    "no_window": ("No period in the next 15 years stands out clearly above the others.",
                  "আগামী ১৫ বছরে কোনো সময় আলাদা করে জোরালো নয়।",
                  "अगले 15 वर्षों में कोई समय अलग से प्रबल नहीं दिखता।"),
}

AGREEMENT: dict[str, T3] = {
    "both_strong": ("Palm and birth chart agree: both support life or work abroad.",
                    "হাত ও জন্মকুণ্ডলী একমত: দুটিই বিদেশে জীবন বা কাজকে সমর্থন করে।",
                    "हाथ और जन्म कुंडली सहमत हैं: दोनों विदेश में जीवन या काम का समर्थन करते हैं।"),
    "palm_only": ("The palm shows more support than the birth chart. Treat it as a possibility that needs effort and good timing.",
                  "জন্মকুণ্ডলীর চেয়ে হাতে সমর্থন বেশি। একে চেষ্টা ও সঠিক সময়ের ওপর নির্ভর সম্ভাবনা ধরুন।",
                  "जन्म कुंडली से अधिक समर्थन हाथ में है। इसे प्रयास और सही समय पर निर्भर संभावना मानें।"),
    "chart_only": ("The birth chart shows more support than this photo of the palm. The periods below matter more than the lines.",
                   "হাতের এই ছবির চেয়ে জন্মকুণ্ডলীতে সমর্থন বেশি। রেখার চেয়ে নিচের সময়গুলো বেশি গুরুত্বপূর্ণ।",
                   "हाथ की इस फ़ोटो से अधिक समर्थन जन्म कुंडली में है। रेखाओं से अधिक नीचे दिए समय महत्वपूर्ण हैं।"),
    "both_low": ("Neither the palm nor the birth chart presses for a life abroad. Trips are still possible.",
                 "হাত বা জন্মকুণ্ডলী কোনোটিতেই বিদেশে বসবাসের জোরালো ইঙ্গিত নেই। তবু বেড়াতে যাওয়া সম্ভব।",
                 "न हाथ में, न जन्म कुंडली में विदेश में बसने का प्रबल संकेत है। फिर भी यात्राएँ संभव हैं।"),
}

DISCLAIMER: T3 = (
    "The index adds up the signs that were seen. It is not a percentage chance, and it does not decide any visa or residence application.",
    "সূচকটি দেখা চিহ্নগুলোর যোগফল। এটি সম্ভাবনার শতাংশ নয় এবং কোনো ভিসা বা বসবাসের আবেদন এর ওপর নির্ভর করে না।",
    "सूचकांक दिखे हुए चिह्नों का योग है। यह संभावना का प्रतिशत नहीं है और किसी वीज़ा या निवास आवेदन का निर्णय नहीं करता।",
)
