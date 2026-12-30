"""Longer readings for the maps of the face: planets, twelve areas, ages,
elements, body, energy centres, measurements and remedies.

Source: the client's course and face-reading books (rules theirs, wording
fresh). Which row applies to a face is decided in `face_details.py`.
"""

from __future__ import annotations

Tri = tuple[str, str, str]

# One more line for each measured trait of `face_course_photo.PHOTO`.
TRAIT_MORE: dict[str, Tri] = {
    "standout.eyes": ("In work, keep eye contact when you want agreement; it does more for you than long explanation.", "কাজে সম্মতি চাইলে চোখে চোখ রাখুন; লম্বা ব্যাখ্যার চেয়ে তা আপনার বেশি কাজে দেয়।", "काम में सहमति चाहिए तो नज़र मिलाकर बात करें; लंबी सफ़ाई से यह ज़्यादा असर करता है।"),
    "standout.nose": ("The nose is also the seat of money and self-respect, so work where you decide your own pace pays you better.", "নাক অর্থ ও আত্মসম্মানেরও স্থান, তাই যেখানে নিজের গতিতে চলেন সেখানে আয় ভালো হয়।", "नाक धन और आत्मसम्मान की भी जगह है, इसलिए जहाँ अपनी गति से चलें वहाँ कमाई अच्छी होती है।"),
    "standout.lips": ("Choose work and friendships where you can speak freely; silence for long makes you low.", "এমন কাজ ও বন্ধুত্ব বাছুন যেখানে মন খুলে বলা যায়; বেশি দিন চুপ থাকলে মন ভারী হয়।", "ऐसा काम और मित्रता चुनें जहाँ खुलकर बोल सकें; लंबी चुप्पी मन भारी करती है।"),
    "standout.forehead": ("Keep learning something certified or measurable; your luck opens through knowledge.", "মাপা যায় এমন কিছু শিখতে থাকুন; আপনার ভাগ্য জ্ঞানের পথে খোলে।", "कुछ ठोस सीखते रहें; आपका भाग्य ज्ञान के रास्ते खुलता है।"),
    "standout.chin": ("Your later years are read as firm. What you stand for today becomes your name then.", "আপনার শেষ জীবন দৃঢ় ধরা হয়। আজ যা মেনে চলেন, তখন তা-ই আপনার পরিচয়।", "आपका बाद का जीवन मज़बूत माना जाता है। आज जिस बात पर टिके हैं, वही आगे आपकी पहचान बनेगी।"),
    "standout.cheeks": ("Being liked is a real strength at work as well; use it to bring people together.", "সবার প্রিয় হওয়া কাজেও বড় শক্তি; মানুষকে এক করতে তা ব্যবহার করুন।", "सबका प्रिय होना काम में भी बड़ी ताक़त है; लोगों को जोड़ने में इसका उपयोग करें।"),
    "side.right": ("Support tends to come from friends, colleagues and teachers. Remember to bring the good news home too.", "বন্ধু, সহকর্মী ও শিক্ষকের কাছ থেকে সহায়তা বেশি আসে। ভালো খবর ঘরেও জানাবেন।", "मित्रों, सहकर्मियों और गुरुओं से सहारा ज़्यादा मिलता है। अच्छी ख़बर घर पर भी बाँटें।"),
    "side.left": ("Your strength is refilled at home and in quiet. Make a little effort to stay in touch outside.", "ঘরে ও নিরিবিলিতে আপনার শক্তি ফেরে। বাইরের মানুষের সঙ্গেও যোগাযোগ রাখার চেষ্টা করুন।", "घर और शांति में आपकी शक्ति लौटती है। बाहर के लोगों से भी संपर्क बनाए रखने की कोशिश करें।"),
    "side.even": ("You can move between public and private life without strain, a quality leaders need.", "বাইরের ও ঘরের জীবনে আপনি সহজে চলাফেরা করেন; নেতৃত্বে এই গুণ লাগে।", "आप बाहर और घर के जीवन में आसानी से आते-जाते हैं; नेतृत्व में यह गुण चाहिए।"),
    "zone.mental_large": ("Study, planning, teaching and ideas give you your best results. Do not let thinking replace doing.", "পড়াশোনা, পরিকল্পনা, শিক্ষকতা ও ভাবনায় সেরা ফল পান। ভাবতে গিয়ে করা যেন থেমে না যায়।", "पढ़ाई, योजना, शिक्षण और विचार में आपको सबसे अच्छे नतीजे मिलते हैं। सोचने में करना न छूटे।"),
    "zone.mental_small": ("You prefer the proved way to theory, and family comes before ambition for you.", "তত্ত্বের চেয়ে পরীক্ষিত পথ আপনার পছন্দ, আর উচ্চাশার আগে পরিবার।", "सिद्धांत से ज़्यादा आज़माया रास्ता आपको पसंद है, और महत्वाकांक्षा से पहले परिवार।"),
    "zone.social_large": ("The years of work are your strongest. Appearance, contacts and position help you rise.", "কর্মজীবনের বছরগুলো সবচেয়ে জোরালো। উপস্থিতি, যোগাযোগ ও পদ আপনাকে ওপরে তোলে।", "काम के वर्ष आपके सबसे मज़बूत हैं। व्यक्तित्व, संपर्क और पद आपको ऊपर ले जाते हैं।"),
    "zone.social_small": ("Recognition may come later than the work deserves, so keep a record of what you have done.", "প্রাপ্য স্বীকৃতি দেরিতে আসতে পারে, তাই কী কী করেছেন তার হিসাব রাখুন।", "मेहनत के अनुसार पहचान देर से मिल सकती है, इसलिए अपने किए काम का लेखा रखें।"),
    "zone.physical_large": ("Good stamina and practical sense serve you. Food, comfort and spending need a little watching.", "ভালো শক্তি ও বাস্তববুদ্ধি আপনার সহায়। খাবার, আরাম ও খরচে একটু নজর রাখুন।", "अच्छा दमखम और व्यावहारिक समझ आपके साथ हैं। भोजन, आराम और ख़र्च पर थोड़ी नज़र रखें।"),
    "zone.physical_small": ("Strength comes to you from meaning rather than comfort. Build the body slowly and regularly.", "আরামের চেয়ে অর্থপূর্ণ কাজ আপনাকে শক্তি দেয়। শরীর ধীরে, নিয়মিত গড়ুন।", "आराम से ज़्यादा सार्थक काम आपको शक्ति देता है। शरीर को धीरे-धीरे, नियमित रूप से मज़बूत करें।"),
    "zone.even": ("Such balance is read as steady progress through youth, middle life and later years.", "এমন ভারসাম্যকে যৌবন, মধ্যজীবন ও শেষ জীবনে সমান অগ্রগতি বলে ধরা হয়।", "ऐसे संतुलन को युवावस्था, मध्य जीवन और बाद के वर्षों में समान प्रगति माना जाता है।"),
    "element.wood": ("Growth needs space: learn, travel and change your place of work when it becomes too small.", "বাড়তে জায়গা লাগে: শিখুন, ঘুরুন, কাজের জায়গা ছোট হয়ে গেলে বদলান।", "बढ़ने को जगह चाहिए: सीखें, घूमें और काम की जगह छोटी पड़े तो बदलें।"),
    "element.fire": ("You light up a group. Short holidays protect your heart and temper better than one long one.", "আপনি দলকে জাগিয়ে তোলেন। একটি লম্বা ছুটির চেয়ে ছোট ছোট ছুটি মন ও মেজাজ ভালো রাখে।", "आप समूह में जोश भरते हैं। एक लंबी छुट्टी से छोटी-छोटी छुट्टियाँ मन और मिज़ाज को बेहतर रखती हैं।"),
    "element.earth": ("Land, food, building and care are your natural fields. Let others carry their share.", "জমি, খাদ্য, নির্মাণ ও সেবা আপনার স্বাভাবিক ক্ষেত্র। অন্যকেও নিজের ভাগ নিতে দিন।", "ज़मीन, अन्न, निर्माण और सेवा आपके स्वाभाविक क्षेत्र हैं। दूसरों को भी अपना हिस्सा उठाने दें।"),
    "element.metal": ("Rules, quality, finance and arts of precision suit you. Beauty and order calm your mind.", "নিয়ম, মান, অর্থ ও সূক্ষ্ম শিল্প আপনাকে মানায়। সৌন্দর্য ও শৃঙ্খলা মন শান্ত করে।", "नियम, गुणवत्ता, वित्त और बारीक कला आप पर जँचते हैं। सुंदरता और व्यवस्था मन शांत करती हैं।"),
    "element.water": ("Words, travel, music and healing suit you. Protect yourself from other people's sorrow.", "কথা, ভ্রমণ, সংগীত ও নিরাময়ের কাজ আপনাকে মানায়। অন্যের দুঃখ থেকে নিজেকে সামলে রাখুন।", "शब्द, यात्रा, संगीत और उपचार आप पर जँचते हैं। दूसरों के दुख से ख़ुद को बचाए रखें।"),
    "brow_set.high": ("You look at the whole picture first. Let people near you know your standard before you judge.", "আপনি আগে পুরো ছবিটা দেখেন। বিচার করার আগে কাছের মানুষকে নিজের মান জানিয়ে দিন।", "आप पहले पूरी तस्वीर देखते हैं। परखने से पहले पास के लोगों को अपना मापदंड बता दें।"),
    "brow_set.low": ("Speed is your advantage in a crisis. In family matters let the other person finish speaking.", "সংকটে গতি আপনার সুবিধা। পারিবারিক বিষয়ে অন্যজনকে কথা শেষ করতে দিন।", "संकट में गति आपका लाभ है। पारिवारिक बातों में दूसरे को बात पूरी करने दें।"),
    "brow_set.normal": ("Plans you make are usually realistic. Trust your first careful estimate.", "আপনার পরিকল্পনা সাধারণত বাস্তবসম্মত। ভেবে করা প্রথম হিসাবটির ওপর ভরসা রাখুন।", "आपकी योजनाएँ प्रायः व्यावहारिक होती हैं। सोच-समझकर किए पहले अनुमान पर भरोसा रखें।"),
    "brow_density.light": ("Too many duties at once weaken your effort. Finish, rest, then take the next one.", "একসঙ্গে অনেক দায়িত্বে জোর কমে যায়। শেষ করুন, বিশ্রাম নিন, তারপর পরেরটি ধরুন।", "एक साथ कई ज़िम्मेदारियाँ आपकी मेहनत कमज़ोर करती हैं। पूरा करें, आराम करें, फिर अगला लें।"),
    "brow_density.dense": ("Energy and memory are good. Ask what others want before arranging it for them.", "শক্তি ও স্মৃতি ভালো। অন্যের জন্য ব্যবস্থা করার আগে তারা কী চায় জেনে নিন।", "ऊर्जा और याददाश्त अच्छी है। दूसरों के लिए इंतज़ाम करने से पहले पूछें कि वे क्या चाहते हैं।"),
    "brow_part.plan": ("Pair yourself with someone who loves to finish, and your plans turn into results.", "যে মানুষ কাজ শেষ করতে ভালোবাসে তার সঙ্গে জুটি বাঁধুন, পরিকল্পনা তখন ফল দেবে।", "ऐसे व्यक्ति के साथ जुड़ें जिसे काम पूरा करना पसंद हो, तब योजनाएँ नतीजे देंगी।"),
    "brow_part.manage": ("Operations, events, a shop or a team run well in your hands.", "পরিচালনা, অনুষ্ঠান, দোকান বা দল আপনার হাতে ভালো চলে।", "संचालन, आयोजन, दुकान या टीम आपके हाथों में अच्छी चलती है।"),
    "brow_part.act": ("Before acting, spend ten minutes on a plan; the same effort will then bring double.", "কাজে নামার আগে দশ মিনিট পরিকল্পনা করুন; একই পরিশ্রমে দ্বিগুণ ফল আসবে।", "काम में उतरने से पहले दस मिनट योजना बनाएँ; उसी मेहनत से दुगुना फल मिलेगा।"),
    "brow_line.up": ("Competition brings out your best. In partnership, share the credit in front of others.", "প্রতিযোগিতায় আপনার সেরাটা বেরোয়। অংশীদারিতে অন্যদের সামনে কৃতিত্ব ভাগ করুন।", "मुक़ाबले में आपका सबसे अच्छा रूप निकलता है। साझेदारी में सबके सामने श्रेय बाँटें।"),
    "nose_set.high": ("Career questions decide your mood. Keep one interest that has nothing to do with success.", "কর্মজীবনের কথাই মেজাজ ঠিক করে দেয়। সাফল্যের সঙ্গে সম্পর্ক নেই এমন একটি শখ রাখুন।", "करियर की बातें आपका मिज़ाज तय करती हैं। एक ऐसा शौक़ रखें जिसका सफलता से कोई संबंध न हो।"),
    "nose_set.low": ("Family and neighbours lean on you. Your progress is quiet but it does not slip back.", "পরিবার ও প্রতিবেশী আপনার ওপর ভরসা করে। অগ্রগতি নীরব, তবে তা পিছিয়ে যায় না।", "परिवार और पड़ोसी आप पर भरोसा करते हैं। प्रगति चुपचाप होती है पर पीछे नहीं जाती।"),
    "nose_size.big": ("Money is read as coming through your own command, not through waiting. Take advice from one elder.", "অপেক্ষায় নয়, নিজের নেতৃত্বে অর্থ আসে বলে ধরা হয়। একজন বড়র পরামর্শ নিন।", "धन इंतज़ार से नहीं, अपने नेतृत्व से आता माना जाता है। किसी एक बड़े की सलाह लें।"),
    "nose_size.small": ("Teamwork suits you more than command. Raise your voice a little when your work is overlooked.", "নেতৃত্বের চেয়ে দলে কাজ আপনাকে মানায়। আপনার কাজ চোখ এড়ালে একটু জোর দিয়ে বলুন।", "नेतृत्व से ज़्यादा टीम का काम आप पर जँचता है। आपका काम अनदेखा हो तो थोड़ा ज़ोर देकर कहें।"),
    "nose_tilt.right": ("Income and mood may both rise and fall; regular saving and slow breathing steady the two.", "আয় ও মেজাজ দুটোই ওঠানামা করতে পারে; নিয়মিত সঞ্চয় ও ধীর শ্বাস দুটোকেই স্থির রাখে।", "कमाई और मिज़ाज दोनों ऊपर-नीचे हो सकते हैं; नियमित बचत और धीमी साँस दोनों को स्थिर रखते हैं।"),
    "nose_tilt.left": ("Decisions may swing between two roads. Fix a date, choose, and do not look back for a month.", "সিদ্ধান্ত দুই পথের মাঝে দুলতে পারে। তারিখ ঠিক করে বাছুন, তারপর এক মাস ফিরে তাকাবেন না।", "फ़ैसला दो राहों के बीच झूल सकता है। तारीख़ तय करके चुनें, फिर एक महीने पीछे न देखें।"),
    "philtrum.long": ("You recover well after hard work. Such faces are read as active into later years.", "কঠিন পরিশ্রমের পরে শক্তি ভালো ফেরে। এমন মুখকে শেষ বয়সেও সক্রিয় ধরা হয়।", "कड़ी मेहनत के बाद शक्ति अच्छी लौटती है। ऐसा चेहरा बाद की उम्र में भी सक्रिय माना जाता है।"),
    "philtrum.broad": ("Company gives you energy; work with public contact keeps you happy.", "সঙ্গ আপনাকে শক্তি দেয়; মানুষের সঙ্গে যোগাযোগের কাজে আপনি খুশি থাকেন।", "संगत आपको ऊर्जा देती है; लोगों से मिलने-जुलने वाला काम आपको ख़ुश रखता है।"),
    "philtrum.small": ("You save your energy for what matters. Choose one friend with whom you hide nothing.", "যা জরুরি তার জন্য শক্তি বাঁচিয়ে রাখেন। এমন একজন বন্ধু রাখুন যার কাছে কিছু লুকোতে হয় না।", "जो ज़रूरी है उसके लिए ऊर्जा बचाते हैं। एक ऐसा मित्र रखें जिससे कुछ छिपाना न पड़े।"),
    "philtrum.widening": ("Results grow with age in this shape, so patience in the early years is well spent.", "এই গড়নে বয়সের সঙ্গে ফল বাড়ে, তাই শুরুর বছরগুলোর ধৈর্য কাজে লাগে।", "इस बनावट में उम्र के साथ फल बढ़ता है, इसलिए शुरुआती वर्षों का धैर्य काम आता है।"),
    "philtrum.narrowing": ("Health habits built now carry you later. Do not spend all your strength in one season.", "এখন গড়া স্বাস্থ্যের অভ্যাস পরে আপনাকে বহন করবে। এক মরশুমে সব শক্তি খরচ করবেন না।", "अभी बनी सेहत की आदतें आगे काम आएँगी। एक ही मौसम में सारी शक्ति ख़र्च न करें।"),
    "philtrum.sharp_m": ("Others notice how you say a thing as much as what you say. Writing and voice are gifts to train.", "কী বলছেন তার মতোই কেমন করে বলছেন তাও মানুষ খেয়াল করে। লেখা ও কণ্ঠ চর্চা করুন।", "आप क्या कहते हैं जितना ही लोग कैसे कहते हैं यह भी देखते हैं। लेखन और आवाज़ का अभ्यास करें।"),
    "mouth.big": ("Meals, journeys and guests bring you luck as well as cost; keep a purse for them.", "ভোজ, ভ্রমণ ও অতিথি ভাগ্য আনে, খরচও আনে; এর জন্য আলাদা টাকা রাখুন।", "भोज, यात्रा और मेहमान सौभाग्य भी लाते हैं और ख़र्च भी; इनके लिए अलग पैसा रखें।"),
    "mouth.small": ("People value your word because you use few. In love, use a few more.", "কম বলেন বলেই আপনার কথার দাম আছে। ভালোবাসায় একটু বেশি বলুন।", "कम बोलते हैं, इसीलिए आपकी बात की क़ीमत है। प्यार में थोड़ा ज़्यादा बोलें।"),
    "lip_balance.upper_thin": ("Your partner may not know your wishes. Tell them; it saves a small disappointment each time.", "সঙ্গী হয়তো আপনার ইচ্ছা জানেন না। বলে দিন, প্রতিবার একটু মন খারাপ বাঁচবে।", "साथी को शायद आपकी इच्छा पता न हो। बता दें, हर बार की छोटी निराशा बचेगी।"),
    "lip_balance.upper_full": ("Giving without limit tires you. Help once, then ask what the person will do next.", "সীমা ছাড়া দিতে দিতে ক্লান্ত হন। একবার সাহায্য করুন, তারপর জিজ্ঞেস করুন এবার তিনি কী করবেন।", "बिना सीमा देते रहने से थकान होती है। एक बार मदद करें, फिर पूछें कि अब वे क्या करेंगे।"),
    "lip_balance.even": ("Such balance helps in marriage, partnership and any work that needs fair dealing.", "এই ভারসাম্য দাম্পত্য, অংশীদারি ও ন্যায্য ব্যবহারের কাজে সাহায্য করে।", "यह संतुलन दांपत्य, साझेदारी और निष्पक्ष व्यवहार वाले काम में मदद करता है।"),
    "cheek_line.deep": ("Responsibility sits on you early and you carry it with dignity. Share the load before it becomes habit.", "দায়িত্ব আগেভাগে আপনার ওপর আসে, আপনি মর্যাদার সঙ্গে বহন করেন। অভ্যাস হওয়ার আগে ভার ভাগ করুন।", "ज़िम्मेदारी आप पर जल्दी आती है और आप उसे गरिमा से निभाते हैं। आदत बनने से पहले बोझ बाँटें।"),
    "cheek_line.faint": ("Life has kept you light, or you have learnt not to show the weight. Either way, rest easily.", "জীবন আপনাকে হালকা রেখেছে, অথবা ভার না দেখানো শিখেছেন। যেটাই হোক, নিশ্চিন্তে বিশ্রাম নিন।", "जीवन ने आपको हल्का रखा है, या आपने बोझ न दिखाना सीखा है। जो भी हो, चैन से आराम करें।"),
    "cheek_line.uneven": ("Two different phases of work are read here. Skills from the first will help in the second.", "এখানে কাজের দুটি আলাদা পর্ব পড়া হয়। প্রথমটির দক্ষতা দ্বিতীয়টিতে কাজে লাগবে।", "यहाँ काम के दो अलग दौर पढ़े जाते हैं। पहले की कुशलता दूसरे में काम आएगी।"),
}

# planet -> what it rules on the face, nature, work, love, care, practice
PLANET_FACE: dict[str, dict[str, Tri]] = {
    "sun": {
        "part": ("Forehead, right eye and the bearing of the whole face", "কপাল, ডান চোখ ও পুরো মুখের দীপ্তি", "माथा, दाईं आँख और पूरे चेहरे का तेज"),
        "nature": ("Self-respect, clear decisions and a presence that is noticed. You like to be responsible for the result.", "আত্মসম্মান, স্পষ্ট সিদ্ধান্ত ও নজরে পড়ার মতো উপস্থিতি। ফলের দায় আপনি নিজে নিতে চান।", "आत्मसम्मान, साफ़ फ़ैसले और ध्यान खींचने वाली मौजूदगी। नतीजे की ज़िम्मेदारी आप ख़ुद लेना चाहते हैं।"),
        "work": ("Administration, government, leadership, medicine or your own concern.", "প্রশাসন, সরকারি কাজ, নেতৃত্ব, চিকিৎসা বা নিজের প্রতিষ্ঠান।", "प्रशासन, सरकारी काम, नेतृत्व, चिकित्सा या अपना संस्थान।"),
        "care": ("Pride can close an ear that should stay open.", "অহংকারে যে কান খোলা থাকা দরকার তা বন্ধ হয়ে যেতে পারে।", "अहंकार उस कान को बंद कर सकता है जो खुला रहना चाहिए।"),
        "practice": ("Offer water to the rising Sun on Sundays and respect your father and elders.", "রবিবার উদীয়মান সূর্যকে জল দিন, বাবা ও বড়দের সম্মান করুন।", "रविवार को उगते सूर्य को जल दें, पिता और बड़ों का सम्मान करें।"),
    },
    "moon": {
        "part": ("Left eye, softness of the eyes and freshness of the skin", "বাঁ চোখ, চোখের কোমলতা ও ত্বকের সজীবতা", "बाईं आँख, आँखों की कोमलता और त्वचा की ताज़गी"),
        "nature": ("Feeling, imagination and care. You sense another person's mood before a word is spoken.", "অনুভূতি, কল্পনা ও মমতা। কথা বলার আগেই অন্যের মন বুঝতে পারেন।", "भावना, कल्पना और ममता। शब्द से पहले ही दूसरे का मन समझ लेते हैं।"),
        "work": ("Care, counselling, food, writing, music, travel or anything linked with water.", "সেবা, পরামর্শ, খাদ্য, লেখা, সংগীত, ভ্রমণ বা জলের সঙ্গে যুক্ত কাজ।", "सेवा, परामर्श, अन्न, लेखन, संगीत, यात्रा या जल से जुड़ा काम।"),
        "care": ("Moods change the plan. Wait for a calm day to decide.", "মেজাজ বদলালে পরিকল্পনাও বদলায়। সিদ্ধান্তের জন্য শান্ত দিনের অপেক্ষা করুন।", "मिज़ाज बदलने से योजना बदल जाती है। फ़ैसले के लिए शांत दिन का इंतज़ार करें।"),
        "practice": ("Wear white or drink water from a silver glass on Mondays, and spend time with your mother.", "সোমবার সাদা পরুন বা রুপোর গ্লাসে জল খান, মায়ের সঙ্গে সময় কাটান।", "सोमवार को सफ़ेद पहनें या चाँदी के गिलास में पानी पिएँ, माँ के साथ समय बिताएँ।"),
    },
    "mars": {
        "part": ("Nose bridge, eyebrows and the strength of the jaw", "নাকের হাড়, ভ্রু ও চোয়ালের জোর", "नाक की हड्डी, भौंहें और जबड़े की मज़बूती"),
        "nature": ("Courage, speed and will. Obstacles wake you up instead of stopping you.", "সাহস, গতি ও ইচ্ছাশক্তি। বাধা আপনাকে থামায় না, জাগিয়ে তোলে।", "साहस, गति और इच्छाशक्ति। बाधा आपको रोकती नहीं, जगा देती है।"),
        "work": ("Engineering, surgery, defence, sport, land, machines or competitive business.", "প্রকৌশল, শল্যচিকিৎসা, প্রতিরক্ষা, খেলা, জমি, যন্ত্র বা প্রতিযোগিতার ব্যবসা।", "इंजीनियरिंग, सर्जरी, रक्षा, खेल, ज़मीन, मशीन या मुक़ाबले वाला व्यापार।"),
        "care": ("Anger costs more than the matter was worth.", "বিষয়টির যা দাম, রাগে তার চেয়ে বেশি ক্ষতি হয়।", "बात की जितनी क़ीमत थी, गुस्से से उससे ज़्यादा नुक़सान होता है।"),
        "practice": ("Exercise daily, recite the Hanuman Chalisa on Tuesdays and keep peace with your brothers.", "রোজ ব্যায়াম করুন, মঙ্গলবার হনুমান চালিশা পড়ুন, ভাইদের সঙ্গে শান্তি রাখুন।", "रोज़ व्यायाम करें, मंगलवार को हनुमान चालीसा पढ़ें, भाइयों से शांति रखें।"),
    },
    "mercury": {
        "part": ("Mouth, evenness of the lips and liveliness of expression", "মুখ, ঠোঁটের সামঞ্জস্য ও সজীব ভাব", "मुँह, होंठों का संतुलन और चेहरे की चपलता"),
        "nature": ("Quick understanding, humour and the right word. You learn by asking.", "দ্রুত বোঝা, রসবোধ ও ঠিক কথাটি। প্রশ্ন করে আপনি শেখেন।", "तेज़ समझ, हास्य और सही शब्द। आप पूछकर सीखते हैं।"),
        "work": ("Trade, teaching, media, accounts, technology, writing or travel agency.", "ব্যবসা, শিক্ষকতা, গণমাধ্যম, হিসাব, প্রযুক্তি, লেখা বা ভ্রমণ সংস্থা।", "व्यापार, शिक्षण, मीडिया, लेखा, तकनीक, लेखन या यात्रा एजेंसी।"),
        "care": ("Several started things need one finishing day a week.", "অনেক শুরু করা কাজের জন্য সপ্তাহে একটি শেষ করার দিন রাখুন।", "कई शुरू किए कामों के लिए हफ़्ते में एक दिन पूरा करने का रखें।"),
        "practice": ("Feed green fodder to a cow on Wednesdays and keep your promises in writing.", "বুধবার গরুকে সবুজ ঘাস খাওয়ান, কথা দিলে লিখে রাখুন।", "बुधवार को गाय को हरा चारा खिलाएँ और वचन लिखकर रखें।"),
    },
    "jupiter": {
        "part": ("Height of the forehead, fullness of the cheeks and the nose", "কপালের উচ্চতা, গালের ভরাট ভাব ও নাক", "माथे की ऊँचाई, गालों की भराव और नाक"),
        "nature": ("Wisdom, generosity and faith. People ask for your blessing or advice.", "প্রজ্ঞা, উদারতা ও বিশ্বাস। মানুষ আপনার আশীর্বাদ বা পরামর্শ চায়।", "समझ, उदारता और आस्था। लोग आपसे आशीर्वाद या सलाह माँगते हैं।"),
        "work": ("Teaching, law, finance, religion, advising, publishing or social work.", "শিক্ষকতা, আইন, অর্থ, ধর্ম, পরামর্শ, প্রকাশনা বা সমাজসেবা।", "शिक्षण, कानून, वित्त, धर्म, सलाह, प्रकाशन या समाज सेवा।"),
        "care": ("Good intention still needs a budget and a boundary.", "ভালো উদ্দেশ্যেরও বাজেট ও সীমা দরকার।", "अच्छे इरादे को भी बजट और सीमा चाहिए।"),
        "practice": ("Put a turmeric tilak on Thursdays, respect teachers and give yellow food or books.", "বৃহস্পতিবার হলুদের তিলক দিন, শিক্ষকদের সম্মান করুন, হলুদ খাবার বা বই দান করুন।", "गुरुवार को हल्दी का तिलक लगाएँ, गुरुओं का सम्मान करें, पीला अन्न या पुस्तक दान करें।"),
    },
    "venus": {
        "part": ("Lips, smile, charm of the eyes and softness of the chin", "ঠোঁট, হাসি, চোখের আকর্ষণ ও চিবুকের কোমলতা", "होंठ, मुस्कान, आँखों का आकर्षण और ठोड़ी की कोमलता"),
        "nature": ("Love of beauty, harmony and company. You make a place pleasant.", "সৌন্দর্য, মিল ও সঙ্গ ভালোবাসেন। আপনি থাকলে জায়গাটি মনোরম হয়।", "सुंदरता, मेल और संगत से प्यार। आपके रहने से जगह सुहानी हो जाती है।"),
        "work": ("Art, fashion, music, hospitality, beauty, interior work, vehicles or luxury goods.", "শিল্প, ফ্যাশন, সংগীত, আতিথেয়তা, সৌন্দর্য, ঘর সাজানো, গাড়ি বা শৌখিন পণ্য।", "कला, फ़ैशन, संगीत, आतिथ्य, सौंदर्य, गृह-सज्जा, वाहन या विलास की वस्तुएँ।"),
        "care": ("Comfort first and work later makes both smaller.", "আগে আরাম পরে কাজ করলে দুটোই কমে যায়।", "पहले आराम और बाद में काम करने से दोनों घट जाते हैं।"),
        "practice": ("Keep yourself and your home clean and fragrant, and give white sweets on Fridays.", "নিজেকে ও ঘরকে পরিষ্কার ও সুগন্ধি রাখুন, শুক্রবার সাদা মিষ্টি দিন।", "ख़ुद को और घर को साफ़ और सुगंधित रखें, शुक्रवार को सफ़ेद मिठाई दें।"),
    },
    "saturn": {
        "part": ("Depth of the gaze, lean cheeks, firm lips and chin", "গভীর দৃষ্টি, রোগা গাল, দৃঢ় ঠোঁট ও চিবুক", "गहरी नज़र, दुबले गाल, दृढ़ होंठ और ठोड़ी"),
        "nature": ("Patience, realism and endurance. You trust slowly and stay long.", "ধৈর্য, বাস্তববোধ ও সহনশক্তি। ধীরে বিশ্বাস করেন, অনেক দিন থাকেন।", "धैर्य, यथार्थ और सहनशक्ति। धीरे भरोसा करते हैं और लंबे समय साथ रहते हैं।"),
        "work": ("Research, law, engineering, mining, administration, public service or long projects.", "গবেষণা, আইন, প্রকৌশল, খনি, প্রশাসন, জনসেবা বা দীর্ঘ প্রকল্প।", "शोध, कानून, इंजीनियरिंग, खनन, प्रशासन, जनसेवा या लंबे प्रोजेक्ट।"),
        "care": ("Too much seriousness keeps joy waiting at the door.", "বেশি গাম্ভীর্যে আনন্দ দরজায় দাঁড়িয়ে থাকে।", "ज़्यादा गंभीरता में ख़ुशी दरवाज़े पर खड़ी रह जाती है।"),
        "practice": ("Help workers and the old on Saturdays, and light a mustard-oil lamp in the evening.", "শনিবার শ্রমজীবী ও বয়স্কদের সাহায্য করুন, সন্ধ্যায় সর্ষের তেলের প্রদীপ জ্বালান।", "शनिवार को श्रमिकों और बुज़ुर्गों की मदद करें, शाम को सरसों के तेल का दीपक जलाएँ।"),
    },
}

# id, name, place, what it governs, clear, ordinary, dull, skin patches
PALACES: tuple[tuple[str, Tri, Tri, Tri, Tri, Tri, Tri, tuple[str, ...]], ...] = (
    ("life", ("Life and fortune", "জীবন ও ভাগ্য", "जीवन और भाग्य"), ("Between the eyebrows", "দুই ভ্রুর মাঝে", "दोनों भौंहों के बीच"),
     ("Peace of mind, decisions and the general flow of luck", "মনের শান্তি, সিদ্ধান্ত ও ভাগ্যের সাধারণ গতি", "मन की शांति, फ़ैसले और भाग्य की सामान्य गति"),
     ("Open and bright: decisions come easily and help arrives in time.", "খোলা ও উজ্জ্বল: সিদ্ধান্ত সহজে আসে, সাহায্য সময়ে মেলে।", "खुला और उजला: फ़ैसले आसानी से होते हैं और मदद समय पर मिलती है।"),
     ("Luck follows your own planning. Relax the brow when you think.", "নিজের পরিকল্পনা মতো ভাগ্য চলে। ভাবার সময় ভ্রু শিথিল রাখুন।", "भाग्य आपकी योजना के साथ चलता है। सोचते समय भौंहें ढीली रखें।"),
     ("Shaded now: the mind is carrying something. Settle one pending matter this week.", "এখন ছায়া আছে: মনে কিছু চেপে আছে। এই সপ্তাহে একটি আটকে থাকা বিষয় মিটিয়ে ফেলুন।", "अभी छाया है: मन पर कोई बोझ है। इस हफ़्ते एक लंबित बात निपटा लें।"), ("glabella",)),
    ("wealth", ("Money and savings", "টাকা ও সঞ্চয়", "धन और बचत"), ("Tip and wings of the nose", "নাকের ডগা ও দুপাশ", "नाक की नोक और दोनों किनारे"),
     ("Income, saving and how money is held", "আয়, সঞ্চয় ও টাকা ধরে রাখা", "आय, बचत और पैसा टिकाना"),
     ("A good time to save, buy with thought and collect what is owed to you.", "সঞ্চয়, ভেবে কেনা ও পাওনা আদায়ের ভালো সময়।", "बचत, सोच-समझकर ख़रीद और बक़ाया वसूलने का अच्छा समय।"),
     ("Income matches effort. Small regular saving works best.", "চেষ্টা মতো আয়। নিয়মিত অল্প সঞ্চয় সবচেয়ে ভালো।", "मेहनत के अनुसार आय। नियमित छोटी बचत सबसे अच्छी।"),
     ("Dull or red now: watch spending and avoid new loans for a while.", "এখন মলিন বা লালচে: খরচে নজর দিন, কিছুদিন নতুন ঋণ নেবেন না।", "अभी मंद या लाल: ख़र्च पर नज़र रखें और कुछ समय नया क़र्ज़ न लें।"), ("nose_tip", "nose_wings")),
    ("siblings", ("Brothers, sisters and friends", "ভাইবোন ও বন্ধু", "भाई-बहन और मित्र"), ("Just above the eyebrows", "ভ্রুর ঠিক ওপরে", "भौंहों के ठीक ऊपर"),
     ("Bonds with brothers, sisters, friends and your temper", "ভাইবোন, বন্ধুর সঙ্গে বন্ধন ও নিজের মেজাজ", "भाई-बहन, मित्रों से बंधन और अपना मिज़ाज"),
     ("Brothers, sisters and friends are a support; ask for their help.", "ভাইবোন ও বন্ধুরা সহায়; তাদের সাহায্য চান।", "भाई-बहन और मित्र सहारा हैं; उनसे मदद माँगें।"),
     ("These bonds stay as warm as the time you give them.", "যতটা সময় দেন, সম্পর্ক ততটাই উষ্ণ থাকে।", "जितना समय देंगे, संबंध उतने ही गर्म रहेंगे।"),
     ("Shaded now: a small misunderstanding may be waiting. Make the first call.", "এখন ছায়া আছে: ছোট ভুল বোঝাবুঝি থাকতে পারে। আগে আপনিই ফোন করুন।", "अभी छाया है: छोटी ग़लतफ़हमी हो सकती है। पहले आप ही फ़ोन करें।"), ("above_brows",)),
    ("marriage", ("Love and marriage", "ভালোবাসা ও বিবাহ", "प्रेम और विवाह"), ("Outer corners of the eyes", "চোখের বাইরের কোণ", "आँखों के बाहरी कोने"),
     ("Partner, closeness and mutual respect", "জীবনসঙ্গী, ঘনিষ্ঠতা ও পারস্পরিক সম্মান", "जीवनसाथी, निकटता और आपसी सम्मान"),
     ("Warmth flows both ways; a good time for an honest talk about the future.", "দুদিক থেকেই উষ্ণতা; ভবিষ্যৎ নিয়ে খোলা কথার ভালো সময়।", "दोनों ओर से गर्माहट; भविष्य पर खुली बात का अच्छा समय।"),
     ("The bond is steady. A shared evening each week keeps it fresh.", "বন্ধন স্থির। সপ্তাহে একটি সন্ধ্যা একসঙ্গে কাটালে সতেজ থাকে।", "बंधन स्थिर है। हफ़्ते की एक शाम साथ बिताएँ तो ताज़ा रहता है।"),
     ("Shaded now: tiredness may be entering the bond. Listen first, advise later.", "এখন ছায়া আছে: ক্লান্তি সম্পর্কে ঢুকতে পারে। আগে শুনুন, পরে পরামর্শ দিন।", "अभी छाया है: थकान रिश्ते में आ सकती है। पहले सुनें, सलाह बाद में दें।"), ("temples",)),
    ("children", ("Children and creativity", "সন্তান ও সৃজনশীলতা", "संतान और सृजन"), ("Just below the eyes", "চোখের ঠিক নিচে", "आँखों के ठीक नीचे"),
     ("Joy from children, new ideas and vital energy", "সন্তানের আনন্দ, নতুন ভাবনা ও প্রাণশক্তি", "संतान की ख़ुशी, नए विचार और प्राणशक्ति"),
     ("Energy and creativity are fresh; good for new work and time with children.", "শক্তি ও সৃজনশীলতা সতেজ; নতুন কাজ ও ছোটদের সঙ্গে সময়ের জন্য ভালো।", "ऊर्जा और सृजन ताज़ा हैं; नए काम और बच्चों के साथ समय के लिए अच्छा।"),
     ("Joy grows with regular sleep and play.", "নিয়মিত ঘুম ও খেলায় আনন্দ বাড়ে।", "नियमित नींद और खेल से आनंद बढ़ता है।"),
     ("Dark now: usually late nights or little water. Rest before planning anything new.", "এখন গাঢ়: সাধারণত রাত জাগা বা কম জলের জন্য। নতুন কিছুর আগে বিশ্রাম নিন।", "अभी गहरा: अक्सर देर रात या कम पानी से। कुछ नया करने से पहले आराम करें।"), ("under_eyes",)),
    ("health", ("Strength and recovery", "শক্তি ও সেরে ওঠা", "शक्ति और स्वास्थ्य-लाभ"), ("Bridge of the nose, between the eyes", "দুই চোখের মাঝে নাকের গোড়া", "दोनों आँखों के बीच नाक की जड़"),
     ("Resistance, stamina and handling of stress", "প্রতিরোধ, সহনশক্তি ও চাপ সামলানো", "प्रतिरोध, दमखम और तनाव सँभालना"),
     ("You recover well. Keep the habits that brought you here.", "আপনি ভালোভাবে সেরে ওঠেন। যে অভ্যাসে এমন, তা ধরে রাখুন।", "आप अच्छी तरह सँभल जाते हैं। जिन आदतों से ऐसा है, उन्हें बनाए रखें।"),
     ("Strength is good when sleep and meals are on time.", "ঘুম ও খাওয়া সময়ে হলে শক্তি ভালো থাকে।", "नींद और भोजन समय पर हों तो शक्ति अच्छी रहती है।"),
     ("Shaded now: slow down for a few days and drink more water.", "এখন ছায়া আছে: কয়েক দিন ধীরে চলুন, বেশি জল খান।", "अभी छाया है: कुछ दिन धीमे चलें और ज़्यादा पानी पिएँ।"), ("nose_bridge",)),
    ("travel", ("Travel and change of place", "ভ্রমণ ও স্থান বদল", "यात्रा और स्थान परिवर्तन"), ("Upper sides of the forehead", "কপালের ওপরের দুই পাশ", "माथे के ऊपरी किनारे"),
     ("Journeys, moving home and gain from far places", "যাত্রা, বাসা বদল ও দূরের জায়গা থেকে লাভ", "यात्रा, घर बदलना और दूर से लाभ"),
     ("Travel and distant contacts are favourable; prepare papers now.", "ভ্রমণ ও দূরের যোগাযোগ শুভ; কাগজপত্র এখনই তৈরি করুন।", "यात्रा और दूर के संपर्क शुभ हैं; काग़ज़ात अभी तैयार करें।"),
     ("Journeys with a clear purpose bring benefit.", "স্পষ্ট উদ্দেশ্যের যাত্রায় লাভ হয়।", "साफ़ उद्देश्य वाली यात्रा से लाभ होता है।"),
     ("Shaded now: plan trips well ahead and do not hurry a move.", "এখন ছায়া আছে: যাত্রার পরিকল্পনা আগে করুন, স্থান বদলে তাড়া করবেন না।", "अभी छाया है: यात्रा की योजना पहले बनाएँ, जगह बदलने में जल्दी न करें।"), ("forehead_top",)),
    ("career", ("Career and honour", "কর্মজীবন ও সম্মান", "करियर और सम्मान"), ("Centre of the forehead", "কপালের মাঝখান", "माथे का मध्य भाग"),
     ("Post, reputation and the goodwill of seniors", "পদ, সুনাম ও ওপরওয়ালাদের সদিচ্ছা", "पद, प्रतिष्ठा और वरिष्ठों की कृपा"),
     ("Efforts are noticed; ask for the role you want.", "চেষ্টা চোখে পড়ছে; যে দায়িত্ব চান তা চেয়ে নিন।", "मेहनत दिख रही है; जो भूमिका चाहिए, माँग लें।"),
     ("Progress is steady. One new skill will speed it up.", "অগ্রগতি স্থির। একটি নতুন দক্ষতা গতি বাড়াবে।", "प्रगति स्थिर है। एक नया कौशल गति बढ़ाएगा।"),
     ("Shaded now: work pressure shows. Finish old tasks before accepting new ones.", "এখন ছায়া আছে: কাজের চাপ দেখা যায়। নতুন নেওয়ার আগে পুরোনো কাজ শেষ করুন।", "अभी छाया है: काम का दबाव दिखता है। नया लेने से पहले पुराना पूरा करें।"), ("forehead_mid",)),
    ("property", ("Home and property", "বাড়ি ও সম্পত্তি", "घर और संपत्ति"), ("Between eyebrow and eye", "ভ্রু ও চোখের মাঝে", "भौंह और आँख के बीच"),
     ("House, land and stability of the family", "বাড়ি, জমি ও পরিবারের স্থিরতা", "मकान, ज़मीन और परिवार की स्थिरता"),
     ("Matters of house and land move well.", "বাড়ি ও জমির ব্যাপার ভালো এগোয়।", "मकान और ज़मीन के काम अच्छे चलते हैं।"),
     ("Property comes through planning, step by step.", "পরিকল্পনা করে ধাপে ধাপে সম্পত্তি হয়।", "योजना से, क़दम-क़दम पर संपत्ति बनती है।"),
     ("Shaded now: check every paper before buying or signing.", "এখন ছায়া আছে: কেনা বা সই করার আগে প্রতিটি কাগজ দেখে নিন।", "अभी छाया है: ख़रीदने या हस्ताक्षर से पहले हर काग़ज़ जाँचें।"), ("below_brows",)),
    ("virtue", ("Contentment and good deeds", "মনের তৃপ্তি ও পুণ্য", "संतोष और पुण्य"), ("Lower forehead, above the brows", "ভ্রুর ওপরে কপালের নিচের অংশ", "भौंहों के ऊपर माथे का निचला भाग"),
     ("Inner happiness and the fruit of good deeds", "অন্তরের সুখ ও ভালো কাজের ফল", "भीतर का सुख और अच्छे कर्मों का फल"),
     ("The heart is satisfied, and kindness returns to you.", "মন তৃপ্ত, আর দয়া ফিরে আসে।", "मन संतुष्ट है और भलाई लौटकर आती है।"),
     ("Giving a little each month makes this area brighter.", "প্রতি মাসে অল্প দান এই অংশকে উজ্জ্বল করে।", "हर महीने थोड़ा दान इस भाग को उजला करता है।"),
     ("Shaded now: the mind is not at rest. Prayer or silence for ten minutes helps.", "এখন ছায়া আছে: মনে শান্তি কম। দশ মিনিট প্রার্থনা বা নীরবতা কাজে দেয়।", "अभी छाया है: मन अशांत है। दस मिनट प्रार्थना या मौन मदद करता है।"), ("forehead_low",)),
    ("helpers", ("Helpers and support", "সহায়ক মানুষ", "सहायक लोग"), ("Lower cheeks beside the jaw", "চোয়ালের পাশে গালের নিচের অংশ", "जबड़े के पास गाल का निचला भाग"),
     ("Juniors, staff, neighbours and help in later life", "ছোটরা, কর্মচারী, প্রতিবেশী ও শেষ বয়সের সহায়তা", "कनिष्ठ, कर्मचारी, पड़ोसी और बाद की उम्र का सहारा"),
     ("People work with you willingly.", "মানুষ খুশিমনে আপনার সঙ্গে কাজ করে।", "लोग ख़ुशी से आपके साथ काम करते हैं।"),
     ("Support is there when you treat people fairly.", "ন্যায্য ব্যবহার করলে সহায়তা থাকে।", "न्यायपूर्ण व्यवहार करें तो सहारा बना रहता है।"),
     ("Shaded now: do not depend on one person alone for a key task.", "এখন ছায়া আছে: জরুরি কাজে একজনের ওপরই নির্ভর করবেন না।", "अभी छाया है: ज़रूरी काम के लिए किसी एक पर ही निर्भर न रहें।"), ("lower_cheeks",)),
)

# region id -> state -> reading (replaces one shared sentence for all ages)
AGE_TEXT: dict[str, dict[str, Tri]] = {
    "r1": {
        "clear": ("Childhood support and early learning are read as good; what your parents taught still helps you.", "শৈশবের সহায়তা ও শুরুর শিক্ষা ভালো ধরা হয়; মা-বাবার শেখানো কথা আজও কাজে লাগে।", "बचपन का सहारा और शुरुआती शिक्षा अच्छी मानी जाती है; माता-पिता की सीख आज भी काम आती है।"),
        "normal": ("An ordinary, steady childhood: your character was formed by effort as much as by support.", "সাধারণ, স্থির শৈশব: সহায়তার মতোই চেষ্টা আপনার চরিত্র গড়েছে।", "सामान्य, स्थिर बचपन: सहारे जितना ही मेहनत ने आपका चरित्र बनाया।"),
        "dull": ("Early years are read as asking for more effort. The strength you built alone is your own now.", "শুরুর বছরগুলোতে বেশি চেষ্টা লেগেছে বলে ধরা হয়। একা গড়া সেই শক্তি এখন আপনার নিজের।", "शुरुआती वर्षों में ज़्यादा मेहनत लगी मानी जाती है। अकेले बनाई वह शक्ति अब आपकी अपनी है।"),
    },
    "r2": {
        "clear": ("The start of career is read as open: teachers, examiners and first employers are helpful.", "কর্মজীবনের শুরু খোলা ধরা হয়: শিক্ষক, পরীক্ষক ও প্রথম নিয়োগকর্তা সহায় হন।", "करियर की शुरुआत खुली मानी जाती है: शिक्षक, परीक्षक और पहले नियोक्ता सहायक रहते हैं।"),
        "normal": ("The first job or course comes through your own search. Skill learnt in these years lasts long.", "প্রথম কাজ বা পড়াশোনা নিজের খোঁজে আসে। এই সময়ের শেখা অনেক দিন থাকে।", "पहली नौकरी या पढ़ाई अपनी खोज से मिलती है। इन वर्षों की सीख लंबे समय रहती है।"),
        "dull": ("These years may bring a change of direction. Changing early is better than staying in a wrong field.", "এই সময়ে পথ বদলাতে হতে পারে। ভুল ক্ষেত্রে থেকে যাওয়ার চেয়ে আগে বদলানো ভালো।", "इन वर्षों में दिशा बदलनी पड़ सकती है। ग़लत क्षेत्र में टिके रहने से जल्दी बदलना अच्छा है।"),
    },
    "r3": {
        "clear": ("Marriage, home and position are read as moving together well. Take the larger responsibility.", "বিবাহ, ঘর ও প্রতিষ্ঠা একসঙ্গে ভালো এগোয় বলে ধরা হয়। বড় দায়িত্ব নিন।", "विवाह, घर और पद साथ-साथ अच्छे बढ़ते माने जाते हैं। बड़ी ज़िम्मेदारी लें।"),
        "normal": ("A busy, building phase: results come one after another, not all at once.", "ব্যস্ত, গড়ার সময়: ফল একটার পর একটা আসে, সব একসঙ্গে নয়।", "व्यस्त, निर्माण का समय: फल एक-एक करके आते हैं, सब एक साथ नहीं।"),
        "dull": ("Ambition and home may pull in two directions. Keep fixed hours for the family.", "উচ্চাশা ও ঘর দুদিকে টানতে পারে। পরিবারের জন্য নির্দিষ্ট সময় রাখুন।", "महत्वाकांक्षा और घर दो ओर खींच सकते हैं। परिवार के लिए तय समय रखें।"),
    },
    "r4": {
        "clear": ("Money and authority are read at their best here. Build assets and train a successor.", "এখানে অর্থ ও কর্তৃত্ব সবচেয়ে ভালো ধরা হয়। সম্পদ গড়ুন, উত্তরসূরি তৈরি করুন।", "यहाँ धन और अधिकार सबसे अच्छे माने जाते हैं। संपत्ति बनाएँ और अपना उत्तराधिकारी तैयार करें।"),
        "normal": ("Income is stable in these years. Health checks once a year protect what you have earned.", "এই বছরগুলোতে আয় স্থির থাকে। বছরে একবার স্বাস্থ্য পরীক্ষা অর্জন রক্ষা করে।", "इन वर्षों में आय स्थिर रहती है। साल में एक बार जाँच आपकी कमाई की रक्षा करती है।"),
        "dull": ("Responsibility is heavy in this phase. Reduce risk, avoid guarantees for others and rest on time.", "এই পর্বে দায়িত্ব ভারী। ঝুঁকি কমান, অন্যের জামিন হবেন না, সময়ে বিশ্রাম নিন।", "इस दौर में ज़िम्मेदारी भारी है। जोखिम घटाएँ, दूसरों की ज़मानत न लें और समय पर आराम करें।"),
    },
    "r5": {
        "clear": ("Love is read as warm and returned. Say thank you often; it keeps this area bright.", "ভালোবাসা উষ্ণ ও ফিরে পাওয়া বলে ধরা হয়। ঘন ঘন ধন্যবাদ বলুন, এই অংশ উজ্জ্বল থাকবে।", "प्रेम गर्म और लौटने वाला माना जाता है। बार-बार धन्यवाद कहें, यह भाग उजला रहेगा।"),
        "normal": ("Affection is steady. Small surprises add colour to it.", "স্নেহ স্থির। ছোট ছোট চমক তাতে রং যোগ করে।", "स्नेह स्थिर है। छोटे-छोटे सरप्राइज़ उसमें रंग भरते हैं।"),
        "dull": ("The heart wants more rest and tenderness just now. Tell someone close what you miss.", "মন এখন একটু বেশি বিশ্রাম ও কোমলতা চায়। কী অভাব বোধ করছেন কাছের কাউকে বলুন।", "मन अभी थोड़ा ज़्यादा आराम और कोमलता चाहता है। क्या कमी लगती है, किसी अपने को बताएँ।"),
    },
    "r6": {
        "clear": ("Vital energy is good; new work and family plans both have strength behind them.", "প্রাণশক্তি ভালো; নতুন কাজ ও পারিবারিক পরিকল্পনা দুটোর পেছনেই জোর আছে।", "प्राणशक्ति अच्छी है; नए काम और पारिवारिक योजना दोनों के पीछे बल है।"),
        "normal": ("Energy is ordinary and lasts when you keep regular hours.", "শক্তি স্বাভাবিক, নিয়মিত সময় মেনে চললে টিকে থাকে।", "ऊर्जा सामान्य है और नियमित दिनचर्या से बनी रहती है।"),
        "dull": ("Energy is being spent faster than it is filled. Sleep, warm food and less screen time restore it.", "শক্তি যত ভরছে তার চেয়ে দ্রুত খরচ হচ্ছে। ঘুম, গরম খাবার ও কম স্ক্রিন তা ফিরিয়ে আনে।", "ऊर्जा जितनी भरती है उससे तेज़ ख़र्च हो रही है। नींद, गर्म भोजन और कम स्क्रीन उसे लौटाते हैं।"),
    },
    "r7": {
        "clear": ("Later life is read as calm, respected and supported by the family.", "শেষ জীবন শান্ত, সম্মানিত ও পরিবারের সহায়তায় ভরা ধরা হয়।", "बाद का जीवन शांत, सम्मानित और परिवार के सहारे वाला माना जाता है।"),
        "normal": ("Later years give back what you prepare now: health, savings and good relations.", "এখন যা তৈরি করবেন, শেষ বয়সে তা-ই ফিরে পাবেন: স্বাস্থ্য, সঞ্চয় ও সুসম্পর্ক।", "अभी जो तैयार करेंगे, बाद में वही लौटेगा: सेहत, बचत और अच्छे संबंध।"),
        "dull": ("Prepare early for later years: a separate saving and one friendship outside the family.", "শেষ বয়সের জন্য আগে থেকে তৈরি হোন: আলাদা সঞ্চয় ও পরিবারের বাইরে একটি বন্ধুত্ব।", "बाद के वर्षों की तैयारी पहले करें: अलग बचत और परिवार के बाहर एक दोस्ती।"),
    },
}

BHUTA_NAMES: dict[str, Tri] = {
    "agni": ("Fire", "অগ্নি", "अग्नि"),
    "prithvi": ("Earth", "পৃথিবী", "पृथ्वी"),
    "jala": ("Water", "জল", "जल"),
    "vayu": ("Air", "বায়ু", "वायु"),
    "akasha": ("Space", "আকাশ", "आकाश"),
}

# Pancha Mahabhuta: what the element is, when strong, when weak, how to balance.
BHUTA: dict[str, tuple[Tri, Tri, Tri, Tri]] = {
    "agni": (("Drive, digestion, courage and light in the eyes.", "উদ্যম, হজম, সাহস ও চোখের দীপ্তি।", "उत्साह, पाचन, साहस और आँखों की चमक।"), ("Strong in you: you act and lead. Cool foods, water and forgiveness keep it kind.", "আপনার মধ্যে প্রবল: আপনি কাজ করেন, নেতৃত্ব দেন। ঠান্ডা খাবার, জল ও ক্ষমা একে কোমল রাখে।", "आपमें प्रबल: आप काम करते हैं, नेतृत्व करते हैं। ठंडा भोजन, पानी और क्षमा इसे सौम्य रखते हैं।"), ("Low in you: starting is the hard part. Morning sun and a fixed first task light it.", "আপনার মধ্যে কম: শুরু করাটাই কঠিন। সকালের রোদ ও দিনের প্রথম কাজ ঠিক রাখলে তা জাগে।", "आपमें कम: शुरू करना ही कठिन है। सुबह की धूप और दिन का तय पहला काम इसे जगाते हैं।"), ("Moderate in you: enough push for work without burning others.", "আপনার মধ্যে মাঝারি: কাজের জন্য যথেষ্ট উদ্যম, অন্যকে না পুড়িয়ে।", "आपमें मध्यम: काम के लिए पर्याप्त जोश, दूसरों को जलाए बिना।")),
    "prithvi": (("Stability, patience, bones and the power to hold.", "স্থিরতা, ধৈর্য, হাড় ও ধরে রাখার শক্তি।", "स्थिरता, धैर्य, हड्डियाँ और थामे रखने की शक्ति।"), ("Strong in you: reliable and enduring. Movement and change keep it from becoming stubborn.", "আপনার মধ্যে প্রবল: নির্ভরযোগ্য ও সহনশীল। নড়াচড়া ও পরিবর্তন জেদ হতে দেয় না।", "आपमें प्रबल: भरोसेमंद और टिकाऊ। हलचल और बदलाव इसे ज़िद बनने से रोकते हैं।"), ("Low in you: plans shift easily. Regular meals, sleep and one fixed routine give ground.", "আপনার মধ্যে কম: পরিকল্পনা সহজে বদলায়। নিয়মিত খাওয়া, ঘুম ও একটি বাঁধা অভ্যাস ভিত দেয়।", "आपमें कम: योजनाएँ आसानी से बदलती हैं। नियमित भोजन, नींद और एक तय दिनचर्या ज़मीन देती है।"), ("Moderate in you: steady without being fixed.", "আপনার মধ্যে মাঝারি: স্থির, তবে অনড় নন।", "आपमें मध्यम: स्थिर, पर अड़ियल नहीं।")),
    "jala": (("Feeling, softness, speech and flow of relations.", "অনুভূতি, কোমলতা, কথা ও সম্পর্কের প্রবাহ।", "भावना, कोमलता, वाणी और संबंधों का बहाव।"), ("Strong in you: loving and imaginative. Boundaries keep others' troubles from filling you.", "আপনার মধ্যে প্রবল: স্নেহশীল ও কল্পনাপ্রবণ। সীমা রাখলে অন্যের কষ্ট আপনাকে ভরিয়ে ফেলে না।", "आपमें प्रबल: स्नेही और कल्पनाशील। सीमा रखें तो दूसरों की परेशानी आप पर नहीं छाती।"), ("Low in you: feelings stay unspoken. Water, music and an honest talk loosen them.", "আপনার মধ্যে কম: অনুভূতি না বলা থাকে। জল, গান ও খোলা কথা তা সহজ করে।", "आपमें कम: भावनाएँ अनकही रहती हैं। पानी, संगीत और खुली बात उन्हें खोलते हैं।"), ("Moderate in you: you feel, yet you are not carried away.", "আপনার মধ্যে মাঝারি: অনুভব করেন, তবে ভেসে যান না।", "आपमें मध्यम: महसूस करते हैं, पर बह नहीं जाते।")),
    "vayu": (("Movement, thought, breath and freedom.", "গতি, ভাবনা, শ্বাস ও স্বাধীনতা।", "गति, विचार, साँस और आज़ादी।"), ("Strong in you: quick, curious, fond of travel. Warm food and early sleep settle it.", "আপনার মধ্যে প্রবল: দ্রুত, কৌতূহলী, ভ্রমণপ্রিয়। গরম খাবার ও আগে ঘুমানো স্থির করে।", "आपमें प्रबल: तेज़, जिज्ञासु, यात्रा-प्रेमी। गर्म भोजन और जल्दी सोना इसे शांत करते हैं।"), ("Low in you: change feels heavy. Walk, breathe deeply and see a new place each month.", "আপনার মধ্যে কম: পরিবর্তন ভারী লাগে। হাঁটুন, গভীর শ্বাস নিন, মাসে একটি নতুন জায়গা দেখুন।", "आपमें कम: बदलाव भारी लगता है। टहलें, गहरी साँस लें और हर महीने एक नई जगह देखें।"), ("Moderate in you: ideas move, and you can still sit with them.", "আপনার মধ্যে মাঝারি: ভাবনা চলে, আবার স্থির হয়েও বসতে পারেন।", "आपमें मध्यम: विचार चलते हैं और आप उनके साथ टिक भी पाते हैं।")),
    "akasha": (("Space, wisdom, silence and faith.", "প্রশস্ততা, প্রজ্ঞা, নীরবতা ও বিশ্বাস।", "विस्तार, ज्ञान, मौन और आस्था।"), ("Strong in you: thoughtful and spiritual. Keep one foot in daily duties.", "আপনার মধ্যে প্রবল: চিন্তাশীল ও আধ্যাত্মিক। রোজকার দায়িত্বেও এক পা রাখুন।", "आपमें प्रबल: विचारशील और आध्यात्मिक। रोज़ के कामों में भी एक क़दम रखें।"), ("Low in you: the day is too full. Ten empty minutes give you new answers.", "আপনার মধ্যে কম: দিন বড় ভরা। দশ মিনিট ফাঁকা রাখলে নতুন উত্তর মেলে।", "आपमें कम: दिन बहुत भरा है। दस ख़ाली मिनट नए उत्तर देते हैं।"), ("Moderate in you: you can be still when you need to be.", "আপনার মধ্যে মাঝারি: দরকারে স্থির হতে পারেন।", "आपमें मध्यम: ज़रूरत पर शांत हो पाते हैं।")),
}

# health zone id -> what to notice, what helps
HEALTH_MORE: dict[str, tuple[Tri, Tri]] = {
    "h1": (("Small spots or oiliness after heavy or late meals.", "ভারী বা দেরিতে খাওয়ার পরে ছোট দানা বা তেলতেলে ভাব।", "भारी या देर से भोजन के बाद छोटे दाने या चिकनाहट।"), ("Chew slowly, eat early at night, add fibre.", "ধীরে চিবোন, রাতে আগে খান, আঁশযুক্ত খাবার বাড়ান।", "धीरे चबाएँ, रात को जल्दी खाएँ, रेशेदार भोजन बढ़ाएँ।")),
    "h2": (("Dry or spotted skin when you drink little water.", "কম জল খেলে শুকনো বা দাগযুক্ত ত্বক।", "कम पानी पीने पर रूखी या दाग़दार त्वचा।"), ("Spread water through the day and do not hold back when nature calls.", "সারা দিনে ভাগ করে জল খান, বেগ চেপে রাখবেন না।", "दिन भर में थोड़ा-थोड़ा पानी पिएँ और वेग न रोकें।")),
    "h3": (("Visible veins or darkness in times of strain.", "চাপের সময় শিরা ফুটে ওঠা বা কালচে ভাব।", "तनाव के समय उभरी नसें या कालापन।"), ("Daily walk, less salt, and a blood-pressure check once a year.", "রোজ হাঁটা, কম নুন, বছরে একবার রক্তচাপ মাপা।", "रोज़ टहलना, कम नमक और साल में एक बार रक्तचाप की जाँच।")),
    "h4": (("Vertical creases or redness with anger, late nights or fried food.", "রাগ, রাত জাগা বা ভাজা খাবারে লম্বালম্বি ভাঁজ বা লালচে ভাব।", "गुस्सा, देर रात या तले भोजन से खड़ी सिलवटें या लाली।"), ("Bitter greens, less oil, sleep before eleven.", "তেতো শাকসবজি, কম তেল, এগারোটার আগে ঘুম।", "कड़वी सब्ज़ियाँ, कम तेल, ग्यारह बजे से पहले सोना।")),
    "h5": (("Puffiness or dark circles from little sleep, much salt or caffeine.", "কম ঘুম, বেশি নুন বা চা-কফিতে ফোলা ভাব বা কালি।", "कम नींद, ज़्यादा नमक या कैफ़ीन से सूजन या काले घेरे।"), ("Sleep seven hours, drink water by day, cut salt at night.", "সাত ঘণ্টা ঘুম, দিনে জল, রাতে নুন কম।", "सात घंटे नींद, दिन में पानी, रात में कम नमक।")),
    "h6": (("Redness or spots after spicy food or irregular meals.", "ঝাল বা অনিয়মিত খাওয়ার পরে লালচে ভাব বা দানা।", "मसालेदार या अनियमित भोजन के बाद लाली या दाने।"), ("Fixed meal times, curd or buttermilk, less spice.", "নির্দিষ্ট সময়ে খাওয়া, দই বা ঘোল, কম ঝাল।", "तय समय पर भोजन, दही या छाछ, कम मसाला।")),
    "h7": (("Redness or enlarged pores in periods of overwork.", "অতিরিক্ত কাজের সময় লালচে ভাব বা বড় রোমকূপ।", "ज़्यादा काम के समय लाली या बड़े रोमछिद्र।"), ("Slow breathing, less salt and alcohol, regular rest.", "ধীর শ্বাস, কম নুন ও মদ, নিয়মিত বিশ্রাম।", "धीमी साँस, कम नमक और शराब, नियमित आराम।")),
    "h8": (("Dull skin or spots in dusty, smoky places.", "ধুলো-ধোঁয়ার জায়গায় মলিন ত্বক বা দানা।", "धूल-धुएँ वाली जगह में मंद त्वचा या दाने।"), ("Fresh air, breathing exercise, no smoking.", "খোলা হাওয়া, শ্বাসের ব্যায়াম, ধূমপান নয়।", "ताज़ी हवा, प्राणायाम, धूम्रपान नहीं।")),
    "h9": (("Dryness or spots at the mouth corners with constipation.", "কোষ্ঠকাঠিন্যে ঠোঁটের কোণে শুষ্কতা বা দানা।", "कब्ज़ में मुँह के कोनों पर रूखापन या दाने।"), ("Fruit, soaked raisins, warm water in the morning.", "ফল, ভেজানো কিশমিশ, সকালে গরম জল।", "फल, भीगी किशमिश, सुबह गुनगुना पानी।")),
    "h10": (("Peeling or paleness when digestion is weak.", "হজম দুর্বল হলে ঠোঁট ফাটা বা ফ্যাকাশে।", "पाचन कमज़ोर हो तो होंठ फटना या फीकापन।"), ("Light cooked food, green vegetables, enough water.", "হালকা রান্না, সবুজ সবজি, পর্যাপ্ত জল।", "हल्का पका भोजन, हरी सब्ज़ियाँ, पर्याप्त पानी।")),
    "h11": (("Spots that come and go with the month or with stress.", "মাসের সময়ে বা চাপে দানা ওঠা ও মিলিয়ে যাওয়া।", "महीने के साथ या तनाव में दाने आना-जाना।"), ("Regular sleep, less sugar; ask a doctor if it stays.", "নিয়মিত ঘুম, কম চিনি; না কমলে ডাক্তার দেখান।", "नियमित नींद, कम चीनी; बना रहे तो डॉक्टर से मिलें।")),
}

# chakra id -> when flowing, when low
CHAKRA_MORE: dict[str, tuple[Tri, Tri]] = {
    "crown": (("You feel guided and unhurried.", "মনে হয় কেউ পথ দেখাচ্ছে, তাড়া থাকে না।", "लगता है कोई राह दिखा रहा है, हड़बड़ी नहीं रहती।"), ("Days feel empty of meaning.", "দিনগুলো অর্থহীন লাগে।", "दिन बेमतलब लगते हैं।")),
    "third_eye": (("Ideas are clear and your first sense is often right.", "ভাবনা স্পষ্ট, প্রথম অনুভবটাই অনেক সময় ঠিক হয়।", "विचार साफ़ रहते हैं और पहला आभास अक्सर सही होता है।"), ("Doubt, heavy head, too many opinions.", "সন্দেহ, মাথা ভার, অনেক মত।", "संदेह, भारी सिर, बहुत-सी राय।")),
    "throat": (("You say what you mean with kindness.", "মনের কথা নরম করে বলতে পারেন।", "मन की बात प्यार से कह पाते हैं।"), ("Words stay stuck or come out sharp.", "কথা আটকে থাকে বা কড়া হয়ে বেরোয়।", "शब्द अटकते हैं या तीखे निकलते हैं।")),
    "heart": (("You give and receive love easily.", "সহজে ভালোবাসা দেন ও নেন।", "आसानी से प्यार देते और लेते हैं।"), ("Old hurt keeps you guarded.", "পুরোনো কষ্ট আপনাকে সতর্ক রাখে।", "पुरानी चोट आपको सतर्क रखती है।")),
    "solar": (("You trust yourself and finish what you begin.", "নিজের ওপর ভরসা থাকে, শুরু করা কাজ শেষ করেন।", "ख़ुद पर भरोसा रहता है और शुरू किया काम पूरा करते हैं।"), ("Self-doubt or a need to control.", "নিজেকে সন্দেহ বা সব নিয়ন্ত্রণের ইচ্ছা।", "ख़ुद पर संदेह या सब नियंत्रित करने की चाह।")),
    "sacral": (("Joy, taste and new ideas come freely.", "আনন্দ, রুচি ও নতুন ভাবনা সহজে আসে।", "आनंद, रुचि और नए विचार सहज आते हैं।"), ("Little enjoyment, or too much of it.", "আনন্দ কম, অথবা বাড়াবাড়ি।", "आनंद कम, या उसकी अति।")),
    "root": (("You feel safe, sleep well and plan calmly.", "নিরাপদ বোধ করেন, ভালো ঘুমোন, শান্তভাবে পরিকল্পনা করেন।", "सुरक्षित महसूस करते हैं, अच्छी नींद आती है, शांति से योजना बनाते हैं।"), ("Worry about money, home or the future.", "টাকা, ঘর বা ভবিষ্যৎ নিয়ে দুশ্চিন্তা।", "पैसे, घर या भविष्य की चिंता।")),
}

# forehead line -> subject, extra when clear, extra when broken
LINE_MORE: dict[str, tuple[Tri, Tri, Tri]] = {
    "saturn": (("Determination, depth and long labour", "সংকল্প, গভীরতা ও দীর্ঘ পরিশ্রম", "संकल्प, गहराई और लंबी मेहनत"), ("You think far ahead, and good judgement grows with age.", "আপনি অনেক দূর ভাবেন, বয়সের সঙ্গে বিচারবুদ্ধি বাড়ে।", "आप दूर तक सोचते हैं और उम्र के साथ समझ बढ़ती है।"), ("Complaint and low mood pass sooner when you finish one small task a day.", "রোজ একটি ছোট কাজ শেষ করলে অভিযোগ ও মনমরা ভাব তাড়াতাড়ি কাটে।", "रोज़ एक छोटा काम पूरा करें तो शिकायत और उदासी जल्दी जाती है।")),
    "jupiter": (("Knowledge, faith, money and honesty", "জ্ঞান, বিশ্বাস, অর্থ ও সততা", "ज्ञान, आस्था, धन और ईमानदारी"), ("Honest, restrained and fond of learning; people trust you with money.", "সৎ, সংযমী ও বিদ্যানুরাগী; মানুষ টাকার ব্যাপারে আপনাকে বিশ্বাস করে।", "ईमानदार, संयमी और विद्या-प्रेमी; लोग पैसे के मामले में आप पर भरोसा करते हैं।"), ("Expenses may outrun income; a written monthly account settles the mind too.", "আয়ের চেয়ে খরচ বাড়তে পারে; মাসের লেখা হিসাব মনকেও শান্ত করে।", "ख़र्च आय से आगे जा सकता है; महीने का लिखित हिसाब मन भी शांत करता है।")),
    "mars": (("Courage, discipline and rivals", "সাহস, শৃঙ্খলা ও প্রতিদ্বন্দ্বী", "साहस, अनुशासन और प्रतिद्वंद्वी"), ("Orders, competition and quick action bring you gain.", "নির্দেশ দেওয়া, প্রতিযোগিতা ও দ্রুত কাজে লাভ হয়।", "नेतृत्व, मुक़ाबला और तेज़ काम से लाभ होता है।"), ("Courage drops when rivals speak behind you; answer with work, not words.", "আড়ালে সমালোচনায় সাহস কমে; কথায় নয়, কাজে উত্তর দিন।", "पीठ पीछे बातों से साहस घटता है; शब्दों से नहीं, काम से जवाब दें।")),
    "sun": (("Fame, self-respect and position", "যশ, আত্মসম্মান ও পদ", "यश, आत्मसम्मान और पद"), ("Your name becomes known in your own field.", "নিজের ক্ষেত্রে আপনার নাম ছড়ায়।", "अपने क्षेत्र में आपका नाम होता है।"), ("Do not compare your pace with others; honour arrives after steady years.", "অন্যের গতির সঙ্গে তুলনা করবেন না; স্থির চেষ্টার পরে সম্মান আসে।", "अपनी गति की तुलना दूसरों से न करें; लगातार मेहनत के बाद सम्मान आता है।")),
    "moon": (("Mind, mother and imagination", "মন, মা ও কল্পনা", "मन, माँ और कल्पना"), ("Intuition is good, and travel or water gives you peace.", "অন্তর্দৃষ্টি ভালো; ভ্রমণ বা জলের ধারে মন শান্ত হয়।", "अंतर्ज्ञान अच्छा है; यात्रा या जल के पास मन शांत होता है।"), ("Write your feelings down before speaking of them.", "অনুভূতির কথা বলার আগে লিখে ফেলুন।", "भावनाएँ बोलने से पहले लिख लें।")),
    "venus": (("Love, comfort and taste", "ভালোবাসা, সুখ ও রুচি", "प्रेम, सुख और रुचि"), ("Married life, art and vehicles are read as sources of joy.", "দাম্পত্য, শিল্প ও বাহন আনন্দের উৎস ধরা হয়।", "दांपत्य, कला और वाहन आनंद के स्रोत माने जाते हैं।"), ("Attraction and patience need equal weight in love.", "ভালোবাসায় আকর্ষণ ও ধৈর্য দুটোরই সমান দাম দিন।", "प्रेम में आकर्षण और धैर्य दोनों को बराबर महत्व दें।")),
    "mercury": (("Speech, trade and memory", "কথা, ব্যবসা ও স্মৃতি", "वाणी, व्यापार और याददाश्त"), ("Calculation and conversation both bring income.", "হিসাব ও কথাবার্তা দুটোই আয় আনে।", "हिसाब और बातचीत दोनों से आय होती है।"), ("Read agreements twice before signing.", "সই করার আগে চুক্তি দুবার পড়ুন।", "हस्ताक्षर से पहले समझौता दो बार पढ़ें।")),
}

# remedy id -> why it helps, daily steps
REMEDY_STEPS: dict[str, tuple[Tri, ...]] = {
    "skin": (("Morning: wash with cool water, then moisturise.", "সকালে: ঠান্ডা জলে মুখ ধুয়ে ময়েশ্চারাইজার লাগান।", "सुबह: ठंडे पानी से मुँह धोकर मॉइश्चराइज़र लगाएँ।"), ("Noon: use sun protection and drink water.", "দুপুরে: রোদ থেকে ত্বক বাঁচান, জল খান।", "दोपहर: धूप से बचाव करें और पानी पिएँ।"), ("Night: clean the face before sleep, however late it is.", "রাতে: যত দেরিই হোক, ঘুমের আগে মুখ পরিষ্কার করুন।", "रात: कितनी भी देर हो, सोने से पहले चेहरा साफ़ करें।")),
    "exercise": (("Puff the cheeks for ten seconds, five times.", "গাল ফুলিয়ে দশ সেকেন্ড রাখুন, পাঁচবার।", "गाल फुलाकर दस सेकंड रखें, पाँच बार।"), ("Smile wide with lips closed, hold and release ten times.", "ঠোঁট বন্ধ রেখে বড় হাসি দিন, ধরে ছাড়ুন, দশবার।", "होंठ बंद रखकर बड़ी मुस्कान दें, रोकें और छोड़ें, दस बार।"), ("Massage upwards from chin to temples with a little oil.", "অল্প তেল দিয়ে চিবুক থেকে কপালের পাশ পর্যন্ত ওপরের দিকে মালিশ করুন।", "थोड़े तेल से ठोड़ी से कनपटी तक ऊपर की ओर मालिश करें।")),
    "forehead": (("Comb the hair off the forehead in the daytime.", "দিনের বেলা চুল কপাল থেকে সরিয়ে রাখুন।", "दिन में बाल माथे से हटाकर रखें।"), ("Press lightly outwards from the centre for one minute.", "মাঝখান থেকে বাইরের দিকে এক মিনিট হালকা চাপ দিন।", "बीच से बाहर की ओर एक मिनट हल्का दबाव दें।"), ("Put a sandal or saffron tilak in the morning.", "সকালে চন্দন বা জাফরানের তিলক দিন।", "सुबह चंदन या केसर का तिलक लगाएँ।")),
    "brows": (("Brush them outwards after washing the face.", "মুখ ধোয়ার পরে বাইরের দিকে আঁচড়ান।", "मुँह धोने के बाद बाहर की ओर सँवारें।"), ("Apply a drop of castor or coconut oil at night.", "রাতে এক ফোঁটা রেড়ির বা নারকেল তেল লাগান।", "रात को एक बूँद अरंडी या नारियल तेल लगाएँ।"), ("Remove stray hair between them, but do not thin them.", "মাঝের বাড়তি লোম তুলুন, তবে ভ্রু পাতলা করবেন না।", "बीच के फ़ालतू बाल हटाएँ, पर भौंहें पतली न करें।")),
    "eyes": (("Look at something far away for a minute every hour.", "প্রতি ঘণ্টায় এক মিনিট দূরের কিছু দেখুন।", "हर घंटे एक मिनट दूर की कोई चीज़ देखें।"), ("Splash cool water in the morning; kajal suits this area.", "সকালে ঠান্ডা জলের ঝাপটা দিন; কাজল এখানে মানায়।", "सुबह ठंडे पानी के छींटे दें; काजल यहाँ जँचता है।"), ("Keep screens away for an hour before sleep.", "ঘুমের এক ঘণ্টা আগে স্ক্রিন সরিয়ে রাখুন।", "सोने से एक घंटा पहले स्क्रीन हटा दें।")),
    "chin": (("Lift the chin and look up for ten seconds, five times.", "চিবুক তুলে ওপরে তাকান দশ সেকেন্ড, পাঁচবার।", "ठोड़ी उठाकर दस सेकंड ऊपर देखें, पाँच बार।"), ("Keep the neck long while using a phone.", "ফোন দেখার সময় ঘাড় সোজা রাখুন।", "फ़ोन देखते समय गर्दन सीधी रखें।"), ("Keep one promise a day, however small.", "রোজ একটি কথা রাখুন, যত ছোটই হোক।", "रोज़ एक वादा निभाएँ, चाहे छोटा हो।")),
    "smile": (("Greet three people a day with a smile first.", "দিনে তিনজনকে আগে হেসে সম্ভাষণ করুন।", "दिन में तीन लोगों को पहले मुस्कुराकर नमस्ते करें।"), ("Keep the lips soft with ghee or balm.", "ঘি বা লিপবামে ঠোঁট নরম রাখুন।", "घी या लिप बाम से होंठ नरम रखें।"), ("Speak one honest praise every evening.", "প্রতি সন্ধ্যায় একটি আন্তরিক প্রশংসা করুন।", "हर शाम एक सच्ची तारीफ़ करें।")),
    "nose": (("Keep the tip clean of blackheads and oil.", "নাকের ডগা তেল ও ব্ল্যাকহেড থেকে পরিষ্কার রাখুন।", "नाक की नोक को तेल और ब्लैकहेड से साफ़ रखें।"), ("Breathe slowly through both nostrils for five minutes.", "পাঁচ মিনিট দুই নাক দিয়ে ধীরে শ্বাস নিন।", "पाँच मिनट दोनों नथुनों से धीमी साँस लें।"), ("Write down each expense for thirty days.", "তিরিশ দিন প্রতিটি খরচ লিখুন।", "तीस दिन हर ख़र्च लिखें।")),
}

# metric -> name, when low, when high
MEASURES: dict[str, tuple[Tri, Tri, Tri]] = {
    "wh_ratio": (("Width of the face", "মুখের প্রস্থ", "चेहरे की चौड़ाई"), ("narrower: inward, thoughtful", "সরু: অন্তর্মুখী, চিন্তাশীল", "पतला: अंतर्मुखी, विचारशील"), ("broader: outgoing, forceful", "চওড়া: মিশুকে, জোরালো", "चौड़ा: मिलनसार, ज़ोरदार")),
    "forehead_h": (("Height of the forehead", "কপালের উচ্চতা", "माथे की ऊँचाई"), ("shorter: quick, practical", "ছোট: দ্রুত, বাস্তববাদী", "छोटा: तेज़, व्यावहारिक"), ("taller: reflective, far-seeing", "উঁচু: গভীর ভাবনা, দূরদৃষ্টি", "ऊँचा: गहरी सोच, दूरदृष्टि")),
    "brow_cheek": (("Width of the forehead", "কপালের প্রস্থ", "माथे की चौड़ाई"), ("narrower: focused on one field", "সরু: এক ক্ষেত্রে মন", "पतला: एक क्षेत्र पर ध्यान"), ("wider: many talents", "চওড়া: বহু গুণ", "चौड़ा: कई प्रतिभाएँ")),
    "brow_thick": (("Thickness of the eyebrows", "ভ্রুর ঘনত্ব", "भौंहों की मोटाई"), ("finer: sensitive, tactful", "সরু: সংবেদনশীল, কুশলী", "पतली: संवेदनशील, व्यवहार-कुशल"), ("thicker: vigorous, firm", "ঘন: তেজি, দৃঢ়", "मोटी: ऊर्जावान, दृढ़")),
    "eye_size": (("Size of the eyes", "চোখের আকার", "आँखों का आकार"), ("smaller: careful, exact", "ছোট: সতর্ক, নিখুঁত", "छोटी: सावधान, सटीक"), ("larger: open, feeling", "বড়: খোলা মন, আবেগী", "बड़ी: खुला मन, भावुक")),
    "eye_gap": (("Space between the eyes", "দুই চোখের ফাঁক", "आँखों के बीच की दूरी"), ("closer: concentrated", "কাছাকাছি: একাগ্র", "पास: एकाग्र"), ("wider: broad-minded", "দূরে: উদার মন", "दूर: खुला दिमाग़")),
    "eye_tilt": (("Tilt of the eyes", "চোখের ঢাল", "आँखों का झुकाव"), ("lower: gentle, caring", "নিচু: কোমল, যত্নশীল", "नीचे: कोमल, देखभाल करने वाला"), ("higher: ambitious, hopeful", "উঁচু: উচ্চাশী, আশাবাদী", "ऊपर: महत्वाकांक्षी, आशावादी")),
    "nose_len": (("Length of the nose", "নাকের দৈর্ঘ্য", "नाक की लंबाई"), ("shorter: quick, flexible", "ছোট: চটপটে, নমনীয়", "छोटी: फुर्तीला, लचीला"), ("longer: patient, planned", "লম্বা: ধৈর্যশীল, পরিকল্পিত", "लंबी: धैर्यवान, योजनाबद्ध")),
    "nose_w": (("Width of the nose", "নাকের প্রস্থ", "नाक की चौड़ाई"), ("narrower: careful with money", "সরু: টাকায় সাবধানী", "पतली: पैसे में सावधान"), ("wider: generous, earns through people", "চওড়া: উদার, মানুষের মাধ্যমে আয়", "चौड़ी: उदार, लोगों से कमाई")),
    "mouth_w": (("Width of the mouth", "মুখের হাঁ-এর প্রস্থ", "मुँह की चौड़ाई"), ("smaller: reserved, principled", "ছোট: সংযত, নীতিবান", "छोटा: संयमी, सिद्धांतवादी"), ("wider: generous, sociable", "চওড়া: উদার, মিশুকে", "चौड़ा: उदार, मिलनसार")),
    "lip_thick": (("Fullness of the lips", "ঠোঁটের ভরাট ভাব", "होंठों का भराव"), ("thinner: discreet, controlled", "পাতলা: সংযত, গোপনীয়", "पतले: संयमी, गोपनीय"), ("fuller: warm, expressive", "ভরাট: উষ্ণ, মন খোলা", "भरे: स्नेही, खुले दिल")),
    "jaw_cheek": (("Strength of the jaw", "চোয়ালের দৃঢ়তা", "जबड़े की मज़बूती"), ("finer: refined, flexible", "সরু: মার্জিত, নমনীয়", "पतला: सुसंस्कृत, लचीला"), ("stronger: enduring, resolute", "দৃঢ়: সহনশীল, সংকল্পী", "मज़बूत: सहनशील, संकल्पी")),
    "chin_h": (("Length of the chin", "চিবুকের দৈর্ঘ্য", "ठोड़ी की लंबाई"), ("shorter: tender, adaptable", "ছোট: কোমল, মানিয়ে নেওয়া", "छोटी: कोमल, ढल जाने वाला"), ("longer: persevering", "লম্বা: অধ্যবসায়ী", "लंबी: दृढ़-प्रयासी")),
    "cheek_full": (("Fullness of the cheeks", "গালের ভরাট ভাব", "गालों का भराव"), ("leaner: disciplined, private", "রোগা: সংযত, অন্তর্মুখী", "दुबले: अनुशासित, निजी"), ("fuller: cheerful, supported", "ভরাট: হাসিখুশি, সহায়তা পান", "भरे: प्रसन्न, सहारा पाने वाला")),
}

SYMMETRY: dict[str, tuple[Tri, Tri]] = {
    "high": (("Very even face", "খুব সমান মুখ", "बहुत संतुलित चेहरा"), ("The two halves match closely, read as mental clarity and steady luck. People find you calm. Allow yourself a little disorder now and then.", "দুই অর্ধেক প্রায় এক, একে মনের স্বচ্ছতা ও স্থির ভাগ্য বলে ধরা হয়। মানুষ আপনাকে শান্ত মনে করে। মাঝে মাঝে একটু এলোমেলো হতে দিন।", "दोनों आधे लगभग एक-से हैं, इसे मन की स्पष्टता और स्थिर भाग्य माना जाता है। लोग आपको शांत पाते हैं। कभी-कभी थोड़ा बेतरतीब भी रहने दें।")),
    "mid": (("Slight natural difference", "সামান্য স্বাভাবিক পার্থক্য", "हल्का स्वाभाविक अंतर"), ("Most faces are like this. It is read as creativity, adaptability and recovering quickly from setbacks.", "বেশির ভাগ মুখ এমনই। একে সৃজনশীলতা, মানিয়ে নেওয়া ও দ্রুত ঘুরে দাঁড়ানোর লক্ষণ ধরা হয়।", "ज़्यादातर चेहरे ऐसे ही होते हैं। इसे सृजनशीलता, ढलने की क्षमता और जल्दी सँभलने का संकेत माना जाता है।")),
    "low": (("Two different halves", "দুই অর্ধেক আলাদা", "दोनों आधे अलग"), ("Read as a life of strong turns that gave you depth and experience, not as bad luck. Your public and private selves may differ; let them meet.", "একে দুর্ভাগ্য নয়, বড় বড় মোড় নেওয়া জীবন বলে ধরা হয়, যা গভীরতা ও অভিজ্ঞতা দিয়েছে। বাইরের ও ভেতরের আপনি আলাদা হতে পারেন; দুজনকে মিলতে দিন।", "इसे दुर्भाग्य नहीं, बड़े मोड़ों वाला जीवन माना जाता है जिसने गहराई और अनुभव दिया। बाहर और भीतर का रूप अलग हो सकता है; दोनों को मिलने दें।")),
}
UNEVEN_PART: dict[str, tuple[Tri, Tri]] = {
    "eye_asym": (("Eyes", "চোখ", "आँखें"), ("Logic one day, feeling the next. Decide after both have spoken.", "একদিন যুক্তি, আরেক দিন আবেগ। দুটোর কথা শুনে সিদ্ধান্ত নিন।", "एक दिन तर्क, दूसरे दिन भावना। दोनों की सुनकर फ़ैसला लें।")),
    "lip_asym": (("Mouth", "মুখ", "मुँह"), ("Feeling and words do not always match. Ask: did you understand what I meant?", "মনের ভাব ও কথা সব সময় মেলে না। জিজ্ঞেস করুন, আমি কী বোঝাতে চেয়েছি বুঝেছ তো?", "मन और शब्द हर बार नहीं मिलते। पूछें, मेरी बात समझ आई?")),
    "side_balance": (("Cheek and jaw", "গাল ও চোয়াল", "गाल और जबड़ा"), ("Firm at times and unsure at others. A written aim keeps you on one road.", "কখনো দৃঢ়, কখনো দ্বিধায়। লেখা লক্ষ্য আপনাকে এক পথে রাখে।", "कभी दृढ़, कभी दुविधा में। लिखा हुआ लक्ष्य आपको एक राह पर रखता है।")),
}
