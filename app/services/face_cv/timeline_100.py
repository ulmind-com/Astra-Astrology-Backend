"""Life by age on the face: seven regions, as the client's course divides it.

Each age belongs to one region. When the region was seen in the person's own
photo its state (clear, normal, needs care) speaks; otherwise only the theme of
the region is given. `norm_x`/`norm_y` place the age on a schematic face.
"""

from __future__ import annotations

from typing import Any

from app.data.face_course_photo import AGE_REGIONS, Tri
from app.data.face_detail_maps import AGE_TEXT

_SPANS = {rid: (span, name, theme) for rid, span, name, theme, _ in AGE_REGIONS if span}

# region -> (older clients' zone key, planets, top y, bottom y)
_PLACE: dict[str, tuple[str, Tri, float, float]] = {
    "r1": ("forehead", ("Sun and Jupiter", "সূর্য ও বৃহস্পতি", "सूर्य और बृहस्पति"), 0.13, 0.20),
    "r2": ("forehead", ("Sun and Jupiter", "সূর্য ও বৃহস্পতি", "सूर्य और बृहस्पति"), 0.21, 0.27),
    "r3": ("eyebrows_eyes", ("Mars and Mercury", "মঙ্গল ও বুধ", "मंगल और बुध"), 0.28, 0.36),
    "r4": ("nose_cheeks", ("Mars and Mercury", "মঙ্গল ও বুধ", "मंगल और बुध"), 0.40, 0.60),
    "r7": ("chin_jaw", ("Venus and Saturn", "শুক্র ও শনি", "शुक्र और शनि"), 0.80, 0.92),
}

# What the first, middle and last part of a phase asks for.
_PART: tuple[Tri, Tri, Tri] = (
    (
        "You are at the start of this phase: set the direction and learn from those ahead of you.",
        "এই পর্যায়ের শুরু: দিক ঠিক করুন, এগিয়ে থাকা মানুষদের কাছে শিখুন।",
        "इस चरण की शुरुआत: दिशा तय करें और आगे चल रहे लोगों से सीखें।",
    ),
    (
        "You are in the middle of this phase: keep a steady pace and finish what is begun.",
        "এই পর্যায়ের মাঝামাঝি: স্থির গতি রাখুন, শুরু করা কাজ শেষ করুন।",
        "इस चरण का मध्य: स्थिर गति रखें और शुरू किया काम पूरा करें।",
    ),
    (
        "You are in the last part of this phase: gather its results and prepare for the next one.",
        "এই পর্যায়ের শেষ ভাগ: ফল গুছিয়ে নিন, পরের পর্যায়ের জন্য তৈরি হোন।",
        "इस चरण का अंतिम भाग: फल समेटें और अगले चरण की तैयारी करें।",
    ),
)


_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def region_for_age(age: int) -> str:
    return next((r for r, (span, _, _) in _SPANS.items() if span[0] <= age <= span[1]), "r7")


def get_timeline_forecast_for_age(
    age: int,
    measurements: dict[str, float] | None = None,
    gender: str = "male",
    insights: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The phase of life an age falls in, and what this face shows for it.

    `measurements` and `gender` are accepted for older callers; the course's
    age regions are the same for everyone.
    """
    age = max(1, min(100, int(age)))
    region = region_for_age(age)
    (start, end), name, theme = _SPANS[region]
    zone_key, planets, y0, y1 = _PLACE[region]
    progress = (age - start) / max(1, end - start)
    part = _PART[min(2, int(progress * 3))]
    state = next(
        (a["state"] for a in (insights or {}).get("ages") or [] if a["id"] == region), None
    )

    out: dict[str, Any] = {
        "age": age,
        "region": region,
        "zone_key": zone_key,
        "from_age": start,
        "to_age": end,
        "state": state,
        "governor_planet": planets[0],
        "norm_x": 0.5,
        "norm_y": round(y0 + progress * (y1 - y0), 4),
    }
    lead = (
        f"Age {age} belongs to this part of the face: {theme[0]}.",
        f"{str(age).translate(_BN_DIGITS)} বছর বয়স মুখের এই অংশের: {theme[1]}।",
        f"{age} वर्ष की आयु चेहरे के इस भाग की है: {theme[2]}।",
    )
    for i, lang in enumerate(("en", "bn", "hi")):
        out[f"epoch_name_{lang}"] = name[i]
        out[f"governor_{lang}"] = planets[i]
        out[f"focus_{lang}"] = theme[i][:1].upper() + theme[i][1:]
        sentences = [lead[i], AGE_TEXT[region][state][i] if state else "", part[i]]
        out[f"prediction_{lang}"] = " ".join(x for x in sentences if x)
    return out
