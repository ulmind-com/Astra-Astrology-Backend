"""What each face measurement is called, in plain words (English, Bengali, Hindi)."""

from __future__ import annotations

MEASURE_NAMES: dict[str, tuple[str, str, str]] = {
    "wh_ratio": ("Face width against height", "মুখের উচ্চতার তুলনায় চওড়া", "चेहरे की ऊँचाई के मुकाबले चौड़ाई"),
    "jaw_cheek": ("Jaw against cheekbones", "গালের হাড়ের তুলনায় চোয়াল", "गाल की हड्डी के मुकाबले जबड़ा"),
    "brow_cheek": ("Forehead width against cheekbones", "গালের হাড়ের তুলনায় কপালের চওড়া", "गाल की हड्डी के मुकाबले माथे की चौड़ाई"),
    "forehead_h": ("Forehead height", "কপালের উচ্চতা", "माथे की ऊँचाई"),
    "eye_open": ("How open the eyes are", "চোখ কতটা খোলা", "आँखें कितनी खुली हैं"),
    "eye_size": ("Eye size", "চোখের আকার", "आँखों का आकार"),
    "eye_gap": ("Gap between the eyes", "দুই চোখের ফাঁক", "आँखों के बीच की दूरी"),
    "eye_tilt": ("Tilt of the eyes", "চোখের ঢাল", "आँखों का झुकाव"),
    "eye_asym": ("Difference between the two eyes", "দুই চোখের তফাত", "दोनों आँखों का अंतर"),
    "brow_thick": ("Eyebrow thickness", "ভ্রুর ঘনত্ব", "भौंहों की मोटाई"),
    "brow_arch": ("Eyebrow arch", "ভ্রুর বাঁক", "भौंहों का घुमाव"),
    "brow_gap": ("Gap between the eyebrows", "দুই ভ্রুর ফাঁক", "भौंहों के बीच की दूरी"),
    "brow_len": ("Eyebrow length", "ভ্রুর দৈর্ঘ্য", "भौंहों की लंबाई"),
    "nose_w": ("Nose width", "নাকের চওড়া", "नाक की चौड़ाई"),
    "nose_len": ("Nose length", "নাকের দৈর্ঘ্য", "नाक की लंबाई"),
    "nostril": ("Nostril width", "নাসারন্ধ্রের চওড়া", "नथुनों की चौड़ाई"),
    "nose_dev": ("Nose off the centre line", "মাঝরেখা থেকে নাকের সরে থাকা", "मध्य रेखा से नाक का हटाव"),
    "lip_thick": ("Lip thickness", "ঠোঁটের পুরুত্ব", "होंठों की मोटाई"),
    "mouth_w": ("Mouth width", "মুখগহ্বরের চওড়া", "मुँह की चौड़ाई"),
    "lip_corner": ("Lift of the mouth corners", "ঠোঁটের কোণের ওঠা", "होंठों के कोनों का उठाव"),
    "lip_asym": ("Difference between the mouth corners", "ঠোঁটের দুই কোণের তফাত", "होंठों के दोनों कोनों का अंतर"),
    "chin_h": ("Chin height", "চিবুকের উচ্চতা", "ठोड़ी की ऊँचाई"),
    "cheek_full": ("Fullness of the lower cheeks", "নিচের গালের ভরাট ভাব", "निचले गालों का भराव"),
    "forehead_inclination_3d": ("Slope of the forehead", "কপালের ঢাল", "माथे का ढलान"),
    "nose_projection_3d": ("How far the nose stands out", "নাক কতটা এগিয়ে", "नाक कितनी आगे है"),
    "cheek_prominence_3d": ("How far the cheeks stand out", "গাল কতটা এগিয়ে", "गाल कितने आगे हैं"),
    "chin_projection_3d": ("How far the chin stands out", "চিবুক কতটা এগিয়ে", "ठोड़ी कितनी आगे है"),
    "volumetric_convexity_3d": ("Curve of the profile", "পাশ থেকে মুখের বাঁক", "बगल से चेहरे का घुमाव"),
    "forehead_lines": ("Number of forehead lines", "কপালের রেখার সংখ্যা", "माथे की रेखाओं की संख्या"),
    "forehead_lines_depth": ("Depth of the forehead lines", "কপালের রেখার গভীরতা", "माथे की रेखाओं की गहराई"),
    "forehead_lines_continuous": ("Unbroken forehead lines", "কপালের অখণ্ড রেখা", "माथे की अखंड रेखाएँ"),
}


def measure_names(key: str) -> dict[str, str]:
    names = MEASURE_NAMES.get(key)
    return dict(zip(("name_en", "name_bn", "name_hi"), names)) if names else {}
