"""Course readings that are chosen by MEASURING the photo.

Source: the client's seven-day face-reading course (rules theirs, wording
fresh). `app/services/face_cv/face_insights.py` decides which ones apply.

Each entry: id -> (title{en,bn,hi}, text{en,bn,hi}).
"""

from __future__ import annotations

Tri = tuple[str, str, str]

TOPICS: dict[str, Tri] = {
    "standout": ("Your standout feature", "সবচেয়ে চোখে পড়া অঙ্গ", "सबसे उभरा हुआ अंग"),
    "side": ("Right and left side of the face", "মুখের ডান ও বাঁ দিক", "चेहरे का दायाँ और बायाँ भाग"),
    "zone": ("Three zones of the face", "মুখের তিন অঞ্চল", "चेहरे के तीन क्षेत्र"),
    "element": ("Type of your face shape", "মুখের গড়নের ধরন", "चेहरे की बनावट का प्रकार"),
    "brow_set": ("Where the eyebrows sit", "ভ্রুর অবস্থান", "भौंहों की स्थिति"),
    "brow_density": ("Eyebrow density", "ভ্রুর ঘনত্ব", "भौंहों का घनत्व"),
    "brow_part": ("Strongest part of the eyebrow", "ভ্রুর সবচেয়ে জোরালো অংশ", "भौंह का सबसे मज़बूत भाग"),
    "brow_line": ("Line of the eyebrow", "ভ্রুর রেখা", "भौंह की रेखा"),
    "nose_set": ("Height of the nose", "নাকের উচ্চতা", "नाक की ऊँचाई"),
    "nose_size": ("Size of the nose", "নাকের আকার", "नाक का आकार"),
    "nose_tilt": ("Tilt of the nose", "নাকের ঝোঁক", "नाक का झुकाव"),
    "philtrum": ("Groove above the lip", "নাক ও ঠোঁটের মাঝের খাঁজ", "नाक और होंठ के बीच की नाली"),
    "mouth": ("Size of the mouth", "মুখের (ঠোঁটের) প্রস্থ", "मुँह की चौड़ाई"),
    "lip_balance": ("Upper and lower lip", "ওপর ও নিচের ঠোঁট", "ऊपरी और निचला होंठ"),
    "cheek_line": ("Lines beside the mouth", "মুখের দুপাশের রেখা", "मुँह के दोनों ओर की रेखाएँ"),
}

PHOTO: dict[str, tuple[Tri, Tri]] = {
    # ---- standout feature
    "standout.eyes": (("Eyes", "চোখ", "आँखें"), ("Your eyes stand out most. They speak for your character: people read your feelings there first, so your gaze wins trust.", "আপনার চোখ সবচেয়ে বেশি নজর কাড়ে। চোখই আপনার চরিত্র বলে দেয়; মানুষ আগে সেখানেই মনের ভাব পড়ে, তাই দৃষ্টিতেই বিশ্বাস জেতেন।", "आपकी आँखें सबसे अधिक ध्यान खींचती हैं। वे आपका चरित्र बताती हैं; लोग पहले वहीं भाव पढ़ते हैं, इसलिए नज़र से भरोसा जीतते हैं।")),
    "standout.nose": (("Nose", "নাক", "नाक"), ("Your nose stands out most: a sign of ambition and courage. You like to set the goal yourself and move towards it.", "আপনার নাক সবচেয়ে চোখে পড়ে: উচ্চাকাঙ্ক্ষা ও সাহসের লক্ষণ। নিজের লক্ষ্য নিজেই ঠিক করে এগোতে ভালোবাসেন।", "आपकी नाक सबसे उभरी है: महत्वाकांक्षा और साहस का संकेत। लक्ष्य ख़ुद तय करके बढ़ना पसंद है।")),
    "standout.lips": (("Lips", "ঠোঁট", "होंठ"), ("Your lips stand out most: communication and love lead your life. Words, warmth and expression are your strength.", "আপনার ঠোঁট সবচেয়ে চোখে পড়ে: কথা ও ভালোবাসাই আপনার জীবনের চালিকাশক্তি। প্রকাশের ক্ষমতা আপনার জোর।", "आपके होंठ सबसे उभरे हैं: संवाद और प्रेम आपके जीवन को चलाते हैं। शब्द और अपनापन आपकी ताक़त हैं।")),
    "standout.forehead": (("Forehead", "কপাল", "माथा"), ("Your forehead stands out most: learning and thinking lead you. Study, planning and ideas bring your progress.", "আপনার কপাল সবচেয়ে চোখে পড়ে: জ্ঞান ও চিন্তা আপনাকে চালায়। পড়াশোনা, পরিকল্পনা ও ভাবনা থেকেই উন্নতি।", "आपका माथा सबसे उभरा है: ज्ञान और विचार आपको चलाते हैं। पढ़ाई, योजना और विचारों से उन्नति।")),
    "standout.chin": (("Chin", "চিবুক", "ठोड़ी"), ("Your chin stands out most: principles matter to you. You hold to what you think is right, and people rely on that.", "আপনার চিবুক সবচেয়ে চোখে পড়ে: নীতি আপনার কাছে বড়। যা ঠিক মনে করেন তাতে অটল থাকেন, মানুষ তার ওপর ভরসা করে।", "आपकी ठोड़ी सबसे उभरी है: सिद्धांत आपके लिए बड़े हैं। जो सही लगे उस पर टिके रहते हैं, लोग इसी पर भरोसा करते हैं।")),
    "standout.cheeks": (("Cheeks", "গাল", "गाल"), ("Your cheeks stand out most: happiness is your gift. You lift the mood of the people around you.", "আপনার গাল সবচেয়ে চোখে পড়ে: আনন্দই আপনার দান। আশেপাশের মানুষের মন ভালো করে দেন।", "आपके गाल सबसे उभरे हैं: ख़ुशी आपका उपहार है। आसपास के लोगों का मन हल्का कर देते हैं।")),
    # ---- halves
    "side.right": (("Right side stronger", "ডান দিক জোরালো", "दायाँ भाग प्रबल"), ("The right half is a little fuller. You lean towards people: friends, society, politeness and a spiritual side.", "ডান অর্ধেক সামান্য ভরাট। আপনার টান মানুষের দিকে: বন্ধু, সমাজ, ভদ্রতা ও আধ্যাত্মিকতা।", "दायाँ भाग थोड़ा भरा है। झुकाव लोगों की ओर: मित्र, समाज, शिष्टता और आध्यात्मिक पक्ष।")),
    "side.left": (("Left side stronger", "বাঁ দিক জোরালো", "बायाँ भाग प्रबल"), ("The left half is a little fuller. You lean inward: family, feelings and a quiet inner strength.", "বাঁ অর্ধেক সামান্য ভরাট। আপনার টান ভেতরের দিকে: পরিবার, আবেগ ও নীরব মনের জোর।", "बायाँ भाग थोड़ा भरा है। झुकाव भीतर की ओर: परिवार, भावनाएँ और शांत आंतरिक शक्ति।")),
    "side.even": (("Both sides even", "দুই দিক সমান", "दोनों भाग समान"), ("Both halves are nearly equal. Your outer life with friends and your inner life with family stay in balance.", "দুই অর্ধেক প্রায় সমান। বাইরের বন্ধু-সমাজ আর ভেতরের পরিবার-আবেগ, দুয়ের ভারসাম্য থাকে।", "दोनों भाग लगभग बराबर हैं। बाहर का मित्र-समाज और भीतर का परिवार-भाव, दोनों में संतुलन रहता है।")),
    # ---- zones
    "zone.mental_large": (("Large thinking zone", "চিন্তার অঞ্চল বড়", "विचार क्षेत्र बड़ा"), ("Of the three parts of your face, the forehead takes the larger share. You think before you act, love knowledge, are generous and quick-witted, and like change more than staying in one place.", "মুখের তিন ভাগের মধ্যে কপালের ভাগ বড়। কাজের আগে ভাবেন, জ্ঞান ভালোবাসেন, উদার ও উপস্থিত বুদ্ধির; এক জায়গায় থাকার চেয়ে বদল পছন্দ।", "चेहरे के तीन भागों में माथे का हिस्सा बड़ा है। करने से पहले सोचते हैं, ज्ञान प्रिय है, उदार और हाज़िरजवाब; एक जगह टिकने से अधिक बदलाव पसंद।")),
    "zone.mental_small": (("Small thinking zone", "চিন্তার অঞ্চল ছোট", "विचार क्षेत्र छोटा"), ("Of the three parts of your face, the forehead takes the smaller share. You are pure-hearted, shy and steady, avoid quarrels, and love with full dedication.", "মুখের তিন ভাগের মধ্যে কপালের ভাগ ছোট। আপনি নির্মল মনের, লাজুক ও স্থির; ঝগড়া এড়ান, ভালোবাসায় সম্পূর্ণ নিবেদিত।", "चेहरे के तीन भागों में माथे का हिस्सा छोटा है। आप साफ़ दिल, शर्मीले और स्थिर हैं; झगड़े से बचते हैं और पूरे मन से प्रेम करते हैं।")),
    "zone.social_large": (("Large social zone", "সামাজিক অঞ্চল বড়", "सामाजिक क्षेत्र बड़ा"), ("The middle zone, brows to nose, leads. You are practical and creative, enjoy comfort, and name and fame matter to you.", "ভ্রু থেকে নাক পর্যন্ত মাঝের অঞ্চল প্রধান। আপনি বাস্তববাদী ও সৃজনশীল, আরাম পছন্দ করেন, নাম-যশ গুরুত্বপূর্ণ।", "भौंह से नाक तक का मध्य क्षेत्र प्रमुख है। आप व्यावहारिक और रचनात्मक हैं, सुविधा पसंद है, नाम-यश मायने रखता है।")),
    "zone.social_small": (("Small social zone", "সামাজিক অঞ্চল ছোট", "सामाजिक क्षेत्र छोटा"), ("The middle zone is small. You work very hard, enjoy a challenge, and put respect above money.", "মাঝের অঞ্চল ছোট। আপনি খুব পরিশ্রমী, চ্যালেঞ্জ ভালোবাসেন, টাকার চেয়ে সম্মান বড়।", "मध्य क्षेत्र छोटा है। आप बहुत मेहनती हैं, चुनौती पसंद है, धन से बढ़कर सम्मान।")),
    "zone.physical_large": (("Large physical zone", "শারীরিক অঞ্চল বড়", "शारीरिक क्षेत्र बड़ा"), ("The lower zone, nose to chin, leads. You learn by doing, notice your surroundings, and do well in active or sporting work.", "নাক থেকে চিবুক পর্যন্ত নিচের অঞ্চল প্রধান। হাতে-কলমে শেখেন, চারপাশ খেয়াল রাখেন, সক্রিয় কাজ বা খেলায় ভালো।", "नाक से ठोड़ी तक का निचला क्षेत्र प्रमुख है। करके सीखते हैं, आसपास पर ध्यान रहता है, सक्रिय काम या खेल में अच्छे।")),
    "zone.physical_small": (("Small physical zone", "শারীরিক অঞ্চল ছোট", "शारीरिक क्षेत्र छोटा"), ("The lower zone is small. You are more connected with your inner world than with physical show.", "নিচের অঞ্চল ছোট। বাইরের জাঁকের চেয়ে নিজের ভেতরের জগতের সঙ্গেই আপনার যোগ বেশি।", "निचला क्षेत्र छोटा है। बाहरी दिखावे से अधिक अपने भीतर की दुनिया से जुड़े हैं।")),
    "zone.even": (("Three zones even", "তিন অঞ্চল সমান", "तीनों क्षेत्र संतुलित"), ("Thinking, social and physical zones are close to equal, so mind, dealings and action support one another.", "চিন্তা, সমাজ ও শরীর, তিন অঞ্চল প্রায় সমান; তাই মন, ব্যবহার ও কাজ একে অন্যকে সাহায্য করে।", "विचार, समाज और शरीर के तीनों क्षेत्र लगभग बराबर हैं, इसलिए मन, व्यवहार और कर्म एक-दूसरे का साथ देते हैं।")),
    # ---- element
    "element.wood": (("Long, even face", "লম্বাটে মুখ", "लंबा चेहरा"), ("Deep thinker, analytical and ambitious. You grow like a tree: slowly, steadily and upward.", "গভীর চিন্তাশীল, বিশ্লেষণী ও উচ্চাকাঙ্ক্ষী। গাছের মতো ধীরে, স্থিরভাবে ওপরে ওঠেন।", "गहरे विचारक, विश्लेषक और महत्वाकांक्षी। पेड़ की तरह धीरे-धीरे, लगातार ऊपर बढ़ते हैं।")),
    "element.fire": (("Broad jaw, narrower forehead", "চওড়া চোয়াল, তুলনায় সরু কপাল", "चौड़ा जबड़ा, उससे सँकरा माथा"), ("Passionate, ambitious and full of drive. Anger rises fast, so give it time to cool.", "আবেগী, উচ্চাকাঙ্ক্ষী ও উদ্যমী। রাগ দ্রুত ওঠে, ঠান্ডা হওয়ার সময় দিন।", "जोशीले, महत्वाकांक्षी और ऊर्जावान। गुस्सा जल्दी आता है, उसे ठंडा होने दें।")),
    "element.earth": (("Broad, square face", "চওড়া, চৌকো মুখ", "चौड़ा, चौकोर चेहरा"), ("Reliable, patient and practical. You carry more work than you should; learn to rest.", "নির্ভরযোগ্য, ধৈর্যশীল ও বাস্তববাদী। প্রয়োজনের বেশি কাজ কাঁধে নেন; বিশ্রাম শিখুন।", "भरोसेमंद, धैर्यवान और व्यावहारिक। ज़रूरत से अधिक काम उठाते हैं; आराम करना सीखें।")),
    "element.metal": (("Face narrower below, oval outline", "ডিম্বাকার, নিচের দিকে সরু মুখ", "अंडाकार, नीचे की ओर सँकरा चेहरा"), ("Disciplined, fair and a natural organiser. High standards are your strength and also your pressure.", "শৃঙ্খলাপরায়ণ, ন্যায়নিষ্ঠ ও গোছানো। উঁচু মানদণ্ড আপনার শক্তি, আবার চাপও।", "अनुशासित, न्यायप्रिय और अच्छे व्यवस्थापक। ऊँचे मानक आपकी ताक़त भी हैं और दबाव भी।")),
    "element.water": (("Round, soft face", "গোল, কোমল মুখ", "गोल, कोमल चेहरा"), ("Adaptable, sensitive and diplomatic. You find a way around obstacles instead of breaking them.", "মানিয়ে নিতে পারেন, সংবেদনশীল ও কূটনৈতিক। বাধা ভাঙার বদলে পাশ কাটিয়ে পথ খুঁজে নেন।", "ढल जाने वाले, संवेदनशील और व्यवहारकुशल। रुकावट तोड़ने की जगह उसके पास से रास्ता निकालते हैं।")),
    # ---- brows
    "brow_set.high": (("High-set eyebrows", "উঁচুতে বসা ভ্রু", "ऊँची भौंहें"), ("High standards and a love of comfort. You gain from property, are cautious in decisions, and are fun with a chosen few.", "উঁচু মানদণ্ড ও আরামপ্রিয়। জমি-বাড়িতে লাভ, সিদ্ধান্তে সাবধানী, বাছাই করা মানুষের সঙ্গে প্রাণবন্ত।", "ऊँचे मानक और सुविधा पसंद। संपत्ति से लाभ, फ़ैसलों में सावधान, चुने हुए लोगों के साथ ज़िंदादिल।")),
    "brow_set.low": (("Low-set eyebrows", "নিচুতে বসা ভ্রু", "नीची भौंहें"), ("Restless and quick to act. Wait a day before a big decision and you will regret less.", "অস্থির ও চটজলদি। বড় সিদ্ধান্তের আগে এক দিন অপেক্ষা করলে আফসোস কমবে।", "बेचैन और जल्दबाज़। बड़े फ़ैसले से पहले एक दिन रुकें तो पछतावा कम होगा।")),
    "brow_set.normal": (("Normally set eyebrows", "স্বাভাবিক অবস্থানের ভ্রু", "सामान्य स्थान की भौंहें"), ("Balanced, friendly and moderate. You take the time a decision needs, and dislike people who keep putting things off.", "ভারসাম্যপূর্ণ, বন্ধুসুলভ ও সংযত। সিদ্ধান্তে যতটা সময় দরকার নেন; কাজ ফেলে রাখা মানুষ অপছন্দ।", "संतुलित, मिलनसार और संयमी। फ़ैसले को ज़रूरी समय देते हैं; काम टालने वाले पसंद नहीं।")),
    "brow_density.light": (("Light eyebrows", "হালকা ভ্রু", "हल्की भौंहें"), ("One task at a time suits you, and your anger does not last long.", "একবারে একটি কাজই আপনার মানায়, আর রাগ বেশিক্ষণ থাকে না।", "एक समय में एक काम आपको भाता है, और गुस्सा देर तक नहीं रहता।")),
    "brow_density.dense": (("Dense eyebrows", "ঘন ভ্রু", "घनी भौंहें"), ("Intellectual and able to handle many tasks together. Take care not to take over.", "বুদ্ধিদীপ্ত, একসঙ্গে অনেক কাজ সামলান। অন্যের ওপর কর্তৃত্ব যেন না হয়, খেয়াল রাখুন।", "बौद्धिक, एक साथ कई काम सँभालते हैं। दूसरों पर हावी न हों, ध्यान रखें।")),
    "brow_part.plan": (("Planning part (near the nose)", "পরিকল্পনার অংশ (নাকের কাছে)", "योजना वाला भाग (नाक के पास)"), ("The start of your eyebrow is strongest: you plan well before beginning.", "ভ্রুর শুরুটা সবচেয়ে জোরালো: শুরু করার আগে ভালো পরিকল্পনা করেন।", "भौंह की शुरुआत सबसे मज़बूत: आरंभ से पहले अच्छी योजना बनाते हैं।")),
    "brow_part.manage": (("Managing part (middle)", "পরিচালনার অংশ (মাঝখান)", "प्रबंधन वाला भाग (बीच)"), ("The middle of your eyebrow is strongest: you organise people and work smoothly.", "ভ্রুর মাঝখান সবচেয়ে জোরালো: মানুষ ও কাজ সুন্দরভাবে সামলান।", "भौंह का बीच सबसे मज़बूत: लोगों और काम को अच्छे से सँभालते हैं।")),
    "brow_part.act": (("Action part (outer end)", "কাজের অংশ (বাইরের প্রান্ত)", "कर्म वाला भाग (बाहरी सिरा)"), ("The end of your eyebrow is strongest: you finish what you start.", "ভ্রুর শেষ প্রান্ত সবচেয়ে জোরালো: যা শুরু করেন, শেষ করেন।", "भौंह का अंत सबसे मज़बूत: जो शुरू करते हैं, पूरा करते हैं।")),
    "brow_line.up": (("Eyebrows rising upward", "ওপরের দিকে ওঠা ভ্রু", "ऊपर उठती भौंहें"), ("A strong leader who speaks freely, works on own terms and seizes chances. Learn to accept a no.", "জোরালো নেতা: খোলাখুলি বলেন, নিজের শর্তে চলেন, সুযোগ কাজে লাগান। 'না' মেনে নিতে শিখুন।", "मज़बूत नेता: खुलकर बोलते हैं, अपनी शर्तों पर चलते हैं, मौक़ा नहीं छोड़ते। 'ना' स्वीकारना सीखें।")),
    # ---- nose
    "nose_set.high": (("High-set nose", "উঁচুতে বসা নাক", "ऊँची नाक"), ("Ambition and career come first; you aim high.", "উচ্চাকাঙ্ক্ষা ও কর্মজীবন আগে; লক্ষ্য উঁচু।", "महत्वाकांक्षा और करियर पहले; लक्ष्य ऊँचा।")),
    "nose_set.low": (("Low-set nose", "নিচুতে বসা নাক", "नीची नाक"), ("Grounded and reliable; people can depend on you.", "মাটির মানুষ, নির্ভরযোগ্য; সবাই ভরসা করতে পারে।", "ज़मीन से जुड़े और भरोसेमंद; लोग आप पर निर्भर रह सकते हैं।")),
    "nose_size.big": (("Large nose", "বড় নাক", "बड़ी नाक"), ("A born leader who prefers to be in charge. Keep ego in check and your influence grows.", "জন্মগত নেতা, দায়িত্ব হাতে নিতে ভালোবাসেন। অহং সামলালে প্রভাব বাড়ে।", "जन्मजात नेता, कमान अपने हाथ में पसंद। अहं पर काबू रखें तो प्रभाव बढ़ेगा।")),
    "nose_size.small": (("Small nose", "ছোট নাক", "छोटी नाक"), ("Cheerful and efficient; you get things done without fuss.", "হাসিখুশি ও দক্ষ; ঝামেলা ছাড়াই কাজ সারেন।", "ख़ुशमिज़ाज और कुशल; बिना शोर काम पूरा करते हैं।")),
    "nose_tilt.right": (("Tilted to your right", "আপনার ডান দিকে হেলা", "आपकी दाईं ओर झुकी"), ("A sweet voice, with anger that comes quickly.", "মিষ্টি কণ্ঠ, তবে রাগ দ্রুত আসে।", "मीठी आवाज़, पर गुस्सा जल्दी आता है।")),
    "nose_tilt.left": (("Tilted to your left", "আপনার বাঁ দিকে হেলা", "आपकी बाईं ओर झुकी"), ("Strict in manner; guard your stamina and add some gentleness.", "ব্যবহারে কড়া; শরীরের শক্তি ধরে রাখুন, একটু কোমল হোন।", "व्यवहार में सख़्त; दमखम सँभालें और थोड़ी नरमी लाएँ।")),
    # ---- philtrum
    "philtrum.long": (("Long groove", "লম্বা খাঁজ", "लंबी नाली"), ("Good energy and staying power.", "ভালো প্রাণশক্তি ও টিকে থাকার ক্ষমতা।", "अच्छी ऊर्जा और टिके रहने की क्षमता।")),
    "philtrum.broad": (("Broad groove", "চওড়া খাঁজ", "चौड़ी नाली"), ("Talkative, expressive and happy among people.", "কথাবার্তায় খোলামেলা, মানুষের মাঝে খুশি।", "बातूनी, अभिव्यक्त और लोगों के बीच ख़ुश।")),
    "philtrum.small": (("Small groove", "ছোট খাঁজ", "छोटी नाली"), ("Reserved and careful; you keep private matters private.", "সংযত ও সাবধানী; নিজের কথা নিজের কাছেই রাখেন।", "संयमी और सावधान; निजी बातें निजी रखते हैं।")),
    "philtrum.widening": (("Narrow above, wide below", "ওপরে সরু, নিচে চওড়া", "ऊपर सँकरी, नीचे चौड़ी"), ("Reserved at first, open once comfortable. You adapt well; good health and long life are read here.", "শুরুতে সংযত, স্বচ্ছন্দ হলে খোলামেলা। ভালো মানিয়ে নেন; সুস্থতা ও দীর্ঘ জীবনের লক্ষণ।", "शुरू में संकोची, सहज होने पर खुले। अच्छे से ढलते हैं; स्वास्थ्य और लंबी आयु का संकेत।")),
    "philtrum.narrowing": (("Wide above, narrow below", "ওপরে চওড়া, নিচে সরু", "ऊपर चौड़ी, नीचे सँकरी"), ("A smooth early life; you protect your space and feelings. Save energy and money for later years.", "শুরুর জীবন মসৃণ; নিজের জায়গা ও আবেগ আগলে রাখেন। পরের বছরের জন্য শক্তি ও অর্থ জমান।", "शुरुआती जीवन सहज; अपना दायरा और भावनाएँ बचाकर रखते हैं। आगे के वर्षों के लिए ऊर्जा और धन बचाएँ।")),
    "philtrum.sharp_m": (("Sharp M at the lip", "ঠোঁটের ওপর স্পষ্ট M", "होंठ पर स्पष्ट M"), ("Charm, creativity, a good memory and a gift for communication.", "আকর্ষণ, সৃজনশীলতা, ভালো স্মৃতি ও কথা বলার গুণ।", "आकर्षण, रचनात्मकता, अच्छी याददाश्त और संवाद की कला।")),
    # ---- mouth
    "mouth.big": (("Wide mouth", "চওড়া মুখ", "चौड़ा मुँह"), ("Generous and hard-working; you win people over and love to travel.", "উদার ও পরিশ্রমী; মানুষকে আপন করে নেন, ভ্রমণ ভালোবাসেন।", "उदार और मेहनती; लोगों को अपना बना लेते हैं, यात्रा प्रिय।")),
    "mouth.small": (("Small mouth", "ছোট মুখ", "छोटा मुँह"), ("Reserved, principled and practical; you say only what is needed.", "সংযত, নীতিবান ও বাস্তববাদী; যতটুকু দরকার ততটুকুই বলেন।", "संयमी, सिद्धांतवादी और व्यावहारिक; जितना ज़रूरी उतना ही बोलते हैं।")),
    "lip_balance.upper_thin": (("Thinner upper lip", "ওপরের ঠোঁট পাতলা", "ऊपरी होंठ पतला"), ("Romantic and comfort-loving, though you speak little about it.", "রোমান্টিক ও আরামপ্রিয়, তবে তা নিয়ে কমই কথা বলেন।", "रोमांटिक और आरामपसंद, पर इस बारे में कम बोलते हैं।")),
    "lip_balance.upper_full": (("Fuller upper lip", "ওপরের ঠোঁট ভরাট", "ऊपरी होंठ भरा हुआ"), ("Helpful and talkative; you give first and ask later.", "সাহায্যপ্রিয় ও আলাপী; আগে দেন, পরে চান।", "मददगार और बातूनी; पहले देते हैं, बाद में माँगते हैं।")),
    "lip_balance.even": (("Lips in proportion", "দুই ঠোঁট মানানসই", "दोनों होंठ संतुलित"), ("Balance between giving and receiving, talking and listening.", "দেওয়া-নেওয়া আর বলা-শোনার মধ্যে ভারসাম্য।", "देने-लेने और बोलने-सुनने में संतुलन।")),
    # ---- cheek lines
    "cheek_line.deep": (("Clear, deep lines", "স্পষ্ট, গভীর রেখা", "स्पष्ट, गहरी रेखाएँ"), ("Expressive and a good communicator; work rests on your own experience.", "ভাব প্রকাশে ও যোগাযোগে দক্ষ; কাজ নিজের অভিজ্ঞতার ওপর দাঁড়ায়।", "अभिव्यक्ति और संवाद में कुशल; काम अपने अनुभव पर टिका है।")),
    "cheek_line.faint": (("Faint lines", "হালকা রেখা", "हल्की रेखाएँ"), ("Reserved about yourself; share your plans with people you trust.", "নিজের বিষয়ে চাপা; বিশ্বস্ত মানুষের সঙ্গে পরিকল্পনা ভাগ করুন।", "अपने बारे में संकोची; भरोसेमंद लोगों से योजनाएँ बाँटें।")),
    "cheek_line.uneven": (("Uneven lines", "দুই পাশে অসমান রেখা", "असमान रेखाएँ"), ("Career moves through ups and downs; steady savings make it easier.", "কর্মজীবনে ওঠানামা থাকে; নিয়মিত সঞ্চয় পথ সহজ করে।", "करियर में उतार-चढ़ाव; नियमित बचत राह आसान करती है।")),
}

# ---------------------------------------------------------------- forehead lines
PLANETS: dict[str, Tri] = {
    "saturn": ("Saturn", "শনি", "शनि"),
    "jupiter": ("Jupiter", "বৃহস্পতি", "बृहस्पति"),
    "mars": ("Mars", "মঙ্গল", "मंगल"),
    "sun": ("Sun", "সূর্য", "सूर्य"),
    "moon": ("Moon", "চন্দ্র", "चंद्र"),
    "venus": ("Venus", "শুক্র", "शुक्र"),
    "mercury": ("Mercury", "বুধ", "बुध"),
}

# planet -> (when the line is clear, when it is broken)
PLANET_LINES: dict[str, tuple[Tri, Tri]] = {
    "saturn": (("Hard work turns into a solid career; patience and discipline carry you.", "পরিশ্রম মজবুত কর্মজীবনে রূপ নেয়; ধৈর্য ও শৃঙ্খলা আপনাকে এগিয়ে দেয়।", "मेहनत ठोस करियर में बदलती है; धैर्य और अनुशासन आगे ले जाते हैं।"), ("Work brings delays; steady routine and patience are the answer.", "কাজে দেরি হয়; নিয়মিত অভ্যাস ও ধৈর্যই উপায়।", "काम में देरी होती है; नियमित दिनचर्या और धैर्य ही उपाय है।")),
    "jupiter": (("Wisdom and a gift for teaching or advising; respect follows.", "প্রজ্ঞা ও শেখানো বা পরামর্শ দেওয়ার গুণ; সম্মান আসে।", "ज्ञान और सिखाने या सलाह देने का गुण; सम्मान मिलता है।"), ("Money and belief may waver; save regularly and learn from a good teacher.", "অর্থ ও বিশ্বাস টলতে পারে; নিয়মিত সঞ্চয় করুন, ভালো শিক্ষকের কাছে শিখুন।", "धन और विश्वास डगमगा सकते हैं; नियमित बचत करें और अच्छे गुरु से सीखें।")),
    "mars": (("Energy and courage, with support from brothers and friends.", "উদ্যম ও সাহস, ভাই ও বন্ধুদের সহায়তা।", "ऊर्जा और साहस, भाइयों और मित्रों का साथ।"), ("Energy scatters; avoid quarrels and finish one thing at a time.", "শক্তি ছড়িয়ে যায়; বিবাদ এড়িয়ে একটি করে কাজ শেষ করুন।", "ऊर्जा बिखरती है; झगड़े से बचें और एक-एक काम पूरा करें।")),
    "sun": (("Recognition and authority, and blessings from the father's side.", "স্বীকৃতি ও কর্তৃত্ব, পিতৃপক্ষের আশীর্বাদ।", "पहचान और अधिकार, पिता पक्ष का आशीर्वाद।"), ("Recognition comes late; keep good relations with seniors.", "স্বীকৃতি দেরিতে আসে; গুরুজনদের সঙ্গে সম্পর্ক ভালো রাখুন।", "पहचान देर से मिलती है; बड़ों से संबंध अच्छे रखें।")),
    "moon": (("Emotional peace and closeness to the mother.", "মনের শান্তি ও মায়ের সঙ্গে নৈকট্য।", "मन की शांति और माँ से निकटता।"), ("Moods change often; rest and quiet time help.", "মন ঘন ঘন বদলায়; বিশ্রাম ও নিরিবিলি সময় দরকার।", "मन बार-बार बदलता है; आराम और एकांत मदद करते हैं।")),
    "venus": (("Comfort, beauty and happiness in the family.", "আরাম, সৌন্দর্য ও পারিবারিক সুখ।", "सुविधा, सौंदर्य और पारिवारिक सुख।"), ("Comforts come with effort; give time to your relationships.", "আরাম পেতে পরিশ্রম লাগে; সম্পর্কে সময় দিন।", "सुविधाएँ मेहनत से मिलती हैं; रिश्तों को समय दें।")),
    "mercury": (("Good speech and many skills; trade and communication suit you.", "সুন্দর কথা ও নানা দক্ষতা; ব্যবসা ও যোগাযোগের কাজ মানায়।", "अच्छी वाणी और अनेक कौशल; व्यापार और संवाद उपयुक्त।"), ("Words may be misunderstood; write important things down.", "কথার ভুল মানে হতে পারে; জরুরি কথা লিখে রাখুন।", "बात का ग़लत अर्थ निकल सकता है; ज़रूरी बातें लिख लें।")),
}

LINE_COMBOS: dict[str, tuple[Tri, Tri]] = {
    "none": (("No clear lines", "স্পষ্ট রেখা নেই", "कोई स्पष्ट रेखा नहीं"), ("A forehead without lines is uncommon and is read as a cheerful, light-hearted nature.", "রেখাহীন কপাল কম দেখা যায়; এটি হাসিখুশি, হালকা মনের লক্ষণ।", "रेखा रहित माथा कम दिखता है; यह हँसमुख और हल्के मन का संकेत है।")),
    "fortunate": (("Saturn, Jupiter and Mars all clear", "শনি, বৃহস্পতি ও মঙ্গল রেখা স্পষ্ট", "शनि, बृहस्पति और मंगल रेखा स्पष्ट"), ("A very fortunate combination: work, wisdom and courage support each other.", "খুব শুভ যোগ: কর্ম, প্রজ্ঞা ও সাহস একে অন্যকে সাহায্য করে।", "बहुत शुभ योग: कर्म, ज्ञान और साहस एक-दूसरे का साथ देते हैं।")),
    "three_clear": (("Three clear lines", "তিনটি স্পষ্ট রেখা", "तीन स्पष्ट रेखाएँ"), ("Good character; people respect your conduct.", "সচ্চরিত্রের লক্ষণ; মানুষ আপনার আচরণকে সম্মান করে।", "अच्छे चरित्र का संकेत; लोग आपके आचरण का सम्मान करते हैं।")),
    "many_broken": (("Several broken lines", "অনেকগুলো ভাঙা রেখা", "कई टूटी रेखाएँ"), ("Many worries at once. Take them one by one and rest your mind.", "একসঙ্গে অনেক চিন্তা। একটি একটি করে মেটান, মনকে বিশ্রাম দিন।", "एक साथ कई चिंताएँ। एक-एक करके सुलझाएँ और मन को आराम दें।")),
    "saturn_jupiter_wavy": (("Clear Saturn, broken Jupiter", "শনি স্পষ্ট, বৃহস্পতি ভাঙা", "शनि स्पष्ट, बृहस्पति टूटी"), ("In marriage your partner's view may carry more weight; talk decisions over together.", "দাম্পত্যে সঙ্গীর মত বেশি ভারী হতে পারে; সিদ্ধান্ত একসঙ্গে নিন।", "विवाह में साथी की राय अधिक भारी हो सकती है; फ़ैसले मिलकर लें।")),
    "saturn_mars_wavy": (("Clear Saturn, broken Mars", "শনি স্পষ্ট, মঙ্গল ভাঙা", "शनि स्पष्ट, मंगल टूटी"), ("High status through steady work.", "নিয়মিত কাজে উঁচু প্রতিষ্ঠা।", "लगातार काम से ऊँची प्रतिष्ठा।")),
    "saturn_jupiter_broken": (("Saturn and Jupiter both broken", "শনি ও বৃহস্পতি দুটোই ভাঙা", "शनि और बृहस्पति दोनों टूटी"), ("Be cautious with money promises, and keep your own word firmly.", "টাকার প্রতিশ্রুতিতে সাবধান থাকুন, নিজের কথাও ঠিক রাখুন।", "धन के वादों में सावधान रहें, और अपना वचन पक्का रखें।")),
    "sun_moon": (("Sun and Moon lines together", "সূর্য ও চন্দ্র রেখা একসঙ্গে", "सूर्य और चंद्र रेखा साथ"), ("Very fortunate: honour outside and peace at home.", "খুব শুভ: বাইরে সম্মান, ঘরে শান্তি।", "बहुत शुभ: बाहर सम्मान, घर में शांति।")),
}

# ---------------------------------------------------------------- regions of life
# id, ages, name, theme, skin patches read
AGE_REGIONS: list[tuple[str, tuple[int, int] | None, Tri, Tri, tuple[str, ...]]] = [
    ("r1", (0, 20), ("Top of the forehead", "কপালের ওপরের অংশ", "माथे का ऊपरी भाग"), ("childhood, studies and the parents' home", "শৈশব, পড়াশোনা ও পিতৃগৃহ", "बचपन, पढ़ाई और माता-पिता का घर"), ("forehead_top",)),
    ("r2", (21, 26), ("Middle of the forehead", "কপালের মাঝখান", "माथे का बीच"), ("the start of career and earning", "কর্মজীবন ও আয়ের শুরু", "करियर और कमाई की शुरुआत"), ("forehead_mid",)),
    ("r3", (27, 39), ("Between and above the eyebrows", "দুই ভ্রুর মাঝে ও ওপরে", "भौंहों के बीच और ऊपर"), ("ambition, marriage and finding your place", "উচ্চাকাঙ্ক্ষা, বিবাহ ও নিজের প্রতিষ্ঠা", "महत्वाकांक्षा, विवाह और अपनी पहचान"), ("glabella", "above_brows")),
    ("r4", (40, 60), ("Eyes to the tip of the nose", "চোখ থেকে নাকের ডগা", "आँखों से नाक की नोक तक"), ("wealth, responsibility and authority", "সম্পদ, দায়িত্ব ও কর্তৃত্ব", "धन, ज़िम्मेदारी और अधिकार"), ("nose_bridge", "nose_tip")),
    ("r5", None, ("Cheeks", "গাল", "गाल"), ("love and closeness at every age", "সব বয়সে ভালোবাসা ও নৈকট্য", "हर उम्र में प्रेम और निकटता"), ("cheeks",)),
    ("r6", None, ("Groove above the lip", "নাক ও ঠোঁটের মাঝের খাঁজ", "नाक और होंठ के बीच"), ("vitality and children", "প্রাণশক্তি ও সন্তান", "जीवन-शक्ति और संतान"), ("upper_lip",)),
    ("r7", (61, 100), ("Chin", "চিবুক", "ठोड़ी"), ("later life, rest and the fruit of your work", "পরবর্তী জীবন, বিশ্রাম ও কর্মফল", "बाद का जीवन, विश्राम और कर्मफल"), ("chin",)),
]

REGION_STATE: dict[str, Tri] = {
    "clear": ("This area looks clear and even, read as a smoother, more supported phase.", "এই অংশ পরিষ্কার ও সমান দেখাচ্ছে: তুলনায় মসৃণ, সহায়তা পাওয়া সময়ের লক্ষণ।", "यह भाग साफ़ और एकसार दिखता है: सहज और सहयोग वाले समय का संकेत।"),
    "normal": ("This area looks normal: results follow your effort.", "এই অংশ স্বাভাবিক দেখাচ্ছে: ফল আপনার চেষ্টার মতোই আসে।", "यह भाग सामान्य दिखता है: फल आपके प्रयास के अनुसार।"),
    "dull": ("This area looks darker or more uneven than the rest, read as a phase that asks for more patience and care.", "এই অংশ বাকি মুখের চেয়ে গাঢ় বা অসমান দেখাচ্ছে: এই সময়ে বেশি ধৈর্য ও যত্ন লাগে।", "यह भाग बाक़ी चेहरे से गहरा या असमान दिखता है: इस समय अधिक धैर्य और देखभाल चाहिए।"),
}

# Which part of life the skin above / below the brows and on the nose speaks for.
SKIN_SIGNS: dict[str, tuple[str, Tri, Tri, Tri]] = {
    "siblings": ("above_brows", ("Above the eyebrows: brothers and sisters", "ভ্রুর ওপরে: ভাইবোন", "भौंहों के ऊपर: भाई-बहन"), ("Clear skin here: a warm bond with brothers and sisters.", "এখানে ত্বক পরিষ্কার: ভাইবোনের সঙ্গে ভালো সম্পর্ক।", "यहाँ त्वचा साफ़: भाई-बहनों से अच्छा संबंध।"), ("A darker look here: give time to brothers and sisters and clear small misunderstandings.", "এখানে একটু গাঢ়: ভাইবোনকে সময় দিন, ছোট ভুল বোঝাবুঝি মেটান।", "यहाँ थोड़ा गहरा: भाई-बहनों को समय दें, छोटी ग़लतफ़हमियाँ दूर करें।")),
    "assets": ("below_brows", ("Below the eyebrows: property", "ভ্রুর নিচে: সম্পত্তি", "भौंहों के नीचे: संपत्ति"), ("Clear skin here: gains from house and property.", "এখানে ত্বক পরিষ্কার: ঘরবাড়ি ও সম্পত্তিতে লাভ।", "यहाँ त्वचा साफ़: घर और संपत्ति से लाभ।"), ("A darker look here: check papers well before buying property.", "এখানে একটু গাঢ়: সম্পত্তি কেনার আগে কাগজ ভালো করে দেখুন।", "यहाँ थोड़ा गहरा: संपत्ति लेने से पहले काग़ज़ अच्छे से देखें।")),
    "nose_health": ("nose_bridge", ("Top of the nose: well-being", "নাকের গোড়া: সুস্থতা", "नाक का ऊपरी भाग: स्वास्थ्य"), ("Clear here: good general vitality.", "এখানে পরিষ্কার: ভালো প্রাণশক্তি।", "यहाँ साफ़: अच्छी जीवन-शक्ति।"), ("Uneven here: rest, water and regular check-ups help.", "এখানে অসমান: বিশ্রাম, জল ও নিয়মিত পরীক্ষা কাজে দেয়।", "यहाँ असमान: आराम, पानी और नियमित जाँच लाभ देंगे।")),
    "nose_money": ("nose_tip", ("Tip of the nose: money", "নাকের ডগা: অর্থ", "नाक की नोक: धन"), ("Clear and bright: money stays with you.", "পরিষ্কার ও উজ্জ্বল: টাকা হাতে থাকে।", "साफ़ और चमकीली: धन आपके पास टिकता है।"), ("Dull here: watch spending for a while.", "এখানে মলিন: কিছুদিন খরচে নজর রাখুন।", "यहाँ फीकी: कुछ समय ख़र्च पर नज़र रखें।")),
}

# id, face area, organ, patch
HEALTH_ZONES: list[tuple[str, Tri, Tri, str | None]] = [
    ("h1", ("Centre of the upper forehead", "কপালের ওপরের মাঝখান", "ऊपरी माथे का बीच"), ("small intestine", "ক্ষুদ্রান্ত্র", "छोटी आँत"), "forehead_top"),
    ("h2", ("Sides of the upper forehead", "কপালের ওপরের দুপাশ", "ऊपरी माथे के किनारे"), ("bladder", "মূত্রাশয়", "मूत्राशय"), None),
    ("h3", ("Temples", "কানপাটি", "कनपटी"), ("heart", "হৃদয়", "हृदय"), "temples"),
    ("h4", ("Between the eyebrows and outer eyes", "দুই ভ্রুর মাঝে ও চোখের বাইরের দিক", "भौंहों के बीच और आँखों के बाहर"), ("liver", "যকৃৎ", "यकृत"), "glabella"),
    ("h5", ("Under the eyes", "চোখের নিচে", "आँखों के नीचे"), ("kidneys", "বৃক্ক", "गुर्दे"), "under_eyes"),
    ("h6", ("Upper cheeks", "গালের ওপরের অংশ", "ऊपरी गाल"), ("stomach", "পাকস্থলী", "पेट"), "cheeks"),
    ("h7", ("Nose", "নাক", "नाक"), ("heart", "হৃদয়", "हृदय"), "nose_tip"),
    ("h8", ("Lower cheeks", "গালের নিচের অংশ", "निचले गाल"), ("lungs", "ফুসফুস", "फेफड़े"), "lower_cheeks"),
    ("h9", ("Beside the mouth", "মুখের দুপাশ", "मुँह के दोनों ओर"), ("large intestine", "বৃহদন্ত্র", "बड़ी आँत"), None),
    ("h10", ("Lips", "ঠোঁট", "होंठ"), ("stomach", "পাকস্থলী", "पेट"), None),
    ("h11", ("Chin", "চিবুক", "ठोड़ी"), ("hormones and reproductive system", "হরমোন ও প্রজননতন্ত্র", "हार्मोन और प्रजनन तंत्र"), "chin"),
]
HEALTH_NOTE: Tri = (
    "A traditional map, not a medical test. If something worries you, please see a doctor.",
    "এটি প্রাচীন মানচিত্র, ডাক্তারি পরীক্ষা নয়। কোনো সমস্যা মনে হলে ডাক্তার দেখান।",
    "यह पारंपरिक मानचित्र है, चिकित्सा जाँच नहीं। कोई परेशानी लगे तो डॉक्टर से मिलें।",
)
HEALTH_HINT: Tri = (
    "This area looks darker or redder than the rest in this photo. Rest, water and simple food help.",
    "এই ছবিতে অংশটি বাকি মুখের চেয়ে গাঢ় বা লালচে। বিশ্রাম, জল ও সহজ খাবার কাজে দেয়।",
    "इस फ़ोटो में यह भाग बाक़ी चेहरे से गहरा या लाल दिखता है। आराम, पानी और सादा भोजन मदद करेंगे।",
)

# id, name, place on the face, theme, how to balance it, colour, patch
CHAKRAS: list[tuple[str, Tri, Tri, Tri, Tri, str, str | None]] = [
    ("crown", ("Crown chakra", "সহস্রার চক্র", "सहस्रार चक्र"), ("Top of the head", "মাথার চূড়া", "सिर का शीर्ष"), ("faith and inner peace", "বিশ্বাস ও অন্তরের শান্তি", "आस्था और आंतरिक शांति"), ("Sit in silence for ten minutes a day.", "দিনে দশ মিনিট চুপ করে বসুন।", "रोज़ दस मिनट मौन बैठें।"), "#8E5BD0", None),
    ("third_eye", ("Third-eye chakra", "আজ্ঞা চক্র", "आज्ञा चक्र"), ("Between the eyebrows", "দুই ভ্রুর মাঝে", "भौंहों के बीच"), ("intuition and clear thinking", "অন্তর্দৃষ্টি ও স্বচ্ছ চিন্তা", "अंतर्दृष्टि और स्पष्ट सोच"), ("Rest your eyes and meditate on this point.", "চোখকে বিশ্রাম দিন, এই বিন্দুতে ধ্যান করুন।", "आँखों को आराम दें और इस बिंदु पर ध्यान करें।"), "#4B4FC4", "glabella"),
    ("throat", ("Throat chakra", "বিশুদ্ধ চক্র", "विशुद्ध चक्र"), ("Neck, below the chin", "গলা, চিবুকের নিচে", "गला, ठोड़ी के नीचे"), ("honest expression", "সৎ প্রকাশ", "सच्ची अभिव्यक्ति"), ("Chant, sing or read aloud.", "জপ, গান বা জোরে পাঠ করুন।", "जप, गायन या ज़ोर से पाठ करें।"), "#2F8FD8", None),
    ("heart", ("Heart chakra", "অনাহত চক্র", "अनाहत चक्र"), ("Left wing of the nose", "নাকের বাঁ পাটা", "नाक का बायाँ नथुना"), ("love and forgiveness", "ভালোবাসা ও ক্ষমা", "प्रेम और क्षमा"), ("Breathe slowly and forgive one small thing each day.", "ধীরে শ্বাস নিন, রোজ একটি ছোট বিষয় ক্ষমা করুন।", "धीरे साँस लें और रोज़ एक छोटी बात क्षमा करें।"), "#3FA45B", "nose_wings"),
    ("solar", ("Solar plexus chakra", "মণিপুর চক্র", "मणिपुर चक्र"), ("Right wing of the nose", "নাকের ডান পাটা", "नाक का दायाँ नथुना"), ("confidence and willpower", "আত্মবিশ্বাস ও ইচ্ছাশক্তি", "आत्मविश्वास और इच्छाशक्ति"), ("Take morning sun and keep one promise to yourself daily.", "সকালের রোদ নিন, রোজ নিজেকে দেওয়া একটি কথা রাখুন।", "सुबह की धूप लें और रोज़ ख़ुद से किया एक वादा निभाएँ।"), "#E0A800", "nose_wings"),
    ("sacral", ("Sacral chakra", "স্বাধিষ্ঠান চক্র", "स्वाधिष्ठान चक्र"), ("Above the upper lip", "ওপরের ঠোঁটের ওপরে", "ऊपरी होंठ के ऊपर"), ("creativity and joy", "সৃজনশীলতা ও আনন্দ", "रचनात्मकता और आनंद"), ("Drink enough water and make time for a hobby.", "যথেষ্ট জল খান, শখের জন্য সময় রাখুন।", "पर्याप्त पानी पिएँ और शौक़ के लिए समय निकालें।"), "#E8772E", "upper_lip"),
    ("root", ("Root chakra", "মূলাধার চক্র", "मूलाधार चक्र"), ("Below the lower lip and chin", "নিচের ঠোঁটের নিচে ও চিবুক", "निचले होंठ के नीचे और ठोड़ी"), ("safety and stability", "নিরাপত্তা ও স্থিরতা", "सुरक्षा और स्थिरता"), ("Walk on grass or earth and keep regular sleep.", "ঘাস বা মাটিতে হাঁটুন, নিয়মিত ঘুমান।", "घास या मिट्टी पर चलें और नियमित सोएँ।"), "#CF3F3F", "chin"),
]

# ---------------------------------------------------------------- remedies
REMEDIES: dict[str, tuple[Tri, Tri]] = {
    "skin": (("Daily face care", "রোজকার মুখের যত্ন", "रोज़ चेहरे की देखभाल"), ("Clean the face morning and night, drink enough water, eat fresh food and use sun protection. A clear face is read as clear luck.", "সকাল-রাতে মুখ পরিষ্কার করুন, যথেষ্ট জল ও টাটকা খাবার খান, রোদ থেকে ত্বক বাঁচান। পরিষ্কার মুখ মানে পরিষ্কার ভাগ্য।", "सुबह-रात चेहरा साफ़ करें, पर्याप्त पानी और ताज़ा भोजन लें, धूप से बचाव करें। साफ़ चेहरा साफ़ भाग्य माना जाता है।")),
    "exercise": (("Face exercise", "মুখের ব্যায়াম", "चेहरे का व्यायाम"), ("Five minutes of gentle massage and smiling exercise lifts the corners of the mouth and relaxes the lines.", "পাঁচ মিনিট হালকা মালিশ ও হাসির ব্যায়াম ঠোঁটের কোণ তোলে, রেখা শিথিল করে।", "पाँच मिनट हल्की मालिश और मुस्कान का अभ्यास होंठों के कोने उठाता है और रेखाएँ ढीली करता है।")),
    "forehead": (("Keep the forehead open", "কপাল খোলা রাখুন", "माथा खुला रखें"), ("Keep hair off the forehead and relax it often during the day; it supports career and clear thinking.", "কপালে চুল পড়তে দেবেন না, দিনে কয়েকবার কপাল শিথিল করুন; কর্ম ও চিন্তায় সহায়ক।", "माथे से बाल हटाकर रखें और दिन में कई बार उसे ढीला छोड़ें; करियर और सोच में सहायक।")),
    "brows": (("Shape the eyebrows", "ভ্রু পরিপাটি রাখুন", "भौंहें सँवारें"), ("Keep eyebrows neat and gently arched, without gaps; it softens temper and helps relationships.", "ভ্রু পরিপাটি, হালকা বাঁকা ও ফাঁকহীন রাখুন; রাগ নরম হয়, সম্পর্ক ভালো থাকে।", "भौंहें साफ़, हल्की घुमावदार और बिना अंतर के रखें; गुस्सा नरम पड़ता है और रिश्ते सुधरते हैं।")),
    "eyes": (("Care for the eyes", "চোখের যত্ন", "आँखों की देखभाल"), ("Sleep on time and rest your eyes from screens; bright eyes are read as a bright mind.", "সময়মতো ঘুমান, স্ক্রিন থেকে চোখকে বিশ্রাম দিন; উজ্জ্বল চোখ মানে উজ্জ্বল মন।", "समय पर सोएँ और स्क्रीन से आँखों को आराम दें; चमकीली आँखें उजले मन का संकेत हैं।")),
    "chin": (("Support the chin", "চিবুকের জোর বাড়ান", "ठोड़ी को सहारा"), ("Sit straight with the chin level and decide one small thing firmly each day.", "সোজা বসুন, চিবুক সমান রাখুন, রোজ একটি ছোট সিদ্ধান্ত দৃঢ়ভাবে নিন।", "सीधे बैठें, ठोड़ी समतल रखें और रोज़ एक छोटा फ़ैसला दृढ़ता से लें।")),
    "smile": (("Smile more", "বেশি হাসুন", "अधिक मुस्कुराएँ"), ("Lift the corners of the mouth while greeting people; it opens doors and draws support.", "মানুষকে সম্ভাষণের সময় ঠোঁটের কোণ তুলুন; পথ খোলে, সহায়তা আসে।", "लोगों से मिलते समय होंठों के कोने उठाएँ; रास्ते खुलते हैं और सहयोग मिलता है।")),
    "nose": (("Keep the nose area bright", "নাকের অংশ উজ্জ্বল রাখুন", "नाक का भाग उजला रखें"), ("Keep the nose clean and blemish-free, and write down expenses for a month; both support money.", "নাক পরিষ্কার ও দাগমুক্ত রাখুন, এক মাস খরচ লিখুন; দুটোই অর্থে সহায়ক।", "नाक साफ़ और बेदाग़ रखें, और एक महीने ख़र्च लिखें; दोनों धन में सहायक हैं।")),
}

# Added to the chin remedy for men only.
CHIN_REMEDY_MEN: Tri = (
    " A neat beard also strengthens this area.",
    " পরিপাটি দাড়িও এই অংশের জোর বাড়ায়।",
    " साफ़-सुथरी दाढ़ी भी इस भाग को बल देती है।",
)

# ---------------------------------------------------------------- elements together
ELEMENT_NAMES: dict[str, Tri] = {
    "wood": ("Long face (wood)", "লম্বাটে মুখ (কাঠ)", "लंबा चेहरा (काष्ठ)"),
    "fire": ("Broad-jawed face (fire)", "চওড়া চোয়ালের মুখ (অগ্নি)", "चौड़े जबड़े का चेहरा (अग्नि)"),
    "earth": ("Square face (earth)", "চৌকো মুখ (পৃথিবী)", "चौकोर चेहरा (पृथ्वी)"),
    "metal": ("Oval face (metal)", "ডিম্বাকার মুখ (ধাতু)", "अंडाकार चेहरा (धातु)"),
    "water": ("Round face (water)", "গোল মুখ (জল)", "गोल चेहरा (जल)"),
}
BUILDS = {"water": "wood", "wood": "fire", "fire": "earth", "earth": "metal", "metal": "water"}
BREAKS = {"water": "fire", "fire": "metal", "metal": "wood", "wood": "earth", "earth": "water"}

PAIR_GENERAL: dict[str, Tri] = {
    "builds": ("One element feeds the other: support comes naturally, and one of you gives a little more.", "একটি তত্ত্ব অন্যটিকে পুষ্ট করে: সহায়তা স্বাভাবিকভাবে আসে, একজন একটু বেশি দেন।", "एक तत्व दूसरे को पोषित करता है: सहयोग सहज है, एक थोड़ा अधिक देता है।"),
    "breaks": ("One element holds the other back: respect for differences is the key.", "একটি তত্ত্ব অন্যটিকে আটকায়: পার্থক্যকে সম্মান করাই চাবিকাঠি।", "एक तत्व दूसरे को रोकता है: अंतर का सम्मान ही कुंजी है।"),
    "same": ("The same element: you understand each other quickly, and share the same weak spot too.", "একই তত্ত্ব: একে অন্যকে দ্রুত বোঝেন, দুর্বলতাও একই।", "एक ही तत्व: एक-दूसरे को जल्दी समझते हैं, कमज़ोरी भी एक-सी।"),
}
# (woman's element, man's element) -> what the course says of that couple
PAIR_COURSE: dict[tuple[str, str], Tri] = {
    ("earth", "earth"): ("Strong mutual attraction and a stable home.", "পারস্পরিক টান প্রবল, সংসার স্থির।", "गहरा आपसी आकर्षण और स्थिर घर।"),
    ("water", "water"): ("You share duties well and move together.", "দায়িত্ব ভাগ করে নেন, একসঙ্গে চলেন।", "ज़िम्मेदारी बाँटते हैं और साथ चलते हैं।"),
    ("water", "metal"): ("Works well when she keeps her independence and both adapt.", "স্ত্রীর স্বাধীনতা বজায় থাকলে ও দুজনে মানিয়ে নিলে ভালো চলে।", "पत्नी की स्वतंत्रता बनी रहे और दोनों ढलें तो अच्छा चलता है।"),
    ("water", "earth"): ("Give him some space; the bond then stays calm.", "স্বামীকে একটু নিজের জায়গা দিন; সম্পর্ক শান্ত থাকবে।", "पति को थोड़ा अपना समय दें; रिश्ता शांत रहेगा।"),
    ("earth", "water"): ("Good coordination and trust.", "ভালো বোঝাপড়া ও বিশ্বাস।", "अच्छा तालमेल और भरोसा।"),
    ("earth", "metal"): ("A happy pair with attraction.", "আকর্ষণে ভরা সুখী জুটি।", "आकर्षण भरी सुखी जोड़ी।"),
    ("metal", "earth"): ("A happy pair with attraction.", "আকর্ষণে ভরা সুখী জুটি।", "आकर्षण भरी सुखी जोड़ी।"),
    ("metal", "wood"): ("Needs more patience; agree on roles early.", "বেশি ধৈর্য দরকার; শুরুতেই দায়িত্ব ঠিক করুন।", "अधिक धैर्य चाहिए; शुरू में ही भूमिकाएँ तय करें।"),
    ("water", "wood"): ("A good match; she nourishes his growth.", "ভালো জুটি; স্ত্রী স্বামীর উন্নতিতে শক্তি দেন।", "अच्छी जोड़ी; पत्नी पति की उन्नति को सींचती है।"),
}
