"""Builds the clean, deduplicated, versioned AI Astrologer knowledge bundle.

Consolidates all verified client resources into `app/data/ai_knowledge_bundle.json.gz`
so both local development and Render production deployments load an identical,
zero-garble, chunk-bounded (<= 900 chars) corpus across all disciplines:
- Vedic Kundli, Nakshatra, Rashi & KP Astrology
- Lal Kitab (108 Graha x House rules, Cautions, Mahaupay, Gomti Chakra)
- Tarot Master Course & 78-Card Canon (Sidereal Ingress, Vedic Graha, Yes/No, Remedies)
- New Palmistry & Samudrika Shastra (9 .docx Elemental Chirology, Loops, Biometric Height,
  Clinical Health/Lunula, 120p Arun Pandit Samudrika Canon, 129 structured palm rules)
- Face Reading (75 Samudrika physiognomy rules & 12 Palaces)
- Numerology (Chaldean Name Sound, Royal Compounds, 9x9 Matrix, Mobile Numerology, Lo Shu)
- Vastu Shastra (16-Zone MahaVastu, Ayadi, Classical Remedies)
- Matchmaking (Ashtakoot 36-Guna & Manglik Dosha Cancellation Rules)

Usage:
    .venv/bin/python scripts/build_ai_knowledge_bundle.py
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.data.face_rules_seed import RULES as FACE_RULES_SEED  # noqa: E402
from app.data.palm_rules_seed import PALM_RULES_SEED  # noqa: E402
from app.services.ai.knowledge_service import _chunk_text, _split_long  # noqa: E402
from app.services.astrology.client_nakshatra_rules import (  # noqa: E402
    NAKSHATRA_NAMES,
    TECHNIQUES as NAK_TECHNIQUES,
)
from app.services.astrology.client_rules import (  # noqa: E402
    GUNA_VARIANTS,
    KALAPURUSHA,
    KP_BASIC_RULES,
    KP_HOUSE_SIGNIFICATIONS,
)
from app.services.astrology.lal_kitab_data import (  # noqa: E402
    LAL_KITAB_COMBINATIONS,
    SPECIAL_MAHAUPAY,
    get_gomti_chakra_remedies,
    translate_remedy,
)
from app.services.astrology.rashi_rules import (  # noqa: E402
    DASHA_YEARS,
    RASHI_PLANETARY_DIGNITIES,
    RASHIS_DATA,
)
from app.services.tarot.cards_data import ALL_TAROT_CARDS  # noqa: E402

BUNDLE_PATH = BACKEND_ROOT / "app" / "data" / "ai_knowledge_bundle.json.gz"

MAX_CHUNK_CHARS = 900
MIN_CHUNK_CHARS = 75

# Files known to be non-astrological (vendor API research), PII reports,
# broken legacy CMap / KrutiDev font extractions, empty scans, or strict duplicates.
EXCLUDED_EXTRACTED_FILES: frozenset[str] = frozenset(
    {
        "astrology-api-research.txt",
        "matchmaking-sample-report.txt",
        "rashi/01.txt",
        "rashi/KP-Astrology-Basics-and-Rules.txt",
        "rashi/KP-Astrology-Basics-and-Rules-decoded.txt",
        "rashi/12-Rashis-and-Their-Planetary-Lords.txt",
        "rashi/12-Rashis-and-Their-Planetary-Lords-decoded.txt",
        "rashi/Rashi-Characteristics-and-Traits-Overv.txt",
        "rashi/Face_20Reading_20AIFAS.txt",
        "rashi/Samudrik.txt",
        "kundli/Jyotish---Vedic-Astrology-Secret-Reveale.txt",
        "vastu-a0df3a72402320df.txt",
        "palm/1673282034385_Heart-line.txt",
        "rashi/mobile-number-num.txt",
        "mobile-number.txt",
        "kundli/Nakshatra-Predictive-Techniques-Part-2.txt",
        "kundli/Predictive-Techniques-of-Nakshatras.txt",
        "bnn/BNN_Complete_Marriage_FAQ_Guide.txt",
        "bnn/BNN_Jyotish_Love_Guide_Astro_Rahul.txt",
        "bnn/BNN_Marriage_Disputes_And_Legal_Guide (1).txt",
        "bnn/Bhrigu_Nandi_Nadi_Foreign_Travel_Guide.txt",
        "bnn/MEDICAL ASTRO 1.txt",
        "bnn/bnn_childbirth_notes.txt",
        "bnn/bnn_property_astrology_guide_v2.txt",
    }
)

BUNDLE_VERSION = 3

_PAGE_BANNER_RE = re.compile(r"=+\s*(?:PAGE|RIJF)\s*\d+\s*=+", re.IGNORECASE)
_URL_RE = re.compile(r"https?://\S+")
_PROMO_RE = re.compile(
    r"(?:(?:Astro\s*Consultant|Expert\s*Bhrigu[^\n]*|Astro\s*Rahul\s*Sharma)[^\n]*|"
    r"(?:\+?91[\s-]*)?87278[\s-]*03533|"
    r"(?:WhatsApp(?:\s*(?:Number|Support|for[^\n]*))?|📱)[:\s]*[\d\s\-+()]{7,}|"
    r"पृष्ठ\s*\d+\s*(?:का|/)\s*\d+|Page\s*\d+\s*(?:of|/)\s*\d+)",
    re.IGNORECASE,
)
_CTRL_SPACE_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]+")
_PUA_RE = re.compile(r"[\uE000-\uF8FF\uFFFD]")
_KRUTI_NOISE_RE = re.compile(r"(?:\b[a-z]*[@\[\]`^][a-z]*\b|[ljy]{2}\s+lkeq)", re.IGNORECASE)


def clean_source_text(text: str) -> str:
    """Normalizes raw extracted/markdown text and removes scanner/PDF artifacts."""
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = _CTRL_SPACE_RE.sub(" ", text)
    text = _PUA_RE.sub("", text)
    text = _PAGE_BANNER_RE.sub("\n", text)
    text = _URL_RE.sub("", text)
    text = _PROMO_RE.sub(" ", text)
    text = text.replace("#N/A", " ")
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def is_clean_chunk(text: str) -> bool:
    """Rejects broken font-map/KrutiDev garble, boilerplate, and tiny fragments."""
    s = text.strip()
    if len(s) < MIN_CHUNK_CHARS or len(s) > MAX_CHUNK_CHARS + 60:
        return False
    if _PUA_RE.search(s) or _KRUTI_NOISE_RE.search(s):
        return False
    letters = sum(1 for ch in s if ch.isalpha())
    if letters < 35:
        return False
    # High density of digits/symbols with almost no alphabetic meaning
    if letters / max(1, len(s)) < 0.35:
        return False
    # Broken OCR / CMap ratio check on ASCII-heavy passages
    ascii_tokens = re.findall(r"[A-Za-z0-9`$%\[\]@]{2,}", s)
    if len(ascii_tokens) >= 12:
        weird = sum(
            1
            for t in ascii_tokens
            if any(c in t for c in ("`", "[", "]", "@", "$"))
            or re.search(r"[a-z]%[a-z]", t, re.I)
            or re.search(r"[bcdfghjklmnpqrstvwxz]{6,}", t, re.I)
        )
        if weird / len(ascii_tokens) > 0.08:
            return False
    return True


def hard_chunk(text: str, *, chunk_size: int = 780, overlap: int = 100) -> list[str]:
    """Chunks text reliably so every single piece stays <= MAX_CHUNK_CHARS."""
    chunks = _chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    out: list[str] = []
    for c in chunks:
        if len(c) <= MAX_CHUNK_CHARS:
            out.append(c)
        else:
            out.extend(_split_long(c, MAX_CHUNK_CHARS))
    return [c.strip() for c in out if is_clean_chunk(c)]


class BundleBuilder:
    def __init__(self) -> None:
        self.docs: list[dict[str, Any]] = []
        self._seen_hashes: set[str] = set()

    def add_doc(
        self,
        *,
        title: str,
        category: str,
        content: str,
        tags: list[str],
        source_file: str,
    ) -> int:
        content = clean_source_text(content)
        if not is_clean_chunk(content):
            return 0
        norm = re.sub(r"\s+", " ", content.lower()).strip()
        digest = hashlib.sha1(norm.encode("utf-8")).hexdigest()
        if digest in self._seen_hashes:
            return 0
        self._seen_hashes.add(digest)
        clean_title = clean_source_text(title)[:190] or "Astrology Rule"
        clean_tags = list(dict.fromkeys([category, *(t for t in tags if t)]))[:10]
        self.docs.append(
            {
                "title": clean_title,
                "category": category,
                "content": content,
                "tags": clean_tags,
                "source_file": source_file,
            }
        )
        return 1

    def add_chunked(
        self,
        *,
        base_title: str,
        category: str,
        text: str,
        tags: list[str],
        source_file: str,
        max_chunks: int | None = None,
        chunk_size: int = 780,
        overlap: int = 100,
    ) -> int:
        chunks = hard_chunk(clean_source_text(text), chunk_size=chunk_size, overlap=overlap)
        if max_chunks is not None:
            chunks = chunks[:max_chunks]
        added = 0
        total = len(chunks)
        for idx, chunk in enumerate(chunks, start=1):
            t = base_title if total == 1 else f"{base_title} (Part {idx})"
            added += self.add_doc(
                title=t,
                category=category,
                content=chunk,
                tags=tags,
                source_file=source_file,
            )
        return added


def _split_markdown_by_heading(
    md_text: str, *, heading_prefix: str = "## "
) -> list[tuple[str, str]]:
    """Splits markdown into `(heading, body)` sections cleanly."""
    sections: list[tuple[str, str]] = []
    cur_heading = ""
    cur_lines: list[str] = []
    for line in md_text.splitlines():
        if line.startswith(heading_prefix):
            if cur_lines:
                body = "\n".join(cur_lines).strip()
                if body:
                    sections.append((cur_heading, body))
            cur_heading = line.lstrip("#").strip()
            cur_lines = [line]
        else:
            cur_lines.append(line)
    if cur_lines:
        body = "\n".join(cur_lines).strip()
        if body:
            sections.append((cur_heading, body))
    return sections


def _infer_extracted_category(rel_str: str) -> str:
    low = rel_str.lower()
    category_map = [
        ("bnn", "bnn_nadi"),
        ("kp", "kundli"),
        ("kaal-purusha", "kundli"),
        ("nakshatra", "nakshatra"),
        ("kundli", "kundli"),
        ("rashi", "rashi"),
        ("01-decoded", "rashi"),
        ("palm", "palmistry"),
        ("heart-line", "palmistry"),
        ("earth-line", "palmistry"),
        ("health-palm", "palmistry"),
        ("loops", "palmistry"),
        ("numerology", "numerology"),
        ("numero", "numerology"),
        ("numro", "numerology"),
        ("name-sound", "numerology"),
        ("name-01", "numerology"),
        ("mobile", "numerology"),
        ("vastu", "vastu"),
        ("face", "face_reading"),
        ("samudrik", "face_reading"),
    ]
    for key, cat in category_map:
        if key in low:
            return cat
    return "general"


def build_bundle() -> tuple[list[dict[str, Any]], dict[str, int]]:
    b = BundleBuilder()

    # 1. Clean files from Resource Documents/_extracted/
    extracted_dir = REPO_ROOT / "Resource Documents" / "_extracted"
    if extracted_dir.exists():
        for file_path in sorted(extracted_dir.rglob("*.txt")):
            if file_path.name.startswith("."):
                continue
            rel = str(file_path.relative_to(extracted_dir))
            if rel in EXCLUDED_EXTRACTED_FILES:
                continue
            # Skip *.pdf.txt duplicate when *.txt sibling exists
            if rel.endswith(".pdf.txt") and (extracted_dir / (rel[:-8] + ".txt")).exists():
                continue
            cat = _infer_extracted_category(rel)
            raw = file_path.read_text(encoding="utf-8", errors="ignore")
            title_base = file_path.stem.replace("-", " ").replace("_", " ").title()
            # Bound ultra-massive repetitive files cleanly while retaining full rich books
            cap = 160 if "name-01" in rel else None
            b.add_chunked(
                base_title=title_base,
                category=cat,
                text=raw,
                tags=[cat, file_path.stem.lower(), "client_resource"],
                source_file=rel,
                max_chunks=cap,
            )

    # 2. New Palmistry Canon (9 .docx + Height Biometrics + Arun Pandit 120p Samudrika)
    palm_canon = REPO_ROOT / "Resource Documents" / "PALMISTRY-NEW-RESOURCES-CANON.md"
    if palm_canon.exists():
        md = palm_canon.read_text(encoding="utf-8")
        for heading, body in _split_markdown_by_heading(md, heading_prefix="### "):
            title = f"Palmistry Canon: {heading}" if heading else "Palmistry New Resources Canon"
            b.add_chunked(
                base_title=title,
                category="palmistry",
                text=body,
                tags=["palmistry", "chirology", "samudrika", "arun_pandit", "client_canon"],
                source_file="PALMISTRY-NEW-RESOURCES-CANON.md",
            )

    # 3. 129 Structured Palm Rules (grouped cleanly by feature)
    palm_by_feat: dict[str, list[str]] = {}
    for r in PALM_RULES_SEED:
        feat = str(r.get("feature", "palm"))
        palm_by_feat.setdefault(feat, []).append(
            f"- {r.get('label', r.get('option', ''))} [{r.get('area', '')}]: {r.get('meaning', '')}"
        )
    for feat, entries in palm_by_feat.items():
        b.add_chunked(
            base_title=f"Palmistry Rules: {feat.replace('_', ' ').title()}",
            category="palmistry",
            text="\n".join(entries),
            tags=["palmistry", feat, "palm_rules_seed"],
            source_file="app/data/palm_rules_seed.py",
        )

    # 4. 75 Structured Face Reading Rules (grouped by feature)
    face_by_feat: dict[str, list[str]] = {}
    for r in FACE_RULES_SEED:
        feat = str(r.get("feature", "face"))
        face_by_feat.setdefault(feat, []).append(
            f"- {r.get('label', r.get('option', ''))} [{r.get('area', '')}]: {r.get('meaning', '')}"
        )
    for feat, entries in face_by_feat.items():
        b.add_chunked(
            base_title=f"Face Reading Samudrika: {feat.replace('_', ' ').title()}",
            category="face_reading",
            text="\n".join(entries),
            tags=["face_reading", "samudrika", feat, "face_rules_seed"],
            source_file="app/data/face_rules_seed.py",
        )

    # 5. Lal Kitab Trilingual Canon (108 Graha x House + Cautions + Remedies + Mahaupay + Gomti)
    for lk_key, entry in LAL_KITAB_COMBINATIONS.items():
        titles = entry.get("title") or {}
        t_en = titles.get("en", lk_key)
        t_bn = titles.get("bn", "")
        t_hi = titles.get("hi", "")
        pre_en = [translate_remedy(p, "en") for p in (entry.get("precautions") or [])[:4]]
        rem_en = [translate_remedy(r, "en") for r in (entry.get("remedies") or [])[:5]]
        rem_bn = [translate_remedy(r, "bn") for r in (entry.get("remedies") or [])[:3]]
        txt = (
            f"Lal Kitab: {t_en} ({t_bn} / {t_hi}) [Nature: {entry.get('nature', '')}].\n"
            f"Precautions: {'; '.join(pre_en)}\n"
            f"Remedies (EN): {'; '.join(rem_en)}\n"
            f"Pratikar (BN): {'; '.join(rem_bn)}"
        )
        b.add_chunked(
            base_title=f"Lal Kitab: {t_en} ({t_bn})",
            category="lal_kitab",
            text=txt,
            tags=["lal_kitab", str(entry.get("planet", "")).lower(), f"house_{entry.get('house', '')}", "remedy"],
            source_file="app/services/astrology/lal_kitab_data.py",
        )

    for key, rem in SPECIAL_MAHAUPAY.items():
        content = (
            f"Lal Kitab Mahaupay — {rem.get('title_en', key)} ({rem.get('title_bn', '')} / {rem.get('title_hi', '')}):\n"
            f"Rule: {rem.get('summary_en', '')} {rem.get('summary_bn', '')}\n"
            f"Remedy Steps: {'; '.join(rem.get('steps_en', [])[:4])}\n"
            f"Precautions: {rem.get('precautions_en', '')}"
        )
        b.add_chunked(
            base_title=f"Lal Kitab Mahaupay: {rem.get('title_en', key)}",
            category="lal_kitab",
            text=content,
            tags=["lal_kitab", "mahaupay", key, "remedy"],
            source_file="app/services/astrology/lal_kitab_data.py",
        )

    for g_rem in get_gomti_chakra_remedies("en"):
        content = (
            f"Gomti Chakra Remedy — {g_rem.get('title', '')} ({g_rem.get('goal', '')}):\n"
            f"Day/Muhurta: {g_rem.get('day', '')} | Mantra: {g_rem.get('mantra', '')}\n"
            f"Method: {g_rem.get('method', '')}"
        )
        b.add_chunked(
            base_title=f"Lal Kitab Gomti Chakra: {g_rem.get('title', '')}",
            category="lal_kitab",
            text=content,
            tags=["lal_kitab", "gomti_chakra", "remedy"],
            source_file="app/services/astrology/lal_kitab_data.py",
        )

    # 6. Tarot Master Course + All 78 Cards
    tarot_canon = BACKEND_ROOT / "docs" / "TAROT_MASTER_COURSE_CANON.md"
    if tarot_canon.exists():
        md = tarot_canon.read_text(encoding="utf-8")
        # Ingest foundation sections (1 to 4) cleanly; cards come cleanly structured from cards_data.py
        intro_part = md.split("## 5. Comprehensive 78-Card Canon")[0]
        for heading, body in _split_markdown_by_heading(intro_part, heading_prefix="## "):
            b.add_chunked(
                base_title=f"Tarot Master Course: {heading or 'Foundations'}",
                category="tarot",
                text=body,
                tags=["tarot", "master_course", "sidereal_ingress"],
                source_file="docs/TAROT_MASTER_COURSE_CANON.md",
            )

    for card in ALL_TAROT_CARDS:
        up = card.get("upright") or {}
        rev = card.get("reversed") or {}
        if not isinstance(up, dict):
            up = {}
        if not isinstance(rev, dict):
            rev = {}
        up_gen = up.get("general", "")
        up_car = up.get("career", "")
        up_lov = up.get("love", "")
        rev_gen = rev.get("general", "")
        one_liner = card.get("one_liner", "")
        if isinstance(one_liner, dict):
            one_liner = one_liner.get("en", "")
        rem = card.get("remedy", "")
        if isinstance(rem, dict):
            rem = rem.get("action_en", "")
        txt = (
            f"Tarot Card: {card.get('name')} ({card.get('arcana')} Arcana, Suit: {card.get('suit')}, "
            f"Element: {card.get('element')}, Numero: {card.get('numerology')}).\n"
            f"Astrology: {card.get('astrology', '')} | Vedic Graha: {card.get('vedic_graha', '')}.\n"
            f"Timing: {card.get('timing_window', '')} ({card.get('timing_speed', '')}, {card.get('timing_season', '')}) | "
            f"Yes/No: {card.get('yes_no', '')}.\n"
            f"Essence: {one_liner}\n"
            f"Upright: {up_gen} Career: {up_car} Love: {up_lov}\n"
            f"Reversed: {rev_gen}\n"
            f"Vedic Remedy: {rem}"
        )
        b.add_chunked(
            base_title=f"Tarot Card: {card.get('name')}",
            category="tarot",
            text=txt,
            tags=["tarot", str(card.get("suit", "")).lower(), str(card.get("arcana", "")).lower()],
            source_file="app/services/tarot/cards_data.py",
        )

    # 7. Name Sound & Phonetic Numerology Canon + RESOURCES-MASTER Numerology Tables
    name_canon = REPO_ROOT / "Resource Documents" / "NAME-SOUND-NUMEROLOGY-CANON.md"
    if name_canon.exists():
        md = name_canon.read_text(encoding="utf-8")
        for heading, body in _split_markdown_by_heading(md, heading_prefix="## "):
            b.add_chunked(
                base_title=f"Name Sound Numerology: {heading or 'Guide'}",
                category="numerology",
                text=body,
                tags=["numerology", "chaldean", "name_sound", "royal_compound"],
                source_file="NAME-SOUND-NUMEROLOGY-CANON.md",
            )

    res_master = REPO_ROOT / "Resource Documents" / "RESOURCES-MASTER.md"
    if res_master.exists():
        md = res_master.read_text(encoding="utf-8")
        for heading, body in _split_markdown_by_heading(md, heading_prefix="## "):
            if any(k in heading.lower() for k in ("mulank", "ready-to-code", "numro", "driver", "matrix", "vastu", "matchmaking")):
                b.add_chunked(
                    base_title=f"Client Numerology Reference: {heading}",
                    category="numerology",
                    text=body,
                    tags=["numerology", "mulank", "bhagyank", "master_reference"],
                    source_file="RESOURCES-MASTER.md",
                )

    # 8. In-Repo KP, Kalapurusha, Nakshatra, Rashi & Matchmaking Rules
    kp_lines = []
    for i, r in enumerate(KP_BASIC_RULES, start=1):
        kp_lines.append(f"{i}. {r.get('en', '')} ({r.get('bn', '')})")
    for h_idx, h_dict in enumerate(KP_HOUSE_SIGNIFICATIONS, start=1):
        kp_lines.append(f"KP House {h_idx}: {h_dict.get('en', '')} ({h_dict.get('bn', '')})")
    b.add_chunked(
        base_title="KP Astrology: Core Sub-Lord & 12-House Cuspal Significations",
        category="kundli",
        text="\n".join(kp_lines),
        tags=["kundli", "kp_astrology", "sublord", "cusp"],
        source_file="app/services/astrology/client_rules.py",
    )

    kala_lines = [
        f"Sign/House {idx}: {item.get('en', '')} / {item.get('bn', '')} / {item.get('hi', '')}"
        for idx, item in enumerate(KALAPURUSHA, start=1)
    ]
    b.add_chunked(
        base_title="Kalapurusha Natural Zodiac Body Map (12 Signs/Houses)",
        category="kundli",
        text="\n".join(kala_lines),
        tags=["kundli", "kalapurusha", "houses"],
        source_file="app/services/astrology/client_rules.py",
    )

    guna_lines = []
    for g_key, g_val in GUNA_VARIANTS.items():
        if isinstance(g_val, dict):
            note = (g_val.get("note") or {}).get("en", "")
            guna_lines.append(
                f"{g_key} ({g_val.get('source', '')}): Sattvik={g_val.get('sattvik', [])}; "
                f"Rajasik={g_val.get('rajasik', [])}; Tamasik={g_val.get('tamasik', [])}. {note}"
            )
    if guna_lines:
        b.add_chunked(
            base_title="Rashi Triguna Classification (Sattvik, Rajasik, Tamasik)",
            category="rashi",
            text="\n".join(guna_lines),
            tags=["rashi", "guna", "sattvik", "rajasik", "tamasik"],
            source_file="app/services/astrology/client_rules.py",
        )

    nak_by_idx: dict[int, list[str]] = {}
    for tech in NAK_TECHNIQUES:
        n_idx = int(tech.get("nak", 0))
        rule = tech.get("rule") or {}
        nak_name = NAKSHATRA_NAMES[n_idx] if 0 <= n_idx < len(NAKSHATRA_NAMES) else f"Nakshatra {n_idx + 1}"
        entry = (
            f"[{nak_name} #{tech.get('no', '')} ({tech.get('theme', '')})]: "
            f"{rule.get('en', '')} ({rule.get('bn', '')})"
        )
        nak_by_idx.setdefault(n_idx, []).append(entry)

    for n_idx, entries in nak_by_idx.items():
        nak_name = NAKSHATRA_NAMES[n_idx] if 0 <= n_idx < len(NAKSHATRA_NAMES) else f"Nakshatra {n_idx + 1}"
        b.add_chunked(
            base_title=f"{nak_name} Nakshatra Predictive Techniques",
            category="nakshatra",
            text="\n".join(entries),
            tags=["nakshatra", nak_name.lower(), "predictive_technique"],
            source_file="app/services/astrology/client_nakshatra_rules.py",
        )

    for idx, r_data in enumerate(RASHIS_DATA):
        dig = RASHI_PLANETARY_DIGNITIES[idx] if idx < len(RASHI_PLANETARY_DIGNITIES) else {}
        ex = ", ".join(dig.get("exalted", {}).get("en", [])) or "None"
        deb = ", ".join(dig.get("debilitated", {}).get("en", [])) or "None"
        moola = dig.get("moolatrikona", {}).get("en", "None")
        txt = (
            f"Rashi: {r_data.get('name_en', '')} ({r_data.get('name_bn', '')} / {r_data.get('name_hi', '')}). "
            f"Lord: {r_data.get('lord', '')} | Element: {r_data.get('element', '')} | Modality: {r_data.get('modality', '')}.\n"
            f"Exalted: {ex} | Debilitated: {deb} | Moolatrikona: {moola}.\n"
            f"Overview: {r_data.get('overview', '')} Remedies: {r_data.get('beneficial_actions_and_remedies', '')}\n"
            f"Lucky: Color {r_data.get('lucky_color', '')}, Day {r_data.get('lucky_day', '')}, Gem {r_data.get('lucky_gemstone', '')}, Deity {r_data.get('ruling_deity', '')}."
        )
        b.add_chunked(
            base_title=f"Rashi Canon: {r_data.get('name_en', idx)}",
            category="rashi",
            text=txt,
            tags=["rashi", str(r_data.get("name_en", "")).lower(), "dignity"],
            source_file="app/services/astrology/rashi_rules.py",
        )

    b.add_chunked(
        base_title="Vimshottari Mahadasha Cycle & Planetary Years (120 Years)",
        category="kundli",
        text=(
            "Vimshottari Mahadasha spans 120 years in fixed planetary sequence starting from Moon's Nakshatra lord:\n"
            + ", ".join(f"{lord}: {yrs} years" for lord, yrs in DASHA_YEARS.items())
            + ". Order: Ketu -> Venus -> Sun -> Moon -> Mars -> Rahu -> Jupiter -> Saturn -> Mercury."
        ),
        tags=["kundli", "dasha", "vimshottari"],
        source_file="app/services/astrology/rashi_rules.py",
    )

    # 9. Clean Ashtakoot 36-Guna & Manglik Cancellation + MahaVastu 16-Zone Specs
    b.add_chunked(
        base_title="Matchmaking: Ashtakoot 36-Guna System & Dosha Cancellations",
        category="matchmaking",
        text=(
            "Ashtakoot Kundli Milan evaluates 8 Kootas totaling 36 Gunas: "
            "Varna (1 point - spiritual ego/temperament), Vashya (2 points - mutual magnetism/control), "
            "Tara (3 points - longevity/destiny harmony), Yoni (4 points - physical/temperamental intimacy), "
            "Graha Maitri (5 points - mental friendship between Moon sign lords), Gana (6 points - Deva/Manushya/Rakshasa nature), "
            "Bhakoot (7 points - family wealth/emotional flow; 2/12 Dwirdwadash, 5/9 Navapanchama, 6/8 Shadashtaka form dosha), "
            "Nadi (8 points - Adi/Madhya/Antya genetic health; same Nadi is Nadi Dosha).\n\n"
            "Score Bands: Below 18 = Not Recommended; 18-24 = Average/Acceptable; 25-32 = Very Good; 33-36 = Excellent.\n\n"
            "Major Nadi Dosha Cancellations: Same Moon Rashi with different Nakshatras, same Nakshatra with different Moon Rashis, "
            "different Charan/Pada in the same Nakshatra, or mutual friendship (Graha Maitri 5/5) between Rashi lords.\n\n"
            "Bhakoot Dosha Cancellation: Cancelled if both charts have the same Rashi lord or mutually friendly Rashi lords.\n\n"
            "Manglik Dosha (Mars in 1, 2, 4, 7, 8, 12 from Lagna/Moon/Venus): Cancelled when Mars is in own/exalted sign "
            "(Aries, Scorpio, Capricorn), aspected by benefic Jupiter, both partners have Manglik placement, or in Lagna 1/2/12 exceptions by sign."
        ),
        tags=["matchmaking", "ashtakoot", "nadi_dosha", "bhakoot", "manglik"],
        source_file="curated/matchmaking_spec",
    )

    b.add_chunked(
        base_title="Palmistry: Marriage Line Rule Cards (Cards 1 to 12)",
        category="palmistry",
        text=(
            "1. Single Deep Line midway between Heart Line & Pinky root: Loyal, enduring marriage.\n"
            "2. Fork at start: Initial delays/misunderstandings. Fork inside palm: Separation of temperaments.\n"
            "3. Island on Marriage Line: Emotional grief or partner illness.\n"
            "4. Drooping toward/cutting Heart Line: Deep anguish or sudden partner loss.\n"
            "5. Moon line cutting Fate Line: Bond with stranger/foreigner shifting destiny.\n"
            "6. Upward curve toward Pinky: Native values autonomy/spiritual-career goals.\n"
            "7. Two Parallel Strong Lines: Two equally profound attachments.\n"
            "8. Black Dot/Cross: Family opposition or sudden disruption.\n"
            "9. Ascending Fine Branches: Prosperity & fortune post-marriage.\n"
            "10. Descending Branches: Partner health requires care.\n"
            "11. Two Equal Marriage Lines: Two deep long-term partnerships.\n"
            "12. Chained/Broken Line: Initial instability before mature commitment."
        ),
        tags=["palmistry", "marriage_line", "client_cards"],
        source_file="Plam Reading/marriagepalmistry.zip",
    )

    # 10. Siddh Jyotish Sutra & Upay Canon (80p Compendium)
    siddh_canon_path = REPO_ROOT / "Resource Documents" / "SIDDH-JYOTISH-SUTRA-CANON.md"
    if siddh_canon_path.exists():
        b.add_chunked(
            base_title="Siddh Jyotish Sutra & Upay Canon",
            category="lal_kitab",
            text=clean_source_text(siddh_canon_path.read_text(encoding="utf-8", errors="ignore")),
            tags=["siddh_sutra", "lal_kitab", "medical_astrology", "astro_vastu", "gochar", "remedies"],
            source_file="Resource Documents/SIDDH-JYOTISH-SUTRA-CANON.md",
        )

    # 11. Bhrigu Nandi Nadi (BNN) & Medical Astrology Master Canon (all 8 files)
    bnn_canon_path = REPO_ROOT / "Resource Documents" / "BNN-NAADI-CANON.md"
    if bnn_canon_path.exists():
        bnn_md = bnn_canon_path.read_text(encoding="utf-8", errors="ignore")
        for heading, body in _split_markdown_by_heading(bnn_md, heading_prefix="## "):
            if "Source Inventory" in heading:
                continue
            # Clean markdown formatting that might trigger OCR noise heuristics or collapse bullets
            clean_body = re.sub(r"`([^`]+)`", r"\1", body)
            clean_body = re.sub(r"\*\*([^*]+)\*\*", r"\1", clean_body)
            clean_body = re.sub(r"\n(?=- |1\. |\d+\. |### )", "\n\n", clean_body)
            clean_body = clean_body.replace("|", " · ").replace("---", "")
            b.add_chunked(
                base_title=f"Bhrigu Nandi Nadi (BNN): {heading or 'Core Rules'}",
                category="bnn_nadi",
                text=clean_body,
                tags=["bnn", "bnn_nadi", "bhrigu_nandi_nadi", "marriage", "foreign_travel", "childbirth", "property", "medical_astrology", "retrograde"],
                source_file="Resource Documents/BNN-NAADI-CANON.md",
                chunk_size=750,
                overlap=80,
            )

    # Save gzipped bundle cleanly
    counts: dict[str, int] = {}
    for d in b.docs:
        counts[d["category"]] = counts.get(d["category"], 0) + 1

    payload = {
        "version": BUNDLE_VERSION,
        "total_docs": len(b.docs),
        "category_counts": counts,
        "docs": b.docs,
    }
    BUNDLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(BUNDLE_PATH, "wt", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))

    return b.docs, counts


if __name__ == "__main__":
    docs, counts = build_bundle()
    max_len = max((len(d["content"]) for d in docs), default=0)
    min_len = min((len(d["content"]) for d in docs), default=0)
    size_kb = BUNDLE_PATH.stat().st_size / 1024.0
    print(f"Built {BUNDLE_PATH.name} v{BUNDLE_VERSION}: total={len(docs)} docs, size={size_kb:.1f} KB")
    print(f"Length range: {min_len}..{max_len} chars")
    print("By category:", dict(sorted(counts.items(), key=lambda x: -x[1])))
