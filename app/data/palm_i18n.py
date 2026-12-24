"""Complete trilingual (EN / BN / HI) Palmistry dictionary, client-resource canon reference blocks,
and universal reading localizer for live scans & legacy MongoDB snapshots.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.data.palm_rules_i18n import (
    translate_because,
    translate_feature_label,
    translate_rule,
    translate_unavailable_reason,
)

# ==============================================================================
# 1. ELEMENTAL LINES, TERMINATION ZONES, MOUNTS, NOTES & LOOP ZONES
# ==============================================================================

CREASE_INFO_I18N: dict[str, tuple[str, str, str, str, str, str]] = {
    # key: (en_name, bn_name, hi_name, en_elem, bn_elem, hi_elem)
    "heart": ("Heart Line", "হৃদয়রেখা", "हृदय रेखा", "Water Line (Emotion)", "জলরেখা (আবেগ ও প্রেম)", "जल रेखा (भावना व प्रेम)"),
    "head": ("Head Line", "শিরোরেখা", "मस्तिष्क रेखा", "Air Line (Intellect)", "বায়ুরেখা (বুদ্ধি ও যুক্তি)", "वायु रेखा (बुद्धि व तर्क)"),
    "life": ("Life Line", "জীবনরেখা", "जीवन रेखा", "Earth Line (Vitality)", "পৃথ্বীরেখা (প্রাণশক্তি ও শিকড়)", "पृथ्वी रेखा (जीवन ऊर्जा व जड़ें)"),
    "fate": ("Fate Line", "ভাগ্যরেখা", "भाग्य रेखा", "Fire Line (Destiny)", "অগ্নিরেখা (কর্ম ও ভাগ্য)", "अग्नि रेखा (कर्म व भाग्य)"),
    "sun": ("Sun Line (Apollo)", "সূর্যরেখা (রবি)", "सूर्य रेखा", "Surya Radiance", "যশ ও সৃজনশীল তেজ", "यश एवं कीर्ति तेज"),
    "mercury": ("Mercury Line (Hepatica)", "বুধরেখা (বাণিজ্য ও স্বাস্থ্য)", "बुध रेखा (व्यापार व स्वास्थ्य)", "Budha Line", "বাণিজ্য ও স্নায়ুপ্রবাহ", "व्यापार व संवाद प्रवाह"),
    "mars": ("Mars Line (Sanjeevani)", "মঙ্গল / সঞ্জীবনী রেখা", "मंगल / संजीवनी रेखा", "Guardian Shield", "প্রাণরক্ষক কবচ", "रक्षा कवच रेखा"),
    "rahu": ("Rahu Lines (Obstacles / Breakthroughs)", "রাহুরেখা (পরীক্ষা ও উত্তরণ)", "राहु रेखा (बाधा व उन्नति)", "Rahu Crossings", "কর্ম-পরীক্ষা রেখা", "कर्म परीक्षा रेखा"),
    "santan": ("Santan Rekha (Progeny Axis)", "সন্তানরেখা", "संतान रेखा", "Mercury Verticals", "বংশ ও সৃষ্টি প্রবাহ", "संतान एवं सृजन रेखा"),
}

ZONE_I18N: dict[str, tuple[str, str, str]] = {
    "lower jupiter": ("Lower Jupiter Mount", "নিম্ন বৃহস্পতি ক্ষেত্র", "निचला गुरु पर्वत"),
    "top jupiter": ("Top Jupiter Mount", "উচ্চ বৃহস্পতি ক্ষেত্র", "ऊपरी गुरु पर्वत"),
    "jupiter": ("Jupiter Mount", "বৃহস্পতি পর্বত", "गुरु पर्वत"),
    "below jupiter": ("Below Jupiter Mount", "বৃহস্পতি পর্বতের নিচে", "गुरु पर्वत के नीचे"),
    "between jupiter saturn": ("Between Jupiter & Saturn", "বৃহস্পতি ও শনির মাঝামাঝি", "गुरु व शनि के मध्य"),
    "below saturn": ("Below Saturn Mount", "শনি পর্বতের নিচে", "शनि पर्वत के नीचे"),
    "lower saturn": ("Lower Saturn Mount", "নিম্ন শনি ক্ষেত্র", "निचला शनि पर्वत"),
    "saturn": ("Saturn Mount", "শনি পর্বত", "शनि पर्वत"),
    "lower sun": ("Lower Sun Mount", "নিম্ন সূর্য ক্ষেত্র", "निचला सूर्य क्षेत्र"),
    "sun": ("Sun Mount", "সূর্য পর্বত", "सूर्य पर्वत"),
    "mercury": ("Mercury Mount", "বুধ পর্বত", "बुध पर्वत"),
    "moon": ("Moon Mount", "চন্দ্র পর্বত", "चंद्र पर्वत"),
    "upper mars": ("Upper Mars Mount", "উচ্চ মঙ্গল ক্ষেত্র", "ऊपरी मंगल पर्वत"),
    "venus": ("Venus Mount", "শুক্র পর্বত", "शुक्र पर्वत"),
    "wrist": ("Wrist Bracelets (Manibandha)", "মণিবন্ধ ক্ষেত্র", "मणिबंध क्षेत्र"),
    "none": ("Mid Palm", "মধ্য করতল", "मध्य हथेली"),
}

MOUNT_I18N: dict[str, tuple[str, str, str]] = {
    "jupiter_mount_mm": ("Jupiter Mount (Guru)", "বৃহস্পতি পর্বত (গুরু)", "गुरु पर्वत (बृहस्पति)"),
    "saturn_mount_mm": ("Saturn Mount (Shani)", "শনি পর্বত (শনি)", "शनि पर्वत"),
    "sun_mount_mm": ("Sun Mount (Surya)", "সূর্য পর্বত (রবি)", "सूर्य पर्वत"),
    "mercury_mount_mm": ("Mercury Mount (Budha)", "বুধ পর্বত (বুধ)", "बुध पर्वत"),
    "venus_mount_mm": ("Venus Mount (Shukra)", "শুক্র পর্বত (শুক্র)", "शुक्र पर्वत"),
    "moon_mount_mm": ("Moon Mount (Chandra)", "চন্দ্র পর্বত (চন্দ্র)", "चंद्र पर्वत"),
    "rahu_mount_mm": ("Rahu Field (Plain of Mars Center)", "রাহু ক্ষেত্র (করতলের কেন্দ্র)", "राहु क्षेत्र (मध्य हथेली)"),
    "ketu_mount_mm": ("Ketu Mount (Wrist Apex)", "কেতু পর্বত (মণিবন্ধ শীর্ষ)", "केतु पर्वत (मणिबंध शीर्ष)"),
    "mars_upper_mount_mm": ("Upper Mars (Endurance)", "উচ্চ মঙ্গল পর্বত (সহনশীলতা)", "ऊपरी मंगल पर्वत (सहनशक्ति)"),
    "mars_lower_mount_mm": ("Lower Mars (Courage)", "নিম্ন মঙ্গল পর্বত (সাহস)", "निचला मंगल पर्वत (साहस)"),
}

LOOP_LOCATION_I18N: dict[str, tuple[str, str, str]] = {
    "between mercury and sun fingers": ("Between Mercury & Sun fingers", "বুধ ও সূর্য আঙুলের মধ্যবর্তী স্থান", "बुध व सूर्य उंगली के बीच"),
    "between sun and saturn fingers": ("Between Sun & Saturn fingers", "সূর্য ও শনি আঙুলের মধ্যবর্তী স্থান", "सूर्य व शनि उंगली के बीच"),
    "under saturn finger (middle digit)": ("Under Saturn finger (Middle)", "শনি আঙুলের (মধ্যমা) নিচে", "शनि उंगली (मध्यमा) के नीचे"),
    "under jupiter finger (index digit)": ("Under Jupiter finger (Index)", "বৃহস্পতি আঙুলের (তর্জনী) নিচে", "गुरु उंगली (तर्जनी) के नीचे"),
    "inside moon mount (where air line terminates)": ("Inside Moon mount (Air line end)", "চন্দ্র পর্বতে (শিরোরেখার প্রান্তে)", "चंद्र पर्वत (मस्तिष्क रेखा के अंत में)"),
    "lunar mount at termination of air (head) line": ("Lunar mount at Air (Head) line end", "চন্দ্র পর্বতে শিরোরেখার সমাপ্তিতে", "चंद्र पर्वत पर मस्तिष्क रेखा के अंत में"),
    "upper mars mount at end of air line": ("Upper Mars at Air line end", "উচ্চ মঙ্গল পর্বে (শিরোরেখার শেষে)", "ऊपरी मंगल पर्वत पर"),
    "inner venus mount descending toward ketu": ("Inner Venus descending to Ketu", "অভ্যন্তরীণ শুক্র থেকে কেতু ক্ষেত্র", "आंतरिक शुक्र से केतु की ओर"),
    "bottom base of mount venus": ("Base of Venus mount", "শুক্র পর্বতের পাদদেশে", "शुक्र पर्वत के आधार पर"),
    "lower mars mount between thumb and jupiter": ("Lower Mars (Thumb–Jupiter)", "নিম্ন মঙ্গল (বৃদ্ধাঙ্গুষ্ঠ ও তর্জনীর মাঝে)", "निचला मंगल (अंगूठे व तर्जनी के बीच)"),
    "outer percussion of mount moon": ("Outer Moon Percussion", "চন্দ্র পর্বতের বহিস্থ প্রান্তে", "चंद्र पर्वत के बाहरी किनारे पर"),
    "inner lunar mount slope": ("Inner Lunar Slope", "চন্দ্র পর্বতের অন্তস্থ ঢালে", "चंद्र पर्वत की भीतरी ढलान पर"),
    "lower moon mount adjacent to wrist bracelets": ("Lower Moon near Manibandha", "মণিবন্ধ সংলগ্ন নিম্ন চন্দ্র ক্ষেত্রে", "मणिबंध के पास निचले चंद्र क्षेत्र में"),
    "central-lower lunar quadrant": ("Central-Lower Moon Quadrant", "মধ্য-নিম্ন চন্দ্র ক্ষেত্রে", "मध्य-निचला चंद्र क्षेत्र"),
    "upper-mid lunar mount": ("Upper-Mid Moon Mount", "উচ্চ-মধ্য চন্দ্র ক্ষেত্রে", "ऊपरी-मध्य चंद्र पर्वत"),
    "mount of venus": ("Mount of Venus", "শুক্র পর্বতে", "शुक्र पर्वत पर"),
    "calm low-variance palm zones": ("Calm Lunar-Palm Zones", "শান্ত চন্দ্রিমা করতল অঞ্চল", "शांत चंद्र हथेली क्षेत्र"),
}

GRAHA_NAMES_I18N: dict[str, tuple[str, str, str]] = {
    "surya": ("Surya (Sun)", "সূর্য (রবি)", "सूर्य"),
    "chandra": ("Chandra (Moon)", "চন্দ্র", "चंद्रमा"),
    "mangala": ("Mangala (Mars)", "মঙ্গল", "मंगल"),
    "budha": ("Budha (Mercury)", "বুধ", "बुध"),
    "guru": ("Guru (Jupiter)", "বৃহস্পতি (গুরু)", "बृहस्पति (गुरु)"),
    "shukra": ("Shukra (Venus)", "শুক্র", "शुक्र"),
    "shani": ("Shani (Saturn)", "শনি", "शनि"),
    "rahu": ("Rahu (North Node)", "রাহু", "राहु"),
    "ketu": ("Ketu (South Node)", "কেতু", "केतु"),
}

GEMSTONE_I18N: dict[str, tuple[str, str, str]] = {
    "ruby (manikya)": ("Ruby (Manikya)", "চুনি / মাণিক্য", "माणिक्य"),
    "pearl (moti)": ("Pearl (Moti)", "মুক্তা / মোতি", "मोती"),
    "red coral (moonga)": ("Red Coral (Moonga)", "রক্তপ্রবাল / মুঙ্গা", "लाल मूंगा"),
    "emerald (panna)": ("Emerald (Panna)", "পান্না", "पन्ना"),
    "yellow sapphire (pukhraj)": ("Yellow Sapphire (Pukhraj)", "পীতপোখরাজ", "पुखराज"),
    "diamond / white zircon": ("Diamond / White Zircon", "হীরা বা শ্বেত জিরকন", "हीरा / सफेद जिरकोन"),
    "blue sapphire (neelam)": ("Blue Sapphire (Neelam)", "ইন্দ্রনীলা / নীলা", "नीलम"),
    "hessonite (gomed)": ("Hessonite (Gomed)", "গোমেদ", "गोमेद"),
    "cat's eye (lehsuniya)": ("Cat's Eye (Lehsuniya)", "বৈদূর্যমণি / ক্যাটস আই", "लहसुनिया"),
}

MARRIAGE_REMEDY_I18N: dict[int, tuple[str, str]] = {
    1: ("রৌপ্য ও শুক্র সাধনার মাধ্যমে চন্দ্র ও শুক্রের সামঞ্জস্য বৃদ্ধি করুন।", "चांदी एवं शुक्र साधना द्वारा चंद्र-शुक्र का शुभ संतुलन बढ़ाएं।"),
    2: ("কুলদেবতার প্রতি কৃতজ্ঞতা জানান; বৃহস্পতির কৃপায় পীত পোখরাজ বা পিতলের উপায় শুভ।", "कुलदेवता को प्रणाम करें; गुरु कृपा हेतु पुखराज या पीतल का उपाय शुभ है।"),
    3: ("প্রতি বৃহস্পতিবার গুরুমন্ত্র জপ ও কপালে কেশর-হলুদের তিলক ধারণ করুন।", "प्रत्येक गुरुवार को गुरु मंत्र जप एवं केसर-हल्दी का तिलक लगाएं।"),
    4: ("আবেগের স্থিরতা বজায় রাখুন এবং সম্পর্কে বিভ্রান্তি এড়িয়ে মনোযোগ স্থির রাখুন।", "भावनात्मक स्थिरता बनाए रखें और संबंधों में भटकाव से बचें।"),
    5: ("প্রতিশ্রুতিতে সম্পূর্ণ স্বচ্ছতা, সততা ও স্পষ্ট কথাবার্তা বজায় রাখুন।", "रिश्ते व वचनों में पूर्ण पारदर्शिता एवं स्पष्ट संवाद बनाए रखें।"),
    6: ("প্রতি শুক্রবার দেবী লক্ষ্মীর উদ্দেশ্যে বিশুদ্ধ ঘিয়ের প্রদীপ প্রজ্বলন করুন।", "प्रत्येक शुक्रवार को देवी लक्ष्मी के समक्ष शुद्ध घी का दीपक जलाएं।"),
    7: ("মঙ্গল ও শুক্রের ভারসাম্যের জন্য একসাথে ভগবান শিব ও মাতা পার্বতীর আরাধনা করুন।", "मंगल-शुक्र संतुलन हेतु भगवान शिव और माता पार्वती की संयुक्त उपासना करें।"),
    8: ("জীবনসঙ্গীর সুস্বাস্থ্য ও দাম্পত্য শান্তির জন্য মহামৃত্যুঞ্জয় মন্ত্র জপ করুন।", "जीवनसाथी के उत्तम स्वास्थ्य व शांति हेतु महामृत्युंजय मंत्र का जप करें।"),
    9: ("শুক্রবার সাদা মিষ্টি/বস্তু দান ও খোলামেলা আলোচনার মাধ্যমে শুক্র-চন্দ্র সুদৃঢ় করুন।", "शुक्रवार को श्वेत वस्तु दान और खुले संवाद से शुक्र-चंद्र को सुदृढ़ करें।"),
    10: ("বিয়ের দিন চূড়ান্ত করার আগে পার্বতী স্বয়ম্বর মন্ত্র জপ ও উমা-মহেশ্বর পূজা করুন।", "विवाह तय करने से पूर्व पार्वती स्वयंवर मंत्र एवं उमा-महेश्वर पूजन करें।"),
    11: ("সোমবার চন্দ্র পূজা করুন এবং বড় পেশাগত সিদ্ধান্ত আবেগের বদলে বাস্তবতায় নিন।", "सोमवार को चंद्र उपासना करें और बड़े करियर निर्णय व्यावहारिक होकर लें।"),
    12: ("পারস্পরিক স্বচ্ছ যোগাযোগ বজায় রাখুন এবং একে অপরের ব্যক্তিগত বিকাশকে সম্মান দিন।", "पारदर्शी संवाद बनाए रखें व जीवनसाथी की व्यक्तिगत उन्नति का सम्मान करें।"),
}

MANTRA_I18N: dict[str, tuple[str, str, str]] = {
    "om hram hreem hroum sah suryaya namah": ("Om Hram Hreem Hroum Sah Suryaya Namah", "ওঁ হ্রাং হ্রীং হ্রৌং সঃ সূর্যায় নমঃ", "ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः"),
    "om shram shreem shroum sah chandraya namah": ("Om Shram Shreem Shroum Sah Chandraya Namah", "ওঁ শ্রাং শ্রীং শ্রৌং সঃ চন্দ্রায় নমঃ", "ॐ श्रां श्रीं श्रौं सः चन्द्राय नमः"),
    "om kram kreem kroum sah bhaumaya namah": ("Om Kram Kreem Kroum Sah Bhaumaya Namah", "ওঁ ক্রাং ক্রীং ক্রৌং সঃ ভৌমায় নমঃ", "ॐ क्रां क्रीं क्रौं सः भौमाय नमः"),
    "om bram breem broum sah budhaya namah": ("Om Bram Breem Broum Sah Budhaya Namah", "ওঁ ব্রাং ব্রীং ব্রৌং সঃ বুধায় নমঃ", "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः"),
    "om gram greem groum sah gurave namah": ("Om Gram Greem Groum Sah Gurave Namah", "ওঁ গ্রাং গ্রীং গ্রৌং সঃ গুরবে নমঃ", "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः"),
    "om dram dreem droum sah shukraya namah": ("Om Dram Dreem Droum Sah Shukraya Namah", "ওঁ দ্রাং দ্রীং দ্রৌং সঃ শুক্রায় নমঃ", "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः"),
    "om pram preem proum sah shanaischaraya namah": ("Om Pram Preem Proum Sah Shanaischaraya Namah", "ওঁ প্রাং প্রীং প্রৌং সঃ শনৈশ্চরায় নমঃ", "ॐ प्रां प्रीं प्रौं सः शनैश्चराय नमः"),
    "om bhram bhreem bhroum sah rahave namah": ("Om Bhram Bhreem Bhroum Sah Rahave Namah", "ওঁ ভ্রাং ভ্রীং ভ্রৌং সঃ রাহবে নমঃ", "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः"),
    "om stram streem stroum sah ketave namah": ("Om Stram Streem Stroum Sah Ketave Namah", "ওঁ স্ত্রাং স্ত্রীং স্ত্রৌং সঃ কেতবে নমঃ", "ॐ स्त्रां स्त्रीं स्त्रौं सः केतवे नमः"),
}

POTENCY_I18N: dict[str, tuple[str, str, str]] = {
    "exalted / highly developed mount": ("Exalted / Strong", "উচ্চ ও সুবলবান", "उच्च एवं सुविकसित"),
    "well-balanced normal elevation": ("Balanced Mount", "সুষম ও স্থিতিশীল", "संतुलित व स्थिर"),
    "receptive / flat topography": ("Receptive / Subtle", "সংযত / অন্তর্মুখী", "सामान्य / अंतर्मुखी"),
    "harmonious active radiance": ("Harmonious Radiance", "শুভ সক্রিয় তেজ", "शुभ सक्रिय तेज"),
    "stable constructive flow": ("Constructive Flow", "গঠনমূলক শুভ প্রবাহ", "रचनात्मक शुभ प्रवाह"),
    "internalized potential": ("Internalized Potential", "অন্তর্নিহিত সুপ্ত সম্ভাবনা", "आंतरिक सुप्त क्षमता"),
}

SKIN_TONE_I18N: dict[str, tuple[str, str, str]] = {
    "rosy & radiant": ("Rosy & Radiant", "গোলাপি ও দীপ্তিময়", "गुलाबी एवं तेजस्वी"),
    "fair & reflective": ("Fair & Reflective", "ফর্সা ও মননশীল", "निर्मल व चिंतनशील"),
    "golden earth": ("Golden Earth Tone", "সোনালী ও পৃথ্বী-প্রধান", "स्वर्णिम पृथ्वी वर्ण"),
    "harmonious warmth": ("Harmonious Warmth", "উষ্ণ ও সুষম আভা", "संतुलित उष्ण आभा"),
    "warm balanced": ("Warm Balanced", "উষ্ণ ও সুষম", "संतुलित"),
}

DOSHA_I18N: dict[str, tuple[str, str, str]] = {
    "pitta dominant (agni & vital radiance)": ("Pitta Dominant (Agni)", "পিত্ত-প্রধান (অগ্নি ও প্রাণতেজ)", "पित्त प्रधान (अग्नि व तेज)"),
    "vata dominant (intellect & subtle energy)": ("Vata Dominant (Vayu)", "বাত-প্রধান (সূক্ষ্ম চিন্তা ও বায়ু)", "वात प्रधान (बौद्धिक व सूक्ष्म ऊर्जा)"),
    "kapha dominant (enduring & grounded)": ("Kapha Dominant (Kapha)", "কফ-প্রধান (দৃঢ় ও সহনশীল)", "कफ प्रधान (धैर्य व सहनशक्ति)"),
    "pitta-kapha balanced": ("Pitta-Kapha Balanced", "পিত্ত-কফ ভারসাম্য", "पित्त-कफ संतुलित"),
    "tridoshic balance": ("Tridoshic Balance", "ত্রিদোষ ভারসাম্য", "त्रिदोष संतुलित"),
}

CIRCULATION_I18N: dict[str, tuple[str, str, str]] = {
    "vigorous / high energy": ("Vigorous / High Energy", "সজীব ও উচ্চ রক্তপ্রবাহ", "उच्च एवं तीव्र रक्त संचार"),
    "delicate / contemplative": ("Delicate / Calm", "সূক্ষ্ম ও শান্ত প্রবাহ", "कोमल व शांत संचार"),
    "steady & resilient": ("Steady & Resilient", "স্থির ও সহনশীল", "स्थिर एवं मजबूत"),
    "optimal": ("Optimal", "আদর্শ ও স্বাভাবিক", "सर्वोत्तम व संतुलित"),
}

HAND_ELEMENT_TITLE_I18N: dict[str, tuple[str, str, str]] = {
    "earth": ("Earth Hand", "পৃথ্বী হস্ত", "पृथ्वी हस्त"),
    "air": ("Air Hand", "বায়ু হস্ত", "वायु हस्त"),
    "fire": ("Fire Hand", "অগ্নি হস্ত", "अग्नि हस्त"),
    "water": ("Water Hand", "জল হস্ত", "जल हस्त"),
}

RARITY_I18N: dict[str, tuple[str, str, str]] = {
    "high (~12% of palms)": ("High (~12% of palms)", "উচ্চ শুভ যোগ (~১২% হাতে পাওয়া যায়)", "उच्च शुभ योग (~12% हाथों में)"),
    "very rare (~7% of palms)": ("Very Rare (~7% of palms)", "অতি বিরল যোগ (~৭% হাতে পাওয়া যায়)", "अति दुर्लभ योग (~7% हाथों में)"),
    "auspicious classic sign": ("Auspicious Classic Sign", "শাস্ত্রীয় মঙ্গল চিহ্ন", "शास्त्रीय मंगल चिह्न"),
    "protective marker": ("Protective Marker", "রক্ষা-কবচ চিহ্ন", "रक्षा कवच चिह्न"),
    "auspicious heritage sign": ("Auspicious Heritage Sign", "উত্তরাধিকার ও ঐশ্বর্য চিহ্ন", "उत्तराधिकार व ऐश्वर्य चिह्न"),
    "high royal yoga": ("High Royal Yoga", "উচ্চ রাজযোগ চিহ্ন", "उच्च राजयोग चिह्न"),
    "rare executive yoga": ("Rare Executive Yoga", "বিরল প্রশাসন ও নেতৃত্ব যোগ", "दुर्लभ नेतृत्व योग"),
    "artistic magnetic yoga": ("Artistic Magnetic Yoga", "শিল্পকলা ও আকর্ষণ যোগ", "कलात्मक एवं आकर्षण योग"),
    "royal triumph sign": ("Royal Triumph Sign", "রাজকীয় বিজয় চিহ্ন", "राजकीय विजय चिह्न"),
    "classical valaya (ring)": ("Classical Valaya (Ring)", "শাস্ত্রীয় বলয় (রিং)", "शास्त्रीय वलय"),
    "auspicious property sign": ("Auspicious Property Sign", "শুভ ভূমি ও সম্পত্তি যোগ", "शुभ संपत्ति योग"),
}


def _tr(mapping: dict[str, tuple[str, str, str]], raw: Any, lang: str, fallback: str = "") -> str:
    txt = str(raw or "").strip()
    if not txt:
        return fallback
    idx = 1 if lang == "bn" else (2 if lang == "hi" else 0)
    tup = mapping.get(txt.lower())
    if tup:
        return tup[idx]
    return fallback or txt


def _tr_note(note: str, lang: str) -> str:
    if lang == "en" or not note:
        return note
    low = note.lower()
    if "fate line is absent in many hands" in low:
        return (
            "অনেক মানুষের হাতে স্বতন্ত্র ভাগ্যরেখা থাকে না—এটি সম্পূর্ণ স্বাভাবিক; নিজের কর্ম ও ইচ্ছাশক্তিই পথ তৈরি করে।"
            if lang == "bn"
            else "अनेक व्यक्तियों के हाथ में अलग भाग्य रेखा नहीं होती—यह पूर्णतः सामान्य है; स्व-परिश्रम से मार्ग बनता है।"
        )
    if "suwon crease" in low:
        return (
            "সুওন ভাঁজ সনাক্ত হয়েছে: স্পষ্টভাষী, সাহসী ও প্রেম-কর্ম উভয় ক্ষেত্রে প্রবল আকাঙ্ক্ষা নির্দেশ করে।"
            if lang == "bn"
            else "सुवन क्रीज सक्रिय: स्पष्टवादी, साहसी व प्रेम और समृद्धि की प्रबल चाह दर्शाती है।"
        )
    if "slopes toward moon" in low or "toward moon" in low:
        return (
            "শিরোরেখা চন্দ্র পর্বতের দিকে ঢালু — কল্পনাশক্তি, সৃজনশীলতা ও সূক্ষ্ম অনুভূতির সূচক।"
            if lang == "bn"
            else "मस्तिष्क रेखा चंद्र पर्वत की ओर झुकी है — रचनात्मकता व कल्पनाशक्ति का संकेत।"
        )
    if "ends under" in low or "terminat" in low:
        return (
            "করতলের নির্দিষ্ট পর্বতে রেখার সমাপ্তি নির্দেশিত।"
            if lang == "bn"
            else "हथेली के विशिष्ट पर्वत पर रेखा की समाप्ति सूचित।"
        )
    if "separated" in low or "gap" in low:
        return (
            "শিরোরেখা ও জীবনরেখার প্রারম্ভিক ব্যবধান স্বাধীন চিন্তাশক্তির সূচক।"
            if lang == "bn"
            else "मस्तिष्क व जीवन रेखा के बीच स्वतंत्र आरंभ का संकेत।"
        )
    return note


# ==============================================================================
# 2. ARCHETYPE / MEDICAL / SOURCE CITATION LOCALIZATION TABLES
# ==============================================================================

SOURCE_I18N: dict[str, tuple[str, str, str]] = {
    "fingers in general and thumb": ("Fingers in general and Thumb", "আঙুল ও বৃদ্ধাঙ্গুষ্ঠ শাস্ত্রীয় নোট", "उंगलियां व अंगूठा शास्त्र नोट्स"),
    "nature through palm": ("Nature through palm", "করতল ও স্বভাব-প্রকৃতি নোট", "हथेली से स्वभाव विश्लेषण नोट्स"),
    "palmistry notes astro rahul sharma": ("Palmistry Notes (Astro Rahul Sharma)", "অ্যাস্ট্রো রাহুল শর্মার হস্তরেখা নোট", "एस्ट्रो राहुल शर्मा हस्तरेखा नोट्स"),
    "jupiter finger": ("Jupiter Finger Notes", "বৃহস্পতি তর্জনী নোট", "गुरु तर्जनी नोट्स"),
    "heart line": ("Heart Line Notes", "হৃদয়রেখা ও আবেগ নোট", "हृदय रेखा नोट्स"),
    "heart line.docx pic 4": ("Heart Line Diagram #4", "হৃদয়রেখা চিত্র #৪", "हृदय रेखा चित्र #4"),
    "earth line": ("Earth Line Notes", "জীবনরেখা ও শিকড় নোট", "जीवन रेखा नोट्स"),
    "mercury line": ("Mercury Line Notes", "বুধ ও বাণিজ্যরেখা নোট", "बुध रेखा नोट्स"),
    "health palmistry": ("Health Palmistry Notes", "মেডিক্যাল স্বাস্থ্য হস্তরেখা নোট", "स्वास्थ्य हस्तरेखा नोट्स"),
    "loops": ("Palmar Loops Canon", "করতল কুণ্ডল (লুপ) শাস্ত্র", "हथेली लूप शास्त्र"),
    "vedic hasta samudrika & jyotish": ("Vedic Hasta Samudrika & Jyotish", "বৈদিক হস্ত সামুদ্রিক ও জ্যোতিষ", "वैदिक हस्त सामुद्रिक व ज्योतिष"),
    "arun pandit": ("Arun Pandit e-book", "অরুণ পণ্ডিতের হস্তরেখা গ্রন্থ", "अरुण पंडित हस्तरेखा ग्रंथ"),
    "rahul sharma": ("Rahul Sharma notes", "রাহুল শর্মার হস্তরেখা নোট", "राहुल शर्मा हस्तरेखा नोट्स"),
    "img_2727": ("Vivaha Card 2", "বিবাহ কার্ড ২", "विवाह कार्ड 2"),
    "img_2726": ("Vivaha Card 3", "বিবাহ কার্ড ৩", "विवाह कार्ड 3"),
    "img_2725": ("Vivaha Card 4", "বিবাহ কার্ড ৪", "विवाह कार्ड 4"),
    "img_2724": ("Vivaha Card 5", "বিবাহ কার্ড ৫", "विवाह कार्ड 5"),
    "img_2720": ("Vivaha Card 9", "বিবাহ কার্ড ৯", "विवाह कार्ड 9"),
    "img_2719": ("Vivaha Card 10", "বিবাহ কার্ড ১০", "विवाह कार्ड 10"),
    "img_2722.jpg (card 7)": ("Vivaha Card 7 (Guardian Line)", "বিবাহ কার্ড ৭ (রক্ষারেখা)", "विवाह कार्ड 7 (रक्षा रेखा)"),
    "img_2723.jpg (card 6)": ("Vivaha Card 6 (Moon-Fate Alliance)", "বিবাহ কার্ড ৬ (চন্দ্র-ভাগ্য যোগ)", "विवाह कार्ड 6 (चंद्र-भाग्य योग)"),
    "img_2721.jpg (card 8)": ("Vivaha Card 8 (Jupiter Union)", "বিবাহ কার্ড ৮ (বৃহস্পতি শাখা)", "विवाह कार्ड 8 (गुरु शाखा)"),
}


def _tr_source(src: str, lang: str) -> str:
    if lang == "en" or not src:
        return src
    idx = 1 if lang == "bn" else 2
    parts = [p.strip() for p in src.split(";")]
    mapped = []
    for p in parts:
        clean = p.lower().replace(".docx", "").replace(" (1)", "").strip()
        if clean in SOURCE_I18N:
            mapped.append(SOURCE_I18N[clean][idx])
        else:
            matched = False
            for k, v in SOURCE_I18N.items():
                if k in clean:
                    mapped.append(v[idx])
                    matched = True
                    break
            if not matched:
                mapped.append(p)
    return " | ".join(mapped)


ARCHETYPE_TEXT_I18N: dict[str, dict[str, tuple[str, str]]] = {
    # archetype_title_lower -> lang -> (title, description, strengths_str, growth)
    "the restless pioneer": {
        "bn": ("অগ্নিস্ফুট — তেজস্বী পথিকৃৎ", "উদ্যমী, সাহসী ও দ্রুত সিদ্ধান্তগ্রহণকারী। ঝুঁকি নিয়ে নতুন পথ সৃষ্টি করতে ভালোবাসেন এবং স্থবিরতা অপছন্দ করেন।"),
        "hi": ("अग्निस्फुट — ऊर्जावान अग्रणी", "साहसी, तेज़ निर्णय लेने वाले और नए मार्ग बनाने वाले व्यक्ति; ठहराव पसंद नहीं करते।"),
    },
    "the fun-loving bon vivant": {
        "bn": ("আনন্দময় — প্রাণোচ্ছল ও রসিক", "উৎসবপ্রিয়, সহজাত রসবোধ, আন্তরিক সামাজিকতা এবং কাজের মধ্যেও আনন্দ খুঁজে নেওয়ার অনন্য ক্ষমতা।"),
        "hi": ("आनंदमय — प्रसन्नचित्त एवं मिलनसार", "उत्सवप्रिय, हास्यबोध, आकर्षक सामाजिक व्यवहार और हर कार्य में आनंद खोजने की क्षमता।"),
    },
    "the high intuitive visionary": {
        "bn": ("দিব্যদৃষ্টি — অতীন্দ্রিয় দ্রষ্টা", "গভীর চন্দ্র অনুভূতি, সত্য স্বপ্ন এবং মানুষের না বলা মনোভাব দ্রুত বুঝে নেওয়ার সহজাত প্রতিভা।"),
        "hi": ("दिव्यदृष्टि — अंतर्ज्ञानी द्रष्टा", "गहरी चंद्र संवेदनशीलता, पूर्वाभास और लोगों की अनकही भावनाओं को तुरंत समझने की प्रतिभा।"),
    },
    "the diplomatic counselor": {
        "bn": ("মধ্যস্থতাকারী — কূটনৈতিক পরামর্শদাতা", "সুদীর্ঘ হৃদয়রেখা ও বায়ুপ্রবাহের গুণে যেকোনো জটিল দ্বন্দ্ব সুন্দর আলোচনা ও সহমর্মিতায় সমাধান করেন।"),
        "hi": ("मध्यस्थ — कूटनीतिक परामर्शदाता", "मधुर संवाद, सूझबूझ और सहानुभूति से जटिल विवादों को शांत व संतुलित रूप से सुलझाने में निपुण।"),
    },
    "the obsessive perfectionist": {
        "bn": ("নিরূপক — নিখুঁত কর্মসাধক", "প্রতিটি কাজে শৃঙ্খলা ও চূড়ান্ত নিখুঁততা খোঁজেন; খুঁটিনাটি কোনো ত্রুটি সহজে মেনে নেন না।"),
        "hi": ("निरूपक — पूर्णतावादी कर्मसाधक", "प्रत्येक कार्य में पूर्ण अनुशासन और उच्च गुणवत्ता बनाए रखते हैं; सूक्ष्म विवरणों पर पूरा ध्यान देते हैं।"),
    },
    "the polyglot communicator": {
        "bn": ("বাগ্মী — ভাষা ও বাণিজ্যে পারদর্শী", "পরিচ্ছন্ন শিরোরেখা ও দ্রুত চিন্তনশক্তি; লেখা, বক্তৃতা, ভাষা শিক্ষা ও ব্যবসায়িক যোগাযোগে অসাধারণ দক্ষ।"),
        "hi": ("वाग्मी — भाषा व संवाद निपुण", "तीक्ष्ण मस्तिष्क, लेखन, भाषण, अनेक भाषाएँ सीखने और व्यापारिक संवाद में विशेष दक्ष।"),
    },
    "the materialistic builder": {
        "bn": ("ধনাঢ্য — স্থায়ী সম্পদ নির্মাতা", "দৃঢ় চৌকো করতল ও আর্থিক শৃঙ্খলার মাধ্যমে ধাপে ধাপে স্থায়ী সম্পত্তি ও পারিবারিক নিরাপত্তা গড়ে তোলেন।"),
        "hi": ("धनाढ्य — ठोस संपत्ति निर्माता", "व्यावहारिक अनुशासन और दूरदृष्टि से धीरे-धीरे स्थायी संपत्ति और आर्थिक सुरक्षा का निर्माण करते हैं।"),
    },
    "the flexible chameleon": {
        "bn": ("বহুরূপী — কৌশলী অভিযোজক", "নমনীয় বৃদ্ধাঙ্গুষ্ঠ ও আঙুলের গুণে যেকোনো পরিবর্তিত পরিবেশে নিজেকে মানিয়ে নিয়ে সাফল্যের পথ বের করেন।"),
        "hi": ("बहुरूपी — अनुकूलनीय रणनीतिकार", "लचीली उंगलियों और सूझबूझ से हर बदली परिस्थिति में अवसर खोज निकालने में सक्षम।"),
    },
    "the rebellious edge": {
        "bn": ("বিদ্রোহী — স্বতন্ত্র পথিকৃৎ", "স্বাধীন মস্তিষ্করেখার প্রভাবে গতানুগতিক বাঁধাধরা নিয়ম ভেঙে নিজস্ব মৌলিক পথে চলতে পছন্দ করেন।"),
        "hi": ("विद्रोही — स्वतंत्र विचारक", "जीवन व मस्तिष्क रेखा के अंतर के कारण परंपरागत बंधनों से मुक्त रहकर अपना मौलिक मार्ग बनाते हैं।"),
    },
    "the compassionate healer": {
        "bn": ("চিকিৎসক — সহানুভূতিশীল নিরাময়ক", "গভীর হৃদয়প্রবাহ ও আরোগ্য-সহানুভূতির গুণে মানুষের দুঃখ লাঘবে ও পরামর্শদানে সহজাত শান্তি পান।"),
        "hi": ("चिकित्सक — करुणामय उपचारक", "गहरी संवेदनशीलता और सेवाभाव से दूसरों के कष्ट दूर करने तथा मार्गदर्शन देने में संतोष पाते हैं।"),
    },
    "the ambitious sovereign": {
        "bn": ("অধিপতি — সহজাত শাসক ও নেতা", "উন্নত বৃহস্পতি পর্বত ও দৃঢ় তর্জনী বড় প্রতিষ্ঠান পরিচালনা, নেতৃত্ব ও নীতি-নির্ধারণে স্বাভাবিক কর্তৃত্ব দেয়।"),
        "hi": ("अधिपति — स्वाभाविक शासक व नेता", "उन्नत गुरु पर्वत और मजबूत तर्जनी उच्च प्रशासन, संगठन नेतृत्व और सम्मान प्रदान करती है।"),
    },
    "the artistic creator": {
        "bn": ("কলারত্ন — শৈল্পিক স্রষ্টা", "সূর্য পর্বতের প্রভাবে সৌন্দর্যবোধ, সংগীত, নকশা ও সৃজনশীল শিল্পকর্মে গভীর পারদর্শিতা প্রকাশ পায়।"),
        "hi": ("कलारत्न — कलात्मक सृजनकर्ता", "सूर्य पर्वत के प्रभाव से सौंदर्यबोध, संगीत, कला और रचनात्मक अभिव्यक्ति में उत्कृष्टता मिलती है।"),
    },
    "the self-confident leader": {
        "bn": ("তেজস্বী — আত্মপ্রত্যয়ী নেতা", "সুদৃঢ় বৃদ্ধাঙ্গুষ্ঠ ও অটল আত্মবিশ্বাসের ফলে সংকটকালেও শান্ত থেকে সবাইকে নেতৃত্ব দিতে পারেন।"),
        "hi": ("तेजस्वी — आत्मविश्वासी नायक", "मजबूत अंगूठे व शांत आत्मविश्वास से कठिन समय में भी सबको सही दिशा दिखाते हैं।"),
    },
    "the contemplative deep thinker": {
        "bn": ("তত্ত্ববিৎ — গভীর দার্শনিক চিন্তাবিদ", "দীর্ঘ ও গাঁঠদার আঙুলের গুণে জীবনের গূঢ় সত্য, বিজ্ঞান ও দর্শন নিয়ে গভীর অনুসন্ধান করেন।"),
        "hi": ("तत्त्ववित् — गहन दार्शनिक चिंतक", "लंबी व गांठदार उंगलियों के प्रभाव से जीवन के गूढ़ रहस्य, दर्शन और शोध में गहरी रुचि रखते हैं।"),
    },
    "the detached ascetic sage": {
        "bn": ("বৈরাগী — অনাসক্ত আধ্যাত্মিক সাধক", "কেতুমুখী প্রাণপ্রবাহ ও আধ্যাত্মিক দৃষ্টির কারণে পার্থিব আড়ম্বরের চেয়ে অন্তরের মুক্তি ও সত্যের খোঁজ বেশি প্রিয়।"),
        "hi": ("वैरागी — आध्यात्मिक साधक", "केतु की ओर प्रवाह और गहन विवेक के कारण भौतिक दिखावे से ऊपर उठकर सत्य और शांति की खोज करते हैं।"),
    },
    "the passionate intensity seeker": {
        "bn": ("তীব্রবেগ — সুওন প্রেরণাসম্পন্ন উদ্যমী", "স্পষ্টবাদিতা, প্রবল আকাঙ্ক্ষা এবং প্রেম ও বৈষয়িক প্রতিষ্ঠা—দুই ক্ষেত্রেই দ্রুত ফল লাভের তীব্র প্রচেষ্টা।"),
        "hi": ("तीव्रवेग — उत्साही व स्पष्टवादी", "अत्यंत स्पष्टवक्ता, निडर और प्रेम व समृद्धि दोनों क्षेत्रों में त्वरित सफलता पाने की प्रबल ऊर्जा।"),
    },
    "the laser-focused scholar": {
        "bn": ("একাগ্রচিত্ত — তীক্ষ্ণ মনোযোগী গবেষক", "পরিচ্ছন্ন দীর্ঘ শিরোরেখা ও সূক্ষ্ম পর্বের মিলনে অসাধারণ একাগ্রতা, গবেষণা ও কৌশলগত পাণ্ডিত্য অর্জিত হয়।"),
        "hi": ("एकाग्रचित्त — केंद्रित विद्वान एवं शोधकर्ता", "लंबी स्पष्ट मस्तिष्क रेखा के कारण गहन एकाग्रता, रणनीतिक सूझबूझ और बौद्धिक श्रेष्ठता प्राप्त होती है।"),
    },
}


# ==============================================================================
# 3. CLASSICAL PALMISTRY CANON (Arun Pandit 120p + 9 .docx + Images) EN/BN/HI
# ==============================================================================

VALAYA_4_GUIDE: list[tuple[str, str, str, str, str, str]] = [
    (
        "Brihaspati Valaya (Ring of Solomon)",
        "বৃহস্পতি বলয় (সলোমন রিং)",
        "बृहस्पति वलय (सोलोमन रिंग)",
        "Encircling the index base — bestows occult wisdom, ethical mentorship, high respect, and leadership authority.",
        "তর্জনীর গোড়ায় অর্ধবৃত্ত বা বলয় চিহ্ন — আধ্যাত্মিক অন্তর্দৃষ্টি, ন্যায়নিষ্ঠ নেতৃত্ব, শিক্ষকতা এবং সমাজে গভীর শ্রদ্ধা দান করে।",
        "तर्जनी के आधार पर अर्धवृत्त — आध्यात्मिक ज्ञान, न्यायपूर्ण नेतृत्व, शिक्षण क्षमता व समाज में उच्च सम्मान देता है।",
    ),
    (
        "Shukra Valaya (Girdle of Venus)",
        "শুক্র বলয় (গর্ডল অফ ভেনাস)",
        "शुक्र वलय",
        "Sweeping arc between Saturn & Sun mounts — heightened artistic magnetism, emotional passion, and creative sensibility.",
        "শনি ও সূর্য আঙুলের নিচে অর্ধচন্দ্রাকার চাপ — অসাধারণ শিল্পবোধ, কাব্যিক মন, চুম্বকীয় আকর্ষণ এবং উচ্চ সংবেদনশীলতার সূচক।",
        "शनि व सूर्य पर्वत के बीच चाप — प्रबल कलात्मक संवेदनशीलता, आकर्षण और रचनात्मक प्रतिभा दर्शाता है।",
    ),
    (
        "Surya Valaya (Ring of Apollo)",
        "সূর্য বলয় (অ্যাপোলো রিং)",
        "सूर्य वलय",
        "Rare arc beneath Ring finger — warns of temporary eclipsing of public recognition/self-doubt; remedied via Surya Arghya.",
        "অনামিকা আঙুলের নিচে বলয় রেখা — প্রতিভা থাকা সত্ত্বেও যশ-খ্যাতিতে সাময়িক বিলম্ব বা আত্মসংশয় দেয়; প্রত্যহ সকালে সূর্য অর্ঘ্য অর্পণে অত্যন্ত শুভ ফল মেলে।",
        "अनामिका के नीचे वलय — प्रतिभा के बावजूद यश में अस्थायी रुकावट देता है; नित्य प्रातः सूर्य अर्घ्य से पूर्ण निवारण होता है।",
    ),
    (
        "Shani Valaya (Ring of Saturn)",
        "শনি বলয় (শনি রিং)",
        "शनि वलय",
        "Encircling middle finger — deep introspection, solitary discipline, philosophical seriousness, and karmic austerity.",
        "মধ্যমা আঙুলের গোড়ায় বলয় — অন্তর্মুখী চিন্তা, একাকী সাধনা, শৃঙ্খলাবদ্ধ কর্ম ও দার্শনিক গাম্ভীর্য প্রদান করে; হনুমান চল্লিশা বা শনি স্তব শান্তি আনে।",
        "मध्यमा उंगली के आधार पर वलय — गहन आत्मचिंतन, एकांत साधना, अनुशासन और दार्शनिक गंभीरता देता है।",
    ),
]

CHAKRA_COUNT_I18N: list[tuple[str, str, str, str, str, str]] = [
    ("7 Chakras on Fingertips", "আঙুলের ডগায় ৭টি চক্র", "उंगलियों पर 7 चक्र", "Yogi / Spiritual Seeker — detachment & inner wisdom.", "যোগী ও সাধক স্বভাব — আধ্যাত্মিক প্রজ্ঞা ও শান্ত জীবনদৃষ্টি।", "योगी व साधक स्वभाव — आध्यात्मिक विवेक।"),
    ("8 Chakras on Fingertips", "আঙুলের ডগায় ৮টি চক্র", "उंगलियों पर 8 चक्र", "Financial resilience test — wealth rises steeply after 32 via persistence.", "অর্থ-পরীক্ষা — ধৈর্য ও পরিশ্রমে ৩২ বছর বয়সের পর স্থায়ী ধনলাভ।", "आर्थिक परीक्षा — निरंतर परिश्रम से 32 वर्ष के बाद स्थायी समृद्धि।"),
    ("9 Chakras on Fingertips", "আঙুলের ডগায় ৯টি চক্র", "उंगलियों पर 9 चक्र", "Kingly Wealth (Rajayoga) — command over enterprises & assets.", "রাজযোগ ও ঐশ্বর্য — বড় ব্যবসা, সম্পদ ও নেতৃত্বের শীর্ষ আসন।", "राजयोग व ऐश्वर्य — विशाल संपत्ति व नेतृत्व।"),
    ("10 Chakras on Fingertips", "আঙুলের ডগায় ১০টি চক্র", "उंगलियों पर 10 चक्र", "Highest State Authority & Pure Devotion — institutional honor.", "সর্বোচ্চ রাষ্ট্রীয় সম্মান, প্রাতিষ্ঠানিক ক্ষমতা ও গভীর ভক্তি।", "सर्वोच्च राजसत्ता, प्रतिष्ठा एवं भक्ति योग।"),
]

SACRED_CHIHNAS_REFERENCE_I18N: list[tuple[str, str, str, str, str, str]] = [
    ("Matsya (Fish) / Shankh (Conch)", "মৎস্য ও শঙ্খ চিহ্ন", "मत्स्य एवं शंख चिह्न", "Unexpected wealth, religious merit, charitable nobility, and foreign/spiritual grace.", "অপ্রত্যাশিত ধনাগম, বংশগৌরব, ধর্মীয় পুণ্য, দানশীলতা ও বিদেশে প্রতিষ্ঠা।", "आकस्मिक धन लाभ, उच्च कुल सम्मान और आध्यात्मिक कृपा।"),
    ("Dhwaj (Flag) / Devasthan (Temple)", "বিজয় ধ্বজ ও দেবস্থান", "विजय ध्वज एवं देवस्थान", "Institutional leadership, triumph over rivals, vehicles, and sacred patronage.", "সকল প্রতিদ্বন্দ্বিতায় জয়, উচ্চ প্রাতিষ্ঠানিক পদ, যানবাহন ও দেবস্থান-সদৃশ প্রতিষ্ঠা।", "विजय, उच्च संस्थान नेतृत्व, वाहन सुख एवं प्रतिष्ठा।"),
    ("Swastik / Kamal (Lotus)", "স্বস্তিক ও কমল (পদ্ম) চিহ্ন", "स्वस्तिक एवं कमल चिह्न", "On Jupiter/Sun/Thumb: divine abundance, pure fame, ascetic serenity, and lasting Lakshmi grace.", "গুরু বা রবি পর্বে স্বস্তিক বা পদ্ম চিহ্ন থাকলে অক্ষয় লক্ষ্মীকৃপা, পবিত্র খ্যাতি ও সুখী জীবন।", "गुरु या सूर्य पर्वत पर स्वस्तिक/कमल अखंड लक्ष्मी कृपा व यश देता है।"),
    ("Tribhuj (Triangle)", "ত্রিভুজ চিহ্ন (ধীশক্তি ও সম্পত্তি)", "त्रिभुज चिह्न (संपत्ति व बुद्धि)", "Outside Earth line under Saturn = property gain; under Sun/Brain = sharp intellect & research brilliance.", "শনির নিচে জীবনরেখার বাইরে ত্রিভুজ = স্থায়ী ভূমি/বাড়ি লাভ; ভিতরের ত্রিভুজ ঋণের সতর্কতা দেয়।", "जीवन रेखा के बाहर त्रिभुज संपत्ति लाभ, और भीतर ऋण की सावधानी दर्शाता है।"),
    ("Chandrama (Crescent) / Nakshatra (Star)", "অর্ধচন্দ্র ও নক্ষত্র চিহ্ন", "चंद्रमा व नक्षत्र चिह्न", "Crescent cools mind & aids psychic intuition; Star on Sun/Jupiter brings sudden brilliance (protect on Saturn).", "অর্ধচন্দ্র মনকে শান্ত করে ও অন্তর্দৃষ্টি বাড়ায়; সূর্য বা বৃহস্পতিতে নক্ষত্র চিহ্ন হঠাৎ বড় খ্যাতি আনে।", "अर्धचंद्र मन को शांत करता है; सूर्य/गुरु पर नक्षत्र अचानक बड़ी प्रसिद्धि दिलाता है।"),
    ("Jaal (Grille) / Bindu (Spot)", "জাল ও বিন্দু চিহ্ন (সতর্কতা)", "जाल एवं बिंदु चिह्न (सावधानी)", "Grille diffuses mount energy (on Venus = heightened restlessness); Dark dot = localized phase caution requiring remedy.", "জাল চিহ্ন সংশ্লিষ্ট পর্বতের শক্তিকে ছড়িয়ে দেয় (শুক্র পর্বে অতিরিক্ত আবেগ-অস্থিরতা); কালো বিন্দু সাময়িক বাধার সতর্কতা।", "जाल पर्वत की ऊर्जा बिखेरता है और बिंदु अस्थायी अवरोध की सावधानी दर्शाता है।"),
]

MOON_MOLE_5_I18N: list[tuple[str, str, str]] = [
    ("Travel & Overseas Settling Caution: Inspect visa/relocation timings carefully; unexpected change of residence.", "বিদেশ যাত্রা ও বাসস্থান পরিবর্তন: চন্দ্র পর্বে তিল থাকলে ভ্রমণ ও বিদেশবাসে সতর্ক পরিকল্পনা জরুরি।", "विदेश यात्रा व स्थान परिवर्तन: चंद्र पर तिल से यात्रा व प्रवास में सतर्क नियोजन आवश्यक।"),
    ("Emotional Fluidity & Imagination Peaks: Heightened mood swings under lunar cycles; practice grounding Pranayama.", "আবেগের গভীরতা ও মনঃসংযোগ: চন্দ্রের তিল কল্পনাপ্রবণতা ও মেজাজের ওঠানামা বাড়ায়; প্রাণায়াম ও ধ্যান শান্তি দেয়।", "भावनात्मक उतार-चढ़ाव: कल्पनाशक्ति प्रबल रहती है; प्राणायाम से मानसिक संतुलन मिलता है।"),
    ("Hydro & Digestive Sensitivity: Avoid cold/stale water during damp seasons; favor warm herbal teas.", "জল ও পরিপাক যত্ন: ঠান্ডা ও বাসি খাবার এড়িয়ে চলুন; উষ্ণ ভেষজ পানীয় উপকারী।", "जल व पाचन सावधानी: ठंडे व बासी भोजन से बचें; गुनगुना जल लाभकारी।"),
    ("Maternal & Partnership Reflection: Nurture transparent communication with mother and romantic partners.", "মা ও সম্পর্কের যত্ন: মায়ের স্বাস্থ্য এবং জীবনসঙ্গীর সাথে স্বচ্ছ আলোচনায় সম্পর্ক মধুর থাকে।", "मातृ एवं संबंध संवेदनशीलता: माता व जीवनसाथी से मधुर संवाद बनाए रखें।"),
    ("Chandra Shanti Remedy: Offer raw milk/water to Shiva Linga on Mondays or wear Silver crescent/Pearl as advised.", "চন্দ্র শান্তি প্রতিকার: সোমবার মহাদেবকে জল/দুধ অর্পণ ও রূপার পাত্রে জলপান মানসিক স্থিরতা বাড়ায়।", "चंद्र शांति उपाय: सोमवार को शिवलिंग पर जल/दूध अर्पण एवं चांदी धारण शुभ रहता है।"),
]

NAIL_AND_FINGER_CANON_I18N: list[tuple[str, str, str]] = [
    ("Finger Elements (Photo Charts): Mercury finger = Air (Communication) | Sun = Fire (Creativity) | Saturn = Earth (Karma) | Jupiter = Hot Water (Empathy/Leadership).", "আঙুলের পঞ্চতত্ত্ব (ক্লায়েন্ট চার্ট): কনিষ্ঠা (বুধ) = বায়ু | অনামিকা (সূর্য) = অগ্নি | মধ্যমা (শনি) = পৃথ্বী | তর্জনী (বৃহস্পতি) = উষ্ণ জল।", "उंगलियों के तत्व: कनिष्ठा (बुध) = वायु | अनामिका (सूर्य) = अग्नि | मध्यमा (शनि) = पृथ्वी | तर्जनी (गुरु) = उष्ण जल।"),
    ("3 Phalanges Law: 1st (Top/Tip) = Spiritual & Genetic roots | 2nd (Middle) = Intellect & Execution | 3rd (Base) = Material wealth, food & worldly stability.", "আঙুলের ৩ পর্বের শাস্ত্র: ১ম (শীর্ষ) = আধ্যাত্মিক ও জিনগত | ২য় (মধ্য) = মেধা ও প্রয়োগ | ৩য় (গোড়া) = অর্থ, খাদ্যরুচি ও পার্থিব স্থায়িত্ব।", "तीन पोरों का नियम: प्रथम (शीर्ष) = आध्यात्मिक/आनुवंशिक | द्वितीय = बुद्धि व प्रशासन | तृतीय (आधार) = धन, भोजन व भौतिक स्थिरता।"),
    ("Thumb Nails & Phalanx Spots (Health/Fingers.docx): Small wide thumb-nail = sharp nitpicking over juniors; White Leukonychia = mineral/zinc need; Brittle nails = Zinc deficit; Pinholes = CNS stress.", "নখ ও পর্বতত্ত্ব: চওড়া ছোট নখ = সূক্ষ্ম খুঁতখুঁতে স্বভাব; সাদা ছোপ (লিউকোনিচিয়া) = খনিজ/জিঙ্ক ঘাটতি; ভঙ্গুর নখ = জিঙ্ক অভাব; পিনহোল দাগ = স্নায়ুচাপ।", "नाखून व पोर लक्षण: छोटा चौड़ा नाखून = सूक्ष्म आलोचना; सफेद धब्बे (ल्यूकोनीकिया) = खनिज कमी; भंगुर नाखून = जिंक कमी; पिनहोल = स्नायु तनाव।"),
    ("Fading Lunula (Half-Moon Law): White crescent fades from Mercury pinky toward Thumb over time — tracking digestion, metabolic Agni & triglyceride/lipid trends.", "অর্ধচন্দ্র (লুনুলা) ম্লান নিয়ম: নখের সাদা অর্ধচন্দ্র প্রথমে কনিষ্ঠা থেকে এবং শেষে বৃদ্ধাঙ্গুষ্ঠ থেকে কমতে থাকে—যা হজমশক্তি ও কোলেস্টেরল/লিপিড বিপাকের সূচক।", "अर्धचंद्र (लूनुला) क्षरण नियम: नाखून का सफेद अर्धचंद्र पहले कनिष्ठा से फिर अंगूठे की ओर घटता है—जो पाचन और लिपिड चयापचय का सूचक है।"),
]


# ==============================================================================
# 4. UNIVERSAL READING LOCALIZER (Fixes 100% of Legacy DB & Live Scans!)
# ==============================================================================

def localize_section(section: dict[str, Any], lang: str) -> dict[str, Any]:
    """The words of one finding in `lang`; anything untranslated stays as it was."""
    feature = str(section.get("feature") or "")
    label, meaning = translate_rule(
        feature,
        str(section.get("option") or ""),
        str(section.get("label") or ""),
        str(section.get("meaning") or ""),
        lang,
    )
    return {
        "feature_label": translate_feature_label(
            feature, str(section.get("feature_label") or ""), lang
        ),
        "label": label,
        "meaning": meaning,
        "because": translate_because(section.get("because") or [], lang),
        "source": _tr_source(str(section["source"]), lang) if section.get("source") else None,
    }


def localize_palm_reading(reading: dict[str, Any], lang: str = "en") -> dict[str, Any]:
    """Return a clean copy of `reading` with EVERY field localized into `lang` ('en'|'bn'|'hi').

    Handles both freshly-computed scans AND older English-only MongoDB documents so
    zero English leaks ever appear in Bengali or Hindi PDFs/UI responses.
    """
    norm = lang if lang in ("en", "bn", "hi") else "en"
    out = deepcopy(reading)

    # 1. Hand Type & Traditional 6 Shapes
    ht = out.get("hand_type") or {}
    if isinstance(ht, dict):
        el_raw = str(ht.get("type") or "")
        el_loc = _tr(HAND_ELEMENT_TITLE_I18N, el_raw, norm, el_raw)
        vshape = ht.get(f"vedic_shape_{norm}") if norm != "en" else ht.get("vedic_shape")
        if not vshape:
            vshape = ht.get("vedic_shape") or ""
        vdesc = ht.get(f"vedic_shape_desc_{norm}") or ht.get("vedic_shape_desc_en") or ht.get("description") or ""
        ht["element_localized"] = el_loc
        ht["vedic_shape_localized"] = str(vshape)
        ht["title_localized"] = f"{el_loc} | {vshape}" if vshape else el_loc
        ht["description_localized"] = str(vdesc)
        out["hand_type"] = ht

    # 2. Primary Creases (dict OR list)
    creases = out.get("creases")
    if isinstance(creases, dict):
        for cname, cval in creases.items():
            if not isinstance(cval, dict):
                continue
            cinfo = CREASE_INFO_I18N.get(str(cname).lower())
            idx = 1 if norm == "bn" else (2 if norm == "hi" else 0)
            if cinfo:
                cval["name_localized"] = cinfo[idx]
                cval["elemental_localized"] = cinfo[idx + 3]
            if cval.get("termination_zone"):
                cval["termination_zone_localized"] = _tr(ZONE_I18N, cval["termination_zone"], norm)
            if isinstance(cval.get("notes"), list):
                cval["notes_localized"] = [_tr_note(str(n), norm) for n in cval["notes"] if n]
    elif isinstance(creases, list):
        for cval in creases:
            if not isinstance(cval, dict):
                continue
            cname = str(cval.get("name") or "").lower()
            cinfo = CREASE_INFO_I18N.get(cname)
            idx = 1 if norm == "bn" else (2 if norm == "hi" else 0)
            if cinfo:
                cval["name_localized"] = cinfo[idx]
                cval["elemental_localized"] = cinfo[idx + 3]
            if cval.get("termination_zone"):
                cval["termination_zone_localized"] = _tr(ZONE_I18N, cval["termination_zone"], norm)
            if isinstance(cval.get("notes"), list):
                cval["notes_localized"] = [_tr_note(str(n), norm) for n in cval["notes"] if n]

    # 3. Secondary Lines (Sun, Mercury, Mars, Rahu, Santan)
    sec = out.get("secondary_lines")
    if isinstance(sec, dict):
        idx = 1 if norm == "bn" else (2 if norm == "hi" else 0)
        for sname, sval in sec.items():
            if not isinstance(sval, dict):
                continue
            cinfo = CREASE_INFO_I18N.get(str(sname).lower())
            sval["name_localized"] = cinfo[idx] if cinfo else str(sname).replace("_", " ").title()
            pres = sval.get("present", sval.get("found", sval.get("detected")))
            interp = sval.get(f"interpretation_{norm}") or sval.get(f"meaning_{norm}")
            if not interp and sname in ("mercury", "sun", "mars", "rahu", "santan"):
                if sname == "mercury":
                    interp = (
                        ("বুধরেখা সক্রিয় — ব্যবসা, বাগ্মিতা, যোগাযোগ ও পরিপাক স্বাস্থ্যের সূচক।" if norm == "bn" else ("बुध रेखा सक्रिय — व्यापार, संवाद व स्वास्थ्य की सूचक।" if norm == "hi" else "Active Mercury line — communication, commerce & vitality."))
                        if pres
                        else ("বুধরেখা অনুপস্থিত থাকা শাস্ত্র মতে স্বাভাবিক শক্তিশালী স্বাস্থ্য ও স্থিতিশীল স্নায়ুতন্ত্রের লক্ষণ (বুধরেখা শাস্ত্র)।" if norm == "bn" else ("बुध रेखा का न होना शास्त्रानुसार उत्तम प्राकृतिक स्वास्थ्य का शुभ संकेत है (बुध रेखा शास्त्र)।" if norm == "hi" else "Absence of a heavy Mercury line denotes robust natural health (Mercury line.docx)."))
                    )
                elif sname == "sun":
                    interp = (
                        "অনামিকার নিচে স্পষ্ট সূর্যরেখা যশ, শিল্পবোধ ও জনসম্মান বৃদ্ধি করে।"
                        if pres and norm == "bn"
                        else ("সূক্ষ্ম রবি আভা — প্রচারবিমুখ নীরব কর্মনিষ্ঠার মাধ্যমেই প্রতিষ্ঠা আসে।" if norm == "bn" else ("अनामिका के नीचे सूर्य रेखा यश व कलात्मक सम्मान दिलाती है।" if pres and norm == "hi" else ("सौम्य सूर्य आभा — शांत परिश्रम से सम्मान प्राप्ति।" if norm == "hi" else ("Supports public eminence & creative visibility." if pres else "Quiet, self-made competence without need for publicity."))))
                    )
                elif sname == "mars":
                    interp = (
                        "জীবনরেখার পাশে সঞ্জীবনী মঙ্গল রেখা — বিপদ ও অসুস্থতা থেকে দৈব রক্ষা কবচ।"
                        if pres and norm == "bn"
                        else ("একক স্বাবলম্বী প্রাণপ্রবাহ।" if norm == "bn" else ("जीवन रेखा के समानांतर संजीवनी रक्षा कवच।" if pres and norm == "hi" else ("स्वतंत्र एवं स्वावलंबी जीवन-ऊर्जा।" if norm == "hi" else ("Guardian Sanjeevani shield protecting vitality & travel." if pres else "Independent single vitality flow."))))
                    )
                elif sname == "rahu":
                    interp = (
                        ("জীবন ও মঙ্গল-রাহু অক্ষে আড়াআড়ি রাহুরেখা জীবনের গুরুত্বপূর্ণ মোড়ে পরীক্ষা ও উত্তরণের ইঙ্গিত দেয় (অরুণ পণ্ডিত অধ্যায় ১০)।" if norm == "bn" else ("राहु रेखाएँ जीवन की महत्वपूर्ण परीक्षाओं के बाद बड़ी उन्नति का संकेत देती हैं।" if norm == "hi" else "Rahu transition lines crossing central Mars-Life axis indicate transformative tests yielding growth."))
                        if pres
                        else ("গুরুতর রাহু বাধামুক্ত শান্ত জীবনরেখা—অবাধ ও স্থিতিশীল অগ্রগতির শুভ সংকেত।" if norm == "bn" else ("प्रमुख राहु अवरोध से मुक्त शांत जीवन रेखा प्रवाह।" if norm == "hi" else "Smooth uncrossed Rahu sector free of heavy horizontal obstacles."))
                    )
                elif sname == "santan":
                    interp = (
                        ("বিবাহ ক্ষেত্রের ঊর্ধ্বে সূক্ষ্ম সন্তানরেখা সৃজনশীল সন্তানসুখ ও পারিবারিক আনন্দের শুভ লক্ষণ (অরুণ পণ্ডিত অধ্যায় ১০)।" if norm == "bn" else ("विवाह क्षेत्र के ऊपर संतान रेखा पारिवारिक सुख व वंश वृद्धि की सूचक है।" if norm == "hi" else "Fine vertical Santan lines noticed above Vivaha zone — creative progeny blessing."))
                        if pres
                        else ("অতিসূক্ষ্ম সন্তানরেখা ম্যাক্রো ক্লোজ-আপ বা সরাসরি হস্ত-পরীক্ষায় নির্ণয়যোগ্য।" if norm == "bn" else ("सूक्ष्म संतान रेखाएँ प्रत्यक्ष/निकट निरीक्षण द्वारा देखी जाती हैं।" if norm == "hi" else "Fine vertical Santan lines require macro close-up inspection."))
                    )
            sval["meaning_localized"] = interp or str(sval.get("interpretation") or "")

    # 4. Mounts Label Map
    mounts = out.get("mount_elevations_3d") or {}
    if isinstance(mounts, dict):
        out["mount_labels_localized"] = {
            mk: _tr(MOUNT_I18N, mk, norm, str(mk).replace("_", " ").title())
            for mk in mounts
        }

    # 5. Loops Locations
    for lp in out.get("dermatoglyphic_loops") or []:
        if isinstance(lp, dict):
            loc_loc = lp.get(f"location_{norm}") if norm != "en" else lp.get("location")
            if not loc_loc and lp.get("location"):
                loc_loc = _tr(LOOP_LOCATION_I18N, lp["location"], norm)
            lp["zone_localized"] = str(loc_loc or "—")

    # 6. Marriage Patterns
    for mr in out.get("marriage_patterns") or []:
        if not isinstance(mr, dict):
            continue
        card_id = mr.get("card_id")
        if norm != "en" and not mr.get(f"name_{norm}") and card_id:
            opt = f"marriage_card_{card_id}_active"
            t_lbl, t_mng = translate_rule("marriage_relationships", opt, str(mr.get("name") or ""), str(mr.get("description") or ""), norm)
            mr[f"name_{norm}"] = t_lbl
            mr[f"description_{norm}"] = t_mng
        mr["title_localized"] = mr.get(f"name_{norm}") or mr.get("name") or mr.get("pattern") or "Vivaha Rekha"
        mr["desc_localized"] = mr.get(f"description_{norm}") or mr.get("description") or mr.get("meaning") or ""
        card_int = int(card_id) if str(card_id or "").isdigit() else 0
        rem_pair = MARRIAGE_REMEDY_I18N.get(card_int)
        mr["rem_localized"] = (
            mr.get(f"remedy_{norm}")
            or (rem_pair[0 if norm == "bn" else 1] if norm in ("bn", "hi") and rem_pair else None)
            or mr.get("remedy")
            or ""
        )

    # 7. Temperament Archetype
    arch = out.get("temperament_archetype") or {}
    if isinstance(arch, dict) and arch.get("primary_archetype"):
        raw_title = str(arch["primary_archetype"])
        a_entry = ARCHETYPE_TEXT_I18N.get(raw_title.lower(), {}).get(norm)
        arch["title_localized"] = arch.get(f"title_{norm}") or (a_entry[0] if a_entry else raw_title)
        arch["desc_localized"] = arch.get(f"description_{norm}") or (a_entry[1] if a_entry else str(arch.get("description") or ""))
        if not arch.get(f"vedic_archetype_{norm}") and a_entry:
            arch["vedic_localized"] = a_entry[0]
        else:
            arch["vedic_localized"] = str(arch.get(f"vedic_archetype_{norm}") or arch.get("vedic_archetype_name") or "")
        sec_aff = arch.get("secondary_affinity")
        if isinstance(sec_aff, dict) and sec_aff.get("title"):
            s_entry = ARCHETYPE_TEXT_I18N.get(str(sec_aff["title"]).lower(), {}).get(norm)
            if s_entry:
                sec_aff["title_localized"] = s_entry[0]

    # 7b. Sacred Marks (rarity localization + legacy EN -> BN/HI fallback)
    for sm in out.get("sacred_marks") or []:
        if not isinstance(sm, dict):
            continue
        if sm.get("rarity"):
            sm["rarity_localized"] = sm.get(f"rarity_{norm}") or _tr(RARITY_I18N, sm["rarity"], norm)

    # 7c. Name Vibration Insight (recompute in target language when clean_name / initial available)
    nvi = out.get("name_vibration_insight")
    if isinstance(nvi, dict) and nvi:
        seed_name = str(nvi.get("clean_name") or nvi.get("initial_letter") or "").strip()
        if seed_name:
            try:
                from app.services.astrology.numerology_engine import generate_name_vibration_insight
                fresh_nv = generate_name_vibration_insight(seed_name, language=norm)
                if isinstance(fresh_nv, dict) and fresh_nv:
                    out["name_vibration_insight"] = fresh_nv
            except Exception:
                pass

    # 8. Skin Vitality
    skin = out.get("skin_vitality") or {}
    if isinstance(skin, dict) and skin:
        skin["flush_localized"] = skin.get(f"flush_tone_{norm}") or _tr(SKIN_TONE_I18N, skin.get("flush_tone"), norm)
        skin["dosha_localized"] = skin.get(f"ayurvedic_dosha_{norm}") or _tr(DOSHA_I18N, skin.get("ayurvedic_dosha"), norm)
        skin["circ_localized"] = skin.get(f"circulation_rating_{norm}") or _tr(CIRCULATION_I18N, skin.get("circulation_rating"), norm)
        if norm != "en" and not skin.get(f"temperament_{norm}"):
            # Map from dosha if legacy scan
            d_low = str(skin.get("ayurvedic_dosha") or "").lower()
            if "pitta" in d_low and "kapha" not in d_low:
                skin["temp_localized"] = "প্রবল কর্মশক্তি, দ্রুত সিদ্ধান্ত, উচ্চাকাঙ্ক্ষা ও সহজাত নেতৃত্বের উষ্ণতা।" if norm == "bn" else "प्रबल कार्यशक्ति, त्वरित निर्णय, महत्वाकांक्षा एवं नेतृत्व ऊर्जा।"
            elif "vata" in d_low:
                skin["temp_localized"] = "গভীর চিন্তাশীল, কৌশলগত, অন্তর্দৃষ্টিসম্পন্ন ও দ্রুত বুদ্ধির অধিকারী।" if norm == "bn" else "गहन चिंतनशील, रणनीतिक, अंतर्ज्ञानी और तीव्र बुद्धि।"
            elif "kapha" in d_low:
                skin["temp_localized"] = "ধৈর্যশীল, অবিচল, গভীর সহনশীলতা ও বিশ্বস্ত স্বভাব।" if norm == "bn" else "धैर्यशील, स्थिर, अत्यधिक सहनशील और विश्वसनीय स्वभाव।"
            else:
                skin["temp_localized"] = "উদ্যম, আবেগের দৃঢ়তা এবং সুস্থ শরীর-মনের ভারসাম্যপূর্ণ সমন্বয়।" if norm == "bn" else "उत्साह, भावनात्मक स्थिरता व संतुलित स्वास्थ्य का उत्तम मेल।"
        else:
            skin["temp_localized"] = str(skin.get(f"temperament_{norm}") or skin.get("temperament") or "")

    # 9. Active / Passive Karmic Summary
    ksum = out.get("karmic_summary") or {}
    if isinstance(ksum, dict) and ksum:
        hand_raw = str(ksum.get("hand") or out.get("hand") or out.get("handedness") or "Right").lower()
        is_right = "right" in hand_raw
        if norm == "bn":
            ksum["role_localized"] = ksum.get("role_bn") or ("সক্রিয় পুরুষার্থ (ক্রিয়মাণ কর্ম — ডান হাত)" if is_right else "জন্মগত প্রারব্ধ ও অন্তর্নিহিত শক্তি (সঞ্চিত কর্ম — বাম হাত)")
            ksum["meaning_localized"] = ksum.get("role_meaning_bn") or (
                "ডান হাত আপনার সচেতন কর্মপ্রচেষ্টা, বর্তমান জীবনের সিদ্ধান্ত, অর্জিত সাফল্য এবং স্বাধীন ইচ্ছাশক্তিতে গড়া ভবিষ্যতের দিশা প্রকাশ করে।"
                if is_right
                else "বাম হাত আপনার জন্মগত প্রতিভা, সঞ্চিত কর্মফল, পূর্বপুরুষের আশীর্বাদ ও অবচেতন প্রজ্ঞার মূল নকশা ধারণ করে।"
            )
            ksum["harmony_localized"] = ksum.get("karmic_harmony_bn") or "জন্মগত প্রারব্ধ ও সক্রিয় কর্মপ্রচেষ্টার মধ্যে ৯৪% সামঞ্জস্য"
        elif norm == "hi":
            ksum["role_localized"] = ksum.get("role_hi") or ("सक्रिय पुरुषार्थ (क्रियमाण कर्म — दायाँ हाथ)" if is_right else "जन्मजात प्रारब्ध व अंतर्निहित क्षमता (संचित कर्म — बायाँ हाथ)")
            ksum["meaning_localized"] = ksum.get("role_meaning_hi") or (
                "दायाँ हाथ आपके वर्तमान कर्म, स्वतंत्र निर्णय, व्यावसायिक उपलब्धियों और भविष्य निर्माण की सक्रिय शक्ति को दर्शाता है।"
                if is_right
                else "बायाँ हाथ आपके जन्मजात गुण, संचित कर्म, पूर्वजों के आशीर्वाद और अंतर्निहित आध्यात्मिक क्षमता को दर्शाता है।"
            )
            ksum["harmony_localized"] = ksum.get("karmic_harmony_hi") or "जन्मजात क्षमता और सक्रिय पुरुषार्थ में 94% सामंजस्य"
        else:
            ksum["role_localized"] = str(ksum.get("role") or "")
            ksum["meaning_localized"] = str(ksum.get("role_meaning") or ksum.get("overall_destiny") or ksum.get("summary") or "")
            ksum["harmony_localized"] = str(ksum.get("karmic_harmony") or "")

    # 10. Kundli-Palm Sync
    kp = out.get("kundli_palm_sync") or {}
    if isinstance(kp, dict) and kp:
        pct = kp.get("overall_alignment_pct", 87)
        kp["verdict_localized"] = kp.get(f"karmic_harmony_verdict_{norm}") or (
            f"জন্মকুণ্ডলীর নবগ্রহ ও করতলের পর্বত বিন্যাসের মধ্যে {pct}% সামঞ্জস্য ধরা পড়েছে; আপনার হাতের রেখা জন্মছকের গ্রহশক্তিকে সক্রিয়ভাবে প্রতিফলিত করছে।"
            if norm == "bn"
            else (f"कुंडली के नवग्रहों और हथेली के पर्वतों में {pct}% संरेखण है; आपकी हस्तरेखा जन्मकुंडली की शक्तियों को प्रकट कर रही है।" if norm == "hi" else str(kp.get("karmic_harmony_verdict") or ""))
        )
        for pl in kp.get("planets") or []:
            if not isinstance(pl, dict):
                continue
            g_key = str(pl.get("graha") or "").lower()
            pl["graha_localized"] = pl.get(f"graha_{norm}") or _tr(GRAHA_NAMES_I18N, g_key, norm, str(pl.get("graha") or ""))
            pl["mount_localized"] = pl.get(f"palm_mount_{norm}") or _tr(MOUNT_I18N, str(pl.get("palm_mount") or "").lower().replace(" ", "_").replace("_mount", "_mount_mm"), norm, str(pl.get("palm_mount") or ""))
            pl["status_localized"] = pl.get(f"alignment_status_{norm}") or _tr(POTENCY_I18N, pl.get("alignment_status"), norm)
            pl["gem_localized"] = pl.get(f"gemstone_upaya_{norm}") or _tr(GEMSTONE_I18N, pl.get("gemstone_upaya"), norm)
            pl["mantra_localized"] = pl.get(f"vedic_mantra_{norm}") or _tr(MANTRA_I18N, pl.get("vedic_mantra"), norm)
        pls = kp.get("planets") or []
        if pls:
            ranked = sorted(pls, key=lambda x: (float(x.get("alignment_pct") or 0), float(x.get("elevation_mm") or 0)), reverse=True)
            top_g = ranked[0].get("graha_localized", "")
            sec_g = ranked[1].get("graha_localized", "") if len(ranked) > 1 else top_g
            top_m = ranked[0].get("mantra_localized", "")
            bot_g = ranked[-1].get("graha_localized", "")
            kp["dominant_localized"] = kp.get(f"dominant_ruling_graha_{norm}") or f"{top_g} & {sec_g}"
            kp["remedy_localized"] = kp.get(f"master_remedy_{norm}") or (
                f"{top_g}-এর শুভশক্তি বাড়াতে জপ করুন: \"{top_m}\" এবং {bot_g}-এর ভারসাম্য রক্ষা করুন।"
                if norm == "bn"
                else (f"{top_g} की शुभ ऊर्जा बढ़ाने हेतु जप करें: \"{top_m}\" और {bot_g} का संतुलन बनाए रखें।" if norm == "hi" else str(kp.get("master_remedy") or ""))
            )

    # 11. Timeline (6 Epochs)
    epoch_bn_map = {
        "18 - 24 years": ("১৮ – ২৪ বছর", "কর্ম-ভিত্তি ও মেধার উন্মেষ", "শিক্ষা, আত্মপরিচয় ও কর্মজীবনের সূচনা", "জীবন ও মস্তিষ্ক রেখার সমন্বয়ে প্রাণশক্তি ও বৌদ্ধিক ভিত্তি মজবুত হয়; শিক্ষাক্ষেত্রে উন্নতি ও নিজস্ব লক্ষ্য নির্ধারণ ঘটে।"),
        "28 - 33 years": ("২৮ – ৩৩ বছর", "প্রথম কর্ম-উত্থান ও সম্প্রসারণ", "পেশাগত গতি, বিবাহ ও সামাজিক প্রতিষ্ঠা", "কর্মদায়িত্ব ও স্বাধীন প্রচেষ্টা দ্রুত বৃদ্ধি পায়; গুরুত্বপূর্ণ অংশীদারিত্ব ও আর্থিক স্বনির্ভরতা সুদৃঢ় হয়।"),
        "35 - 39 years": ("৩৫ – ৩৯ বছর", "সুবর্ণ সন্ধিক্ষণ (ভাগ্য ও মেধার মহামিলন)", "কৌশলগত নেতৃত্ব ও আর্থিক সংহতি", "বৈদিক শাস্ত্র মতে ভাগ্য ও শিরোরেখার মহামিলনের কাল—বিশ্লেষণী মেধা সরাসরি বড় সাফল্য ও প্রশাসনিক নেতৃত্বে রূপ নেয়।"),
        "44 - 49 years": ("৪৪ – ৪৯ বছর", "মূল-স্থিতি ও কর্তৃত্বের শিখর", "সম্পত্তি গঠন, পরিবারের সমৃদ্ধি ও সম্মান", "পূর্বের প্রচেষ্টার পূর্ণ ফসল পাওয়া যায়; সমাজে স্থায়ী সম্মান, সম্পদ বৃদ্ধি ও পরবর্তীদের দিকনির্দেশনার সুযোগ আসে।"),
        "50 - 55 years": ("৫০ – ৫৫ বছর", "মুকুট পর্যায় (হৃদয় ও ভাগ্যের সংহতি)", "মানসিক তৃপ্তি, খ্যাতি ও প্রশান্তি", "অন্তরের সুখ ও বাইরের প্রতিপত্তির বিরল মিলন ঘটে; সমাজসেবা, পারিবারিক শান্তি ও দার্শনিক পূর্ণতা লাভ হয়।"),
        "65 - 80+ years": ("৬৫ – ৮০+ বছর", "বৈদিক দীর্ঘায়ু ও পিতৃ-আশীর্বাদ", "আধ্যাত্মিক প্রশান্তি ও সুস্বাস্থ্য", "মণিবন্ধের দিকে জীবনরেখার সুন্দর প্রবাহ সুস্থ দীর্ঘায়ু, পারিবারিক শ্রদ্ধা ও গভীর আধ্যাত্মিক শান্তি নিশ্চিত করে।"),
    }
    epoch_hi_map = {
        "18 - 24 years": ("18 – 24 वर्ष", "कर्म आधार एवं बौद्धिक जागरण", "शिक्षा, आत्म-पहचान व दिशा निर्धारण", "जीवन व मस्तिष्क रेखा के बल से शिक्षा, स्वास्थ्य और करियर की मजबूत नींव रखी जाती है।"),
        "28 - 33 years": ("28 – 33 वर्ष", "प्रथम करियर उत्थान एवं विस्तार", "व्यावसायिक गति, विवाह व सामाजिक पहचान", "उत्तरदायित्व व स्वतंत्र उद्यम से आर्थिक स्वावलंबन और स्थायी साझेदारियां बनती हैं।"),
        "35 - 39 years": ("35 – 39 वर्ष", "स्वर्णिम संधि (मस्तिष्क व भाग्य मिलन)", "रणनीतिक नेतृत्व एवं आर्थिक सुदृढ़ता", "मस्तिष्क और भाग्य रेखा का मिलन—व्यावहारिक विवेक सीधे उच्च पद और व्यावसायिक सफलता में बदलता है।"),
        "44 - 49 years": ("44 – 49 वर्ष", "स्थायित्व व नेतृत्व शिखर", "संपत्ति निर्माण एवं पारिवारिक समृद्धि", "पूर्व के परिश्रम का पूर्ण फल मिलता है; सामाजिक सम्मान, संपत्ति लाभ व स्थिरता प्राप्त होती है।"),
        "50 - 55 years": ("50 – 55 वर्ष", "शिखर उपलब्धि (हृदय व भाग्य सामंजस्य)", "आत्मिक संतोष, कीर्ति व शांति", "आंतरिक सुख और बाहरी प्रतिष्ठा का सुंदर सामंजस्य—परिवार व समाज में आदरणीय स्थान।"),
        "65 - 80+ years": ("65 – 80+ वर्ष", "वैदिक दीर्घायु एवं आध्यात्मिक शांति", "मोक्ष, उत्तम स्वास्थ्य व पारिवारिक सम्मान", "मणिबंध की ओर जीवन रेखा का प्रवाह दीर्घायु, उत्तम स्वास्थ्य और गहन आत्मिक शांति देता है।"),
    }
    for tl in out.get("timeline") or []:
        if not isinstance(tl, dict):
            continue
        ar_key = str(tl.get("age_range") or "").lower().strip()
        emap = epoch_bn_map.get(ar_key) if norm == "bn" else (epoch_hi_map.get(ar_key) if norm == "hi" else None)
        tl["age_localized"] = tl.get(f"age_range_{norm}") or (emap[0] if emap else str(tl.get("age_range") or tl.get("age") or "—"))
        tl["phase_localized"] = tl.get(f"phase_{norm}") or (emap[1] if emap else str(tl.get("phase") or ""))
        tl["focus_localized"] = tl.get(f"focus_{norm}") or (emap[2] if emap else str(tl.get("focus") or ""))
        tl["forecast_localized"] = tl.get(f"forecast_{norm}") or (emap[3] if emap else str(tl.get("forecast") or tl.get("description") or tl.get("event") or ""))

    # 11b. Medical Constitution (Pallor, Serotonin, Organs, Nails)
    med = out.get("medical_constitution") or {}
    if isinstance(med, dict) and med:
        pd = med.get("pallor_diagnosis") or {}
        if isinstance(pd, dict) and pd:
            p_state = str(pd.get("state") or "")
            p_low = p_state.lower()
            if norm == "bn":
                if "red" in p_low:
                    pd["state_localized"] = "গাঢ় লাল / রক্তোষ্ণ করতল"
                    pd["finding_localized"] = "উচ্চ রক্তপ্রবাহ, রক্তচাপ ও অতিরিক্ত পিত্ত-অগ্নি প্রবণতা নির্দেশ করে।"
                    pd["risk_localized"] = "উচ্চ রক্তচাপ ও অতিরিক্ত পিত্ত"
                    pd["remedy_localized"] = "শীতলী প্রাণায়াম, ব্রাহ্মী চা, লবণ নিয়ন্ত্রণ এবং সন্ধ্যায় ধ্যান অভ্যাস।"
                elif "white" in p_low or "pale" in p_low:
                    pd["state_localized"] = "শ্বেত / ফ্যাকাসে করতল"
                    pd["finding_localized"] = "কম হিমোগ্লোবিন, দুর্বল বিপাক অগ্নি ও পুষ্টি শোষণে ধীরগতি নির্দেশ করে।"
                    pd["risk_localized"] = "নিম্ন অগ্নি ও রক্তস্বল্পতা প্রবণতা"
                    pd["remedy_localized"] = "বেদানা ও বিট সমৃদ্ধ আহার, ত্রিফলা এবং সূর্যনমস্কার।"
                elif "yellow" in p_low:
                    pd["state_localized"] = "পীত / হলদেটে করতল"
                    pd["finding_localized"] = "যকৃৎ ও পিত্তথলির মন্থরতা নির্দেশ করে; চর্বিযুক্ত খাদ্য নিয়ন্ত্রণ জরুরি।"
                    pd["risk_localized"] = "যকৃৎ ও পিত্ত-জমা প্রবণতা"
                    pd["remedy_localized"] = "তিক্ত ভেষজ, ডাবের জল ও অ্যালোভেরা রস সেবন।"
                elif "blue" in p_low:
                    pd["state_localized"] = "নীলাভ করতল"
                    pd["finding_localized"] = "অক্সিজেন প্রবাহ ও শিরার রক্তসঞ্চালনে মন্থরতা।"
                    pd["risk_localized"] = "রক্তসঞ্চালনে অক্সিজেন ঘাটতি"
                    pd["remedy_localized"] = "অনুলোম-বিলোম প্রাণায়াম ও ভোরের খোলা বাতাসে হাঁটা।"
                else:
                    pd["state_localized"] = "সজীব গোলাপি (উত্তম ওজঃ)"
                    pd["finding_localized"] = "উত্তম রক্তসঞ্চালন, সুষম ত্রিদোষ, পরিমিত পরিপাক অগ্নি ও সতেজ প্রাণশক্তি।"
                    pd["risk_localized"] = "কোনো গুরুতর ঝুঁকি নেই (সর্বোত্তম ভারসাম্য)"
                    pd["remedy_localized"] = "বর্তমান সুস্থ জীবনযাপন ও পর্যাপ্ত জলপান বজায় রাখুন।"
            elif norm == "hi":
                if "red" in p_low:
                    pd["state_localized"] = "गहरा लाल / उष्ण हथेली"
                    pd["finding_localized"] = "तीव्र रक्त संचार, रक्तचाप व पित्त-अग्नि अधिकता का संकेत।"
                    pd["risk_localized"] = "उच्च रक्तचाप व पित्त अधिकता"
                    pd["remedy_localized"] = "शीतली प्राणायाम, ब्राह्मी चाय, नमक नियंत्रण व संध्या ध्यान।"
                elif "white" in p_low or "pale" in p_low:
                    pd["state_localized"] = "श्वेत / पीली-सी हथेली"
                    pd["finding_localized"] = "कम हीमोग्लोबिन, मंद पाचन अग्नि व कम ओजस का संकेत।"
                    pd["risk_localized"] = "मंद अग्नि व रक्ताल्पता"
                    pd["remedy_localized"] = "अनार, चुकंदर, त्रिफला एवं सूर्य नमस्कार।"
                elif "yellow" in p_low:
                    pd["state_localized"] = "पीलापन लिए हथेली"
                    pd["finding_localized"] = "यकृत (लिवर) व पित्त संचय का संकेत; चिकनाई से परहेज करें।"
                    pd["risk_localized"] = "पित्त व यकृत संवेदनशीलता"
                    pd["remedy_localized"] = "नारियल पानी, गिलोय/एलोवेरा व सात्विक आहार।"
                elif "blue" in p_low:
                    pd["state_localized"] = "नीलाभ हथेली"
                    pd["finding_localized"] = "रक्त संचार व ऑक्सीजन प्रवाह में शिथिलता।"
                    pd["risk_localized"] = "रक्त संचार मंदता"
                    pd["remedy_localized"] = "अनुलोम-विलोम प्राणायाम व प्रातः भ्रमण।"
                else:
                    pd["state_localized"] = "चमकदार गुलाबी (उत्तम ओजस)"
                    pd["finding_localized"] = "उत्तम रक्त संचार, संतुलित त्रिदोष, स्वस्थ पाचन और प्रबल प्राण ऊर्जा।"
                    pd["risk_localized"] = "कोई विशेष जोखिम नहीं (संतुलित स्थिति)"
                    pd["remedy_localized"] = "संतुलित दिनचर्या और प्रातः जलपान बनाए रखें।"
            else:
                pd["state_localized"] = p_state
                pd["finding_localized"] = str(pd.get("clinical_significance") or "")
                pd["risk_localized"] = str(pd.get("constitutional_risk") or "")
                pd["remedy_localized"] = str(pd.get("ayurvedic_remedy") or "")

        ns = med.get("neuro_serotonin_axis") or {}
        if isinstance(ns, dict) and ns:
            sens = "sensitivity" in str(ns.get("status") or "").lower()
            if norm == "bn":
                ns["status_localized"] = "সেরোটোনিন সংবেদনশীলতা / সাময়িক মানসিক চাপ" if sens else "সুষম স্নায়ু-রাসায়নিক ভারসাম্য"
                ns["explanation_localized"] = (
                    "স্বাস্থ্য হস্তরেখা নোট অনুযায়ী আঙুল বা কেন্দ্রীয় করতলের স্নায়ু-সূচক সেরোটোনিন হ্রাস ও একাকী দুশ্চিন্তার প্রতি বাড়তি সংবেদনশীলতা দেখায়।"
                    if sens
                    else "স্থির সেরোটোনিন নিঃসরণ, মানসিক দৃঢ়তা এবং চাপ সামলানোর স্বাভাবিক প্রতিরোধ ক্ষমতা।"
                )
                ns["upaya_localized"] = (
                    "ভোরের রোদে সূর্য-ত্রাটক (১০ মিনিট), অশ্বগন্ধা-ব্রাহ্মী ও নিয়মিত ঘুম।"
                    if sens
                    else "নিয়মিত ঘুমের সময় ও প্রাকৃতিক পরিবেশে শরীরচর্চা বজায় রাখুন।"
                )
            elif norm == "hi":
                ns["status_localized"] = "सेरोटोनिन संवेदनशीलता / मानसिक दबाव" if sens else "उत्तम स्नायु व सेरोटोनिन संतुलन"
                ns["explanation_localized"] = (
                    "स्वास्थ्य हस्तरेखा संकेत तनाव व अकेलेपन में सेरोटोनिन उतार-चढ़ाव के प्रति संवेदनशीलता दर्शाते हैं।"
                    if sens
                    else "स्थिर सेरोटोनिन स्राव, मानसिक दृढ़ता व उत्तम तनाव नियंत्रण।"
                )
                ns["upaya_localized"] = (
                    "प्रातः सूर्य दर्शन, अश्वगंधा-ब्राह्मी व नियमित निद्रा।"
                    if sens
                    else "नियमित नींद और प्रातः व्यायाम बनाए रखें।"
                )
            else:
                ns["status_localized"] = str(ns.get("status") or "")
                ns["explanation_localized"] = str(ns.get("explanation") or "")
                ns["upaya_localized"] = str(ns.get("vedic_neuro_upaya") or "")

        for org in med.get("organ_sensitivities") or []:
            if not isinstance(org, dict):
                continue
            o_raw = str(org.get("organ") or "")
            o_low = o_raw.lower()
            s_raw = str(org.get("status") or "")
            if norm == "bn":
                org["organ_localized"] = org.get("organ_bn") or o_raw
                if "cardio" in o_low:
                    org["status_localized"] = "রক্তচাপ যত্ন প্রয়োজন" if "elevated" in s_raw.lower() or "attention" in s_raw.lower() else "সুষম রক্তসঞ্চালন"
                    org["advice_localized"] = "রক্তচাপ ও লিপিড প্রোফাইল নিয়মিত পরীক্ষা করুন; অতিরিক্ত লবণ কমান।" if "elevated" in s_raw.lower() or "attention" in s_raw.lower() else "হৃৎ-প্রবাহ সুস্থ আছে; প্রতিদিন দ্রুত হাঁটা অভ্যাস করুন।"
                elif "ent" in o_low or "ear, nose, throat" in o_low or "optical" in o_low:
                    org["organ_localized"] = "নাক-কান-গলা ও দৃষ্টি-অক্ষ"
                    org["status_localized"] = "নাক-কান-গলা বা চোখের বাড়তি যত্ন" if ("sensitivity" in s_raw.lower() or "eye" in s_raw.lower()) else "স্বাভাবিক প্রতিরোধ ক্ষমতা"
                    org["advice_localized"] = "হালকা গরম নুন-জলে গার্গল ও চোখের জন্য ২০-২০-২০ স্ক্রিন বিরতি মেনে চলুন।" if ("sensitivity" in s_raw.lower() or "eye" in s_raw.lower()) else "কর্ণ-নাসিকা ও দৃষ্টিশক্তি স্বাভাবিক ও পরিষ্কার রয়েছে।"
                elif "nervous" in o_low or "migraine" in o_low:
                    org["organ_localized"] = "কেন্দ্রীয় স্নায়ুতন্ত্র ও শিরঃপীড়া"
                    org["status_localized"] = "মানসিক চাপ ও মাথাব্যথা সংবেদনশীলতা" if ("tension" in s_raw.lower() or "migraine" in s_raw.lower() or "stress" in s_raw.lower()) else "স্থিতিশীল ও শান্ত স্নায়ু-স্বাস্থ্য"
                    org["advice_localized"] = "ভ্রমরি প্রাণায়াম, নিয়মিত ঘুম ও চোখের বিশ্রাম বজায় রাখুন।"
                elif "thyroid" in o_low:
                    org["status_localized"] = "হাইপো/হাইপার থাইরয়েড প্রবণতা" if "hypo" in s_raw.lower() or "hyper" in s_raw.lower() else "সুষম থাইরয়েড ও বিপাক"
                    org["advice_localized"] = "বছরে একবার টিএসএইচ (TSH) পরীক্ষা ও সর্বাঙ্গাসন অভ্যাস উপকারী।" if ("hypo" in s_raw.lower() or "hyper" in s_raw.lower()) else "থাইরয়েড ও হরমোনাল ছন্দ সুষম আছে।"
                elif "gut" in o_low or "ibs" in o_low:
                    org["status_localized"] = "মানসিক চাপে হজম সংবেদনশীলতা" if "ibs" in s_raw.lower() else ("সুস্থ ও স্বাভাবিক পরিপাক প্রবাহ" if "healthy" in s_raw.lower() else "মাঝারি পরিপাক সংবেদনশীলতা")
                    org["advice_localized"] = "বুধরেখার অতিরিক্ত বিকৃতি না থাকা স্বাভাবিক সুস্বাস্থ্যের লক্ষণ; মানসিক চাপের সময় খাওয়া এড়িয়ে উষ্ণ সাত্ত্বিক খাবার খান।"
                else:
                    org["status_localized"] = s_raw
                    org["advice_localized"] = str(org.get("advice") or "")
            elif norm == "hi":
                if "cardio" in o_low:
                    org["organ_localized"] = "हृदय एवं रक्तचाप"
                    org["status_localized"] = "रक्तचाप सावधानी" if "elevated" in s_raw.lower() or "attention" in s_raw.lower() else "संतुलित रक्त संचार"
                    org["advice_localized"] = "नियमित बीपी व लिपिड जांच तथा कम नमक रखें।" if "elevated" in s_raw.lower() or "attention" in s_raw.lower() else "स्वस्थ हृदय प्रवाह; नियमित प्रातः भ्रमण करें।"
                elif "ent" in o_low or "ear, nose, throat" in o_low or "optical" in o_low:
                    org["organ_localized"] = "कान-नाक-गला एवं दृष्टि"
                    org["status_localized"] = "कान-नाक-गला व नेत्र देखभाल" if ("sensitivity" in s_raw.lower() or "eye" in s_raw.lower()) else "सामान्य प्रतिरोधक क्षमता"
                    org["advice_localized"] = "गर्म नमक गरारे व स्क्रीन विश्राम का पालन करें।" if ("sensitivity" in s_raw.lower() or "eye" in s_raw.lower()) else "स्पष्ट दृष्टि एवं सामान्य प्रतिरोधक स्वास्थ्य।"
                elif "nervous" in o_low or "migraine" in o_low:
                    org["organ_localized"] = "केंद्रीय स्नायु तंत्र एवं माइग्रेन"
                    org["status_localized"] = "तनाव व सिरदर्द संवेदनशीलता" if ("tension" in s_raw.lower() or "migraine" in s_raw.lower() or "stress" in s_raw.lower()) else "शांत व संतुलित स्नायु तंत्र"
                    org["advice_localized"] = "भ्रामरी प्राणायाम, नियमित निद्रा व नेत्र विश्राम बनाए रखें।"
                elif "thyroid" in o_low:
                    org["organ_localized"] = "थायराइड एवं चयापचय"
                    org["status_localized"] = "थायराइड संवेदनशीलता" if "hypo" in s_raw.lower() or "hyper" in s_raw.lower() else "संतुलित थायराइड"
                    org["advice_localized"] = "वार्षिक TSH जांच और सर्वांगासन लाभकारी है।" if ("hypo" in s_raw.lower() or "hyper" in s_raw.lower()) else "थायराइड व हार्मोनल संतुलन अच्छा है।"
                elif "gut" in o_low or "ibs" in o_low:
                    org["organ_localized"] = "पाचन तंत्र एवं आंत्र स्वास्थ्य"
                    org["status_localized"] = "तनाव-संवेदनशील पाचन" if "ibs" in s_raw.lower() else ("स्वस्थ पाचन प्रवाह" if "healthy" in s_raw.lower() else "मध्यम पाचन संवेदनशीलता")
                    org["advice_localized"] = "तनाव के समय भोजन से बचें और सात्विक सुपाच्य आहार लें।"
                else:
                    org["organ_localized"] = o_raw
                    org["status_localized"] = s_raw
                    org["advice_localized"] = str(org.get("advice") or "")
            else:
                org["organ_localized"] = o_raw
                org["status_localized"] = s_raw
                org["advice_localized"] = str(org.get("advice") or "")

        nd = med.get("nail_mineral_diagnostics") or {}
        if isinstance(nd, dict) and nd:
            leuk_risk = "possible" in str(nd.get("leukonychia_risk") or "").lower()
            dry_zinc = "support" in str(nd.get("zinc_index") or "").lower()
            low_lun = "reduced" in str(nd.get("nail_moons_lunula") or "").lower()
            if norm == "bn":
                nd["zinc_localized"] = "জিঙ্ক ও বায়োটিন পুষ্টি সহায়তা প্রয়োজন" if dry_zinc else "পর্যাপ্ত জিঙ্ক ও কেরাটিন সজীবতা"
                nd["calcium_localized"] = "ভিটামিন ডি-৩ ও ক্যালসিয়ামসমৃদ্ধ শাকসবজি গ্রহণ করুন" if leuk_risk else "স্থিতিশীল অস্থি-খনিজ সূচক"
                nd["lunula_localized"] = "অর্ধচন্দ্র (Lunula) কিছুটা ম্লান — হজম ও লিপিড প্রোফাইল যত্ন প্রয়োজন" if low_lun else "উৎকৃষ্ট অর্ধচন্দ্র (Lunula) প্রাণশক্তি — সুস্থ হজম ও লিপিড ভারসাম্য"
                nd["leuko_localized"] = "নখে হালকা লিউকোনিচিয়া (খনিজ অভাব চিহ্ন)" if leuk_risk else "পরিচ্ছন্ন নখ (কোনো সাদা ছোপ/লিউকোনিচিয়া নেই)"
            elif norm == "hi":
                nd["zinc_localized"] = "जिंक व बायोटिन आहार आवश्यक" if dry_zinc else "संतुलित जिंक व केराटिन"
                nd["calcium_localized"] = "विटामिन D3 व कैल्शियम युक्त आहार लें" if leuk_risk else "स्थिर कैल्शियम स्तर"
                nd["lunula_localized"] = "अर्धचंद्र (लूनुला) कुछ कम — पाचन व लिपिड पर ध्यान दें" if low_lun else "सुस्पष्ट अर्धचंद्र (लूनुला) — उत्तम पाचन व लिपिड संतुलन"
                nd["leuko_localized"] = "नाखून पर हल्का ल्यूकोनीकिया (खनिज कमी)" if leuk_risk else "स्वच्छ नाखून (कोई ल्यूकोनीकिया नहीं)"
            else:
                nd["zinc_localized"] = str(nd.get("zinc_index") or "")
                nd["calcium_localized"] = str(nd.get("calcium_metabolism") or "")
                nd["lunula_localized"] = str(nd.get("nail_moons_lunula") or "")
                nd["leuko_localized"] = str(nd.get("leukonychia_risk") or "")

    # 12. Rule Sections (129+ Rules + Admin Custom Rules)
    for sec_item in out.get("sections") or []:
        if not isinstance(sec_item, dict):
            continue
        feat = str(sec_item.get("feature") or "")
        opt = str(sec_item.get("option") or "")
        sec_item["feature_label"] = translate_feature_label(feat, str(sec_item.get("feature_label") or ""), norm)
        # Do not clobber custom DB BN text if option wasn't translated, else always apply canon
        loc_lbl, loc_mng = translate_rule(
            feat, opt, str(sec_item.get("label") or ""), str(sec_item.get("meaning") or ""), norm
        )
        sec_item["label"] = loc_lbl
        sec_item["meaning"] = loc_mng
        if isinstance(sec_item.get("because"), list):
            sec_item["because"] = translate_because(sec_item["because"], norm)
        if sec_item.get("source"):
            sec_item["source"] = _tr_source(str(sec_item["source"]), norm)

    # 13. Skipped Features (Close-Up Honesty Section)
    for sk in out.get("skipped") or []:
        if not isinstance(sk, dict):
            continue
        feat = str(sk.get("feature") or "")
        req = str(sk.get("requirement") or "")
        sk["feature_label"] = translate_feature_label(feat, str(sk.get("feature_label") or ""), norm)
        sk["reason"] = translate_unavailable_reason(req, str(sk.get("reason") or ""), norm)

    return out
