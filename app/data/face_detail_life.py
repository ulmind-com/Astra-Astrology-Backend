"""What each feature of the face says about work, money, love and the mind.

Source: the client's face-reading course, *Vedic Face Reading* and the Hindi
Samudrika book (rules theirs, wording fresh). `face_details.py` picks the rows
by the options already matched for one face, so two faces read alike only
where they were measured alike.

`FACETS["feature:option"][topic] = (en, bn, hi)`; topics: work, money, love,
mind, tip.
"""

from __future__ import annotations

Tri = tuple[str, str, str]

FACETS: dict[str, dict[str, Tri]] = {
    # ------------------------------------------------------------ face shape
    "face_shape:round": {
        "work": ("Work with people suits you: teaching, hospitality, care, sales, public service or a family business.", "মানুষের সঙ্গে কাজ আপনাকে মানায়: শিক্ষকতা, আতিথেয়তা, সেবা, বিক্রি, জনসেবা বা পারিবারিক ব্যবসা।", "लोगों के साथ काम आप पर जँचता है: शिक्षण, आतिथ्य, सेवा, बिक्री, जनसेवा या पारिवारिक व्यवसाय।"),
        "love": ("You are loving, loyal and imaginative at home, and you feel hurt quickly when warmth is not returned.", "ঘরে আপনি স্নেহশীল, বিশ্বস্ত ও কল্পনাপ্রবণ; ভালোবাসা ফিরে না পেলে তাড়াতাড়ি কষ্ট পান।", "घर में आप स्नेही, वफ़ादार और कल्पनाशील हैं; प्यार न लौटे तो जल्दी दुखी होते हैं।"),
        "mind": ("Comfort attracts you, so heavy effort gets postponed. Movement every day keeps both mood and body light.", "আরাম আপনাকে টানে, তাই কঠিন কাজ পিছিয়ে যায়। রোজ কিছুটা হাঁটাচলা মন ও শরীর দুটোই হালকা রাখে।", "आराम आपको खींचता है, इसलिए कठिन काम टल जाता है। रोज़ थोड़ा चलना मन और शरीर दोनों हल्के रखता है।"),
        "tip": ("Decide one thing each week without asking anyone, and keep to it.", "প্রতি সপ্তাহে একটি সিদ্ধান্ত কাউকে না জিজ্ঞেস করে নিন এবং তাতে থাকুন।", "हर हफ़्ते एक फ़ैसला किसी से पूछे बिना लें और उस पर टिकें।"),
    },
    "face_shape:square": {
        "work": ("You do well where results are visible and responsibility is heavy: administration, engineering, construction, security, sport or your own enterprise.", "যেখানে ফল চোখে দেখা যায় ও দায়িত্ব বেশি, সেখানে আপনি ভালো করেন: প্রশাসন, প্রকৌশল, নির্মাণ, নিরাপত্তা, খেলাধুলা বা নিজের ব্যবসা।", "जहाँ नतीजा दिखे और ज़िम्मेदारी बड़ी हो, वहाँ आप अच्छा करते हैं: प्रशासन, इंजीनियरिंग, निर्माण, सुरक्षा, खेल या अपना उद्यम।"),
        "money": ("Material comfort comes through steady effort and good dealings, and you hold on to what you build.", "ধারাবাহিক চেষ্টা ও ভালো ব্যবহারে জাগতিক সুখ আসে, আর যা গড়েন তা ধরে রাখেন।", "लगातार मेहनत और अच्छे व्यवहार से सुख-सुविधा आती है, और जो बनाते हैं उसे सँभालकर रखते हैं।"),
        "love": ("You show love through duty rather than words. Say it aloud sometimes; people at home wait for it.", "আপনি কথার চেয়ে দায়িত্ব পালনে ভালোবাসা দেখান। মাঝে মাঝে মুখে বলুন, ঘরের মানুষ তার অপেক্ষায় থাকে।", "आप शब्दों से नहीं, ज़िम्मेदारी निभाकर प्यार दिखाते हैं। कभी-कभी कहकर भी बताएँ, घर वाले इसका इंतज़ार करते हैं।"),
        "tip": ("Before saying no, repeat the other person's reason in your own words.", "না বলার আগে অন্যজনের যুক্তিটা নিজের ভাষায় একবার বলে নিন।", "मना करने से पहले सामने वाले की बात अपने शब्दों में एक बार दोहराएँ।"),
    },
    "face_shape:long": {
        "work": ("Research, writing, law, accounts, technology and planning reward your patience and orderly thinking.", "গবেষণা, লেখালেখি, আইন, হিসাব, প্রযুক্তি ও পরিকল্পনার কাজে আপনার ধৈর্য ও গোছানো চিন্তা ফল দেয়।", "शोध, लेखन, कानून, लेखा, तकनीक और योजना के काम में आपका धैर्य और सुलझी सोच फल देती है।"),
        "love": ("You take time to open up. Once you commit you are dependable, but silence can look like distance.", "মন খুলতে আপনার সময় লাগে। একবার কথা দিলে আপনি নির্ভরযোগ্য, তবে চুপ থাকাকে দূরত্ব বলে ভুল হতে পারে।", "दिल खोलने में आपको समय लगता है। एक बार वचन दें तो आप भरोसेमंद हैं, पर चुप्पी दूरी जैसी लग सकती है।"),
        "mind": ("You work too long and rest too little. Tiredness shows on you before you admit it.", "আপনি বেশি কাজ করেন, কম বিশ্রাম নেন। নিজে মানার আগেই ক্লান্তি মুখে ধরা পড়ে।", "आप ज़्यादा काम और कम आराम करते हैं। आप मानें, उससे पहले थकान चेहरे पर दिख जाती है।"),
        "tip": ("Share your plan while it is half ready; others will improve it.", "পরিকল্পনা অর্ধেক তৈরি থাকতেই কাউকে বলুন, তাতে সেটি আরও ভালো হবে।", "योजना आधी तैयार हो तभी किसी से साझा करें, वह और बेहतर बनेगी।"),
    },
    "face_shape:heart": {
        "work": ("Ideas, design, media, counselling, teaching and marketing use your quick imagination and charm.", "ভাবনা, ডিজাইন, গণমাধ্যম, পরামর্শ, শিক্ষকতা ও বিপণনে আপনার কল্পনা ও আকর্ষণ কাজে লাগে।", "विचार, डिज़ाइन, मीडिया, परामर्श, शिक्षण और मार्केटिंग में आपकी कल्पना और आकर्षण काम आते हैं।"),
        "love": ("Your heart decides fast and strongly. Give a new bond time before you promise much.", "মন দ্রুত ও গভীরভাবে সিদ্ধান্ত নেয়। নতুন সম্পর্কে বড় প্রতিশ্রুতির আগে সময় দিন।", "दिल जल्दी और गहराई से फ़ैसला करता है। नए रिश्ते में बड़ा वादा करने से पहले समय दें।"),
        "mind": ("A busy head and a light anchor can bring restless nights. A fixed bedtime helps you more than most.", "মাথায় অনেক ভাবনা থাকায় রাতের ঘুম অস্থির হতে পারে। নির্দিষ্ট সময়ে ঘুমানো আপনার খুব কাজে দেবে।", "दिमाग़ में बहुत विचार चलने से रातें बेचैन हो सकती हैं। तय समय पर सोना आपके लिए बहुत लाभकारी है।"),
        "tip": ("Finish the second-last idea before starting the newest one.", "নতুনটি শুরু করার আগে আগের ভাবনাটি শেষ করুন।", "नया विचार शुरू करने से पहले पिछला पूरा करें।"),
    },
    "face_shape:diamond": {
        "work": ("You shine in work that needs precision and freedom: specialist, consultant, craftsperson, surgeon, analyst or artist.", "যে কাজে নিখুঁততা ও স্বাধীনতা লাগে সেখানে আপনি উজ্জ্বল: বিশেষজ্ঞ, পরামর্শদাতা, কারুশিল্পী, শল্যচিকিৎসক, বিশ্লেষক বা শিল্পী।", "जिस काम में सटीकता और आज़ादी चाहिए वहाँ आप चमकते हैं: विशेषज्ञ, सलाहकार, कारीगर, सर्जन, विश्लेषक या कलाकार।"),
        "love": ("You choose few people and expect honesty from them. Let small faults pass.", "আপনি অল্প মানুষকে কাছে রাখেন ও সততা চান। ছোট ভুল ছেড়ে দিতে শিখুন।", "आप कम लोगों को पास रखते हैं और ईमानदारी चाहते हैं। छोटी भूलें जाने दें।"),
        "mind": ("High standards turn into pressure on yourself. Done well is enough on most days.", "উঁচু মান নিজের ওপর চাপ হয়ে দাঁড়ায়। বেশির ভাগ দিন ভালোভাবে করাই যথেষ্ট।", "ऊँचे मापदंड ख़ुद पर दबाव बन जाते हैं। ज़्यादातर दिन अच्छा कर लेना ही काफ़ी है।"),
        "tip": ("Give one task to someone else each week and do not correct it.", "সপ্তাহে একটি কাজ অন্যকে দিন এবং সেটি সংশোধন করবেন না।", "हर हफ़्ते एक काम किसी और को दें और उसे सुधारें नहीं।"),
    },
    "face_shape:triangular": {
        "work": ("Hands-on work with clear results suits you: production, land, transport, food, sport, trade or managing a site.", "হাতে-কলমে স্পষ্ট ফলের কাজ আপনাকে মানায়: উৎপাদন, জমি, পরিবহন, খাদ্য, খেলা, ব্যবসা বা সাইট পরিচালনা।", "साफ़ नतीजे वाला व्यावहारिक काम आप पर जँचता है: उत्पादन, ज़मीन, परिवहन, खाद्य, खेल, व्यापार या साइट सँभालना।"),
        "money": ("Later years are read as stronger for you than the early ones; what you build slowly stays.", "শুরুর চেয়ে পরের বছরগুলো আপনার জন্য বেশি জোরালো ধরা হয়; ধীরে যা গড়েন তা থাকে।", "शुरुआत से ज़्यादा आपके बाद के वर्ष मज़बूत माने जाते हैं; धीरे-धीरे जो बनाते हैं वह टिकता है।"),
        "love": ("You protect your people and like to lead at home. Ask for their view before deciding for all.", "আপনি আপনজনকে আগলে রাখেন, ঘরে নেতৃত্ব দিতে চান। সবার হয়ে ঠিক করার আগে তাদের মত নিন।", "आप अपनों की रक्षा करते हैं और घर में आगे रहना चाहते हैं। सबके लिए तय करने से पहले उनकी राय लें।"),
        "tip": ("When anger rises, leave the reply for one hour.", "রাগ উঠলে উত্তরটা এক ঘণ্টা পরে দিন।", "गुस्सा आए तो जवाब एक घंटे बाद दें।"),
    },
    "face_shape:oval": {
        "work": ("You adapt to many roles: communication, management, travel, diplomacy, arts and business all fit.", "আপনি নানা ভূমিকায় মানিয়ে নেন: যোগাযোগ, ব্যবস্থাপনা, ভ্রমণ, কূটনীতি, শিল্প ও ব্যবসা সবই মানায়।", "आप कई भूमिकाओं में ढल जाते हैं: संवाद, प्रबंधन, यात्रा, कूटनीति, कला और व्यापार सभी जँचते हैं।"),
        "love": ("You bring ease and courtesy into a relationship, and you want peace more than victory in an argument.", "সম্পর্কে আপনি স্বস্তি ও সৌজন্য আনেন; তর্কে জয়ের চেয়ে শান্তি চান।", "रिश्ते में आप सहजता और शिष्टता लाते हैं; बहस में जीत से ज़्यादा शांति चाहते हैं।"),
        "mind": ("Hope is natural to you, and curiosity keeps you young. Boredom is what tires you most.", "আশা আপনার স্বভাবে, কৌতূহল আপনাকে তরুণ রাখে। একঘেয়েমিই আপনাকে সবচেয়ে ক্লান্ত করে।", "आशा आपके स्वभाव में है और जिज्ञासा आपको युवा रखती है। नीरसता आपको सबसे ज़्यादा थकाती है।"),
        "tip": ("Choose one skill and stay with it for a full year.", "একটি দক্ষতা বেছে নিয়ে পুরো এক বছর তাতে লেগে থাকুন।", "एक कौशल चुनें और पूरे साल उसी में लगे रहें।"),
    },
    # ------------------------------------------------------------ forehead
    "forehead:broad_high": {
        "work": ("Leadership, policy, higher study, planning and guiding a team come naturally; you see years ahead.", "নেতৃত্ব, নীতি, উচ্চশিক্ষা, পরিকল্পনা ও দল পরিচালনা আপনার সহজাত; আপনি বহু বছর আগাম দেখেন।", "नेतृत्व, नीति, उच्च शिक्षा, योजना और टीम को दिशा देना आपके लिए सहज है; आप वर्षों आगे देखते हैं।"),
        "mind": ("Many ideas run together, so the body is forgotten. Plan rest the way you plan work.", "একসঙ্গে অনেক ভাবনা চলে, তাই শরীরের কথা মনে থাকে না। কাজের মতো বিশ্রামেরও পরিকল্পনা করুন।", "कई विचार साथ चलते हैं, इसलिए शरीर छूट जाता है। काम की तरह आराम की भी योजना बनाएँ।"),
        "tip": ("Write your three-year aim on one page and read it every month.", "তিন বছরের লক্ষ্য এক পাতায় লিখে প্রতি মাসে পড়ুন।", "तीन साल का लक्ष्य एक पन्ने पर लिखें और हर महीने पढ़ें।"),
    },
    "forehead:high": {
        "work": ("Study, teaching, analysis, medicine, law and advisory work suit a mind that wants the reason first.", "যে মন আগে কারণ জানতে চায়, তার জন্য পড়াশোনা, শিক্ষকতা, বিশ্লেষণ, চিকিৎসা, আইন ও পরামর্শের কাজ ভালো।", "जो मन पहले कारण जानना चाहे, उसके लिए अध्ययन, शिक्षण, विश्लेषण, चिकित्सा, कानून और सलाह का काम अच्छा है।"),
        "mind": ("You think a small matter over many times. Set a time limit for deciding.", "ছোট বিষয়ও আপনি বারবার ভাবেন। সিদ্ধান্তের জন্য সময় বেঁধে দিন।", "छोटी बात भी आप कई बार सोचते हैं। फ़ैसले के लिए समय तय करें।"),
        "tip": ("Teach what you know to one person each month; your own learning deepens.", "মাসে একজনকে নিজের জানা কিছু শেখান, নিজের জ্ঞানও গভীর হবে।", "महीने में एक व्यक्ति को अपना जाना सिखाएँ, अपनी समझ भी गहरी होगी।"),
    },
    "forehead:low": {
        "work": ("You learn by doing. Trade, field work, emergency service, repair, sport and sales value your speed.", "আপনি কাজ করে শেখেন। ব্যবসা, মাঠের কাজ, জরুরি পরিষেবা, মেরামত, খেলা ও বিক্রিতে আপনার গতি দাম পায়।", "आप करके सीखते हैं। व्यापार, फ़ील्ड का काम, आपात सेवा, मरम्मत, खेल और बिक्री में आपकी गति की क़द्र होती है।"),
        "mind": ("Long discussions tire you. Short, clear plans keep your mind calm.", "লম্বা আলোচনা আপনাকে ক্লান্ত করে। ছোট ও স্পষ্ট পরিকল্পনায় মন শান্ত থাকে।", "लंबी चर्चा आपको थकाती है। छोटी और साफ़ योजना से मन शांत रहता है।"),
        "tip": ("Sleep one night over anything that costs a month's income.", "এক মাসের আয়ের সমান খরচের আগে এক রাত ভেবে নিন।", "एक महीने की कमाई जितने ख़र्च से पहले एक रात सोच लें।"),
    },
    "forehead:wide": {
        "work": ("You can carry several skills at once: a business beside a job, or work that joins people from many fields.", "একসঙ্গে কয়েকটি দক্ষতা সামলাতে পারেন: চাকরির পাশে ব্যবসা, বা নানা ক্ষেত্রের মানুষকে জোড়ার কাজ।", "आप एक साथ कई कौशल सँभाल सकते हैं: नौकरी के साथ व्यापार, या कई क्षेत्रों के लोगों को जोड़ने वाला काम।"),
        "mind": ("Interest spreads quickly. Choose what to leave as carefully as what to start.", "আগ্রহ দ্রুত ছড়িয়ে পড়ে। কী শুরু করবেন তার মতোই কী ছাড়বেন তাও ভেবে ঠিক করুন।", "रुचि जल्दी फैलती है। क्या शुरू करना है जितना ही सोचें कि क्या छोड़ना है।"),
        "tip": ("Keep a list of at most three running projects.", "একসঙ্গে তিনটির বেশি কাজ হাতে রাখবেন না।", "एक समय में तीन से ज़्यादा काम हाथ में न रखें।"),
    },
    "forehead:narrow": {
        "work": ("Mastery of one field suits you: technical expert, researcher, craft, music, coding or fine finishing.", "একটি ক্ষেত্রে পারদর্শিতা আপনাকে মানায়: কারিগরি বিশেষজ্ঞ, গবেষণা, কারুশিল্প, সংগীত, কোডিং বা সূক্ষ্ম কাজ।", "एक क्षेत्र में महारत आप पर जँचती है: तकनीकी विशेषज्ञ, शोध, शिल्प, संगीत, कोडिंग या बारीक काम।"),
        "mind": ("Too many demands at once upset you. Work in a quiet place and finish one thing.", "একসঙ্গে অনেক দাবি এলে অস্থির হন। নিরিবিলি জায়গায় একটি কাজ শেষ করুন।", "एक साथ कई माँगें आपको परेशान करती हैं। शांत जगह पर एक काम पूरा करें।"),
        "tip": ("Learn one thing outside your field each season.", "প্রতি ঋতুতে নিজের ক্ষেত্রের বাইরের একটি জিনিস শিখুন।", "हर मौसम में अपने क्षेत्र से बाहर की एक चीज़ सीखें।"),
    },
    "forehead:balanced": {
        "work": ("You mix thinking and doing, which makes you a good coordinator, manager or partner.", "আপনি ভাবা ও করা দুটো মেলাতে পারেন, তাই ভালো সমন্বয়ক, পরিচালক বা অংশীদার হন।", "आप सोचने और करने को मिलाते हैं, इसलिए अच्छे समन्वयक, प्रबंधक या साझेदार बनते हैं।"),
        "mind": ("Neither rushing nor over-thinking is your habit; keep that calm when others push you.", "তাড়াহুড়ো বা অতিরিক্ত ভাবনা কোনোটাই আপনার অভ্যাস নয়; অন্যেরা চাপ দিলেও এই স্থিরতা রাখুন।", "न जल्दबाज़ी, न ज़्यादा सोचना आपकी आदत है; दूसरे दबाव डालें तब भी यह स्थिरता रखें।"),
        "tip": ("Take the lead once a month where you usually assist.", "যেখানে সাধারণত সাহায্য করেন, সেখানে মাসে একবার নেতৃত্ব নিন।", "जहाँ आम तौर पर मदद करते हैं, वहाँ महीने में एक बार नेतृत्व लें।"),
    },
    # ------------------------------------------------------------ forehead lines
    "forehead_lines:smooth": {
        "mind": ("Worry does not settle on you easily, and good humour returns soon after trouble.", "দুশ্চিন্তা সহজে আপনার ওপর বসে না, কষ্টের পরেও দ্রুত হাসিখুশি ভাব ফেরে।", "चिंता आप पर आसानी से नहीं टिकती, परेशानी के बाद भी जल्दी प्रसन्नता लौट आती है।"),
        "work": ("You learn on the move, so a changing role keeps you sharper than a fixed one.", "চলতে চলতে শেখেন, তাই বাঁধা কাজের চেয়ে বদলানো দায়িত্বে বেশি তীক্ষ্ণ থাকেন।", "चलते-चलते सीखते हैं, इसलिए बँधे काम से बदलती भूमिका में ज़्यादा तेज़ रहते हैं।"),
        "tip": ("Note down lessons after each project; experience then stays with you.", "প্রতিটি কাজের পরে কী শিখলেন লিখে রাখুন, অভিজ্ঞতা তখন থেকে যায়।", "हर काम के बाद सीखी बात लिखें, तब अनुभव आपके साथ रहता है।"),
    },
    "forehead_lines:single_line": {
        "mind": ("Pressure sits in one place and you carry it alone. Tell one trusted person.", "চাপ এক জায়গায় জমে, আর আপনি একাই তা বয়ে চলেন। বিশ্বস্ত একজনকে বলুন।", "दबाव एक जगह जमता है और आप उसे अकेले ढोते हैं। किसी एक भरोसेमंद को बताएँ।"),
        "work": ("One long goal brings you further than several short ones.", "কয়েকটি ছোট লক্ষ্যের চেয়ে একটি দীর্ঘ লক্ষ্য আপনাকে বেশি দূরে নিয়ে যায়।", "कई छोटे लक्ष्यों से एक लंबा लक्ष्य आपको ज़्यादा दूर ले जाता है।"),
        "tip": ("Review your one goal on the first day of every month.", "প্রতি মাসের প্রথম দিনে আপনার মূল লক্ষ্যটি যাচাই করুন।", "हर महीने के पहले दिन अपने मुख्य लक्ष्य की जाँच करें।"),
    },
    "forehead_lines:two_lines": {
        "work": ("Advisory work, management and family business use both your judgement and your follow-through.", "পরামর্শ, ব্যবস্থাপনা ও পারিবারিক ব্যবসায় আপনার বিচারবুদ্ধি ও কাজ শেষ করার ক্ষমতা দুটোই লাগে।", "सलाह, प्रबंधन और पारिवारिक व्यवसाय में आपकी समझ और काम पूरा करने की क्षमता दोनों लगती हैं।"),
        "mind": ("Two sides of a matter argue inside you. Writing both down ends the argument sooner.", "মনের ভেতরে দুই পক্ষ তর্ক করে। দুটোই লিখে ফেললে তর্ক তাড়াতাড়ি শেষ হয়।", "मन में दो पक्ष बहस करते हैं। दोनों लिख लें तो बहस जल्दी ख़त्म होती है।"),
        "tip": ("After giving advice, let others choose.", "পরামর্শ দেওয়ার পরে সিদ্ধান্ত অন্যকে নিতে দিন।", "सलाह देने के बाद फ़ैसला दूसरे को लेने दें।"),
    },
    "forehead_lines:three_lines": {
        "work": ("Learning, office and public respect are read together here; positions of trust come to you.", "এখানে বিদ্যা, পদ ও সামাজিক সম্মান একসঙ্গে পড়া হয়; বিশ্বাসের দায়িত্ব আপনার কাছে আসে।", "यहाँ विद्या, पद और सामाजिक सम्मान साथ पढ़े जाते हैं; भरोसे की ज़िम्मेदारियाँ आपके पास आती हैं।"),
        "money": ("Wealth is read as steady rather than sudden. Long savings suit you.", "হঠাৎ নয়, ধীর ও স্থির সম্পদ ধরা হয়। দীর্ঘ মেয়াদের সঞ্চয় আপনাকে মানায়।", "धन अचानक नहीं, स्थिर माना जाता है। लंबी अवधि की बचत आप पर जँचती है।"),
        "tip": ("Use your standing to open one door for a younger person.", "নিজের সম্মান দিয়ে একজন তরুণের জন্য একটি পথ খুলে দিন।", "अपने सम्मान से किसी एक युवा के लिए एक रास्ता खोलें।"),
    },
    "forehead_lines:multi_lines": {
        "mind": ("Your mind asks questions even at night. Ten quiet minutes before sleep empties it.", "আপনার মন রাতেও প্রশ্ন করে। ঘুমের আগে দশ মিনিট চুপচাপ থাকলে তা হালকা হয়।", "आपका मन रात में भी सवाल पूछता है। सोने से पहले दस मिनट की शांति उसे हल्का करती है।"),
        "work": ("Broad experience makes you a guide, trainer or problem solver whom others call when they are stuck.", "বিচিত্র অভিজ্ঞতা আপনাকে পথপ্রদর্শক, প্রশিক্ষক বা সমস্যার সমাধানকারী করে তোলে।", "विविध अनुभव आपको मार्गदर्शक, प्रशिक्षक या समस्या सुलझाने वाला बनाता है।"),
        "tip": ("Sort worries into two lists: what I can change, and what I cannot.", "দুশ্চিন্তা দুই তালিকায় ভাগ করুন: যা বদলাতে পারি, আর যা পারি না।", "चिंताओं को दो सूचियों में बाँटें: जो बदला जा सकता है और जो नहीं।"),
    },
    # ------------------------------------------------------------ eyebrows
    "eyebrows:thick": {
        "work": ("You take charge early and work with force: leadership, police or defence, sport, politics, contracting.", "আপনি আগেভাগে দায়িত্ব নেন ও জোর দিয়ে কাজ করেন: নেতৃত্ব, পুলিশ বা প্রতিরক্ষা, খেলা, রাজনীতি, ঠিকাদারি।", "आप जल्दी कमान सँभालते हैं और ज़ोर से काम करते हैं: नेतृत्व, पुलिस या रक्षा, खेल, राजनीति, ठेकेदारी।"),
        "love": ("Your loyalty is strong and so is your will. Leave room for a different opinion at home.", "আপনার বিশ্বস্ততা যেমন প্রবল, ইচ্ছাও তেমন। ঘরে ভিন্ন মতের জায়গা রাখুন।", "आपकी वफ़ादारी जितनी मज़बूत है, इच्छा भी उतनी ही। घर में अलग राय की जगह रखें।"),
        "tip": ("Ask two questions before giving your verdict.", "রায় দেওয়ার আগে দুটি প্রশ্ন করুন।", "फ़ैसला सुनाने से पहले दो सवाल पूछें।"),
    },
    "eyebrows:thin": {
        "work": ("Tact and fine sense help in design, counselling, hospitality, reception, beauty and editing.", "সৌজন্য ও সূক্ষ্ম বোধ ডিজাইন, পরামর্শ, আতিথেয়তা, অভ্যর্থনা, সৌন্দর্য ও সম্পাদনার কাজে সাহায্য করে।", "शिष्टता और बारीक समझ डिज़ाइन, परामर्श, आतिथ्य, स्वागत, सौंदर्य और संपादन के काम में मदद करती है।"),
        "mind": ("Other people's moods enter you. Spend a little time alone after crowds.", "অন্যের মেজাজ আপনার ভেতরে ঢুকে পড়ে। ভিড়ের পরে কিছুটা সময় একা থাকুন।", "दूसरों का मिज़ाज आप पर असर करता है। भीड़ के बाद थोड़ा समय अकेले बिताएँ।"),
        "tip": ("Say your own wish first, once a day.", "দিনে একবার নিজের ইচ্ছেটা আগে বলুন।", "दिन में एक बार अपनी इच्छा पहले बताएँ।"),
    },
    "eyebrows:arched": {
        "work": ("You hold attention: stage, classroom, camera, sales, events and public speaking suit you.", "আপনি মানুষের মন ধরে রাখেন: মঞ্চ, শ্রেণিকক্ষ, ক্যামেরা, বিক্রি, অনুষ্ঠান ও বক্তৃতা আপনাকে মানায়।", "आप ध्यान बाँध लेते हैं: मंच, कक्षा, कैमरा, बिक्री, आयोजन और भाषण आप पर जँचते हैं।"),
        "love": ("Your feelings are visible, which attracts people; your doubts are visible too, so explain them kindly.", "আপনার অনুভূতি মুখে ফোটে, তাতে মানুষ টানে; সন্দেহও ফোটে, তাই নরম করে বুঝিয়ে বলুন।", "आपकी भावना चेहरे पर दिखती है, लोग खिंचते हैं; संदेह भी दिखता है, इसलिए प्यार से समझाएँ।"),
        "tip": ("Prepare facts for what you say with feeling.", "আবেগ দিয়ে যা বলবেন, তার তথ্যও তৈরি রাখুন।", "भावना से जो कहें, उसके तथ्य भी तैयार रखें।"),
    },
    "eyebrows:straight": {
        "work": ("Clear logic helps in engineering, accounts, law, science, coding and quality control.", "স্পষ্ট যুক্তি প্রকৌশল, হিসাব, আইন, বিজ্ঞান, কোডিং ও মান নিয়ন্ত্রণে সাহায্য করে।", "साफ़ तर्क इंजीनियरिंग, लेखा, कानून, विज्ञान, कोडिंग और गुणवत्ता जाँच में मदद करता है।"),
        "love": ("You are straightforward in love. Add a warm word before a hard truth.", "ভালোবাসায় আপনি সোজাসাপটা। কঠিন সত্যের আগে একটি নরম কথা রাখুন।", "प्यार में आप सीधे-सादे हैं। कड़वे सच से पहले एक मीठा शब्द रखें।"),
        "tip": ("Praise in detail, not only criticise in detail.", "শুধু ভুল নয়, ভালো দিকও খুঁটিয়ে বলুন।", "सिर्फ़ कमी नहीं, अच्छाई भी विस्तार से बताएँ।"),
    },
    "eyebrows:joined": {
        "tip": ("Before a big worry, ask one person you trust to look at it with you.", "বড় চিন্তার আগে বিশ্বাসের একজনকে সঙ্গে নিয়ে বিষয়টি দেখুন।", "बड़ी चिंता से पहले किसी भरोसेमंद व्यक्ति के साथ बात को देखें।"),
        "work": ("Deep focus suits investigation, research, planning, chess-like strategy and work done alone.", "গভীর মনোযোগ তদন্ত, গবেষণা, পরিকল্পনা, কৌশল ও একা করার কাজে মানায়।", "गहरा ध्यान जाँच, शोध, योजना, रणनीति और अकेले करने वाले काम में जँचता है।"),
        "love": ("You remember hurt for long. Settle small quarrels the same day.", "কষ্টের কথা অনেক দিন মনে রাখেন। ছোট ঝগড়া সেদিনই মিটিয়ে ফেলুন।", "चोट की बात लंबे समय तक याद रखते हैं। छोटा झगड़ा उसी दिन सुलझा लें।"),
        "mind": ("Thought turns in a circle. A walk or physical work breaks it.", "ভাবনা একই চক্রে ঘোরে। হাঁটা বা শারীরিক কাজ সেই চক্র ভাঙে।", "सोच एक ही चक्कर में घूमती है। टहलना या शारीरिक काम उसे तोड़ता है।"),
    },
    "eyebrows:long": {
        "work": ("Networks help you: partnership, public relations, community work, trade across places.", "চেনাজানা মানুষ আপনার সহায়: অংশীদারি, জনসংযোগ, সমাজসেবা, নানা জায়গায় ব্যবসা।", "जान-पहचान आपकी मदद करती है: साझेदारी, जनसंपर्क, समाज सेवा, अलग-अलग जगह व्यापार।"),
        "love": ("Brothers, sisters and old friends stay close and stand by you in need.", "ভাইবোন ও পুরোনো বন্ধুরা কাছে থাকে এবং প্রয়োজনে পাশে দাঁড়ায়।", "भाई-बहन और पुराने मित्र पास रहते हैं और ज़रूरत में साथ खड़े होते हैं।"),
        "tip": ("Do not lend more time than you can give happily.", "যতটা খুশিমনে দিতে পারেন, তার বেশি সময় কাউকে দেবেন না।", "जितना ख़ुशी से दे सकें, उससे ज़्यादा समय किसी को न दें।"),
    },
    "eyebrows:short": {
        "work": ("Independent work suits you: freelance, field sales, driving your own project, technical service.", "স্বাধীন কাজ আপনাকে মানায়: ফ্রিল্যান্স, মাঠের বিক্রি, নিজের প্রকল্প, কারিগরি পরিষেবা।", "स्वतंत्र काम आप पर जँचता है: फ़्रीलांस, फ़ील्ड बिक्री, अपना प्रोजेक्ट, तकनीकी सेवा।"),
        "love": ("Your circle is small and true. Call people before you need them.", "আপনার চেনা বৃত্ত ছোট কিন্তু খাঁটি। দরকার পড়ার আগেই মানুষের খোঁজ নিন।", "आपका दायरा छोटा पर सच्चा है। ज़रूरत पड़ने से पहले लोगों का हाल पूछें।"),
        "tip": ("Accept help once this week where you would refuse it.", "যেখানে সাহায্য ফিরিয়ে দিতেন, এই সপ্তাহে একবার সেখানে সাহায্য নিন।", "जहाँ मदद ठुकरा देते, वहाँ इस हफ़्ते एक बार मदद लें।"),
    },
    "eyebrows:balanced": {
        "work": ("Planning, managing and finishing are in proportion, so a complete job can be left to you.", "পরিকল্পনা, পরিচালনা ও শেষ করা সমান তালে চলে, তাই পুরো কাজ আপনার হাতে ছাড়া যায়।", "योजना, प्रबंधन और समापन संतुलित हैं, इसलिए पूरा काम आप पर छोड़ा जा सकता है।"),
        "love": ("Relations with brothers, sisters and friends stay even when you give them time.", "সময় দিলে ভাইবোন ও বন্ধুদের সঙ্গে সম্পর্ক সমান থাকে।", "समय दें तो भाई-बहन और मित्रों से संबंध एक-से बने रहते हैं।"),
        "tip": ("Take one bold step a year that your calm nature would avoid.", "শান্ত স্বভাবে যা এড়িয়ে যেতেন, বছরে এমন একটি সাহসী পদক্ষেপ নিন।", "शांत स्वभाव जिससे बचता, साल में ऐसा एक साहसी क़दम उठाएँ।"),
    },
    # ------------------------------------------------------------ eyes
    "eyes:large": {
        "tip": ("Wait one night before you say yes to a request made with feeling.", "আবেগের অনুরোধে হ্যাঁ বলার আগে এক রাত সময় নিন।", "भावुक अनुरोध पर हाँ कहने से पहले एक रात रुकें।"),
        "work": ("Art, music, acting, teaching, care work and anything that needs feeling and quick observation.", "শিল্প, সংগীত, অভিনয়, শিক্ষকতা, সেবা এবং যে কাজে অনুভূতি ও দ্রুত পর্যবেক্ষণ লাগে।", "कला, संगीत, अभिनय, शिक्षण, सेवा और हर वह काम जिसमें भावना और तेज़ नज़र चाहिए।"),
        "love": ("You love openly and expect the same. Your partner's quietness is not always coldness.", "আপনি মন খুলে ভালোবাসেন ও তেমনই আশা করেন। সঙ্গীর চুপ থাকা মানেই শীতলতা নয়।", "आप खुलकर प्यार करते हैं और वही चाहते हैं। साथी की चुप्पी हमेशा ठंडापन नहीं होती।"),
        "mind": ("You trust quickly. Check facts before lending money or sharing a secret.", "আপনি তাড়াতাড়ি বিশ্বাস করেন। টাকা ধার বা গোপন কথা বলার আগে যাচাই করুন।", "आप जल्दी भरोसा कर लेते हैं। पैसा उधार देने या राज़ बताने से पहले जाँच लें।"),
    },
    "eyes:narrow": {
        "work": ("Negotiation, finance, investigation, strategy and detailed technical work use your watchful calm.", "দরকষাকষি, অর্থ, তদন্ত, কৌশল ও সূক্ষ্ম কারিগরি কাজে আপনার সতর্ক স্থিরতা লাগে।", "मोलभाव, वित्त, जाँच, रणनीति और बारीक तकनीकी काम में आपकी सजग शांति काम आती है।"),
        "love": ("You choose few people and stay with them. Tell them what you feel; they cannot always guess.", "আপনি অল্প মানুষ বেছে তাদের সঙ্গেই থাকেন। কী অনুভব করেন বলুন, তারা সব সময় বুঝতে পারে না।", "आप कम लोग चुनते हैं और उन्हीं के साथ रहते हैं। क्या महसूस करते हैं बताएँ, वे हर बार समझ नहीं पाते।"),
        "tip": ("Trust one new person a little sooner than usual.", "একজন নতুন মানুষকে অন্যবারের চেয়ে একটু আগে বিশ্বাস করুন।", "किसी एक नए व्यक्ति पर सामान्य से थोड़ा जल्दी भरोसा करें।"),
    },
    "eyes:close_set": {
        "work": ("Precision work: accounts, surgery, data, jewellery, repair, proof-reading, shooting or archery.", "নিখুঁত কাজ: হিসাব, শল্যচিকিৎসা, তথ্য, গয়না, মেরামত, প্রুফ দেখা, শুটিং বা তিরন্দাজি।", "सटीक काम: लेखा, सर्जरी, डेटा, आभूषण, मरम्मत, प्रूफ़ पढ़ना, निशानेबाज़ी या तीरंदाज़ी।"),
        "mind": ("Small faults catch your eye first, your own as well. Look for one good thing before one fault.", "ছোট ত্রুটি আগে চোখে পড়ে, নিজেরও। একটি ত্রুটির আগে একটি ভালো দিক খুঁজুন।", "छोटी कमी पहले दिखती है, अपनी भी। एक कमी से पहले एक अच्छाई खोजें।"),
        "tip": ("Leave one hour a week without any plan.", "সপ্তাহে এক ঘণ্টা কোনো পরিকল্পনা ছাড়া রাখুন।", "हफ़्ते में एक घंटा बिना किसी योजना के रखें।"),
    },
    "eyes:wide_set": {
        "work": ("A wide view helps in design, travel, media, architecture, environment and starting new things.", "বিস্তৃত দৃষ্টি ডিজাইন, ভ্রমণ, গণমাধ্যম, স্থাপত্য, পরিবেশ ও নতুন কিছু শুরুর কাজে সাহায্য করে।", "व्यापक नज़र डिज़ाइन, यात्रा, मीडिया, वास्तुकला, पर्यावरण और नई शुरुआत में मदद करती है।"),
        "love": ("You need some freedom inside a relationship. Say so early, and keep the promises you do make.", "সম্পর্কের ভেতরেও আপনার কিছুটা স্বাধীনতা দরকার। শুরুতেই বলুন, আর যা কথা দেন রাখুন।", "रिश्ते में भी आपको थोड़ी आज़ादी चाहिए। शुरू में ही बताएँ और जो वचन दें, निभाएँ।"),
        "tip": ("Put a date on every plan.", "প্রতিটি পরিকল্পনার পাশে একটি তারিখ লিখুন।", "हर योजना के साथ एक तारीख़ लिखें।"),
    },
    "eyes:upturned": {
        "work": ("Ambition and optimism carry you in sales, enterprise, aviation, sport and public roles.", "উচ্চাশা ও আশাবাদ আপনাকে বিক্রি, উদ্যোগ, বিমান, খেলা ও জনসমক্ষের কাজে এগিয়ে দেয়।", "महत्वाकांक्षा और आशावाद आपको बिक्री, उद्यम, विमानन, खेल और सार्वजनिक भूमिकाओं में आगे ले जाते हैं।"),
        "love": ("Your warmth starts bonds easily. Keep giving attention after the first excitement passes.", "আপনার উষ্ণতায় সহজে সম্পর্ক শুরু হয়। প্রথম উচ্ছ্বাস কাটার পরেও মনোযোগ দিন।", "आपकी गर्मजोशी से रिश्ते आसानी से शुरू होते हैं। पहला उत्साह बीतने पर भी ध्यान देते रहें।"),
        "tip": ("Ask what could go wrong, once, before each big step.", "প্রতিটি বড় পদক্ষেপের আগে একবার ভাবুন, কী ভুল হতে পারে।", "हर बड़े क़दम से पहले एक बार सोचें कि क्या ग़लत हो सकता है।"),
    },
    "eyes:downturned": {
        "tip": ("Keep one evening a week only for yourself.", "সপ্তাহে একটি সন্ধ্যা শুধু নিজের জন্য রাখুন।", "हफ़्ते की एक शाम सिर्फ़ अपने लिए रखें।"),
        "work": ("People confide in you: counselling, medicine, social work, human resources, writing.", "মানুষ আপনাকে মনের কথা বলে: পরামর্শ, চিকিৎসা, সমাজসেবা, মানবসম্পদ, লেখালেখি।", "लोग आपको मन की बात बताते हैं: परामर्श, चिकित्सा, समाज सेवा, मानव संसाधन, लेखन।"),
        "love": ("You give care before it is asked for. Ask for the same in return; it is fair.", "চাওয়ার আগেই আপনি যত্ন দেন। বিনিময়ে নিজের জন্যও চান, সেটা ন্যায্য।", "माँगने से पहले ही आप देखभाल करते हैं। बदले में अपने लिए भी माँगें, यह उचित है।"),
        "mind": ("Sadness stays a while with you. Sunlight, music and company lift it.", "মন খারাপ কিছুদিন থেকে যায়। রোদ, গান ও সঙ্গ তা হালকা করে।", "उदासी कुछ समय रह जाती है। धूप, संगीत और साथ उसे हल्का करते हैं।"),
    },
    "eyes:uneven": {
        "work": ("Seeing two sides helps in mediation, law, writing, acting and work with different groups.", "দুই দিক দেখতে পারা মধ্যস্থতা, আইন, লেখা, অভিনয় ও নানা গোষ্ঠীর সঙ্গে কাজে সাহায্য করে।", "दोनों पहलू देख पाना मध्यस्थता, कानून, लेखन, अभिनय और अलग-अलग समूहों के काम में मदद करता है।"),
        "mind": ("One day logic leads, another day feeling. Decide big things when both agree.", "কোনো দিন যুক্তি, কোনো দিন আবেগ এগিয়ে থাকে। দুটো একমত হলে তবেই বড় সিদ্ধান্ত নিন।", "किसी दिन तर्क आगे रहता है, किसी दिन भावना। दोनों सहमत हों तभी बड़ा फ़ैसला लें।"),
        "tip": ("Show your private self to one more person.", "নিজের ভেতরের মানুষটিকে আরও একজনের কাছে খুলে ধরুন।", "अपने भीतर के रूप को एक और व्यक्ति के सामने खोलें।"),
    },
    "eyes:balanced": {
        "work": ("Steady eyes read a situation without exaggeration, useful in management, service and teaching.", "স্থির দৃষ্টি বাড়িয়ে না দেখে পরিস্থিতি বোঝে; ব্যবস্থাপনা, পরিষেবা ও শিক্ষকতায় কাজে লাগে।", "संतुलित नज़र बढ़ा-चढ़ाकर नहीं देखती; प्रबंधन, सेवा और शिक्षण में काम आती है।"),
        "love": ("You listen well and react in proportion, so people feel safe with you.", "আপনি মন দিয়ে শোনেন ও মেপে সাড়া দেন, তাই মানুষ আপনার কাছে নিরাপদ বোধ করে।", "आप ध्यान से सुनते हैं और नपी-तुली प्रतिक्रिया देते हैं, इसलिए लोग आपके साथ सुरक्षित महसूस करते हैं।"),
        "tip": ("Look people in the eye while saying what you want.", "নিজের চাওয়া বলার সময় চোখে চোখ রেখে বলুন।", "अपनी इच्छा बताते समय आँखों में देखकर कहें।"),
    },
    # ------------------------------------------------------------ nose
    "nose:long_straight": {
        "money": ("Money grows with method: steady income, written budgets and long-term assets suit you best.", "পদ্ধতি মেনে টাকা বাড়ে: স্থির আয়, লেখা বাজেট ও দীর্ঘমেয়াদি সম্পদ আপনার জন্য সবচেয়ে ভালো।", "पैसा तरीक़े से बढ़ता है: स्थिर आय, लिखित बजट और लंबी अवधि की संपत्ति आपके लिए सबसे अच्छी है।"),
        "work": ("Discipline and ambition lift you to responsible posts: finance, administration, management, law.", "শৃঙ্খলা ও উচ্চাশা আপনাকে দায়িত্বের পদে তোলে: অর্থ, প্রশাসন, ব্যবস্থাপনা, আইন।", "अनुशासन और महत्वाकांक्षा आपको ज़िम्मेदार पदों तक ले जाती है: वित्त, प्रशासन, प्रबंधन, कानून।"),
        "tip": ("Enjoy a fixed small share of what you earn, without guilt.", "আয়ের ছোট একটি নির্দিষ্ট অংশ নিশ্চিন্তে নিজের আনন্দে খরচ করুন।", "कमाई का एक छोटा तय हिस्सा बिना झिझक अपनी ख़ुशी पर ख़र्च करें।"),
    },
    "nose:long": {
        "money": ("Savings and property made over many years serve you better than quick profit.", "দ্রুত লাভের চেয়ে বহু বছরে গড়া সঞ্চয় ও সম্পত্তি আপনার বেশি কাজে আসে।", "झटपट मुनाफ़े से ज़्यादा वर्षों में बनी बचत और संपत्ति आपके काम आती है।"),
        "work": ("You rise through seniority and depth. Keep going where others change jobs every year.", "অভিজ্ঞতা ও গভীরতায় আপনি ওপরে ওঠেন। অন্যেরা বছরে বছরে কাজ বদলালেও আপনি লেগে থাকুন।", "आप अनुभव और गहराई से ऊपर उठते हैं। दूसरे हर साल काम बदलें, आप टिके रहें।"),
        "tip": ("Take one chance this year before it is fully safe.", "এ বছর একটি সুযোগ পুরো নিরাপদ হওয়ার আগেই নিন।", "इस साल एक मौक़ा पूरी तरह सुरक्षित होने से पहले ही लें।"),
    },
    "nose:short": {
        "money": ("Money comes in quick turns. Put a part away the day it arrives, before plans are made for it.", "টাকা দ্রুত আসে, দ্রুত যায়। যেদিন আসে সেদিনই একটি অংশ সরিয়ে রাখুন।", "पैसा जल्दी आता-जाता है। जिस दिन आए उसी दिन एक हिस्सा अलग रख दें।"),
        "work": ("Friendly and quick, you suit sales, events, service, entertainment and work paid by result.", "মিশুকে ও চটপটে আপনি বিক্রি, অনুষ্ঠান, পরিষেবা, বিনোদন ও ফল অনুযায়ী পারিশ্রমিকের কাজে মানান।", "मिलनसार और फुर्तीले आप बिक्री, आयोजन, सेवा, मनोरंजन और नतीजे पर मिलने वाले काम में जँचते हैं।"),
        "tip": ("Ask for your price clearly; do not lower it first.", "নিজের পারিশ্রমিক স্পষ্ট বলুন, আগে নিজে কমাবেন না।", "अपना मेहनताना साफ़ बताएँ, पहले ख़ुद कम न करें।"),
    },
    "nose:broad": {
        "tip": ("Put a fixed part of each income aside before you give or spend.", "দেওয়া বা খরচের আগে প্রতি আয়ের একটি নির্দিষ্ট অংশ সরিয়ে রাখুন।", "देने या ख़र्च करने से पहले हर आय का एक तय हिस्सा अलग रखें।"),
        "money": ("Goodwill brings you income: partnership, food, property, retail and any business built on people.", "সুনাম আপনার আয় আনে: অংশীদারি, খাদ্য, সম্পত্তি, খুচরো ও মানুষ-নির্ভর যেকোনো ব্যবসা।", "साख से आपकी आय आती है: साझेदारी, खाद्य, संपत्ति, खुदरा और लोगों पर टिका कोई भी व्यापार।"),
        "love": ("You give freely to family. Keep a written record of money lent to relatives and friends.", "পরিবারকে মন খুলে দেন। আত্মীয় ও বন্ধুকে ধার দিলে লিখে রাখুন।", "परिवार को दिल खोलकर देते हैं। रिश्तेदारों और मित्रों को उधार दें तो लिखकर रखें।"),
        "work": ("People like to work for you, so you do well as a manager, organiser or employer.", "মানুষ আপনার সঙ্গে কাজ করতে ভালোবাসে, তাই পরিচালক, সংগঠক বা নিয়োগকর্তা হিসেবে ভালো করেন।", "लोग आपके साथ काम करना पसंद करते हैं, इसलिए आप प्रबंधक, आयोजक या मालिक के रूप में अच्छा करते हैं।"),
    },
    "nose:narrow": {
        "tip": ("Set a small sum each month for something you simply enjoy.", "শুধু আনন্দের জন্য প্রতি মাসে অল্প কিছু টাকা রাখুন।", "सिर्फ़ आनंद के लिए हर महीने थोड़ी रकम रखें।"),
        "money": ("You spend with care and prefer quality. Compare less for small things and more for large ones.", "আপনি বুঝে খরচ করেন ও মান পছন্দ করেন। ছোট জিনিসে কম, বড় জিনিসে বেশি যাচাই করুন।", "आप सोच-समझकर ख़र्च करते हैं और गुणवत्ता चाहते हैं। छोटी चीज़ों में कम, बड़ी में ज़्यादा तुलना करें।"),
        "work": ("Exact, refined work suits you: audit, design, laboratory, watch or jewellery trade, editing.", "নিখুঁত ও পরিশীলিত কাজ মানায়: নিরীক্ষা, ডিজাইন, পরীক্ষাগার, ঘড়ি বা গয়না, সম্পাদনা।", "सटीक और सुरुचिपूर्ण काम जँचता है: ऑडिट, डिज़ाइन, प्रयोगशाला, घड़ी या आभूषण, संपादन।"),
        "mind": ("Criticism touches you more than you show. Rest settles you sooner than argument.", "সমালোচনা যতটা দেখান তার চেয়ে বেশি লাগে। তর্কের চেয়ে বিশ্রামে তাড়াতাড়ি শান্ত হন।", "आलोचना आपको जितना दिखाते हैं उससे ज़्यादा लगती है। बहस से जल्दी आराम आपको शांत करता है।"),
    },
    "nose:large_nostrils": {
        "money": ("Money comes and goes freely; gifts, travel and comfort take a large share. Automatic saving protects you.", "টাকা সহজে আসে ও যায়; উপহার, ভ্রমণ ও আরামে অনেকটা খরচ হয়। নিজে থেকে কেটে নেওয়া সঞ্চয় আপনাকে বাঁচাবে।", "पैसा खुलकर आता-जाता है; उपहार, यात्रा और आराम में बड़ा हिस्सा जाता है। अपने-आप कटने वाली बचत आपको बचाएगी।"),
        "work": ("Confidence and risk-taking help in enterprise and trading of goods; test a small batch first.", "আত্মবিশ্বাস ও ঝুঁকি নেওয়ার ক্ষমতা উদ্যোগ ও পণ্যের ব্যবসায় সাহায্য করে; আগে অল্প দিয়ে পরীক্ষা করুন।", "आत्मविश्वास और जोखिम उठाना उद्यम और माल के व्यापार में मदद करते हैं; पहले थोड़े से परखें।"),
        "tip": ("Wait two days before any purchase you did not plan.", "পরিকল্পনার বাইরে কিছু কেনার আগে দুই দিন অপেক্ষা করুন।", "बिना योजना की ख़रीद से पहले दो दिन रुकें।"),
    },
    "nose:small_nostrils": {
        "money": ("You keep what you earn and reach security early. A very careful hand can also miss growth.", "যা আয় করেন তা রাখতে পারেন, নিরাপত্তা আগে আসে। তবে অতি সাবধানে বৃদ্ধির সুযোগও হারাতে পারেন।", "जो कमाते हैं उसे रख पाते हैं, सुरक्षा जल्दी आती है। पर बहुत सावधानी से बढ़त का मौक़ा भी छूट सकता है।"),
        "love": ("Share a little more, of money and of worry; people close to you wish to be included.", "টাকা ও চিন্তা দুটোই একটু বেশি ভাগ করুন; কাছের মানুষ পাশে থাকতে চায়।", "पैसा और चिंता दोनों थोड़ा ज़्यादा बाँटें; अपने लोग साथ रहना चाहते हैं।"),
        "tip": ("Learn about one safe way for savings to grow, from a qualified adviser.", "সঞ্চয় বাড়ানোর একটি নিরাপদ উপায় যোগ্য পরামর্শদাতার কাছে জেনে নিন।", "बचत बढ़ाने का एक सुरक्षित तरीक़ा किसी योग्य सलाहकार से समझें।"),
    },
    "nose:deviated": {
        "tip": ("Plan the month on your lowest income, not on your best one.", "সবচেয়ে ভালো মাস নয়, সবচেয়ে কম আয়ের মাস ধরে খরচ ঠিক করুন।", "सबसे अच्छे नहीं, सबसे कम आय वाले महीने को मानकर ख़र्च तय करें।"),
        "money": ("Income moves in waves. In good months save for the thin ones, and avoid fixed heavy instalments.", "আয় ঢেউয়ের মতো ওঠানামা করে। ভালো মাসে কম আয়ের মাসের জন্য রাখুন, ভারী কিস্তি এড়ান।", "आय लहरों में चलती है। अच्छे महीनों में कमज़ोर महीनों के लिए बचाएँ और भारी किस्तों से बचें।"),
        "work": ("Change of direction has taught you more than a straight road would. Use that experience openly.", "পথ বদলে আপনি সোজা রাস্তার চেয়ে বেশি শিখেছেন। সেই অভিজ্ঞতা খোলাখুলি কাজে লাগান।", "रास्ता बदलने से आपने सीधी राह से ज़्यादा सीखा है। उस अनुभव को खुलकर काम में लाएँ।"),
        "mind": ("When you feel stuck, change one small routine first, not the whole plan.", "আটকে গেছেন মনে হলে পুরো পরিকল্পনা নয়, আগে একটি ছোট অভ্যাস বদলান।", "अटका हुआ लगे तो पूरी योजना नहीं, पहले एक छोटी आदत बदलें।"),
    },
    "nose:flat": {
        "money": ("Steady labour brings your money; quick schemes do not suit you. Regular small deposits work best.", "ধারাবাহিক পরিশ্রমে আপনার টাকা আসে; চটজলদি প্রকল্প মানায় না। নিয়মিত অল্প জমা সবচেয়ে ভালো।", "लगातार मेहनत से आपका पैसा आता है; झटपट योजनाएँ नहीं जँचतीं। नियमित छोटी जमा सबसे अच्छी है।"),
        "work": ("Practical and even-tempered, you are valued in teams, service, craft, farming and local trade.", "বাস্তববাদী ও শান্ত মেজাজের আপনি দল, পরিষেবা, কারুশিল্প, কৃষি ও স্থানীয় ব্যবসায় দাম পান।", "व्यावहारिक और शांत स्वभाव के आप टीम, सेवा, शिल्प, खेती और स्थानीय व्यापार में क़द्र पाते हैं।"),
        "tip": ("Speak about your own work once in each meeting.", "প্রতিটি বৈঠকে একবার নিজের কাজের কথা বলুন।", "हर बैठक में एक बार अपने काम की बात रखें।"),
    },
    "nose:balanced": {
        "money": ("Earning and spending stay in proportion. A yearly review is enough to keep you safe.", "আয় ও ব্যয় সমান তালে থাকে। বছরে একবার হিসাব দেখলেই নিরাপদ থাকবেন।", "कमाई और ख़र्च संतुलित रहते हैं। साल में एक बार हिसाब देखना आपको सुरक्षित रखता है।"),
        "work": ("You handle money, people and feelings evenly, so mixed responsibility can be given to you.", "টাকা, মানুষ ও আবেগ আপনি সমানভাবে সামলান, তাই মিশ্র দায়িত্ব দেওয়া যায়।", "आप पैसा, लोग और भावनाएँ बराबर सँभालते हैं, इसलिए मिली-जुली ज़िम्मेदारी दी जा सकती है।"),
        "tip": ("Set one larger money goal; steady people often aim too low.", "একটি বড় অর্থলক্ষ্য ঠিক করুন; স্থির মানুষ অনেক সময় ছোট লক্ষ্য রাখেন।", "एक बड़ा आर्थिक लक्ष्य रखें; स्थिर लोग अक्सर छोटा लक्ष्य रखते हैं।"),
    },
    # ------------------------------------------------------------ lips
    "lips:full": {
        "love": ("Affection flows from you in words, touch and food. You need the same warmth back to feel secure.", "কথায়, স্পর্শে, রান্নায় আপনার স্নেহ ঝরে। নিশ্চিন্ত থাকতে আপনারও তেমন উষ্ণতা চাই।", "शब्द, स्पर्श और भोजन में आपका स्नेह झलकता है। निश्चिंत रहने के लिए आपको भी वही गर्मजोशी चाहिए।"),
        "work": ("Your speech persuades: performance, sales, teaching, hospitality, food and public contact.", "আপনার কথা মানুষকে টানে: মঞ্চ, বিক্রি, শিক্ষকতা, আতিথেয়তা, খাদ্য ও জনসংযোগ।", "आपकी बातें मनाती हैं: मंच, बिक्री, शिक्षण, आतिथ्य, खाद्य और जनसंपर्क।"),
        "tip": ("Promise a little less and deliver a little more.", "একটু কম কথা দিন, একটু বেশি করে দেখান।", "थोड़ा कम वादा करें, थोड़ा ज़्यादा निभाएँ।"),
    },
    "lips:thin": {
        "tip": ("Say one kind thing aloud each day instead of only thinking it.", "ভালো কথাটি শুধু মনে না রেখে রোজ একবার মুখে বলুন।", "अच्छी बात सिर्फ़ मन में न रखें, रोज़ एक बार बोलकर कहें।"),
        "love": ("You take time to trust and love quietly. Short, regular words of affection mean a lot to your partner.", "বিশ্বাস করতে সময় নেন, ভালোবাসেন নীরবে। নিয়মিত ছোট ছোট ভালোবাসার কথা সঙ্গীর কাছে অনেক।", "भरोसा करने में समय लेते हैं और चुपचाप प्यार करते हैं। नियमित छोटे-छोटे प्यार भरे शब्द साथी के लिए बहुत हैं।"),
        "work": ("Discretion makes you fit for legal, financial, medical, administrative and confidential work.", "গোপনীয়তা রাখতে পারেন বলে আইন, অর্থ, চিকিৎসা, প্রশাসন ও গোপন দায়িত্বে মানান।", "गोपनीयता रख पाने से आप कानून, वित्त, चिकित्सा, प्रशासन और गोपनीय काम के योग्य हैं।"),
        "mind": ("Feelings kept inside turn into tightness of jaw and shoulders. Speak or write them out.", "চেপে রাখা আবেগ চোয়াল ও কাঁধে টান হয়ে জমে। বলে ফেলুন বা লিখে ফেলুন।", "दबी भावना जबड़े और कंधों में तनाव बन जाती है। बोलें या लिख डालें।"),
    },
    "lips:upturned": {
        "love": ("People feel better near you, and new friendships begin easily.", "আপনার কাছে এলে মানুষের মন ভালো হয়, নতুন বন্ধুত্ব সহজে গড়ে ওঠে।", "आपके पास लोगों का मन अच्छा होता है और नई दोस्ती आसानी से बनती है।"),
        "work": ("Good manner opens doors for you in service, sales, media, travel and front-office work.", "ভালো ব্যবহার পরিষেবা, বিক্রি, গণমাধ্যম, ভ্রমণ ও অভ্যর্থনার কাজে আপনার পথ খোলে।", "अच्छा व्यवहार सेवा, बिक्री, मीडिया, यात्रा और फ्रंट ऑफ़िस के काम में आपके रास्ते खोलता है।"),
        "tip": ("Tell someone when you are not fine; a cheerful face hides it.", "মন ভালো না থাকলে কাউকে জানান; হাসিমুখে তা ঢাকা পড়ে যায়।", "जब मन ठीक न हो तो किसी को बताएँ; हँसता चेहरा उसे छिपा लेता है।"),
    },
    "lips:downturned": {
        "tip": ("At night, write down one thing that went right today.", "রাতে লিখুন, আজ কোন একটি কাজ ভালো হলো।", "रात को लिखें कि आज कौन सी एक बात अच्छी हुई।"),
        "love": ("Your affection is sincere but looks serious. A smile at the door changes the evening at home.", "আপনার ভালোবাসা খাঁটি, তবে গম্ভীর দেখায়। দরজায় একটু হাসি ঘরের সন্ধ্যা বদলে দেয়।", "आपका प्यार सच्चा है पर गंभीर दिखता है। दरवाज़े पर एक मुस्कान घर की शाम बदल देती है।"),
        "work": ("Serious roles trust you: audit, safety, law, medicine, quality, judging and administration.", "গুরুতর দায়িত্বে মানুষ আপনাকে ভরসা করে: নিরীক্ষা, নিরাপত্তা, আইন, চিকিৎসা, মান, বিচার ও প্রশাসন।", "गंभीर भूमिकाओं में आप पर भरोसा होता है: ऑडिट, सुरक्षा, कानून, चिकित्सा, गुणवत्ता, निर्णय और प्रशासन।"),
        "mind": ("You think of the problem first. Each night name three things that went well.", "আপনি আগে সমস্যাটাই দেখেন। প্রতি রাতে তিনটি ভালো ঘটনার কথা মনে করুন।", "आप पहले समस्या देखते हैं। हर रात तीन अच्छी बातें याद करें।"),
    },
    "lips:uneven": {
        "love": ("What you mean and what others hear can differ. Say important things twice, in simple words.", "আপনি যা বোঝান আর অন্যে যা শোনে, আলাদা হতে পারে। জরুরি কথা সহজ ভাষায় দুবার বলুন।", "आप जो कहना चाहते हैं और दूसरे जो सुनते हैं, अलग हो सकता है। ज़रूरी बात सरल शब्दों में दो बार कहें।"),
        "work": ("Wit helps in writing, advertising, debate, comedy, law and any field that needs a new angle.", "রসবোধ লেখা, বিজ্ঞাপন, বিতর্ক, কৌতুক, আইন ও নতুন দৃষ্টিকোণের কাজে সাহায্য করে।", "हाज़िरजवाबी लेखन, विज्ञापन, वाद-विवाद, हास्य, कानून और नए नज़रिये वाले काम में मदद करती है।"),
        "tip": ("Check that a joke is received as one.", "রসিকতাকে সবাই রসিকতা হিসেবেই নিল কি না দেখে নিন।", "देख लें कि मज़ाक को मज़ाक ही समझा गया।"),
    },
    "lips:balanced": {
        "love": ("You talk and listen in equal measure, which is the best base for a long relationship.", "আপনি সমান পরিমাণে বলেন ও শোনেন; দীর্ঘ সম্পর্কের এটাই সেরা ভিত্তি।", "आप बराबर बोलते और सुनते हैं; लंबे रिश्ते की यही सबसे अच्छी नींव है।"),
        "work": ("Clear speech without excess suits coordination, teaching, customer care and leadership of small teams.", "বাড়তি কথা ছাড়া স্পষ্ট বলা সমন্বয়, শিক্ষকতা, গ্রাহক সেবা ও ছোট দলের নেতৃত্বে মানায়।", "बिना अतिशयोक्ति के साफ़ बोलना समन्वय, शिक्षण, ग्राहक सेवा और छोटी टीम के नेतृत्व में जँचता है।"),
        "tip": ("Bring up a hard subject early, while it is still small.", "কঠিন প্রসঙ্গ ছোট থাকতেই তুলে ফেলুন।", "कठिन विषय तब उठाएँ जब वह अभी छोटा हो।"),
    },
    # ------------------------------------------------------------ chin
    "chin:square": {
        "tip": ("In one talk this week, let the other person's way be tried first.", "এ সপ্তাহে একবার অন্যের পথটি আগে পরখ করতে দিন।", "इस हफ़्ते एक बार दूसरे का तरीका पहले आज़माने दें।"),
        "work": ("Endurance is your capital: long projects, command, law, land, industry and rebuilding what failed.", "সহনশক্তিই আপনার মূলধন: দীর্ঘ প্রকল্প, নেতৃত্ব, আইন, জমি, শিল্প ও ভেঙে পড়া কাজ নতুন করে গড়া।", "सहनशक्ति आपकी पूँजी है: लंबे प्रोजेक्ट, नेतृत्व, कानून, ज़मीन, उद्योग और बिगड़े काम को फिर खड़ा करना।"),
        "money": ("Later life is read as secure, with property and support built by your own effort.", "শেষ জীবন সুরক্ষিত ধরা হয়, নিজের চেষ্টায় গড়া সম্পত্তি ও সহায়তা নিয়ে।", "बाद का जीवन सुरक्षित माना जाता है, अपनी मेहनत से बनी संपत्ति और सहारे के साथ।"),
        "love": ("You stay through hard times. Learn to say sorry first; it does not weaken you.", "কঠিন সময়েও আপনি পাশে থাকেন। আগে দুঃখিত বলতে শিখুন, তাতে আপনি ছোট হন না।", "कठिन समय में भी आप साथ रहते हैं। पहले माफ़ी माँगना सीखें, इससे आप छोटे नहीं होते।"),
    },
    "chin:pointed": {
        "tip": ("Fix a finishing date for one task and tell someone about it.", "একটি কাজ শেষের দিন ঠিক করে কাউকে জানিয়ে রাখুন।", "एक काम पूरा करने की तारीख़ तय करें और किसी को बता दें।"),
        "work": ("Fine taste and quick perception suit art, fashion, writing, diplomacy, beauty and design.", "সূক্ষ্ম রুচি ও দ্রুত বোধ শিল্প, ফ্যাশন, লেখা, কূটনীতি, সৌন্দর্য ও ডিজাইনে মানায়।", "बारीक रुचि और तेज़ समझ कला, फ़ैशन, लेखन, कूटनीति, सौंदर्य और डिज़ाइन में जँचती है।"),
        "love": ("You want attention and gentleness. Tell your partner what you need instead of testing them.", "আপনি মনোযোগ ও কোমলতা চান। সঙ্গীকে পরীক্ষা না করে কী দরকার বলুন।", "आप ध्यान और कोमलता चाहते हैं। साथी को परखने के बजाय बताएँ कि क्या चाहिए।"),
        "mind": ("Long pressure drains you. Work in short, strong stretches with rest between.", "দীর্ঘ চাপ আপনাকে ক্লান্ত করে। অল্প সময় জোর দিয়ে কাজ করে মাঝে বিশ্রাম নিন।", "लंबा दबाव आपको थका देता है। थोड़ी देर ज़ोर से काम करें और बीच में आराम लें।"),
    },
    "chin:balanced": {
        "work": ("Firm enough to finish, flexible enough to change course: you fit team leadership and family enterprise.", "শেষ করার মতো দৃঢ়, পথ বদলানোর মতো নমনীয়: দলনেতা ও পারিবারিক উদ্যোগে মানান।", "पूरा करने जितने दृढ़, रास्ता बदलने जितने लचीले: आप टीम नेतृत्व और पारिवारिक उद्यम में जँचते हैं।"),
        "love": ("Home gives you strength, and you give it calm in return.", "ঘর আপনাকে শক্তি দেয়, আর আপনি ঘরকে দেন শান্তি।", "घर आपको शक्ति देता है और बदले में आप घर को शांति देते हैं।"),
        "tip": ("Keep one promise to yourself as strictly as one to others.", "অন্যকে দেওয়া কথার মতোই নিজেকে দেওয়া একটি কথা কড়াভাবে রাখুন।", "दूसरों को दिए वचन की तरह ख़ुद से किया एक वादा भी सख़्ती से निभाएँ।"),
    },
    # ------------------------------------------------------------ cheeks
    "cheeks:high": {
        "work": ("Authority comes to you quietly: management, government, medicine, stage or being the face of a group.", "কর্তৃত্ব নীরবে আপনার কাছে আসে: ব্যবস্থাপনা, সরকারি কাজ, চিকিৎসা, মঞ্চ বা কোনো দলের মুখ হওয়া।", "अधिकार चुपचाप आपके पास आता है: प्रबंधन, सरकारी काम, चिकित्सा, मंच या किसी समूह का चेहरा बनना।"),
        "love": ("You are admired before you are known. Let people see the softer side sooner.", "মানুষ চেনার আগেই আপনাকে সমীহ করে। কোমল দিকটা একটু আগে দেখান।", "लोग जानने से पहले ही आपका सम्मान करते हैं। अपना कोमल पक्ष थोड़ा जल्दी दिखाएँ।"),
        "tip": ("Thank the people behind your success by name.", "সাফল্যের পেছনের মানুষদের নাম ধরে ধন্যবাদ দিন।", "सफलता के पीछे के लोगों को नाम लेकर धन्यवाद दें।"),
    },
    "cheeks:full": {
        "tip": ("Before helping others, check that your own work of the day is done.", "অন্যকে সাহায্যের আগে দেখুন নিজের দিনের কাজ শেষ হয়েছে কি না।", "दूसरों की मदद से पहले देखें कि अपना आज का काम पूरा हुआ या नहीं।"),
        "love": ("You make a home warm, and elders and children both come to you.", "আপনি ঘরকে উষ্ণ রাখেন; বড়রা ও ছোটরা দুজনেই আপনার কাছে আসে।", "आप घर को स्नेह से भरते हैं; बड़े और बच्चे दोनों आपके पास आते हैं।"),
        "money": ("Plenty is read here: food, support and help at the right time. Share it, but keep a reserve.", "এখানে প্রাচুর্য পড়া হয়: খাদ্য, সহায়তা ও ঠিক সময়ে সাহায্য। ভাগ করুন, তবে কিছু রেখে দিন।", "यहाँ बरकत पढ़ी जाती है: अन्न, सहारा और सही समय पर मदद। बाँटें, पर कुछ बचाकर रखें।"),
        "mind": ("You soothe yourself with food and rest. Keep meals simple in stressful weeks.", "মন ভালো করতে খাবার ও আরামের দিকে যান। চাপের সপ্তাহে খাবার সাদাসিধে রাখুন।", "मन बहलाने को आप भोजन और आराम की ओर जाते हैं। तनाव वाले हफ़्तों में खाना सादा रखें।"),
    },
    "cheeks:hollow": {
        "tip": ("Eat one meal a day with company and without a phone.", "রোজ একবেলা কারও সঙ্গে, ফোন ছাড়া খান।", "रोज़ एक समय का भोजन किसी के साथ और बिना फ़ोन के करें।"),
        "work": ("You work past the point where others stop: research, endurance sport, writing, spiritual or creative work.", "অন্যেরা যেখানে থামে আপনি তার পরেও এগোন: গবেষণা, সহনশীলতার খেলা, লেখা, আধ্যাত্মিক বা সৃজনশীল কাজ।", "जहाँ दूसरे रुकते हैं आप उससे आगे जाते हैं: शोध, सहनशक्ति वाले खेल, लेखन, आध्यात्मिक या रचनात्मक काम।"),
        "mind": ("You forget to eat and rest when absorbed. Fixed meal times protect your strength.", "কাজে ডুবলে খাওয়া ও বিশ্রাম ভুলে যান। নির্দিষ্ট সময়ে খাওয়া শক্তি রক্ষা করে।", "काम में डूबकर खाना और आराम भूल जाते हैं। तय समय पर भोजन आपकी शक्ति बचाता है।"),
        "love": ("Few know how much you care. Give time, not only results.", "আপনি কতটা ভাবেন, অল্প মানুষই জানে। শুধু ফল নয়, সময়ও দিন।", "आप कितनी परवाह करते हैं, कम लोग जानते हैं। सिर्फ़ नतीजे नहीं, समय भी दें।"),
    },
    "cheeks:balanced": {
        "love": ("Relations stay smooth because you neither crowd people nor leave them alone.", "আপনি মানুষকে ঘিরেও ধরেন না, একাও ছাড়েন না, তাই সম্পর্ক মসৃণ থাকে।", "आप न लोगों को घेरते हैं, न अकेला छोड़ते हैं, इसलिए संबंध सहज रहते हैं।"),
        "work": ("You fit into most teams and keep good terms with seniors and juniors alike.", "বেশির ভাগ দলেই মানিয়ে যান, ওপর-নিচ সবার সঙ্গে সুসম্পর্ক রাখেন।", "ज़्यादातर टीमों में ढल जाते हैं और वरिष्ठ-कनिष्ठ सबसे अच्छे संबंध रखते हैं।"),
        "tip": ("Let one group know you as a leader, not only as a friend.", "অন্তত একটি দলে শুধু বন্ধু নয়, নেতা হিসেবেও পরিচিত হন।", "कम से कम एक समूह में सिर्फ़ मित्र नहीं, नेता के रूप में भी पहचाने जाएँ।"),
    },
}
