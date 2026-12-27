"""What each digit means in the birth grid, from the client's `vedic numero`.

`READ[digit][count]` is the reading for how often the digit appears: 0 is
missing, and 4 stands for four or more. Texts are (English, Bengali, Hindi).
"""

T = tuple[str, str, str]

READ: dict[int, dict[int, T]] = {
    1: {
        0: (
            "Low confidence and a struggle to be recognised. You may fear taking the first step and lean on others. Distance from the father, or worry about his health, is possible.",
            "আত্মবিশ্বাস কম, নিজের পরিচয় গড়তে লড়াই। নিজে থেকে শুরু করতে ভয় হয়, অন্যের ওপর নির্ভর করেন। বাবার সঙ্গে দূরত্ব বা তাঁর স্বাস্থ্যের চিন্তা থাকতে পারে।",
            "आत्मविश्वास की कमी और पहचान बनाने में संघर्ष। पहल करने से डर लगता है और दूसरों पर निर्भरता रहती है। पिता से दूरी या उनके स्वास्थ्य की चिंता हो सकती है।",
        ),
        1: (
            "Balanced ego, clear expression and good leadership. You are self-respecting and make your own name.",
            "সুষম অহংবোধ, স্বাভাবিক প্রকাশ ও ভালো নেতৃত্ব। আপনি আত্মসম্মানী, নিজের জোরে পরিচয় গড়েন।",
            "संतुलित अहं, सहज अभिव्यक्ति और अच्छा नेतृत्व। आप स्वाभिमानी हैं और अपने दम पर पहचान बनाते हैं।",
        ),
        2: (
            "Excellent communication and balanced authority. You make a very good speaker, leader and manager.",
            "চমৎকার কথা বলার ক্ষমতা ও সুষম কর্তৃত্ব। আপনি খুব ভালো বক্তা, নেতা ও ম্যানেজার হতে পারেন।",
            "बेहतरीन संवाद कौशल और संतुलित अधिकार। आप बहुत अच्छे वक्ता, नेता और प्रबंधक बनते हैं।",
        ),
        3: (
            "Over-sensitive and stubborn, wanting your own way. Advice from others is hard to accept.",
            "অতি-সংবেদনশীল ও জেদি, নিজের কথাই মানাতে চান। অন্যের পরামর্শ সহজে নিতে পারেন না।",
            "अति-संवेदनशील और जिद्दी, अपनी बात मनवाने वाले। दूसरों की सलाह आसानी से स्वीकार नहीं होती।",
        ),
        4: (
            "Strong ego, self-centred and commanding. Adjusting in marriage and family life needs real effort.",
            "প্রবল অহংকার, আত্মকেন্দ্রিক ও কর্তৃত্বপরায়ণ। দাম্পত্য ও পরিবারে মানিয়ে নিতে বিশেষ চেষ্টা দরকার।",
            "अत्यधिक अहंकार, आत्मकेंद्रित और हुक्म चलाने वाला स्वभाव। वैवाहिक और पारिवारिक जीवन में तालमेल के लिए प्रयास चाहिए।",
        ),
    },
    2: {
        0: (
            "Less sensitivity and sympathy, a weaker imagination and at times a dry manner. Differences with the mother, or worry about her health, are possible.",
            "সংবেদনশীলতা ও সহানুভূতি কম, কল্পনাশক্তি দুর্বল, ব্যবহার কখনও রুক্ষ। মায়ের সঙ্গে মতভেদ বা তাঁর স্বাস্থ্যের চিন্তা থাকতে পারে।",
            "संवेदनशीलता और सहानुभूति की कमी, कमजोर कल्पनाशक्ति और कभी-कभी रूखा व्यवहार। माता से मतभेद या उनके स्वास्थ्य की चिंता हो सकती है।",
        ),
        1: (
            "A tender mind with balanced feelings. You are kind, peace-loving and understand others.",
            "কোমল মন ও সুষম আবেগ। আপনি দয়ালু, শান্তিপ্রিয় এবং অন্যকে বুঝতে পারেন।",
            "कोमल मन और संतुलित भावनाएं। आप दयालु, शांतिप्रिय हैं और दूसरों को समझते हैं।",
        ),
        2: (
            "Very strong intuition and a taste for art. You feel other people's pain quickly, and your moods can swing.",
            "খুব প্রখর অন্তর্জ্ঞান ও শিল্পরুচি। অন্যের কষ্ট দ্রুত টের পান, তবে মেজাজ ওঠানামা করে।",
            "बहुत मजबूत अंतर्ज्ञान और कलात्मक रुचि। दूसरों का दर्द जल्दी महसूस करते हैं, पर मूड बदलता रहता है।",
        ),
        3: (
            "Over-emotional. Small things go straight to the heart, and insecurity and tension come easily.",
            "অতি-আবেগপ্রবণ। ছোট কথাও মনে লাগে, নিরাপত্তাহীনতা ও মানসিক চাপ সহজেই ঘিরে ধরে।",
            "अति-भावुक। छोटी बातें दिल पर लग जाती हैं, असुरक्षा और तनाव जल्दी घेर लेते हैं।",
        ),
        4: (
            "Heavy worry and low moods. You may live in imagination and find decisions very hard; talk to someone you trust.",
            "অতিরিক্ত দুশ্চিন্তা ও মন খারাপ। কল্পনার জগতে থাকেন, সিদ্ধান্ত নেওয়া কঠিন হয়; বিশ্বস্ত কারও সঙ্গে কথা বলুন।",
            "अत्यधिक चिंता और उदासी। कल्पना की दुनिया में रहते हैं और निर्णय लेना कठिन होता है; किसी भरोसेमंद से बात करें।",
        ),
    },
    3: {
        0: (
            "A lack of right guidance and foresight. Hurdles in education, mistakes in money decisions, and choices made at the wrong time.",
            "সঠিক দিশা ও দূরদর্শিতার অভাব। পড়াশোনায় বাধা, আর্থিক সিদ্ধান্তে ভুল, আর ঠিক সময়ে ঠিক সিদ্ধান্ত না নিতে পারা।",
            "सही मार्गदर्शन और दूरदर्शिता की कमी। शिक्षा में अड़चनें, आर्थिक निर्णयों में गलतियां और सही समय पर सही निर्णय न ले पाना।",
        ),
        1: (
            "Positive thinking, a thirst for knowledge and creativity. You are principled and good at giving advice.",
            "ইতিবাচক চিন্তা, জ্ঞানের পিপাসা ও সৃজনশীলতা। আপনি নীতিবান এবং পরামর্শ দিতে দক্ষ।",
            "सकारात्मक सोच, ज्ञान की प्यास और रचनात्मकता। आप नियमों के पक्के और सलाह देने में निपुण हैं।",
        ),
        2: (
            "Deep intellect, higher education and mastery in writing or teaching. You make a fine teacher, adviser and guide, but may feel you know more than others.",
            "গভীর বুদ্ধি, উচ্চশিক্ষা এবং লেখা বা শিক্ষকতায় দক্ষতা। আপনি ভালো শিক্ষক, উপদেষ্টা ও পথপ্রদর্শক, তবে নিজেকে বেশি জ্ঞানী ভাবতে পারেন।",
            "गहरी बौद्धिक क्षमता, उच्च शिक्षा और लेखन या शिक्षण में महारत। आप अच्छे शिक्षक, सलाहकार और मार्गदर्शक हैं, पर खुद को अधिक ज्ञानी मान सकते हैं।",
        ),
        3: (
            "Over-confidence. You talk a great deal and turn down the suggestions of others.",
            "অতি-আত্মবিশ্বাস। বেশি কথা বলেন এবং অন্যের পরামর্শ উড়িয়ে দেন।",
            "अति-आत्मविश्वास। बहुत अधिक बोलते हैं और दूसरों के सुझाव खारिज कर देते हैं।",
        ),
        4: (
            "Bookish talk with less practical knowledge, and pride. You give advice that nobody asked for.",
            "বইয়ের কথা বেশি, বাস্তব জ্ঞান কম, সঙ্গে অহংকার। না চাইতেই সবাইকে পরামর্শ দেন।",
            "किताबी बातें अधिक, व्यावहारिक ज्ञान कम और अहंकार। बिना मांगे सबको सलाह देते हैं।",
        ),
    },
    4: {
        0: (
            "Less practical sense and discipline. Plans are not managed well and money is wasted.",
            "বাস্তববুদ্ধি ও শৃঙ্খলার অভাব। পরিকল্পনা ঠিকমতো সামলাতে পারেন না, টাকা অপচয় হয়।",
            "व्यावहारिकता और अनुशासन की कमी। योजनाएं ठीक से नहीं संभलतीं और धन का अपव्यय होता है।",
        ),
        1: (
            "Practical thinking, technical understanding and orderly work. You are down to earth and follow the rules.",
            "বাস্তব চিন্তা, প্রযুক্তির বোধ ও গোছানো কাজ। আপনি মাটির কাছাকাছি থাকেন এবং নিয়ম মেনে চলেন।",
            "व्यावहारिक सोच, तकनीकी समझ और व्यवस्थित कार्यशैली। आप जमीन से जुड़े हैं और नियमों का पालन करते हैं।",
        ),
        2: (
            "Skilled hands, with mastery in mechanical or IT work. You also look for shortcuts and can turn aggressive.",
            "দক্ষ হাত, যান্ত্রিক বা আইটি কাজে বিশেষ পারদর্শিতা। তবে শর্টকাট খোঁজা ও আক্রমণাত্মক হওয়ার প্রবণতা থাকে।",
            "हुनरमंद हाथ, मैकेनिकल या आईटी कार्यों में महारत। साथ ही शॉर्टकट खोजने और आक्रामक होने की प्रवृत्ति रहती है।",
        ),
        3: (
            "Sudden big ups and downs and mental confusion. Staying in one place or one job is difficult.",
            "হঠাৎ বড় ওঠানামা ও মানসিক বিভ্রান্তি। এক জায়গা বা এক কাজে টিকে থাকা কঠিন হয়।",
            "अचानक बड़े उतार-चढ़ाव और मानसिक भ्रम। एक स्थान या काम पर टिकना कठिन होता है।",
        ),
        4: (
            "Great instability, negative thinking and trouble with the law. Keep away from bad company, gambling and sudden risks.",
            "ভীষণ অস্থিরতা, নেতিবাচক চিন্তা ও আইনি ঝামেলা। খারাপ সঙ্গ, জুয়া ও হঠাৎ ঝুঁকি থেকে দূরে থাকুন।",
            "अत्यधिक अस्थिरता, नकारात्मक सोच और कानून से विवाद। गलत संगति, जुए और अचानक जोखिम से दूर रहें।",
        ),
    },
    5: {
        0: (
            "Life lacks balance and direction. Business, communication and handling money are hard, and risks are either avoided or badly judged.",
            "জীবনে ভারসাম্য ও দিশার অভাব। ব্যবসা, যোগাযোগ ও টাকা সামলানো কঠিন হয়, ঝুঁকি হয় নেন না, নয় ভুল নেন।",
            "जीवन में संतुलन और दिशा की कमी। व्यापार, संवाद और धन प्रबंधन कठिन होता है, जोखिम या तो लेते नहीं या गलत लेते हैं।",
        ),
        1: (
            "Logical mind, a balanced life and excellent communication. You adapt to any situation.",
            "যুক্তিবাদী বুদ্ধি, সুষম জীবন ও চমৎকার যোগাযোগ। যেকোনো পরিস্থিতিতে মানিয়ে নেন।",
            "तार्किक बुद्धि, संतुलित जीवन और बेहतरीन संवाद। आप परिस्थिति के अनुसार ढल जाते हैं।",
        ),
        2: (
            "A very sharp mind that handles many tasks at once. It also brings overthinking and restlessness, and work left half done.",
            "খুব তীক্ষ্ণ মস্তিষ্ক, একসঙ্গে অনেক কাজ পারেন। তবে অতিরিক্ত ভাবনা ও অস্থিরতা আসে, কাজ অর্ধেক পড়ে থাকে।",
            "बहुत तेज दिमाग, एक साथ कई काम करने की क्षमता। साथ ही अधिक सोचना, बेचैनी और काम अधूरे छोड़ना भी आता है।",
        ),
        3: (
            "A very sharp mind that handles many tasks at once, with strong overthinking and restlessness. Finish one job before starting the next.",
            "খুব তীক্ষ্ণ মস্তিষ্ক, একসঙ্গে অনেক কাজ পারেন, কিন্তু অতিরিক্ত ভাবনা ও অস্থিরতাও প্রবল। একটা কাজ শেষ করে তবেই পরেরটা ধরুন।",
            "बहुत तेज दिमाग और एक साथ कई काम करने की क्षमता, पर अधिक सोचना और बेचैनी भी प्रबल। एक काम पूरा करके ही अगला शुरू करें।",
        ),
        4: (
            "Poor concentration and wandering, restless thoughts. It is hard to hold one decision for long.",
            "মনোযোগের অভাব, চিন্তা এদিক-ওদিক ছোটে, চঞ্চলতা থাকে। এক সিদ্ধান্তে বেশি দিন স্থির থাকা কঠিন।",
            "एकाग्रता की कमी, विचारों में भटकाव और चंचलता। किसी निर्णय पर लंबे समय तक टिकना कठिन होता है।",
        ),
    },
    6: {
        0: (
            "Less comfort and glamour in life, and less joy from family and marriage. Even with money you may not enjoy it.",
            "জীবনে আরাম ও চাকচিক্য কম, পরিবার ও দাম্পত্যে আনন্দের অভাব। টাকা থাকলেও তা উপভোগ করতে পারেন না।",
            "जीवन में सुख-सुविधा और चमक की कमी, परिवार और दांपत्य में रस कम। पैसा होने पर भी उसका उपभोग नहीं कर पाते।",
        ),
        1: (
            "Artistic taste, love of beauty and balanced affection. You like to keep your home and family well.",
            "শিল্পরুচি, সৌন্দর্যের টান ও সুষম ভালোবাসা। ঘর ও পরিবার সাজিয়ে রাখতে ভালোবাসেন।",
            "कलात्मक रुचि, सुंदरता का आकर्षण और संतुलित प्रेम। घर-परिवार को सजाकर रखना पसंद है।",
        ),
        2: (
            "A strong liking for brands and a luxury lifestyle, a very soft heart, and much worry for family and friends.",
            "ব্র্যান্ডেড জিনিস ও বিলাসী জীবনের প্রবল শখ, খুব নরম মন, আর পরিবার-বন্ধুদের জন্য বেশি চিন্তা।",
            "ब्रांडेड वस्तुओं और लग्जरी जीवन का बहुत शौक, कोमल दिल और परिवार-मित्रों की अधिक चिंता।",
        ),
        3: (
            "A habit of worrying. You expect too much from relationships and feel let down, and overspend on show and comforts.",
            "দুশ্চিন্তার অভ্যাস। সম্পর্কে বেশি আশা রেখে হতাশ হন, দেখনদারি ও আরামে বাড়তি খরচ করেন।",
            "चिंता करने की आदत। रिश्तों से बहुत अपेक्षा रखकर निराश होते हैं, दिखावे और सुख पर फिजूलखर्च करते हैं।",
        ),
        4: (
            "Constant worry over small things. Expectations from relationships run very high, and spending on show and comforts gets out of hand.",
            "ছোট ছোট বিষয়ে সারাক্ষণ চিন্তা। সম্পর্কে প্রত্যাশা খুব বেশি, দেখনদারি ও আরামের খরচ হাতের বাইরে যায়।",
            "छोटी-छोटी बातों पर लगातार तनाव। रिश्तों से अपेक्षाएं बहुत अधिक और दिखावे व सुख पर खर्च बेकाबू।",
        ),
    },
    7: {
        0: (
            "Little reflection and slow learning from experience. The same mistakes repeat, and you trust others blindly.",
            "আত্মচিন্তা কম, অভিজ্ঞতা থেকে শেখা হয় না। একই ভুল বারবার করেন এবং অন্যকে অন্ধভাবে বিশ্বাস করেন।",
            "आत्मचिंतन और अनुभव से सीखने की कमी। वही गलतियां दोहराते हैं और दूसरों पर अंधविश्वास करते हैं।",
        ),
        1: (
            "Calm nature, an analytical mind and interest in hidden subjects. You go to the depth of everything.",
            "শান্ত স্বভাব, বিশ্লেষণী মন ও রহস্যবিদ্যায় আগ্রহ। সব বিষয়ের গভীরে যেতে চান।",
            "शांत स्वभाव, विश्लेषणात्मक दिमाग और रहस्यवाद में रुचि। हर बात की गहराई तक जाते हैं।",
        ),
        2: (
            "Deep detachment and a liking for solitude. Your insight is strong and you may sense events before they happen.",
            "গভীর বৈরাগ্য ও একান্তপ্রিয়তা। অন্তর্দৃষ্টি খুব প্রখর, ঘটনার আভাস আগে পেতে পারেন।",
            "गहरा वैराग्य और एकांतप्रियता। अंतर्दृष्टि बहुत मजबूत है और घटनाओं का पूर्वाभास हो सकता है।",
        ),
        3: (
            "Too much isolation and low moods. Practical and social life is hard to fit into, often after being let down.",
            "অতিরিক্ত বিচ্ছিন্নতা ও মন খারাপ। ব্যবহারিক ও সামাজিক জীবনে মানিয়ে নেওয়া কঠিন, প্রায়ই ঠকে যাওয়ার পরে।",
            "अत्यधिक अलगाव और उदासी। व्यावहारिक और सामाजिक जीवन में तालमेल कठिन, अक्सर धोखा खाने के बाद।",
        ),
        4: (
            "Very strong withdrawal from the world and low moods. Stay in touch with people you trust and seek support when it feels heavy.",
            "জগৎ থেকে খুব বেশি গুটিয়ে যাওয়া ও মন খারাপ। বিশ্বস্ত মানুষের সঙ্গে যোগাযোগ রাখুন, ভার বেশি লাগলে সাহায্য নিন।",
            "दुनिया से बहुत अधिक कट जाना और उदासी। भरोसेमंद लोगों से जुड़े रहें और मन भारी हो तो सहायता लें।",
        ),
    },
    8: {
        0: (
            "Less discipline, patience and control over money. You look for shortcuts and overlook rules, and long-range thinking is weak.",
            "শৃঙ্খলা, ধৈর্য ও টাকা সামলানোর অভাব। শর্টকাট খোঁজেন, নিয়ম এড়িয়ে যান, দূরের কথা ভাবেন কম।",
            "अनुशासन, धैर्य और वित्तीय प्रबंधन की कमी। शॉर्टकट खोजते हैं, नियमों की अनदेखी करते हैं और दूरगामी सोच कमजोर रहती है।",
        ),
        1: (
            "Hard-working, disciplined, fair and serious. Progress is slow but lasting.",
            "পরিশ্রমী, শৃঙ্খলাবদ্ধ, ন্যায়পরায়ণ ও গম্ভীর। উন্নতি ধীরে হয়, কিন্তু স্থায়ী হয়।",
            "मेहनती, अनुशासित, न्यायप्रिय और गंभीर। प्रगति धीरे-धीरे पर स्थायी होती है।",
        ),
        2: (
            "Heavy responsibilities and steady struggle. Early life is hard and work gets delayed at the last moment, but big success comes after about 35-36.",
            "বড় দায়িত্ব ও টানা লড়াই। শুরুর জীবন কঠিন, কাজ শেষ মুহূর্তে আটকায়, তবে ৩৫-৩৬ বছরের পরে বড় সাফল্য আসে।",
            "भारी जिम्मेदारियां और निरंतर संघर्ष। शुरुआती जीवन कठिन, काम अंतिम समय में अटकते हैं, पर 35-36 वर्ष के बाद बड़ी सफलता मिलती है।",
        ),
        3: (
            "Very heavy responsibilities and long struggle with delays. This number gives the power to turn failure into a big win after about 35-36.",
            "খুব ভারী দায়িত্ব, দেরি সহ লম্বা লড়াই। তবে এই সংখ্যা ৩৫-৩৬ বছরের পরে ব্যর্থতাকে বড় জয়ে বদলানোর শক্তি দেয়।",
            "बहुत भारी जिम्मेदारियां और देरी के साथ लंबा संघर्ष। पर यह अंक 35-36 वर्ष के बाद असफलता को बड़ी जीत में बदलने की शक्ति देता है।",
        ),
        4: (
            "The hardest form of this number: constant duty, delay and struggle. Patience and honest work bring the reward, late but surely.",
            "এই সংখ্যার সবচেয়ে কঠিন রূপ: একটানা দায়িত্ব, দেরি ও লড়াই। ধৈর্য ও সৎ পরিশ্রমে ফল দেরিতে হলেও অবশ্যই মেলে।",
            "इस अंक का सबसे कठिन रूप: लगातार जिम्मेदारी, देरी और संघर्ष। धैर्य और ईमानदार मेहनत का फल देर से सही, पर अवश्य मिलता है।",
        ),
    },
    9: {
        0: (
            "Low energy, courage and drive. You hesitate to speak up, and work begun with zeal is left unfinished.",
            "শক্তি, সাহস ও উদ্যমের অভাব। নিজের কথা বলতে দ্বিধা হয়, উৎসাহে শুরু করা কাজ শেষ হয় না।",
            "ऊर्जा, साहस और जोश की कमी। अपनी बात रखने में हिचक होती है और उत्साह से शुरू किया काम अधूरा रह जाता है।",
        ),
        1: (
            "Brave, energetic, generous and humane. You are always ready to help others.",
            "সাহসী, উদ্যমী, পরোপকারী ও মানবিক। অন্যকে সাহায্য করতে সবসময় প্রস্তুত।",
            "साहसी, ऊर्जावान, परोपकारी और मानवतावादी। दूसरों की मदद के लिए सदा तैयार।",
        ),
        2: (
            "High courage and quick decisions, along with a short temper and haste.",
            "প্রবল সাহস ও দ্রুত সিদ্ধান্ত নেওয়ার ক্ষমতা, সঙ্গে চট করে রেগে যাওয়া ও তাড়াহুড়ো।",
            "उच्च पराक्रम और तुरंत निर्णय लेने की क्षमता, साथ ही जल्दी गुस्सा और उतावलापन।",
        ),
        3: (
            "Strong anger and an aggressive manner. You take risks without thinking and get into disputes; watch for injuries.",
            "প্রবল রাগ ও আক্রমণাত্মক ভাব। না ভেবে ঝুঁকি নেন, বিবাদে জড়ান; আঘাত থেকে সাবধান।",
            "अति-क्रोध और आक्रामक रवैया। बिना सोचे जोखिम उठाते हैं और विवादों में फंसते हैं; चोट से सावधान रहें।",
        ),
        4: (
            "Very intense anger and haste. Disputes, injuries and accidents are the main danger, so slow down before you act or speak.",
            "রাগ ও তাড়াহুড়ো খুব তীব্র। বিবাদ, আঘাত ও দুর্ঘটনাই মূল বিপদ, তাই কাজ বা কথার আগে থামুন।",
            "बहुत तीव्र क्रोध और उतावलापन। विवाद, चोट और दुर्घटना मुख्य खतरा है, इसलिए बोलने या करने से पहले रुकें।",
        ),
    },
}

WORK: dict[int, T] = {
    1: ("Government jobs and administration", "সরকারি চাকরি ও প্রশাসন", "सरकारी नौकरी और प्रशासनिक सेवा"),
    2: (
        "Networking, travel, liquids trade, mediation and diplomacy",
        "যোগাযোগ, ভ্রমণ, তরল পদার্থের ব্যবসা, মধ্যস্থতা ও কূটনীতি",
        "नेटवर्किंग, ट्रैवल, तरल पदार्थों का व्यापार, मध्यस्थता और कूटनीति",
    ),
    3: ("Law, teaching, astrology and spirituality", "আইন, শিক্ষকতা, জ্যোতিষ ও অধ্যাত্ম", "कानून, शिक्षण, ज्योतिष और अध्यात्म"),
    4: (
        "Computers, software, AI and modern media",
        "কম্পিউটার, সফটওয়্যার, এআই ও আধুনিক মিডিয়া",
        "कंप्यूटर, सॉफ्टवेयर, एआई और आधुनिक मीडिया",
    ),
    5: ("Finance, sales, marketing and trading", "ফিনান্স, বিক্রয়, মার্কেটিং ও ট্রেডিং", "फाइनेंस, सेल्स, मार्केटिंग और ट्रेडिंग"),
    6: (
        "Fashion, media, acting, design and jewellery",
        "ফ্যাশন, মিডিয়া, অভিনয়, ডিজাইন ও গয়না",
        "फैशन, मीडिया, अभिनय, डिजाइनिंग और ज्वेलरी",
    ),
    7: (
        "Research, astrology, data analysis and coding",
        "গবেষণা, জ্যোতিষ, ডেটা বিশ্লেষণ ও কোডিং",
        "रिसर्च, ज्योतिष, डेटा एनालिसिस और कोडिंग",
    ),
    8: (
        "Real estate, construction, mining, law and heavy industry",
        "রিয়েল এস্টেট, নির্মাণ, খনি, আইন ও ভারী শিল্প",
        "रियल एस्टेट, निर्माण, खनन, कानून और भारी उद्योग",
    ),
    9: (
        "Defence, sports, police, real estate and surgery",
        "প্রতিরক্ষা, খেলাধুলা, পুলিশ, রিয়েল এস্টেট ও সার্জারি",
        "रक्षा क्षेत्र, खेल, पुलिस, रियल एस्टेट और सर्जरी",
    ),
}

HEALTH: dict[int, T] = {
    1: ("Heart, eyes and bones", "হৃদ্‌যন্ত্র, চোখ ও হাড়", "हृदय, आंखें और हड्डियां"),
    2: ("Water-borne illness, phlegm and digestion", "জলবাহিত রোগ, কফ ও হজম", "जल-जनित रोग, कफ और पाचन"),
    3: ("Liver, digestion and weight", "লিভার, হজম ও ওজন", "लीवर, पाचन तंत्र और मोटापा"),
    4: ("Headache, nerves and unknown fears", "মাথাব্যথা, স্নায়ু ও অজানা ভয়", "सिरदर्द, नसें और अज्ञात भय"),
    5: ("Skin, nervous system and speech", "ত্বক, স্নায়ুতন্ত্র ও বাক্‌শক্তি", "त्वचा, नर्वस सिस्टम और वाणी"),
    6: (
        "Private ailments, diabetes and hormones",
        "গোপন রোগ, ডায়াবেটিস ও হরমোন",
        "गुप्त रोग, डायबिटीज और हार्मोन",
    ),
    7: ("Spine, nerves and unexplained ailments", "মেরুদণ্ড, স্নায়ু ও অজানা অসুখ", "रीढ़ की हड्डी, नसें और अज्ञात व्याधियां"),
    8: (
        "Bones, joint pain, leg injury and long-standing illness",
        "হাড়, গাঁটের ব্যথা, পায়ের চোট ও পুরোনো অসুখ",
        "हड्डियां, जोड़ों का दर्द, पैर की चोट और पुरानी बीमारियां",
    ),
    9: (
        "Blood, blood pressure, surgery, injury and muscles",
        "রক্ত, রক্তচাপ, অস্ত্রোপচার, আঘাত ও পেশি",
        "रक्त, बीपी, सर्जरी, चोट और मांसपेशियां",
    ),
}

REMEDY: dict[int, T] = {
    1: (
        "Offer water to the Sun from a copper pot, respect your father, keep the East clean and wear red or golden.",
        "তামার ঘটি থেকে সূর্যকে জল দিন, বাবাকে সম্মান করুন, পূর্ব দিক পরিষ্কার রাখুন এবং লাল বা সোনালি রং পরুন।",
        "तांबे के लोटे से सूर्य को जल दें, पिता का सम्मान करें, पूर्व दिशा साफ रखें और लाल या सुनहरा रंग अपनाएं।",
    ),
    2: (
        "Drink water from a silver vessel, keep white things in the North-West, fast on Mondays and take your mother's blessing.",
        "রুপোর পাত্রে জল পান করুন, উত্তর-পশ্চিমে সাদা জিনিস রাখুন, সোমবার ব্রত করুন ও মায়ের আশীর্বাদ নিন।",
        "चांदी के पात्र में पानी पिएं, उत्तर-पश्चिम में सफेद वस्तुएं रखें, सोमवार का व्रत करें और माता का आशीर्वाद लें।",
    ),
    3: (
        "Wear a saffron or turmeric tilak, use yellow, keep the North-East light, respect teachers and elders, and read the Vishnu Sahasranama.",
        "জাফরান বা হলুদের তিলক লাগান, হলুদ রং ব্যবহার করুন, উত্তর-পূর্বে ভারী জিনিস রাখবেন না, গুরুজনকে সম্মান করুন ও বিষ্ণু সহস্রনাম পাঠ করুন।",
        "केसर या हल्दी का तिलक लगाएं, पीला रंग अपनाएं, उत्तर-पूर्व में भारी सामान न रखें, गुरुजनों का सम्मान करें और विष्णु सहस्रनाम पढ़ें।",
    ),
    4: (
        "Worship Lord Ganesha, keep the South-West heavy and clean, help sanitation workers, and limit blue and black.",
        "গণেশের পূজা করুন, দক্ষিণ-পশ্চিম ভারী ও পরিষ্কার রাখুন, সাফাইকর্মীদের সাহায্য করুন এবং নীল-কালো রং কম পরুন।",
        "गणेश जी की पूजा करें, दक्षिण-पश्चिम को भारी और साफ रखें, सफाई कर्मचारियों की मदद करें और नीला-काला रंग सीमित रखें।",
    ),
    5: (
        "Feed green fodder to a cow and green moong to birds, tend a tulsi plant, wear green and keep the South balanced.",
        "গরুকে সবুজ ঘাস ও পাখিকে সবুজ মুগ খাওয়ান, তুলসী গাছের সেবা করুন, সবুজ রং পরুন ও দক্ষিণ দিক সুষম রাখুন।",
        "गाय को हरा चारा और पक्षियों को हरी मूंग खिलाएं, तुलसी की सेवा करें, हरा रंग पहनें और दक्षिण दिशा संतुलित रखें।",
    ),
    6: (
        "Use perfume, respect women, give white things, read the Sri Sukta, and keep your home, above all the North, clean and fragrant.",
        "সুগন্ধি ব্যবহার করুন, নারীদের সম্মান করুন, সাদা জিনিস দান করুন, শ্রীসূক্ত পাঠ করুন এবং ঘর, বিশেষ করে উত্তর দিক, পরিষ্কার ও সুগন্ধি রাখুন।",
        "इत्र लगाएं, महिलाओं का सम्मान करें, सफेद वस्तुएं दान करें, श्रीसूक्त पढ़ें और घर, खासकर उत्तर दिशा, साफ और सुगंधित रखें।",
    ),
    7: (
        "Feed dogs, meditate and do pranayama, worship Lord Ganesha, give blankets to the poor and keep the centre of the home empty.",
        "কুকুরকে খাওয়ান, ধ্যান ও প্রাণায়াম করুন, গণেশের পূজা করুন, গরিবদের কম্বল দিন এবং ঘরের মাঝখান (ব্রহ্মস্থান) খালি রাখুন।",
        "कुत्तों को रोटी खिलाएं, ध्यान और प्राणायाम करें, गणेश जी की पूजा करें, गरीबों को कंबल दें और घर का केंद्र (ब्रह्मस्थान) खाली रखें।",
    ),
    8: (
        "Light a mustard-oil lamp on Saturdays, treat workers well, give sesame, read the Hanuman Chalisa and keep the West in order.",
        "শনিবার সর্ষের তেলের প্রদীপ জ্বালুন, শ্রমিকদের সঙ্গে ভালো ব্যবহার করুন, তিল দান করুন, হনুমান চালিসা পাঠ করুন ও পশ্চিম দিক গুছিয়ে রাখুন।",
        "शनिवार को सरसों के तेल का दीपक जलाएं, मजदूरों से अच्छा व्यवहार करें, तिल दान करें, हनुमान चालीसा पढ़ें और पश्चिम दिशा व्यवस्थित रखें।",
    ),
    9: (
        "Read the Sundarkand or Hanuman Chalisa on Tuesdays, donate blood, give jaggery and gram, keep a red bulb in the South-East and good ties with brothers and sisters.",
        "মঙ্গলবার সুন্দরকাণ্ড বা হনুমান চালিসা পাঠ করুন, রক্তদান করুন, গুড় ও ছোলা দান করুন, দক্ষিণ-পূর্বে লাল বাতি জ্বালান এবং ভাই-বোনের সঙ্গে ভালো সম্পর্ক রাখুন।",
        "मंगलवार को सुंदरकांड या हनुमान चालीसा पढ़ें, रक्तदान करें, गुड़ और चना दान करें, दक्षिण-पूर्व में लाल बल्ब जलाएं और भाई-बहनों से अच्छे संबंध रखें।",
    ),
}

# What it means when every digit of a row is missing.
EMPTY_ROW: dict[str, T] = {
    "mental_plane": (
        "This whole row is missing: making the right plan is hard.",
        "এই পুরো সারি নেই: সঠিক পরিকল্পনা করতে অসুবিধা হয়।",
        "यह पूरी पंक्ति नहीं है: सही योजना बनाने में कठिनाई होती है।",
    ),
    "emotional_plane": (
        "This whole row is missing: relationships can turn distant and dry.",
        "এই পুরো সারি নেই: সম্পর্কে দূরত্ব ও শুষ্কতা আসতে পারে।",
        "यह पूरी पंक्ति नहीं है: रिश्तों में अलगाव और सूखापन रह सकता है।",
    ),
    "practical_plane": (
        "This whole row is missing: saving money becomes difficult.",
        "এই পুরো সারি নেই: টাকা জমানো কঠিন হয়।",
        "यह पूरी पंक्ति नहीं है: धन संचय में कठिनाई आती है।",
    ),
}


def reading(digit: int, count: int) -> T:
    """The reading for `digit` appearing `count` times."""
    return READ[digit][max(0, min(count, 4))]
