"""AI Astrologer Consultation Session Transcript & Synthesis A4 PDF Dossier (EN/BN/HI)."""

from __future__ import annotations

import re
from typing import Any

from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    norm_lang,
    safe_esc,
    t3,
)
from app.services.report_store.pdf_kit import ReportPdf, bullets, table, today


def _strip_markdown(text: str) -> str:
    s = re.sub(r"\*\*(.*?)\*\*", r"\1", str(text or ""))
    s = re.sub(r"__(.*?)__", r"\1", s)
    s = re.sub(r"^#{1,6}\s+", "", s, flags=re.MULTILINE)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s.strip()


def generate_ai_chat_pdf(
    session_data: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build formatted A4 Consultation Dossier from an AI Astrologer chat session."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)

    messages = session_data.get("messages") or []
    title = str(session_data.get("title") or t3(norm, "AI Astrologer Consultation", "AI জ্যোতিষ পরামর্শ নথি", "AI ज्योतिष परामर्श रिपोर्ट"))
    birth = session_data.get("birth_details") or {}
    birth_line = "—"
    if isinstance(birth, dict) and (birth.get("day") or birth.get("birth_date")):
        birth_line = (
            f"{birth.get('day', '')}/{birth.get('month', '')}/{birth.get('year', '')} "
            f"{birth.get('hour', '')}:{str(birth.get('minute', 0)).zfill(2)} | {birth.get('place', '')}"
            if birth.get("day")
            else f"{birth.get('birth_date', '')} {birth.get('birth_time', '')} | {birth.get('birth_place', '')}"
        )

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK AI ASTROLOGER CONSULTATION DOSSIER",
        title,
        t3(
            norm,
            "Complete Consultation Transcript, Chart Tools Consulted & Shastriya Remedies",
            "সম্পূর্ণ প্রশ্নোত্তর, জন্মছক প্রেক্ষাপট ও শাস্ত্রীয় প্রতিকার সংকলন",
            "सम्पूर्ण प्रश्नोत्तर, कुंडली संदर्भ एवं शास्त्रीय उपाय संकलन",
        ),
    )

    meta_rows = [
        (t3(norm, "Seeker", "জাতক/জাতিকা", "प्रश्नकर्ता"), str(birth.get("name") or subject_name)),
        (t3(norm, "Birth Context", "জন্ম বিবরণ", "जन्म विवरण"), birth_line),
        (t3(norm, "Total Exchanges", "মোট বার্তা", "कुल संवाद"), str(len(messages))),
        (t3(norm, "Session ID", "সেশন আইডি", "सत्र आईडी"), str(session_data.get("session_id") or session_data.get("id") or "Live")),
        (t3(norm, "Exported On", "তৈরির তারিখ", "रिपोर्ट तिथि"), today(norm)),
    ]
    draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=136)
    batch.flush()

    parts: list[str] = []

    tools_used: list[str] = []
    citations_all: list[str] = []
    transcript_rows: list[list[str]] = []

    for idx, msg in enumerate(messages, start=1):
        if not isinstance(msg, dict):
            continue
        role = str(msg.get("role") or "user").lower()
        content = _strip_markdown(str(msg.get("content") or msg.get("reply") or msg.get("text") or ""))
        if not content:
            continue
        for tname in msg.get("tools_called") or []:
            if tname and str(tname) not in tools_used:
                tools_used.append(str(tname))
        for cit in msg.get("citations") or []:
            c_txt = cit.get("source") if isinstance(cit, dict) else str(cit)
            if c_txt and c_txt not in citations_all:
                citations_all.append(c_txt)

        role_lbl = (
            t3(norm, "Seeker", "প্রশ্নকর্তা", "प्रश्नकर्ता")
            if role in ("user", "human")
            else t3(norm, "DivinLink Jyotishi", "DivinLink জ্যোতিষী", "DivinLink ज्योतिषी")
        )
        cls = "mid" if role in ("user", "human") else "good"
        ts = str(msg.get("timestamp") or msg.get("created_at") or "")[:19].replace("T", " ")
        formatted_body = "<br/>".join(safe_esc(line, norm) for line in content.splitlines() if line.strip())
        transcript_rows.append([
            f"<b>#{idx}</b><br/><span class='{cls}'>{safe_esc(role_lbl, norm)}</span>" + (f"<br/><span class='small'>{safe_esc(ts, norm)}</span>" if ts else ""),
            formatted_body,
        ])

    if tools_used:
        parts.append(
            f"<h3>{safe_esc(t3(norm, 'Vedic Engines Consulted During Session', 'পরামর্শে ব্যবহৃত বৈদিক গণনা ইঞ্জিন', 'परामर्श में प्रयुक्त वैदिक इंजन'), norm)}</h3>"
            + bullets([safe_esc(t.replace("_", " ").title(), norm) for t in tools_used])
        )

    if transcript_rows:
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Complete Consultation Transcript', '১. সম্পূর্ণ প্রশ্নোত্তর বিবরণী', '1. सम्पूर्ण परामर्श संवाद'), norm)}</h2>"
            + table([t3(norm, "Speaker", "বক্তা", "वक्ता"), t3(norm, "Message & Jyotish Analysis", "বার্তা ও জ্যোতিষ বিশ্লেষণ", "संदेश एवं ज्योतिष विश्लेषण")], transcript_rows)
        )

    if citations_all:
        parts.append(
            f"<h3>{safe_esc(t3(norm, '2. Scriptural & Resource References Cited', '২. উল্লেখিত শাস্ত্রীয় ও গ্রন্থ সূত্র', '2. उद्धृत शास्त्रीय संदर्भ'), norm)}</h3>"
            + bullets([safe_esc(c, norm) for c in citations_all[:20]])
        )

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink AI Astrologer | {subject_name} | Consultation Archive",
        f"DivinLink AI জ্যোতিষী | {subject_name} | পরামর্শ সংকলন",
        f"DivinLink AI ज्योतिषी | {subject_name} | परामर्श संकलन",
    )
    return pdf.finish(footer)
