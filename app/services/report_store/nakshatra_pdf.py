"""The birth star report as an A4 PDF (EN/BN/HI): the star, its days, its people and its periods."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pymupdf

from app.services.astrology import kp_words
from app.services.astrology.gochar import SIGNS_BN, SIGNS_EN, SIGNS_HI
from app.services.report_store.dasha_pdf import span_text
from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    kv_box,
    local_times,
    norm_lang,
    safe_esc,
    t3,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, table, today

_AYANAMSAS = {
    "Lahiri": ("Lahiri", "লাহিড়ী", "लाहिरी"),
    "Raman": ("Raman", "রমন", "रमन"),
    "Krishnamurti": ("KP", "কেপি", "केपी"),
    "Yukteshwar": ("Yukteshwar", "যুক্তেশ্বর", "युक्तेश्वर"),
    "Surya": ("Surya Siddhanta", "সূর্য সিদ্ধান্ত", "सूर्य सिद्धांत"),
    "Pushya": ("True Pushya", "পুষ্য", "पुष्य"),
    "Mula": ("True Mula", "মূলা", "मूल"),
}


def generate_nakshatra_pdf(
    data: dict[str, Any],
    *,
    subject_name: str | None = None,
    lang: str = "en",
) -> bytes:
    """The whole Nakshatra result as a report. `data` must have been calculated in `lang`."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    signs = {"bn": SIGNS_BN, "hi": SIGNS_HI}.get(norm, SIGNS_EN)
    offset = timedelta(hours=float(data.get("timezone") or 0.0))

    def w(en: str, bn: str, hi: str) -> str:
        return t3(norm, en, bn, hi)

    def words(text: Any) -> str:
        return local_times(text, norm)

    def say(text: Any) -> str:
        return safe_esc(words(text), norm)

    def planet(name: Any) -> str:
        return kp_words.planet(str(name or "").split("(")[0].strip(), norm)

    def sign(name: Any) -> str:
        text = str(name or "")
        return signs[SIGNS_EN.index(text)] if text in SIGNS_EN else text

    def own(row: dict[str, Any], key: str) -> Any:
        """`key` in the reader's language, from `key_en`/`key_bn`/`key_hi`."""
        return row.get(f"{key}_{norm}") or row.get(f"{key}_en") or ""

    def rows_of(value: Any) -> list[dict[str, Any]]:
        return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []

    def block(value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}

    def heading(text: str, level: int = 2) -> str:
        return f"<h{level}>{safe_esc(text, norm)}</h{level}>"

    def lead(text: Any) -> str:
        return f"<p class='lead'>{say(text)}</p>" if text else ""

    def listed(title: str, items: Any) -> str:
        lines = [x for x in items or [] if x]
        return heading(title, 3) + "<ul>" + "".join(f"<li>{say(x)}</li>" for x in lines) + "</ul>" if lines else ""

    def section(title: str, rows: list[tuple[str, Any]]) -> str:
        return kv_box(title, [(k, words(v)) for k, v in rows if v], norm)

    def toned(text: Any, good: Any) -> str:
        return f"<span class='{'good' if good else 'bad'}'>{say(text)}</span>"

    def moment(iso: Any) -> str:
        if not iso:
            return ""
        at = datetime.fromisoformat(str(iso).replace("Z", "+00:00")) + offset
        return words(f"{at:%d-%m-%Y} {at.hour % 12 or 12}:{at:%M} {'PM' if at.hour >= 12 else 'AM'}")

    def current(text: Any, is_current: Any) -> str:
        return f"<b>{say(text)}</b>" + (f" <span class='good'>({say(w('now', 'এখন', 'अभी'))})</span>" if is_current else "")

    star = own(data, "nakshatra_name")
    pada = data.get("pada", 1)
    name = subject_name or str(data.get("name") or w("Seeker", "জাতক", "जातक"))
    traits = block(data.get("traits"))
    ava = block(data.get("avakahada"))
    panchang = block(data.get("panchang"))
    asc1 = int(data.get("ascendant_rashi_index") or 0) + 1
    moon1 = int(data.get("rashi_index") or 0) + 1
    placed = rows_of(data.get("planets"))
    star_word, planet_word = w("Star", "নক্ষত্র", "नक्षत्र"), w("Planet", "গ্রহ", "ग्रह")
    sign_word, pada_word = w("Sign", "রাশি", "राशि"), w("Quarter", "পদ", "चरण")
    house_word = w("House", "ভাব", "भाव")
    years_word, period = w("Years", "বছর", "वर्ष"), w("Period", "সময়কাল", "अवधि")

    # ------------------------------------------------------------------ cover
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
        w(f"Birth star: {star}", f"জন্ম নক্ষত্র: {star}", f"जन्म नक्षत्र: {star}"),
        w(
            "Your star, your good days, your people and your periods",
            "আপনার নক্ষত্র, শুভ দিন, মানুষজন ও দশাকাল",
            "आपका नक्षत्र, शुभ दिन, अपने लोग और दशाएँ",
        ),
    )
    raw_ayanamsa = str(data.get("ayanamsa_name") or "")
    ayanamsa = next((t3(norm, *v) for k, v in _AYANAMSAS.items() if k in raw_ayanamsa), raw_ayanamsa)
    clock = str(data.get("birth_time_formatted") or "").split(" (")[0]
    meta = [
        (w("Name", "নাম", "नाम"), name),
        (
            w("Birth", "জন্ম", "जन्म"),
            f"{data.get('birth_date_formatted', '')} | {clock}"
            + (w(" (time unknown)", " (সময় অজানা)", " (समय अज्ञात)") if data.get("is_birth_time_estimated") else "")
            + f" | {data.get('birth_place') or ''}",
        ),
        (star_word, f"{star}, {pada_word} {pada} | {w('lord', 'অধিপতি', 'स्वामी')}: {planet(data.get('star_lord'))}"),
        (
            w("Moon sign and Ascendant", "চন্দ্র রাশি ও লগ্ন", "चंद्र राशि व लग्न"),
            f"{signs[moon1 - 1]} | {signs[asc1 - 1]}",
        ),
        (w("First letter of the name", "নামের প্রথম অক্ষর", "नाम का पहला अक्षर"), data.get("current_namakshar")),
        (
            w("Dasha left at birth", "জন্মের সময় দশার বাকি", "जन्म के समय दशा शेष"),
            own(block(data.get("dasha_balance")), "balance_formatted"),
        ),
        (w("Ayanamsa", "অয়নাংশ", "अयनांश"), f"{ayanamsa}, {round(float(data.get('ayanamsa_degrees') or 0), 3)}°"),
        (w("Report date", "রিপোর্টের তারিখ", "रिपोर्ट की तिथि"), today(norm)),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, [(k, words(v)) for k, v in meta], height=146)
    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    spots = [(str(p.get("name")), int(p.get("sign_index") or 0), bool(p.get("is_retrograde"))) for p in placed]
    for x, first, title in (
        (MARGIN, asc1, w("Birth chart", "জন্মছক", "जन्म कुंडली")),
        (MARGIN + chart_w + 16, moon1, w("Moon chart", "চন্দ্র ছক", "चंद्र कुंडली")),
    ):
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(x, next_y, x + chart_w, next_y + chart_w + 18),
            asc_sign=first,
            planets=[(n, (s + 1 - first) % 12 + 1, r) for n, s, r in spots],
            title=title,
        )
    batch.flush()

    parts: list[str] = []

    # --------------------------------------------------------------- the star
    parts.append(heading(w("Your star and you", "আপনার নক্ষত্র ও আপনি", "आपका नक्षत्र और आप")) + lead(traits.get("overview")))
    parts.append(listed(w("Your strengths", "আপনার শক্তি", "आपकी खूबियाँ"), traits.get("strengths")))
    parts.append(listed(w("Where to be careful", "যেখানে সাবধান", "कहाँ सावधान रहें"), traits.get("cautions_and_pitfalls")))
    parts.append(listed(w("Work that suits you", "যে কাজ মানায়", "उपयुक्त कार्य"), traits.get("career_fields")))
    parts.append(
        listed(w("What helps you", "যা উপকার করে", "क्या लाभ देता है"), traits.get("beneficial_actions_and_remedies"))
    )
    nature = block(data.get("disposition"))
    parts.append(
        section(
            w("Signs of the star", "নক্ষত্রের পরিচয়", "नक्षत्र की पहचान"),
            [
                (w("Deity", "দেবতা", "देवता"), traits.get("ruling_deity")),
                (w("Symbol", "প্রতীক", "प्रतीक"), traits.get("symbol")),
                (w("Tree", "বৃক্ষ", "वृक्ष"), traits.get("sacred_tree")),
                (w("Bird", "পাখি", "पक्षी"), own(nature, "sacred_bird")),
                (w("Mantra", "মন্ত্র", "मंत्र"), data.get("beej_mantra")),
                (w("Lucky colour", "শুভ রং", "शुभ रंग"), traits.get("lucky_color")),
                (w("Lucky numbers", "শুভ সংখ্যা", "शुभ अंक"), ", ".join(str(n) for n in traits.get("lucky_numbers") or [])),
                (w("Gemstone", "রত্ন", "रत्न"), traits.get("lucky_gemstone")),
                (w("Gemstone warning", "রত্ন নিয়ে সতর্কতা", "रत्न संबंधी चेतावनी"), (data.get("gemstone_caution") or {}).get(norm)),
                (w("Direction", "দিক", "दिशा"), own(nature, "direction")),
                (w("Nature", "স্বভাব", "स्वभाव"), own(nature, "disposition")),
                (w("Three gunas", "তিন গুণ", "तीन गुण"), own(nature, "gunas")),
                (
                    w("Good work for its days", "এর দিনে যে কাজ শুভ", "इसके दिनों में शुभ कार्य"),
                    ", ".join(own(nature, "suitable_activities") or []),
                ),
            ],
        )
    )
    parts.append(
        heading(w("The four quarters", "চারটি পদ", "चार चरण"))
        + table(
            [
                pada_word,
                w("Letter", "অক্ষর", "अक्षर"),
                sign_word,
                w("Navamsha", "নবাংশ", "नवांश"),
            ],
            [
                [
                    f"<b>{say(p.get('pada'))}</b>"
                    + (f" <span class='good'>({say(w('yours', 'আপনার', 'आपका'))})</span>" if p.get("is_native_pada") else ""),
                    say(p.get("namakshar")),
                    say(own(p, "rashi_name")),
                    say(own(p, "navamsha_sign") or sign(p.get("navamsha_sign"))),
                ]
                for p in rows_of(data.get("padas"))
            ],
        )
    )
    tithi = block(panchang.get("tithi"))
    parts.append(
        section(
            w("Avakahada and birth panchang", "অবকহড়া ও জন্ম পঞ্চাঙ্গ", "अवकहड़ा व जन्म पंचांग"),
            [
                (w("Gana", "গণ", "गण"), ava.get("gana")),
                (w("Yoni", "যোনি", "योनि"), ava.get("yoni")),
                (w("Nadi", "নাড়ী", "नाड़ी"), ava.get("nadi")),
                (w("Varna", "বর্ণ", "वर्ण"), ava.get("varna")),
                (w("Vashya", "বশ্য", "वश्य"), ava.get("vashya")),
                (w("Element", "তত্ত্ব", "तत्व"), ava.get("tatva")),
                (w("Paya", "পায়া", "पाया"), ava.get("paya")),
                (w("Tithi", "তিথি", "तिथि"), f"{tithi.get('name', '')}, {tithi.get('paksha', '')}" if tithi else ""),
                *(
                    (label, block(panchang.get(key)).get("name"))
                    for label, key in (
                        (w("Yoga", "যোগ", "योग"), "yoga"),
                        (w("Karana", "করণ", "करण"), "karana"),
                        (w("Yunja", "যুঞ্জ", "युंज"), "yunja"),
                    )
                ),
                (
                    w("Sunrise and sunset", "সূর্যোদয় ও সূর্যাস্ত", "सूर्योदय व सूर्यास्त"),
                    " | ".join(str(x) for x in (panchang.get("sunrise"), panchang.get("sunset")) if x),
                ),
            ],
        )
    )

    # ------------------------------------------------------ sensitive degrees
    gand, push = block(data.get("gandanta")), block(data.get("pushkara"))
    parts.append(
        section(
            w("Junction and blessed degrees", "সন্ধি ও শুভ অংশ", "संधि व शुभ अंश"),
            [
                (own(gand, "junction_name"), own(gand, "description")),
                (
                    w("What to do", "কী করবেন", "क्या करें"),
                    " ".join(own(gand, "remedies") or []) if gand.get("is_gandanta") else "",
                ),
                (
                    w("Pushkara (blessed) degree", "পুষ্কর (শুভ) অংশ", "पुष्कर (शुभ) अंश"),
                    own(push, "significance"),
                ),
            ],
        )
    )

    # ------------------------------------------------------- readings in chart
    def readings(items: Any) -> str:
        return table(
            [w("About", "বিষয়", "विषय"), w("What it says", "কী বলে", "क्या कहता है"), w("Why", "কেন", "क्यों")],
            [
                [f"<b>{say(t.get('theme_local'))}</b>", say(t.get("rule")), say("; ".join(t.get("because_local") or []))]
                for t in rows_of(items)
            ],
        )

    rules = block(data.get("client_rules"))
    mine = rows_of(rules.get("matched")) or rows_of(rules.get("classical_techniques"))
    if mine:
        parts.append(
            heading(w("What your star brings in this chart", "এই ছকে আপনার নক্ষত্র কী আনে", "इस कुंडली में आपका नक्षत्र क्या लाता है"))
            + readings(mine)
        )
    others = rows_of(data.get("other_planet_nakshatra_insights"))
    if others:
        parts.append(heading(w("Stars of the Ascendant and planets", "লগ্ন ও গ্রহের নক্ষত্র", "लग्न व ग्रहों के नक्षत्र")))
        for o in others:
            parts.append(
                heading(f"{own(o, 'nakshatra_name')}: {', '.join(o.get('occupants_local') or [])}", 3)
                + readings(o.get("techniques"))
            )

    # ------------------------------------------------------------------- days
    tara = block(data.get("daily_tara_bala"))
    panchak = block(data.get("panchak_status"))
    now_p, next_p = block(panchak.get("today")), block(panchak.get("next_window"))
    parts.append(
        section(
            w("The Moon now", "এখন চন্দ্র", "अभी चंद्रमा"),
            [
                (star_word, own(tara, "current_moon_nakshatra_name")),
                (w("Until", "কতক্ষণ", "कब तक"), moment(tara.get("until_utc"))),
                (w("For you", "আপনার জন্য", "आपके लिए"), f"{own(tara, 'tara_name')}: {own(tara, 'guidance')}"),
                (
                    w("Panchak", "পঞ্চক", "पंचक"),
                    f"{now_p.get('panchak_type_local')} ({moment(now_p.get('ends_utc'))}): {now_p.get('prohibited_local')}"
                    if now_p.get("is_panchak")
                    else "",
                ),
                (
                    w("Next Panchak", "পরের পঞ্চক", "अगला पंचक"),
                    f"{next_p.get('start_type_local')}: {moment(next_p.get('starts_utc'))} – {moment(next_p.get('ends_utc'))}"
                    if next_p
                    else "",
                ),
            ],
        )
    )
    parts.append(
        heading(w("The nine kinds of day", "নয় রকমের দিন", "नौ प्रकार के दिन"))
        + table(
            [w("Tara", "তারা", "तारा"), w("Stars", "নক্ষত্রগুলি", "नक्षत्र"), w("Meaning for you", "আপনার জন্য অর্থ", "आपके लिए अर्थ")],
            [
                [
                    toned(own(t, "tara_name"), t.get("is_auspicious")),
                    say(", ".join(own(t, "nakshatras") or [])),
                    say(own(t, "significance")),
                ]
                for t in rows_of(data.get("tarabala"))
            ],
        )
    )
    days = rows_of(data.get("thirty_day_tara_calendar"))
    if days:
        good, plain, careful = (
            w("good", "শুভ", "शुभ"),
            w("ordinary", "সাধারণ", "सामान्य"),
            w("careful", "সাবধান", "सावधान"),
        )
        parts.append(
            heading(w("Your next 30 days", "আপনার আগামী ৩০ দিন", "आपके अगले 30 दिन"))
            + table(
                [
                    w("Date", "তারিখ", "तिथि"),
                    w("Star and tara", "নক্ষত্র ও তারা", "नक्षत्र व तारा"),
                    w("Changes at", "বদলায়", "बदलता है"),
                    w("Moon sign", "চন্দ্র রাশি", "चंद्र राशि"),
                    w("The day", "দিনটি", "दिन"),
                ],
                [
                    [
                        f"<b>{say(d.get('date_label'))}</b><br/><span class='small'>{say(own(d, 'weekday'))}</span>",
                        "<br/>".join(
                            f"{say(s.get('name_local'))}: {toned(s.get('tara_name_local'), s.get('is_auspicious'))}"
                            for s in rows_of(d.get("stars"))
                        ),
                        say(moment(d.get("star_changes_utc")).split(" ", 1)[-1]),
                        say(own(d, "moon_rashi")),
                        (
                            f"<span class='good'>{say(good)}</span>"
                            if d.get("is_sarva_shreshtha")
                            else f"<span class='mid'>{say(plain)}</span>"
                            if d.get("is_auspicious")
                            else f"<span class='bad'>{say(careful)}</span>"
                        )
                        + (f"<br/><span class='small'>{say(own(d, 'panchak_type'))}</span>" if d.get("is_panchak") else ""),
                    ]
                    for d in days
                ],
            )
        )

    # ----------------------------------------------------------------- people
    partners = sorted(rows_of(data.get("partner_compatibility")), key=lambda r: -float(r.get("gunas") or 0))
    if partners:

        def score(r: dict[str, Any]) -> str:
            low, high = (f"{float(r.get(k) or 0):g}" for k in ("gunas_min", "gunas_max"))
            return f"{low}–{high}" if low != high else low

        parts.append(
            heading(w("Your star with a partner's star", "সঙ্গীর নক্ষত্রের সঙ্গে মিল", "साथी के नक्षत्र से मेल"))
            + lead(
                w(
                    "Out of 36 points. The range shows how the partner's quarter changes it. Match both full charts before deciding.",
                    "৩৬ গুণের মধ্যে। সঙ্গীর পদ অনুযায়ী যতটা বদলায়, তা পরিসরে দেওয়া। সিদ্ধান্তের আগে দুজনের পুরো ছক মেলান।",
                    "36 गुणों में से। साथी के चरण से जितना बदलता है, वह सीमा में है। निर्णय से पहले दोनों की पूरी कुंडली मिलाएँ।",
                )
            )
            + table(
                [star_word, w("Points", "গুণ", "गुण"), w("Result", "ফল", "फल"), w("To check", "যা দেখবেন", "क्या जाँचें")],
                [
                    [
                        f"<b>{say(r.get('nakshatra_local'))}</b>",
                        say(score(r)),
                        toned(r.get("verdict"), r.get("verdict_key") in ("best", "good")),
                        say(r.get("doshas")),
                    ]
                    for r in partners
                ],
            )
        )

    # ----------------------------------------------------------------- health
    body, health = block(data.get("kalapurusha_body_part")), block(data.get("medical_astro_profile"))
    parts.append(
        section(
            w("Body and care", "শরীর ও যত্ন", "शरीर व देखभाल"),
            [
                (w("Part of the body", "শরীরের অংশ", "शरीर का अंग"), body.get("body_part_local")),
                (w("Care", "যত্ন", "देखभाल"), body.get("health_care_local")),
                (w("Moon sign", "চন্দ্র রাশি", "चंद्र राशि"), health.get("moon_rashi_medical_local")),
                *(
                    (str(a.get("planet_local")), f"{a.get('summary_local')} ({own(a, 'reason')})")
                    for a in rows_of(health.get("planet_alerts"))
                    if a.get("is_activated")
                ),
                (
                    w("Please note", "মনে রাখবেন", "ध्यान दें"),
                    w(
                        "These are traditional tendencies, not a diagnosis. For any illness, see a doctor.",
                        "এগুলি প্রচলিত প্রবণতা, রোগনির্ণয় নয়। অসুখ হলে ডাক্তার দেখান।",
                        "ये पारंपरिक प्रवृत्तियाँ हैं, रोग की पहचान नहीं। बीमारी में डॉक्टर से मिलें।",
                    ),
                ),
            ],
        )
    )

    # ------------------------------------------------------------------- name
    sound = block(data.get("namakshar_sound_profile"))
    parts.append(
        section(
            w("Your name letter", "আপনার নামের অক্ষর", "आपका नाम अक्षर"),
            [
                (w("Letter", "অক্ষর", "अक्षर"), data.get("current_namakshar")),
                (w("Character", "চরিত্র", "चरित्र"), sound.get("archetype_title_local")),
                (planet_word, sound.get("ruling_graha_local")),
                (w("Element of its sound", "ধ্বনির তত্ত্ব", "ध्वनि का तत्व"), sound.get("sound_element_local")),
                (w("Direction", "দিক", "दिशा"), own(sound, "direction_affinity")),
                (w("At home", "ঘরে", "घर में"), str(sound.get("vastu_tip_local") or "").split(":", 1)[-1].strip()),
            ],
        )
    )

    # ---------------------------------------------------------------- periods
    long_range = block(data.get("abhijit_status"))
    parts.append(
        section(
            w("Abhijit, the 28th star", "অভিজিৎ, ২৮তম নক্ষত্র", "अभिजित, 28वाँ नक्षत्र"),
            [(w("For you", "আপনার জন্য", "आपके लिए"), own(long_range, "abhijit_note"))],
        )
    )
    for key, label, title, first_col, balance in (
        (
            "ashtottari_mahadashas",
            "lord_local",
            w("Ashtottari dasha (108 years)", "অষ্টোত্তরী দশা (১০৮ বছর)", "अष्टोत्तरी दशा (108 वर्ष)"),
            planet_word,
            long_range.get("ashtottari_balance_text"),
        ),
        (
            "kalachakra_mahadashas",
            "sign_local",
            w("Kalachakra dasha", "কালচক্র দশা", "कालचक्र दशा"),
            sign_word,
            long_range.get("kalachakra_balance_text"),
        ),
    ):
        spans = rows_of(long_range.get(key))
        if spans:
            left = w("Left at birth", "জন্মের সময় বাকি", "जन्म के समय शेष")
            parts.append(
                heading(title)
                + lead(f"{left}: {span_text(balance, norm)}")
                + table(
                    [first_col, years_word, period],
                    [
                        [current(s.get(label), s.get("is_current")), say(s.get("years")), say(f"{s.get('start')} – {s.get('end')}")]
                        for s in spans
                    ],
                )
            )

    # --------------------------------------------------------------------- KP
    kp = block(data.get("kp_nakshatra_profile"))
    kp_rows = rows_of(kp.get("planets_table"))
    if kp_rows:
        asc = block(kp.get("lagna"))
        parts.append(
            heading(w("Star lords of the planets (KP)", "গ্রহের নক্ষত্রপতি (কেপি)", "ग्रहों के नक्षत्र स्वामी (केपी)"))
            + table(
                [
                    planet_word,
                    sign_word,
                    house_word,
                    star_word,
                    w("Star lord", "নক্ষত্রপতি", "नक्षत्र स्वामी"),
                    w("Sub lord", "উপপতি", "उप स्वामी"),
                    w("Sub-sub lord", "উপ-উপপতি", "उप-उप स्वामी"),
                ],
                [
                    [
                        f"<b>{say(w('Ascendant', 'লগ্ন', 'लग्न'))}</b>",
                        "–",
                        "1",
                        f"{say(asc.get('nakshatra_local'))} {say(asc.get('pada'))}",
                        *(say(asc.get(k)) for k in ("star_lord_local", "sub_lord_local", "sub_sub_lord_local")),
                    ]
                ]
                + [
                    [
                        f"<b>{say(r.get('planet_local'))}</b>"
                        + (f"<br/><span class='small'>{say(w('moving backwards', 'বক্রী', 'वक्री'))}</span>" if r.get("is_retrograde") else ""),
                        f"{say(r.get('sign_local'))} {say(r.get('degree_formatted'))}",
                        say(r.get("house")),
                        f"{say(r.get('nakshatra_local'))} {say(r.get('pada'))}",
                        *(say(r.get(k)) for k in ("star_lord_local", "sub_lord_local", "sub_sub_lord_local")),
                    ]
                    for r in kp_rows
                ],
            )
        )

    pdf.story("".join(p for p in parts if p))
    return pdf.finish(w(f"DivinLink birth star | {name}", f"DivinLink জন্ম নক্ষত্র | {name}", f"DivinLink जन्म नक्षत्र | {name}"))
