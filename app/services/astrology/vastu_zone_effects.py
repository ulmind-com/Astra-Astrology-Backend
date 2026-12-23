"""What a room or object does in each of the 16 zones, per the client's Vastu rules.

Source: the client's Vastu resource `vastu-a0df3a72402320df` ("Room Zones Effect" tables,
pages 31-115), which reads each placement through all sixteen zones. Following the client's
licensing instruction, only the rules are taken: every sentence here is written fresh, in
English, Bengali and Hindi.

Each cell is (verdict, en, bn, hi). Verdicts:
    best     the zone the rule recommends for this placement
    good     a positive or permitted zone
    neutral  workable, or good only for a particular person or purpose
    avoid    the rule warns against it
A zone the source does not speak about is left out; callers fall back to the room rules.
"""

from __future__ import annotations

Cell = tuple[str, str, str, str]

ZONE_EFFECTS: dict[str, dict[str, Cell]] = {
    # ------------------------------------------------------------------ bedroom (pp. 31-32)
    "bedroom": {
        "E": (
            "good",
            "Draws the sleeper out socially; suits anyone aiming for public life or politics.",
            "ঘুমন্ত ব্যক্তিকে সামাজিক করে তোলে; জনজীবন বা রাজনীতিতে যেতে চাইলে উপযুক্ত।",
            "सोने वाले को सामाजिक बनाता है; सार्वजनिक जीवन या राजनीति के इच्छुक के लिए उपयुक्त।",
        ),
        "ENE": (
            "good",
            "Brings joy and a sense of purpose and stops brooding over the past; ideal for elders.",
            "আনন্দ ও জীবনের অর্থবোধ আনে, অতীত নিয়ে দুশ্চিন্তা কমায়; বয়স্কদের জন্য আদর্শ।",
            "आनंद और जीवन का अर्थ देता है, अतीत की चिंता घटाता है; बुज़ुर्गों के लिए आदर्श।",
        ),
        "ESE": (
            "avoid",
            "Causes anxiety and over-analysis; relationships strain and blood pressure rises.",
            "দুশ্চিন্তা ও অতিরিক্ত বিশ্লেষণ বাড়ায়; সম্পর্কে টান ও উচ্চ রক্তচাপ দেখা দেয়।",
            "चिंता और अति-विश्लेषण बढ़ाता है; रिश्तों में तनाव और उच्च रक्तचाप होता है।",
        ),
        "NE": (
            "avoid",
            "A firm no: the mind grows restless and irritable and memory weakens. The rule says this bedroom cannot be remedied and should not be used.",
            "একেবারে নিষেধ: মন অস্থির ও খিটখিটে হয়, স্মৃতিশক্তি কমে। নিয়ম অনুযায়ী এর প্রতিকার হয় না, ঘরটি শোবার জন্য ব্যবহার করবেন না।",
            "बिल्कुल वर्जित: मन अशांत और चिड़चिड़ा होता है, स्मृति कमज़ोर होती है। नियम के अनुसार इसका उपाय नहीं, इसे शयन के लिए उपयोग न करें।",
        ),
        "NNE": (
            "neutral",
            "Allowed with caution: it lowers immunity and brings coughs, though a sick person may rest here for a while.",
            "সাবধানে চলে: রোগপ্রতিরোধ ক্ষমতা কমায় ও কাশি আনে; তবে অসুস্থ ব্যক্তি সাময়িক এখানে থাকতে পারেন।",
            "सावधानी से चलता है: रोग-प्रतिरोधक क्षमता घटाता है और खाँसी लाता है; बीमार व्यक्ति कुछ समय यहाँ रह सकता है।",
        ),
        "NNW": (
            "good",
            "Good for newly-weds or those about to marry; children under 10-12 should not sleep here regularly.",
            "নবদম্পতি বা শীঘ্র বিয়ে হবে এমনদের জন্য ভালো; ১০-১২ বছরের কম বয়সী শিশু এখানে নিয়মিত শোবে না।",
            "नवविवाहितों या जल्द विवाह वालों के लिए अच्छा; 10-12 वर्ष से छोटे बच्चे यहाँ नियमित न सोएँ।",
        ),
        "N": (
            "good",
            "A boon for career: the occupant is rarely without work and earns well, with only minor sleep trouble.",
            "কেরিয়ারের জন্য আশীর্বাদ: বাসিন্দা কাজ ছাড়া থাকেন না, ভালো আয় হয়; ঘুমে সামান্য সমস্যা থাকতে পারে।",
            "करियर के लिए वरदान: व्यक्ति बेरोज़गार नहीं रहता, अच्छी कमाई होती है; नींद में हल्की परेशानी हो सकती है।",
        ),
        "NW": (
            "good",
            "Makes a skilled negotiator and helps when bank loans, funding or backing are needed.",
            "দক্ষ আলোচক করে তোলে; ব্যাংক ঋণ, তহবিল বা আর্থিক সহায়তা পেতে সাহায্য করে।",
            "कुशल वार्ताकार बनाता है; बैंक ऋण, फ़ंडिंग या आर्थिक सहायता पाने में मदद करता है।",
        ),
        "SE": (
            "avoid",
            "The fire zone makes the sleeper aggressive and short-tempered and sharpens the craving for money.",
            "অগ্নি জোন ঘুমন্ত ব্যক্তিকে আক্রমণাত্মক ও বদমেজাজি করে, টাকার লোভ বাড়ায়।",
            "अग्नि ज़ोन सोने वाले को आक्रामक और गुस्सैल बनाता है, धन की लालसा बढ़ाता है।",
        ),
        "S": (
            "best",
            "The place for a peaceful life and a calm, relaxed mind.",
            "শান্ত জীবন ও স্থির, নিশ্চিন্ত মনের জন্য উপযুক্ত স্থান।",
            "शांत जीवन और स्थिर, निश्चिंत मन के लिए उपयुक्त स्थान।",
        ),
        "SSE": (
            "good",
            "Builds strong mental and physical strength.",
            "মানসিক ও শারীরিক শক্তি বাড়ায়।",
            "मानसिक और शारीरिक शक्ति बढ़ाता है।",
        ),
        "SSW": (
            "avoid",
            "Drains vitality and the reward for effort; stomach trouble and poor digestion follow. Stop sleeping here.",
            "জীবনীশক্তি ও পরিশ্রমের ফল কমে যায়; পেটের সমস্যা ও হজমের গোলমাল হয়। এখানে শোয়া বন্ধ করুন।",
            "जीवनशक्ति और मेहनत का फल घटता है; पेट की समस्या और अपच होती है। यहाँ सोना बंद करें।",
        ),
        "SW": (
            "best",
            "The occupant keeps gaining and sharpening skills and is a caring family person.",
            "বাসিন্দা নতুন দক্ষতা অর্জন করেন ও পুরনো দক্ষতা শাণিত করেন; পরিবারের প্রতি যত্নশীল হন।",
            "व्यक्ति नए कौशल सीखता और पुराने निखारता है; परिवार का ध्यान रखने वाला होता है।",
        ),
        "W": (
            "good",
            "The zone of all-round gains: good for money and success in every field.",
            "সর্বাঙ্গীণ লাভের জোন: অর্থ ও সব ক্ষেত্রে সাফল্যের জন্য ভালো।",
            "सर्वांगीण लाभ का ज़ोन: धन और हर क्षेत्र में सफलता के लिए अच्छा।",
        ),
        "WNW": (
            "avoid",
            "A room one retreats to when upset; constipation, fistula and fissures follow. Stop using it as a bedroom.",
            "মন খারাপ হলে মানুষ এখানে আশ্রয় নেয়; কোষ্ঠকাঠিন্য, ফিস্টুলা ও ফিশার হয়। শোবার ঘর হিসেবে ব্যবহার বন্ধ করুন।",
            "मन खराब होने पर व्यक्ति यहाँ छिपता है; कब्ज़, फ़िस्टुला और फ़िशर होते हैं। इसे शयनकक्ष न बनाएँ।",
        ),
        "WSW": (
            "neutral",
            "Suits someone willing to take risks in the share market.",
            "শেয়ার বাজারে ঝুঁকি নিতে ইচ্ছুক ব্যক্তির জন্য উপযুক্ত।",
            "शेयर बाज़ार में जोखिम लेने वाले व्यक्ति के लिए उपयुक्त।",
        ),
    },
    # ------------------------------------------------------------------ drawing room (pp. 34-35)
    "drawing-room": {
        "E": (
            "best",
            "The ideal zone: understanding grows between those who meet here and the bonds formed last.",
            "আদর্শ জোন: এখানে যাঁরা মেলেন তাঁদের বোঝাপড়া বাড়ে, গড়ে ওঠা সম্পর্ক টেকসই হয়।",
            "आदर्श ज़ोन: यहाँ मिलने वालों में समझ बढ़ती है और बने रिश्ते टिकाऊ होते हैं।",
        ),
        "ENE": (
            "good",
            "Guests are entertained well and family get-togethers are enjoyed.",
            "অতিথি আপ্যায়ন ভালো হয়, পারিবারিক আড্ডা আনন্দময় হয়।",
            "मेहमानों का सत्कार अच्छा होता है, पारिवारिक मेल-जोल आनंददायक होता है।",
        ),
        "ESE": (
            "avoid",
            "The churning zone: discussions here go round in circles and reach no useful end.",
            "মন্থনের জোন: এখানে আলোচনা ঘুরপাক খায়, কোনো কাজের সিদ্ধান্তে পৌঁছায় না।",
            "मंथन का ज़ोन: यहाँ चर्चा घूमती रहती है, किसी उपयोगी निष्कर्ष पर नहीं पहुँचती।",
        ),
        "NE": (
            "neutral",
            "Talk turns to religion and the household draws closer to spiritual people.",
            "আলোচনা ধর্মের দিকে ঝোঁকে, পরিবার আধ্যাত্মিক মানুষের সংস্পর্শে আসে।",
            "चर्चा धर्म की ओर झुकती है, परिवार आध्यात्मिक लोगों के संपर्क में आता है।",
        ),
        "NNE": (
            "good",
            "Visitors bring useful advice on health.",
            "অতিথিরা স্বাস্থ্য নিয়ে কাজের পরামর্শ দেন।",
            "मेहमान स्वास्थ्य पर उपयोगी सलाह देते हैं।",
        ),
        "NNW": (
            "neutral",
            "The family keeps meeting and helping others without gaining money, though they enjoy the conversations.",
            "পরিবার অন্যদের সঙ্গে মেলামেশা ও সাহায্য করে, নিজেদের আর্থিক লাভ হয় না; তবে আলোচনা উপভোগ করে।",
            "परिवार दूसरों से मिलता और मदद करता है पर खुद को आर्थिक लाभ नहीं होता; हाँ, बातचीत का आनंद मिलता है।",
        ),
        "N": (
            "best",
            "Discussions here open sudden new opportunities to earn, drawing on everyone's skills.",
            "এখানে আলোচনায় হঠাৎ আয়ের নতুন সুযোগ খোলে, সবার দক্ষতা কাজে লাগে।",
            "यहाँ की चर्चा से अचानक कमाई के नए अवसर खुलते हैं, सबके कौशल काम आते हैं।",
        ),
        "NW": (
            "good",
            "Negotiations go the household's way; visitors find it hard to refuse a request made here.",
            "দরকষাকষি পরিবারের পক্ষে যায়; এখানে কিছু চাইলে অতিথিরা না বলতে পারেন না।",
            "मोल-भाव परिवार के पक्ष में जाता है; यहाँ कुछ माँगने पर मेहमान मना नहीं कर पाते।",
        ),
        "SE": (
            "neutral",
            "Meetings give results, but the talk is seldom peaceful.",
            "বৈঠক ফলপ্রসূ হয়, কিন্তু আলোচনা প্রায়ই উত্তপ্ত হয়।",
            "बैठक का परिणाम मिलता है, पर चर्चा अक्सर गरम होती है।",
        ),
        "S": (
            "good",
            "Meetings here are more relaxed.",
            "এখানে বৈঠক বেশি স্বচ্ছন্দ ও নিশ্চিন্ত হয়।",
            "यहाँ बैठकें अधिक सहज और निश्चिंत होती हैं।",
        ),
        "SSE": (
            "good",
            "Meetings end in agreement, conducted calmly and graciously.",
            "বৈঠক শান্ত ও সৌজন্যপূর্ণভাবে হয়ে সমঝোতায় শেষ হয়।",
            "बैठक शांति और शालीनता से होकर सहमति पर ख़त्म होती है।",
        ),
        "SSW": (
            "avoid",
            "The disposal zone: a drawing room here brings financial losses.",
            "বিসর্জনের জোন: এখানে বসার ঘর আর্থিক ক্ষতি আনে।",
            "विसर्जन का ज़ोन: यहाँ बैठक आर्थिक हानि लाती है।",
        ),
        "SW": (
            "neutral",
            "Talk centres on family, ancestors and stability; anger, jealousy and heart swelling are warned of.",
            "আলোচনা পরিবার, পূর্বপুরুষ ও স্থিতি ঘিরে হয়; রাগ, ঈর্ষা ও হৃদ্‌যন্ত্র ফোলার সতর্কতা আছে।",
            "चर्चा परिवार, पूर्वजों और स्थिरता पर होती है; क्रोध, ईर्ष्या और हृदय की सूजन की चेतावनी है।",
        ),
        "W": (
            "good",
            "Meetings are productive and fruitful.",
            "বৈঠক ফলপ্রসূ ও লাভজনক হয়।",
            "बैठकें उत्पादक और फलदायी होती हैं।",
        ),
        "WNW": (
            "avoid",
            "Becomes a place to unload troubles: the family keeps telling visitors about its problems.",
            "দুঃখ উজাড় করার জায়গা হয়ে ওঠে: পরিবার অতিথিদের কাছে কেবল সমস্যার কথা বলে।",
            "दुख बाँटने की जगह बन जाता है: परिवार मेहमानों से केवल समस्याएँ कहता रहता है।",
        ),
        "WSW": (
            "neutral",
            "Conversation turns to children's education and government matters.",
            "আলোচনা সন্তানের পড়াশোনা ও সরকারি কাজকর্মের দিকে যায়।",
            "चर्चा बच्चों की पढ़ाई और सरकारी कामकाज की ओर जाती है।",
        ),
    },
    # ------------------------------------------------------------------ dining (pp. 36-37)
    "dining-hall": {
        "E": (
            "good",
            "Encourages social meals: friends and acquaintances are invited to eat together.",
            "সামাজিক খাওয়াদাওয়া বাড়ায়: বন্ধু ও পরিচিতদের একসঙ্গে খেতে ডাকা হয়।",
            "सामाजिक भोजन बढ़ाता है: मित्रों और परिचितों को साथ खाने बुलाया जाता है।",
        ),
        "ENE": (
            "neutral",
            "Ambience and presentation matter more than nutrition; children drift to junk food, elders to herbal diets.",
            "পুষ্টির চেয়ে পরিবেশ ও পরিবেশন বেশি গুরুত্ব পায়; শিশুরা জাঙ্ক ফুডে, বয়স্করা ভেষজ খাবারে ঝোঁকেন।",
            "पोषण से ज़्यादा माहौल और परोसने पर ध्यान; बच्चे जंक फ़ूड की ओर, बुज़ुर्ग हर्बल आहार की ओर।",
        ),
        "ESE": (
            "avoid",
            "Meals turn anxious: the food is picked apart and the cook is scolded over taste and salt.",
            "খাওয়ার সময় উদ্বেগ বাড়ে: খাবারের খুঁত ধরা হয়, স্বাদ ও নুন নিয়ে রাঁধুনিকে বকা হয়।",
            "भोजन में चिंता बढ़ती है: खाने में मीन-मेख निकाली जाती है, स्वाद और नमक पर रसोइए को डाँटा जाता है।",
        ),
        "NE": (
            "neutral",
            "Gives a religious bent: more fasting and liquids, food chosen by religious rules.",
            "ধর্মীয় মনোভাব আনে: উপবাস ও তরল খাবার বাড়ে, ধর্মীয় নিয়মে খাবার বাছাই হয়।",
            "धार्मिक रुझान लाता है: उपवास और तरल भोजन बढ़ता है, धार्मिक नियमों से भोजन चुना जाता है।",
        ),
        "NNE": (
            "good",
            "Good health: the family becomes careful about diet.",
            "সুস্বাস্থ্য: পরিবার খাদ্যাভ্যাসে সচেতন হয়।",
            "अच्छा स्वास्थ्य: परिवार खान-पान के प्रति सजग होता है।",
        ),
        "NNW": (
            "good",
            "Works as an appetiser: diners enjoy new dishes and relish their food.",
            "খিদে বাড়ায়: খাদ্যরসিকরা নতুন পদ চেখে দেখতে ভালোবাসেন, খাবার উপভোগ করেন।",
            "भूख बढ़ाता है: लोग नए व्यंजन चखना पसंद करते हैं, भोजन का आनंद लेते हैं।",
        ),
        "N": (
            "good",
            "Sharpens career focus and vision, though digestion is a little weak.",
            "কেরিয়ারে মনোযোগ ও দূরদৃষ্টি বাড়ায়; তবে হজম সামান্য দুর্বল হয়।",
            "करियर में एकाग्रता और दूरदृष्टि बढ़ाता है; पर पाचन थोड़ा कमज़ोर रहता है।",
        ),
        "NW": (
            "good",
            "Support arrives when needed and wishes are fulfilled.",
            "প্রয়োজনে সহায়তা মেলে, ইচ্ছাপূরণ হয়।",
            "ज़रूरत पर सहायता मिलती है, इच्छाएँ पूरी होती हैं।",
        ),
        "SE": (
            "neutral",
            "Meals are taken on time and digestion improves, but tempers grow sharper.",
            "সময়মতো খাওয়া হয়, হজম ভালো হয়; তবে মেজাজ চড়া হয়।",
            "समय पर भोजन होता है, पाचन सुधरता है; पर स्वभाव तीखा होता है।",
        ),
        "S": (
            "good",
            "Food digests well and the family feels at home and at peace; do not store food items in the South.",
            "খাবার ভালো হজম হয়, পরিবার নিশ্চিন্ত ও শান্ত থাকে; তবে দক্ষিণে খাদ্যসামগ্রী মজুত করবেন না।",
            "भोजन अच्छी तरह पचता है, परिवार निश्चिंत और शांत रहता है; पर दक्षिण में खाद्य सामग्री न रखें।",
        ),
        "SSE": (
            "best",
            "Food digests easily and gives nutrition and strength: a healing place to eat.",
            "খাবার সহজে হজম হয়, পুষ্টি ও শক্তি দেয়: খাওয়ার জন্য আরোগ্যদায়ক স্থান।",
            "भोजन आसानी से पचता है, पोषण और शक्ति देता है: भोजन के लिए आरोग्यदायक स्थान।",
        ),
        "SSW": (
            "avoid",
            "Food gives no nourishment; regular use leads to ulcers, bloating and acidity.",
            "খাবারে পুষ্টি মেলে না; নিয়মিত ব্যবহারে আলসার, পেট ফাঁপা ও অম্বল হয়।",
            "भोजन से पोषण नहीं मिलता; नियमित उपयोग से अल्सर, पेट फूलना और एसिडिटी होती है।",
        ),
        "SW": (
            "avoid",
            "Creates disharmony and friction in the family at the table.",
            "খাবার টেবিলে পারিবারিক অশান্তি ও মনোমালিন্য তৈরি করে।",
            "भोजन की मेज़ पर पारिवारिक कलह और मनमुटाव पैदा करता है।",
        ),
        "W": (
            "best",
            "Dining fulfils its purpose: nutrients are absorbed and health improves.",
            "খাওয়ার আসল উদ্দেশ্য পূরণ হয়: পুষ্টি শোষিত হয়, স্বাস্থ্য ভালো থাকে।",
            "भोजन का असली उद्देश्य पूरा होता है: पोषण मिलता है, स्वास्थ्य अच्छा रहता है।",
        ),
        "WNW": (
            "avoid",
            "Diners keep complaining about the food, and over time negative attitudes take root.",
            "খাদ্যরসিকরা খাবার নিয়ে অভিযোগ করতেই থাকেন, ধীরে ধীরে নেতিবাচক মনোভাব জন্মায়।",
            "लोग भोजन की शिकायत करते रहते हैं, धीरे-धीरे नकारात्मक सोच पनपती है।",
        ),
        "WSW": (
            "neutral",
            "Diners become particular about table manners and etiquette.",
            "খাওয়ার আদবকায়দা ও শিষ্টাচারে সবাই যত্নশীল হন।",
            "भोजन के तौर-तरीक़ों और शिष्टाचार पर सब ध्यान देते हैं।",
        ),
    },
}

# ---------------------------------------------------------------------- toilet and septic tank (pp. 38-41)
# The source reads both through the zones in nearly the same words; the septic tank differs only
# in the health notes for the West and North-West.
_TOILET: dict[str, Cell] = {
    "E": (
        "avoid",
        "Shrinks the social circle; the person goes unnoticed and slowly withdraws. Worst for anyone in politics.",
        "সামাজিক পরিধি ছোট হয়; মানুষটি চোখে পড়েন না, ধীরে ধীরে অসামাজিক হয়ে যান। রাজনীতিতে থাকলে একেবারেই চলে না।",
        "सामाजिक दायरा छोटा होता है; व्यक्ति पर ध्यान नहीं जाता, धीरे-धीरे असामाजिक हो जाता है। राजनीति वालों के लिए बिल्कुल नहीं।",
    ),
    "ENE": (
        "avoid",
        "Brings lethargy and heaviness; the family never feels fresh and suffers constipation.",
        "আলস্য ও ভারী ভাব আনে; পরিবার কখনও সতেজ বোধ করে না, কোষ্ঠকাঠিন্যে ভোগে।",
        "आलस्य और भारीपन लाता है; परिवार कभी तरोताज़ा नहीं होता, कब्ज़ से परेशान रहता है।",
    ),
    "ESE": (
        "best",
        "A favoured location: it eases anxiety and curbs over-analysis.",
        "পছন্দের স্থান: দুশ্চিন্তা কমায় ও অতিরিক্ত বিশ্লেষণের প্রবণতা থামায়।",
        "पसंदीदा स्थान: चिंता घटाता है और अति-विश्लेषण की आदत रोकता है।",
    ),
    "NE": (
        "avoid",
        "Serious health risk to memory and nerves, loss of wisdom and creativity, anger and a feeling of being unloved. The rule gives no remedy: remove it.",
        "স্মৃতি ও স্নায়ুর গুরুতর স্বাস্থ্যঝুঁকি, প্রজ্ঞা ও সৃজনশীলতা হারানো, রাগ ও ভালোবাসার অভাববোধ। নিয়মে কোনো প্রতিকার নেই: সরিয়ে ফেলুন।",
        "स्मृति और स्नायु का गंभीर स्वास्थ्य जोखिम, बुद्धि और रचनात्मकता की हानि, क्रोध और प्रेम की कमी का भाव। नियम में कोई उपाय नहीं: हटा दें।",
    ),
    "NNE": (
        "avoid",
        "Weakens immunity: frequent and seasonal illness with slow recovery.",
        "রোগপ্রতিরোধ ক্ষমতা কমায়: ঘন ঘন ও ঋতুকালীন অসুখ, সেরে উঠতে দেরি হয়।",
        "रोग-प्रतिरोधक क्षमता घटाता है: बार-बार और मौसमी बीमारी, ठीक होने में देर।",
    ),
    "NNW": (
        "avoid",
        "Attraction between spouses fades; they grow indifferent and look outside the relationship.",
        "দম্পতির পারস্পরিক আকর্ষণ কমে; উদাসীনতা আসে, সম্পর্কের বাইরে খোঁজ শুরু হয়।",
        "दंपति का आपसी आकर्षण घटता है; उदासीनता आती है, रिश्ते के बाहर तलाश शुरू होती है।",
    ),
    "N": (
        "avoid",
        "Career suffers: chances to earn and move ahead dry up.",
        "কেরিয়ারে ক্ষতি: আয় ও এগিয়ে যাওয়ার সুযোগ কমে যায়।",
        "करियर को नुकसान: कमाई और आगे बढ़ने के अवसर घट जाते हैं।",
    ),
    "NW": (
        "avoid",
        "Support from friends and society becomes hard to get and the bank balance shrinks.",
        "বন্ধু ও সমাজের সহায়তা পাওয়া কঠিন হয়, ব্যাংক ব্যালান্স কমে।",
        "मित्रों और समाज से सहायता मिलना कठिन होता है, बैंक बैलेंस घटता है।",
    ),
    "SE": (
        "avoid",
        "Blocks the flow of money and delays auspicious events like weddings; businesses face a cash crunch and stuck payments.",
        "অর্থপ্রবাহ আটকায়, বিয়ের মতো শুভ কাজে দেরি হয়; ব্যবসায় নগদের টান ও পাওনা আটকে থাকে।",
        "धन का प्रवाह रुकता है, विवाह जैसे शुभ कार्य टलते हैं; व्यापार में नकदी की तंगी और भुगतान अटकते हैं।",
    ),
    "S": (
        "avoid",
        "Leaves the family restless and hungry for fame; a business's brand and goodwill suffer.",
        "পরিবার অস্থির ও খ্যাতির জন্য ব্যাকুল হয়; ব্যবসার ব্র্যান্ড ও সুনাম ক্ষতিগ্রস্ত হয়।",
        "परिवार बेचैन और प्रसिद्धि के लिए व्याकुल रहता है; व्यापार के ब्रांड और साख को नुकसान।",
    ),
    "SSE": (
        "avoid",
        "Low confidence, strength and drive; anaemia, low immunity and insect-borne illness are warned of.",
        "আত্মবিশ্বাস, শক্তি ও উদ্যম কমে; রক্তাল্পতা, দুর্বল প্রতিরোধ ক্ষমতা ও পোকামাকড়বাহিত রোগের সতর্কতা।",
        "आत्मविश्वास, शक्ति और उत्साह घटता है; खून की कमी, कमज़ोर प्रतिरोधक क्षमता और कीट-जनित रोगों की चेतावनी।",
    ),
    "SSW": (
        "best",
        "The ideal place: this is the disposal zone, so it carries away what is waste in life without ill effect.",
        "আদর্শ স্থান: এটি বিসর্জনের জোন, তাই কোনো কুফল ছাড়াই জীবনের অপ্রয়োজনীয় জিনিস দূর করে।",
        "आदर्श स्थान: यह विसर्जन का ज़ोन है, इसलिए बिना दुष्प्रभाव के जीवन का अनावश्यक दूर करता है।",
    ),
    "SW": (
        "avoid",
        "Disturbs family relationships and brings instability; skills and knowledge go unused.",
        "পারিবারিক সম্পর্কে অশান্তি ও অস্থিরতা আনে; দক্ষতা ও জ্ঞান কাজে লাগে না।",
        "पारिवारिक रिश्तों में अशांति और अस्थिरता लाता है; कौशल और ज्ञान काम नहीं आते।",
    ),
    "W": (
        "avoid",
        "Blocks profitable growth: little gain despite sincere effort; colon and stomach trouble and property issues may follow.",
        "লাভজনক বৃদ্ধি আটকায়: আন্তরিক চেষ্টাতেও সামান্য লাভ; অন্ত্র ও পেটের সমস্যা এবং সম্পত্তি নিয়ে ঝামেলা হতে পারে।",
        "लाभदायक वृद्धि रोकता है: ईमानदार प्रयास पर भी कम लाभ; आँत और पेट की समस्या तथा संपत्ति विवाद हो सकते हैं।",
    ),
    "WNW": (
        "good",
        "Permitted: it helps release blocked emotions.",
        "অনুমোদিত: জমে থাকা আবেগ মুক্ত করতে সাহায্য করে।",
        "अनुमत: दबी हुई भावनाओं को बाहर निकालने में मदद करता है।",
    ),
    "WSW": (
        "avoid",
        "Savings drain away and school children lose interest in studies.",
        "সঞ্চয় হয় না, স্কুলপড়ুয়া সন্তানদের পড়াশোনায় মন বসে না।",
        "बचत नहीं होती, स्कूली बच्चों का पढ़ाई में मन नहीं लगता।",
    ),
}
ZONE_EFFECTS["toilet"] = _TOILET
ZONE_EFFECTS["septic-tank"] = {
    **_TOILET,
    "NW": (
        "avoid",
        "Support from friends and society becomes hard to get, the bank balance shrinks, and fats are hard to digest.",
        "বন্ধু ও সমাজের সহায়তা পাওয়া কঠিন হয়, ব্যাংক ব্যালান্স কমে, চর্বিজাতীয় খাবার হজম হয় না।",
        "मित्रों और समाज से सहायता मिलना कठिन होता है, बैंक बैलेंस घटता है, वसा पचती नहीं।",
    ),
    "W": (
        "avoid",
        "Blocks profitable growth: little gain despite effort; property issues, dry lungs and breathing trouble are warned of.",
        "লাভজনক বৃদ্ধি আটকায়: চেষ্টাতেও সামান্য লাভ; সম্পত্তি নিয়ে ঝামেলা, ফুসফুসের শুষ্কতা ও শ্বাসকষ্টের সতর্কতা।",
        "लाभदायक वृद्धि रोकता है: प्रयास पर भी कम लाभ; संपत्ति विवाद, फेफड़ों में सूखापन और साँस की तकलीफ़ की चेतावनी।",
    ),
}

# ---------------------------------------------------------------------- family lounge / living room (pp. 42-43)
ZONE_EFFECTS["living-room"] = {
    "E": (
        "neutral",
        "Talk turns to neighbours, social affairs and how the family compares with others.",
        "আলোচনা প্রতিবেশী, সামাজিক বিষয় ও অন্যদের সঙ্গে তুলনার দিকে যায়।",
        "चर्चा पड़ोसियों, सामाजिक मामलों और दूसरों से तुलना की ओर जाती है।",
    ),
    "ENE": (
        "best",
        "A place to unwind together after a tiring day and feel refreshed.",
        "ক্লান্ত দিনের শেষে একসঙ্গে সময় কাটিয়ে সতেজ হওয়ার জায়গা।",
        "थके दिन के बाद साथ समय बिताकर तरोताज़ा होने की जगह।",
    ),
    "ESE": (
        "avoid",
        "Even trivial matters are debated at length; out of balance, it brings quarrels and disagreement.",
        "তুচ্ছ বিষয় নিয়েও দীর্ঘ তর্ক হয়; ভারসাম্য নষ্ট হলে ঝগড়া ও মতবিরোধ বাড়ে।",
        "छोटी बातों पर भी लंबी बहस होती है; संतुलन बिगड़ने पर झगड़े और मतभेद बढ़ते हैं।",
    ),
    "NE": (
        "good",
        "Good for spiritual talk, brainstorming and introspection; new ideas to solve problems arise.",
        "আধ্যাত্মিক আলোচনা, চিন্তাভাবনা ও আত্মসমীক্ষার জন্য ভালো; সমস্যা সমাধানের নতুন ভাবনা আসে।",
        "आध्यात्मिक चर्चा, विचार-मंथन और आत्मचिंतन के लिए अच्छा; समस्याओं के हल के नए विचार आते हैं।",
    ),
    "NNE": (
        "good",
        "The family grows conscious of health and self-care.",
        "পরিবার স্বাস্থ্য ও নিজের যত্নে সচেতন হয়।",
        "परिवार स्वास्थ्य और अपनी देखभाल के प्रति सजग होता है।",
    ),
    "NNW": (
        "good",
        "The family enjoys simply sitting together.",
        "পরিবার একসঙ্গে বসে সময় কাটাতে আনন্দ পায়।",
        "परिवार साथ बैठकर समय बिताने का आनंद लेता है।",
    ),
    "N": (
        "good",
        "Talk turns to career and growth; family advice on work is valued, though relations grow more calculating.",
        "আলোচনা কেরিয়ার ও উন্নতি নিয়ে হয়; কাজের ব্যাপারে পরিবারের পরামর্শের কদর হয়, তবে সম্পর্কে হিসাবি ভাব আসে।",
        "चर्चा करियर और उन्नति पर होती है; काम में परिवार की सलाह की क़द्र होती है, पर रिश्तों में हिसाब-किताब आता है।",
    ),
    "NW": (
        "good",
        "Family members support each other in time of need, especially with money.",
        "প্রয়োজনের সময় পরিবারের সদস্যরা পরস্পরকে, বিশেষত আর্থিকভাবে, সাহায্য করেন।",
        "ज़रूरत के समय परिवार के सदस्य एक-दूसरे की, ख़ासकर आर्थिक, मदद करते हैं।",
    ),
    "SE": (
        "avoid",
        "Discussions can turn heated and wear down affection.",
        "আলোচনা উত্তপ্ত হয়ে ভালোবাসা ও স্নেহ কমিয়ে দিতে পারে।",
        "चर्चा गरम होकर प्रेम और स्नेह घटा सकती है।",
    ),
    "S": (
        "good",
        "A restful place where people would rather nap than argue, and part with appreciation.",
        "বিশ্রামের জায়গা: তর্কের চেয়ে বিশ্রাম পছন্দ হয়, প্রশংসা দিয়ে আলোচনা শেষ হয়।",
        "आराम की जगह: बहस के बजाय आराम पसंद आता है, सराहना से बातचीत ख़त्म होती है।",
    ),
    "SSE": (
        "best",
        "The family draws strength from being together; anyone feeling low regains confidence here.",
        "একসঙ্গে থাকার অনুভূতি থেকে পরিবার শক্তি পায়; মন খারাপ থাকলে এখানে আত্মবিশ্বাস ফেরে।",
        "साथ होने के भाव से परिवार को शक्ति मिलती है; उदास मन वाला यहाँ आत्मविश्वास पाता है।",
    ),
    "SSW": (
        "avoid",
        "The wish to sit and talk together fades, and discussions lead nowhere.",
        "একসঙ্গে বসে কথা বলার ইচ্ছা কমে যায়, আলোচনায় কোনো ফল হয় না।",
        "साथ बैठकर बात करने की इच्छा घटती है, चर्चा से कोई नतीजा नहीं निकलता।",
    ),
    "SW": (
        "neutral",
        "Elders build deep reverence for ancestors and expect the same respect from the young.",
        "বয়োজ্যেষ্ঠরা পূর্বপুরুষের প্রতি গভীর শ্রদ্ধা গড়ে তোলেন, ছোটদের কাছেও একই সম্মান আশা করেন।",
        "बड़े पूर्वजों के प्रति गहरी श्रद्धा रखते हैं और छोटों से भी वैसा ही सम्मान चाहते हैं।",
    ),
    "W": (
        "good",
        "Family is valued as an asset, sometimes possessively; talk turns to wealth, savings and profit.",
        "পরিবারকে সম্পদ মনে করা হয়, কখনও অধিকারবোধ বাড়ে; আলোচনা সম্পদ, সঞ্চয় ও লাভ নিয়ে।",
        "परिवार को संपत्ति माना जाता है, कभी अधिकार-भाव बढ़ता है; चर्चा धन, बचत और लाभ पर।",
    ),
    "WNW": (
        "avoid",
        "Sharing helps release pent-up feelings, but too much of it leaves everyone low; constipation and fissures are warned of.",
        "মনের কথা ভাগ করে জমা আবেগ হালকা হয়, কিন্তু অতিরিক্ত হলে সবাই বিষণ্ণ হয়; কোষ্ঠকাঠিন্য ও ফিশারের সতর্কতা।",
        "मन की बात बाँटने से दबी भावनाएँ हल्की होती हैं, पर ज़्यादा होने पर सब उदास होते हैं; कब्ज़ और फ़िशर की चेतावनी।",
    ),
    "WSW": (
        "good",
        "Members share knowledge and experience and help the children learn.",
        "সদস্যরা জ্ঞান ও অভিজ্ঞতা ভাগ করেন, সন্তানদের শিখতে সাহায্য করেন।",
        "सदस्य ज्ञान और अनुभव बाँटते हैं, बच्चों को सीखने में मदद करते हैं।",
    ),
}

# ---------------------------------------------------------------------- study room / study table (pp. 44-45)
ZONE_EFFECTS["study-room"] = {
    "E": (
        "neutral",
        "Suits political science and social studies.",
        "রাষ্ট্রবিজ্ঞান ও সমাজবিদ্যা পড়ার জন্য উপযুক্ত।",
        "राजनीति विज्ञान और समाजशास्त्र पढ़ने के लिए उपयुक्त।",
    ),
    "ENE": (
        "avoid",
        "Study feels like a burden; the desk gets used for fun reading instead.",
        "পড়াশোনা বোঝা মনে হয়; টেবিলটি পড়ার বদলে মজার বই পড়তে ব্যবহার হয়।",
        "पढ़ाई बोझ लगती है; मेज़ पढ़ाई के बजाय मनोरंजक किताबों के लिए इस्तेमाल होती है।",
    ),
    "ESE": (
        "avoid",
        "The student over-analyses and grasping power suffers.",
        "শিক্ষার্থী অতিরিক্ত বিশ্লেষণ করে, বোঝার ক্ষমতা কমে।",
        "विद्यार्थी अति-विश्लेषण करता है, समझने की क्षमता घटती है।",
    ),
    "NE": (
        "good",
        "Good for research: fresh ideas and insight help the student excel.",
        "গবেষণার জন্য ভালো: নতুন ভাবনা ও অন্তর্দৃষ্টি শিক্ষার্থীকে এগিয়ে নেয়।",
        "शोध के लिए अच्छा: नए विचार और अंतर्दृष्टि विद्यार्थी को आगे बढ़ाते हैं।",
    ),
    "NNE": (
        "neutral",
        "Draws children towards medicine, Ayurveda or alternative healing.",
        "শিশুদের চিকিৎসাবিজ্ঞান, আয়ুর্বেদ বা বিকল্প চিকিৎসার দিকে টানে।",
        "बच्चों को चिकित्सा विज्ञान, आयुर्वेद या वैकल्पिक चिकित्सा की ओर खींचता है।",
    ),
    "NNW": (
        "avoid",
        "Attention wanders to films and television instead of study.",
        "মনোযোগ পড়ার বদলে সিনেমা ও টেলিভিশনে চলে যায়।",
        "ध्यान पढ़ाई के बजाय फ़िल्मों और टीवी पर जाता है।",
    ),
    "N": (
        "best",
        "Makes children career-minded; the zone for career studies such as MBA or civil services.",
        "সন্তানদের কেরিয়ারমুখী করে; এমবিএ বা সিভিল সার্ভিসের মতো কেরিয়ার-পড়াশোনার জোন।",
        "बच्चों को करियर-केंद्रित बनाता है; एमबीए या सिविल सेवा जैसी करियर पढ़ाई का ज़ोन।",
    ),
    "NW": (
        "neutral",
        "Good for retail, administration, home science and inventory studies.",
        "খুচরো ব্যবসা, প্রশাসন, গার্হস্থ্যবিজ্ঞান ও মজুত ব্যবস্থাপনার পড়াশোনার জন্য ভালো।",
        "खुदरा, प्रशासन, गृह विज्ञान और इन्वेंटरी प्रबंधन की पढ़ाई के लिए अच्छा।",
    ),
    "SE": (
        "neutral",
        "Leads the student towards law and criminology.",
        "শিক্ষার্থীকে আইন ও অপরাধবিজ্ঞানের দিকে নিয়ে যায়।",
        "विद्यार्थी को क़ानून और अपराध-विज्ञान की ओर ले जाता है।",
    ),
    "S": (
        "avoid",
        "Too relaxing: children grow sleepy instead of studying.",
        "অতিরিক্ত আরামদায়ক: পড়ার বদলে শিশুদের ঘুম পায়।",
        "बहुत आरामदायक: पढ़ाई के बजाय बच्चों को नींद आती है।",
    ),
    "SSE": (
        "neutral",
        "Sparks interest in sports, yoga and physical education.",
        "খেলাধুলা, যোগ ও শারীরশিক্ষায় আগ্রহ বাড়ায়।",
        "खेल, योग और शारीरिक शिक्षा में रुचि बढ़ाता है।",
    ),
    "SSW": (
        "avoid",
        "Study here bears no fruit: poor grades or failure, and reluctance to sit at the desk.",
        "এখানে পড়াশোনা বৃথা যায়: খারাপ ফল বা অকৃতকার্যতা, টেবিলে বসতে অনীহা।",
        "यहाँ की पढ़ाई व्यर्थ जाती है: ख़राब अंक या असफलता, मेज़ पर बैठने से कतराना।",
    ),
    "SW": (
        "good",
        "Succeeds for skill-based study.",
        "দক্ষতাভিত্তিক পড়াশোনায় সাফল্য দেয়।",
        "कौशल-आधारित पढ़ाई में सफलता देता है।",
    ),
    "W": (
        "good",
        "Effort pays off, especially for accountancy.",
        "পরিশ্রমের ফল মেলে, বিশেষত হিসাবশাস্ত্রে।",
        "मेहनत का फल मिलता है, ख़ासकर लेखाशास्त्र में।",
    ),
    "WNW": (
        "avoid",
        "Study becomes a source of stress and low mood; piles and bowel trouble are warned of.",
        "পড়াশোনা মানসিক চাপ ও বিষণ্ণতার কারণ হয়; অর্শ ও মলত্যাগের সমস্যার সতর্কতা।",
        "पढ़ाई तनाव और उदासी का कारण बनती है; बवासीर और मल-त्याग की समस्या की चेतावनी।",
    ),
    "WSW": (
        "best",
        "The ideal zone for school children: a natural pull to study and excellent grades.",
        "স্কুলপড়ুয়াদের জন্য আদর্শ জোন: পড়ায় স্বাভাবিক আগ্রহ ও চমৎকার ফল।",
        "स्कूली बच्चों के लिए आदर्श ज़ोन: पढ़ाई में स्वाभाविक रुचि और उत्कृष्ट अंक।",
    ),
}

# ---------------------------------------------------------------------- store room (pp. 46-48)
ZONE_EFFECTS["store-room"] = {
    "E": (
        "avoid",
        "Weakens social ties: relations with the outside world seem unimportant and hard to build; cold feet and weak elimination are warned of.",
        "সামাজিক যোগাযোগ দুর্বল করে: বাইরের সম্পর্ক অগুরুত্বপূর্ণ মনে হয়, গড়ে তোলা কঠিন হয়; পা ঠান্ডা থাকা ও রেচনক্রিয়ার দুর্বলতার সতর্কতা।",
        "सामाजिक संबंध कमज़ोर करता है: बाहरी रिश्ते महत्वहीन लगते हैं और बनाना कठिन होता है; ठंडे पैर और उत्सर्जन की कमज़ोरी की चेतावनी।",
    ),
    "ENE": (
        "avoid",
        "Brings lethargy, hoarding of useless things and procrastination; joy in celebrations fades.",
        "আলস্য, অকেজো জিনিস জমানো ও কাজ ফেলে রাখার অভ্যাস আনে; উৎসবের আনন্দ ম্লান হয়।",
        "आलस्य, बेकार चीज़ें जमा करने और टालमटोल की आदत लाता है; उत्सवों का आनंद फीका पड़ता है।",
    ),
    "ESE": (
        "good",
        "Permitted: it calms anxiety and runaway thoughts, though liver trouble such as jaundice is warned of.",
        "অনুমোদিত: দুশ্চিন্তা ও অস্থির চিন্তা কমায়; তবে জন্ডিসের মতো যকৃতের সমস্যার সতর্কতা আছে।",
        "अनुमत: चिंता और भटकते विचार घटाता है; पर पीलिया जैसी यकृत समस्या की चेतावनी है।",
    ),
    "NE": (
        "avoid",
        "The zone of clarity must stay clear: a store here clouds the mind with indecision, fear and sadness.",
        "স্বচ্ছতার জোন খালি থাকা উচিত: এখানে স্টোর মনকে দ্বিধা, ভয় ও বিষাদে আচ্ছন্ন করে।",
        "स्पष्टता का ज़ोन खाली रहना चाहिए: यहाँ स्टोर मन को दुविधा, डर और उदासी से भर देता है।",
    ),
    "NNE": (
        "avoid",
        "Harms the family's health; avoid it.",
        "পরিবারের স্বাস্থ্যের ক্ষতি করে; এড়িয়ে চলুন।",
        "परिवार के स्वास्थ्य को नुकसान पहुँचाता है; इससे बचें।",
    ),
    "NNW": (
        "avoid",
        "Dampens intimacy; junk stored here makes it worse, so keep it organised if it must stay.",
        "দাম্পত্য ঘনিষ্ঠতা কমায়; এখানে জঞ্জাল রাখলে আরও খারাপ, রাখতেই হলে গুছিয়ে রাখুন।",
        "दांपत्य निकटता घटाता है; यहाँ कबाड़ रखना और बुरा, रखना ही हो तो व्यवस्थित रखें।",
    ),
    "N": (
        "avoid",
        "Hampers career growth and money coming in; kidney trouble is warned of when food is stored here.",
        "কেরিয়ারের উন্নতি ও অর্থ আগমন আটকায়; এখানে খাবার রাখলে কিডনির সমস্যার সতর্কতা।",
        "करियर की उन्नति और धन आगमन रोकता है; यहाँ खाद्य रखने पर गुर्दे की समस्या की चेतावनी।",
    ),
    "NW": (
        "best",
        "The ideal place for any goods: it steadies finances and brings helpful people and banking support.",
        "যেকোনো জিনিস রাখার আদর্শ স্থান: আর্থিক অবস্থা স্থির রাখে, সহায়ক মানুষ ও ব্যাংকের সাহায্য আনে।",
        "किसी भी सामान के लिए आदर्श स्थान: आर्थिक स्थिति स्थिर रखता है, सहायक लोग और बैंक सहायता लाता है।",
    ),
    "SE": (
        "avoid",
        "Slows money coming in and business expansion and makes dues hard to recover; gall-bladder trouble is warned of. Salaried people find job security.",
        "অর্থ আগমন ও ব্যবসার প্রসার ধীর করে, পাওনা আদায় কঠিন হয়; পিত্তথলির সমস্যার সতর্কতা। চাকুরিজীবীদের চাকরি সুরক্ষিত থাকে।",
        "धन आगमन और व्यापार विस्तार धीमा करता है, बकाया वसूलना कठिन होता है; पित्ताशय की समस्या की चेतावनी। नौकरीपेशा की नौकरी सुरक्षित रहती है।",
    ),
    "S": (
        "good",
        "Relaxes the mind and removes needless fear; do not store food here, as it causes acidity.",
        "মন শান্ত করে, অকারণ ভয় দূর করে; এখানে খাবার রাখবেন না, অম্বল হয়।",
        "मन शांत करता है, बेवजह डर दूर करता है; यहाँ खाद्य न रखें, एसिडिटी होती है।",
    ),
    "SSE": (
        "good",
        "Gives a sense of power, confidence and security; avoid storing iron and metals here.",
        "ক্ষমতা, আত্মবিশ্বাস ও নিরাপত্তাবোধ দেয়; এখানে লোহা ও ধাতু রাখবেন না।",
        "शक्ति, आत्मविश्वास और सुरक्षा का भाव देता है; यहाँ लोहा और धातु न रखें।",
    ),
    "SSW": (
        "good",
        "The place for disposable and unwanted items, never valuables; food stored here causes ulcers and acidity.",
        "ফেলে দেওয়ার মতো ও অপ্রয়োজনীয় জিনিসের জায়গা, মূল্যবান জিনিস নয়; এখানে খাবার রাখলে আলসার ও অম্বল হয়।",
        "फेंकने योग्य और अनावश्यक चीज़ों की जगह, क़ीमती सामान नहीं; यहाँ खाद्य रखने से अल्सर और एसिडिटी।",
    ),
    "SW": (
        "best",
        "Store valuables and the tools of your skill here, never junk or broken goods.",
        "মূল্যবান জিনিস ও দক্ষতার সরঞ্জাম এখানে রাখুন, জঞ্জাল বা ভাঙা জিনিস কখনও নয়।",
        "क़ीमती सामान और कौशल के उपकरण यहाँ रखें, कबाड़ या टूटी चीज़ें कभी नहीं।",
    ),
    "W": (
        "good",
        "Gives secure gains; keep the iron safe or important goods here, not junk.",
        "নিশ্চিত লাভ দেয়; লোহার সিন্দুক বা জরুরি জিনিস রাখুন, জঞ্জাল নয়।",
        "सुरक्षित लाभ देता है; लोहे की तिजोरी या ज़रूरी सामान रखें, कबाड़ नहीं।",
    ),
    "WNW": (
        "good",
        "Gives inner confidence and helps the mind face low moods.",
        "অন্তরের আত্মবিশ্বাস দেয়, মনকে বিষণ্ণতা সামলাতে সাহায্য করে।",
        "भीतर का आत्मविश्वास देता है, मन को उदासी से लड़ने में मदद करता है।",
    ),
    "WSW": (
        "good",
        "Builds cultural values and concentration in children; store only useful things.",
        "সন্তানদের মধ্যে সংস্কার ও মনোযোগ গড়ে তোলে; শুধু কাজের জিনিস রাখুন।",
        "बच्चों में संस्कार और एकाग्रता बढ़ाता है; केवल उपयोगी चीज़ें रखें।",
    ),
}

# ---------------------------------------------------------------------- medicines (p. 49)
ZONE_EFFECTS["medicine-box"] = {
    "E": (
        "good",
        "Fine for medicines, with no ill effect.",
        "ওষুধ রাখা যায়, কোনো কুফল নেই।",
        "दवाएँ रखी जा सकती हैं, कोई दुष्प्रभाव नहीं।",
    ),
    "ENE": (
        "good",
        "May be used for medicines.",
        "ওষুধ রাখার জন্য ব্যবহার করা যায়।",
        "दवाएँ रखने के लिए उपयोग किया जा सकता है।",
    ),
    "ESE": (
        "avoid",
        "Medicines lose their benefit here; avoid it.",
        "এখানে ওষুধ কাজ করে না; এড়িয়ে চলুন।",
        "यहाँ दवाएँ असर नहीं करतीं; इससे बचें।",
    ),
    "NE": ("good", "Permitted for medicines.", "ওষুধ রাখা অনুমোদিত।", "दवाएँ रखना अनुमत है।"),
    "NNE": (
        "best",
        "The ideal place: medicines work well and bring quick relief.",
        "আদর্শ স্থান: ওষুধ ভালো কাজ করে, দ্রুত আরাম দেয়।",
        "आदर्श स्थान: दवाएँ अच्छा असर करती हैं, जल्दी आराम देती हैं।",
    ),
    "NNW": (
        "good",
        "A good place: medicines heal well.",
        "ভালো স্থান: ওষুধ ভালোভাবে আরোগ্য দেয়।",
        "अच्छा स्थान: दवाएँ अच्छी तरह स्वास्थ्य लाभ देती हैं।",
    ),
    "N": ("good", "Medicines may be kept here.", "এখানে ওষুধ রাখা যায়।", "यहाँ दवाएँ रखी जा सकती हैं।"),
    "NW": (
        "neutral",
        "The family comes to depend on its medicines.",
        "পরিবার ওষুধের ওপর নির্ভরশীল হয়ে পড়ে।",
        "परिवार दवाओं पर निर्भर हो जाता है।",
    ),
    "SE": (
        "neutral",
        "Larger doses are needed for the same effect.",
        "একই ফল পেতে বেশি ওষুধ লাগে।",
        "उसी असर के लिए ज़्यादा दवा लगती है।",
    ),
    "S": (
        "neutral",
        "The family reaches for medicine at the first small ailment.",
        "সামান্য অসুখেই পরিবার ওষুধ খায়।",
        "छोटी बीमारी पर भी परिवार दवा ले लेता है।",
    ),
    "SSE": (
        "neutral",
        "Medicines must be taken regularly to stay fit.",
        "সুস্থ থাকতে নিয়মিত ওষুধ খেতে হয়।",
        "स्वस्थ रहने के लिए नियमित दवा लेनी पड़ती है।",
    ),
    "SSW": (
        "avoid",
        "Medicines show no effect here; avoid it.",
        "এখানে ওষুধে কাজ হয় না; এড়িয়ে চলুন।",
        "यहाँ दवाएँ असर नहीं करतीं; इससे बचें।",
    ),
    "SW": ("good", "Medicines may be stored here.", "এখানে ওষুধ রাখা যায়।", "यहाँ दवाएँ रखी जा सकती हैं।"),
    "W": (
        "best",
        "A very good place for medicines.",
        "ওষুধ রাখার জন্য খুব ভালো স্থান।",
        "दवाएँ रखने के लिए बहुत अच्छा स्थान।",
    ),
    "WNW": (
        "avoid",
        "The family feels nervous and medicines work less well.",
        "পরিবারে অস্থিরতা আসে, ওষুধ কম কাজ করে।",
        "परिवार में घबराहट आती है, दवाएँ कम असर करती हैं।",
    ),
    "WSW": ("good", "Medicines may be kept here.", "এখানে ওষুধ রাখা যায়।", "यहाँ दवाएँ रखी जा सकती हैं।"),
}

# ---------------------------------------------------------------------- servant / staff room (pp. 50-51)
ZONE_EFFECTS["staff-servants"] = {
    "E": (
        "avoid",
        "Idle relatives of the staff keep visiting, wasting time and inconveniencing the household.",
        "কর্মচারীর অলস আত্মীয়রা ঘন ঘন আসে, সময় নষ্ট হয়, পরিবারের অসুবিধা হয়।",
        "कर्मचारी के निठल्ले रिश्तेदार बार-बार आते हैं, समय बर्बाद होता है, परिवार को असुविधा होती है।",
    ),
    "ENE": (
        "neutral",
        "The staff are cheerful and keep the house lively, but drift towards entertainment.",
        "কর্মচারীরা হাসিখুশি থাকেন, বাড়ি প্রাণবন্ত রাখেন, তবে বিনোদনে বেশি মন দেন।",
        "कर्मचारी हँसमुख रहते हैं, घर में रौनक रखते हैं, पर मनोरंजन में ज़्यादा मन लगाते हैं।",
    ),
    "ESE": (
        "avoid",
        "The staff stay long but understand little and tend not to keep their word.",
        "কর্মচারী দীর্ঘদিন থাকেন, কিন্তু কম বোঝেন ও কথা রাখেন না।",
        "कर्मचारी लंबे समय रहते हैं, पर कम समझते हैं और बात नहीं निभाते।",
    ),
    "NE": (
        "avoid",
        "The staff forget simple instructions, and the owner may feel restless, fearful and sad.",
        "কর্মচারী সহজ নির্দেশও ভুলে যান, মালিক অস্থিরতা, ভয় ও বিষাদ অনুভব করতে পারেন।",
        "कर्मचारी साधारण निर्देश भी भूल जाते हैं, मालिक बेचैनी, डर और उदासी महसूस कर सकते हैं।",
    ),
    "NNE": (
        "neutral",
        "The staff stay but care more for their own health, which weakens over time.",
        "কর্মচারী থাকেন, কিন্তু নিজের স্বাস্থ্য নিয়েই বেশি ব্যস্ত, যা সময়ের সঙ্গে দুর্বল হয়।",
        "कर्मचारी रहते हैं, पर अपने स्वास्थ्य में ही लगे रहते हैं, जो समय के साथ कमज़ोर होता है।",
    ),
    "NNW": (
        "avoid",
        "The staff will not stay long with the family.",
        "কর্মচারী পরিবারের সঙ্গে বেশিদিন থাকেন না।",
        "कर्मचारी परिवार के साथ ज़्यादा दिन नहीं टिकते।",
    ),
    "N": (
        "avoid",
        "The staff keep chasing better pay and leave soon; theft is warned of. Not a good placement.",
        "কর্মচারী বেশি বেতনের খোঁজে থাকেন, দ্রুত কাজ ছাড়েন; চুরির সতর্কতা আছে। ভালো স্থান নয়।",
        "कर्मचारी ज़्यादा वेतन की तलाश में रहते हैं, जल्दी नौकरी छोड़ते हैं; चोरी की चेतावनी है। अच्छा स्थान नहीं।",
    ),
    "NW": (
        "good",
        "The staff may have things on their mind but always stand by the family.",
        "কর্মচারীর মনে নানা চিন্তা থাকলেও তাঁরা সবসময় পরিবারের পাশে থাকেন।",
        "कर्मचारी के मन में कई बातें हों, पर वे हमेशा परिवार का साथ देते हैं।",
    ),
    "SE": (
        "best",
        "The ideal place: busy, loyal staff content with their pay.",
        "আদর্শ স্থান: কর্মঠ, বিশ্বস্ত ও পারিশ্রমিকে সন্তুষ্ট কর্মচারী।",
        "आदर्श स्थान: मेहनती, वफ़ादार और वेतन से संतुष्ट कर्मचारी।",
    ),
    "S": (
        "good",
        "The staff value respect over money and stay loyal when appreciated.",
        "কর্মচারী টাকার চেয়ে সম্মানকে বেশি মূল্য দেন, স্বীকৃতি পেলে বিশ্বস্ত থাকেন।",
        "कर्मचारी पैसे से ज़्यादा सम्मान को महत्व देते हैं, सराहना मिलने पर वफ़ादार रहते हैं।",
    ),
    "SSE": (
        "good",
        "The staff work fast and efficiently and become a strength to the family.",
        "কর্মচারী দ্রুত ও দক্ষভাবে কাজ করেন, পরিবারের ভরসা হয়ে ওঠেন।",
        "कर्मचारी तेज़ और कुशलता से काम करते हैं, परिवार का सहारा बनते हैं।",
    ),
    "SSW": (
        "avoid",
        "The staff suffer health problems and feel unwanted and disconnected.",
        "কর্মচারীর স্বাস্থ্যের সমস্যা হয়, নিজেকে অবাঞ্ছিত ও বিচ্ছিন্ন মনে করেন।",
        "कर्मचारी को स्वास्थ्य समस्याएँ होती हैं, वह ख़ुद को अनचाहा और अलग महसूस करता है।",
    ),
    "SW": (
        "good",
        "The staff sharpen their skills, and a lasting bond with the employer forms.",
        "কর্মচারীর দক্ষতা বাড়ে, মালিকের সঙ্গে দীর্ঘস্থায়ী সম্পর্ক গড়ে ওঠে।",
        "कर्मचारी का कौशल निखरता है, मालिक के साथ लंबा रिश्ता बनता है।",
    ),
    "W": (
        "neutral",
        "Only a cook should stay in the West.",
        "পশ্চিমে শুধু রাঁধুনির থাকা উচিত।",
        "पश्चिम में केवल रसोइए को रहना चाहिए।",
    ),
    "WNW": (
        "neutral",
        "The staff complain over small things but do not leave.",
        "কর্মচারী ছোটখাটো বিষয়ে অভিযোগ করেন, কিন্তু কাজ ছাড়েন না।",
        "कर्मचारी छोटी बातों पर शिकायत करते हैं, पर नौकरी नहीं छोड़ते।",
    ),
    "WSW": (
        "good",
        "The staff improve with practice and keep learning new things.",
        "অনুশীলনে কর্মচারীর উন্নতি হয়, তাঁরা নতুন কিছু শিখতে থাকেন।",
        "अभ्यास से कर्मचारी सुधरते हैं और नई चीज़ें सीखते रहते हैं।",
    ),
}

# ---------------------------------------------------------------------- guest bedroom (pp. 52-53)
ZONE_EFFECTS["guest-room"] = {
    "E": (
        "good",
        "Strengthens your bond and connection with guests.",
        "অতিথিদের সঙ্গে সম্পর্ক ও যোগাযোগ মজবুত করে।",
        "मेहमानों के साथ संबंध और जुड़ाव मज़बूत करता है।",
    ),
    "ENE": (
        "good",
        "Guests feel refreshed and enjoy their stay.",
        "অতিথিরা সতেজ বোধ করেন, থাকাটা উপভোগ করেন।",
        "मेहमान तरोताज़ा महसूस करते हैं, ठहरने का आनंद लेते हैं।",
    ),
    "ESE": (
        "avoid",
        "Guests do not stay long here; avoid it unless that is the aim.",
        "এখানে অতিথিরা বেশিদিন থাকেন না; সেটাই উদ্দেশ্য না হলে এড়িয়ে চলুন।",
        "यहाँ मेहमान ज़्यादा दिन नहीं रुकते; यही उद्देश्य न हो तो इससे बचें।",
    ),
    "NE": (
        "good",
        "Permitted: in keeping with honouring the guest as divine.",
        "অনুমোদিত: অতিথিকে দেবতাজ্ঞানে সম্মান করার রীতির সঙ্গে মেলে।",
        "अनुमत: अतिथि देवो भव की परंपरा के अनुरूप।",
    ),
    "NNE": (
        "neutral",
        "Permitted, with no good or bad effect.",
        "অনুমোদিত, ভালো বা মন্দ কোনো প্রভাব নেই।",
        "अनुमत, कोई अच्छा या बुरा प्रभाव नहीं।",
    ),
    "NNW": (
        "neutral",
        "Only for guests from the family, not outsiders.",
        "শুধু পরিবারের অতিথিদের জন্য, বাইরের লোকের জন্য নয়।",
        "केवल परिवार के मेहमानों के लिए, बाहरी लोगों के लिए नहीं।",
    ),
    "N": (
        "avoid",
        "Opportunities arrive only as passing guests; avoid it.",
        "সুযোগ আসে কেবল ক্ষণিকের অতিথির মতো; এড়িয়ে চলুন।",
        "अवसर केवल अस्थायी मेहमानों की तरह आते हैं; इससे बचें।",
    ),
    "NW": (
        "avoid",
        "Makes help and support hard to get in time of need.",
        "প্রয়োজনের সময় সাহায্য ও সমর্থন পাওয়া কঠিন করে।",
        "ज़रूरत के समय मदद और सहारा मिलना कठिन करता है।",
    ),
    "SE": (
        "avoid",
        "Blocks money, especially money lent to others.",
        "অর্থপ্রবাহ, বিশেষত ধার দেওয়া টাকা আটকে দেয়।",
        "धन, ख़ासकर उधार दिया पैसा, अटका देता है।",
    ),
    "S": (
        "avoid",
        "Your efforts go unrecognised by society.",
        "সমাজে আপনার পরিশ্রমের স্বীকৃতি মেলে না।",
        "समाज में आपके प्रयासों को मान्यता नहीं मिलती।",
    ),
    "SSE": (
        "good",
        "Permitted: you feel stronger and more secure with guests around.",
        "অনুমোদিত: অতিথিরা থাকলে আপনি বেশি শক্তিশালী ও নিরাপদ বোধ করেন।",
        "अनुमत: मेहमानों के रहते आप ज़्यादा मज़बूत और सुरक्षित महसूस करते हैं।",
    ),
    "SSW": (
        "avoid",
        "The disposal zone: the guest's purpose goes unfulfilled and the relationship suffers.",
        "বিসর্জনের জোন: অতিথির উদ্দেশ্য পূরণ হয় না, সম্পর্ক নষ্ট হয়।",
        "विसर्जन का ज़ोन: मेहमान का उद्देश्य पूरा नहीं होता, रिश्ता बिगड़ता है।",
    ),
    "SW": (
        "good",
        "Good for guests from the parents' side; it improves those ties.",
        "বাবা-মায়ের দিকের অতিথিদের জন্য ভালো; সেই সম্পর্ক মজবুত হয়।",
        "माता-पिता की ओर के मेहमानों के लिए अच्छा; वे रिश्ते सुधरते हैं।",
    ),
    "W": (
        "avoid",
        "Gains feel temporary and efforts do not bear full fruit.",
        "লাভ ক্ষণস্থায়ী হয়, পরিশ্রমের পূর্ণ ফল মেলে না।",
        "लाभ अस्थायी होते हैं, मेहनत का पूरा फल नहीं मिलता।",
    ),
    "WNW": (
        "good",
        "No ill effect, and guests hold no grudge against you.",
        "কোনো কুফল নেই, অতিথিদের মনে আপনার প্রতি ক্ষোভ থাকে না।",
        "कोई दुष्प्रभाव नहीं, मेहमानों के मन में आपके प्रति कड़वाहट नहीं रहती।",
    ),
    "WSW": (
        "good",
        "Brings you closer to your guests.",
        "অতিথিদের সঙ্গে ঘনিষ্ঠতা বাড়ায়।",
        "मेहमानों से निकटता बढ़ाता है।",
    ),
}

# ---------------------------------------------------------------------- bar (pp. 54-55)
ZONE_EFFECTS["bar"] = {
    "E": (
        "avoid",
        "Creates distance from your social circle.",
        "সামাজিক পরিধি থেকে দূরত্ব তৈরি করে।",
        "सामाजिक दायरे से दूरी बनाता है।",
    ),
    "ENE": (
        "neutral",
        "Not inauspicious, but joy in life narrows to drinking.",
        "অশুভ নয়, তবে জীবনের আনন্দ শুধু পানে সীমাবদ্ধ হয়।",
        "अशुभ नहीं, पर जीवन का आनंद केवल पीने तक सिमट जाता है।",
    ),
    "ESE": (
        "good",
        "Permitted: it eases anxiety and keeps relations at home cordial.",
        "অনুমোদিত: দুশ্চিন্তা কমায়, বাড়ির সম্পর্ক সৌহার্দ্যপূর্ণ রাখে।",
        "अनुमत: चिंता घटाता है, घर के रिश्ते सौहार्दपूर्ण रखता है।",
    ),
    "NE": (
        "avoid",
        "Distracts and unsettles the mind.",
        "মন বিক্ষিপ্ত ও অস্থির করে।",
        "मन को विचलित और अस्थिर करता है।",
    ),
    "NNE": (
        "avoid",
        "Harms the family's health.",
        "পরিবারের স্বাস্থ্যের ক্ষতি করে।",
        "परिवार के स्वास्थ्य को नुकसान पहुँचाता है।",
    ),
    "NNW": (
        "good",
        "Permitted: adds fun to intimacy.",
        "অনুমোদিত: দাম্পত্য ঘনিষ্ঠতায় আনন্দ বাড়ায়।",
        "अनुमत: दांपत्य निकटता में आनंद बढ़ाता है।",
    ),
    "N": (
        "avoid",
        "Hampers coming opportunities for career growth.",
        "কেরিয়ারের আসন্ন সুযোগ আটকে দেয়।",
        "करियर के आने वाले अवसर रोकता है।",
    ),
    "NW": (
        "good",
        "Meetings over drinks give the results you want.",
        "পানীয়ের আসরে বৈঠক কাঙ্ক্ষিত ফল দেয়।",
        "पेय के साथ हुई बैठकें मनचाहा परिणाम देती हैं।",
    ),
    "SE": (
        "avoid",
        "Leads to loss of money, as if one were addicted.",
        "আসক্তির মতো অর্থক্ষতি ঘটায়।",
        "लत की तरह धन हानि कराता है।",
    ),
    "S": (
        "avoid",
        "Disturbs sleep and peace of mind.",
        "ঘুম ও মনের শান্তি নষ্ট করে।",
        "नींद और मन की शांति भंग करता है।",
    ),
    "SSE": (
        "avoid",
        "Lowers self-confidence and breeds an inferiority complex.",
        "আত্মবিশ্বাস কমায়, হীনম্মন্যতা বাড়ায়।",
        "आत्मविश्वास घटाता है, हीन-भावना बढ़ाता है।",
    ),
    "SSW": (
        "neutral",
        "The urge to drink fades, but so does liveliness.",
        "পানের ইচ্ছা কমে, তবে জীবনের প্রাণশক্তিও কমে।",
        "पीने की इच्छा घटती है, पर जीवन की जीवंतता भी घटती है।",
    ),
    "SW": (
        "avoid",
        "Your skills cannot be put to proper use.",
        "দক্ষতা ঠিকমতো কাজে লাগানো যায় না।",
        "कौशल का सही उपयोग नहीं हो पाता।",
    ),
    "W": ("good", "Improves gains for the family.", "পরিবারের লাভ বাড়ায়।", "परिवार का लाभ बढ़ाता है।"),
    "WNW": (
        "best",
        "The ideal zone: it clears the mind and releases stress and pent-up feelings.",
        "আদর্শ জোন: মন পরিষ্কার করে, মানসিক চাপ ও জমে থাকা আবেগ মুক্ত করে।",
        "आदर्श ज़ोन: मन साफ़ करता है, तनाव और दबी भावनाएँ मुक्त करता है।",
    ),
    "WSW": (
        "avoid",
        "Disturbs children's focus on their studies.",
        "সন্তানদের পড়াশোনায় মনোযোগ নষ্ট করে।",
        "बच्चों का पढ़ाई में ध्यान भंग करता है।",
    ),
}

# ---------------------------------------------------------------------- staircase (pp. 56-57)
# The source judges a staircase by its turning direction in each zone (CW clockwise, ACW anticlockwise).
ZONE_EFFECTS["staircase"] = {
    "E": (
        "good",
        "Anticlockwise stairs build social ties and profitable relations and help you move ahead.",
        "ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি সামাজিক যোগাযোগ ও লাভজনক সম্পর্ক বাড়ায়, এগিয়ে যেতে সাহায্য করে।",
        "वामावर्त सीढ़ी सामाजिक संबंध और लाभदायक रिश्ते बढ़ाती है, आगे बढ़ने में मदद करती है।",
    ),
    "ENE": (
        "good",
        "Anticlockwise stairs bring happiness, joy and fun to the family.",
        "ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি পরিবারে সুখ, আনন্দ ও হাসি আনে।",
        "वामावर्त सीढ़ी परिवार में सुख, आनंद और मौज लाती है।",
    ),
    "ESE": (
        "good",
        "Clockwise stairs reduce anxiety and overthinking; anticlockwise does the reverse.",
        "ঘড়ির কাঁটার দিকে ওঠা সিঁড়ি দুশ্চিন্তা ও অতিরিক্ত ভাবনা কমায়; বিপরীত দিকে উল্টো ফল।",
        "दक्षिणावर्त सीढ़ी चिंता और अति-विचार घटाती है; वामावर्त में उल्टा फल।",
    ),
    "NE": (
        "neutral",
        "If unavoidable, anticlockwise stairs give clarity, new ideas and creativity.",
        "এড়ানো না গেলে, ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি চিন্তার স্বচ্ছতা, নতুন ভাবনা ও সৃজনশীলতা দেয়।",
        "टाल न सकें तो वामावर्त सीढ़ी विचारों की स्पष्टता, नए विचार और रचनात्मकता देती है।",
    ),
    "NNE": (
        "good",
        "Anticlockwise stairs improve immunity and speed recovery.",
        "ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি রোগপ্রতিরোধ ক্ষমতা বাড়ায়, দ্রুত সেরে উঠতে সাহায্য করে।",
        "वामावर्त सीढ़ी रोग-प्रतिरोधक क्षमता बढ़ाती है, जल्दी स्वस्थ होने में मदद करती है।",
    ),
    "NNW": (
        "good",
        "Anticlockwise stairs lay the foundation of a loving bond between the couple.",
        "ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি দম্পতির ভালোবাসার ভিত মজবুত করে।",
        "वामावर्त सीढ़ी दंपति के प्रेम की नींव मज़बूत करती है।",
    ),
    "N": (
        "good",
        "Anticlockwise stairs open opportunities for career and life.",
        "ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি কেরিয়ার ও জীবনে সুযোগ খোলে।",
        "वामावर्त सीढ़ी करियर और जीवन में अवसर खोलती है।",
    ),
    "NW": (
        "good",
        "Clockwise stairs bring help and support in personal and working life.",
        "ঘড়ির কাঁটার দিকে ওঠা সিঁড়ি ব্যক্তিগত ও কর্মজীবনে সাহায্য ও সমর্থন আনে।",
        "दक्षिणावर्त सीढ़ी निजी और कामकाजी जीवन में मदद और सहारा लाती है।",
    ),
    "SE": (
        "good",
        "Clockwise stairs help control anger and aggression; anticlockwise does the reverse.",
        "ঘড়ির কাঁটার দিকে ওঠা সিঁড়ি রাগ ও আক্রমণাত্মকতা নিয়ন্ত্রণে রাখে; বিপরীত দিকে উল্টো ফল।",
        "दक्षिणावर्त सीढ़ी क्रोध और आक्रामकता पर नियंत्रण रखती है; वामावर्त में उल्टा फल।",
    ),
    "S": (
        "best",
        "Clockwise stairs bring fame, goodwill and recognition; anticlockwise brings a bad name and restlessness.",
        "ঘড়ির কাঁটার দিকে ওঠা সিঁড়ি খ্যাতি, সুনাম ও স্বীকৃতি আনে; বিপরীত দিকে দুর্নাম ও অস্থিরতা।",
        "दक्षिणावर्त सीढ़ी यश, साख और पहचान लाती है; वामावर्त से बदनामी और बेचैनी।",
    ),
    "SSE": (
        "good",
        "Anticlockwise stairs build mental and physical strength and confidence.",
        "ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি মানসিক ও শারীরিক শক্তি এবং আত্মবিশ্বাস বাড়ায়।",
        "वामावर्त सीढ़ी मानसिक और शारीरिक शक्ति तथा आत्मविश्वास बढ़ाती है।",
    ),
    "SSW": (
        "good",
        "Always build clockwise here: it cuts wasted effort and resources and improves efficiency.",
        "এখানে সবসময় ঘড়ির কাঁটার দিকে সিঁড়ি করুন: পরিশ্রম ও সম্পদের অপচয় কমায়, দক্ষতা বাড়ায়।",
        "यहाँ हमेशा दक्षिणावर्त सीढ़ी बनाएँ: मेहनत और संसाधनों की बर्बादी घटती है, दक्षता बढ़ती है।",
    ),
    "SW": (
        "best",
        "Clockwise stairs give stability in career, relationships and life, and the urge to sharpen skills.",
        "ঘড়ির কাঁটার দিকে ওঠা সিঁড়ি কেরিয়ার, সম্পর্ক ও জীবনে স্থিতি দেয়, দক্ষতা শাণিত করার আগ্রহ বাড়ায়।",
        "दक्षिणावर्त सीढ़ी करियर, रिश्तों और जीवन में स्थिरता देती है, कौशल निखारने की इच्छा बढ़ाती है।",
    ),
    "W": (
        "best",
        "Anticlockwise stairs increase material gains; every effort finds a useful result.",
        "ঘড়ির কাঁটার বিপরীতে ওঠা সিঁড়ি বস্তুগত লাভ বাড়ায়; প্রতিটি চেষ্টা কাজের ফল দেয়।",
        "वामावर्त सीढ़ी भौतिक लाभ बढ़ाती है; हर प्रयास का उपयोगी परिणाम मिलता है।",
    ),
    "WNW": (
        "good",
        "Clockwise stairs keep emotions balanced and reduce tears over trifles.",
        "ঘড়ির কাঁটার দিকে ওঠা সিঁড়ি আবেগের ভারসাম্য রাখে, তুচ্ছ কারণে কান্না কমায়।",
        "दक्षिणावर्त सीढ़ी भावनात्मक संतुलन रखती है, छोटी बातों पर रोना घटाती है।",
    ),
    "WSW": (
        "good",
        "Clockwise stairs at home channel practice towards results; anticlockwise suits schools and institutes.",
        "বাড়িতে ঘড়ির কাঁটার দিকে ওঠা সিঁড়ি অনুশীলনকে ফলের দিকে চালিত করে; বিপরীত দিক শিক্ষাপ্রতিষ্ঠানের জন্য।",
        "घर में दक्षिणावर्त सीढ़ी अभ्यास को परिणाम की ओर ले जाती है; वामावर्त शिक्षण संस्थानों के लिए।",
    ),
}

# ---------------------------------------------------------------------- security guard room (pp. 58-59)
ZONE_EFFECTS["security-room"] = {
    "E": (
        "avoid",
        "The guard is swayed by strangers and busy playing leader.",
        "পাহারাদার অপরিচিতদের প্রভাবে পড়ে, নেতাগিরিতে ব্যস্ত থাকে।",
        "चौकीदार अजनबियों के प्रभाव में आता है, नेतागिरी में लगा रहता है।",
    ),
    "ENE": (
        "avoid",
        "The guard is busy with fun and forgets his duty.",
        "পাহারাদার মজায় ব্যস্ত থেকে দায়িত্ব ভোলে।",
        "चौकीदार मौज में लगा रहकर कर्तव्य भूलता है।",
    ),
    "ESE": (
        "good",
        "The guard tries hard to perform better.",
        "পাহারাদার আরও ভালো কাজ করতে সচেষ্ট হয়।",
        "चौकीदार बेहतर काम करने को प्रयासरत रहता है।",
    ),
    "NE": (
        "neutral",
        "Permitted, though the guard may sometimes lose alertness.",
        "অনুমোদিত, তবে পাহারাদার মাঝে মাঝে সতর্কতা হারাতে পারে।",
        "अनुमत, पर चौकीदार कभी-कभी सतर्कता खो सकता है।",
    ),
    "NNE": ("neutral", "Permitted.", "অনুমোদিত।", "अनुमत।"),
    "NNW": (
        "avoid",
        "The guard neglects duty for other matters.",
        "পাহারাদার অন্য বিষয়ে মন দিয়ে দায়িত্ব অবহেলা করে।",
        "चौकीदार दूसरी बातों में लगकर कर्तव्य की उपेक्षा करता है।",
    ),
    "N": (
        "avoid",
        "Creates hindrances for the owner and the guard does not stay.",
        "মালিকের বাধা সৃষ্টি করে, পাহারাদার টেকে না।",
        "मालिक के लिए बाधाएँ बनाता है, चौकीदार टिकता नहीं।",
    ),
    "NW": (
        "good",
        "The zone of support: a good place for the guard.",
        "সমর্থনের জোন: পাহারাদারের জন্য ভালো স্থান।",
        "सहारे का ज़ोन: चौकीदार के लिए अच्छा स्थान।",
    ),
    "SE": (
        "best",
        "The ideal place: all-round security for the household.",
        "আদর্শ স্থান: পরিবারের সর্বাঙ্গীণ নিরাপত্তা।",
        "आदर्श स्थान: परिवार की सर्वांगीण सुरक्षा।",
    ),
    "S": (
        "good",
        "Permitted: it eases security worries.",
        "অনুমোদিত: নিরাপত্তার দুশ্চিন্তা দূর করে।",
        "अनुमत: सुरक्षा की चिंता दूर करता है।",
    ),
    "SSE": (
        "good",
        "The zone of power and confidence strengthens the security set-up.",
        "শক্তি ও আত্মবিশ্বাসের জোন নিরাপত্তা ব্যবস্থা মজবুত করে।",
        "शक्ति और आत्मविश्वास का ज़ोन सुरक्षा व्यवस्था मज़बूत करता है।",
    ),
    "SSW": (
        "avoid",
        "Disposes of your security; thefts become frequent.",
        "নিরাপত্তা বিসর্জন যায়; ঘন ঘন চুরি হয়।",
        "सुरक्षा का विसर्जन होता है; बार-बार चोरी होती है।",
    ),
    "SW": (
        "good",
        "The guard becomes skilled at his duty.",
        "পাহারাদার নিজের কাজে দক্ষ হয়ে ওঠে।",
        "चौकीदार अपने काम में कुशल बनता है।",
    ),
    "W": (
        "avoid",
        "The guard keeps looking for a new job and is hard to retain.",
        "পাহারাদার নতুন কাজ খোঁজে, তাকে রাখা কঠিন হয়।",
        "चौकीदार नई नौकरी ढूँढता रहता है, उसे रखना कठिन होता है।",
    ),
    "WNW": ("good", "Permitted.", "অনুমোদিত।", "अनुमत।"),
    "WSW": (
        "good",
        "The guard uses knowledge and wit to protect your interests.",
        "পাহারাদার জ্ঞান ও বুদ্ধি দিয়ে আপনার স্বার্থ রক্ষা করে।",
        "चौकीदार ज्ञान और सूझ-बूझ से आपके हितों की रक्षा करता है।",
    ),
}

# ---------------------------------------------------------------------- pets (pp. 60-61)
ZONE_EFFECTS["pet-place"] = {
    "E": ("good", "Pets stay healthy.", "পোষ্য সুস্থ থাকে।", "पालतू स्वस्थ रहते हैं।"),
    "ENE": (
        "good",
        "Pets stay healthy and active.",
        "পোষ্য সুস্থ ও চঞ্চল থাকে।",
        "पालतू स्वस्थ और सक्रिय रहते हैं।",
    ),
    "ESE": (
        "good",
        "Permitted, with no ill effect.",
        "অনুমোদিত, কোনো কুফল নেই।",
        "अनुमत, कोई दुष्प्रभाव नहीं।",
    ),
    "NE": (
        "avoid",
        "Brings low mood to the home and shortens the pet's life.",
        "বাড়িতে বিষণ্ণতা আনে, পোষ্যের আয়ু কমায়।",
        "घर में उदासी लाता है, पालतू की आयु घटाता है।",
    ),
    "NNE": ("good", "Permitted.", "অনুমোদিত।", "अनुमत।"),
    "NNW": (
        "good",
        "Pets become the centre of attention.",
        "পোষ্য সবার মনোযোগের কেন্দ্র হয়।",
        "पालतू सबके आकर्षण का केंद्र बनते हैं।",
    ),
    "N": ("good", "Permitted.", "অনুমোদিত।", "अनुमत।"),
    "NW": ("good", "Permitted.", "অনুমোদিত।", "अनुमत।"),
    "SE": ("avoid", "Pets stay irritable.", "পোষ্য খিটখিটে থাকে।", "पालतू चिड़चिड़े रहते हैं।"),
    "S": ("good", "Permitted.", "অনুমোদিত।", "अनुमत।"),
    "SSE": (
        "best",
        "The ideal place: pets stay alert and healthy.",
        "আদর্শ স্থান: পোষ্য সজাগ ও সুস্থ থাকে।",
        "आदर्श स्थान: पालतू सतर्क और स्वस्थ रहते हैं।",
    ),
    "SSW": (
        "avoid",
        "Constant trouble with pets; they drift away from the home.",
        "পোষ্য নিয়ে লেগে থাকা সমস্যা; তারা বাড়ি থেকে দূরে সরে যায়।",
        "पालतू से लगातार परेशानी; वे घर से दूर चले जाते हैं।",
    ),
    "SW": (
        "good",
        "Pets learn commands and train quickly.",
        "পোষ্য দ্রুত নির্দেশ বোঝে ও প্রশিক্ষিত হয়।",
        "पालतू जल्दी आदेश समझते और प्रशिक्षित होते हैं।",
    ),
    "W": ("good", "Permitted.", "অনুমোদিত।", "अनुमत।"),
    "WNW": (
        "avoid",
        "Brings sorrow to the owner.",
        "মালিকের দুঃখের কারণ হয়।",
        "मालिक के दुख का कारण बनता है।",
    ),
    "WSW": ("good", "Permitted.", "অনুমোদিত।", "अनुमत।"),
}

# ---------------------------------------------------------------------- puja room (pp. 62-63)
# The source names the worship suited to each zone; "puja" here is the deity to keep.
ZONE_EFFECTS["temple"] = {
    "E": (
        "good",
        "Good for those in politics or government: favour from seniors. Suited worship: Ram Darbar, Lakshmi-Vishnu.",
        "রাজনীতি বা সরকারি কাজে থাকলে ভালো: ঊর্ধ্বতনের আনুকূল্য মেলে। উপযুক্ত পূজা: রাম দরবার, লক্ষ্মী-বিষ্ণু।",
        "राजनीति या सरकारी सेवा वालों के लिए अच्छा: वरिष्ठों की कृपा मिलती है। उपयुक्त पूजा: राम दरबार, लक्ष्मी-विष्णु।",
    ),
    "ENE": (
        "good",
        "Helps cope with daily stress and recharge quickly. Suited worship: Radha-Krishna.",
        "দৈনন্দিন চাপ সামলাতে ও দ্রুত সতেজ হতে সাহায্য করে। উপযুক্ত পূজা: রাধা-কৃষ্ণ।",
        "रोज़ के तनाव से निपटने और जल्दी तरोताज़ा होने में मदद करता है। उपयुक्त पूजा: राधा-कृष्ण।",
    ),
    "ESE": (
        "avoid",
        "Brings restlessness and anxiety; not advised except for stock traders.",
        "অস্থিরতা ও দুশ্চিন্তা আনে; শেয়ার ব্যবসায়ী ছাড়া অন্যদের জন্য নয়।",
        "बेचैनी और चिंता लाता है; शेयर कारोबारियों के सिवा दूसरों के लिए नहीं।",
    ),
    "NE": (
        "best",
        "The ideal zone: the home is blessed with clarity and divine guidance. Suited worship: Panchdev, Shiv Parivar.",
        "আদর্শ জোন: বাড়ি আশীর্বাদ পায়, মনের স্বচ্ছতা ও দৈব নির্দেশ মেলে। উপযুক্ত পূজা: পঞ্চদেব, শিব পরিবার।",
        "आदर्श ज़ोन: घर पर कृपा होती है, मन की स्पष्टता और दैवी मार्गदर्शन मिलता है। उपयुक्त पूजा: पंचदेव, शिव परिवार।",
    ),
    "NNE": (
        "good",
        "Worship for health and vitality. Suited worship: Dhanvantari, the Ashwini Kumars.",
        "স্বাস্থ্য ও প্রাণশক্তির জন্য পূজা। উপযুক্ত পূজা: ধন্বন্তরি, অশ্বিনীকুমার।",
        "स्वास्थ्य और जीवनशक्ति के लिए पूजा। उपयुक्त पूजा: धन्वंतरि, अश्विनी कुमार।",
    ),
    "NNW": (
        "neutral",
        "Only for tantric rites; avoid ordinary worship here.",
        "শুধু তান্ত্রিক অনুষ্ঠানের জন্য; সাধারণ পূজা এখানে করবেন না।",
        "केवल तांत्रिक अनुष्ठानों के लिए; सामान्य पूजा यहाँ न करें।",
    ),
    "N": (
        "neutral",
        "Only for Lakshmi and Ganesha worship; avoid others here.",
        "শুধু লক্ষ্মী ও গণেশ পূজার জন্য; অন্য পূজা এখানে করবেন না।",
        "केवल लक्ष्मी और गणेश पूजा के लिए; दूसरी पूजा यहाँ न करें।",
    ),
    "NW": (
        "neutral",
        "The ideal zone for ancestral (pitru) worship.",
        "পিতৃপূজার জন্য আদর্শ জোন।",
        "पितृ पूजा के लिए आदर्श ज़ोन।",
    ),
    "SE": (
        "avoid",
        "Apart from Durga worship, it brings accidents and fear of losing money.",
        "দুর্গাপূজা ছাড়া অন্য পূজায় দুর্ঘটনা ও অর্থহানির ভয় আসে।",
        "दुर्गा पूजा के सिवा दूसरी पूजा से दुर्घटना और धन हानि का डर आता है।",
    ),
    "S": (
        "neutral",
        "Best for Kali worship and deep meditation, ineffective for others.",
        "কালীপূজা ও গভীর ধ্যানের জন্য সেরা, অন্য পূজায় ফল কম।",
        "काली पूजा और गहरे ध्यान के लिए सर्वोत्तम, दूसरी पूजा में असर कम।",
    ),
    "SSE": (
        "neutral",
        "Hanuman worship gives strength and confidence; other worship is less effective.",
        "হনুমান পূজা শক্তি ও আত্মবিশ্বাস দেয়; অন্য পূজায় ফল কম।",
        "हनुमान पूजा शक्ति और आत्मविश्वास देती है; दूसरी पूजा में असर कम।",
    ),
    "SSW": (
        "avoid",
        "Avoid worship here: it brings losses and poor digestion.",
        "এখানে পূজা করবেন না: ক্ষতি ও হজমের গোলমাল হয়।",
        "यहाँ पूजा न करें: हानि और अपच होती है।",
    ),
    "SW": (
        "avoid",
        "Slows recovery of dues and financial growth; only Vishwakarma and ancestral worship suit it.",
        "পাওনা আদায় ও আর্থিক উন্নতি ধীর করে; শুধু বিশ্বকর্মা ও পিতৃপূজা চলে।",
        "बकाया वसूली और आर्थिक उन्नति धीमी करता है; केवल विश्वकर्मा और पितृ पूजा उचित।",
    ),
    "W": (
        "neutral",
        "Ideal for worship of the Guru and Mother Earth, bringing abundance; avoid other worship.",
        "গুরু ও ধরিত্রী মাতার পূজার জন্য আদর্শ, প্রাচুর্য আনে; অন্য পূজা করবেন না।",
        "गुरु और धरती माता की पूजा के लिए आदर्श, समृद्धि लाता है; दूसरी पूजा न करें।",
    ),
    "WNW": (
        "avoid",
        "Avoid worship and meditation here: piles and bowel trouble are warned of.",
        "এখানে পূজা ও ধ্যান করবেন না: অর্শ ও মলত্যাগের সমস্যার সতর্কতা।",
        "यहाँ पूजा और ध्यान न करें: बवासीर और मल-त्याग की समस्या की चेतावनी।",
    ),
    "WSW": (
        "neutral",
        "Saraswati worship here gives knowledge; avoid other worship.",
        "এখানে সরস্বতী পূজা জ্ঞান দেয়; অন্য পূজা করবেন না।",
        "यहाँ सरस्वती पूजा ज्ञान देती है; दूसरी पूजा न करें।",
    ),
}

# ---------------------------------------------------------------------- kitchen (pp. 64-65)
ZONE_EFFECTS["kitchen"] = {
    "E": (
        "neutral",
        "Average results for money and social ties; a green stone slab under the burner is advised.",
        "অর্থ ও সামাজিক যোগাযোগে মাঝারি ফল; চুলার নিচে সবুজ পাথরের স্ল্যাব দিন।",
        "धन और सामाजिक संबंधों में औसत फल; चूल्हे के नीचे हरे पत्थर की स्लैब लगाएँ।",
    ),
    "ENE": (
        "avoid",
        "The family craves fun and enjoyment but cannot find it.",
        "পরিবার আনন্দ ও বিনোদনের জন্য ব্যাকুল হয়, কিন্তু পায় না।",
        "परिवार आनंद और मनोरंजन को तरसता है, पर पाता नहीं।",
    ),
    "ESE": (
        "avoid",
        "Constant family clashes; diabetes, blood pressure and weight gain are warned of for the men.",
        "পরিবারে লেগে থাকা ঝগড়া; পুরুষদের ডায়াবেটিস, রক্তচাপ ও মেদবৃদ্ধির সতর্কতা।",
        "परिवार में लगातार कलह; पुरुषों को मधुमेह, रक्तचाप और मोटापे की चेतावनी।",
    ),
    "NE": (
        "avoid",
        "Confusion and loss of mental clarity, restlessness, fear and sadness; a yellow stone slab under the burner is advised.",
        "বিভ্রান্তি, মনের স্বচ্ছতা হারানো, অস্থিরতা, ভয় ও বিষাদ; চুলার নিচে হলুদ পাথরের স্ল্যাব দিন।",
        "भ्रम, मन की स्पष्टता खोना, बेचैनी, डर और उदासी; चूल्हे के नीचे पीले पत्थर की स्लैब लगाएँ।",
    ),
    "NNE": (
        "avoid",
        "Harms health; the family needs regular medication.",
        "স্বাস্থ্যের ক্ষতি করে; পরিবারকে নিয়মিত ওষুধ খেতে হয়।",
        "स्वास्थ्य को नुकसान; परिवार को नियमित दवा लेनी पड़ती है।",
    ),
    "NNW": (
        "avoid",
        "Disturbs intimacy between the couple; bladder and urinary trouble are warned of. A green (Baroda) stone under the burner is advised.",
        "দম্পতির ঘনিষ্ঠতা নষ্ট করে; মূত্রথলি ও প্রস্রাবের সমস্যার সতর্কতা। চুলার নিচে সবুজ (বরোদা) পাথর দিন।",
        "दंपति की निकटता बिगाड़ता है; मूत्राशय और पेशाब की समस्या की चेतावनी। चूल्हे के नीचे हरा (बड़ौदा) पत्थर लगाएँ।",
    ),
    "N": (
        "avoid",
        "Hampers career and sales, and food tastes poor; a green stone slab under the burner is advised.",
        "কেরিয়ার ও বিক্রি কমায়, রান্নায় স্বাদ আসে না; চুলার নিচে সবুজ পাথরের স্ল্যাব দিন।",
        "करियर और बिक्री घटाता है, खाने में स्वाद नहीं आता; चूल्हे के नीचे हरे पत्थर की स्लैब लगाएँ।",
    ),
    "NW": (
        "avoid",
        "Weakens support for the family; a yellow stone slab under the burner is advised.",
        "পরিবারের সহায়তা কমায়; চুলার নিচে হলুদ পাথরের স্ল্যাব দিন।",
        "परिवार का सहारा घटाता है; चूल्हे के नीचे पीले पत्थर की स्लैब लगाएँ।",
    ),
    "SE": (
        "good",
        "Improves cash in hand, drive and recovery of stuck payments, but raises aggression; a green stone slab is advised.",
        "হাতে নগদ, উদ্যম ও আটকে থাকা পাওনা আদায় বাড়ে, তবে রাগও বাড়ে; সবুজ পাথরের স্ল্যাব দিন।",
        "हाथ में नकदी, उत्साह और अटके भुगतान की वसूली बढ़ती है, पर क्रोध भी; हरे पत्थर की स्लैब लगाएँ।",
    ),
    "S": (
        "good",
        "Brings fame and recognition and a relaxed life; a yellow stone slab is advised. Do not store food items in the South.",
        "খ্যাতি, স্বীকৃতি ও আরামের জীবন আনে; হলুদ পাথরের স্ল্যাব দিন। দক্ষিণে খাদ্যসামগ্রী রাখবেন না।",
        "यश, पहचान और आरामदायक जीवन लाता है; पीले पत्थर की स्लैब लगाएँ। दक्षिण में खाद्य सामग्री न रखें।",
    ),
    "SSE": (
        "best",
        "The ideal zone: strength and confidence for the family and recovery of blocked payments.",
        "আদর্শ জোন: পরিবারের শক্তি ও আত্মবিশ্বাস, আটকে থাকা পাওনা আদায়।",
        "आदर्श ज़ोन: परिवार को शक्ति और आत्मविश्वास, अटके भुगतान की वसूली।",
    ),
    "SSW": (
        "avoid",
        "Severe clashes between father and son, rising expenses and health hazards.",
        "বাবা-ছেলের মধ্যে তীব্র সংঘাত, খরচ বৃদ্ধি ও স্বাস্থ্যঝুঁকি।",
        "पिता-पुत्र में तीखा टकराव, ख़र्च बढ़ना और स्वास्थ्य जोखिम।",
    ),
    "SW": (
        "avoid",
        "Skills go unused, career and home relations unsettle, children's marriages are delayed; a yellow stone slab is advised.",
        "দক্ষতা কাজে লাগে না, কেরিয়ার ও পারিবারিক সম্পর্কে অস্থিরতা, সন্তানের বিয়েতে দেরি; হলুদ পাথরের স্ল্যাব দিন।",
        "कौशल काम नहीं आता, करियर और घर के रिश्तों में अस्थिरता, बच्चों के विवाह में देर; पीले पत्थर की स्लैब लगाएँ।",
    ),
    "W": (
        "best",
        "An ideal zone: steady income and good health for the family; a yellow stone slab is advised.",
        "আদর্শ জোন: পরিবারের নিয়মিত আয় ও সুস্বাস্থ্য; হলুদ পাথরের স্ল্যাব দিন।",
        "आदर्श ज़ोन: परिवार को निरंतर आय और अच्छा स्वास्थ्य; पीले पत्थर की स्लैब लगाएँ।",
    ),
    "WNW": (
        "neutral",
        "Good for the family overall, though the wife may complain about the husband's habits.",
        "সার্বিকভাবে পরিবারের জন্য ভালো, তবে স্ত্রী স্বামীর অভ্যাস নিয়ে অভিযোগ করতে পারেন।",
        "कुल मिलाकर परिवार के लिए अच्छा, पर पत्नी पति की आदतों की शिकायत कर सकती है।",
    ),
    "WSW": (
        "avoid",
        "Savings suffer and children's marks fall short of their effort; lung trouble is warned of.",
        "সঞ্চয় কমে, সন্তানদের পরিশ্রম অনুযায়ী ফল হয় না; ফুসফুসের সমস্যার সতর্কতা।",
        "बचत घटती है, बच्चों को मेहनत के अनुसार अंक नहीं मिलते; फेफड़ों की समस्या की चेतावनी।",
    ),
}

# ---------------------------------------------------------------------- open area / balcony (pp. 66-67)
ZONE_EFFECTS["balcony"] = {
    "E": (
        "avoid",
        "The family keeps to itself and places little value on society.",
        "পরিবার নিজেদের মধ্যে গুটিয়ে থাকে, সমাজকে গুরুত্ব দেয় না।",
        "परिवार अपने में सिमटा रहता है, समाज को महत्व नहीं देता।",
    ),
    "ENE": (
        "avoid",
        "Joy and refreshment slip away; old memories keep recurring.",
        "আনন্দ ও সতেজতা হারায়; পুরনো স্মৃতি বারবার ফিরে আসে।",
        "आनंद और ताज़गी खो जाती है; पुरानी यादें बार-बार लौटती हैं।",
    ),
    "ESE": (
        "avoid",
        "Thoughts churn without conclusion, bringing stress and anxiety.",
        "চিন্তা ঘুরপাক খায়, সিদ্ধান্তে পৌঁছায় না; মানসিক চাপ ও দুশ্চিন্তা বাড়ে।",
        "विचार घूमते रहते हैं, निष्कर्ष नहीं निकलता; तनाव और चिंता बढ़ती है।",
    ),
    "NE": (
        "best",
        "New ideas and clear goals for the future, with room for growth.",
        "নতুন ভাবনা ও ভবিষ্যতের স্পষ্ট লক্ষ্য, বিকাশের সুযোগ।",
        "नए विचार और भविष्य के स्पष्ट लक्ष्य, विकास की गुंजाइश।",
    ),
    "NNE": (
        "good",
        "Keeps immunity strong and supports good health.",
        "রোগপ্রতিরোধ ক্ষমতা মজবুত রাখে, সুস্বাস্থ্যে সহায়ক।",
        "रोग-प्रतिरोधक क्षमता मज़बूत रखता है, अच्छे स्वास्थ्य में सहायक।",
    ),
    "NNW": (
        "avoid",
        "Fantasy and unrealistic expectations of the partner strain married life.",
        "কল্পনাবিলাস ও সঙ্গীর কাছে অবাস্তব প্রত্যাশা দাম্পত্যে টান ধরায়।",
        "कल्पना और साथी से अवास्तविक अपेक्षाएँ दांपत्य में खिंचाव लाती हैं।",
    ),
    "N": (
        "neutral",
        "Raises career expectations beyond one's skills, which can strain finances.",
        "দক্ষতার চেয়ে বেশি কেরিয়ার-প্রত্যাশা তৈরি হয়, যা আর্থিক চাপ আনতে পারে।",
        "कौशल से अधिक करियर अपेक्षाएँ बनती हैं, जो आर्थिक दबाव ला सकती हैं।",
    ),
    "NW": (
        "neutral",
        "More readiness to help others, but also higher expectations of return.",
        "অন্যকে সাহায্যের প্রবণতা বাড়ে, তবে প্রতিদানের প্রত্যাশাও বাড়ে।",
        "दूसरों की मदद की प्रवृत्ति बढ़ती है, पर बदले की अपेक्षा भी।",
    ),
    "SE": (
        "avoid",
        "Hurts financial gains; hurdles keep desired results away.",
        "আর্থিক লাভে ক্ষতি; বাধার কারণে কাঙ্ক্ষিত ফল মেলে না।",
        "आर्थिक लाभ को नुकसान; बाधाओं से मनचाहा फल नहीं मिलता।",
    ),
    "S": (
        "avoid",
        "Restless, dream-filled sleep and a reputation open to misreading.",
        "স্বপ্নে ভরা অস্থির ঘুম; সমাজে ভাবমূর্তি ভুল বোঝার শিকার হয়।",
        "सपनों से भरी बेचैन नींद; समाज में छवि ग़लत समझी जाती है।",
    ),
    "SSE": (
        "avoid",
        "The urge to feel strong grows, but the mind fills with insecurity and fear.",
        "শক্তিশালী হওয়ার তাগিদ বাড়ে, কিন্তু মন নিরাপত্তাহীনতা ও ভয়ে ভরে।",
        "मज़बूत बनने की चाह बढ़ती है, पर मन असुरक्षा और डर से भरता है।",
    ),
    "SSW": (
        "avoid",
        "Financial losses: decisions misfire and investments turn into bad debts.",
        "আর্থিক ক্ষতি: সিদ্ধান্ত ভুল হয়, বিনিয়োগ অনাদায়ী ঋণে পরিণত হয়।",
        "आर्थिक हानि: निर्णय ग़लत होते हैं, निवेश डूबे कर्ज़ में बदलते हैं।",
    ),
    "SW": (
        "avoid",
        "Unrealistic expectations sour relationships and delay marriage.",
        "অবাস্তব প্রত্যাশা সম্পর্ক তিক্ত করে, বিয়েতে দেরি হয়।",
        "अवास्तविक अपेक्षाएँ रिश्तों में कड़वाहट लाती हैं, विवाह में देर होती है।",
    ),
    "W": (
        "good",
        "Efforts turn into profit and happiness.",
        "পরিশ্রম লাভ ও সুখে পরিণত হয়।",
        "मेहनत लाभ और सुख में बदलती है।",
    ),
    "WNW": (
        "good",
        "Helps keep emotions balanced and release blockages.",
        "আবেগের ভারসাম্য রাখতে ও জমে থাকা অনুভূতি মুক্ত করতে সাহায্য করে।",
        "भावनाओं का संतुलन रखने और दबी भावनाएँ निकालने में मदद करता है।",
    ),
    "WSW": (
        "good",
        "Children practise more and earn excellent grades.",
        "সন্তানরা বেশি অনুশীলন করে, চমৎকার ফল করে।",
        "बच्चे ज़्यादा अभ्यास करते हैं, उत्कृष्ट अंक पाते हैं।",
    ),
}

# ---------------------------------------------------------------------- television (pp. 68-69)
ZONE_EFFECTS["television-music-system"] = {
    "E": (
        "good",
        "Builds social awareness and connection; good for politicians.",
        "সামাজিক সচেতনতা ও যোগাযোগ বাড়ায়; রাজনীতিকদের জন্য ভালো।",
        "सामाजिक जागरूकता और जुड़ाव बढ़ाता है; राजनेताओं के लिए अच्छा।",
    ),
    "ENE": (
        "best",
        "The ideal zone: fills the home with fun and energy and refreshes viewers.",
        "আদর্শ জোন: বাড়ি আনন্দ ও উদ্যমে ভরে, দর্শকরা সতেজ হন।",
        "आदर्श ज़ोन: घर आनंद और ऊर्जा से भरता है, दर्शक तरोताज़ा होते हैं।",
    ),
    "ESE": (
        "good",
        "Helps overcome stress and anxiety.",
        "মানসিক চাপ ও দুশ্চিন্তা কাটাতে সাহায্য করে।",
        "तनाव और चिंता से उबरने में मदद करता है।",
    ),
    "NE": (
        "neutral",
        "Viewers talk about meditation more than they practise it.",
        "দর্শকরা ধ্যান করার চেয়ে ধ্যান নিয়ে বেশি ভাবেন।",
        "दर्शक ध्यान करने से ज़्यादा ध्यान के बारे में सोचते हैं।",
    ),
    "NNE": (
        "avoid",
        "Over-concern with health ends in poor health and low immunity.",
        "স্বাস্থ্য নিয়ে অতিরিক্ত দুশ্চিন্তা শেষে দুর্বল স্বাস্থ্য ও কম রোগপ্রতিরোধ আনে।",
        "स्वास्थ्य की अति-चिंता अंततः कमज़ोर स्वास्थ्य और कम प्रतिरोधक क्षमता लाती है।",
    ),
    "NNW": (
        "avoid",
        "Encourages unsuitable viewing that spills into real life.",
        "অনুপযুক্ত দেখার প্রবণতা বাড়ায়, যার প্রভাব বাস্তব জীবনে পড়ে।",
        "अनुचित देखने की प्रवृत्ति बढ़ाता है, जिसका असर वास्तविक जीवन पर पड़ता है।",
    ),
    "N": (
        "good",
        "Gives better career vision and a search for new avenues.",
        "কেরিয়ার নিয়ে স্পষ্ট দৃষ্টি ও নতুন পথের খোঁজ দেয়।",
        "करियर की बेहतर दृष्टि और नए रास्तों की खोज देता है।",
    ),
    "NW": (
        "good",
        "Helps attract support for one's causes when needed.",
        "প্রয়োজনে নিজের কাজে সমর্থন জোগাড় করতে সাহায্য করে।",
        "ज़रूरत पड़ने पर अपने काम के लिए समर्थन जुटाने में मदद करता है।",
    ),
    "SE": (
        "neutral",
        "Interest turns to money matters and action thrillers.",
        "আগ্রহ অর্থ সংক্রান্ত অনুষ্ঠান ও অ্যাকশন থ্রিলারের দিকে যায়।",
        "रुचि धन संबंधी कार्यक्रमों और एक्शन थ्रिलर की ओर जाती है।",
    ),
    "S": (
        "good",
        "Relaxes completely and supports sound sleep.",
        "পুরোপুরি বিশ্রাম দেয়, গভীর ঘুমে সাহায্য করে।",
        "पूरा आराम देता है, गहरी नींद में मदद करता है।",
    ),
    "SSE": (
        "good",
        "Draws viewers to fitness, yoga and nutrition.",
        "দর্শকদের ফিটনেস, যোগ ও পুষ্টির দিকে টানে।",
        "दर्शकों को फ़िटनेस, योग और पोषण की ओर खींचता है।",
    ),
    "SSW": (
        "avoid",
        "A waste of time and money; decisions based on it go wrong and the set needs frequent repair.",
        "সময় ও অর্থের অপচয়; এর ভিত্তিতে নেওয়া সিদ্ধান্ত ভুল হয়, যন্ত্র বারবার সারাতে হয়।",
        "समय और धन की बर्बादी; इसके आधार पर लिए निर्णय ग़लत होते हैं, सेट बार-बार ख़राब होता है।",
    ),
    "SW": (
        "good",
        "Works as a skill builder.",
        "দক্ষতা বাড়ানোর মাধ্যম হয়।",
        "कौशल बढ़ाने का माध्यम बनता है।",
    ),
    "W": (
        "good",
        "Brings useful, profitable information, especially for traders.",
        "কাজের ও লাভজনক তথ্য আনে, বিশেষত ব্যবসায়ীদের জন্য।",
        "उपयोगी और लाभदायक जानकारी लाता है, ख़ासकर व्यापारियों के लिए।",
    ),
    "WNW": (
        "avoid",
        "Brings low moods and tearfulness.",
        "বিষণ্ণতা ও কান্নার প্রবণতা আনে।",
        "उदासी और रोने की प्रवृत्ति लाता है।",
    ),
    "WSW": (
        "avoid",
        "Disturbs children's study unless viewing is limited to educational programmes.",
        "সন্তানদের পড়াশোনায় ব্যাঘাত ঘটায়, যদি না শুধু শিক্ষামূলক অনুষ্ঠান দেখানো হয়।",
        "बच्चों की पढ़ाई में बाधा डालता है, जब तक केवल शैक्षिक कार्यक्रम न दिखाए जाएँ।",
    ),
}

# ---------------------------------------------------------------------- computer (pp. 70-71)
# The source reads a computer by its purpose in each zone rather than as good or bad.
ZONE_EFFECTS["computer"] = {
    "E": (
        "good",
        "For staying connected and informed about the world around you.",
        "চারপাশের জগতের সঙ্গে যোগাযোগ ও খবরাখবর রাখার জন্য।",
        "आसपास की दुनिया से जुड़े रहने और जानकारी रखने के लिए।",
    ),
    "ENE": (
        "neutral",
        "For games, music and entertainment.",
        "খেলা, গান ও বিনোদনের জন্য।",
        "खेल, संगीत और मनोरंजन के लिए।",
    ),
    "ESE": (
        "good",
        "For data entry, complex calculation and research.",
        "ডেটা এন্ট্রি, জটিল হিসাব ও গবেষণার জন্য।",
        "डेटा एंट्री, जटिल गणना और शोध के लिए।",
    ),
    "NE": (
        "good",
        "For spiritual content and creative work that needs new ideas.",
        "আধ্যাত্মিক বিষয় ও নতুন ভাবনার সৃজনশীল কাজের জন্য।",
        "आध्यात्मिक सामग्री और नए विचारों वाले रचनात्मक काम के लिए।",
    ),
    "NNE": (
        "neutral",
        "Useful for health information.",
        "স্বাস্থ্য সংক্রান্ত তথ্যের জন্য কাজে লাগে।",
        "स्वास्थ्य संबंधी जानकारी के लिए उपयोगी।",
    ),
    "NNW": (
        "avoid",
        "Invites unsuitable browsing; keep it away from growing children.",
        "অনুপযুক্ত ব্রাউজিংয়ের ঝোঁক বাড়ায়; বেড়ে ওঠা সন্তানদের থেকে দূরে রাখুন।",
        "अनुचित ब्राउज़िंग की प्रवृत्ति बढ़ाता है; बढ़ते बच्चों से दूर रखें।",
    ),
    "N": (
        "best",
        "For career growth and finding new opportunities.",
        "কেরিয়ারের উন্নতি ও নতুন সুযোগ খোঁজার জন্য।",
        "करियर की उन्नति और नए अवसर खोजने के लिए।",
    ),
    "NW": (
        "good",
        "Helps when needed and brings timely support from contacts.",
        "প্রয়োজনে কাজে আসে, পরিচিতদের কাছ থেকে সময়মতো সাহায্য আনে।",
        "ज़रूरत पर काम आता है, परिचितों से समय पर मदद लाता है।",
    ),
    "SE": (
        "good",
        "Ideal for keeping cash balances and accounts.",
        "নগদ হিসাব ও খাতাপত্র রাখার জন্য আদর্শ।",
        "नकद हिसाब और खाते रखने के लिए आदर्श।",
    ),
    "S": (
        "good",
        "Work done here brings admiration and fame.",
        "এখানে করা কাজ প্রশংসা ও খ্যাতি আনে।",
        "यहाँ किया काम प्रशंसा और यश लाता है।",
    ),
    "SSE": (
        "good",
        "Long hours of work without tiring.",
        "ক্লান্ত না হয়ে দীর্ঘক্ষণ কাজ করা যায়।",
        "बिना थके लंबे समय तक काम किया जा सकता है।",
    ),
    "SSW": (
        "avoid",
        "Seldom used, often under repair, and work on it leads to losses, especially in share trading.",
        "কম ব্যবহার হয়, প্রায়ই সারাতে হয়; এতে করা কাজে ক্ষতি, বিশেষত শেয়ার ব্যবসায়।",
        "कम उपयोग होता है, अक्सर ख़राब रहता है; इस पर किया काम हानि देता है, ख़ासकर शेयर कारोबार में।",
    ),
    "SW": (
        "good",
        "Very good for skilled work such as design.",
        "ডিজাইনের মতো দক্ষতার কাজে খুব ভালো।",
        "डिज़ाइन जैसे कौशल वाले काम के लिए बहुत अच्छा।",
    ),
    "W": (
        "good",
        "Brings profitable information, especially for share traders.",
        "লাভজনক তথ্য আনে, বিশেষত শেয়ার ব্যবসায়ীদের জন্য।",
        "लाभदायक जानकारी लाता है, ख़ासकर शेयर कारोबारियों के लिए।",
    ),
    "WNW": (
        "neutral",
        "Can be used to counter low mood and stress.",
        "বিষণ্ণতা ও মানসিক চাপ কাটাতে ব্যবহার করা যায়।",
        "उदासी और तनाव से निपटने में उपयोग हो सकता है।",
    ),
    "WSW": (
        "good",
        "Good for learning; children can use it to study, especially accountancy.",
        "শেখার জন্য ভালো; সন্তানরা পড়াশোনায়, বিশেষত হিসাবশাস্ত্রে, ব্যবহার করতে পারে।",
        "सीखने के लिए अच्छा; बच्चे पढ़ाई, ख़ासकर लेखाशास्त्र, में उपयोग कर सकते हैं।",
    ),
}

# ---------------------------------------------------------------------- washing machine (pp. 72-73)
ZONE_EFFECTS["washing-area"] = {
    "E": (
        "avoid",
        "The family keeps worrying about its social image.",
        "পরিবার সামাজিক ভাবমূর্তি নিয়ে দুশ্চিন্তায় থাকে।",
        "परिवार अपनी सामाजिक छवि को लेकर चिंतित रहता है।",
    ),
    "ENE": (
        "avoid",
        "The mind stays busy with worries even during leisure.",
        "অবসরেও মন দুশ্চিন্তায় ব্যস্ত থাকে।",
        "फ़ुरसत में भी मन चिंताओं में लगा रहता है।",
    ),
    "ESE": (
        "best",
        "The ideal zone: it calms the churning mind and helps good decisions.",
        "আদর্শ জোন: মনের অস্থিরতা শান্ত করে, ভালো সিদ্ধান্ত নিতে সাহায্য করে।",
        "आदर्श ज़ोन: मन की उथल-पुथल शांत करता है, अच्छे निर्णय में मदद करता है।",
    ),
    "NE": (
        "avoid",
        "Pointless over-analysis, anxiety and headaches.",
        "অর্থহীন অতিবিশ্লেষণ, দুশ্চিন্তা ও মাথাব্যথা।",
        "बेमतलब अति-विश्लेषण, चिंता और सिरदर्द।",
    ),
    "NNE": (
        "avoid",
        "Fussiness about food ends in poor health.",
        "খাবার নিয়ে খুঁতখুঁতে ভাব শেষে স্বাস্থ্যহানি ঘটায়।",
        "खाने को लेकर नुक्ताचीनी अंततः स्वास्थ्य बिगाड़ती है।",
    ),
    "NNW": (
        "avoid",
        "The mind keeps dwelling on intimate matters.",
        "মন বারবার দাম্পত্য ঘনিষ্ঠতার বিষয়ে ঘোরে।",
        "मन बार-बार दांपत्य निकटता के विषयों में उलझता है।",
    ),
    "N": (
        "avoid",
        "Constant doubt about one's job hampers career growth.",
        "চাকরি নিয়ে লেগে থাকা দ্বিধা কেরিয়ারের উন্নতি আটকায়।",
        "नौकरी को लेकर लगातार दुविधा करियर की उन्नति रोकती है।",
    ),
    "NW": (
        "good",
        "A positive place: support from people and banks.",
        "ইতিবাচক স্থান: মানুষ ও ব্যাংকের সহায়তা মেলে।",
        "सकारात्मक स्थान: लोगों और बैंकों से सहायता मिलती है।",
    ),
    "SE": (
        "neutral",
        "Thoughts revolve around cash and making more money.",
        "চিন্তা নগদ টাকা ও আরও আয়ের চারপাশে ঘোরে।",
        "विचार नकदी और अधिक कमाई के इर्द-गिर्द घूमते हैं।",
    ),
    "S": (
        "avoid",
        "Disturbs sleep with anxious overthinking.",
        "উদ্বিগ্ন অতিভাবনায় ঘুম নষ্ট করে।",
        "चिंतित अति-विचार से नींद ख़राब करता है।",
    ),
    "SSE": (
        "neutral",
        "Concern about health, strength and self-confidence grows.",
        "স্বাস্থ্য, শক্তি ও আত্মবিশ্বাস নিয়ে চিন্তা বাড়ে।",
        "स्वास्थ्य, शक्ति और आत्मविश्वास को लेकर चिंता बढ़ती है।",
    ),
    "SSW": (
        "avoid",
        "Time is wasted on trivia, decisions bring losses and the machine needs frequent repair.",
        "তুচ্ছ বিষয়ে সময় নষ্ট, সিদ্ধান্তে ক্ষতি, যন্ত্র বারবার সারাতে হয়।",
        "छोटी बातों में समय बर्बाद, निर्णयों से हानि, मशीन बार-बार ख़राब।",
    ),
    "SW": (
        "avoid",
        "Stirs up family differences and feuds.",
        "পারিবারিক মতভেদ ও বিবাদ উসকে দেয়।",
        "पारिवारिक मतभेद और झगड़े भड़काता है।",
    ),
    "W": (
        "avoid",
        "A desperate chase for gains that do not come.",
        "লাভের জন্য মরিয়া ছোটাছুটি, অথচ লাভ আসে না।",
        "लाभ के लिए बेचैन भागदौड़, पर लाभ नहीं आता।",
    ),
    "WNW": (
        "best",
        "The ideal place: it clears emotional clutter along with the clothes.",
        "আদর্শ স্থান: কাপড়ের সঙ্গে মনের জঞ্জালও পরিষ্কার করে।",
        "आदर्श स्थान: कपड़ों के साथ मन का कचरा भी साफ़ करता है।",
    ),
    "WSW": (
        "avoid",
        "Makes the family, especially children, overcautious and slow.",
        "পরিবারকে, বিশেষত সন্তানদের, অতিসতর্ক ও ধীর করে।",
        "परिवार, ख़ासकर बच्चों को, अति-सतर्क और धीमा बनाता है।",
    ),
}

# ---------------------------------------------------------------------- dustbin (p. 74)
ZONE_EFFECTS["dustbin"] = {
    "E": (
        "avoid",
        "The family withdraws from society and neighbours; businesses face official trouble.",
        "পরিবার সমাজ ও প্রতিবেশী থেকে দূরে সরে; ব্যবসায় সরকারি দপ্তরের ঝামেলা হয়।",
        "परिवार समाज और पड़ोसियों से दूर होता है; व्यापार में सरकारी विभाग की परेशानी।",
    ),
    "ENE": (
        "avoid",
        "Laziness, procrastination and a joyless mood tied to the past.",
        "আলস্য, কাজ ফেলে রাখা ও অতীত-নির্ভর আনন্দহীন মন।",
        "आलस्य, टालमटोल और अतीत से बँधा उदास मन।",
    ),
    "ESE": (
        "good",
        "Curbs over-analysis and frees energy for useful thinking; liver trouble is warned of.",
        "অতিবিশ্লেষণ কমায়, কাজের ভাবনায় শক্তি দেয়; যকৃতের সমস্যার সতর্কতা।",
        "अति-विश्लेषण घटाता है, उपयोगी सोच के लिए ऊर्जा देता है; यकृत की समस्या की चेतावनी।",
    ),
    "NE": (
        "avoid",
        "Blocks new ideas and clear goals, holding back growth.",
        "নতুন ভাবনা ও স্পষ্ট লক্ষ্য আটকে দেয়, উন্নতি থামায়।",
        "नए विचार और स्पष्ट लक्ष्य रोकता है, उन्नति थामता है।",
    ),
    "NNE": (
        "avoid",
        "The healing zone: attracts illness and keeps the family on medication.",
        "আরোগ্যের জোন: অসুখ ডেকে আনে, পরিবার ওষুধনির্ভর থাকে।",
        "आरोग्य का ज़ोन: बीमारी बुलाता है, परिवार दवाओं पर निर्भर रहता है।",
    ),
    "NNW": (
        "avoid",
        "Dissatisfaction in intimacy that may push a partner to look outside.",
        "দাম্পত্য ঘনিষ্ঠতায় অতৃপ্তি, যা সঙ্গীকে বাইরে টানতে পারে।",
        "दांपत्य निकटता में असंतोष, जो साथी को बाहर खींच सकता है।",
    ),
    "N": (
        "avoid",
        "Shuts out career opportunities, new orders and payment recovery.",
        "কেরিয়ারের সুযোগ, নতুন অর্ডার ও পাওনা আদায় বন্ধ করে।",
        "करियर के अवसर, नए ऑर्डर और भुगतान वसूली रोकता है।",
    ),
    "NW": (
        "avoid",
        "The family stops helping others and finds no help in turn; skin trouble is warned of.",
        "পরিবার অন্যকে সাহায্য করা বন্ধ করে, নিজেরাও সাহায্য পায় না; ত্বকের সমস্যার সতর্কতা।",
        "परिवार दूसरों की मदद बंद करता है, बदले में मदद नहीं पाता; त्वचा की समस्या की चेतावनी।",
    ),
    "SE": (
        "avoid",
        "Blocks payments and keeps the family cash-starved; good events meet hurdles.",
        "পাওনা আটকে দেয়, পরিবার নগদের টানে থাকে; শুভ কাজে বাধা আসে।",
        "भुगतान रोकता है, परिवार नकदी की तंगी में रहता है; शुभ कार्यों में बाधा आती है।",
    ),
    "S": (
        "avoid",
        "Restless sleep, and hard work goes unappreciated.",
        "অস্থির ঘুম, পরিশ্রমের কদর হয় না।",
        "बेचैन नींद, मेहनत की क़द्र नहीं होती।",
    ),
    "SSE": (
        "avoid",
        "Saps power, confidence and security, mental and physical.",
        "শক্তি, আত্মবিশ্বাস ও নিরাপত্তাবোধ কমায়, মানসিক ও শারীরিক দুই দিকেই।",
        "शक्ति, आत्मविश्वास और सुरक्षा घटाता है, मानसिक और शारीरिक दोनों।",
    ),
    "SSW": (
        "best",
        "The ideal zone: it clears out useless thoughts and feelings and helps you let go.",
        "আদর্শ জোন: অপ্রয়োজনীয় চিন্তা ও আবেগ দূর করে, ছেড়ে দিতে শেখায়।",
        "आदर्श ज़ोन: बेकार विचार और भावनाएँ दूर करता है, छोड़ना सिखाता है।",
    ),
    "SW": (
        "avoid",
        "Constant family disagreements; relationships come to feel worthless.",
        "পরিবারে লেগে থাকা মতবিরোধ; সম্পর্ককে মূল্যহীন মনে হয়।",
        "परिवार में लगातार मतभेद; रिश्ते मूल्यहीन लगने लगते हैं।",
    ),
    "W": (
        "avoid",
        "Results slip away at the last moment; colon and stomach trouble are warned of.",
        "শেষ মুহূর্তে ফল হাতছাড়া হয়; অন্ত্র ও পেটের সমস্যার সতর্কতা।",
        "आख़िरी पल में परिणाम हाथ से निकल जाता है; आँत और पेट की समस्या की चेतावनी।",
    ),
    "WNW": (
        "good",
        "Helps overcome low moods and release blocked feelings.",
        "বিষণ্ণতা কাটাতে ও জমে থাকা আবেগ মুক্ত করতে সাহায্য করে।",
        "उदासी से उबरने और दबी भावनाएँ निकालने में मदद करता है।",
    ),
    "WSW": (
        "avoid",
        "Savings suffer and children lose focus on studies.",
        "সঞ্চয় কমে, সন্তানদের পড়াশোনায় মন বসে না।",
        "बचत घटती है, बच्चों का पढ़ाई में मन नहीं लगता।",
    ),
}

# ---------------------------------------------------------------------- musical instruments (pp. 75-76)
ZONE_EFFECTS["musical-instrument"] = {
    "E": (
        "good",
        "Recommended for music professionals: it helps their career grow.",
        "সংগীতশিল্পীদের জন্য উপযুক্ত: কেরিয়ারের উন্নতি হয়।",
        "संगीत पेशेवरों के लिए उपयुक्त: करियर बढ़ता है।",
    ),
    "ENE": (
        "best",
        "A tonic for the soul: life stays joyful and refreshed whatever happens.",
        "মনের ওষুধ: যা-ই ঘটুক, জীবন আনন্দময় ও সতেজ থাকে।",
        "मन की औषधि: कुछ भी हो, जीवन आनंदमय और तरोताज़ा रहता है।",
    ),
    "ESE": (
        "avoid",
        "The instruments lie idle and keep developing faults.",
        "যন্ত্র অব্যবহৃত পড়ে থাকে, বারবার বিকল হয়।",
        "वाद्य बेकार पड़े रहते हैं, बार-बार ख़राब होते हैं।",
    ),
    "NE": (
        "avoid",
        "The bond with music fades and the urge to play is lost.",
        "সংগীতের সঙ্গে সম্পর্ক কমে, বাজানোর ইচ্ছা চলে যায়।",
        "संगीत से जुड़ाव घटता है, बजाने की इच्छा चली जाती है।",
    ),
    "NNE": (
        "good",
        "Music works as healing, especially for the mind.",
        "সংগীত আরোগ্যের কাজ করে, বিশেষত মানসিক স্বাস্থ্যে।",
        "संगीत उपचार का काम करता है, ख़ासकर मानसिक स्वास्थ्य में।",
    ),
    "NNW": (
        "neutral",
        "Playing here draws attention and admiration from others.",
        "এখানে বাজালে অন্যদের মনোযোগ ও মুগ্ধতা আকর্ষণ করে।",
        "यहाँ बजाने से दूसरों का ध्यान और प्रशंसा मिलती है।",
    ),
    "N": (
        "good",
        "Attracts new opportunities for career growth.",
        "কেরিয়ারে নতুন সুযোগ আকর্ষণ করে।",
        "करियर में नए अवसर आकर्षित करता है।",
    ),
    "NW": (
        "neutral",
        "Permitted, with neither good nor bad effect.",
        "অনুমোদিত, ভালো বা মন্দ কোনো প্রভাব নেই।",
        "अनुमत, न अच्छा न बुरा प्रभाव।",
    ),
    "SE": ("good", "Attracts money.", "অর্থ আকর্ষণ করে।", "धन आकर्षित करता है।"),
    "S": (
        "good",
        "Opens the deeper, spiritual side of music.",
        "সংগীতের গভীর, আধ্যাত্মিক দিক উন্মোচন করে।",
        "संगीत के गहरे, आध्यात्मिक पक्ष को खोलता है।",
    ),
    "SSE": (
        "good",
        "Music adds strength and the confidence to perform.",
        "সংগীত শক্তি ও মঞ্চে পরিবেশনের আত্মবিশ্বাস বাড়ায়।",
        "संगीत शक्ति और मंच पर प्रस्तुति का आत्मविश्वास बढ़ाता है।",
    ),
    "SSW": (
        "neutral",
        "Music becomes a way to let go of useless emotions, adding depth.",
        "সংগীত অপ্রয়োজনীয় আবেগ ছেড়ে দেওয়ার মাধ্যম হয়, গভীরতা বাড়ায়।",
        "संगीत बेकार भावनाओं को छोड़ने का माध्यम बनता है, गहराई बढ़ाता है।",
    ),
    "SW": (
        "good",
        "Improves skill and performance on the instrument.",
        "যন্ত্র বাজানোর দক্ষতা ও পরিবেশন উন্নত করে।",
        "वाद्य बजाने का कौशल और प्रस्तुति सुधारता है।",
    ),
    "W": (
        "good",
        "Brings gains from playing, more friends and faster learning.",
        "বাজনা থেকে লাভ, বেশি বন্ধু ও দ্রুত শেখা।",
        "बजाने से लाभ, अधिक मित्र और तेज़ सीखना।",
    ),
    "WNW": (
        "avoid",
        "Learning is hindered and the music disappoints.",
        "শেখায় বাধা আসে, সংগীতে হতাশা জন্মায়।",
        "सीखने में बाधा आती है, संगीत में निराशा होती है।",
    ),
    "WSW": (
        "good",
        "Regular practice builds real skill.",
        "নিয়মিত অনুশীলনে প্রকৃত দক্ষতা গড়ে ওঠে।",
        "नियमित अभ्यास से वास्तविक कौशल बनता है।",
    ),
}

# ---------------------------------------------------------------------- inverter (p. 77)
ZONE_EFFECTS["inverter"] = {
    "E": (
        "avoid",
        "One keeps asking contacts for help, which harms one's image; cold feet are warned of.",
        "পরিচিতদের কাছে বারবার সাহায্য চাইতে হয়, ভাবমূর্তি নষ্ট হয়; পা ঠান্ডা থাকার সতর্কতা।",
        "परिचितों से बार-बार मदद माँगनी पड़ती है, छवि बिगड़ती है; ठंडे पैरों की चेतावनी।",
    ),
    "ENE": (
        "avoid",
        "Life loses its fun; even outings do not refresh.",
        "জীবনের আনন্দ হারায়; বেড়াতে গেলেও সতেজ লাগে না।",
        "जीवन का आनंद खो जाता है; घूमने पर भी ताज़गी नहीं मिलती।",
    ),
    "ESE": (
        "neutral",
        "Brings help in emergencies, but a faulty unit invites legal trouble.",
        "জরুরি অবস্থায় সাহায্য আনে, তবে খারাপ যন্ত্র আইনি ঝামেলা ডাকে।",
        "आपात स्थिति में मदद लाता है, पर ख़राब यंत्र क़ानूनी परेशानी बुलाता है।",
    ),
    "NE": (
        "avoid",
        "Mental clarity on key matters is lost; one depends on others for decisions.",
        "জরুরি বিষয়ে মনের স্বচ্ছতা হারায়; সিদ্ধান্তে অন্যের ওপর নির্ভর করতে হয়।",
        "ज़रूरी विषयों पर मन की स्पष्टता खो जाती है; निर्णयों के लिए दूसरों पर निर्भरता।",
    ),
    "NNE": (
        "avoid",
        "Respiratory trouble and medical emergencies; kidney trouble is warned of.",
        "শ্বাসকষ্ট ও চিকিৎসার জরুরি অবস্থা; কিডনির সমস্যার সতর্কতা।",
        "साँस की तकलीफ़ और चिकित्सा आपात स्थिति; गुर्दे की समस्या की चेतावनी।",
    ),
    "NNW": (
        "avoid",
        "Intimacy becomes a stress release rather than a joy.",
        "দাম্পত্য ঘনিষ্ঠতা আনন্দের বদলে মানসিক চাপ কমানোর উপায় হয়।",
        "दांपत्य निकटता आनंद के बजाय तनाव कम करने का साधन बनती है।",
    ),
    "N": (
        "avoid",
        "Hampers career growth and breeds dependence on others.",
        "কেরিয়ারের উন্নতি আটকায়, অন্যের ওপর নির্ভরতা বাড়ায়।",
        "करियर की उन्नति रोकता है, दूसरों पर निर्भरता बढ़ाता है।",
    ),
    "NW": (
        "best",
        "The ideal zone: timely support and help, as long as the unit works; a faulty one cuts that support and bladder trouble is warned of.",
        "আদর্শ জোন: সময়মতো সাহায্য ও সমর্থন, যদি যন্ত্র ঠিক থাকে; খারাপ হলে সমর্থন কমে, মূত্রথলির সমস্যার সতর্কতা।",
        "आदर्श ज़ोन: समय पर मदद और सहारा, बशर्ते यंत्र ठीक हो; ख़राब होने पर सहारा घटता है, मूत्राशय की समस्या की चेतावनी।",
    ),
    "SE": (
        "neutral",
        "Permitted, but a faulty unit disturbs cash flow.",
        "অনুমোদিত, তবে খারাপ যন্ত্র নগদ প্রবাহে ব্যাঘাত ঘটায়।",
        "अनुमत, पर ख़राब यंत्र नकदी प्रवाह बिगाड़ता है।",
    ),
    "S": (
        "avoid",
        "Constant stress and an urgent need to relax.",
        "লেগে থাকা মানসিক চাপ ও বিশ্রামের তাড়না।",
        "लगातार तनाव और आराम की बेचैनी।",
    ),
    "SSE": (
        "neutral",
        "Permitted, but self-confidence drops and one leans on others for strength.",
        "অনুমোদিত, তবে আত্মবিশ্বাস কমে, শক্তির জন্য অন্যের ওপর ভরসা করতে হয়।",
        "अनुमत, पर आत्मविश्वास घटता है, शक्ति के लिए दूसरों पर निर्भरता।",
    ),
    "SSW": (
        "avoid",
        "No help when it is most needed, rising expenses and a unit that often fails.",
        "সবচেয়ে প্রয়োজনের সময় সাহায্য মেলে না, খরচ বাড়ে, যন্ত্র প্রায়ই বিকল থাকে।",
        "सबसे ज़रूरत के समय मदद नहीं मिलती, ख़र्च बढ़ता है, यंत्र अक्सर ख़राब रहता है।",
    ),
    "SW": (
        "avoid",
        "One stops using one's own skills and leans on others.",
        "নিজের দক্ষতা কাজে না লাগিয়ে অন্যের ওপর নির্ভর করতে হয়।",
        "अपना कौशल छोड़कर दूसरों पर निर्भर होना पड़ता है।",
    ),
    "W": (
        "neutral",
        "Regular gains are blocked; they arrive only when needed.",
        "নিয়মিত লাভ আটকে যায়; প্রয়োজনের সময়ই কেবল আসে।",
        "नियमित लाभ रुकता है; केवल ज़रूरत पर आता है।",
    ),
    "WNW": (
        "good",
        "Ensures a shoulder to lean on when needed.",
        "প্রয়োজনে ভরসার কাঁধ পাওয়া যায়।",
        "ज़रूरत पर सहारे का कंधा मिलता है।",
    ),
    "WSW": (
        "neutral",
        "A student helps others all year but needs help at exam time.",
        "শিক্ষার্থী সারা বছর অন্যকে সাহায্য করে, কিন্তু পরীক্ষার সময় নিজেই সাহায্য চায়।",
        "विद्यार्थी साल भर दूसरों की मदद करता है, पर परीक्षा के समय ख़ुद मदद माँगता है।",
    ),
}

# ---------------------------------------------------------------------- crockery cabinet (p. 78)
ZONE_EFFECTS["crockery"] = {
    "E": (
        "good",
        "Speeds up social connection.",
        "সামাজিক যোগাযোগ দ্রুত করে।",
        "सामाजिक जुड़ाव तेज़ करता है।",
    ),
    "ENE": (
        "good",
        "Adds enjoyment and a sense of how presentation lifts food.",
        "আনন্দ বাড়ায়, পরিবেশনে খাবারের স্বাদ বাড়ানোর বোধ আসে।",
        "आनंद बढ़ाता है, परोसने से स्वाद बढ़ाने की समझ आती है।",
    ),
    "ESE": (
        "avoid",
        "Family disagreements and frequent breakage.",
        "পারিবারিক মতবিরোধ ও ঘন ঘন বাসন ভাঙা।",
        "पारिवारिक मतभेद और बार-बार बर्तन टूटना।",
    ),
    "NE": (
        "avoid",
        "Blocks vision, clear goals and new ideas.",
        "দূরদৃষ্টি, স্পষ্ট লক্ষ্য ও নতুন ভাবনা আটকে দেয়।",
        "दूरदृष्टि, स्पष्ट लक्ष्य और नए विचार रोकता है।",
    ),
    "NNE": (
        "avoid",
        "Weakens immunity and brings breathing and chest trouble.",
        "রোগপ্রতিরোধ ক্ষমতা কমায়, শ্বাস ও বুকের সমস্যা আনে।",
        "रोग-प्रतिरोधक क्षमता घटाता है, साँस और छाती की समस्या लाता है।",
    ),
    "NNW": (
        "avoid",
        "Dissatisfaction in intimacy.",
        "দাম্পত্য ঘনিষ্ঠতায় অতৃপ্তি।",
        "दांपत्य निकटता में असंतोष।",
    ),
    "N": (
        "avoid",
        "Blocks new career openings, orders and due payments.",
        "কেরিয়ারের নতুন সুযোগ, অর্ডার ও পাওনা আটকে দেয়।",
        "करियर के नए अवसर, ऑर्डर और बकाया भुगतान रोकता है।",
    ),
    "NW": (
        "good",
        "Brings support in time of need.",
        "প্রয়োজনের সময় সহায়তা আনে।",
        "ज़रूरत के समय सहायता लाता है।",
    ),
    "SE": (
        "good",
        "Attracts money; hard work pays in cash.",
        "অর্থ আকর্ষণ করে; পরিশ্রমের ফল নগদে মেলে।",
        "धन आकर्षित करता है; मेहनत का फल नकद में मिलता है।",
    ),
    "S": (
        "good",
        "Relaxes the mind; the family enjoys serving in its best crockery.",
        "মন শান্ত করে; পরিবার সেরা বাসনে পরিবেশন করতে ভালোবাসে।",
        "मन शांत करता है; परिवार सबसे अच्छे बर्तनों में परोसना पसंद करता है।",
    ),
    "SSE": (
        "good",
        "Gives a sense of power, confidence and security.",
        "ক্ষমতা, আত্মবিশ্বাস ও নিরাপত্তাবোধ দেয়।",
        "शक्ति, आत्मविश्वास और सुरक्षा का भाव देता है।",
    ),
    "SSW": (
        "avoid",
        "The crockery is rarely used and brings stomach trouble when it is.",
        "বাসন কম ব্যবহার হয়, ব্যবহার করলে পেটের সমস্যা হয়।",
        "बर्तन कम उपयोग होते हैं, उपयोग करने पर पेट की समस्या होती है।",
    ),
    "SW": (
        "good",
        "Improves presentation skills, helping career and stability.",
        "উপস্থাপনার দক্ষতা বাড়ায়, কেরিয়ার ও স্থিতিতে সাহায্য করে।",
        "प्रस्तुति कौशल बढ़ाता है, करियर और स्थिरता में मदद करता है।",
    ),
    "W": ("good", "Improves gains and profits.", "লাভ ও মুনাফা বাড়ায়।", "लाभ और मुनाफ़ा बढ़ाता है।"),
    "WNW": (
        "good",
        "Gives inner confidence and helps face low moods.",
        "অন্তরের আত্মবিশ্বাস দেয়, বিষণ্ণতা সামলাতে সাহায্য করে।",
        "भीतर का आत्मविश्वास देता है, उदासी से निपटने में मदद करता है।",
    ),
    "WSW": (
        "avoid",
        "Disturbs children's focus on studies.",
        "সন্তানদের পড়াশোনায় মনোযোগ নষ্ট করে।",
        "बच्चों का पढ़ाई में ध्यान भंग करता है।",
    ),
}

# ---------------------------------------------------------------------- heater (p. 79)
ZONE_EFFECTS["heater"] = {
    "E": (
        "neutral",
        "Permitted: average results for money and social ties.",
        "অনুমোদিত: অর্থ ও সামাজিক যোগাযোগে মাঝারি ফল।",
        "अनुमत: धन और सामाजिक संबंधों में औसत फल।",
    ),
    "ENE": (
        "avoid",
        "Efforts at fun end in frustration and irritation.",
        "আনন্দের চেষ্টা হতাশা ও বিরক্তিতে শেষ হয়।",
        "आनंद के प्रयास निराशा और झुँझलाहट में ख़त्म होते हैं।",
    ),
    "ESE": (
        "avoid",
        "Overthinking and family clashes; blood pressure and weight gain are warned of.",
        "অতিভাবনা ও পারিবারিক সংঘাত; রক্তচাপ ও মেদবৃদ্ধির সতর্কতা।",
        "अति-विचार और पारिवारिक टकराव; रक्तचाप और मोटापे की चेतावनी।",
    ),
    "NE": (
        "avoid",
        "Robs peace of mind, brings hasty conclusions, restlessness and fear.",
        "মনের শান্তি কেড়ে নেয়, তাড়াহুড়ো সিদ্ধান্ত, অস্থিরতা ও ভয় আনে।",
        "मन की शांति छीनता है, जल्दबाज़ी के निर्णय, बेचैनी और डर लाता है।",
    ),
    "NNE": (
        "avoid",
        "The healing zone: attracts illness and keeps the family on medication.",
        "আরোগ্যের জোন: অসুখ ডেকে আনে, পরিবার ওষুধনির্ভর থাকে।",
        "आरोग्य का ज़ोन: बीमारी बुलाता है, परिवार दवाओं पर निर्भर रहता है।",
    ),
    "NNW": (
        "avoid",
        "Passion turns into arguments and distance between the couple; urinary trouble is warned of.",
        "আবেগ তর্কে পরিণত হয়, দম্পতির দূরত্ব বাড়ে; প্রস্রাবের সমস্যার সতর্কতা।",
        "जुनून बहस में बदलता है, दंपति में दूरी बढ़ती है; पेशाब की समस्या की चेतावनी।",
    ),
    "N": (
        "avoid",
        "Blocks career openings, new customers and payment recovery.",
        "কেরিয়ারের সুযোগ, নতুন ক্রেতা ও পাওনা আদায় আটকে দেয়।",
        "करियर के अवसर, नए ग्राहक और भुगतान वसूली रोकता है।",
    ),
    "NW": (
        "avoid",
        "People stay away when needed and returns on investment stall.",
        "প্রয়োজনের সময় মানুষ দূরে থাকে, বিনিয়োগের ফল আটকে যায়।",
        "ज़रूरत पर लोग दूर रहते हैं, निवेश का फल अटक जाता है।",
    ),
    "SE": (
        "best",
        "The ideal zone: improves cash in hand and recovery of stuck payments.",
        "আদর্শ জোন: হাতে নগদ বাড়ায়, আটকে থাকা পাওনা আদায় করে।",
        "आदर्श ज़ोन: हाथ में नकदी बढ़ाता है, अटके भुगतान वसूलता है।",
    ),
    "S": (
        "good",
        "Good sleep and due appreciation for effort.",
        "ভালো ঘুম ও পরিশ্রমের যথাযথ স্বীকৃতি।",
        "अच्छी नींद और मेहनत की उचित सराहना।",
    ),
    "SSE": (
        "good",
        "Gives power, confidence and mental and physical strength.",
        "ক্ষমতা, আত্মবিশ্বাস ও মানসিক-শারীরিক শক্তি দেয়।",
        "शक्ति, आत्मविश्वास और मानसिक-शारीरिक बल देता है।",
    ),
    "SSW": (
        "avoid",
        "Of little use, and it raises wasteful spending.",
        "বিশেষ কাজে আসে না, অপচয় বাড়ায়।",
        "ख़ास काम नहीं आता, फ़िज़ूलख़र्ची बढ़ाता है।",
    ),
    "SW": (
        "avoid",
        "Heated family arguments and instability at work; anger and jealousy are warned of.",
        "পরিবারে উত্তপ্ত তর্ক ও কর্মক্ষেত্রে অস্থিরতা; রাগ ও ঈর্ষার সতর্কতা।",
        "परिवार में गरम बहस और कार्यस्थल पर अस्थिरता; क्रोध और ईर्ष्या की चेतावनी।",
    ),
    "W": (
        "avoid",
        "Tasks stay unfinished and results do not come.",
        "কাজ অসম্পূর্ণ থাকে, ফল আসে না।",
        "काम अधूरे रहते हैं, परिणाम नहीं आते।",
    ),
    "WNW": (
        "good",
        "Burns off low moods and blocked feelings.",
        "বিষণ্ণতা ও জমে থাকা আবেগ পুড়িয়ে দেয়।",
        "उदासी और दबी भावनाओं को जला देता है।",
    ),
    "WSW": (
        "avoid",
        "Savings suffer and children's marks fall short; lung trouble is warned of.",
        "সঞ্চয় কমে, সন্তানদের ফল আশানুরূপ হয় না; ফুসফুসের সমস্যার সতর্কতা।",
        "बचत घटती है, बच्चों के अंक उम्मीद से कम; फेफड़ों की समस्या की चेतावनी।",
    ),
}

# ---------------------------------------------------------------------- air conditioner (p. 80)
_AC_OK = (
    "good",
    "Permitted, with no ill effect.",
    "অনুমোদিত, কোনো কুফল নেই।",
    "अनुमत, कोई दुष्प्रभाव नहीं।",
)
ZONE_EFFECTS["ac"] = {
    "E": (
        "neutral",
        "Fine in the northern half of the East; in the southern half, liver trouble is warned of.",
        "পূর্বের উত্তর অর্ধে ঠিক আছে; দক্ষিণ অর্ধে যকৃতের সমস্যার সতর্কতা।",
        "पूर्व के उत्तरी आधे में ठीक; दक्षिणी आधे में यकृत की समस्या की चेतावनी।",
    ),
    "ENE": _AC_OK,
    "ESE": _AC_OK,
    "NNE": _AC_OK,
    "NNW": _AC_OK,
    "N": _AC_OK,
    "NW": _AC_OK,
    "S": _AC_OK,
    "SSE": _AC_OK,
    "SSW": _AC_OK,
    "W": _AC_OK,
    "WNW": _AC_OK,
    "NE": (
        "avoid",
        "Brings anxiety and an unsteady mind.",
        "দুশ্চিন্তা ও মনের অস্থিরতা আনে।",
        "चिंता और मन की अस्थिरता लाता है।",
    ),
    "SE": (
        "avoid",
        "Causes cash shortages and hurts savings.",
        "নগদের টান ও সঞ্চয়ে ক্ষতি ঘটায়।",
        "नकदी की तंगी और बचत को नुकसान।",
    ),
    "SW": (
        "avoid",
        "Breeds a craving for comfort at work.",
        "কাজের সময় আরামের লোভ বাড়ায়।",
        "काम के समय आराम की लालसा बढ़ाता है।",
    ),
    "WSW": (
        "avoid",
        "Throat and chest ailments such as asthma and pneumonia are warned of.",
        "হাঁপানি ও নিউমোনিয়ার মতো গলা ও বুকের অসুখের সতর্কতা।",
        "दमा और निमोनिया जैसी गले और छाती की बीमारियों की चेतावनी।",
    ),
}

# ---------------------------------------------------------------------- overhead water tank (p. 82)
ZONE_EFFECTS["water-tank"] = {
    "E": (
        "avoid",
        "Hurts social connection through hesitation.",
        "সংকোচের কারণে সামাজিক যোগাযোগ কমে।",
        "झिझक के कारण सामाजिक जुड़ाव घटता है।",
    ),
    "ENE": (
        "avoid",
        "Not the right zone: the mind dwells on the past and new ideas stall.",
        "ঠিক জোন নয়: মন অতীতে আটকে থাকে, নতুন ভাবনা থেমে যায়।",
        "सही ज़ोन नहीं: मन अतीत में अटका रहता है, नए विचार रुक जाते हैं।",
    ),
    "ESE": (
        "neutral",
        "Acceptable and calms the churning, though blood pressure and weight gain are warned of.",
        "চলে, মনের অস্থিরতা কমায়; তবে রক্তচাপ ও মেদবৃদ্ধির সতর্কতা।",
        "चलता है, मन की उथल-पुथल घटाता है; पर रक्तचाप और मोटापे की चेतावनी।",
    ),
    "NE": (
        "avoid",
        "Rigid thinking and serious nerve-related risk; greed and possessiveness are warned of.",
        "অনমনীয় চিন্তা ও স্নায়ুর গুরুতর ঝুঁকি; লোভ ও অধিকারবোধের সতর্কতা।",
        "कठोर सोच और स्नायु का गंभीर जोखिम; लोभ और अधिकार-भाव की चेतावनी।",
    ),
    "NNE": (
        "avoid",
        "May bring health problems.",
        "স্বাস্থ্যের সমস্যা আনতে পারে।",
        "स्वास्थ्य समस्याएँ ला सकता है।",
    ),
    "NNW": ("neutral", "Acceptable.", "চলে।", "चलता है।"),
    "N": ("avoid", "Reduces opportunities.", "সুযোগ কমায়।", "अवसर घटाता है।"),
    "NW": ("good", "Increases support.", "সহায়তা বাড়ায়।", "सहायता बढ़ाता है।"),
    "SE": (
        "neutral",
        "Acceptable, though it may encourage procrastination.",
        "চলে, তবে কাজ ফেলে রাখার প্রবণতা বাড়াতে পারে।",
        "चलता है, पर टालमटोल की आदत बढ़ा सकता है।",
    ),
    "S": (
        "good",
        "Acceptable, with better rest and sound sleep.",
        "চলে, ভালো বিশ্রাম ও গভীর ঘুম হয়।",
        "चलता है, बेहतर आराम और गहरी नींद।",
    ),
    "SSE": (
        "good",
        "Increases power and confidence.",
        "ক্ষমতা ও আত্মবিশ্বাস বাড়ায়।",
        "शक्ति और आत्मविश्वास बढ़ाता है।",
    ),
    "SSW": ("neutral", "Acceptable.", "চলে।", "चलता है।"),
    "SW": (
        "best",
        "The right zone for an overhead tank.",
        "ছাদের ট্যাঙ্কের জন্য সঠিক জোন।",
        "छत की टंकी के लिए सही ज़ोन।",
    ),
    "W": ("good", "Increases gains.", "লাভ বাড়ায়।", "लाभ बढ़ाता है।"),
    "WNW": (
        "good",
        "A good zone for an overhead tank.",
        "ছাদের ট্যাঙ্কের জন্য ভালো জোন।",
        "छत की टंकी के लिए अच्छा ज़ोन।",
    ),
    "WSW": (
        "good",
        "Helps retain knowledge and savings.",
        "জ্ঞান ও সঞ্চয় ধরে রাখতে সাহায্য করে।",
        "ज्ञान और बचत बनाए रखने में मदद करता है।",
    ),
}

# ---------------------------------------------------------------------- underground tank / bore well (p. 83)
ZONE_EFFECTS["borewell"] = {
    "E": (
        "good",
        "A good zone for an underground tank or bore well.",
        "ভূগর্ভস্থ ট্যাঙ্ক বা বোরওয়েলের জন্য ভালো জোন।",
        "भूमिगत टंकी या बोरवेल के लिए अच्छा ज़ोन।",
    ),
    "ENE": (
        "good",
        "A positive zone: the family feels fresher.",
        "ইতিবাচক জোন: পরিবার বেশি সতেজ বোধ করে।",
        "सकारात्मक ज़ोन: परिवार अधिक तरोताज़ा महसूस करता है।",
    ),
    "ESE": (
        "avoid",
        "Needless thoughts and restless ideas; avoid it.",
        "অপ্রয়োজনীয় চিন্তা ও অস্থির ভাবনা; এড়িয়ে চলুন।",
        "बेवजह के विचार और बेचैन कल्पनाएँ; इससे बचें।",
    ),
    "NE": (
        "avoid",
        "Avoid: clarity of thought fades and coughs follow.",
        "এড়িয়ে চলুন: চিন্তার স্বচ্ছতা কমে, কাশি হয়।",
        "बचें: विचारों की स्पष्टता घटती है, खाँसी होती है।",
    ),
    "NNE": (
        "best",
        "The perfect place for an underground tank or bore well.",
        "ভূগর্ভস্থ ট্যাঙ্ক বা বোরওয়েলের জন্য উপযুক্ত স্থান।",
        "भूमिगत टंकी या बोरवेल के लिए उत्तम स्थान।",
    ),
    "NNW": (
        "neutral",
        "Acceptable, though cravings for pleasure may grow.",
        "চলে, তবে ভোগের আকাঙ্ক্ষা বাড়তে পারে।",
        "चलता है, पर भोग की लालसा बढ़ सकती है।",
    ),
    "N": (
        "good",
        "An underground tank brings career openings and money; avoid boring here.",
        "ভূগর্ভস্থ ট্যাঙ্ক কেরিয়ারের সুযোগ ও অর্থ আনে; এখানে বোরিং করবেন না।",
        "भूमिगत टंकी करियर के अवसर और धन लाती है; यहाँ बोरिंग न करें।",
    ),
    "NW": (
        "avoid",
        "Reduces support in life; knee and digestive trouble are warned of.",
        "জীবনে সহায়তা কমায়; হাঁটু ও হজমের সমস্যার সতর্কতা।",
        "जीवन में सहारा घटाता है; घुटने और पाचन की समस्या की चेतावनी।",
    ),
    "SE": (
        "avoid",
        "Severe cash shortages, accident risk and health issues.",
        "তীব্র নগদ সংকট, দুর্ঘটনার ঝুঁকি ও স্বাস্থ্যসমস্যা।",
        "गंभीर नकदी संकट, दुर्घटना का जोखिम और स्वास्थ्य समस्याएँ।",
    ),
    "S": (
        "avoid",
        "Disturbed sleep, a damaged reputation and grave risk to the family.",
        "ঘুমে ব্যাঘাত, সুনামহানি ও পরিবারের গুরুতর ঝুঁকি।",
        "नींद में बाधा, साख को हानि और परिवार को गंभीर जोखिम।",
    ),
    "SSE": (
        "avoid",
        "Loss of power and confidence, and trouble with authorities.",
        "ক্ষমতা ও আত্মবিশ্বাস হারানো, প্রশাসনের সঙ্গে ঝামেলা।",
        "शक्ति और आत्मविश्वास की हानि, प्रशासन से परेशानी।",
    ),
    "SSW": (
        "avoid",
        "Needless expenses, losses and unrecovered money.",
        "অপ্রয়োজনীয় খরচ, ক্ষতি ও অনাদায়ী টাকা।",
        "बेवजह ख़र्च, हानि और न वसूला पैसा।",
    ),
    "SW": (
        "avoid",
        "Financial instability and family discord; fear and anxiety are warned of.",
        "আর্থিক অস্থিরতা ও পারিবারিক অশান্তি; ভয় ও দুশ্চিন্তার সতর্কতা।",
        "आर्थिक अस्थिरता और पारिवारिक कलह; डर और चिंता की चेतावनी।",
    ),
    "W": (
        "good",
        "Good for the family: gains increase.",
        "পরিবারের জন্য ভালো: লাভ বাড়ে।",
        "परिवार के लिए अच्छा: लाभ बढ़ता है।",
    ),
    "WNW": ("avoid", "Emotions run high.", "আবেগ অতিরিক্ত বাড়ে।", "भावनाएँ अत्यधिक बढ़ती हैं।"),
    "WSW": (
        "neutral",
        "Acceptable, though memory may weaken.",
        "চলে, তবে স্মৃতিশক্তি কমতে পারে।",
        "चलता है, पर स्मृति कमज़ोर हो सकती है।",
    ),
}
