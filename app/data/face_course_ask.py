"""Course readings for traits a front photo cannot prove.

Hair, ears, eye colour, teeth, tongue, neck, dimples and the like. The person
picks what they see in the mirror; nothing here is ever guessed from the photo.

Source: the client's face-reading course (rules theirs, wording fresh).
`QUESTIONS`: (id, group, question{3}, [(option id, name{3}, reading{3})]).
"""

from __future__ import annotations

Tri = tuple[str, str, str]

GROUPS: dict[str, Tri] = {
    "hair": ("Hair", "চুল", "बाल"),
    "brows": ("Forehead and eyebrows", "কপাল ও ভ্রু", "माथा और भौंहें"),
    "eyes": ("Eyes", "চোখ", "आँखें"),
    "nose": ("Nose", "নাক", "नाक"),
    "ears": ("Ears", "কান", "कान"),
    "mouth": ("Lips, smile and teeth", "ঠোঁট, হাসি ও দাঁত", "होंठ, मुस्कान और दाँत"),
    "tongue": ("Tongue", "জিভ", "जीभ"),
    "cheeks": ("Cheeks and chin", "গাল ও চিবুক", "गाल और ठोड़ी"),
    "neck": ("Neck", "গলা", "गर्दन"),
    "type": ("Overall look", "সামগ্রিক চেহারা", "समग्र रूप"),
}

_DOCTOR: Tri = (
    " If it stays this way, please see a doctor.",
    " এমনই থাকলে ডাক্তার দেখান।",
    " ऐसा बना रहे तो डॉक्टर को दिखाएँ।",
)


def _dr(t: Tri) -> Tri:
    return (t[0] + _DOCTOR[0], t[1] + _DOCTOR[1], t[2] + _DOCTOR[2])


QUESTIONS: list[tuple[str, str, Tri, list[tuple[str, Tri, Tri]]]] = [
    # ================================================================ hair
    ("hair_density", "hair", ("How thick is your hair?", "আপনার চুল কত ঘন?", "आपके बाल कितने घने हैं?"), [
        ("thick", ("Thick", "ঘন", "घने"), ("Healthy and energetic, with a mind that overthinks and a stubborn streak.", "সুস্থ ও উদ্যমী, তবে বেশি ভাবেন, একটু জেদিও।", "स्वस्थ और ऊर्जावान, पर अधिक सोचते हैं और थोड़े ज़िद्दी।")),
        ("thin", ("Thin, scalp shows", "পাতলা, মাথার ত্বক দেখা যায়", "पतले, सिर की त्वचा दिखती है"), ("Sensitive and sweet-spoken. You decide fast, so pause before big choices.", "সংবেদনশীল ও মিষ্টভাষী। দ্রুত সিদ্ধান্ত নেন, তাই বড় সিদ্ধান্তে থামুন।", "संवेदनशील और मीठा बोलने वाले। जल्दी फ़ैसला लेते हैं, बड़े फ़ैसले से पहले रुकें।")),
        ("bald", ("Bald after thirty", "ত্রিশের পরে টাক", "तीस के बाद गंजापन"), ("Considered lucky: dreams take shape, with respect, comfort and property.", "সৌভাগ্যের লক্ষণ: স্বপ্ন পূরণ, সম্মান, আরাম ও সম্পত্তি।", "भाग्यशाली माना जाता है: सपने साकार, सम्मान, सुविधा और संपत्ति।")),
    ]),
    ("hair_type", "hair", ("What type of hair do you have?", "আপনার চুল কেমন ধরনের?", "आपके बाल किस प्रकार के हैं?"), [
        ("straight", ("Straight", "সোজা", "सीधे"), ("Kind, balanced, reserved, caring and imaginative; simple by nature.", "দয়ালু, ভারসাম্যপূর্ণ, সংযত, যত্নশীল ও কল্পনাপ্রবণ; সরল স্বভাব।", "दयालु, संतुलित, संयमी, ख़याल रखने वाले और कल्पनाशील; सरल स्वभाव।")),
        ("curly", ("Curly or wavy", "কোঁকড়া বা ঢেউখেলানো", "घुँघराले या लहरदार"), ("Energetic, social and ambitious.", "উদ্যমী, মিশুক ও উচ্চাকাঙ্ক্ষী।", "ऊर्जावान, मिलनसार और महत्वाकांक्षी।")),
    ]),
    ("hair_length", "hair", ("How long do you keep your hair?", "চুল কত বড় রাখেন?", "बाल कितने लंबे रखते हैं?"), [
        ("short", ("Short", "ছোট", "छोटे"), ("Energetic and focused on career.", "উদ্যমী, কর্মজীবনে মনোযোগী।", "ऊर्जावान और करियर पर केंद्रित।")),
        ("medium", ("Medium", "মাঝারি", "मध्यम"), ("Balanced between work and home.", "কাজ ও ঘরের মধ্যে ভারসাম্য।", "काम और घर में संतुलन।")),
        ("long", ("Long", "লম্বা", "लंबे"), ("Sensitive; you keep anger inside. Say it calmly instead.", "সংবেদনশীল; রাগ চেপে রাখেন। শান্তভাবে বলে ফেলুন।", "संवेदनशील; गुस्सा भीतर रखते हैं। शांति से कह दें।")),
    ]),
    ("hair_colour", "hair", ("What is your natural hair colour?", "আপনার চুলের আসল রং কী?", "आपके बालों का असली रंग क्या है?"), [
        ("black", ("Black", "কালো", "काला"), ("Determined, influential, with strong thinking and willpower.", "দৃঢ়, প্রভাবশালী, চিন্তা ও ইচ্ছাশক্তি প্রবল।", "दृढ़, प्रभावशाली, सोच और इच्छाशक्ति प्रबल।")),
        ("brown", ("Brown", "বাদামি", "भूरा"), ("Private, clever and independent with time; emotions can make you sad.", "চাপা, চতুর, সময়ের সঙ্গে স্বাবলম্বী; আবেগে মন খারাপ হয়।", "गुप्त स्वभाव, चतुर, समय के साथ आत्मनिर्भर; भावनाएँ उदास कर देती हैं।")),
        ("black_brown", ("Blackish brown", "কালচে বাদামি", "काला-भूरा"), ("Strong will like black hair, privacy and feeling like brown hair.", "কালো চুলের মতো দৃঢ় ইচ্ছা, বাদামির মতো চাপা ও আবেগী।", "काले बालों जैसी दृढ़ता, भूरे बालों जैसा संकोच और भावुकता।")),
        ("golden", ("Golden", "সোনালি", "सुनहरा"), ("Outspoken, with a good memory.", "স্পষ্টভাষী, স্মৃতি ভালো।", "मुखर, याददाश्त अच्छी।")),
        ("red", ("Reddish", "লালচে", "लाल"), ("Energetic and physically strong; keep your words gentle.", "উদ্যমী ও শক্তপোক্ত; কথা নরম রাখুন।", "ऊर्जावान और शारीरिक रूप से मज़बूत; बोली नरम रखें।")),
    ]),
    ("hairline", "hair", ("What shape is your hairline?", "কপালের চুলের রেখা কেমন?", "माथे की बालों की रेखा कैसी है?"), [
        ("round", ("Round", "গোল", "गोल"), ("Attractive, with a strong will.", "আকর্ষণীয়, ইচ্ছাশক্তি প্রবল।", "आकर्षक, इच्छाशक्ति प्रबल।")),
        ("straight", ("Straight", "সোজা", "सीधी"), ("Lucky, hard-working, a keen learner who keeps relationships well.", "ভাগ্যবান, পরিশ্রমী, শেখায় আগ্রহী, সম্পর্ক ধরে রাখেন।", "भाग्यशाली, मेहनती, सीखने के इच्छुक, रिश्ते निभाने वाले।")),
        ("m", ("M-shaped", "M আকৃতির", "M आकार की"), ("Artistic and imaginative, calm and forgiving; protective, though you can lose your temper.", "শিল্পীমন ও কল্পনাপ্রবণ, শান্ত ও ক্ষমাশীল; আগলে রাখেন, তবে কখনও রেগে যান।", "कलात्मक और कल्पनाशील, शांत और क्षमाशील; रक्षक स्वभाव, पर कभी गुस्सा आ जाता है।")),
        ("uneven", ("Uneven", "অসমান", "असमान"), ("Effort and impatience early on; patience smooths the road.", "শুরুতে পরিশ্রম ও অধৈর্য; ধৈর্যে পথ মসৃণ হয়।", "शुरू में संघर्ष और अधीरता; धैर्य राह आसान करता है।")),
        ("narrow", ("Very narrow", "খুব সরু", "बहुत सँकरी"), ("Socially active, with changing moods.", "সামাজিকভাবে সক্রিয়, মেজাজ বদলায়।", "सामाजिक रूप से सक्रिय, मन बदलता रहता है।")),
    ]),
    # ================================================================ forehead and brows
    ("forehead_shape", "brows", ("From the side, how is your forehead?", "পাশ থেকে আপনার কপাল কেমন?", "बगल से आपका माथा कैसा है?"), [
        ("rounded", ("Rounded, full", "গোল, ভরাট", "गोल, भरा हुआ"), ("Very intelligent, practical and far-sighted; a good planner and investor who loves animals, nature and giving. Make time to rest.", "খুব বুদ্ধিমান, বাস্তববাদী ও দূরদর্শী; পরিকল্পনা ও বিনিয়োগে ভালো, প্রাণী, প্রকৃতি ও দান ভালোবাসেন। বিশ্রামের সময় রাখুন।", "बहुत बुद्धिमान, व्यावहारिक और दूरदर्शी; योजना और निवेश में अच्छे, पशु, प्रकृति और दान प्रिय। आराम के लिए समय निकालें।")),
        ("sloped", ("Flat or sloping back", "চাপা বা পেছনে হেলানো", "चपटा या पीछे झुका"), ("Results take repeated effort and support comes late. Keep a hopeful mind and rely on your own skill.", "ফল পেতে বারবার চেষ্টা লাগে, সাহায্য দেরিতে আসে। আশা রাখুন, নিজের দক্ষতায় ভরসা করুন।", "फल के लिए बार-बार प्रयास, सहयोग देर से। आशा रखें और अपने कौशल पर भरोसा करें।")),
        ("straight", ("Straight", "সোজা", "सीधा"), ("Thinking and doing stay in step.", "ভাবনা ও কাজ একসঙ্গে চলে।", "सोच और काम साथ चलते हैं।")),
    ]),
    ("frown_lines", "brows", ("How many upright lines between your eyebrows?", "দুই ভ্রুর মাঝে কটি খাড়া রেখা?", "भौंहों के बीच कितनी खड़ी रेखाएँ हैं?"), [
        ("one", ("One", "একটি", "एक"), ("Ambitious, with few but chosen friends.", "উচ্চাকাঙ্ক্ষী, বন্ধু কম কিন্তু বাছাই করা।", "महत्वाकांक्षी, मित्र कम पर चुने हुए।")),
        ("two", ("Two", "দুটি", "दो"), ("Good memory, focus and skill.", "স্মৃতি, মনোযোগ ও দক্ষতা ভালো।", "अच्छी याददाश्त, एकाग्रता और कौशल।")),
        ("three", ("Three", "তিনটি", "तीन"), ("Spiritual and drawn to meditation.", "আধ্যাত্মিক, ধ্যানে টান।", "आध्यात्मिक, ध्यान की ओर झुकाव।")),
        ("none", ("None", "একটিও না", "कोई नहीं"), ("An easy, unworried brow.", "নিশ্চিন্ত, সহজ মন।", "सहज और निश्चिंत मन।")),
    ]),
    ("forehead_marks", "brows", ("Do you see a special mark in your forehead lines?", "কপালের রেখায় বিশেষ চিহ্ন আছে কি?", "माथे की रेखाओं में कोई विशेष चिह्न है?"), [
        ("up_from_top", ("A line rising from the top line", "ওপরের রেখা থেকে ওঠা রেখা", "ऊपरी रेखा से ऊपर उठती रेखा"), ("Struggle first, then steadiness through hard work.", "আগে সংগ্রাম, পরে পরিশ্রমে স্থিরতা।", "पहले संघर्ष, फिर मेहनत से स्थिरता।")),
        ("triangle", ("A triangle on the top line", "ওপরের রেখায় ত্রিভুজ", "ऊपरी रेखा पर त्रिकोण"), ("A change in belief, or marriage across communities, is possible.", "বিশ্বাসে বদল বা ভিন্ন সমাজে বিবাহ সম্ভব।", "आस्था में बदलाव या दूसरे समाज में विवाह संभव।")),
        ("trident", ("A trident", "ত্রিশূল", "त्रिशूल"), ("A very auspicious mark of wisdom and honour.", "প্রজ্ঞা ও সম্মানের খুব শুভ চিহ্ন।", "ज्ञान और सम्मान का बहुत शुभ चिह्न।")),
        ("mars_to_sun", ("A branch down towards the right eyebrow", "ডান ভ্রুর দিকে নামা শাখা", "दाईं भौंह की ओर उतरती शाखा"), ("Promotion and recognition at work.", "কাজে পদোন্নতি ও স্বীকৃতি।", "काम में पदोन्नति और पहचान।")),
        ("mars_cuts_sun", ("A line cutting across above the right eyebrow", "ডান ভ্রুর ওপরে আড়াআড়ি কাটা রেখা", "दाईं भौंह के ऊपर काटती रेखा"), ("Money needs caution; avoid risky lending.", "অর্থে সাবধানতা দরকার; ঝুঁকির ধার এড়ান।", "धन में सावधानी; जोखिम भरा उधार न दें।")),
        ("jupiter_split", ("A forked second line", "দ্বিতীয় রেখা দুভাগ", "दूसरी रेखा दो भागों में"), ("Income moves up and down; build a reserve.", "আয় ওঠানামা করে; সঞ্চয় গড়ুন।", "आय ऊपर-नीचे; बचत बनाएँ।")),
        ("bow", ("One bow-shaped line", "ধনুকের মতো একটি রেখা", "धनुष जैसी एक रेखा"), ("Much travel.", "অনেক ভ্রমণ।", "बहुत यात्राएँ।")),
        ("lower_branches", ("Many small branches on the lower lines", "নিচের রেখায় অনেক ছোট শাখা", "निचली रेखाओं पर कई छोटी शाखाएँ"), ("Watch spending on comfort and moods.", "আরাম ও মেজাজের খরচে নজর দিন।", "सुविधा और मन के ख़र्च पर नज़र रखें।")),
    ]),
    ("brow_shape", "brows", ("What do your eyebrows look like up close?", "কাছ থেকে ভ্রু কেমন?", "पास से भौंहें कैसी हैं?"), [
        ("pointed", ("Sharp point in the middle", "মাঝখানে সূচালো", "बीच में नुकीली"), ("You know what to say, to whom and when. Ambitious and in control; be softer at home.", "কাকে, কখন, কী বলতে হয় জানেন। উচ্চাকাঙ্ক্ষী ও সংযত; ঘরে কোমল হোন।", "किससे, कब, क्या कहना है जानते हैं। महत्वाकांक्षी और नियंत्रित; घर में नरम रहें।")),
        ("tangled", ("Hair tangled", "চুল জট পাকানো", "बाल उलझे"), ("You argue a point to the end; let small ones go.", "শেষ পর্যন্ত তর্ক করেন; ছোট বিষয় ছেড়ে দিন।", "बहस अंत तक करते हैं; छोटी बातें छोड़ दें।")),
        ("scattered", ("Hair scattered", "চুল ছড়ানো", "बाल बिखरे"), ("Creative and free-spirited.", "সৃজনশীল ও মুক্তমনা।", "रचनात्मक और आज़ाद ख़याल।")),
        ("cut", ("A cut or gap", "কাটা বা ফাঁক", "कटी या बीच में अंतर"), ("Plans may break midway; restart calmly and guard ties with siblings.", "পরিকল্পনা মাঝপথে থামতে পারে; শান্তভাবে আবার শুরু করুন, ভাইবোনের সম্পর্ক আগলে রাখুন।", "योजनाएँ बीच में रुक सकती हैं; शांति से फिर शुरू करें, भाई-बहनों से रिश्ता सँभालें।")),
        ("even", ("Neat and even", "পরিপাটি ও সমান", "साफ़ और एकसार"), ("An orderly mind; work follows plan.", "গোছানো মন; কাজ পরিকল্পনা মেনে চলে।", "सुलझा हुआ मन; काम योजना से चलता है।")),
    ]),
    # ================================================================ eyes
    ("eye_form", "eyes", ("What form are your eyes?", "আপনার চোখের গড়ন কেমন?", "आपकी आँखों की बनावट कैसी है?"), [
        ("round", ("Round", "গোল", "गोल"), ("Open, curious and expressive; people find you friendly.", "খোলামেলা, কৌতূহলী ও প্রকাশময়; মানুষ আপনাকে বন্ধুসুলভ মনে করে।", "खुले, जिज्ञासु और भावपूर्ण; लोग आपको मिलनसार पाते हैं।")),
        ("deep", ("Deep-set", "গভীর", "गहरी"), ("Observant and insightful; hard to deceive and hard to read.", "পর্যবেক্ষক ও অন্তর্দর্শী; ঠকানো কঠিন, বোঝাও কঠিন।", "पारखी और गहरी समझ वाले; ठगना कठिन, समझना भी कठिन।")),
        ("bulging", ("Prominent", "বেরিয়ে থাকা", "उभरी हुई"), ("Talkative, energetic and passionate; think a moment before speaking.", "আলাপী, উদ্যমী ও আবেগী; বলার আগে একটু ভাবুন।", "बातूनी, ऊर्जावान और जोशीले; बोलने से पहले सोचें।")),
        ("almond", ("Almond, even", "বাদামি গড়ন, মানানসই", "बादाम जैसी, संतुलित"), ("Practical, with feeling and reason in balance.", "বাস্তববাদী, আবেগ ও যুক্তির ভারসাম্য।", "व्यावहारिक, भावना और तर्क में संतुलन।")),
    ]),
    ("eye_colour", "eyes", ("What colour are your eyes?", "আপনার চোখের মণির রং কী?", "आपकी आँखों का रंग क्या है?"), [
        ("black", ("Black", "কালো", "काली"), ("Energetic and determined; you enjoy challenges, never give up, and are helpful and trustworthy.", "উদ্যমী ও দৃঢ়; চ্যালেঞ্জ ভালোবাসেন, হাল ছাড়েন না, সাহায্যকারী ও বিশ্বস্ত।", "ऊर्जावान और दृढ़; चुनौती पसंद, हार नहीं मानते, मददगार और विश्वसनीय।")),
        ("brown", ("Brown", "বাদামি", "भूरी"), ("Reliable, practical, warm and responsible.", "নির্ভরযোগ্য, বাস্তববাদী, উষ্ণ ও দায়িত্বশীল।", "भरोसेमंद, व्यावहारिक, स्नेही और ज़िम्मेदार।")),
        ("hazel", ("Hazel", "হালকা বাদামি-সবুজ", "हल्की भूरी-हरी"), ("You give full effort and adapt easily.", "পুরো চেষ্টা দেন, সহজে মানিয়ে নেন।", "पूरी मेहनत करते हैं और आसानी से ढल जाते हैं।")),
        ("grey", ("Grey", "ধূসর", "धूसर"), ("Reserved but a good leader; intelligent, hard to please, avoids confrontation.", "সংযত অথচ ভালো নেতা; বুদ্ধিমান, সহজে খুশি হন না, সংঘাত এড়ান।", "संयमी पर अच्छे नेता; बुद्धिमान, जल्दी संतुष्ट नहीं होते, टकराव से बचते हैं।")),
        ("green", ("Green", "সবুজ", "हरी"), ("Rare: creative, happy, truthful and good at lasting commitment.", "বিরল: সৃজনশীল, হাসিখুশি, সত্যবাদী, দীর্ঘ সম্পর্কে দৃঢ়।", "दुर्लभ: रचनात्मक, ख़ुश, सच्चे और लंबे रिश्ते निभाने वाले।")),
        ("blue", ("Blue", "নীল", "नीली"), ("Confident, patient, reliable and family-loving.", "আত্মবিশ্বাসী, ধৈর্যশীল, নির্ভরযোগ্য ও পরিবারপ্রিয়।", "आत्मविश्वासी, धैर्यवान, भरोसेमंद और परिवार-प्रेमी।")),
    ]),
    ("eye_white", "eyes", ("What colour is the white of your eyes?", "চোখের সাদা অংশ কেমন?", "आँखों का सफ़ेद भाग कैसा है?"), [
        ("white", ("Clear white", "পরিষ্কার সাদা", "साफ़ सफ़ेद"), ("A balanced nature and a clean heart.", "ভারসাম্যপূর্ণ স্বভাব, নির্মল মন।", "संतुलित स्वभाव और साफ़ मन।")),
        ("bright", ("Extra white", "অতিরিক্ত সাদা", "बहुत अधिक सफ़ेद"), ("Drawn to hidden and mystical subjects; keep to a wholesome path.", "গূঢ় ও রহস্যময় বিষয়ে টান; সৎ পথে থাকুন।", "गूढ़ और रहस्यमय विषयों में रुचि; सही मार्ग पर रहें।")),
        ("red", ("Pink or reddish", "গোলাপি বা লালচে", "गुलाबी या लाल"), _dr(("Tiredness or strong feelings; rest and sleep are needed.", "ক্লান্তি বা প্রবল আবেগ; বিশ্রাম ও ঘুম দরকার।", "थकान या तीव्र भावनाएँ; आराम और नींद चाहिए।"))),
        ("yellow", ("Yellowish", "হলদেটে", "पीला"), _dr(("The body is asking for care.", "শরীর যত্ন চাইছে।", "शरीर देखभाल चाहता है।"))),
        ("pale", ("Pale or dull", "ফ্যাকাশে", "फीका"), _dr(("Low energy and low spirits; eat well and rest.", "শক্তি ও মন কম; ভালো খান, বিশ্রাম নিন।", "ऊर्जा और मन कम; अच्छा खाएँ, आराम करें।"))),
        ("dark", ("Bluish or dark", "নীলচে বা কালচে", "नीला या गहरा"), _dr(("Circulation and rest need attention.", "রক্ত চলাচল ও বিশ্রামে নজর দরকার।", "रक्त-संचार और आराम पर ध्यान दें।"))),
    ]),
    ("eye_lines", "eyes", ("Lines at the outer corner of the eyes?", "চোখের বাইরের কোণে রেখা আছে?", "आँखों के बाहरी कोने पर रेखाएँ हैं?"), [
        ("straight", ("Yes, spreading out", "হ্যাঁ, ছড়ানো", "हाँ, फैली हुई"), ("Rich life experience; people learn from you.", "জীবনের অভিজ্ঞতা প্রচুর; মানুষ আপনার কাছে শেখে।", "जीवन का भरपूर अनुभव; लोग आपसे सीखते हैं।")),
        ("curved", ("Yes, curved", "হ্যাঁ, বাঁকানো", "हाँ, मुड़ी हुई"), ("You look after your own interest first; share a little more.", "আগে নিজের স্বার্থ দেখেন; একটু বেশি ভাগ করে নিন।", "पहले अपना हित देखते हैं; थोड़ा और बाँटें।")),
    ]),
    # ================================================================ nose
    ("nose_shape", "nose", ("Which nose looks most like yours?", "কোন নাকটি আপনার মতো?", "कौन-सी नाक आपकी जैसी है?"), [
        ("greek", ("Perfectly straight, narrow nostrils", "একদম সোজা, সরু নাসারন্ধ্র", "एकदम सीधी, सँकरे नथुने"), ("Skilled, logical and dependable.", "দক্ষ, যুক্তিবাদী ও নির্ভরযোগ্য।", "कुशल, तार्किक और भरोसेमंद।")),
        ("roman", ("High, noticeable bridge", "উঁচু, স্পষ্ট নাকের সেতু", "ऊँचा, स्पष्ट पुल"), ("Strong-willed and ambitious; you influence people and organise well.", "দৃঢ়চেতা ও উচ্চাকাঙ্ক্ষী; মানুষকে প্রভাবিত করেন, ভালো গোছান।", "दृढ़ और महत्वाकांक्षी; लोगों पर असर डालते हैं, अच्छा प्रबंधन करते हैं।")),
        ("hawk", ("Curved like a beak", "ঠোঁটের মতো বাঁকা", "चोंच जैसी मुड़ी"), ("Independent and ambitious; you make your own path.", "স্বাধীন ও উচ্চাকাঙ্ক্ষী; নিজের পথ নিজে গড়েন।", "स्वतंत्र और महत्वाकांक्षी; अपनी राह ख़ुद बनाते हैं।")),
        ("nubian", ("Long with a wide base", "লম্বা, নিচে চওড়া", "लंबी, नीचे चौड़ी"), ("Expressive, curious, open-minded and charismatic.", "প্রকাশময়, কৌতূহলী, খোলামনের ও আকর্ষণীয়।", "अभिव्यक्त, जिज्ञासु, खुले विचारों वाले और आकर्षक।")),
        ("bony", ("Bony", "হাড়সর্বস্ব", "हड्डीदार"), ("A perfectionist who likes control and time alone; you sense people's energy. Learn to let go.", "নিখুঁতপ্রিয়, নিয়ন্ত্রণ ও একাকিত্ব পছন্দ; মানুষের ভাব ধরতে পারেন। ছেড়ে দিতে শিখুন।", "पूर्णतावादी, नियंत्रण और अकेलापन पसंद; लोगों का भाव भाँप लेते हैं। छोड़ना सीखें।")),
        ("button", ("Small and rounded", "ছোট ও গোলগাল", "छोटी और गोल"), ("Cheerful, playful and optimistic.", "হাসিখুশি, প্রাণোচ্ছল ও আশাবাদী।", "ख़ुशमिज़ाज, चंचल और आशावादी।")),
        ("snub", ("Short and turned up", "ছোট, ডগা ওপরে তোলা", "छोटी, ऊपर उठी"), ("Charming, youthful and full of humour.", "মিষ্টি, তারুণ্যময় ও রসিক।", "आकर्षक, युवा मन और हास्यप्रिय।")),
        ("bulbous", ("Round, full tip", "গোল, ভরাট ডগা", "गोल, भरी नोक"), ("You enjoy comfort and the pleasures of life; money comes with warmth.", "আরাম ও জীবনের আনন্দ উপভোগ করেন; আন্তরিকতায় অর্থ আসে।", "सुख और जीवन का आनंद लेते हैं; अपनेपन से धन आता है।")),
        ("pointed", ("Sharp and pointed", "সরু ও সূচালো", "तीखी और नुकीली"), ("Self-respect first; curious, quickly bored and caring in love. Good recognition at work, but save more.", "আত্মসম্মান আগে; কৌতূহলী, দ্রুত একঘেয়ে লাগে, প্রেমে যত্নশীল। কাজে স্বীকৃতি, তবে সঞ্চয় বাড়ান।", "आत्मसम्मान पहले; जिज्ञासु, जल्दी ऊबते हैं, प्रेम में ख़याल रखते हैं। काम में पहचान, पर बचत बढ़ाएँ।")),
        ("cleft", ("A groove at the tip", "ডগায় খাঁজ", "नोक पर खाँच"), ("Open-hearted.", "খোলা মনের।", "खुले दिल के।")),
        ("diamond", ("Widest in the middle", "মাঝখানে চওড়া", "बीच में चौड़ी"), ("An explorer: curious and always looking for something new.", "অনুসন্ধানী: কৌতূহলী, সবসময় নতুন কিছু খোঁজেন।", "खोजी: जिज्ञासु और हमेशा नया ढूँढने वाले।")),
        ("flat", ("Flat", "চাপা", "चपटी"), ("Simple and unpretentious.", "সরল ও নিরহংকার।", "सरल और दिखावे से दूर।")),
        ("crooked", ("Crooked", "বাঁকা", "टेढ़ी"), ("Unexpected changes that make you wiser.", "অপ্রত্যাশিত বদল আসে, যা আপনাকে পরিণত করে।", "अचानक बदलाव, जो आपको समझदार बनाते हैं।")),
        ("normal", ("Medium, in proportion", "মাঝারি, মানানসই", "मध्यम, संतुलित"), ("Good fortune and a good name.", "সৌভাগ্য ও সুনাম।", "सौभाग्य और अच्छा नाम।")),
    ]),
    ("nose_mark", "nose", ("Anything special on the bridge of your nose?", "নাকের মাঝখানে বিশেষ কিছু?", "नाक के बीच कुछ विशेष?"), [
        ("line", ("A faint line across", "আড়াআড়ি হালকা রেখা", "आड़ी हल्की रेखा"), ("A big change in mid-life, good or difficult: a fresh start.", "মাঝবয়সে বড় বদল, ভালো বা কঠিন: নতুন শুরু।", "जीवन के मध्य में बड़ा बदलाव, अच्छा या कठिन: नई शुरुआत।")),
        ("bulge", ("A raised middle", "মাঝখানে উঁচু", "बीच में उभार"), ("A commanding leader.", "কর্তৃত্বপূর্ণ নেতা।", "प्रभावी नेता।")),
        ("dip", ("A sunken middle", "মাঝখানে নিচু", "बीच में दबी"), ("You give way easily; speak up for yourself.", "সহজে ছাড় দেন; নিজের কথা বলুন।", "जल्दी मान जाते हैं; अपनी बात रखें।")),
        ("shine", ("A shining middle", "মাঝখানে উজ্জ্বল", "बीच में चमक"), ("A warm, generous host.", "আন্তরিক, উদার আতিথ্য।", "स्नेही और उदार मेज़बान।")),
    ]),
    ("philtrum", "nose", ("How deep is the groove between nose and lip?", "নাক ও ঠোঁটের মাঝের খাঁজ কেমন?", "नाक और होंठ के बीच की नाली कैसी है?"), [
        ("deep", ("Deep, broad and straight", "গভীর, চওড়া ও সোজা", "गहरी, चौड़ी और सीधी"), ("Honest, kind, patient and hard-working; career blooms in middle age.", "সৎ, দয়ালু, ধৈর্যশীল ও পরিশ্রমী; মাঝবয়সে কর্মজীবন ফুলে ওঠে।", "ईमानदार, दयालु, धैर्यवान और मेहनती; मध्य आयु में करियर खिलता है।")),
        ("smooth", ("Shallow or smooth", "অগভীর বা মসৃণ", "उथली या चिकनी"), ("Easy-going and youthful; you do not hold on to stress.", "সহজ-সরল, তারুণ্যময়; দুশ্চিন্তা ধরে রাখেন না।", "सहज और युवा मन; तनाव पकड़कर नहीं रखते।")),
    ]),
    # ================================================================ ears
    ("ear_set", "ears", ("Where do your ears sit?", "কান কোথায় বসানো?", "कान कहाँ बैठे हैं?"), [
        ("high", ("Top above the eyebrows", "ওপরের দিক ভ্রুর চেয়ে উঁচু", "ऊपरी सिरा भौंहों से ऊँचा"), ("Learned, or drawn to higher study.", "সুশিক্ষিত, বা উচ্চশিক্ষায় টান।", "सुशिक्षित, या उच्च शिक्षा की ओर झुकाव।")),
        ("normal", ("Between eyebrows and nose tip", "ভ্রু ও নাকের ডগার মাঝে", "भौंह और नाक की नोक के बीच"), ("Balanced and practical.", "ভারসাম্যপূর্ণ ও বাস্তববাদী।", "संतुलित और व्यावहारिक।")),
        ("low", ("Below the eyes", "চোখের নিচে", "आँखों से नीचे"), ("Helpful and trustworthy.", "সাহায্যকারী ও বিশ্বস্ত।", "मददगार और विश्वसनीय।")),
    ]),
    ("ear_size", "ears", ("How big are your ears?", "কান কত বড়?", "कान कितने बड़े हैं?"), [
        ("big", ("Big", "বড়", "बड़े"), ("A good listener who also expresses well.", "ভালো শ্রোতা, প্রকাশেও দক্ষ।", "अच्छे श्रोता और अच्छी अभिव्यक्ति।")),
        ("medium", ("Medium", "মাঝারি", "मध्यम"), ("Balance between listening and speaking.", "শোনা ও বলার ভারসাম্য।", "सुनने और बोलने में संतुलन।")),
        ("small", ("Small", "ছোট", "छोटे"), ("Polite, loving and a little shy.", "ভদ্র, স্নেহশীল, একটু লাজুক।", "विनम्र, स्नेही और थोड़े शर्मीले।")),
    ]),
    ("ear_angle", "ears", ("Do your ears stand out?", "কান কি বেরিয়ে থাকে?", "क्या कान बाहर निकले हैं?"), [
        ("close", ("Close to the head", "মাথার সঙ্গে লাগানো", "सिर से सटे"), ("Principled and disciplined; loosen up now and then.", "নীতিবান ও নিয়মনিষ্ঠ; মাঝে মাঝে শিথিল হোন।", "सिद्धांतवादी और अनुशासित; कभी-कभी ढील दें।")),
        ("outward", ("Stand outward", "বাইরের দিকে", "बाहर की ओर"), ("Free, original; public life or entertainment suits you.", "স্বাধীন ও আলাদা; জনজীবন বা বিনোদনের কাজ মানায়।", "आज़ाद और अनोखे; सार्वजनिक जीवन या मनोरंजन उपयुक्त।")),
    ]),
    ("ear_shape", "ears", ("What shape and thickness?", "কানের গড়ন কেমন?", "कान का आकार कैसा है?"), [
        ("round", ("Round", "গোল", "गोल"), ("Trustworthy and warm.", "বিশ্বস্ত ও আন্তরিক।", "विश्वसनीय और स्नेही।")),
        ("square", ("Squarish", "চৌকো", "चौकोर"), ("Clever and able to do many things at once.", "চতুর, একসঙ্গে অনেক কাজ পারেন।", "चतुर, एक साथ कई काम कर लेते हैं।")),
        ("pointed", ("Pointed", "সূচালো", "नुकीले"), ("Creative, with a quick temper.", "সৃজনশীল, রাগ দ্রুত।", "रचनात्मक, गुस्सा जल्दी।")),
        ("thick", ("Thick, fleshy", "মোটা, মাংসল", "मोटे, मांसल"), ("Determined, with good stamina.", "দৃঢ়, শক্তি ভালো।", "दृढ़, अच्छा दमखम।")),
        ("thin", ("Thin", "পাতলা", "पतले"), ("Stamina needs care; eat and rest on time.", "শক্তির যত্ন দরকার; সময়মতো খাওয়া ও বিশ্রাম।", "दमखम का ध्यान रखें; समय पर भोजन और आराम।")),
    ]),
    ("ear_lobe", "ears", ("How are your earlobes?", "কানের লতি কেমন?", "कान की लौ कैसी है?"), [
        ("big", ("Big and full", "বড় ও ভরাট", "बड़ी और भरी"), ("Compassionate and wise.", "দয়ালু ও প্রাজ্ঞ।", "दयालु और समझदार।")),
        ("small", ("Small", "ছোট", "छोटी"), ("Self-reliant.", "আত্মনির্ভর।", "आत्मनिर्भर।")),
        ("attached", ("Joined to the face", "মুখের সঙ্গে জোড়া", "चेहरे से जुड़ी"), ("Resilient and logical.", "সহনশীল ও যুক্তিবাদী।", "मज़बूत और तार्किक।")),
        ("free", ("Hanging free", "ঝুলন্ত", "लटकती हुई"), ("Open with feelings and ideas.", "মনের কথা ও ভাবনায় খোলামেলা।", "भावनाओं और विचारों में खुले।")),
    ]),
    # ================================================================ mouth
    ("lip_type", "mouth", ("What are your lips like?", "ঠোঁট কেমন?", "होंठ कैसे हैं?"), [
        ("rounded", ("Rounded", "গোলালো", "गोल"), ("Kind-hearted.", "দয়ালু মন।", "दयालु मन।")),
        ("sharp_m", ("Sharp M on top", "ওপরে স্পষ্ট M", "ऊपर स्पष्ट M"), ("Creative, with a good memory.", "সৃজনশীল, স্মৃতি ভালো।", "रचनात्मक, याददाश्त अच्छी।")),
        ("broad", ("Broad, full", "চওড়া, ভরাট", "चौड़े, भरे"), ("Emotional and generous.", "আবেগী ও উদার।", "भावुक और उदार।")),
        ("small", ("Small", "ছোট", "छोटे"), ("Quiet but determined.", "চুপচাপ, কিন্তু দৃঢ়।", "शांत पर दृढ़।")),
        ("thin", ("Thin", "পাতলা", "पतले"), ("Self-reliant; enjoys being alone.", "আত্মনির্ভর; একা থাকতে ভালোবাসেন।", "आत्मनिर्भर; अकेले रहना पसंद।")),
        ("shapeless", ("No clear outline", "স্পষ্ট রেখা নেই", "स्पष्ट रेखा नहीं"), ("Feelings stay unsaid; practise putting them into words.", "মনের কথা বলা হয় না; কথায় প্রকাশের অভ্যাস করুন।", "भावनाएँ अनकही रहती हैं; कहने का अभ्यास करें।")),
    ]),
    ("mouth_rest", "mouth", ("At rest, how is your mouth?", "স্বাভাবিক অবস্থায় মুখ কেমন থাকে?", "आराम में मुँह कैसा रहता है?"), [
        ("closed", ("Closed", "বন্ধ", "बंद"), ("Cheerful and composed.", "প্রফুল্ল ও সংযত।", "प्रसन्न और संयत।")),
        ("open", ("Slightly open", "একটু খোলা", "थोड़ा खुला"), ("Energy runs low; rest and breathing exercise help.", "শক্তি কম থাকে; বিশ্রাম ও শ্বাসের ব্যায়াম কাজে দেয়।", "ऊर्जा कम रहती है; आराम और श्वास अभ्यास लाभ देंगे।")),
        ("crooked", ("Crooked", "বাঁকা", "टेढ़ा"), ("Old hurts stay long; forgiving sets you free.", "পুরোনো কষ্ট মনে থাকে; ক্ষমা আপনাকে মুক্ত করে।", "पुरानी चोटें मन में रहती हैं; क्षमा मुक्त करती है।")),
    ]),
    ("smile", "mouth", ("What is your smile like?", "আপনার হাসি কেমন?", "आपकी मुस्कान कैसी है?"), [
        ("natural", ("Natural, eyes smile too", "স্বাভাবিক, চোখও হাসে", "स्वाभाविक, आँखें भी मुस्कुराती हैं"), ("Happy, expressive and at ease; you make others comfortable.", "সুখী, প্রকাশময় ও স্বচ্ছন্দ; অন্যদেরও স্বস্তি দেন।", "ख़ुश, अभिव्यक्त और सहज; दूसरों को भी सहज कर देते हैं।")),
        ("gummy", ("Gums show", "মাড়ি দেখা যায়", "मसूड़े दिखते हैं"), ("Comfort and money matter to you. With the right guidance you can reach great heights.", "আরাম ও অর্থ আপনার কাছে জরুরি। সঠিক দিশা পেলে অনেক উঁচুতে পৌঁছাতে পারেন।", "सुविधा और धन आपके लिए ज़रूरी हैं। सही मार्गदर्शन मिले तो बहुत ऊँचाई पा सकते हैं।")),
        ("tight", ("Upper lip stretched tight", "ওপরের ঠোঁট টানটান", "ऊपरी होंठ खिंचा हुआ"), ("You hide some worry behind the smile; share it with someone you trust.", "হাসির আড়ালে কিছু চিন্তা লুকান; বিশ্বস্ত কাউকে বলুন।", "मुस्कान के पीछे कुछ चिंता छिपाते हैं; किसी भरोसेमंद से बाँटें।")),
        ("polite", ("Polite, only the mouth", "সৌজন্যের, শুধু ঠোঁটে", "औपचारिक, केवल होंठों से"), ("Courteous, while true feelings stay hidden.", "ভদ্র, তবে আসল মনোভাব আড়ালে থাকে।", "शिष्ट, पर सच्चे भाव छिपे रहते हैं।")),
        ("crooked", ("One side higher", "একদিক উঁচু", "एक ओर ऊँची"), ("You like to make a good impression; be glad of others' success and yours comes easier.", "ভালো ছাপ ফেলতে চান; অন্যের সাফল্যে খুশি হলে নিজেরটাও সহজে আসে।", "अच्छा प्रभाव छोड़ना चाहते हैं; दूसरों की सफलता में ख़ुश हों तो अपनी भी आसान होती है।")),
    ]),
    ("teeth", "mouth", ("What are your teeth like?", "দাঁত কেমন?", "दाँत कैसे हैं?"), [
        ("even", ("Even, without gaps", "সমান, ফাঁক নেই", "एकसार, बिना अंतर"), ("Caring, balanced and practical; life runs well.", "যত্নশীল, ভারসাম্যপূর্ণ ও বাস্তববাদী; জীবন সুন্দর চলে।", "ख़याल रखने वाले, संतुलित और व्यावहारिक; जीवन अच्छा चलता है।")),
        ("uneven", ("Uneven", "অসমান", "असमान"), ("Ups and downs; fix one goal and stay with it.", "ওঠানামা আসে; একটি লক্ষ্য ঠিক করে লেগে থাকুন।", "उतार-चढ़ाव; एक लक्ष्य तय करके टिके रहें।")),
        ("outward", ("Upper teeth outward", "ওপরের দাঁত বাইরের দিকে", "ऊपर के दाँत बाहर"), ("Strong and assertive, wanting to be heard; look for the good in people too.", "দৃঢ়, নিজের কথা শোনাতে চান; মানুষের ভালোটাও দেখুন।", "मज़बूत और मुखर, अपनी बात सुनाना चाहते हैं; लोगों की अच्छाई भी देखें।")),
        ("inward", ("Upper teeth inward", "ওপরের দাঁত ভেতরের দিকে", "ऊपर के दाँत अंदर"), ("You hold back your power; speak up and use it.", "নিজের শক্তি চেপে রাখেন; মুখ খুলুন, কাজে লাগান।", "अपनी शक्ति दबाकर रखते हैं; बोलें और उसका उपयोग करें।")),
        ("lower_inward", ("Lower teeth inward", "নিচের দাঁত ভেতরের দিকে", "नीचे के दाँत अंदर"), ("Ambitious and talented but shy; show your work to others.", "উচ্চাকাঙ্ক্ষী ও প্রতিভাবান, তবে লাজুক; নিজের কাজ অন্যদের দেখান।", "महत्वाकांक्षी और प्रतिभाशाली पर शर्मीले; अपना काम दूसरों को दिखाएँ।")),
        ("big_front", ("Two big front teeth", "সামনের দুই দাঁত বড়", "आगे के दो दाँत बड़े"), ("You like to lead; listen to others too.", "নেতৃত্ব ভালোবাসেন; অন্যের কথাও শুনুন।", "नेतृत्व पसंद; दूसरों की भी सुनें।")),
        ("rabbit", ("Rabbit-like front teeth", "খরগোশের মতো সামনের দাঁত", "ख़रगोश जैसे आगे के दाँत"), ("Reserved with strangers.", "অচেনা মানুষের কাছে সংযত।", "अजनबियों से संकोची।")),
        ("lion", ("Strong, pointed canines", "মজবুত, সূচালো দাঁত", "मज़बूत, नुकीले दाँत"), ("Daring, determined and responsible; tasks get finished.", "সাহসী, দৃঢ় ও দায়িত্বশীল; কাজ শেষ করেন।", "साहसी, दृढ़ और ज़िम्मेदार; काम पूरा करते हैं।")),
        ("small_front", ("Small front teeth", "সামনের দাঁত ছোট", "आगे के दाँत छोटे"), ("Happier supporting than leading.", "নেতৃত্বের চেয়ে সহায়তায় খুশি।", "नेतृत्व से अधिक सहयोग में ख़ुश।")),
        ("gap", ("A gap in the front", "সামনে ফাঁক", "आगे अंतर"), ("Daring, straightforward and outspoken, with wealth; count the risk first.", "সাহসী, সোজাসাপটা ও স্পষ্টভাষী, সম্পদও আসে; আগে ঝুঁকি হিসাব করুন।", "साहसी, सीधे और मुखर, धन भी; पहले जोखिम का हिसाब लगाएँ।")),
    ]),
    ("teeth_count", "mouth", ("How many teeth do you have?", "মোট কটি দাঁত?", "कुल कितने दाँत हैं?"), [
        ("n34", ("34", "৩৪", "34"), ("A great influencer.", "মানুষকে গভীরভাবে প্রভাবিত করেন।", "लोगों पर गहरा प्रभाव डालते हैं।")),
        ("n32", ("32", "৩২", "32"), ("Intelligent, spiritual, intuitive and balanced.", "বুদ্ধিমান, আধ্যাত্মিক, অন্তর্দৃষ্টিসম্পন্ন ও ভারসাম্যপূর্ণ।", "बुद्धिमान, आध्यात्मिक, सहज ज्ञानी और संतुलित।")),
        ("n30", ("30", "৩০", "30"), ("An average, steady result.", "মাঝারি, স্থির ফল।", "मध्यम, स्थिर फल।")),
        ("n28", ("28", "২৮", "28"), ("More effort is asked of you; keep at it.", "বেশি পরিশ্রম লাগে; লেগে থাকুন।", "अधिक मेहनत लगती है; लगे रहें।")),
        ("odd", ("An odd number", "বিজোড় সংখ্যা", "विषम संख्या"), ("Struggle at times; keeping your word brings support.", "মাঝে মাঝে সংগ্রাম; কথা রাখলে সহায়তা আসে।", "कभी-कभी संघर्ष; वचन निभाने से सहयोग मिलता है।")),
    ]),
    # ================================================================ tongue
    ("tongue_shape", "tongue", ("What shape is your tongue?", "জিভের গড়ন কেমন?", "जीभ का आकार कैसा है?"), [
        ("broad", ("Broad and soft", "চওড়া ও নরম", "चौड़ी और मुलायम"), ("Good health and an open nature.", "সুস্বাস্থ্য ও খোলা মন।", "अच्छा स्वास्थ्य और खुला स्वभाव।")),
        ("round", ("Round", "গোল", "गोल"), ("Emotional.", "আবেগপ্রবণ।", "भावुक।")),
        ("narrow", ("Narrow", "সরু", "सँकरी"), ("Clever.", "চতুর।", "चतुर।")),
        ("short", ("Short", "ছোট", "छोटी"), ("Knowledge grows with regular study.", "নিয়মিত চর্চায় জ্ঞান বাড়ে।", "नियमित अध्ययन से ज्ञान बढ़ता है।")),
        ("long", ("Long", "লম্বা", "लंबी"), ("Spiritual inclination.", "আধ্যাত্মিক টান।", "आध्यात्मिक झुकाव।")),
    ]),
    ("tongue_colour", "tongue", ("What colour is your tongue?", "জিভের রং কেমন?", "जीभ का रंग कैसा है?"), [
        ("pink", ("Pink", "গোলাপি", "गुलाबी"), ("Good health.", "সুস্বাস্থ্য।", "अच्छा स्वास्थ्य।")),
        ("white", ("White coating", "সাদা আস্তরণ", "सफ़ेद परत"), _dr(("Digestion wants care.", "হজমের যত্ন দরকার।", "पाचन पर ध्यान दें।"))),
        ("red", ("Deep red", "গাঢ় লাল", "गहरा लाल"), _dr(("Heat and strain; drink water and stay calm.", "শরীরে তাপ ও চাপ; জল খান, শান্ত থাকুন।", "गर्मी और तनाव; पानी पिएँ और शांत रहें।"))),
        ("yellow", ("Yellowish", "হলদেটে", "पीली"), _dr(("Drink more water and rest your mind.", "বেশি জল খান, মনকে বিশ্রাম দিন।", "अधिक पानी पिएँ, मन को आराम दें।"))),
        ("dark", ("Bluish or dark", "নীলচে বা কালচে", "नीली या गहरी"), _dr(("The body is asking for attention.", "শরীর মনোযোগ চাইছে।", "शरीर ध्यान चाहता है।"))),
    ]),
    # ================================================================ cheeks and chin
    ("cheek_type", "cheeks", ("What are your cheeks like?", "গাল কেমন?", "गाल कैसे हैं?"), [
        ("dimple", ("Dimples", "টোল পড়ে", "गड्ढे पड़ते हैं"), ("Graceful; life comes more easily.", "লাবণ্যময়; জীবন তুলনায় সহজ।", "मनमोहक; जीवन अपेक्षाकृत सहज।")),
        ("high", ("Rounded and high", "গোল ও উঁচু", "गोल और ऊँचे"), ("Practical, confident and assertive.", "বাস্তববাদী, আত্মবিশ্বাসী ও দৃঢ়।", "व्यावहारिक, आत्मविश्वासी और दृढ़।")),
        ("bony", ("Bony", "হাড়সর্বস্ব", "हड्डीदार"), ("Quietly clever, few friends, financially independent.", "নীরবে চতুর, বন্ধু কম, আর্থিকভাবে স্বাধীন।", "चुपचाप चतुर, मित्र कम, आर्थिक रूप से स्वतंत्र।")),
        ("flat", ("Flat", "চাপা", "सपाट"), ("You avoid conflict.", "সংঘাত এড়িয়ে চলেন।", "टकराव से बचते हैं।")),
        ("sunken", ("Sunken", "বসা", "धँसे हुए"), ("Hard work builds your life; take rest and food seriously.", "পরিশ্রমে জীবন গড়েন; বিশ্রাম ও খাবারে মন দিন।", "मेहनत से जीवन बनाते हैं; आराम और भोजन पर ध्यान दें।")),
    ]),
    ("cheek_lines", "cheeks", ("Lines from the nose to the mouth?", "নাক থেকে ঠোঁটের পাশের রেখা কেমন?", "नाक से मुँह तक की रेखाएँ कैसी हैं?"), [
        ("long", ("Long and wide", "লম্বা ও চওড়া", "लंबी और चौड़ी"), ("Stable, with a bigger career and a good team.", "স্থিতিশীল, বড় কর্মজীবন, ভালো দল।", "स्थिर, बड़ा करियर और अच्छी टीम।")),
        ("short", ("Short", "ছোট", "छोटी"), ("Focused on yourself; involve others.", "নিজের দিকে মন; অন্যদেরও সঙ্গে নিন।", "अपने पर केंद्रित; दूसरों को भी जोड़ें।")),
        ("enters", ("Running into the mouth", "ঠোঁটে ঢুকে যায়", "मुँह में जाती हुई"), ("Career feels limited; learn a new skill.", "কর্মজীবন সীমিত লাগে; নতুন দক্ষতা শিখুন।", "करियर सीमित लगता है; नया कौशल सीखें।")),
        ("bend", ("Bending at the corners", "কোণে বেঁকে যায়", "कोनों पर मुड़ती"), ("Changes at work; keep a reserve.", "কাজে বদল; সঞ্চয় রাখুন।", "काम में बदलाव; बचत रखें।")),
        ("close", ("Very close to the corners", "ঠোঁটের কোণের খুব কাছে", "कोनों के बहुत पास"), ("Talented in art, and a perfectionist.", "শিল্পে প্রতিভা, নিখুঁতপ্রিয়।", "कला में प्रतिभा, पूर्णतावादी।")),
        ("one", ("Only on one side", "শুধু এক পাশে", "केवल एक ओर"), ("Emotional in decisions.", "সিদ্ধান্তে আবেগ প্রধান।", "फ़ैसलों में भावुक।")),
        ("broken", ("Broken", "ভাঙা", "टूटी"), ("Willpower dips; small daily goals rebuild it.", "ইচ্ছাশক্তি কমে; ছোট দৈনিক লক্ষ্য তা ফেরায়।", "इच्छाशक्ति घटती है; छोटे दैनिक लक्ष्य उसे लौटाते हैं।")),
    ]),
    ("chin_type", "cheeks", ("What is your chin like?", "চিবুক কেমন?", "ठोड़ी कैसी है?"), [
        ("cleft", ("Cleft", "মাঝে খাঁজ", "बीच में खाँच"), ("A good spouse and a good profession.", "ভালো জীবনসঙ্গী ও ভালো পেশা।", "अच्छा जीवनसाथी और अच्छा पेशा।")),
        ("double", ("Double", "ডবল চিবুক", "दोहरी"), ("Wealth and comfort.", "সম্পদ ও আরাম।", "धन और सुख।")),
        ("round", ("Round, fleshy", "গোল, মাংসল", "गोल, मांसल"), ("A comfortable life.", "আরামের জীবন।", "आरामदायक जीवन।")),
        ("protruding", ("Slightly forward", "একটু সামনে", "थोड़ी आगे"), ("Romantic and artistic.", "রোমান্টিক ও শিল্পীমন।", "रोमांटिक और कलात्मक।")),
        ("far_forward", ("Far forward", "অনেকটা সামনে", "बहुत आगे"), ("Forceful; let others finish speaking.", "জোরালো স্বভাব; অন্যকে কথা শেষ করতে দিন।", "तेज़ स्वभाव; दूसरों को बात पूरी करने दें।")),
        ("pointed", ("Pointed", "সূচালো", "नुकीली"), ("Thoughtful and intuitive.", "চিন্তাশীল ও অন্তর্দৃষ্টিসম্পন্ন।", "विचारशील और सहज ज्ञान वाले।")),
        ("receding", ("Set back", "পেছনে সরা", "पीछे हटी"), ("A good team worker; decisions take time.", "ভালো দলীয় কর্মী; সিদ্ধান্তে সময় লাগে।", "अच्छे टीम सदस्य; फ़ैसलों में समय लगता है।")),
        ("long", ("Long", "লম্বা", "लंबी"), ("Patient and devoted.", "ধৈর্যশীল ও নিবেদিত।", "धैर्यवान और समर्पित।")),
        ("short", ("Short", "ছোট", "छोटी"), ("Emotional; plan money with care.", "আবেগপ্রবণ; টাকার পরিকল্পনা সাবধানে।", "भावुक; धन की योजना ध्यान से।")),
    ]),
    ("jaw", "cheeks", ("Is your jaw strong or soft?", "চোয়াল দৃঢ় না কোমল?", "जबड़ा मज़बूत है या कोमल?"), [
        ("strong", ("Strong", "দৃঢ়", "मज़बूत"), ("Decisive.", "সিদ্ধান্তে দৃঢ়।", "निर्णय में पक्के।")),
        ("soft", ("Soft", "কোমল", "कोमल"), ("Gentle.", "নরম স্বভাব।", "नरम स्वभाव।")),
    ]),
    # ================================================================ neck
    ("neck_type", "neck", ("What is your neck like?", "গলা কেমন?", "गर्दन कैसी है?"), [
        ("long", ("Long", "লম্বা", "लंबी"), ("Broad-minded.", "উদারমনা।", "खुले विचारों वाले।")),
        ("medium", ("Medium", "মাঝারি", "मध्यम"), ("Balanced.", "ভারসাম্যপূর্ণ।", "संतुलित।")),
        ("short", ("Short", "ছোট", "छोटी"), ("Confidence grows with small wins.", "ছোট সাফল্যে আত্মবিশ্বাস বাড়ে।", "छोटी जीत से आत्मविश्वास बढ़ता है।")),
        ("thin", ("Thin", "সরু", "पतली"), ("Build strength with food and exercise.", "খাবার ও ব্যায়ামে শক্তি বাড়ান।", "भोजन और व्यायाम से शक्ति बढ़ाएँ।")),
        ("camel", ("Curved forward", "সামনে বাঁকা", "आगे झुकी"), ("You carry many burdens; share them and sit straight.", "অনেক ভার বহন করেন; ভাগ করুন, সোজা বসুন।", "बहुत बोझ उठाते हैं; बाँटें और सीधे बैठें।")),
        ("adam", ("Sharp Adam's apple", "কণ্ঠমণি স্পষ্ট", "कंठ उभरा हुआ"), ("Property and recognition; hold people less tightly.", "সম্পত্তি ও স্বীকৃতি; মানুষকে একটু কম আঁকড়ে ধরুন।", "संपत्ति और पहचान; लोगों को थोड़ा कम जकड़ें।")),
    ]),
    ("neck_lines", "neck", ("Look at the lines across your neck, from top to bottom. What do you see?", "গলার আড়াআড়ি রেখাগুলো ওপর থেকে নিচে দেখুন। কী দেখছেন?", "गर्दन की आड़ी रेखाएँ ऊपर से नीचे देखें। क्या दिखता है?"), [
        ("clear", ("All clear and clean", "সব স্পষ্ট ও পরিষ্কার", "सभी स्पष्ट और साफ़"), ("Success at each stage, with support from society in later life. The four lines stand for about 30, 60, 90 and 100 years.", "প্রতি পর্যায়ে সাফল্য, শেষ বয়সে সমাজের সহায়তা। চারটি রেখা প্রায় ৩০, ৬০, ৯০ ও ১০০ বছর বোঝায়।", "हर चरण में सफलता, बाद में समाज का सहयोग। चार रेखाएँ लगभग 30, 60, 90 और 100 वर्ष दर्शाती हैं।")),
        ("first", ("First line broken", "প্রথম রেখা ভাঙা", "पहली रेखा टूटी"), ("Around the age of 30 progress needs more patience; good habits now make it easier.", "৩০ বছর বয়সের আশেপাশে উন্নতিতে বেশি ধৈর্য লাগবে; এখনকার ভালো অভ্যাস পথ সহজ করবে।", "30 वर्ष की आयु के आसपास अधिक धैर्य चाहिए; अभी की अच्छी आदतें राह आसान करेंगी।")),
        ("second", ("Second line broken", "দ্বিতীয় রেখা ভাঙা", "दूसरी रेखा टूटी"), ("Around the age of 60 progress needs more patience; good habits now make it easier.", "৬০ বছর বয়সের আশেপাশে উন্নতিতে বেশি ধৈর্য লাগবে; এখনকার ভালো অভ্যাস পথ সহজ করবে।", "60 वर्ष की आयु के आसपास अधिक धैर्य चाहिए; अभी की अच्छी आदतें राह आसान करेंगी।")),
        ("broken", ("Most lines broken or wrinkled", "বেশিরভাগ রেখা ভাঙা", "अधिकतर रेखाएँ टूटी"), ("Effort is needed at several stages; regular routine and good company help.", "কয়েকটি পর্যায়ে পরিশ্রম লাগে; নিয়মিত জীবন ও ভালো সঙ্গ কাজে দেয়।", "कई चरणों में मेहनत; नियमित दिनचर्या और अच्छी संगति मदद करती है।")),
    ]),
    # ================================================================ planet type
    ("planet_type", "type", ("Which description fits you best?", "কোন বর্ণনা আপনার সঙ্গে সবচেয়ে মেলে?", "कौन-सा वर्णन आप पर सबसे ठीक बैठता है?"), [
        ("sun", ("Round handsome face, strong chin, deep loud voice", "সুন্দর গোল মুখ, দৃঢ় চিবুক, গভীর জোরালো কণ্ঠ", "सुंदर गोल चेहरा, मज़बूत ठोड़ी, गहरी ऊँची आवाज़"), ("Sun type: self-reliant, sharp and a good speaker.", "সূর্য প্রকৃতি: আত্মনির্ভর, তীক্ষ্ণবুদ্ধি, ভালো বক্তা।", "सूर्य प्रकृति: आत्मनिर्भर, तीक्ष्ण बुद्धि, अच्छे वक्ता।")),
        ("moon", ("Radiant face, big dreamy eyes", "উজ্জ্বল মুখ, বড় স্বপ্নালু চোখ", "चमकता चेहरा, बड़ी स्वप्निल आँखें"), ("Moon type: peace-loving, artistic and drawn to beauty; anger stays in control.", "চন্দ্র প্রকৃতি: শান্তিপ্রিয়, শিল্পীমন, সৌন্দর্যপ্রিয়; রাগ নিয়ন্ত্রণে।", "चंद्र प्रकृति: शांतिप्रिय, कलात्मक, सौंदर्यप्रेमी; गुस्सा काबू में।")),
        ("mars", ("Tall, long face, small head, dry skin", "লম্বা, লম্বাটে মুখ, ছোট মাথা, শুকনো ত্বক", "लंबा क़द, लंबा चेहरा, छोटा सिर, रूखी त्वचा"), ("Mars type: forceful and brave; compromise wins more than a fight.", "মঙ্গল প্রকৃতি: জোরালো ও সাহসী; লড়াইয়ের চেয়ে আপসে বেশি জয়।", "मंगल प्रकृति: तेज़ और साहसी; लड़ाई से अधिक समझौता जिताता है।")),
        ("mercury", ("Broad build, wide face, shining hair", "চওড়া গড়ন, চওড়া মুখ, চকচকে চুল", "चौड़ा शरीर, चौड़ा चेहरा, चमकते बाल"), ("Mercury type: a lively, changing mind and love of nature.", "বুধ প্রকৃতি: চঞ্চল মন, প্রকৃতিপ্রেমী।", "बुध प्रकृति: चंचल मन और प्रकृति-प्रेम।")),
        ("jupiter", ("Round face, well-formed nose, dimpled chin, early hair loss", "গোল মুখ, সুগঠিত নাক, চিবুকে টোল, অল্প বয়সে চুল কমা", "गोल चेहरा, सुगठित नाक, ठोड़ी में गड्ढा, जल्दी बाल झड़ना"), ("Jupiter type: a wise, generous leader.", "বৃহস্পতি প্রকৃতি: প্রাজ্ঞ, উদার নেতা।", "बृहस्पति प्रकृति: ज्ञानी, उदार नेता।")),
        ("venus", ("Appealing eyes, long nose, lovely voice", "আকর্ষণীয় চোখ, লম্বা নাক, সুরেলা কণ্ঠ", "आकर्षक आँखें, लंबी नाक, मधुर आवाज़"), ("Venus type: charm and grace that draw everyone in.", "শুক্র প্রকৃতি: আকর্ষণ ও লাবণ্য সবাইকে টানে।", "शुक्र प्रकृति: आकर्षण और लावण्य सबको खींचता है।")),
        ("saturn", ("Small eyes, high cheekbones, oval face", "ছোট চোখ, উঁচু গালের হাড়, ডিম্বাকার মুখ", "छोटी आँखें, ऊँची गाल की हड्डी, अंडाकार चेहरा"), ("Saturn type: serious, patient and hard-working.", "শনি প্রকৃতি: গম্ভীর, ধৈর্যশীল ও পরিশ্রমী।", "शनि प्रकृति: गंभीर, धैर्यवान और मेहनती।")),
    ]),
]

INDEX: dict[str, dict[str, tuple[Tri, Tri]]] = {
    qid: {oid: (name, text) for oid, name, text in options} for qid, _g, _q, options in QUESTIONS
}
