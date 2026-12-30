"""The 90-point mole map and the body moles from the client's Moles course.

Rules are the client's; every sentence is written fresh. Harsh lines in the
source (betrayal, illness, accidents, childlessness) are kept only as gentle
advice: a mole is a hint in this tradition, never a verdict.

Each point: `f` (for a woman), `m` (for a man) or `b` (both), and optional
colour / raised variants such as `m.light` or `b.black`.
"""

from __future__ import annotations

# number -> {who[.variant]: (en, bn, hi)}
POINTS: dict[str, dict[str, tuple[str, str, str]]] = {
    "1": {
        "f": ("Self-respect and changeable moods; romance matters a lot to you.", "আত্মসম্মান প্রবল, মেজাজ বদলায়; প্রেম আপনার কাছে গুরুত্বপূর্ণ।", "आत्मसम्मान प्रबल, मन बदलता रहता है; प्रेम आपके लिए महत्वपूर्ण है।"),
        "m": ("Strong interest in romance; go slowly and choose with care.", "প্রেমে গভীর আগ্রহ; ধীরে এগোন, ভেবে সঙ্গী বাছুন।", "प्रेम में गहरी रुचि; धीरे चलें और सोचकर साथी चुनें।"),
        "m.light": ("A faint mark here is read as being much loved.", "হালকা তিল মানে অনেক ভালোবাসা পাওয়া।", "हल्का तिल यानी बहुत प्यार मिलना।"),
    },
    "2": {
        "b": ("Decisions can be hasty; take advice before the big ones.", "সিদ্ধান্তে তাড়াহুড়ো হতে পারে; বড় সিদ্ধান্তের আগে পরামর্শ নিন।", "फ़ैसलों में जल्दबाज़ी हो सकती है; बड़े फ़ैसले से पहले सलाह लें।"),
        "m.light": ("Even so, people are fond of you.", "তবু মানুষ আপনাকে ভালোবাসে।", "फिर भी लोग आपको चाहते हैं।"),
        "m.red": ("Watch your temper.", "রাগ সামলে চলুন।", "गुस्से पर काबू रखें।"),
    },
    "3": {
        "f": ("Pride is strong and low moods can run deep; talk to people you trust.", "অহং প্রবল, মন খারাপ গভীর হতে পারে; কাছের মানুষের সঙ্গে কথা বলুন।", "स्वाभिमान प्रबल है, उदासी गहरी हो सकती है; अपनों से बात करें।"),
        "m": ("Happiness and plenty.", "সুখ ও সমৃদ্ধি।", "सुख और समृद्धि।"),
        "m.red": ("Good energy and stamina.", "ভালো প্রাণশক্তি।", "अच्छी ऊर्जा और दमखम।"),
        "m.black": ("Look after your mood in hard times.", "কঠিন সময়ে মনের যত্ন নিন।", "कठिन समय में मन का ध्यान रखें।"),
        "m.light": ("Sound judgement and intelligence.", "সঠিক বিচারবুদ্ধি ও মেধা।", "सही निर्णय और बुद्धिमत्ता।"),
    },
    "4": {
        "f": ("Openness with others is your lesson; say things plainly.", "অন্যদের সঙ্গে খোলাখুলি হওয়াই আপনার শিক্ষা; সোজা কথা বলুন।", "दूसरों से खुलकर रहना आपका पाठ है; बात साफ़ कहें।"),
        "m": ("Sensitive, with a gift for public speaking.", "সংবেদনশীল, আর বক্তৃতায় দক্ষ।", "संवेदनशील, और बोलने की कला में निपुण।"),
    },
    "5": {
        "f": ("Confidence needs building; stand by your own opinion.", "আত্মবিশ্বাস গড়তে হবে; নিজের মতে স্থির থাকুন।", "आत्मविश्वास बढ़ाना है; अपनी राय पर टिकें।"),
        "m": ("Take regular care of your health.", "স্বাস্থ্যের নিয়মিত যত্ন নিন।", "सेहत का नियमित ध्यान रखें।"),
        "m.light": ("A faint mark makes this concern small.", "হালকা তিলে এই চিন্তা কম।", "हल्के तिल में यह चिंता कम है।"),
    },
    "6": {"b": ("Family matters may need extra patience and care.", "পারিবারিক বিষয়ে বাড়তি ধৈর্য ও যত্ন লাগতে পারে।", "पारिवारिक मामलों में अधिक धैर्य और देखभाल चाहिए।")},
    "7": {
        "f": ("Quick temper; a pause before answering helps.", "রাগ দ্রুত ওঠে; উত্তর দেওয়ার আগে একটু থামুন।", "गुस्सा जल्दी आता है; जवाब से पहले रुकें।"),
        "f.black": ("Be more careful with small things.", "ছোট বিষয়ে আরও যত্নশীল হোন।", "छोटी बातों में और सावधान रहें।"),
        "m": ("Skilled with words; may change profession more than once.", "কথায় দক্ষ; একাধিকবার পেশা বদলাতে পারেন।", "शब्दों में निपुण; एक से अधिक बार पेशा बदल सकते हैं।"),
    },
    "8": {
        "f": ("Money comes, possibly by inheritance.", "অর্থ আসে, উত্তরাধিকার সূত্রেও হতে পারে।", "धन आता है, विरासत से भी संभव है।"),
        "m": ("Financial success.", "আর্থিক সাফল্য।", "आर्थिक सफलता।"),
        "m.light": ("Give your partner room to decide too.", "সঙ্গীকেও সিদ্ধান্ত নেওয়ার জায়গা দিন।", "साथी को भी फ़ैसले की जगह दें।"),
    },
    "9": {
        "f": ("Wealth, a good marriage and success around you.", "সম্পদ, ভালো বিবাহ ও চারদিকে সাফল্য।", "धन, अच्छा विवाह और चारों ओर सफलता।"),
        "m": ("Long life and fruitful business ties.", "দীর্ঘ জীবন ও ফলদায়ক ব্যবসায়িক সম্পর্ক।", "लंबी आयु और लाभकारी व्यापारिक संबंध।"),
    },
    "10": {
        "f": ("A good, well-settled husband and a comfortable parental home.", "ভালো, প্রতিষ্ঠিত স্বামী ও সচ্ছল পিতৃগৃহ।", "अच्छा, स्थापित पति और संपन्न मायका।"),
        "m": ("An active, outdoor life.", "কর্মচঞ্চল, বাইরের জীবন।", "सक्रिय, बाहर का जीवन।"),
        "m.light": ("Success in work with animals, especially horses.", "প্রাণী, বিশেষত ঘোড়া-সংক্রান্ত কাজে সাফল্য।", "पशुओं, ख़ासकर घोड़ों से जुड़े काम में सफलता।"),
        "m.red": ("Success in the forces or uniformed work.", "সেনা বা ইউনিফর্মের কাজে সাফল্য।", "सेना या वर्दी वाले काम में सफलता।"),
        "m.black": ("Avoid needless risks.", "অকারণ ঝুঁকি এড়িয়ে চলুন।", "बेवजह जोखिम से बचें।"),
    },
    "11": {
        "f": ("A caring wife.", "যত্নশীল স্ত্রী।", "ख़याल रखने वाली पत्नी।"),
        "f.light": ("Success in whatever you take up.", "যা ধরেন তাতেই সাফল্য।", "जो हाथ में लें उसमें सफलता।"),
        "f.black": ("Weigh your words; they can cause trouble.", "মেপে কথা বলুন; কথায় সমস্যা হতে পারে।", "तौलकर बोलें; बातों से परेशानी हो सकती है।"),
        "m": ("Success.", "সাফল্য।", "सफलता।"),
    },
    "12": {
        "b": ("Success, but choose whom you confide in.", "সাফল্য আছে, তবে কাকে বিশ্বাস করছেন দেখে নিন।", "सफलता है, पर भरोसा सोचकर करें।"),
        "f.black": ("A modest nature.", "বিনয়ী স্বভাব।", "विनम्र स्वभाव।"),
        "m": ("A prosperous, happy marriage.", "সচ্ছল ও সুখী বিবাহ।", "संपन्न और सुखी विवाह।"),
        "m.light": ("Loyal friends.", "বিশ্বস্ত বন্ধু।", "वफ़ादार मित्र।"),
    },
    "13": {
        "f": ("Wit, long life and success.", "বুদ্ধিদীপ্ত রসবোধ, দীর্ঘ জীবন ও সাফল্য।", "हाज़िरजवाबी, लंबी आयु और सफलता।"),
        "m": ("Hard-working and self-made.", "পরিশ্রমী, নিজের চেষ্টায় প্রতিষ্ঠিত।", "मेहनती, अपने दम पर सफल।"),
    },
    "14": {
        "f": ("Marriage into comfort.", "সচ্ছল ঘরে বিবাহ।", "संपन्न घर में विवाह।"),
        "f.light": ("The partner may come from abroad.", "সঙ্গী বিদেশের হতে পারেন।", "साथी विदेश से हो सकता है।"),
        "f.black": ("The partner may travel often.", "সঙ্গীকে প্রায়ই ভ্রমণে থাকতে হতে পারে।", "साथी को अक्सर यात्रा करनी पड़ सकती है।"),
        "f.raised": ("You travel together.", "দুজনে একসঙ্গে ভ্রমণ করেন।", "दोनों साथ यात्रा करते हैं।"),
        "m": ("Long journeys and business success.", "দূরযাত্রা ও ব্যবসায় সাফল্য।", "लंबी यात्राएँ और व्यापार में सफलता।"),
        "m.black": ("Give trust and time to your marriage.", "দাম্পত্যে বিশ্বাস ও সময় দিন।", "विवाह को भरोसा और समय दें।"),
    },
    "15": {"b": ("A neutral point: no special result.", "নিরপেক্ষ স্থান: বিশেষ ফল নেই।", "तटस्थ स्थान: कोई विशेष फल नहीं।")},
    "19": {"b": ("Wealth received through someone, and it stays.", "কারও মাধ্যমে সম্পদ লাভ, এবং তা স্থায়ী হয়।", "किसी के माध्यम से धन लाभ, जो टिकता है।")},
    "20": {
        "b": ("High intelligence that takes you ahead, and many good friends.", "প্রখর বুদ্ধি আপনাকে এগিয়ে দেয়; অনেক ভালো বন্ধু।", "तेज़ बुद्धि आपको आगे ले जाती है; अनेक अच्छे मित्र।"),
        "b.raised": ("Lasting wealth and happiness.", "স্থায়ী সম্পদ ও সুখ।", "स्थायी धन और सुख।"),
        "b.black": ("Guard your savings.", "সঞ্চয় আগলে রাখুন।", "अपनी बचत सँभालें।"),
    },
    "21": {
        "b": ("A successful, prosperous marriage.", "সফল ও সচ্ছল বিবাহ।", "सफल और संपन्न विवाह।"),
        "b.black": ("Good phases may change, so plan ahead.", "ভালো সময় বদলাতে পারে, তাই আগে থেকে পরিকল্পনা রাখুন।", "अच्छा समय बदल सकता है, पहले से योजना रखें।"),
    },
    "22": {
        "f": ("Love of comfort and beautiful things.", "আরাম ও সুন্দর জিনিসের প্রতি টান।", "आराम और सुंदर चीज़ों से लगाव।"),
        "m": ("An honoured position and respect.", "সম্মানিত পদ ও শ্রদ্ধা।", "सम्मानित पद और आदर।"),
        "m.red": ("An unexpected inheritance is possible.", "অপ্রত্যাশিত উত্তরাধিকার সম্ভব।", "अचानक विरासत संभव।"),
        "m.raised": ("Great intelligence.", "প্রখর বুদ্ধি।", "तेज़ बुद्धि।"),
    },
    "23": {
        "f": ("A happy marriage.", "সুখী বিবাহ।", "सुखी विवाह।"),
        "f.black": ("Lasting happiness may come after a fresh start.", "নতুন করে শুরু করার পর স্থায়ী সুখ আসতে পারে।", "नई शुरुआत के बाद स्थायी सुख आ सकता है।"),
        "m": ("Success, popularity, and wealth from business with long travel.", "সাফল্য, জনপ্রিয়তা, দূরযাত্রার ব্যবসায় ধনলাভ।", "सफलता, लोकप्रियता और यात्रा वाले व्यापार से धन।"),
    },
    "24": {
        "f": ("You may settle in another country.", "অন্য দেশে বসবাস হতে পারে।", "दूसरे देश में बसना संभव।"),
        "m": ("Small, irritating troubles; keep papers in order.", "ছোটখাটো ঝামেলা; কাগজপত্র গুছিয়ে রাখুন।", "छोटी-मोटी उलझनें; काग़ज़ सँभालकर रखें।"),
    },
    "25": {
        "f": ("Bold and impulsive; listen before you act.", "সাহসী ও আবেগপ্রবণ; কাজের আগে শুনুন।", "निडर और आवेगी; करने से पहले सुनें।"),
        "m": ("Generous spending; keep a budget.", "খোলা হাতে খরচ; বাজেট রাখুন।", "खुले हाथ से ख़र्च; बजट रखें।"),
    },
    "26": {
        "f": ("Strong temper when provoked.", "উত্তেজিত হলে রাগ প্রবল।", "उकसाने पर तेज़ गुस्सा।"),
        "m": ("Doubt about direction at times; set one clear goal.", "কখনও দিশা নিয়ে সংশয়; একটি স্পষ্ট লক্ষ্য ঠিক করুন।", "कभी दिशा को लेकर दुविधा; एक साफ़ लक्ष्य तय करें।"),
        "m.red": ("Relationships need extra patience.", "সম্পর্কে বাড়তি ধৈর্য দরকার।", "रिश्तों में अधिक धैर्य चाहिए।"),
    },
    "27": {"b": ("Plenty comes, through steady work.", "সমৃদ্ধি আসে, নিয়মিত পরিশ্রমে।", "समृद्धि आती है, लगातार मेहनत से।")},
    "28": {
        "f": ("Carefree in speech; a little tact goes far.", "কথায় বেপরোয়া; একটু কৌশলী হলে লাভ।", "बोलने में बेफ़िक्र; थोड़ी समझदारी लाभ देगी।"),
        "m": ("Some troubles on the way; choose company well.", "পথে কিছু ঝামেলা; সঙ্গ বেছে নিন।", "राह में कुछ परेशानियाँ; संगति चुनकर रखें।"),
        "m.light": ("Trouble may come through friends.", "বন্ধুদের কারণে সমস্যা আসতে পারে।", "मित्रों के कारण परेशानी आ सकती है।"),
        "m.black": ("Keep clear boundaries in romance.", "প্রেমে স্পষ্ট সীমা রাখুন।", "प्रेम में स्पष्ट सीमाएँ रखें।"),
    },
    "29": {
        "f": ("Relationships ask for patience.", "সম্পর্কে ধৈর্য লাগে।", "रिश्ते धैर्य माँगते हैं।"),
        "m": ("Be careful with contracts and legal papers.", "চুক্তি ও আইনি কাগজে সাবধান থাকুন।", "अनुबंध और क़ानूनी काग़ज़ों में सावधान रहें।"),
    },
    "30": {
        "f": ("Much travel after marriage.", "বিয়ের পরে অনেক ভ্রমণ।", "विवाह के बाद बहुत यात्राएँ।"),
        "m": ("Financial success; give time to health and marriage.", "আর্থিক সাফল্য; স্বাস্থ্য ও দাম্পত্যে সময় দিন।", "आर्थिक सफलता; सेहत और विवाह को समय दें।"),
    },
    "31": {
        "f": ("Effort and patience before results.", "ফলের আগে পরিশ্রম ও ধৈর্য।", "फल से पहले मेहनत और धैर्य।"),
        "m": ("Life asks for better planning; learn from each step.", "জীবনে ভালো পরিকল্পনা দরকার; প্রতি ধাপে শিখুন।", "जीवन बेहतर योजना माँगता है; हर क़दम से सीखें।"),
    },
    "32": {
        "f": ("Spends freely.", "খোলা হাতে খরচ করেন।", "खुलकर ख़र्च करती हैं।"),
        "m": ("Watch spending and habits.", "খরচ ও অভ্যাসে নজর রাখুন।", "ख़र्च और आदतों पर नज़र रखें।"),
    },
    "33": {"b": ("Arguments and disputes are possible; settle matters early.", "তর্ক-বিবাদ হতে পারে; শুরুতেই মিটিয়ে নিন।", "वाद-विवाद संभव; शुरुआत में ही सुलझाएँ।")},
    "34": {
        "f": ("Take time before trusting in love.", "প্রেমে বিশ্বাসের আগে সময় নিন।", "प्रेम में भरोसे से पहले समय लें।"),
        "m": ("Work on ties with colleagues.", "সহকর্মীদের সঙ্গে সম্পর্ক ভালো রাখুন।", "सहकर्मियों से संबंध सुधारें।"),
    },
    "35": {"b": ("Take regular care of your health.", "স্বাস্থ্যের নিয়মিত যত্ন নিন।", "सेहत का नियमित ध्यान रखें।")},
    "36": {"b": ("You prefer your own company to a crowd.", "ভিড়ের চেয়ে নিজের সঙ্গই পছন্দ।", "भीड़ से अधिक अपना साथ पसंद है।")},
    "37": {
        "f": ("Some people may envy you; keep plans private.", "কেউ কেউ ঈর্ষা করতে পারে; পরিকল্পনা গোপন রাখুন।", "कुछ लोग ईर्ष्या कर सकते हैं; योजनाएँ निजी रखें।"),
        "m": ("Be clear with relatives about money and plans.", "টাকা ও পরিকল্পনা নিয়ে আত্মীয়দের সঙ্গে স্পষ্ট থাকুন।", "धन और योजनाओं पर रिश्तेदारों से स्पष्ट रहें।"),
        "m.black": ("Take care near the sea.", "সমুদ্রের কাছে সাবধান থাকুন।", "समुद्र के पास सावधान रहें।"),
    },
    "38": {"b": ("Take regular care of your health.", "স্বাস্থ্যের নিয়মিত যত্ন নিন।", "सेहत का नियमित ध्यान रखें।")},
    "39": {
        "f": ("Caring, full of ideas, a good family life and travel after marriage; mind your health in later years.", "যত্নশীল, ভাবনায় ভরপুর, ভালো পরিবার, বিয়ের পরে ভ্রমণ; বয়সকালে স্বাস্থ্যের যত্ন নিন।", "ख़याल रखने वाली, विचारों से भरपूर, अच्छा परिवार, विवाह के बाद यात्रा; बड़ी उम्र में सेहत का ध्यान रखें।"),
        "m": ("Take regular care of your health.", "স্বাস্থ্যের নিয়মিত যত্ন নিন।", "सेहत का नियमित ध्यान रखें।"),
    },
    "43": {
        "f": ("Long life and a happy marriage.", "দীর্ঘ জীবন ও সুখী বিবাহ।", "लंबी आयु और सुखी विवाह।"),
        "m": ("Tends to keep apart and get irritated; reach out more.", "দূরে থাকেন ও বিরক্ত হন; মানুষের সঙ্গে মিশুন।", "अलग रहते और चिढ़ते हैं; लोगों से जुड़ें।"),
    },
    "44": {"b": ("Take extra care near water and at heights.", "জল ও উঁচু জায়গায় বাড়তি সাবধান থাকুন।", "पानी और ऊँचाई पर अधिक सावधान रहें।")},
    "46": {
        "f": ("A comfortable life.", "আরামের জীবন।", "आरामदायक जीवन।"),
        "m": ("Wealth; look after digestion.", "সম্পদ; হজমের যত্ন নিন।", "धन; पाचन का ध्यान रखें।"),
    },
    "47": {
        "f": ("Loved by well-placed people; learn to trust others.", "প্রতিষ্ঠিত মানুষের ভালোবাসা পান; অন্যকে বিশ্বাস করতে শিখুন।", "संपन्न लोगों का स्नेह; दूसरों पर भरोसा करना सीखें।"),
        "m": ("A more hopeful outlook will open doors.", "আশাবাদী মন দরজা খুলে দেবে।", "आशावादी सोच रास्ते खोलेगी।"),
    },
    "48": {
        "f": ("Straightforward, with long life and a happy marriage.", "স্পষ্টবাদী, দীর্ঘ জীবন ও সুখী বিবাহ।", "स्पष्टवादी, लंबी आयु और सुखी विवाह।"),
        "m": ("Forceful; soften your tone.", "জোরালো স্বভাব; সুর নরম রাখুন।", "तेज़ स्वभाव; लहजा नरम रखें।"),
    },
    "49": {
        "f": ("Stubborn yet loving; children need your patience.", "জেদি অথচ স্নেহময়ী; সন্তানদের জন্য ধৈর্য লাগবে।", "ज़िद्दी पर स्नेही; बच्चों के लिए धैर्य चाहिए।"),
        "m": ("Success; stubborn, yet caring.", "সাফল্য; জেদি হলেও যত্নশীল।", "सफलता; ज़िद्दी पर ख़याल रखने वाले।"),
    },
    "50": {
        "f": ("Playful and free with money.", "হাসিখুশি, খরচে খোলা হাত।", "चंचल और ख़र्च में खुली।"),
        "m": ("Long journeys abroad.", "বিদেশে দীর্ঘ যাত্রা।", "विदेश की लंबी यात्राएँ।"),
        "m.light": ("Gain from foreign lands.", "বিদেশ থেকে লাভ।", "विदेश से लाभ।"),
    },
    "51": {
        "f": ("Affection in marriage needs steady effort.", "দাম্পত্যে ভালোবাসা ধরে রাখতে যত্ন লাগে।", "विवाह में स्नेह बनाए रखने को प्रयास चाहिए।"),
        "m": ("Go carefully in dealings of the heart.", "হৃদয়ের ব্যাপারে সাবধানে চলুন।", "दिल के मामलों में सावधानी रखें।"),
    },
    "52": {
        "f": ("Relationships have ups and downs.", "সম্পর্কে ওঠানামা থাকে।", "रिश्तों में उतार-चढ़ाव।"),
        "m": ("Many journeys; mind your health on the road.", "অনেক ভ্রমণ; পথে স্বাস্থ্যের খেয়াল রাখুন।", "बहुत यात्राएँ; सफ़र में सेहत का ध्यान रखें।"),
    },
    "53": {"b": ("Linked to money. On the right side of the nose it is favourable; on the left it asks for care and patience.", "অর্থের সঙ্গে যুক্ত। নাকের ডান পাশে শুভ; বাঁ পাশে সাবধানতা ও ধৈর্য দরকার।", "धन से जुड़ा। नाक के दाईं ओर शुभ; बाईं ओर सावधानी और धैर्य चाहिए।")},
    "54": {
        "f": ("Some worries to work through.", "কিছু দুশ্চিন্তা কাটিয়ে উঠতে হবে।", "कुछ चिंताएँ पार करनी होंगी।"),
        "m": ("Keep peace at home and with relatives.", "ঘরে ও আত্মীয়দের সঙ্গে শান্তি রাখুন।", "घर और रिश्तेदारों से शांति रखें।"),
        "m.light": ("Avoid borrowing in relationships.", "সম্পর্কে ধারদেনা এড়ান।", "रिश्तों में उधारी से बचें।"),
    },
    "55": {"b": ("Love of comfort and luxury.", "আরাম ও বিলাসের প্রতি টান।", "आराम और विलास से लगाव।")},
    "56": {
        "f": ("Very emotional.", "খুব আবেগপ্রবণ।", "बहुत भावुक।"),
        "m": ("Feels strongly about things.", "সব বিষয়ে গভীর অনুভূতি।", "हर बात गहराई से महसूस करते हैं।"),
        "m.light": ("Intelligent and passionate.", "বুদ্ধিমান ও আবেগী।", "बुद्धिमान और जोशीले।"),
        "m.red": ("Soften a harsh edge.", "রূঢ়তা কমান।", "कठोरता कम करें।"),
    },
    "57": {
        "f": ("Some struggle and obstacles to overcome.", "কিছু সংগ্রাম ও বাধা পেরোতে হয়।", "कुछ संघर्ष और बाधाएँ पार करनी होती हैं।"),
        "m": ("Think of the consequences before acting.", "কাজের আগে ফল ভাবুন।", "करने से पहले परिणाम सोचें।"),
    },
    "58": {
        "f": ("Choose relationships slowly.", "সম্পর্ক ধীরে বাছুন।", "रिश्ते धीरे-धीरे चुनें।"),
        "m": ("Avoid risks and look after your health.", "ঝুঁকি এড়ান, স্বাস্থ্যের যত্ন নিন।", "जोखिम से बचें, सेहत का ध्यान रखें।"),
    },
    "59": {
        "b": ("An eventful life with surprises; keep a safety margin.", "ঘটনাবহুল জীবন, চমক আসে; নিরাপত্তার ব্যবস্থা রাখুন।", "घटनाओं भरा जीवन; सुरक्षा का इंतज़ाम रखें।"),
        "m.raised": ("Keep your promises to be trusted.", "বিশ্বাস পেতে কথা রাখুন।", "भरोसे के लिए वादे निभाएँ।"),
    },
    "60": {
        "f": ("Some hard phases; ask for support.", "কিছু কঠিন সময়; সাহায্য চান।", "कुछ कठिन दौर; सहारा लें।"),
        "m": ("Strong temper to be managed.", "রাগ সামলানো দরকার।", "गुस्से को सँभालना ज़रूरी।"),
        "m.raised": ("Avoid risky situations.", "ঝুঁকির পরিস্থিতি এড়ান।", "जोखिम भरी स्थितियों से बचें।"),
    },
    "61": {
        "b": ("Marriage needs time, talk and understanding.", "দাম্পত্যে সময়, কথা ও বোঝাপড়া দরকার।", "विवाह को समय, संवाद और समझ चाहिए।"),
        "m.light": ("Plenty comes through hard work.", "পরিশ্রমে সমৃদ্ধি আসে।", "मेहनत से समृद्धि आती है।"),
        "m.red": ("Protect your good name.", "সুনাম রক্ষা করুন।", "अपनी साख बचाएँ।"),
    },
    "62": {
        "f": ("Faithful in love.", "প্রেমে বিশ্বস্ত।", "प्रेम में वफ़ादार।"),
        "m": ("An adventurous life; sociable and keen to learn.", "রোমাঞ্চকর জীবন; মিশুক ও জ্ঞানপিপাসু।", "रोमांचक जीवन; मिलनसार और ज्ञान के इच्छुक।"),
    },
    "63": {"b": ("Give relationships time to settle.", "সম্পর্ককে থিতু হওয়ার সময় দিন।", "रिश्तों को स्थिर होने का समय दें।")},
    "64": {
        "f": ("An old hurt may make trust slow; let it heal.", "পুরোনো আঘাতে বিশ্বাস আসতে দেরি; সময় দিন।", "पुरानी चोट से भरोसा धीरे आता है; समय दें।"),
        "m": ("Avoid needless arguments with your partner.", "সঙ্গীর সঙ্গে অকারণ তর্ক এড়ান।", "साथी से बेवजह बहस टालें।"),
    },
    "65": {
        "f": ("Easily drawn in love; choose with a clear head.", "প্রেমে সহজে আকৃষ্ট; মাথা ঠান্ডা রেখে বাছুন।", "प्रेम में जल्दी खिंचती हैं; ठंडे दिमाग़ से चुनें।"),
        "m": ("Honesty will serve you best.", "সততাই আপনার শ্রেষ্ঠ পথ।", "ईमानदारी ही सबसे अच्छा रास्ता है।"),
        "m.black": ("Drop habits that harm your health.", "স্বাস্থ্যের ক্ষতি করে এমন অভ্যাস ছাড়ুন।", "सेहत बिगाड़ने वाली आदतें छोड़ें।"),
    },
    "66": {
        "f": ("Some obstacles on the way.", "পথে কিছু বাধা।", "राह में कुछ बाधाएँ।"),
        "f.black": ("Look after your well-being.", "নিজের সুস্থতার খেয়াল রাখুন।", "अपने स्वास्थ्य का ध्यान रखें।"),
        "m": ("Take care with sport, tools and driving.", "খেলা, যন্ত্র ও গাড়ি চালানোয় সাবধান থাকুন।", "खेल, औज़ार और वाहन में सावधानी रखें।"),
    },
    "67": {"b": ("Small arguments, yet a happy marriage and good business.", "ছোটখাটো তর্ক, তবু সুখী বিবাহ ও ভালো ব্যবসা।", "छोटी-मोटी बहस, फिर भी सुखी विवाह और अच्छा व्यापार।")},
    "68": {
        "f": ("Manages family money well after marriage.", "বিয়ের পরে সংসারের টাকা ভালো সামলান।", "विवाह के बाद घर का धन अच्छे से सँभालती हैं।"),
        "f.raised": ("Wealth grows after marriage.", "বিয়ের পরে সম্পদ বাড়ে।", "विवाह के बाद धन बढ़ता है।"),
        "m": ("Success in any effort, money included.", "যেকোনো চেষ্টায় সাফল্য, অর্থেও।", "हर प्रयास में सफलता, धन में भी।"),
    },
    "69": {
        "f": ("Creativity that brings success, long life and a happy marriage.", "সৃজনশীলতায় সাফল্য, দীর্ঘ জীবন ও সুখী বিবাহ।", "रचनात्मकता से सफलता, लंबी आयु और सुखी विवाह।"),
        "m": ("No special result for a man.", "পুরুষের জন্য বিশেষ ফল নেই।", "पुरुष के लिए कोई विशेष फल नहीं।"),
    },
    "70": {
        "f": ("Proud, yet loved by people.", "গর্বিত, তবু সবার প্রিয়।", "स्वाभिमानी, फिर भी सबकी प्रिय।"),
        "f.black": ("An easy life.", "সহজ জীবন।", "सहज जीवन।"),
        "m": ("A happy marriage; mind your health.", "সুখী বিবাহ; স্বাস্থ্যের যত্ন নিন।", "सुखी विवाह; सेहत का ध्यान रखें।"),
    },
    "71": {"b": ("You recover well from setbacks; still, take care of yourself.", "ধাক্কা কাটিয়ে ওঠেন; তবু নিজের যত্ন নিন।", "झटकों से उबर जाते हैं; फिर भी अपना ध्यान रखें।")},
    "72": {
        "f": ("The right choice in marriage, and long life.", "বিবাহে সঠিক নির্বাচন, দীর্ঘ জীবন।", "विवाह में सही चुनाव और लंबी आयु।"),
        "m": ("Wealth after marriage.", "বিয়ের পরে সম্পদ।", "विवाह के बाद धन।"),
    },
    "73": {
        "f": ("Worries easily; calm routines help.", "সহজে চিন্তা করেন; শান্ত অভ্যাস সাহায্য করে।", "जल्दी चिंता करती हैं; शांत दिनचर्या मदद करेगी।"),
        "m": ("Proud and hot-tempered; practise restraint.", "গর্বিত ও রাগী; সংযম অভ্যাস করুন।", "स्वाभिमानी और गुस्सैल; संयम रखें।"),
    },
    "74": {
        "f": ("Social success, a happy marriage and long life.", "সামাজিক সাফল্য, সুখী বিবাহ ও দীর্ঘ জীবন।", "सामाजिक सफलता, सुखी विवाह और लंबी आयु।"),
        "m": ("Wealth earned by your own wits.", "নিজের বুদ্ধিতে সম্পদ অর্জন।", "अपनी बुद्धि से धन अर्जन।"),
    },
    "75": {
        "f": ("Gains through gifts and well-wishers.", "উপহার ও শুভাকাঙ্ক্ষীর মাধ্যমে লাভ।", "उपहार और शुभचिंतकों से लाभ।"),
        "f.raised": ("The gains are larger.", "লাভ আরও বেশি।", "लाभ और अधिक।"),
        "f.black": ("Some obstacles before the gains.", "লাভের আগে কিছু বাধা।", "लाभ से पहले कुछ बाधाएँ।"),
        "m": ("No special result for a man.", "পুরুষের জন্য বিশেষ ফল নেই।", "पुरुष के लिए कोई विशेष फल नहीं।"),
    },
    "76": {"b": ("Something valuable comes unexpectedly.", "অপ্রত্যাশিতভাবে মূল্যবান কিছু আসে।", "अचानक कुछ मूल्यवान मिलता है।")},
    "77": {
        "f": ("A well-off husband.", "সচ্ছল স্বামী।", "संपन्न पति।"),
        "m": ("Great wealth.", "প্রচুর সম্পদ।", "बहुत धन।"),
        "m.light": ("A happy marriage too.", "সুখী বিবাহও।", "सुखी विवाह भी।"),
    },
    "78": {"b": ("Marriage into comfort.", "সচ্ছল ঘরে বিবাহ।", "संपन्न घर में विवाह।")},
    "79": {"b": ("Act so that your good name stays safe.", "এমনভাবে চলুন যাতে সুনাম অটুট থাকে।", "ऐसे चलें कि साख बनी रहे।")},
    "80": {"b": ("A good name, recognition and fame.", "সুনাম, স্বীকৃতি ও খ্যাতি।", "अच्छा नाम, पहचान और प्रसिद्धि।")},
    "81": {
        "f": ("Avoid small arguments with friends and family.", "বন্ধু ও পরিবারের সঙ্গে ছোট তর্ক এড়ান।", "मित्रों और परिवार से छोटी बहस टालें।"),
        "m": ("Take care around water.", "জলের কাছে সাবধান থাকুন।", "पानी के पास सावधान रहें।"),
    },
    "82": {"b": ("Keep property papers safe and act with dignity.", "সম্পত্তির কাগজ গুছিয়ে রাখুন, মর্যাদা রেখে চলুন।", "संपत्ति के काग़ज़ सुरक्षित रखें, गरिमा से चलें।")},
    "83": {
        "f": ("A comfortable life.", "আরামের জীবন।", "आरामदायक जीवन।"),
        "m": ("Plenty by hard work and intelligence, and long life.", "পরিশ্রম ও বুদ্ধিতে সমৃদ্ধি, দীর্ঘ জীবন।", "मेहनत और बुद्धि से समृद्धि, लंबी आयु।"),
    },
    "84": {
        "f": ("Modest and virtuous, with long life and prosperity.", "বিনয়ী ও গুণবতী, দীর্ঘ জীবন ও সমৃদ্ধি।", "विनम्र और गुणी, लंबी आयु और समृद्धि।"),
        "m": ("Intelligence that brings wealth.", "বুদ্ধি থেকে সম্পদ।", "बुद्धि से धन।"),
        "m.red": ("A wife from a well-off family.", "সচ্ছল পরিবারের স্ত্রী।", "संपन्न परिवार की पत्नी।"),
        "m.raised": ("An excellent occupation.", "উৎকৃষ্ট পেশা।", "उत्कृष्ट पेशा।"),
    },
    "85": {
        "f": ("Much loved, with wealth.", "অনেক ভালোবাসা ও সম্পদ।", "बहुत प्यार और धन।"),
        "f.black": ("Choose friends carefully.", "বন্ধু সাবধানে বাছুন।", "मित्र सोचकर चुनें।"),
        "f.light": ("A full family and long life.", "ভরা সংসার ও দীর্ঘ জীবন।", "भरा-पूरा परिवार और लंबी आयु।"),
        "m": ("A very loving wife.", "অত্যন্ত স্নেহময়ী স্ত্রী।", "बहुत स्नेही पत्नी।"),
    },
    "86": {
        "f": ("Much love and appreciation.", "অনেক ভালোবাসা ও কদর।", "बहुत प्यार और सराहना।"),
        "m": ("One love may not reach marriage; be honest early.", "কোনো এক প্রেম বিয়ে পর্যন্ত না-ও যেতে পারে; শুরুতেই স্পষ্ট থাকুন।", "कोई एक प्रेम विवाह तक न पहुँचे; शुरू से स्पष्ट रहें।"),
    },
    "87": {"b": ("Stubborn but loving; always on the move, always improving the home.", "জেদি কিন্তু স্নেহশীল; সবসময় ব্যস্ত, ঘর সাজাতে ভালোবাসেন।", "ज़िद्दी पर स्नेही; हमेशा सक्रिय, घर सँवारते रहते हैं।")},
    "88": {"b": ("Fame and fortune come young; save then for a calm later life.", "অল্প বয়সে খ্যাতি ও অর্থ আসে; শেষ বয়সের জন্য তখনই সঞ্চয় করুন।", "कम उम्र में नाम और धन; बुढ़ापे के लिए तभी बचाएँ।")},
    "90": {"b": ("Book-smart and street-smart, active into old age with family around; name, fame and money.", "পড়াশোনা ও বাস্তববুদ্ধি দুটোই প্রখর, বৃদ্ধ বয়সেও সক্রিয়, পরিবার পাশে; নাম, যশ ও অর্থ।", "किताबी और व्यावहारिक दोनों बुद्धि, बुढ़ापे तक सक्रिय, परिवार साथ; नाम, यश और धन।")},
    "X": {
        "f": ("Choose a life partner slowly and carefully.", "জীবনসঙ্গী ধীরে, ভেবে বাছুন।", "जीवनसाथी धीरे और सोचकर चुनें।"),
        "m": ("Keep your temper in check.", "রাগ নিয়ন্ত্রণে রাখুন।", "गुस्से पर काबू रखें।"),
    },
}
for _n in ("16", "17", "18", "40", "41", "42", "45"):
    POINTS[_n] = POINTS["15"]
POINTS["89"] = POINTS["88"]

# Points the course singles out for money.
MONEY_POINTS = ("8", "9", "19", "68", "90")

# Head, hidden and body moles. The person picks these; a photo never shows them.
# id -> (name, everyone-or-None, woman, man)
BODY: dict[str, dict[str, tuple[str, str, str]]] = {
    "head_right": {
        "name": ("Right side of the head", "মাথার ডান দিক", "सिर का दायाँ भाग"),
        "b": ("Standing and prosperity; success in public life or leading a group.", "প্রতিষ্ঠা ও সমৃদ্ধি; জনজীবনে বা সংগঠনের নেতৃত্বে সাফল্য।", "प्रतिष्ठा और समृद्धि; सार्वजनिक जीवन या नेतृत्व में सफलता।"),
    },
    "head_left": {
        "name": ("Left side of the head", "মাথার বাঁ দিক", "सिर का बायाँ भाग"),
        "b": ("Travel, books and a spiritual bent; plan money carefully.", "ভ্রমণ, বই ও আধ্যাত্মিকতার টান; টাকার পরিকল্পনা সাবধানে করুন।", "यात्रा, पुस्तकें और आध्यात्मिक झुकाव; धन की योजना सोचकर बनाएँ।"),
    },
    "head_back": {
        "name": ("Back of the head", "মাথার পেছন", "सिर का पिछला भाग"),
        "b": ("Earns well and is deeply attached to the partner; guard your reputation.", "ভালো আয়, সঙ্গীর প্রতি গভীর টান; সুনামের যত্ন নিন।", "अच्छी कमाई, साथी से गहरा लगाव; साख का ध्यान रखें।"),
    },
    "hairline_hidden": {
        "name": ("Hidden in the hairline", "চুলের ভেতরে লুকোনো", "बालों की रेखा में छिपा"),
        "b": ("Good luck; the deeper it is hidden and the glossier it is, the better.", "সৌভাগ্য; যত গভীরে লুকোনো ও চকচকে, তত ভালো।", "सौभाग्य; जितना छिपा और चमकीला, उतना अच्छा।"),
    },
    "tongue_edge": {
        "name": ("Edge of the tongue", "জিভের কিনারা", "जीभ का किनारा"),
        "b": ("Persuasive with words; studies may need extra effort.", "কথায় মানুষকে রাজি করাতে পারেন; পড়াশোনায় বাড়তি চেষ্টা লাগতে পারে।", "बातों से मना लेते हैं; पढ़ाई में अधिक मेहनत लग सकती है।"),
    },
    "tongue_centre": {
        "name": ("Centre of the tongue", "জিভের মাঝখান", "जीभ का बीच"),
        "b": ("Expressing yourself may be hard; practise speaking, and care for your health.", "মনের কথা বলা কঠিন লাগতে পারে; কথা বলার অভ্যাস ও স্বাস্থ্যের যত্ন রাখুন।", "मन की बात कहना कठिन लग सकता है; बोलने का अभ्यास और सेहत का ध्यान रखें।"),
    },
    "eye_right": {
        "name": ("Inside the right eye", "ডান চোখের ভেতরে", "दाईं आँख के अंदर"),
        "b": ("Fortune and wealth, helped by luck.", "সৌভাগ্য ও সম্পদ, ভাগ্যের সহায়তায়।", "सौभाग्य और धन, क़िस्मत के साथ।"),
    },
    "eye_left": {
        "name": ("Inside the left eye", "বাঁ চোখের ভেতরে", "बाईं आँख के अंदर"),
        "b": ("Proud, and looking for love.", "গর্বিত, ভালোবাসার খোঁজে।", "स्वाभिमानी, प्रेम की तलाश में।"),
    },
    "eye_outer": {
        "name": ("Outer corner of the eye", "চোখের বাইরের কোণ", "आँख का बाहरी कोना"),
        "b": ("Generous and peaceful; be careful while travelling.", "উদার ও শান্ত; পথে সাবধান থাকুন।", "उदार और शांत; यात्रा में सावधान रहें।"),
    },
    "eye_inner": {
        "name": ("Inner corner of the eye", "চোখের ভেতরের কোণ", "आँख का भीतरी कोना"),
        "b": ("Children are close to your heart; watch over their safety.", "সন্তান আপনার হৃদয়ের কাছে; তাদের নিরাপত্তায় নজর রাখুন।", "बच्चे दिल के क़रीब; उनकी सुरक्षा पर ध्यान दें।"),
    },
    "brow_hidden": {
        "name": ("Hidden in the eyebrow", "ভ্রুর ভেতরে লুকোনো", "भौंह में छिपा"),
        "b": ("Ambition, leadership, higher study, influential friends, and a talent that shows later.", "উচ্চাকাঙ্ক্ষা, নেতৃত্ব, উচ্চশিক্ষা, প্রভাবশালী বন্ধু, আর এক সুপ্ত প্রতিভা যা পরে ফোটে।", "महत्वाकांक्षा, नेतृत्व, उच्च शिक्षा, प्रभावशाली मित्र और एक छिपी प्रतिभा जो बाद में दिखती है।"),
    },
    "brow_right": {
        "name": ("Right eyebrow", "ডান ভ্রু", "दाईं भौंह"),
        "b": ("Wisdom and independence.", "প্রজ্ঞা ও স্বাধীনতা।", "समझदारी और स्वतंत्रता।"),
        "m": ("Early marriage, and good fortune after it.", "অল্প বয়সে বিবাহ, তারপর সৌভাগ্য।", "जल्दी विवाह, और उसके बाद भाग्योदय।"),
    },
    "brow_left": {
        "name": ("Left eyebrow", "বাঁ ভ্রু", "बाईं भौंह"),
        "b": ("Wise and independent; money and career need better planning.", "প্রাজ্ঞ ও স্বাধীন; অর্থ ও কর্মজীবনে ভালো পরিকল্পনা দরকার।", "समझदार और स्वतंत्र; धन और करियर में बेहतर योजना चाहिए।"),
    },
    "arm_right": {
        "name": ("Right arm", "ডান বাহু", "दाईं बाँह"),
        "b": ("Well-mannered, and intelligent without ego.", "ভদ্র, আর অহংকার ছাড়া বুদ্ধিমান।", "शिष्ट, और बिना अहंकार के बुद्धिमान।"),
    },
    "arm_left": {
        "name": ("Left arm", "বাঁ বাহু", "बाईं बाँह"),
        "b": ("Well-mannered, with a life of comfort.", "ভদ্র, আরাম-আয়েশের জীবন।", "शिष्ट, सुख-सुविधा का जीवन।"),
    },
    "wrist": {
        "name": ("Wrist", "কব্জি", "कलाई"),
        "b": ("Very creative; art, advertising or writing suits you.", "খুব সৃজনশীল; শিল্প, বিজ্ঞাপন বা লেখালেখি মানায়।", "बहुत रचनात्मक; कला, विज्ञापन या लेखन उपयुक्त।"),
    },
    "palm": {
        "name": ("Palm", "হাতের তালু", "हथेली"),
        "b": ("Effort comes before reward; do not give up.", "ফলের আগে পরিশ্রম; হাল ছাড়বেন না।", "फल से पहले मेहनत; हार न मानें।"),
    },
    "chest_right": {
        "name": ("Right side of the chest", "বুকের ডান দিক", "छाती का दायाँ भाग"),
        "b": ("Warm and passionate.", "উষ্ণ ও আবেগী।", "स्नेही और जोशीले।"),
        "f": ("Keep good habits.", "ভালো অভ্যাস ধরে রাখুন।", "अच्छी आदतें बनाए रखें।"),
        "m": ("Manage money carefully.", "টাকা সাবধানে সামলান।", "धन सोचकर सँभालें।"),
    },
    "chest_left": {
        "name": ("Left side of the chest", "বুকের বাঁ দিক", "छाती का बायाँ भाग"),
        "b": ("Warm and passionate.", "উষ্ণ ও আবেগী।", "स्नेही और जोशीले।"),
        "f": ("Keep good habits.", "ভালো অভ্যাস ধরে রাখুন।", "अच्छी आदतें बनाए रखें।"),
        "m": ("Clever; give more time to relationships.", "চতুর; সম্পর্কে আরও সময় দিন।", "चतुर; रिश्तों को अधिक समय दें।"),
    },
    "navel": {
        "name": ("On or near the navel", "নাভি বা তার কাছে", "नाभि पर या पास"),
        "b": ("A good family life.", "ভালো পারিবারিক জীবন।", "अच्छा पारिवारिक जीवन।"),
        "f": ("A blissful marriage.", "সুখময় দাম্পত্য।", "सुखमय दांपत्य।"),
    },
    "thigh_right": {
        "name": ("Right thigh", "ডান ঊরু", "दाईं जाँघ"),
        "b": ("Fearless.", "নির্ভীক।", "निडर।"),
    },
    "thigh_left": {
        "name": ("Left thigh", "বাঁ ঊরু", "बाईं जाँघ"),
        "b": ("Artistic, though laziness can slow you.", "শিল্পীমন, তবে আলস্য পিছিয়ে দিতে পারে।", "कलात्मक, पर आलस रोक सकता है।"),
    },
    "leg": {
        "name": ("Leg", "পা (হাঁটুর নিচে)", "टाँग"),
        "b": ("Fearless, but quick to decide; think twice.", "নির্ভীক, তবে চট করে সিদ্ধান্ত নেন; দুবার ভাবুন।", "निडर, पर जल्दी फ़ैसला लेते हैं; दो बार सोचें।"),
    },
    "foot_right": {
        "name": ("Right foot", "ডান পায়ের পাতা", "दायाँ पैर"),
        "b": ("Peace in love.", "প্রেমে শান্তি।", "प्रेम में शांति।"),
    },
    "foot_left": {
        "name": ("Left foot", "বাঁ পায়ের পাতা", "बायाँ पैर"),
        "b": ("Money needs patience and planning.", "অর্থে ধৈর্য ও পরিকল্পনা দরকার।", "धन में धैर्य और योजना चाहिए।"),
    },
    "private": {
        "name": ("Private area", "গোপন অঙ্গ", "गुप्त अंग"),
        "b": ("Generous, romantic and open-minded.", "উদার, রোমান্টিক ও খোলামনের।", "उदार, रोमांटिक और खुले विचारों वाले।"),
    },
}

# What the mark itself adds.
FORM: dict[str, tuple[str, str, str]] = {
    "small": ("A small mole has little effect.", "ছোট তিলের প্রভাব কম।", "छोटे तिल का असर कम होता है।"),
    "large": ("A large round or long mole is considered auspicious.", "বড় গোল বা লম্বা তিল শুভ ধরা হয়।", "बड़ा गोल या लंबा तिल शुभ माना जाता है।"),
    "round": ("A round mole points to goodness of nature.", "গোল তিল ভালো স্বভাব বোঝায়।", "गोल तिल अच्छे स्वभाव का संकेत है।"),
    "square": ("A square mole brings the unexpected.", "চৌকো তিল অপ্রত্যাশিত ঘটনা আনে।", "चौकोर तिल अप्रत्याशित बातें लाता है।"),
    "triangle": ("A triangular mole gives mixed results.", "ত্রিকোণ তিলে মিশ্র ফল।", "त्रिकोण तिल का फल मिला-जुला।"),
    "zigzag": ("An uneven, zigzag mole asks for patience; show a doctor if it changes.", "আঁকাবাঁকা তিলে ধৈর্য দরকার; বদলালে ডাক্তার দেখান।", "टेढ़े-मेढ़े तिल में धैर्य चाहिए; बदले तो डॉक्टर को दिखाएँ।"),
    "light": ("A light mole is considered lucky.", "হালকা রঙের তিল সৌভাগ্যের।", "हल्के रंग का तिल भाग्यशाली।"),
    "black": ("A black mole brings some obstacles first.", "কালো তিলে আগে কিছু বাধা আসে।", "काले तिल में पहले कुछ बाधाएँ आती हैं।"),
}

# Chart points a front photo cannot show: the person says whether they have one.
# Points 80 and 85 have a reading but no mark on the client's chart, so nobody
# can be told where they are; they wait for the client.
OFF_FACE_POINTS: dict[str, tuple[str, str, str]] = {
    "81": ("Right ear, top", "ডান কান, ওপরের দিক", "दायाँ कान, ऊपर"),
    "82": ("Right ear, upper middle", "ডান কান, মাঝের একটু ওপরে", "दायाँ कान, बीच से थोड़ा ऊपर"),
    "83": ("Right ear, lower middle", "ডান কান, মাঝের একটু নিচে", "दायाँ कान, बीच से थोड़ा नीचे"),
    "84": ("Right ear, just above the lobe", "ডান কান, লতির ঠিক ওপরে", "दायाँ कान, लौ के ठीक ऊपर"),
    "40": ("Left ear, top", "বাঁ কান, ওপরের দিক", "बायाँ कान, ऊपर"),
    "41": ("Left ear, middle", "বাঁ কান, মাঝখান", "बायाँ कान, बीच में"),
    "42": ("Left ear, lower part", "বাঁ কান, নিচের দিক", "बायाँ कान, नीचे"),
    "47": ("Right side of the neck", "গলার ডান পাশ", "गर्दन का दायाँ भाग"),
    "43": ("Left side of the neck", "গলার বাঁ পাশ", "गर्दन का बायाँ भाग"),
    "48": ("Front of the neck, middle", "গলার সামনে, মাঝখানে", "गर्दन के सामने, बीच में"),
    "46": ("Base of the neck, right of centre", "গলার গোড়ায়, মাঝখানের ডানে", "गर्दन के मूल में, बीच से दाएँ"),
    "44": ("Base of the neck, left of centre", "গলার গোড়ায়, মাঝখানের বাঁয়ে", "गर्दन के मूल में, बीच से बाएँ"),
}

# Where each point sits on the face mesh: (landmark, across, down) in face widths,
# measured on the course's own chart. Points on the neck and ears have none.
ANCHORS: dict[str, list[tuple[int, float, float]]] = {
    "1": [(10, -0.013, -0.168)],
    "2": [(10, -0.014, -0.096)],
    "3": [(10, -0.014, -0.04)],
    "4": [(10, -0.014, 0.034)],
    "5": [(151, -0.014, -0.003)],
    "6": [(9, -0.015, -0.052)],
    "7": [(9, -0.015, 0.001)],
    "8": [(109, 0.054, -0.178)],
    "9": [(109, 0.037, -0.123)],
    "10": [(109, 0.028, -0.067)],
    "11": [(109, 0.0, -0.002)],
    "12": [(108, -0.026, -0.034)],
    "13": [(108, -0.044, 0.028)],
    "14": [(66, 0.04, -0.022)],
    "15": [(109, -0.006, -0.187)],
    "16": [(109, -0.039, -0.146)],
    "17": [(109, -0.074, -0.097)],
    "18": [(67, 0.009, -0.052)],
    "19": [(67, -0.021, -0.001)],
    "20": [(103, 0.05, 0.014)],
    "21": [(104, -0.012, 0.0)],
    "22": [(68, 0.003, 0.007)],
    "23": [(71, 0.013, 0.003)],
    "24": [(10, 0.058, -0.175)],
    "25": [(338, -0.055, -0.106)],
    "26": [(338, -0.041, -0.05)],
    "27": [(338, -0.025, 0.005)],
    "28": [(337, 0.004, -0.026)],
    "29": [(337, 0.023, 0.034)],
    "30": [(296, -0.055, -0.015)],
    "31": [(338, -0.029, -0.192)],
    "32": [(338, 0.001, -0.141)],
    "33": [(338, 0.02, -0.09)],
    "34": [(297, -0.051, -0.052)],
    "35": [(297, -0.021, -0.001), (266, 0.02, 0.031)],
    "36": [(299, 0.051, -0.019)],
    "37": [(333, -0.018, 0.014)],
    "38": [(293, 0.001, -0.017)],
    "39": [(300, 0.002, -0.005)],
    "45": [(45, -0.013, -0.017)],
    "49": [(199, 0.0, 0.018)],
    "50": [(18, -0.004, 0.01)],
    "51": [(164, 0.004, 0.021)],
    "52": [(436, 0.021, -0.004)],
    "53": [(281, 0.013, -0.006)],
    "54": [(19, -0.003, -0.007), (330, 0.005, -0.02)],
    "55": [(254, -0.002, 0.025)],
    "56": [(346, 0.007, 0.01)],
    "57": [(276, -0.019, 0.004)],
    "58": [(467, 0.009, -0.009)],
    "59": [(443, -0.009, -0.012)],
    "60": [(441, 0.01, -0.02)],
    "61": [(413, -0.009, -0.029)],
    "62": [(36, -0.001, 0.007)],
    "63": [(100, -0.03, -0.014)],
    "64": [(231, 0.012, -0.007)],
    "65": [(233, -0.004, -0.006)],
    "66": [(139, 0.016, -0.001)],
    "67": [(143, -0.005, -0.035)],
    "68": [(111, 0.009, 0.014)],
    "69": [(137, 0.007, -0.038)],
    "70": [(147, 0.006, 0.007)],
    "71": [(131, 0.0, -0.012)],
    "72": [(196, 0.004, -0.022)],
    "73": [(193, 0.009, 0.011)],
    "74": [(55, 0.019, 0.025)],
    "75": [(221, -0.014, -0.021)],
    "76": [(27, 0.02, -0.012)],
    "77": [(30, 0.008, -0.007)],
    "78": [(228, 0.0, -0.024)],
    "79": [(118, -0.03, 0.036)],
    "86": [(61, -0.013, -0.022), (291, 0.013, -0.022)],
    "87": [(170, -0.011, -0.008), (176, 0.023, -0.017), (400, -0.022, -0.021), (395, 0.014, -0.008)],
    "88": [(138, 0.002, -0.019), (367, -0.013, 0.004)],
    "89": [(165, -0.014, -0.01), (391, -0.002, -0.021)],
    "90": [(132, -0.014, 0.012), (361, -0.004, 0.04)],
    "X": [(352, -0.026, 0.0)],
}

# The chart point usual for each place of `mole_rules.MOLE_ZONES`, for moles
# the person taps in and for mirrored photos.
ZONE_POINT: dict[str, str] = {'forehead_center': '5',
 'forehead_right': '12',
 'forehead_left': '28',
 'forehead_hairline': '4',
 'forehead_upper': '4',
 'forehead_lower': '6',
 'eyebrow_left': '37',
 'between_brows': '7',
 'brow_outer': '23',
 'brow_above': '21',
 'brow_below': '76',
 'eyelid_upper': '76',
 'under_eye_right': '63',
 'under_eye_left': '55',
 'eye_outer_left': '58',
 'nose_root': '73',
 'nose_middle': '72',
 'nose_tip': '45',
 'nose_right': '72',
 'nostril_right': '89',
 'nostril_left': '89',
 'cheek_left': '35',
 'cheek_upper': '79',
 'cheek_near_ear': '68',
 'upper_lip': '51',
 'lower_lip': '50',
 'lip_corner': '86',
 'below_lip': '50',
 'chin_center': '49',
 'chin_right': '87',
 'chin_left': '87'}
