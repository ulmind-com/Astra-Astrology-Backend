"""Complete trilingual (EN / BN / HI) Palmistry dictionary, client-resource canon reference blocks,
and universal reading localizer for live scans & legacy MongoDB snapshots.
"""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from app.data import palm_insights_i18n as insights
from app.data import palm_rules_extra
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
    "do not wear (badhak planet)": ("Do not wear (Badhak planet)", "পরবেন না (বাধক গ্রহ)", "न पहनें (बाधक ग्रह)"),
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


_CARD_OF_IMAGE = {f"img_{2729 - card}": card for card in range(1, 12)} | {"img_2729": 12}
_CARD_RE = re.compile(r"img_27(?:1[89]|2\d)", re.IGNORECASE)
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _tr_source(src: str, lang: str) -> str:
    """Name the reference a finding rests on, never the file it was kept in."""
    if not src:
        return src
    idx = {"en": 0, "bn": 1}.get(lang, 2)
    parts = [p.strip() for p in src.split(";")]
    mapped = []
    for p in parts:
        cards = [_CARD_OF_IMAGE[name.lower()] for name in _CARD_RE.findall(p)]
        if cards:
            numbers = " – ".join(str(card) for card in sorted(cards))
            words = ("Vivaha Card", "বিবাহ কার্ড", "विवाह कार्ड")
            mapped.append(f"{words[idx]} {numbers.translate(_BN_DIGITS) if lang == 'bn' else numbers}")
            continue
        if lang == "en":
            mapped.append(re.sub(r"\.docx( \(1\))?", "", p))
            continue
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
    return ("; " if lang == "en" else " | ").join(mapped)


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
    out = add_palm_translations(deepcopy(reading))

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

    def pick(item: dict[str, Any], *fields: str) -> str:
        """The first of `fields` that is filled, in the reader's language."""
        for field in fields:
            value = item.get(f"{field}_{norm}") or item.get(field)
            if value:
                return str(value)
        return ""

    # 2. Primary creases (a dict in the database, a list in an API response)
    creases = out.get("creases") or {}
    named = creases.items() if isinstance(creases, dict) else ((c.get("name"), c) for c in creases)
    idx = {"en": 0, "bn": 1, "hi": 2}[norm]
    for cname, cval in named:
        cinfo = CREASE_INFO_I18N.get(str(cname).lower())
        if cinfo:
            cval["name_localized"] = cinfo[idx]
            cval["elemental_localized"] = cinfo[idx + 3]
        cval["termination_zone_localized"] = pick(cval, "termination_zone")
        cval["notes_localized"] = cval.get(f"notes_{norm}") or cval.get("notes") or []

    # 3. Secondary lines
    for sname, sval in (out.get("secondary_lines") or {}).items():
        cinfo = CREASE_INFO_I18N.get(str(sname).lower())
        sval["name_localized"] = cinfo[idx] if cinfo else str(sname).replace("_", " ").title()
        sval["meaning_localized"] = pick(sval, "interpretation", "meaning") or " ".join(
            sval.get(f"notes_{norm}") or sval.get("notes") or []
        )

    # 4. Mounts label map
    out["mount_labels_localized"] = {
        mk: _tr(MOUNT_I18N, mk, norm, str(mk).replace("_", " ").title())
        for mk in out.get("mount_elevations_3d") or {}
    }

    # 5. Marks, loops, marriage lines
    for sm in out.get("sacred_marks") or []:
        sm["rarity_localized"] = pick(sm, "rarity")
    for lp in out.get("dermatoglyphic_loops") or []:
        lp["zone_localized"] = pick(lp, "location") or "—"
    for mr in out.get("marriage_patterns") or []:
        mr["title_localized"] = pick(mr, "name")
        mr["desc_localized"] = pick(mr, "description", "meaning")
        mr["rem_localized"] = pick(mr, "remedy")

    # 6. Temperament
    arch = out.get("temperament_archetype") or {}
    if arch:
        arch["title_localized"] = pick(arch, "primary_archetype")
        arch["desc_localized"] = pick(arch, "description")
        arch["vedic_localized"] = pick(arch, "vedic_archetype_name")
        if arch.get("secondary_affinity"):
            affinity = arch["secondary_affinity"]
            affinity["title_localized"] = pick(affinity, "title")

    # 7. Name reading
    insight = out.get("name_vibration_insight") or {}
    for field in list(insight):
        if not field.endswith(_SUFFIXES):
            insight[field] = insight.get(f"{field}_{norm}") or insight[field]

    # 8. Skin and the two hands
    skin = out.get("skin_vitality") or {}
    if skin:
        skin["flush_localized"] = pick(skin, "flush_tone")
        skin["dosha_localized"] = pick(skin, "ayurvedic_dosha")
        skin["circ_localized"] = pick(skin, "circulation_rating")
        skin["temp_localized"] = pick(skin, "temperament")
    ksum = out.get("karmic_summary") or {}
    if ksum:
        ksum["role_localized"] = pick(ksum, "role")
        ksum["meaning_localized"] = pick(ksum, "role_meaning", "overall_destiny", "summary")
        ksum["harmony_localized"] = pick(ksum, "karmic_harmony")

    # 9. Kundli and palm
    kp = out.get("kundli_palm_sync") or {}
    if kp:
        kp["verdict_localized"] = pick(kp, "karmic_harmony_verdict")
        kp["dominant_localized"] = pick(kp, "dominant_ruling_graha")
        kp["remedy_localized"] = pick(kp, "master_remedy")
        for pl in kp.get("planets") or []:
            pl["graha_localized"] = pick(pl, "graha")
            pl["mount_localized"] = pick(pl, "palm_mount")
            pl["status_localized"] = pick(pl, "alignment_status")
            pl["gem_localized"] = pick(pl, "gemstone_upaya")
            pl["mantra_localized"] = pick(pl, "vedic_mantra")

    # 10. Life stages
    for tl in out.get("timeline") or []:
        tl["age_localized"] = pick(tl, "age_range", "age") or "—"
        tl["phase_localized"] = pick(tl, "phase")
        tl["focus_localized"] = pick(tl, "focus")
        tl["forecast_localized"] = pick(tl, "forecast", "description", "event")

    # 11. Health
    med = out.get("medical_constitution") or {}
    pd = med.get("pallor_diagnosis") or {}
    if pd:
        pd["state_localized"] = pick(pd, "state")
        pd["finding_localized"] = pick(pd, "clinical_significance")
        pd["risk_localized"] = pick(pd, "constitutional_risk")
        pd["remedy_localized"] = pick(pd, "ayurvedic_remedy")
    ns = med.get("neuro_serotonin_axis") or {}
    if ns:
        ns["status_localized"] = pick(ns, "status")
        ns["explanation_localized"] = pick(ns, "explanation")
        ns["upaya_localized"] = pick(ns, "vedic_neuro_upaya")
    for org in med.get("organ_sensitivities") or []:
        for field in ("organ", "status", "advice"):
            org[f"{field}_localized"] = pick(org, field)
    nd = med.get("nail_mineral_diagnostics") or {}
    if nd:
        nd["zinc_localized"] = pick(nd, "zinc_index")
        nd["calcium_localized"] = pick(nd, "calcium_metabolism")
        nd["lunula_localized"] = pick(nd, "nail_moons_lunula")
        nd["leuko_localized"] = pick(nd, "leukonychia_risk")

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


# ---------------------------------------------------------------------------
# Every engine text in Bengali and Hindi, beside the English
# ---------------------------------------------------------------------------

#: Parts of a scan whose texts the engine writes in English.
_TRANSLATED_GROUPS = (
    "hand_type",
    "creases",
    "quality_checks",
    "secondary_lines",
    "sacred_marks",
    "timeline",
    "skin_vitality",
    "karmic_summary",
    "dermatoglyphic_loops",
    "marriage_patterns",
    "temperament_archetype",
    "medical_constitution",
    "kundli_palm_sync",
    "fingers_thumb_analysis",
    "timeline_1year_summary",
    "dual_hand_synastry",
    "name_vibration_insight",
    "height_prediction",
    "foreign_travel",
)

#: Fields whose values have a table of their own.
_FIELD_TABLES: dict[str, dict[str, tuple[str, str, str]]] = {
    "rarity": RARITY_I18N,
    "alignment_status": POTENCY_I18N,
    "manifestation_potency": POTENCY_I18N,
    "gemstone_upaya": GEMSTONE_I18N,
    "vedic_mantra": MANTRA_I18N,
    "flush_tone": SKIN_TONE_I18N,
    "ayurvedic_dosha": DOSHA_I18N,
    "circulation_rating": CIRCULATION_I18N,
    "location": LOOP_LOCATION_I18N,
    "termination_zone": ZONE_I18N,
}

_PATTERNS = [(re.compile(rx, re.DOTALL), bn, hi) for rx, bn, hi in insights.PATTERNS]
_SOURCE_PREFIX = re.compile(insights.SOURCE_PREFIX)
_MISSED_LINES = re.compile(r"These creases could not be read clearly from this photo: (.+?)\. Rules.*", re.DOTALL)
_LATIN_BRACKET = re.compile(r"\s*[(\[]([^()\[\]]*)[)\]]")
_INDIC = re.compile("[\u0900-\u09ff]")
_LATIN_WORD = re.compile("[A-Za-z]{2,}")
_SUFFIXES = ("_en", "_bn", "_hi")
_NEEDS_ATTENTION = re.compile(r"caution|attention|sensitiv|hypo|hyper|elevated", re.IGNORECASE)


def drop_english_brackets(text: str) -> str:
    """Take an English gloss such as "(Lunula)" out of a Bengali or Hindi sentence."""

    def keep(match: re.Match[str]) -> str:
        inner = match.group(1)
        return "" if _LATIN_WORD.search(inner) and not _INDIC.search(inner) else match.group(0)

    return _LATIN_BRACKET.sub(keep, text).strip()


def _local_units(text: str, lang: str) -> str:
    """Feet, inches, centimetres and engine sizes in the reader's script."""
    foot, inch, cm = ("ফুট", "ইঞ্চি", "সেমি") if lang == "bn" else ("फुट", "इंच", "सेमी")
    text = re.sub(r"(\d+)\s*ft\s*(\d+)\s*(?:\"|in\b)", rf"\1 {foot} \2 {inch}", text)
    text = re.sub(r"(?<=\d)\s*cm\b", f" {cm}", text)
    text = re.sub(r"(?<=\d)cc\b", " সিসি" if lang == "bn" else " सीसी", text)
    return text.replace("Lunula ", "").replace("ATM/ID", "এটিএম/আইডি" if lang == "bn" else "एटीएम/आईडी")


def _plain_english(text: str) -> str:
    return insights.ENGLISH.get(text) or _SOURCE_PREFIX.sub("", text)


def _translate_zone(zone: str) -> tuple[str, str] | None:
    height, _, mount = zone.lower().partition(" ")
    names = MOUNT_I18N.get(f"{mount}_mount_mm")
    names = names and tuple(name.split(" (")[0] for name in names)
    places = {
        "upper": ("{}ের উপরের অংশ", "{} का ऊपरी भाग"),
        "lower": ("{}ের নিচের অংশ", "{} का निचला भाग"),
        "below": ("{}ের নিচে", "{} के नीचे"),
    }.get(height)
    return (places[0].format(names[1]), places[1].format(names[2])) if names and places else None


def _bn_of(word: str) -> str:
    """The Bengali "of" ending: শনির, but চন্দ্রের."""
    return "র" if word[-1] in "ািীুূেো" else "ের"


def _translate_planets(field: str, text: str) -> tuple[str, str] | None:
    """The two Kundli lines that name planets inside a sentence."""

    def pair(english: str) -> tuple[str, str] | None:
        return insights.TEXT.get(english.split(" (")[0].strip())

    if field == "dominant_ruling_graha":
        found = [pair(part) for part in text.split(" & ")]
        if all(found):
            return " ও ".join(f[0] for f in found if f), " और ".join(f[1] for f in found if f)
    match = re.fullmatch(r"Strengthen (.+?) via (.+) and align (.+?) balance cleanly\.?", text)
    if match:
        strong, mantra, weak = pair(match[1]), MANTRA_I18N.get(match[2].lower()), pair(match[3])
        if strong and mantra and weak:
            return (
                f"“{mantra[1]}” জপ করে {strong[0]}কে বলবান করুন এবং {weak[0]}{_bn_of(weak[0])} ভারসাম্য রাখুন।",
                f"“{mantra[2]}” का जप कर {strong[1]} को बलवान करें और {weak[1]} का संतुलन रखें।",
            )
    return None


def _translate_message(text: str) -> tuple[str, str] | None:
    """A photo message, which may be several known sentences joined together."""
    missed = _MISSED_LINES.fullmatch(text)
    if missed:
        lines = [CREASE_INFO_I18N.get(name.strip().lower()) for name in missed[1].split(",")]
        if all(lines):
            bn, hi = (", ".join(line[i] for line in lines if line) for i in (1, 2))
            return (
                f"এই ছবিতে যে রেখাগুলো স্পষ্ট পড়া যায়নি: {bn}। আন্দাজ না করে এগুলোর উপর নির্ভরশীল ফল বাদ রাখা হয়েছে।",
                f"इस फ़ोटो में ये रेखाएँ साफ नहीं पढ़ी जा सकीं: {hi}। अंदाज़ा लगाने के बजाय इन पर निर्भर परिणाम छोड़ दिए गए हैं।",
            )
    bn = hi = text
    for sentence, words in insights.TEXT.items():
        if len(sentence) > 25 and sentence in text:
            bn, hi = bn.replace(sentence, words[0]), hi.replace(sentence, words[1])
    return None if _LATIN_WORD.search(bn) or bn == text else (bn, hi)


def translate_palm_text(field: str, text: str) -> tuple[str, str] | None:
    """(Bengali, Hindi) for one engine text, or None when it has no translation."""
    table = _FIELD_TABLES.get(field)
    if table and (entry := table.get(text.strip().lower())):
        return entry[1], entry[2]
    if field == "termination_zone":
        return _translate_zone(text)
    if field in ("source", "image_ref"):
        bn, hi = _tr_source(text, "bn"), _tr_source(text, "hi")
        return None if _LATIN_WORD.search(bn) else (bn, hi)
    if field == "type":  # a code the apps switch on; they name it themselves
        return None
    if found := insights.TEXT.get(text) or insights.TEXT.get(_plain_english(text)):
        return found
    for pattern, bn, hi in _PATTERNS:
        if match := pattern.fullmatch(text):
            return bn.format(*match.groups()), hi.format(*match.groups())
    return _translate_planets(field, text) or _translate_message(text)


def _translate_dict(data: dict[str, Any]) -> None:
    for field, value in list(data.items()):
        if field.endswith(_SUFFIXES):
            if not field.endswith("_en"):
                if isinstance(value, str):
                    data[field] = _local_units(drop_english_brackets(value), field[-2:])
                elif isinstance(value, list):
                    data[field] = [
                        drop_english_brackets(v) if isinstance(v, str) else v for v in value
                    ]
            continue
        if isinstance(value, str) and value:
            if field.startswith("height_range"):
                found = _local_units(value, "bn"), _local_units(value, "hi")
            else:
                found = translate_palm_text(field, value)
            if found:
                data[f"{field}_bn"], data[f"{field}_hi"] = found
            if field in ("source", "image_ref"):
                data[field] = _tr_source(value, "en")
            else:
                data[field] = _plain_english(value)
        elif isinstance(value, list) and value and all(isinstance(v, str) for v in value):
            translated = [translate_palm_text(field, v) for v in value]
            if all(translated):
                data[f"{field}_bn"] = [t[0] for t in translated if t]
                data[f"{field}_hi"] = [t[1] for t in translated if t]
        else:
            _translate_node(value)


def _translate_node(node: Any) -> None:
    if isinstance(node, dict):
        _translate_dict(node)
    elif isinstance(node, list):
        for item in node:
            if isinstance(item, (dict, list)):
                _translate_node(item)


def _name_insight(insight: dict[str, Any]) -> None:
    """Hold the name reading in all three languages, whichever it was made in."""
    from app.services.astrology.numerology_engine import generate_name_vibration_insight

    seed = str(insight.get("clean_name") or insight.get("initial_letter") or "").strip()
    if not seed:
        return
    for lang in ("en", "bn", "hi"):
        for field, value in generate_name_vibration_insight(seed, language=lang).items():
            if isinstance(value, str) and field in insight and field not in ("clean_name", "initial_letter"):
                insight[f"{field}_{lang}"] = value


def add_palm_translations(reading: dict[str, Any]) -> dict[str, Any]:
    """A copy of `reading` where every engine text `x` also has `x_bn` and `x_hi`.

    Works on a fresh scan and on a reading saved before translations existed.
    """
    out = dict(reading)
    insight = out.get("name_vibration_insight")
    for group in _TRANSLATED_GROUPS:
        if out.get(group):
            out[group] = deepcopy(out[group])
    if isinstance(insight, dict) and insight:
        _name_insight(out["name_vibration_insight"])
    for group in _TRANSLATED_GROUPS:
        if out.get(group):
            _translate_node(out[group])

    for mark in out.get("sacred_marks") or []:
        for lang in ("bn", "hi"):
            if mark.get("significance") and mark.get(f"meaning_{lang}"):
                mark[f"significance_{lang}"] = mark[f"meaning_{lang}"]
    for organ in (out.get("medical_constitution") or {}).get("organ_sensitivities") or []:
        organ["needs_attention"] = bool(_NEEDS_ATTENTION.search(str(organ.get("status") or "")))

    for skipped in out.get("skipped") or []:
        for lang in ("bn", "hi"):
            label = translate_feature_label(str(skipped.get("feature") or ""), "", lang)
            reason = translate_unavailable_reason(str(skipped.get("requirement") or ""), "", lang)
            for field, words in (("feature_label", label), ("reason", reason)):
                if _INDIC.search(words):
                    skipped[f"{field}_{lang}"] = words

    if out.get("message") and (found := translate_palm_text("message", str(out["message"]))):
        out["message_bn"], out["message_hi"] = found
    warnings = [str(w) for w in out.get("warnings") or []]
    if warnings:
        found_all = [translate_palm_text("warnings", w) for w in warnings]
        out["warnings_bn"] = [f[0] for f in found_all if f]
        out["warnings_hi"] = [f[1] for f in found_all if f]
    if out.get("measurements"):
        out["measurement_labels"] = palm_measurement_labels(out)
    return out


_LINE_PARTS = {
    "found": ("seen", "দেখা গেছে", "दिखी"),
    "contrast": ("clarity", "স্পষ্টতা", "स्पष्टता"),
    "length": ("length", "দৈর্ঘ্য", "लंबाई"),
}


def palm_measurement_labels(reading: dict[str, Any]) -> dict[str, dict[str, str]]:
    """What to call each measured number, and any value that is a word, per language."""
    named: dict[str, tuple[str, str, str]] = {}
    for group, prefix in (("sacred_marks", "mark_"), ("dermatoglyphic_loops", "loop_")):
        for item in reading.get(group) or []:
            name = str(item.get("name") or "")
            named[prefix + str(item.get("id"))] = (
                name,
                str(item.get("name_bn") or name),
                str(item.get("name_hi") or name),
            )
    for line in ("sun", "mercury", "mars", "rahu", "santan"):
        info = CREASE_INFO_I18N[line]
        for part, words in _LINE_PARTS.items():
            named[f"{line}_{part}"] = tuple(f"{info[i]}: {words[i]}" for i in range(3))  # type: ignore[assignment]

    out: dict[str, dict[str, str]] = {}
    for key, value in (reading.get("measurements") or {}).items():
        names = insights.METRIC_LABELS.get(key) or named.get(key)
        if key.startswith("marriage_card_"):
            card = key.rsplit("_", 1)[1]
            names = (f"Marriage card {card}", f"বিবাহ কার্ড {card.translate(_BN_DIGITS)}", f"विवाह कार्ड {card}")
        if not names:
            continue
        out[key] = dict(zip(("en", "bn", "hi"), names, strict=True))
        words = palm_rules_extra.VALUE_WORDS.get(str(value))
        if words:
            out[key] |= dict(zip(("value_en", "value_bn", "value_hi"), words, strict=True))
    return out
