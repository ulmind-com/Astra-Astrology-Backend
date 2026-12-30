"""Chart-specific wording for the Kundli page: house readings, Moon yogas and life-topic points.

Every sentence is built from the person's own chart: where the house lord sits, which
planets occupy or look at the house, and how strong they are. Nothing here is printed for
everyone. Texts are (en, bn, hi) and houses are whole-sign, counted from the Ascendant.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

Tri = tuple[str, str, str]

PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
MALEFICS = ("Saturn", "Rahu", "Mars", "Ketu", "Sun")
MOON_YOGA_PLANETS = ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")
HARD_HOUSES = (6, 8, 12)

PLANET_NAMES: dict[str, Tri] = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चन्द्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "गुरु"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
}

_ORD_EN = ("1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th", "11th", "12th")
_ORD_BN = ("১ম", "২য়", "৩য়", "৪র্থ", "৫ম", "৬ষ্ঠ", "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ")
_ORD_HI = ("पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे", "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें")

_DIGITS_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _ord(house: int) -> Tri:
    return _ORD_EN[house - 1], _ORD_BN[house - 1], _ORD_HI[house - 1]


def _fmt(template: Tri, **parts: Tri | str) -> Tri:
    """Fill each language's template with that language's part."""
    return tuple(  # type: ignore[return-value]
        template[i].format(**{k: (v if isinstance(v, str) else v[i]) for k, v in parts.items()}) for i in range(3)
    )


def _join(sentences: Iterable[Tri]) -> Tri:
    rows = list(sentences)
    return tuple(" ".join(r[i] for r in rows if r[i]) for i in range(3))  # type: ignore[return-value]


def _list(names: list[Tri]) -> Tri:
    def one(items: list[str], word: str) -> str:
        return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {word} {items[-1]}"

    return tuple(one([n[i] for n in names], w) for i, w in enumerate(("and", "ও", "और")))  # type: ignore[return-value]


# --- What each house stands for -------------------------------------------------------------

_WORK_SUBJECT: tuple[Tri, ...] = (
    ("Your own drive at work", "কাজে নিজের উদ্যম", "काम में आपका उत्साह"),
    ("Savings and family money", "সঞ্চয় ও পরিবারের টাকা", "बचत और परिवार का धन"),
    ("Initiative and skill", "সাহস ও হাতের দক্ষতা", "पहल और हुनर"),
    ("House, land and vehicles", "বাড়ি, জমি ও গাড়ি", "मकान, ज़मीन और वाहन"),
    ("Earning through intelligence", "বুদ্ধি দিয়ে আয়", "बुद्धि से कमाई"),
    ("Job pressure, loans and rivals", "চাকরির চাপ, ঋণ ও প্রতিযোগী", "नौकरी का दबाव, कर्ज़ और प्रतिद्वंद्वी"),
    ("Business and partnership", "ব্যবসা ও অংশীদারি", "व्यापार और साझेदारी"),
    ("Sudden money and risk", "হঠাৎ পাওয়া টাকা ও ঝুঁকি", "अचानक धन और जोखिम"),
    ("Luck and support at work", "কাজে ভাগ্য ও সহায়তা", "काम में भाग्य और सहारा"),
    ("Profession and position", "পেশা ও পদ", "पेशा और पद"),
    ("Income and gains", "আয় ও লাভ", "आय और लाभ"),
    ("Expenses and far-away work", "খরচ ও দূরের কাজ", "खर्च और दूर का काम"),
)

_PEOPLE_SUBJECT: tuple[Tri, ...] = (
    ("Your nature with others", "মানুষের সঙ্গে আপনার স্বভাব", "लोगों के साथ आपका स्वभाव"),
    ("Family and speech", "পরিবার ও কথাবার্তা", "परिवार और वाणी"),
    ("Younger brothers and sisters", "ছোট ভাইবোন", "छोटे भाई-बहन"),
    ("Mother and peace at home", "মা ও ঘরের শান্তি", "माता और घर की शांति"),
    ("Children and love", "সন্তান ও ভালোবাসা", "संतान और प्रेम"),
    ("Quarrels and worries", "ঝগড়া ও দুশ্চিন্তা", "झगड़े और चिंता"),
    ("Married life", "দাম্পত্য জীবন", "दांपत्य जीवन"),
    ("Trust in difficult times", "কঠিন সময়ে ভরসা", "कठिन समय में भरोसा"),
    ("Father and elders", "বাবা ও গুরুজন", "पिता और बुज़ुर्ग"),
    ("Balance of work and home", "কাজ ও ঘরের ভারসাম্য", "काम और घर का संतुलन"),
    ("Elder siblings and friends", "বড় ভাইবোন ও বন্ধু", "बड़े भाई-बहन और मित्र"),
    ("Rest and private life", "বিশ্রাম ও নিজের সময়", "आराम और निजी जीवन"),
)

# --- What it means when the lord of a house goes to house 1..12 ------------------------------

_LORD_WORK: tuple[Tri, ...] = (
    ("your own effort and name bring the result", "ফল আসে নিজের চেষ্টা ও পরিচয়ে", "फल आपकी मेहनत और पहचान से मिलता है"),
    ("it adds to savings, and good speech helps", "সঞ্চয় বাড়ে, আর ভালো কথা কাজে লাগে", "बचत बढ़ती है और मधुर वाणी काम आती है"),
    ("courage, writing, selling and short trips help", "সাহস, লেখালেখি, বিক্রি ও ছোট যাত্রা সাহায্য করে", "साहस, लेखन, बिक्री और छोटी यात्राएँ मदद करती हैं"),
    ("home, land and your mother's support matter", "ঘর, জমি ও মায়ের সহায়তা বড় ভূমিকা নেয়", "घर, ज़मीन और माता का सहारा मायने रखता है"),
    ("study, ideas and creative work bring growth", "পড়াশোনা, ভাবনা ও সৃজনশীল কাজে উন্নতি হয়", "पढ़ाई, विचार और रचनात्मक काम से उन्नति होती है"),
    ("it comes through service, competition and daily hard work, so keep loans small", "ফল আসে চাকরি, প্রতিযোগিতা ও রোজকার পরিশ্রমে, তাই ঋণ কম রাখুন", "फल नौकरी, प्रतियोगिता और रोज़ की मेहनत से आता है, इसलिए कर्ज़ कम रखें"),
    ("partners, clients and agreements open the way", "অংশীদার, গ্রাহক ও চুক্তি পথ খুলে দেয়", "साझेदार, ग्राहक और समझौते रास्ता खोलते हैं"),
    ("it moves up and down, so research suits you and quick risk does not", "ওঠানামা থাকে, তাই গবেষণার কাজ মানায়, চটজলদি ঝুঁকি নয়", "उतार-चढ़ाव रहता है, इसलिए शोध का काम ठीक है, जल्दी का जोखिम नहीं"),
    ("teachers, father and higher learning open doors", "শিক্ষক, বাবা ও উচ্চশিক্ষা পথ খুলে দেয়", "गुरु, पिता और उच्च शिक्षा रास्ते खोलते हैं"),
    ("it shows in your profession and public name", "তা প্রকাশ পায় পেশায় ও সুনামে", "यह पेशे और सार्वजनिक नाम में दिखता है"),
    ("it turns into income and help from friends", "তা আয়ে ও বন্ধুদের সহায়তায় রূপ নেয়", "यह आय और मित्रों की मदद में बदलता है"),
    ("part of it goes into expenses, while foreign or quiet work suits you", "কিছুটা খরচে চলে যায়, তবে বিদেশ বা আড়ালের কাজ মানায়", "कुछ भाग खर्च में जाता है, पर विदेश या पर्दे के पीछे का काम ठीक रहता है"),
)

# The same for the lords of houses 6, 8 and 12, which carry pressure to the place they visit.
_HARD_LORD_WORK: tuple[Tri, ...] = (
    ("do not take every burden on yourself", "সব দায় একা নেবেন না", "हर बोझ अकेले न उठाएँ"),
    ("keep family savings separate and avoid lending", "পরিবারের সঞ্চয় আলাদা রাখুন, ধার দেওয়া এড়ান", "परिवार की बचत अलग रखें और उधार देने से बचें"),
    ("think before bold steps and read before you sign", "সাহসী পদক্ষেপের আগে ভাবুন, সই করার আগে পড়ুন", "बड़ा कदम उठाने से पहले सोचें और हस्ताक्षर से पहले पढ़ें"),
    ("check papers well before buying land or a vehicle", "জমি বা গাড়ি কেনার আগে কাগজ ভালো করে দেখুন", "ज़मीन या वाहन खरीदने से पहले कागज़ अच्छी तरह जाँचें"),
    ("stay away from betting and guesswork with money", "বাজি ও আন্দাজে টাকা খাটানো থেকে দূরে থাকুন", "सट्टे और अंदाज़े से पैसा लगाने से दूर रहें"),
    ("steady work wins over rivals and loans", "ধৈর্য ধরে কাজ করলে প্রতিযোগী ও ঋণ দুটোই সামলানো যায়", "लगातार मेहनत से प्रतिद्वंद्वी और कर्ज़ दोनों सँभलते हैं"),
    ("put partnership terms in writing", "অংশীদারির শর্ত লিখে রাখুন", "साझेदारी की शर्तें लिखकर रखें"),
    ("old difficulties can turn useful with patience", "ধৈর্য ধরলে পুরোনো অসুবিধাও কাজে লাগে", "धैर्य रखने पर पुरानी कठिनाई भी काम आती है"),
    ("do not lean on luck alone, take advice from elders", "শুধু ভাগ্যের ভরসায় না থেকে গুরুজনের পরামর্শ নিন", "केवल भाग्य के भरोसे न रहें, बुज़ुर्गों की सलाह लें"),
    ("pressure at work can rise, so keep your record clean", "কাজের চাপ বাড়তে পারে, তাই হিসাব পরিষ্কার রাখুন", "काम का दबाव बढ़ सकता है, इसलिए अपना रिकॉर्ड साफ़ रखें"),
    ("part of the gain goes out, so save as soon as you earn", "লাভের কিছুটা বেরিয়ে যায়, তাই আয় হলেই আগে জমান", "लाभ का कुछ भाग निकल जाता है, इसलिए कमाते ही बचत करें"),
    ("spending stays contained when you plan it ahead", "আগে থেকে হিসাব করলে খরচ নিয়ন্ত্রণে থাকে", "पहले से योजना बनाने पर खर्च काबू में रहता है"),
)

_LORD_PEOPLE: tuple[Tri, ...] = (
    ("much depends on your own attitude", "অনেকটাই নির্ভর করে আপনার নিজের আচরণে", "बहुत कुछ आपके अपने व्यवहार पर निर्भर है"),
    ("family stays at the centre and sweet words hold it together", "পরিবার থাকে কেন্দ্রে, মিষ্টি কথা সবাইকে বেঁধে রাখে", "परिवार केंद्र में रहता है और मीठे बोल उसे जोड़े रखते हैं"),
    ("open talk and short trips together bring closeness", "খোলামেলা কথা ও একসঙ্গে ছোট বেড়ানো কাছে আনে", "खुली बातचीत और साथ की छोटी यात्राएँ नज़दीकी लाती हैं"),
    ("home and mother give warmth", "ঘর ও মা উষ্ণতা দেয়", "घर और माता से अपनापन मिलता है"),
    ("affection and shared joys strengthen it", "স্নেহ ও একসঙ্গে আনন্দ তা মজবুত করে", "स्नेह और साझा खुशियाँ इसे मज़बूत करती हैं"),
    ("small disputes can come, so settle them the same day", "ছোটখাটো বিবাদ হতে পারে, সেদিনই মিটিয়ে নিন", "छोटे विवाद हो सकते हैं, उन्हें उसी दिन सुलझा लें"),
    ("your partner plays a large part, and respect works both ways", "সঙ্গীর ভূমিকা বড়, সম্মান দুদিক থেকেই চাই", "जीवनसाथी की भूमिका बड़ी है, सम्मान दोनों ओर से चाहिए"),
    ("trust takes time, so do not hide things", "ভরসা গড়তে সময় লাগে, তাই কিছু লুকোবেন না", "भरोसा बनने में समय लगता है, इसलिए कुछ न छिपाएँ"),
    ("elders' blessings and shared faith support it", "গুরুজনের আশীর্বাদ ও একই বিশ্বাস সহায় হয়", "बुज़ुर्गों का आशीर्वाद और साझा आस्था सहारा देती है"),
    ("work takes much of the time, so set some aside for family", "কাজ অনেকটা সময় নেয়, তাই পরিবারের জন্য সময় রাখুন", "काम बहुत समय लेता है, इसलिए परिवार के लिए समय निकालें"),
    ("friends and elder siblings stand by you", "বন্ধু ও বড় ভাইবোন পাশে থাকে", "मित्र और बड़े भाई-बहन साथ देते हैं"),
    ("distance or separate routines can come, so stay in touch", "দূরত্ব বা আলাদা রুটিন আসতে পারে, তাই যোগাযোগ রাখুন", "दूरी या अलग दिनचर्या आ सकती है, इसलिए संपर्क बनाए रखें"),
)

_HARD_LORD_PEOPLE: tuple[Tri, ...] = (
    ("do not carry tension alone, speak about it", "চাপ একা বয়ে বেড়াবেন না, কাছের মানুষকে বলুন", "तनाव अकेले न ढोएँ, अपनों से बात करें"),
    ("weigh your words in family talk and keep money matters clear", "পরিবারে মেপে কথা বলুন, টাকার হিসাব পরিষ্কার রাখুন", "परिवार में तौलकर बोलें और पैसों की बात साफ़ रखें"),
    ("direct talk clears misunderstanding with siblings", "সোজাসুজি কথা বললে ভাইবোনের ভুল বোঝাবুঝি মেটে", "सीधी बात से भाई-बहनों की गलतफ़हमी दूर होती है"),
    ("keep outside worries out of the home", "বাইরের চিন্তা ঘরে আনবেন না", "बाहर की चिंता घर में न लाएँ"),
    ("be patient with children and loved ones", "সন্তান ও প্রিয়জনের সঙ্গে ধৈর্য রাখুন", "संतान और प्रियजनों के साथ धैर्य रखें"),
    ("staying calm helps you come out of disputes well", "শান্ত থাকলে বিবাদ থেকে ভালোভাবে বেরিয়ে আসা যায়", "शांत रहने पर आप विवाद से अच्छी तरह निकल आते हैं"),
    ("do not let small matters grow between husband and wife", "স্বামী-স্ত্রীর মধ্যে ছোট কথা বড় হতে দেবেন না", "पति-पत्नी के बीच छोटी बात को बड़ा न होने दें"),
    ("hard times can make the bond deeper", "কঠিন সময় সম্পর্ককে আরও গভীর করতে পারে", "कठिन समय रिश्ते को और गहरा कर सकता है"),
    ("use soft words when you disagree with elders", "গুরুজনের সঙ্গে মতভেদ হলে নরম ভাষায় বলুন", "बुज़ुर्गों से मतभेद हो तो नरमी से बोलें"),
    ("do not bring work pressure home", "কাজের চাপ বাড়িতে আনবেন না", "काम का दबाव घर न लाएँ"),
    ("keep money out of friendship", "বন্ধুত্বে টাকার লেনদেন আনবেন না", "मित्रता में पैसों का लेन-देन न लाएँ"),
    ("quiet time and prayer calm the mind", "নিরিবিলি সময় ও প্রার্থনা মন শান্ত করে", "एकांत और प्रार्थना मन को शांत करते हैं"),
)

# --- What a planet does in the house it occupies ----------------------------------------------

_PLANET_WORK: dict[str, Tri] = {
    "Sun": ("gives authority and suits government or leadership work", "কর্তৃত্ব দেয়; সরকারি বা নেতৃত্বের কাজ মানায়", "अधिकार देता है; सरकारी या नेतृत्व का काम ठीक रहता है"),
    "Moon": ("suits work with people, food, water or art, though income can vary", "মানুষ, খাবার, জল বা শিল্পের কাজ মানায়, তবে আয় ওঠানামা করতে পারে", "लोगों, भोजन, जल या कला का काम ठीक रहता है, पर आय घट-बढ़ सकती है"),
    "Mars": ("suits land, machines, defence or medical work; avoid haste", "জমি, যন্ত্র, প্রতিরক্ষা বা চিকিৎসার কাজ মানায়; তাড়াহুড়ো নয়", "ज़मीन, मशीन, रक्षा या चिकित्सा का काम ठीक रहता है; जल्दबाज़ी न करें"),
    "Mercury": ("favours trade, accounts, writing and speaking", "ব্যবসা, হিসাব, লেখা ও কথার কাজে ভালো", "व्यापार, हिसाब, लेखन और बोलने के काम में अच्छा है"),
    "Jupiter": ("favours teaching, advice, law and honest gain", "শিক্ষা, পরামর্শ, আইন ও সৎ আয়ে ভালো", "शिक्षा, सलाह, कानून और ईमानदार कमाई में अच्छा है"),
    "Venus": ("favours art, beauty, clothes and comfort-related work", "শিল্প, সাজসজ্জা, পোশাক ও আরামের জিনিসের কাজে ভালো", "कला, सौंदर्य, वस्त्र और सुख-सुविधा के काम में अच्छा है"),
    "Saturn": ("makes progress slow but lasting; service and hard work pay", "উন্নতি ধীর কিন্তু স্থায়ী; সেবা ও পরিশ্রমে ফল মেলে", "उन्नति धीमी पर टिकाऊ रहती है; सेवा और मेहनत का फल मिलता है"),
    "Rahu": ("suits technology, foreign links and new paths; check before you pay", "প্রযুক্তি, বিদেশ ও নতুন পথে মানায়; টাকা দেওয়ার আগে যাচাই করুন", "तकनीक, विदेश और नए रास्ते ठीक रहते हैं; पैसा देने से पहले जाँचें"),
    "Ketu": ("suits research, healing and spiritual work; keep accounts clear", "গবেষণা, চিকিৎসা ও আধ্যাত্মিক কাজে মানায়; হিসাব পরিষ্কার রাখুন", "शोध, उपचार और आध्यात्मिक काम ठीक रहते हैं; हिसाब साफ़ रखें"),
}

_PLANET_PEOPLE: dict[str, Tri] = {
    "Sun": ("brings strong self-respect, so leave ego out of close ties", "আত্মসম্মান বাড়ায়, তাই কাছের সম্পর্কে অহং রাখবেন না", "आत्मसम्मान बढ़ाता है, इसलिए करीबी रिश्तों में अहं न रखें"),
    "Moon": ("makes you tender and caring, though moods change", "মন কোমল ও যত্নশীল করে, তবে মেজাজ বদলায়", "मन को कोमल और स्नेही बनाता है, पर मनोदशा बदलती रहती है"),
    "Mars": ("brings warmth and also temper, so pause before you answer", "উষ্ণতা আনে, রাগও আনে, তাই উত্তর দেওয়ার আগে একটু থামুন", "गर्मजोशी के साथ गुस्सा भी लाता है, इसलिए जवाब से पहले रुकें"),
    "Mercury": ("keeps ties light with talk and humour", "কথা ও হাসিতে সম্পর্ক হালকা রাখে", "बातचीत और हँसी से रिश्ते हल्के रखता है"),
    "Jupiter": ("protects ties with wisdom and goodwill", "জ্ঞান ও শুভেচ্ছায় সম্পর্ক রক্ষা করে", "समझदारी और सद्भाव से रिश्तों की रक्षा करता है"),
    "Venus": ("brings affection, beauty and comfort", "ভালোবাসা, সৌন্দর্য ও আরাম আনে", "प्रेम, सुंदरता और सुख लाता है"),
    "Saturn": ("gives a strong sense of duty but few words, so show affection openly", "দায়িত্ববোধ দেয়, কথা কম, তাই স্নেহ প্রকাশ করুন", "कर्तव्य का भाव देता है पर शब्द कम, इसलिए स्नेह खुलकर जताएँ"),
    "Rahu": ("can cause misunderstanding from half-heard words, so ask directly", "আধশোনা কথায় ভুল বোঝাবুঝি আনতে পারে, তাই সোজা জিজ্ঞাসা করুন", "अधूरी बात से गलतफ़हमी ला सकता है, इसलिए सीधे पूछें"),
    "Ketu": ("brings some detachment, so make time for each other", "একটু উদাসীনতা আনে, তাই একে অপরকে সময় দিন", "थोड़ी उदासीनता लाता है, इसलिए एक-दूसरे को समय दें"),
}

_LOOK: dict[str, Tri] = {
    "Sun": ("which brings recognition along with some pressure", "এতে স্বীকৃতি আসে, সঙ্গে কিছু চাপও", "जिससे पहचान मिलती है और कुछ दबाव भी"),
    "Moon": ("which brings goodwill, with some ups and downs", "এতে মানুষের শুভেচ্ছা মেলে, কিছু ওঠানামাও থাকে", "जिससे लोगों की सद्भावना मिलती है, कुछ उतार-चढ़ाव के साथ"),
    "Mars": ("which gives speed, so avoid haste and anger", "এতে গতি আসে, তাই তাড়া ও রাগ এড়ান", "जिससे गति मिलती है, इसलिए जल्दबाज़ी और गुस्से से बचें"),
    "Mercury": ("which helps through clear talk", "এতে পরিষ্কার কথাবার্তা কাজে লাগে", "जिससे साफ़ बातचीत काम आती है"),
    "Jupiter": ("which gives protection and good advice", "এতে সুরক্ষা ও ভালো পরামর্শ মেলে", "जिससे सुरक्षा और अच्छी सलाह मिलती है"),
    "Venus": ("which adds comfort and cooperation", "এতে আরাম ও সহযোগিতা বাড়ে", "जिससे सुख और सहयोग बढ़ता है"),
    "Saturn": ("which brings delay but lasting results", "এতে দেরি হয়, তবে ফল স্থায়ী হয়", "जिससे देर होती है, पर फल टिकाऊ रहता है"),
}

_FULL_LOOKS: dict[str, tuple[int, ...]] = {"Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}

_STATE: dict[str, Tri] = {
    "Exalted": ("exalted", "উচ্চ", "उच्च"),
    "Moolatrikona": ("very strong", "খুব বলবান", "बहुत बलवान"),
    "Own Sign": ("in its own sign", "নিজের রাশিতে", "अपनी राशि में"),
    "Debilitated": ("debilitated", "নীচ", "नीच"),
}
_STRONG = ("Exalted", "Moolatrikona", "Own Sign")


class ChartFacts:
    """The parts of a birth chart that the readings below use."""

    def __init__(
        self,
        *,
        asc_sign_idx: int,
        planet_houses: dict[str, int],
        sign_lords: list[str],
        dignities: Iterable[Any] = (),
        points: list[int] | None = None,
    ) -> None:
        self.asc = asc_sign_idx
        self.houses = {p: planet_houses[p] for p in PLANETS if p in planet_houses}
        self._lords = sign_lords
        self._dignity = {d.planet: d for d in dignities}
        self.points = points if points and len(points) == 12 else None

    def lord(self, house: int) -> str:
        return self._lords[(self.asc + house - 1) % 12]

    def occupants(self, house: int) -> list[str]:
        return [p for p in PLANETS if self.houses.get(p) == house]

    def looking_at(self, house: int) -> list[str]:
        out = []
        for planet, at in self.houses.items():
            if planet in ("Rahu", "Ketu"):
                continue
            if ((house - at) % 12) + 1 in _FULL_LOOKS.get(planet, (7,)):
                out.append(planet)
        order = ("Jupiter", "Saturn", "Mars", "Venus", "Mercury", "Moon", "Sun")
        return sorted(out, key=order.index)

    def dignity(self, planet: str) -> str:
        return getattr(self._dignity.get(planet), "dignity", "") or ""

    def is_strong(self, planet: str) -> bool:
        return self.dignity(planet) in _STRONG

    def is_weak(self, planet: str) -> bool:
        d = self._dignity.get(planet)
        return bool(d and d.dignity == "Debilitated" and not d.neechabhanga)

    def is_rescued(self, planet: str) -> bool:
        d = self._dignity.get(planet)
        return bool(d and d.dignity == "Debilitated" and d.neechabhanga)

    def is_combust(self, planet: str) -> bool:
        return bool(getattr(self._dignity.get(planet), "is_combust", False))

    def named(self, planet: str) -> Tri:
        """The planet's name with its state, such as 'Mars (exalted)'."""
        state = _STATE.get(self.dignity(planet))
        name = PLANET_NAMES[planet]
        return name if not state else _fmt(("{n} ({s})",) * 3, n=name, s=state)


def _condition(f: ChartFacts, planet: str) -> Tri | None:
    """How strong the house lord is, in one sentence. None when there is nothing to tell."""
    n = PLANET_NAMES[planet]
    if f.is_strong(planet):
        return _fmt(("{n} is strong, so results come with less struggle.", "{n} বলবান, তাই ফল আসে কম কষ্টে।", "{n} बलवान हैं, इसलिए फल कम संघर्ष में मिलता है।"), n=n)
    if f.is_rescued(planet):
        return _fmt(("{n} starts weak but gets support, so results improve after early effort.", "{n} শুরুতে দুর্বল হলেও সহায়তা পায়, তাই প্রথম দিকের পরিশ্রমের পর ফল ভালো হয়।", "{n} शुरू में कमज़ोर हैं पर सहारा पाते हैं, इसलिए आरंभिक मेहनत के बाद फल सुधरता है।"), n=n)
    if f.is_weak(planet):
        return _fmt(("{n} is weak, so give it more effort and patience.", "{n} দুর্বল, তাই বেশি চেষ্টা ও ধৈর্য চাই।", "{n} कमज़ोर हैं, इसलिए अधिक प्रयास और धैर्य चाहिए।"), n=n)
    if f.is_combust(planet):
        return _fmt(("{n} is very close to the Sun and loses some strength, so do not rush.", "{n} সূর্যের খুব কাছে থাকায় কিছুটা দুর্বল, তাই তাড়াহুড়ো করবেন না।", "{n} सूर्य के बहुत निकट होने से कुछ कमज़ोर हैं, इसलिए जल्दबाज़ी न करें।"), n=n)
    if f.dignity(planet) == "Friendly Sign":
        return _fmt(("{n} is in a friendly sign, which helps.", "{n} বন্ধু রাশিতে আছে, এটা সহায়ক।", "{n} मित्र राशि में हैं, यह सहायक है।"), n=n)
    if f.dignity(planet) == "Enemy Sign":
        return _fmt(("{n} is in an unfriendly sign, so results can come a little late.", "{n} শত্রু রাশিতে আছে, তাই ফল একটু দেরিতে আসতে পারে।", "{n} शत्रु राशि में हैं, इसलिए फल थोड़ी देर से मिल सकता है।"), n=n)
    return None


def _lord_line(f: ChartFacts, house: int, subject: Tri, soft: tuple[Tri, ...], hard: tuple[Tri, ...]) -> Tri:
    lord = f.lord(house)
    at = f.houses[lord]
    meaning = (hard if house in HARD_HOUSES else soft)[at - 1]
    if at == house:
        template: Tri = (
            "{s}: the ruling planet {n} sits in its own house here. {m}.",
            "{s}: অধিপতি {n} এই ঘরেই আছে। {m}।",
            "{s}: स्वामी {n} इसी भाव में हैं। {m}।",
        )
    else:
        template = (
            "{s}: the ruling planet {n} is in the {o} house. {m}.",
            "{s}: অধিপতি {n} আছে {o} ঘরে। {m}।",
            "{s}: स्वामी {n} {o} भाव में हैं। {m}।",
        )
    meaning = (meaning[0][0].upper() + meaning[0][1:], meaning[1], meaning[2])
    return _fmt(template, s=subject, n=PLANET_NAMES[lord], o=_ord(at), m=meaning)


def _occupant_lines(f: ChartFacts, house: int, table: dict[str, Tri]) -> list[Tri]:
    template: Tri = ("{n} here {m}.", "এখানে {n}: {m}।", "यहाँ {n}: {m}।")
    return [_fmt(template, n=f.named(p), m=table[p]) for p in f.occupants(house)]


def _look_line(f: ChartFacts, house: int) -> Tri:
    looking = f.looking_at(house)
    if not looking:
        return _fmt(
            ("No planet sits here or looks at it, so {n} decides the result.", "এখানে কোনো গ্রহ নেই, কারও দৃষ্টিও নেই, তাই ফল ঠিক করে {n}।", "यहाँ न कोई ग्रह है, न किसी की दृष्टि, इसलिए फल {n} तय करते हैं।"),
            n=PLANET_NAMES[f.lord(house)],
        )
    return _join(
        _fmt(("{n} looks at this house, {m}.", "{n} এই ঘরে দৃষ্টি দিচ্ছে, {m}।", "{n} की दृष्टि इस भाव पर है, {m}।"), n=PLANET_NAMES[p], m=_LOOK[p])
        for p in looking[:2]
    )


def house_work_and_people(f: ChartFacts, house: int) -> tuple[Tri, Tri]:
    """(work and money, relationships) for one house of this chart."""
    condition = _condition(f, f.lord(house))
    work = [_lord_line(f, house, _WORK_SUBJECT[house - 1], _LORD_WORK, _HARD_LORD_WORK)]
    work += _occupant_lines(f, house, _PLANET_WORK)
    if condition and house not in HARD_HOUSES:
        work.append(condition)
    people = [_lord_line(f, house, _PEOPLE_SUBJECT[house - 1], _LORD_PEOPLE, _HARD_LORD_PEOPLE)]
    people += _occupant_lines(f, house, _PLANET_PEOPLE) or [_look_line(f, house)]
    return _join(work), _join(people)


def house_overview(f: ChartFacts, house: int, *, name: Tri, sign: Tri, meaning: Tri) -> Tri:
    lord = f.lord(house)
    at = f.houses[lord]
    if at == house:
        first: Tri = (
            "{h} falls in {s}. Its ruler {n} is in this same house.",
            "{h}: {s} রাশি। অধিপতি {n} এই ঘরেই আছে।",
            "{h}: {s} राशि। स्वामी {n} इसी भाव में हैं।",
        )
    else:
        first = (
            "{h} falls in {s}. Its ruler {n} is in the {o} house.",
            "{h}: {s} রাশি। অধিপতি {n} আছে {o} ঘরে।",
            "{h}: {s} राशि। स्वामी {n} {o} भाव में हैं।",
        )
    here = f.occupants(house)
    second: Tri
    if here:
        many = len(here) > 1
        second = _fmt(
            ("{p} " + ("are" if many else "is") + " placed here.", "এই ঘরে আছে {p}।", "इस भाव में {p} हैं।"),
            p=_list([f.named(p) for p in here]),
        )
    else:
        second = ("No planet is placed here.", "এই ঘরে কোনো গ্রহ নেই।", "इस भाव में कोई ग्रह नहीं है।")
    third = _fmt(("It stands for: {m}", "এই ঘর থেকে দেখা হয়: {m}", "इस भाव से देखते हैं: {m}"), m=meaning)
    return _join([_fmt(first, h=name, s=sign, n=PLANET_NAMES[lord], o=_ord(at)), second, third])


# --- Yogas counted from the Moon --------------------------------------------------------------

_MOON_YOGA_GIFT: dict[str, Tri] = {
    "Mars": ("courage and enterprise", "সাহস ও উদ্যোগ", "साहस और उद्यम"),
    "Mercury": ("clever speech and skill in trade or the arts", "সুন্দর কথা এবং ব্যবসা বা শিল্পে দক্ষতা", "चतुर वाणी और व्यापार या कला में कुशलता"),
    "Jupiter": ("learning, respect and honest wealth", "বিদ্যা, সম্মান ও সৎ সম্পদ", "विद्या, सम्मान और ईमानदार धन"),
    "Venus": ("comfort, charm and love of beauty", "আরাম, আকর্ষণ ও সৌন্দর্যবোধ", "सुख, आकर्षण और सौंदर्य-प्रेम"),
    "Saturn": ("patience, endurance and respect earned slowly", "ধৈর্য, সহনশক্তি ও ধীরে অর্জিত সম্মান", "धैर्य, सहनशक्ति और धीरे-धीरे मिला सम्मान"),
}


def moon_side_yogas(planet_from_moon: dict[str, int]) -> list[dict[str, Tri]]:
    """Sunapha, Anapha or Durudhura, only when a planet really stands beside the Moon.

    The Sun, Rahu and Ketu do not count. Planets on both sides form Durudhura, which then
    replaces the two single yogas.
    """
    after = [p for p in MOON_YOGA_PLANETS if planet_from_moon.get(p) == 2]
    before = [p for p in MOON_YOGA_PLANETS if planet_from_moon.get(p) == 12]
    if not after and not before:
        return []
    names = lambda ps: _list([PLANET_NAMES[p] for p in ps])  # noqa: E731
    gifts = _join(
        _fmt(("{n} gives {g}.", "{n} দেয় {g}।", "{n} देते हैं {g}।"), n=PLANET_NAMES[p], g=_MOON_YOGA_GIFT[p]) for p in after + before
    )
    if after and before:
        return [
            {
                "name": ("Durudhura Yoga", "দুরুধরা যোগ", "दुरुधरा योग"),
                "description": _fmt(
                    ("Planets stand on both sides of your Moon: {a} in the 2nd sign from it and {b} in the 12th.", "আপনার চন্দ্রের দুই পাশেই গ্রহ আছে: ২য় রাশিতে {a}, ১২শ রাশিতে {b}।", "आपके चन्द्र के दोनों ओर ग्रह हैं: दूसरी राशि में {a}, बारहवीं राशि में {b}।"),
                    a=names(after), b=names(before),
                ),
                "effects": _fmt(
                    ("Brings comforts, helpers and a giving nature. {g}", "সুখ-সুবিধা, সাহায্যকারী মানুষ ও দানশীল মন দেয়। {g}", "सुख-सुविधा, सहायक लोग और उदार मन देता है। {g}"),
                    g=gifts,
                ),
            }
        ]
    if after:
        return [
            {
                "name": ("Sunapha Yoga", "সুনফা যোগ", "सुनफा योग"),
                "description": _fmt(("In your chart {a} stands in the 2nd sign from the Moon.", "আপনার ছকে চন্দ্র থেকে ২য় রাশিতে আছে {a}।", "आपकी कुंडली में चन्द्र से दूसरी राशि में {a} हैं।"), a=names(after)),
                "effects": _fmt(
                    ("You build your money by your own effort. {g}", "নিজের চেষ্টায় অর্থ গড়েন। {g}", "आप अपने प्रयास से धन बनाते हैं। {g}"),
                    g=gifts,
                ),
            }
        ]
    return [
        {
            "name": ("Anapha Yoga", "অনফা যোগ", "अनफा योग"),
            "description": _fmt(("In your chart {b} stands in the 12th sign from the Moon.", "আপনার ছকে চন্দ্র থেকে ১২শ রাশিতে আছে {b}।", "आपकी कुंडली में चन्द्र से बारहवीं राशि में {b} हैं।"), b=names(before)),
            "effects": _fmt(
                ("Brings good manners, a known name and inner calm. {g}", "ভদ্র আচরণ, পরিচিতি ও মনের শান্তি দেয়। {g}", "अच्छा व्यवहार, पहचान और मन की शांति देता है। {g}"),
                g=gifts,
            ),
        }
    ]


# --- Strong and weak points of a life topic ---------------------------------------------------

TOPIC_HOUSES: dict[str, tuple[int, ...]] = {
    "love_marriage": (7, 5),
    "career_authority": (10, 6),
    "wealth_debt": (2, 11),
    "property_vastu": (4,),
    "education_progeny_foreign": (5, 9),
}

_TOPIC_HELPERS: dict[str, tuple[str, ...]] = {
    "love_marriage": ("Venus",),
    "career_authority": ("Saturn", "Sun"),
    "wealth_debt": ("Jupiter",),
    "property_vastu": ("Mars", "Venus"),
    "education_progeny_foreign": ("Jupiter", "Mercury"),
}

_TOPIC_IN: dict[str, Tri] = {
    "love_marriage": ("In love and marriage", "প্রেম ও বিয়েতে", "प्रेम और विवाह में"),
    "career_authority": ("At work", "কাজের ক্ষেত্রে", "काम के क्षेत्र में"),
    "wealth_debt": ("With money", "টাকার ব্যাপারে", "धन के मामले में"),
    "property_vastu": ("For house, land and vehicles", "বাড়ি, জমি ও গাড়িতে", "मकान, ज़मीन और वाहन में"),
    "education_progeny_foreign": ("For study, children and foreign plans", "পড়াশোনা, সন্তান ও বিদেশের পরিকল্পনায়", "पढ़ाई, संतान और विदेश की योजना में"),
}

_CARE_PLANET: dict[str, Tri] = {
    "Sun": ("listen before you decide, and leave ego aside", "সিদ্ধান্তের আগে অন্যের কথা শুনুন, অহং সরিয়ে রাখুন", "निर्णय से पहले दूसरों की सुनें और अहं अलग रखें"),
    "Mars": ("avoid haste and angry words", "তাড়াহুড়ো ও রাগের কথা এড়ান", "जल्दबाज़ी और गुस्से की बातों से बचें"),
    "Saturn": ("delays can come, so start early and stay patient", "দেরি হতে পারে, তাই আগে শুরু করুন ও ধৈর্য রাখুন", "देर हो सकती है, इसलिए पहले शुरू करें और धैर्य रखें"),
    "Rahu": ("check promises and papers before you trust them", "কথা ও কাগজ যাচাই করে তবেই ভরসা করুন", "वादों और कागज़ों को जाँचकर ही भरोसा करें"),
    "Ketu": ("do not leave things half done or unsaid", "কাজ বা কথা অর্ধেক ফেলে রাখবেন না", "काम या बात अधूरी न छोड़ें"),
}

_CARE_PLACE: dict[int, Tri] = {
    6: ("disputes or loans can slow things, so finish pending matters early", "বিবাদ বা ঋণে কাজ আটকাতে পারে, তাই বাকি কাজ আগে মেটান", "विवाद या कर्ज़ से काम अटक सकता है, इसलिए लंबित काम पहले निपटाएँ"),
    8: ("sudden changes can come, so keep a reserve and avoid risk", "হঠাৎ বদল আসতে পারে, তাই কিছু জমা রাখুন ও ঝুঁকি এড়ান", "अचानक बदलाव आ सकते हैं, इसलिए कुछ बचाकर रखें और जोखिम से बचें"),
    12: ("expense or distance can pull things back, so plan it ahead", "খরচ বা দূরত্ব বাধা হতে পারে, তাই আগে পরিকল্পনা করুন", "खर्च या दूरी बाधा बन सकती है, इसलिए पहले से योजना बनाएँ"),
}

_GOOD_PLACE: dict[int, Tri] = {
    1: ("your own effort carries it forward", "নিজের চেষ্টাতেই তা এগোয়", "आपका अपना प्रयास इसे आगे बढ़ाता है"),
    2: ("family and savings support it", "পরিবার ও সঞ্চয় সহায় হয়", "परिवार और बचत सहारा देते हैं"),
    3: ("courage and skill bring gain", "সাহস ও দক্ষতায় লাভ হয়", "साहस और हुनर से लाभ होता है"),
    4: ("home and mother support it", "ঘর ও মা সহায় হয়", "घर और माता सहारा देते हैं"),
    5: ("intelligence and good luck help", "বুদ্ধি ও সৌভাগ্য সাহায্য করে", "बुद्धि और सौभाग्य मदद करते हैं"),
    7: ("a partner's support brings growth", "সঙ্গী বা অংশীদারের সহায়তায় উন্নতি হয়", "साथी या साझेदार के सहारे उन्नति होती है"),
    9: ("luck and elders' advice help", "ভাগ্য ও গুরুজনের পরামর্শ সাহায্য করে", "भाग्य और बुज़ुर्गों की सलाह मदद करती है"),
    10: ("work and good name support it", "কাজ ও সুনাম সহায় হয়", "काम और अच्छा नाम सहारा देते हैं"),
    11: ("gains and friends support it", "লাভ ও বন্ধুরা সহায় হয়", "लाभ और मित्र सहारा देते हैं"),
}

_GOOD_PLANET: dict[str, Tri] = {
    "Jupiter": ("good advice and honesty protect you", "ভালো পরামর্শ ও সততা আপনাকে রক্ষা করে", "अच्छी सलाह और ईमानदारी आपकी रक्षा करती है"),
    "Venus": ("comfort and cooperation grow", "আরাম ও সহযোগিতা বাড়ে", "सुख और सहयोग बढ़ता है"),
    "Mercury": ("clear thinking and good talk help", "পরিষ্কার চিন্তা ও ভালো কথা সাহায্য করে", "साफ़ सोच और अच्छी बातचीत मदद करती है"),
    "Moon": ("people's goodwill helps", "মানুষের শুভেচ্ছা সাহায্য করে", "लोगों की सद्भावना मदद करती है"),
}


def topic_points(f: ChartFacts, topic: str) -> tuple[list[Tri], list[Tri]]:
    """(strong points, points to take care of) for a life topic, strongest reason first."""
    houses = TOPIC_HOUSES[topic]
    topic_in = _TOPIC_IN[topic]
    good: list[Tri] = []
    care: list[Tri] = []

    def add(to: list[Tri], template: Tri, **parts: Tri | str) -> None:
        line = _fmt(template, t=topic_in, **parts)
        if line not in to:
            to.append(line)

    for h in houses:
        lord = f.lord(h)
        at = f.houses[lord]
        parts = {"n": PLANET_NAMES[lord], "h": _ord(h), "o": _ord(at)}
        if h in HARD_HOUSES:
            continue
        if at in _CARE_PLACE:
            add(care, ("{n}, ruler of the {h} house, is in the {o} house. {t}, {m}.", "{h} ঘরের অধিপতি {n} আছে {o} ঘরে। {t} {m}।", "{h} भाव के स्वामी {n} {o} भाव में हैं। {t} {m}।"), m=_CARE_PLACE[at], **parts)
        elif at == h:
            add(good, ("{n} rules the {h} house and sits in it. {t}, this is a firm base.", "{h} ঘরের অধিপতি {n} নিজের ঘরেই আছে। {t} এটা মজবুত ভিত।", "{h} भाव के स्वामी {n} अपने ही भाव में हैं। {t} यह मज़बूत आधार है।"), **parts)
        else:
            add(good, ("{n}, ruler of the {h} house, is in the {o} house. {t}, {m}.", "{h} ঘরের অধিপতি {n} আছে {o} ঘরে। {t} {m}।", "{h} भाव के स्वामी {n} {o} भाव में हैं। {t} {m}।"), m=_GOOD_PLACE[at], **parts)

    for h in houses:
        for p in f.occupants(h):
            if p in _GOOD_PLANET and not f.is_weak(p):
                add(good, ("{n} is in the {h} house. {t}, {m}.", "{h} ঘরে {n} আছে। {t} {m}।", "{h} भाव में {n} हैं। {t} {m}।"), n=PLANET_NAMES[p], h=_ord(h), m=_GOOD_PLANET[p])
        for p in MALEFICS:
            if f.houses.get(p) == h and not f.is_strong(p):
                add(care, ("{n} is in the {h} house. {t}, {m}.", "{h} ঘরে {n} আছে। {t} {m}।", "{h} भाव में {n} हैं। {t} {m}।"), n=PLANET_NAMES[p], h=_ord(h), m=_CARE_PLANET[p])

    for p in dict.fromkeys([f.lord(h) for h in houses] + list(_TOPIC_HELPERS[topic])):
        if f.is_strong(p):
            add(good, ("{n} is strong in your chart. {t}, you can lean on it.", "আপনার ছকে {n} বলবান। {t} এর ওপর ভরসা রাখা যায়।", "आपकी कुंडली में {n} बलवान हैं। {t} इस पर भरोसा किया जा सकता है।"), n=PLANET_NAMES[p])
        elif f.is_weak(p):
            add(care, ("{n} is weak in your chart. {t}, give extra effort and do not hurry.", "আপনার ছকে {n} দুর্বল। {t} বেশি চেষ্টা করুন, তাড়া করবেন না।", "आपकी कुंडली में {n} कमज़ोर हैं। {t} अधिक प्रयास करें, जल्दी न करें।"), n=PLANET_NAMES[p])
        elif f.is_combust(p):
            add(care, ("{n} is very close to the Sun and loses some strength. {t}, take a second opinion.", "{n} সূর্যের খুব কাছে থাকায় কিছুটা দুর্বল। {t} আরেকজনের মত নিন।", "{n} सूर्य के बहुत निकट होने से कुछ कमज़ोर हैं। {t} दूसरी राय भी लें।"), n=PLANET_NAMES[p])

    if f.points:
        best = max(houses, key=lambda h: f.points[h - 1])
        low = min(houses, key=lambda h: f.points[h - 1])
        if f.points[best - 1] >= 28:
            v = str(f.points[best - 1])
            add(good, ("The {h} house has {v} points, which is good. {t}, steady effort pays.", "{h} ঘরে {v} বিন্দু আছে, এটা ভালো। {t} নিয়মিত চেষ্টায় ফল মেলে।", "{h} भाव में {v} बिंदु हैं, यह अच्छा है। {t} नियमित प्रयास का फल मिलता है।"), h=_ord(best), v=(v, v.translate(_DIGITS_BN), v))
        if f.points[low - 1] < 28 or not care:
            v = str(f.points[low - 1])
            enough = f.points[low - 1] >= 28
            add(
                care,
                ("The {h} house has {v} points, enough for steady results. {t}, do not grow careless.", "{h} ঘরে {v} বিন্দু আছে, স্থির ফলের জন্য যথেষ্ট। {t} তবু অসাবধান হবেন না।", "{h} भाव में {v} बिंदु हैं, स्थिर फल के लिए पर्याप्त। {t} फिर भी लापरवाह न हों।")
                if enough
                else ("The {h} house has only {v} points. {t}, plan in small steps.", "{h} ঘরে মাত্র {v} বিন্দু আছে। {t} ছোট ছোট ধাপে এগোন।", "{h} भाव में केवल {v} बिंदु हैं। {t} छोटे-छोटे कदमों में आगे बढ़ें।"),
                h=_ord(low), v=(v, v.translate(_DIGITS_BN), v),
            )
    return good, care


def pick_lang(lang: str) -> Callable[[Tri], str]:
    i = 1 if lang == "bn" else 2 if lang == "hi" else 0
    return lambda t: t[i]
