"""The 32 entrance padas as the client's Vastu books describe them, in English, Bengali and Hindi.

Sources (Resource Documents/_extracted):
* vastu-fdceabd8c2a79bfd: the North/East/South/West entrance lists, one line per pada with
  its verdict (Positive, Negative, Neutral, "Negative for girls", "Positive for businesses").
* vastu-a0df3a72402320df, pages 22-23: the same 32 padas with a headline result, what the
  entrance does to the residents' relationships, and each pada's element, colour and metal.

The two books agree on every verdict. Rules and facts are taken from them; every sentence here
is written fresh.

Each row: pada_id -> (rating, element, (effect en, bn, hi), (relationships en, bn, hi)).
rating is "positive", "neutral" or "negative".
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Literal

Rating = Literal["positive", "neutral", "negative"]
T3 = tuple[str, str, str]

# element -> (element, colour, metal), each in en/bn/hi
ELEMENT_KIT: dict[str, tuple[T3, T3, T3]] = {
    "space": (
        ("Space", "আকাশ", "आकाश"),
        ("White", "সাদা", "सफ़ेद"),
        ("Iron", "লোহা", "लोहा"),
    ),
    "air": (
        ("Air", "বায়ু", "वायु"),
        ("Green", "সবুজ", "हरा"),
        ("Stainless steel", "স্টেইনলেস স্টিল", "स्टेनलेस स्टील"),
    ),
    "water": (
        ("Water", "জল", "जल"),
        ("Blue", "নীল", "नीला"),
        ("Aluminium", "অ্যালুমিনিয়াম", "एल्युमिनियम"),
    ),
    "fire": (
        ("Fire", "অগ্নি", "अग्नि"),
        ("Red", "লাল", "लाल"),
        ("Copper", "তামা", "तांबा"),
    ),
    "earth": (
        ("Earth", "পৃথিবী", "पृथ्वी"),
        ("Yellow", "হলুদ", "पीला"),
        ("Brass", "পিতল", "पीतल"),
    ),
}

ENTRANCE_PADAS: dict[str, tuple[Rating, str, T3, T3]] = {
    # ------------------------------------------------------------------ North
    "N1": (
        "negative",
        "space",
        (
            "Raises the risk of violence and of needless fears in the house.",
            "বাড়িতে হিংসাত্মক ঘটনার ঝুঁকি ও অকারণ ভয় বাড়ায়।",
            "घर में हिंसा का जोखिम और बेवजह के डर बढ़ाता है।",
        ),
        (
            "Others lean on the resident for support, yet their own feelings go unvalued.",
            "সবাই বাসিন্দার ওপর ভরসা করে, কিন্তু তাঁর নিজের অনুভূতির মূল্য কেউ দেয় না।",
            "सब निवासी पर सहारे के लिए निर्भर रहते हैं, पर उनकी अपनी भावनाओं की कद्र नहीं होती।",
        ),
    ),
    "N2": (
        "negative",
        "space",
        (
            "Creates jealousy among residents and draws grudges from outsiders.",
            "বাসিন্দাদের মধ্যে ঈর্ষা জাগায় এবং বাইরের লোকের বিদ্বেষ টেনে আনে।",
            "निवासियों में ईर्ष्या पैदा करता है और बाहरी लोगों की रंजिश खींचता है।",
        ),
        (
            "Closeness between husband and wife suffers, and the couple may look for enjoyment outside the home.",
            "স্বামী-স্ত্রীর ঘনিষ্ঠতায় অতৃপ্তি আসে, দম্পতি ঘরের বাইরে আনন্দ খুঁজতে পারেন।",
            "पति-पत्नी की निकटता में असंतोष आता है और दंपति घर के बाहर आनंद खोज सकते हैं।",
        ),
    ),
    "N3": (
        "positive",
        "space",
        (
            "Brings plenty of money; more sons are born.",
            "প্রচুর অর্থ আনে; পুত্রসন্তানের জন্ম বেশি হয়।",
            "भरपूर धन लाता है; पुत्र संतान अधिक होती है।",
        ),
        (
            "Draws new relatives and people who want to be linked with the family for their own benefit.",
            "নতুন আত্মীয় আসে, আর নিজের লাভের আশায় অনেকে এই পরিবারের সঙ্গে যুক্ত হতে চান।",
            "नए रिश्तेदार जुड़ते हैं और अपने लाभ के लिए लोग इस परिवार से जुड़ना चाहते हैं।",
        ),
    ),
    "N4": (
        "positive",
        "space",
        (
            "Brings inherited and earned wealth.",
            "উত্তরাধিকার ও উপার্জন—দুই সূত্রেই প্রচুর অর্থ আনে।",
            "विरासत और कमाई—दोनों से भरपूर धन लाता है।",
        ),
        (
            "Family bonds grow stronger, and inheritance comes through them.",
            "পরিবারের সঙ্গে বন্ধন দৃঢ় হয়, তার মাধ্যমেই উত্তরাধিকারের সম্পদ আসে।",
            "परिवार से रिश्ता मज़बूत होता है और उसी से विरासत का धन मिलता है।",
        ),
    ),
    "N5": (
        "neutral",
        "air",
        ("Gives a religious turn of mind.", "মনকে ধর্মমুখী করে।", "मन को धार्मिक बनाता है।"),
        (
            "The resident tries hard not to hurt anyone and solves others' problems, which can strain their own family ties.",
            "বাসিন্দা কাউকে আঘাত না দিতে সদা সতর্ক থাকেন ও অন্যের সমস্যা মেটান, এতে নিজের পরিবারের সম্পর্কে টান পড়তে পারে।",
            "निवासी किसी को ठेस न पहुँचे इसके लिए सतर्क रहते हैं और दूसरों की समस्याएँ सुलझाते हैं, इससे अपने परिवार के रिश्तों पर असर पड़ सकता है।",
        ),
    ),
    "N6": (
        "negative",
        "space",
        (
            "Causes anxiety, rude behaviour and a fanatical streak.",
            "উদ্বেগ, রূঢ় আচরণ ও গোঁড়ামি আনে।",
            "चिंता, रूखा व्यवहार और कट्टरता लाता है।",
        ),
        (
            "The resident keeps pushing their own view, which hurts relationships.",
            "বাসিন্দা সবসময় নিজের মত চাপিয়ে দিতে চান, এতে সম্পর্ক খারাপ হয়।",
            "निवासी हमेशा अपनी बात मनवाना चाहते हैं, जिससे रिश्ते बिगड़ते हैं।",
        ),
    ),
    "N7": (
        "negative",
        "water",
        (
            "Daughters may go against family traditions.",
            "মেয়েরা পারিবারিক ঐতিহ্যের বিরুদ্ধে যেতে পারে।",
            "बेटियाँ पारिवारिक परंपराओं के विरुद्ध जा सकती हैं।",
        ),
        (
            "Opinions and attitudes clash between the resident and a grown-up daughter.",
            "বাসিন্দা ও প্রাপ্তবয়স্ক মেয়ের মধ্যে মত ও দৃষ্টিভঙ্গির সংঘাত হয়।",
            "निवासी और बड़ी हो चुकी बेटी के बीच विचारों और नज़रिए का टकराव होता है।",
        ),
    ),
    "N8": (
        "positive",
        "water",
        (
            "Good for businesses: bank balances of companies and organisations grow.",
            "ব্যবসার জন্য শুভ: কোম্পানি ও প্রতিষ্ঠানের ব্যাংক ব্যালান্স বাড়ে।",
            "व्यापार के लिए शुभ: कंपनियों और संस्थाओं का बैंक बैलेंस बढ़ता है।",
        ),
        (
            "The resident treats relationships as assets and nurtures them until they give real joy.",
            "বাসিন্দা সম্পর্ককে সম্পদের মতো লালন করেন, যতক্ষণ না তা প্রকৃত আনন্দ দেয়।",
            "निवासी रिश्तों को संपत्ति की तरह सँजोते हैं, जब तक वे सच्चा आनंद न दें।",
        ),
    ),
    # ------------------------------------------------------------------- East
    "E1": (
        "negative",
        "air",
        (
            "Brings fire risk, accidents and money losses.",
            "আগুনের ঝুঁকি, দুর্ঘটনা ও আর্থিক ক্ষতি আনে।",
            "आग का जोखिम, दुर्घटनाएँ और आर्थिक नुकसान लाता है।",
        ),
        (
            "Residents worry over small matters and spoil their relationships.",
            "বাসিন্দারা তুচ্ছ বিষয়ে উদ্বিগ্ন হয়ে সম্পর্ক নষ্ট করেন।",
            "निवासी छोटी-छोटी बातों पर परेशान होकर रिश्ते बिगाड़ लेते हैं।",
        ),
    ),
    "E2": (
        "negative",
        "water",
        (
            "Raises wasteful spending; more daughters are born.",
            "অপচয় বাড়ে; কন্যাসন্তানের জন্ম বেশি হয়।",
            "फ़िज़ूलखर्ची बढ़ती है; कन्या संतान अधिक होती है।",
        ),
        (
            "Spending on fun, partners or friends keeps rising.",
            "আমোদ, সঙ্গী বা বন্ধুদের পেছনে খরচ ক্রমশ বাড়ে।",
            "मौज-मस्ती, साथी या दोस्तों पर खर्च लगातार बढ़ता है।",
        ),
    ),
    "E3": (
        "positive",
        "water",
        ("Brings money, profit and success.", "অর্থ, লাভ ও সাফল্য আনে।", "धन, लाभ और सफलता लाता है।"),
        (
            "Social links and connections bring money and prosperity.",
            "সামাজিক যোগাযোগ ও সম্পর্ক থেকে অর্থ ও সমৃদ্ধি আসে।",
            "सामाजिक संपर्क और रिश्तों से धन और समृद्धि आती है।",
        ),
    ),
    "E4": (
        "positive",
        "fire",
        (
            "Brings gains through influential people.",
            "প্রভাবশালী মানুষের মাধ্যমে লাভ আসে।",
            "प्रभावशाली लोगों के माध्यम से लाभ मिलता है।",
        ),
        (
            "Ties with powerful people, including in government, come easily.",
            "সরকারসহ ক্ষমতাশালী মহলের সঙ্গে সহজে যোগাযোগ গড়ে ওঠে।",
            "सरकार समेत ताक़तवर लोगों से आसानी से संबंध बनते हैं।",
        ),
    ),
    "E5": (
        "negative",
        "air",
        (
            "Makes residents short-tempered and aggressive; the liver can suffer.",
            "বাসিন্দাদের বদমেজাজি ও আক্রমণাত্মক করে; লিভারের সমস্যা হতে পারে।",
            "निवासियों को गुस्सैल और आक्रामक बनाता है; लिवर पर असर पड़ सकता है।",
        ),
        (
            "Too much anger brings trouble with the government.",
            "অতিরিক্ত রাগের কারণে সরকারি মহলে সমস্যা হয়।",
            "अत्यधिक क्रोध के कारण सरकारी मामलों में परेशानी आती है।",
        ),
    ),
    "E6": (
        "negative",
        "earth",
        (
            "Residents fail to keep their commitments.",
            "বাসিন্দারা প্রতিশ্রুতি রাখতে পারেন না।",
            "निवासी अपने वादे निभा नहीं पाते।",
        ),
        (
            "Being unreliable creates problems in relationships.",
            "অনির্ভরযোগ্যতার কারণে সম্পর্কে সমস্যা তৈরি হয়।",
            "भरोसेमंद न होने से रिश्तों में समस्याएँ आती हैं।",
        ),
    ),
    "E7": (
        "negative",
        "fire",
        ("Makes residents insensitive.", "বাসিন্দাদের অনুভূতিহীন করে।", "निवासियों को संवेदनहीन बनाता है।"),
        (
            "Money is valued more than the family's expectations.",
            "পরিবারের প্রত্যাশার চেয়ে অর্থকে বেশি গুরুত্ব দেওয়া হয়।",
            "परिवार की अपेक्षाओं से ज़्यादा पैसे को महत्व दिया जाता है।",
        ),
    ),
    "E8": (
        "negative",
        "fire",
        (
            "Leads to accidents, money losses and theft.",
            "দুর্ঘটনা, আর্থিক ক্ষতি ও চুরি ঘটায়।",
            "दुर्घटनाएँ, आर्थिक नुकसान और चोरी होती है।",
        ),
        (
            "Servants may steal or cheat without being caught easily.",
            "কাজের লোক চুরি বা প্রতারণা করতে পারে, সহজে ধরা পড়ে না।",
            "नौकर चोरी या धोखा कर सकते हैं और आसानी से पकड़े नहीं जाते।",
        ),
    ),
    # ------------------------------------------------------------------ South
    "S1": (
        "negative",
        "fire",
        (
            "Bad influence on sons; they may fall into bad company.",
            "পুত্রসন্তানের ওপর কুপ্রভাব পড়ে; তারা অসৎসঙ্গে পড়তে পারে।",
            "पुत्रों पर बुरा असर पड़ता है; वे बुरी संगत में पड़ सकते हैं।",
        ),
        (
            "A son spends too much or strains family ties while getting on well with outsiders.",
            "ছেলে অতিরিক্ত খরচ করে বা পরিবারে সম্পর্ক খারাপ করে, অথচ বাইরের সঙ্গে ভালো সম্পর্ক রাখে।",
            "बेटा बहुत खर्च करता है या परिवार में रिश्ते बिगाड़ता है, पर बाहर वालों से अच्छे संबंध रखता है।",
        ),
    ),
    "S2": (
        "positive",
        "air",
        (
            "Good for people in jobs, especially in large companies: growth, promotions and pay rises.",
            "চাকরিজীবীদের, বিশেষত বড় কোম্পানিতে কর্মরতদের জন্য শুভ: উন্নতি, পদোন্নতি ও বেতনবৃদ্ধি।",
            "नौकरीपेशा, ख़ासकर बड़ी कंपनियों में काम करने वालों के लिए शुभ: तरक़्क़ी, पदोन्नति और वेतनवृद्धि।",
        ),
        (
            "The resident takes good care of servants and junior staff, who stay with the work.",
            "বাসিন্দা কাজের লোক ও অধস্তন কর্মীদের যত্ন নেন, তাই তারা কাজে টিকে থাকে।",
            "निवासी नौकरों और छोटे कर्मचारियों का ध्यान रखते हैं, इसलिए वे काम में टिके रहते हैं।",
        ),
    ),
    "S3": (
        "positive",
        "earth",
        (
            "Brings money and success through one's own name and goodwill.",
            "নিজের নাম ও সুনামের মাধ্যমে অর্থ ও সাফল্য আসে।",
            "अपने नाम और साख के ज़रिए धन और सफलता आती है।",
        ),
        (
            "Healthy relations with employees, who give their best.",
            "কর্মীদের সঙ্গে সুসম্পর্ক থাকে, তারাও সেরাটা দেয়।",
            "कर्मचारियों से अच्छे संबंध रहते हैं और वे भी अपना सर्वश्रेष्ठ देते हैं।",
        ),
    ),
    "S4": (
        "positive",
        "earth",
        (
            "Brings fame; good for actors and media professionals. Also linked with the birth of sons and productive work.",
            "খ্যাতি আনে; অভিনেতা ও মিডিয়া পেশাজীবীদের জন্য শুভ। পুত্রসন্তান ও ফলপ্রসূ কাজের সঙ্গেও যুক্ত।",
            "प्रसिद्धि लाता है; अभिनेताओं और मीडिया पेशेवरों के लिए शुभ। पुत्र संतान और उत्पादक काम से भी जुड़ा है।",
        ),
        (
            "Better ties with neighbours and society raise the family's public image.",
            "প্রতিবেশী ও সমাজের সঙ্গে সম্পর্ক ভালো হয়, পরিবারের সামাজিক ভাবমূর্তি বাড়ে।",
            "पड़ोसियों और समाज से रिश्ते सुधरते हैं, परिवार की सामाजिक छवि बढ़ती है।",
        ),
    ),
    "S5": (
        "negative",
        "earth",
        (
            "Causes debts and money losses; the mind feels blocked.",
            "ঋণ ও আর্থিক ক্ষতি আনে; মন যেন আটকে যায়।",
            "क़र्ज़ और आर्थिक नुकसान लाता है; मन जैसे अटक जाता है।",
        ),
        (
            "The resident uses relationships to get loans, so relatives start avoiding them.",
            "বাসিন্দা ধার পেতে সম্পর্ক ব্যবহার করেন, ফলে আত্মীয়রা এড়িয়ে চলেন।",
            "निवासी क़र्ज़ लेने के लिए रिश्तों का इस्तेमाल करते हैं, इसलिए रिश्तेदार कतराने लगते हैं।",
        ),
    ),
    "S6": (
        "negative",
        "space",
        (
            "Leads to poverty; counted as the most negative entrance.",
            "দারিদ্র্য আনে; সবচেয়ে অশুভ প্রবেশদ্বার বলে গণ্য।",
            "गरीबी लाता है; सबसे अशुभ प्रवेश माना जाता है।",
        ),
        (
            "Relationships stay poor despite the effort and money spent on them.",
            "চেষ্টা ও অর্থ ব্যয় করেও সম্পর্ক খারাপই থাকে।",
            "कोशिश और पैसा लगाने के बावजूद रिश्ते ख़राब ही रहते हैं।",
        ),
    ),
    "S7": (
        "negative",
        "fire",
        (
            "Efforts go to waste with no result.",
            "সব চেষ্টা বৃথা যায়, কোনো ফল মেলে না।",
            "सारी मेहनत बेकार जाती है, कोई नतीजा नहीं मिलता।",
        ),
        (
            "The resident faces hatred and enmity from relatives.",
            "আত্মীয়দের ঘৃণা ও শত্রুতার মুখে পড়তে হয়।",
            "रिश्तेदारों की नफ़रत और दुश्मनी झेलनी पड़ती है।",
        ),
    ),
    "S8": (
        "negative",
        "fire",
        (
            "Leads to loneliness and isolation from the world.",
            "একাকীত্ব ও বাইরের জগৎ থেকে বিচ্ছিন্নতা আনে।",
            "अकेलापन और दुनिया से कटाव लाता है।",
        ),
        (
            "Ties with relatives and the outside world are cut, and finding matches for children becomes hard.",
            "আত্মীয় ও বাইরের জগতের সঙ্গে যোগাযোগ ছিন্ন হয়, সন্তানের উপযুক্ত পাত্র-পাত্রী পাওয়া কঠিন হয়।",
            "रिश्तेदारों और बाहरी दुनिया से संपर्क टूटता है और बच्चों के लिए उपयुक्त रिश्ता मिलना कठिन होता है।",
        ),
    ),
    # ------------------------------------------------------------------- West
    "W1": (
        "negative",
        "space",
        (
            "Weak finances and a shorter lifespan.",
            "দুর্বল আর্থিক অবস্থা ও আয়ু কমে।",
            "कमज़ोर आर्थिक स्थिति और आयु में कमी।",
        ),
        (
            "Relationships lose stability and do not last.",
            "সম্পর্ক স্থিতিশীলতা হারায়, টেকে না।",
            "रिश्ते स्थिर नहीं रहते और टिकते नहीं।",
        ),
    ),
    "W2": (
        "negative",
        "space",
        (
            "Unstable career, insecurity and relationship problems.",
            "অস্থির কেরিয়ার, নিরাপত্তাহীনতা ও সম্পর্কের সমস্যা।",
            "अस्थिर करियर, असुरक्षा और रिश्तों में परेशानी।",
        ),
        (
            "Residents feel insecure and become possessive of loved ones.",
            "বাসিন্দারা নিরাপত্তাহীনতায় ভোগেন ও প্রিয়জনের ওপর অধিকারপ্রবণ হয়ে পড়েন।",
            "निवासी असुरक्षित महसूस करते हैं और अपनों पर हक़ जताने लगते हैं।",
        ),
    ),
    "W3": (
        "positive",
        "earth",
        (
            "Brings money, growth and prosperity.",
            "অর্থ, উন্নতি ও সমৃদ্ধি আনে।",
            "धन, प्रगति और समृद्धि लाता है।",
        ),
        (
            "Residents nurture relationships, which brings wealth and happiness.",
            "বাসিন্দারা সম্পর্ক লালন করেন, তাতে সম্পদ ও সুখ আসে।",
            "निवासी रिश्तों को सँजोते हैं, जिससे धन और सुख आता है।",
        ),
    ),
    "W4": (
        "positive",
        "space",
        ("Makes residents happy.", "বাসিন্দাদের সুখী রাখে।", "निवासियों को सुखी रखता है।"),
        (
            "Residents give their relationships space and enjoy them at their best.",
            "বাসিন্দারা সম্পর্ককে জায়গা দেন, তাই সম্পর্কের সেরা রূপ উপভোগ করেন।",
            "निवासी रिश्तों को जगह देते हैं, इसलिए रिश्तों का सबसे अच्छा रूप पाते हैं।",
        ),
    ),
    "W5": (
        "negative",
        "earth",
        (
            "Breeds an over-ambitious, perfectionist attitude; residents expect high value without quality.",
            "অতি-উচ্চাকাঙ্ক্ষী ও খুঁতখুঁতে মনোভাব আনে; মান ছাড়াই বেশি দাম আশা করেন।",
            "अति-महत्वाकांक्षी और पूर्णतावादी रवैया लाता है; गुणवत्ता के बिना ऊँची क़ीमत की उम्मीद रहती है।",
        ),
        (
            "Looking for perfection in others harms relationships.",
            "অন্যের মধ্যে নিখুঁত হওয়ার দাবি সম্পর্কের ক্ষতি করে।",
            "दूसरों में पूर्णता खोजना रिश्तों को नुकसान पहुँचाता है।",
        ),
    ),
    "W6": (
        "negative",
        "earth",
        ("Expectations remain unfulfilled.", "প্রত্যাশা অপূর্ণ থেকে যায়।", "अपेक्षाएँ अधूरी रह जाती हैं।"),
        (
            "Unmet expectations in relationships can lead to depression.",
            "সম্পর্কে প্রত্যাশা পূরণ না হওয়ায় কখনো অবসাদ আসে।",
            "रिश्तों में अपेक्षाएँ पूरी न होने से कभी-कभी अवसाद आता है।",
        ),
    ),
    "W7": (
        "negative",
        "space",
        (
            "Causes unhappiness and addiction.",
            "মনে অশান্তি ও নেশার প্রবণতা আনে।",
            "दुख और नशे की आदत लाता है।",
        ),
        (
            "Without emotional support, residents may turn to alcohol, smoking or drugs.",
            "মানসিক সহায়তা না পেয়ে বাসিন্দারা মদ, ধূমপান বা মাদকে আসক্ত হতে পারেন।",
            "भावनात्मक सहारा न मिलने पर निवासी शराब, धूम्रपान या नशीले पदार्थों की ओर जा सकते हैं।",
        ),
    ),
    "W8": (
        "negative",
        "water",
        (
            "Makes residents selfish and ready to use unfair means.",
            "বাসিন্দাদের স্বার্থপর করে, অসৎ উপায় নিতে প্রবণ করে।",
            "निवासियों को स्वार्थी बनाता है और अनुचित तरीके अपनाने की ओर ले जाता है।",
        ),
        (
            "Relationships run on compulsion and fear, so others keep away.",
            "সম্পর্ক বাধ্যতা ও ভয়ের ওপর চলে, তাই অন্যরা দূরে থাকে।",
            "रिश्ते मजबूरी और डर पर चलते हैं, इसलिए लोग दूर रहते हैं।",
        ),
    ),
}

_LANG_INDEX = {"en": 0, "bn": 1, "hi": 2}
_ZONES_16 = (
    "N",
    "NNE",
    "NE",
    "ENE",
    "E",
    "ESE",
    "SE",
    "SSE",
    "S",
    "SSW",
    "SW",
    "WSW",
    "W",
    "WNW",
    "NW",
    "NNW",
)
_PADA_CODE = re.compile(r"\b([NESW][1-8])\b")


def _arc_overlaps(a_start: float, a_end: float, b_start: float, b_end: float) -> bool:
    """Do two compass arcs (degrees, start inclusive, may wrap past 360) share any width?"""

    def parts(s: float, e: float) -> list[tuple[float, float]]:
        s, e = s % 360, e % 360
        return [(s, e)] if s < e else [(s, 360.0), (0.0, e)]

    return any(
        x0 < y1 and y0 < x1 for x0, x1 in parts(a_start, a_end) for y0, y1 in parts(b_start, b_end)
    )


@lru_cache(maxsize=1)
def _tips_by_pada() -> dict[str, list[tuple[str, str, str]]]:
    """Entrance tips from the client's 120 Vastu Tips, matched to the padas they speak of.

    A tip that names padas (N3-N4) goes to those; one naming a main direction (North) goes to
    that side's 8 padas; one naming a sub-zone (SSW) goes to the padas that reach into it.
    """
    from app.services.astrology.vastu_engine import PADA_DEFINITIONS
    from app.services.astrology.vastu_tips_data import TIPS

    centres = {p["pada_id"]: float(p["center"]) for p in PADA_DEFINITIONS}
    out: dict[str, list[tuple[str, str, str]]] = {pid: [] for pid in centres}
    for tip in TIPS:
        en = tip[5]
        if "entrance" not in en.lower() and "doormat" not in en.lower():
            continue
        named = [c for c in _PADA_CODE.findall(en) if c in centres]
        if named:
            targets = named
        elif tip[3] in ("N", "E", "S", "W"):
            targets = [pid for pid in centres if pid[0] == tip[3]]
        elif tip[3] in _ZONES_16:
            zc = _ZONES_16.index(tip[3]) * 22.5
            targets = [
                pid
                for pid, c in centres.items()
                if _arc_overlaps(c - 5.625, c + 5.625, zc - 11.25, zc + 11.25)
            ]
        else:
            targets = []
        if tip[4] == "place":  # a tip that recommends the side only fits its good padas
            targets = [pid for pid in targets if ENTRANCE_PADAS[pid][0] == "positive"]
        for pid in targets:
            out[pid].append((tip[5], tip[6], tip[7]))
    return out


def entrance_details(pada_id: str, lang: str) -> dict[str, object] | None:
    """The client's rating, result, relationship effect, element kit and tips for one pada."""
    row = ENTRANCE_PADAS.get(pada_id)
    if row is None:
        return None
    i = _LANG_INDEX.get(lang, 1)
    rating, element, effect, rel = row
    el, colour, metal = ELEMENT_KIT[element]
    return {
        "entrance_rating": rating,
        "entrance_effect": effect[i],
        "entrance_relationships": rel[i],
        "element": el[i],
        "colour": colour[i],
        "metal": metal[i],
        "entrance_tips": [t[i] for t in _tips_by_pada().get(pada_id, [])],
    }
