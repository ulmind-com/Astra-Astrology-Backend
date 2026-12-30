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
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.data.face_rules_seed import RULES as FACE_RULES_SEED  # noqa: E402
from app.data.palm_rules_seed import PALM_RULES_SEED  # noqa: E402
from app.services.ai.knowledge_service import _chunk_text, _split_long  # noqa: E402
from app.services.ai.retrieval import doc_content_hash, expand, tokenize  # noqa: E402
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
from app.services.astrology.daily_horoscope import _EKADASHI_NAMES  # noqa: E402
from app.services.astrology.festival_calculator import (  # noqa: E402
    FESTIVAL_DEFINITIONS,
)
from app.services.astrology.gochar import (  # noqa: E402
    NO_VEDHA as GOCHAR_NO_VEDHA,
    VEDHA as GOCHAR_VEDHA,
)
from app.services.astrology.jaimini import YOGINIS  # noqa: E402
from app.services.astrology.kundli_matching_service import RAJJU_ANATOMY  # noqa: E402
from app.services.astrology.lal_kitab_data import (  # noqa: E402
    LAL_KITAB_COMBINATIONS,
    SPECIAL_MAHAUPAY,
    get_gomti_chakra_remedies,
    translate_remedy,
)
from app.services.astrology.lal_kitab_rules import (  # noqa: E402
    ARTIFICIAL_PLANETS,
    ASPECTS as LK_ASPECTS,
    BLANK_HOUSE_MAKES_DORMANT,
    BLIND_COMBINATIONS,
    CYCLE_35,
    DEBILITATED_IN as LK_DEBILITATED,
    DEBT_REMEDY_RULES,
    DEBTS as LK_DEBTS,
    EXALTED_IN as LK_EXALTED,
    FIXED_HOUSES as LK_PAKKA_GHAR,
    HOUSE_AWAKENER,
    HOUSE_RELATIONS as LK_HOUSE_RELATIONS,
    PLANET_ATTRIBUTES as LK_PLANET_ATTRS,
    RELATIONS as LK_RELATIONS,
)
from app.data import foreign_travel_text as ftt, palm_rules_extra as pre  # noqa: E402
from app.services.astrology import (  # noqa: E402
    bnn_natal_engine as bnn_mod,
    dasha_extensions as dasha_ext,
    foreign_yoga,
    kp_extensions as kp_ext,
    kundli_enrichment as k_enrich,
    name_correction as name_corr,
    numerology_advanced as num_adv,
    numerology_digits as num_dig,
    numerology_profiles as num_prof,
    tajika as tajika_mod,
    vastu_compass as v_comp,
    vastu_entrance_padas as v_padas,
)
from app.services.astrology.muhurat_engine import (  # noqa: E402
    CHOGHADIYA_META,
    DAY_CHOGHADIYA_ORDER,
    NIGHT_CHOGHADIYA_ORDER,
)
from app.services.astrology.nakshatra_rules import (  # noqa: E402
    DISPOSITIONS_MASTER,
    NAKSHATRAS_MASTER,
    TARABALA_DEFINITIONS,
)
from app.services.astrology.numerology_engine import (  # noqa: E402
    AUSPICIOUS_SOUNDS,
    COMPOUND_NAMES,
    FRIENDSHIP_TABLE,
    INAUSPICIOUS_SOUNDS,
    LETTER_PROFILES,
    MULANK_MASTER,
)
from app.services.astrology.rashi_rules import (  # noqa: E402
    DASHA_YEARS,
    RASHI_PLANETARY_DIGNITIES,
    RASHIS_DATA,
)
from app.services.astrology.siddh_sutras import (  # noqa: E402
    JUPITER_NATAL_PLANET_EFFECTS,
    SATURN_NATAL_PLANET_EFFECTS,
)
from app.services.astrology.siddh_sutras_data import (  # noqa: E402
    CAREER_FIELD_BY_PLANET,
    CONJUNCTION_PAIR_SUTRAS,
    H4_HOME_PROFILE,
    H11_SPOUSE_PREFERENCE,
    KETU_DETACHMENT_BY_SIGN,
    LAGNA_SUTRAS,
    NAME_INITIAL_SUTRAS,
    PENDING_KARMA_BY_HOUSE,
    PLANET_HOUSE_SUTRAS,
    RAHU_5TH_ILLUSION,
    RETROGRADE_SUTRAS,
    SIGN_IN_HOUSE_RULES,
)
from app.services.astrology.vastu_engine import (  # noqa: E402
    ASTROVASTU_RULES,
    MEDICAL_VASTU_CATALOG,
    PADA_DEFINITIONS,
    ROOM_EVALUATION_RULES,
    VASTU_REMEDIES_CATALOG,
    ZONE_METADATA,
)
from app.services.astrology.vastu_mandala import DEVTA_ENTRIES  # noqa: E402
from app.services.astrology.vastu_tips_data import (  # noqa: E402
    CATEGORY_LABEL as VASTU_TIP_CATS,
    GROUP_LABEL as VASTU_TIP_GROUPS,
    TIPS as VASTU_120_TIPS,
)
from app.services.astrology.vastu_zone_effects import (  # noqa: E402
    ZONE_EFFECTS as VASTU_ZONE_EFFECTS,
)
from app.services.astrology.vedic_numerology import (  # noqa: E402
    VEDIC_CELL_META,
    VEDIC_YOGAS_DEF,
)
from app.services.tarot.cards_data import ALL_TAROT_CARDS  # noqa: E402

BUNDLE_VERSION = 7
BUNDLE_PATH = BACKEND_ROOT / "app" / "data" / "ai_knowledge_bundle.json.gz"
VECTORS_PATH = BACKEND_ROOT / "app" / "data" / "ai_knowledge_vectors.npz"

MAX_CHUNK_CHARS = 900
MIN_CHUNK_CHARS = 75

# Files known to be non-astrological (vendor API research), PII reports,
# broken legacy CMap / KrutiDev font extractions (superseded by OCR/decoded files),
# empty scans, or strict duplicates.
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
        "name-01.txt",
        "rashi/mobile-number-num.txt",
        "kundli/Nakshatra-Predictive-Techniques-Part-2.txt",
        "kundli/Predictive-Techniques-of-Nakshatras.txt",
    }
)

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
    text = re.sub(r"[\u0250-\u02af]", "", text)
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


def _prepare_markdown_for_bundle(md_text: str) -> str:
    """Strips Markdown syntax that could trigger noise checks and spaces out bullet items."""
    text = re.sub(r"`([^`]+)`", r"\1", md_text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"[🔮🪐🌟🏡👨‍👩‍👧🩺⚠️🔍💺✅❌📱♦️]+", " ", text)
    text = re.sub(r"\n(?=- |\d+\. |### |#### )", "\n\n", text)
    text = text.replace("|", " · ").replace("---", "")
    return clean_source_text(text)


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
        ("siddh", "kundli"),
        ("lal-kitab", "lal_kitab"),
        ("lal_kitab", "lal_kitab"),
        ("kp", "kundli"),
        ("kaal-purusha", "kundli"),
        ("gochar", "gochar"),
        ("panchang", "panchang"),
        ("muhurat", "panchang"),
        ("tarot", "tarot"),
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


def _build_semantic_vectors(
    docs: list[dict[str, Any]],
    *,
    dim: int = 256,
    max_vocab: int = 6000,
) -> Path:
    """Computes Int8-quantized 256-dim Randomized SVD semantic index via pure NumPy."""
    n_docs = len(docs)
    tokenized_docs: list[Counter[str]] = []
    df_counts: Counter[str] = Counter()

    for d in docs:
        raw_text = f"{d.get('title', '')} {' '.join(d.get('tags') or [])} {d.get('content', '')}"
        terms = expand(tokenize(raw_text))
        counts = Counter(terms)
        tokenized_docs.append(counts)
        for t in counts:
            df_counts[t] += 1

    max_df = max(10, int(n_docs * 0.45))
    scored_vocab: list[tuple[float, str]] = []
    for term, df in df_counts.items():
        if df < 2 or df > max_df:
            continue
        idf = math.log((1.0 + n_docs) / (1.0 + df)) + 1.0
        scored_vocab.append((idf * math.log1p(df), term))

    scored_vocab.sort(reverse=True)
    vocab_terms = [t for _, t in scored_vocab[:max_vocab]]
    term_to_idx = {t: i for i, t in enumerate(vocab_terms)}
    term_idf = np.asarray(
        [math.log((1.0 + n_docs) / (1.0 + df_counts[t])) + 1.0 for t in vocab_terms],
        dtype=np.float32,
    )

    n_vocab = len(vocab_terms)
    mat = np.zeros((n_docs, n_vocab), dtype=np.float32)
    for row_i, counts in enumerate(tokenized_docs):
        for term, cnt in counts.items():
            col_j = term_to_idx.get(term)
            if col_j is not None:
                mat[row_i, col_j] = (1.0 + math.log(cnt)) * term_idf[col_j]

    row_norms = np.linalg.norm(mat, axis=1, keepdims=True)
    row_norms[row_norms == 0] = 1.0
    mat /= row_norms

    # Fast Randomized SVD with 1 power iteration (sub-second on ~4500 x 6000)
    target_k = min(dim, n_docs - 1, n_vocab - 1)
    oversample = min(target_k + 32, n_vocab)
    rng = np.random.default_rng(42)
    omega = rng.standard_normal((n_vocab, oversample), dtype=np.float32)
    y_proj = mat @ omega
    q_mat, _ = np.linalg.qr(y_proj, mode="reduced")
    # Power iteration for cleaner singular subspace separation
    z_proj = mat.T @ q_mat
    qz, _ = np.linalg.qr(z_proj, mode="reduced")
    y2 = mat @ qz
    q_mat, _ = np.linalg.qr(y2, mode="reduced")

    b_mat = q_mat.T @ mat
    u_hat, s_vals, vt = np.linalg.svd(b_mat, full_matrices=False)
    u_k = q_mat @ u_hat[:, :target_k]
    d_dense = u_k * s_vals[:target_k]

    d_norms = np.linalg.norm(d_dense, axis=1, keepdims=True)
    d_norms[d_norms == 0] = 1.0
    d_dense /= d_norms

    # Scalar Int8 quantization per row -> ~1.1 MB total on disk/RAM
    max_abs = np.max(np.abs(d_dense), axis=1)
    max_abs[max_abs == 0] = 1.0
    scales = (max_abs / 127.0).astype(np.float32)
    docs_int8 = np.clip(np.rint(d_dense / scales[:, None]), -127, 127).astype(np.int8)

    term_proj = vt[:target_k, :].T.astype(np.float16)
    doc_hashes = np.asarray([doc_content_hash(d["content"]) for d in docs])

    VECTORS_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        VECTORS_PATH,
        docs_int8=docs_int8,
        docs_scale=scales,
        term_proj=term_proj,
        term_idf=term_idf,
        vocab_terms=np.asarray(vocab_terms),
        doc_hashes=doc_hashes,
    )
    return VECTORS_PATH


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
            if rel == "vastu-a0df3a72402320df.txt":
                raw = "\n".join(
                    ln.strip()
                    for ln in raw.splitlines()
                    if ln.strip()
                    and "#N/A" not in ln
                    and not ln.strip().startswith("=====")
                    and not re.fullmatch(
                        r"(?:Yes|No|Remedy|EAST|ENE|ESE|NE|NNE|NNW|NORTH|NW|SE|SOUTH|SSE|SSW|SW|WEST|WNW|WSW|Mirror|Bath|Shaft\d+|Balcony\d+)",
                        ln.strip(),
                    )
                )
            title_base = file_path.stem.replace("-", " ").replace("_", " ").title()
            b.add_chunked(
                base_title=title_base,
                category=cat,
                text=raw,
                tags=[cat, file_path.stem.lower(), "client_resource"],
                source_file=rel,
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
                text=_prepare_markdown_for_bundle(body),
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

    # 7. Name Sound & Phonetic Numerology Canon + Complete RESOURCES-MASTER Rule Reference
    name_canon = REPO_ROOT / "Resource Documents" / "NAME-SOUND-NUMEROLOGY-CANON.md"
    if name_canon.exists():
        md = name_canon.read_text(encoding="utf-8")
        for heading, body in _split_markdown_by_heading(md, heading_prefix="## "):
            if "Table of Contents" in heading or "Engine Architecture" in heading:
                continue
            b.add_chunked(
                base_title=f"Name Sound Numerology: {heading or 'Guide'}",
                category="numerology",
                text=_prepare_markdown_for_bundle(body),
                tags=["numerology", "chaldean", "name_sound", "royal_compound"],
                source_file="NAME-SOUND-NUMEROLOGY-CANON.md",
            )

    res_master = REPO_ROOT / "Resource Documents" / "RESOURCES-MASTER.md"
    if res_master.exists():
        md = res_master.read_text(encoding="utf-8")
        for heading, body in _split_markdown_by_heading(md, heading_prefix="## "):
            hl = heading.lower()
            if not any(
                k in hl
                for k in (
                    "mulank",
                    "ready-to-code",
                    "numro",
                    "driver",
                    "matrix",
                    "vastu",
                    "matchmaking",
                    "11.",
                    "12.",
                    "15.",
                    "16.",
                    "18.",
                    "19.",
                    "20.",
                    "22.",
                    "23.",
                    "24.",
                )
            ):
                continue
            cat = "numerology"
            if "vastu" in hl or "compass" in hl:
                cat = "vastu"
            elif "rashi" in hl:
                cat = "rashi"
            elif "nakshatra" in hl:
                cat = "nakshatra"
            elif "face" in hl:
                cat = "face_reading"
            elif "palm" in hl:
                cat = "palmistry"
            elif "matchmaking" in hl:
                cat = "matchmaking"
            elif "bnn" in hl or "bhrigu" in hl:
                cat = "bnn_nadi"
            b.add_chunked(
                base_title=f"Master Resource Reference: {heading}",
                category=cat,
                text=_prepare_markdown_for_bundle(body),
                tags=[cat, "master_reference", "client_resource"],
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

    # 10. Siddh Jyotish Sutra & Upay Canon (Markdown + All Structured Python Rule Tables)
    siddh_canon_path = REPO_ROOT / "Resource Documents" / "SIDDH-JYOTISH-SUTRA-CANON.md"
    if siddh_canon_path.exists():
        b.add_chunked(
            base_title="Siddh Jyotish Sutra & Upay Canon",
            category="lal_kitab",
            text=_prepare_markdown_for_bundle(siddh_canon_path.read_text(encoding="utf-8", errors="ignore")),
            tags=["siddh_sutra", "lal_kitab", "medical_astrology", "astro_vastu", "gochar", "remedies"],
            source_file="Resource Documents/SIDDH-JYOTISH-SUTRA-CANON.md",
        )

    siddh_lines = []
    for asc_i, entries in LAGNA_SUTRAS.items():
        for _code, ref, _cat, t_tri, d_tri in entries:
            siddh_lines.append(f"[{ref} | Lagna {asc_i}]: {t_tri[0]} ({t_tri[1]}) — {d_tri[0]} ({d_tri[1]})")
    for (pl, h), (_code, ref, t_tri, d_tri) in PLANET_HOUSE_SUTRAS.items():
        siddh_lines.append(f"[{ref} | {pl} in H{h}]: {t_tri[0]} ({t_tri[1]}) — {d_tri[0]} ({d_tri[1]})")
    for sg, (_code, ref, t_tri, d_tri) in SIGN_IN_HOUSE_RULES.items():
        siddh_lines.append(f"[{ref} | Sign {sg}]: {t_tri[0]} — {d_tri[0]} ({d_tri[1]})")
    for p1, p2, _code, ref, t_tri, d_tri in CONJUNCTION_PAIR_SUTRAS:
        siddh_lines.append(f"[{ref} | {p1}+{p2}]: {t_tri[0]} — {d_tri[0]} ({d_tri[1]})")
    for pl, (_code, ref, t_tri, d_tri) in RETROGRADE_SUTRAS.items():
        siddh_lines.append(f"[{ref} | Retro {pl}]: {t_tri[0]} — {d_tri[0]} ({d_tri[1]})")
    for h_num, pk_tri in PENDING_KARMA_BY_HOUSE.items():
        siddh_lines.append(f"[Pending Karma H{h_num}]: {pk_tri[0]} ({pk_tri[1]} / {pk_tri[2]})")
    for pl, cf_tri in CAREER_FIELD_BY_PLANET.items():
        siddh_lines.append(f"[Siddh Career Field {pl}]: {cf_tri[0]} ({cf_tri[1]})")
    for ch, (ref, t_tri, d_tri) in NAME_INITIAL_SUTRAS.items():
        siddh_lines.append(f"[{ref} | Initial {ch}]: {t_tri[0]} — {d_tri[0]} ({d_tri[1]})")
    for r_k, r_t in RAHU_5TH_ILLUSION.items():
        siddh_lines.append(f"[Rahu 5th Illusion {r_k}]: {r_t[0]} ({r_t[1]})")
    for k_s, k_t in KETU_DETACHMENT_BY_SIGN.items():
        siddh_lines.append(f"[Ketu Detachment Sign {k_s}]: {k_t[0]} ({k_t[1]})")
    for sp_k, sp_t in H11_SPOUSE_PREFERENCE.items():
        siddh_lines.append(f"[11th Sign Spouse Trait {sp_k}]: {sp_t[0]} ({sp_t[1]})")
    for h4_k, h4_t in H4_HOME_PROFILE.items():
        siddh_lines.append(f"[4th House Home Profile {h4_k}]: {h4_t[0]} ({h4_t[1]})")
    for pl, eff_tri in JUPITER_NATAL_PLANET_EFFECTS.items():
        siddh_lines.append(f"[BNN Jupiter Transit -> Natal {pl}]: {eff_tri[0]} ({eff_tri[1]} / {eff_tri[2]})")
    for pl, eff_tri in SATURN_NATAL_PLANET_EFFECTS.items():
        siddh_lines.append(f"[BNN Saturn Transit -> Natal {pl}]: {eff_tri[0]} ({eff_tri[1]} / {eff_tri[2]})")
    b.add_chunked(
        base_title="Siddh Jyotish Sutras #1-#704 & Lagna Gochar Canon",
        category="kundli",
        text="\n\n".join(siddh_lines),
        tags=["kundli", "siddh_sutra", "gochar", "retrograde", "name_initial", "astro_vastu"],
        source_file="app/services/astrology/siddh_sutras_data.py",
        chunk_size=750,
        overlap=80,
    )

    # 11. Bhrigu Nandi Nadi (BNN) & Medical Astrology Master Canon (all 8 files)
    bnn_canon_path = REPO_ROOT / "Resource Documents" / "BNN-NAADI-CANON.md"
    if bnn_canon_path.exists():
        bnn_md = bnn_canon_path.read_text(encoding="utf-8", errors="ignore")
        for heading, body in _split_markdown_by_heading(bnn_md, heading_prefix="## "):
            if "Source Inventory" in heading:
                continue
            b.add_chunked(
                base_title=f"Bhrigu Nandi Nadi (BNN): {heading or 'Core Rules'}",
                category="bnn_nadi",
                text=_prepare_markdown_for_bundle(body),
                tags=["bnn", "bnn_nadi", "bhrigu_nandi_nadi", "marriage", "foreign_travel", "childbirth", "property", "medical_astrology", "retrograde"],
                source_file="Resource Documents/BNN-NAADI-CANON.md",
                chunk_size=750,
                overlap=80,
            )

    # 11b. Badhak planet (Badhakesh): its rules only, not the notes on code and files
    badhak_canon = REPO_ROOT / "Resource Documents" / "BADHAK-PLANET-CANON.md"
    if badhak_canon.exists():
        for heading, body in _split_markdown_by_heading(
            badhak_canon.read_text(encoding="utf-8", errors="ignore"), heading_prefix="## "
        ):
            if not heading.startswith(("1.", "2.", "3.", "4.", "5.")):
                continue
            b.add_chunked(
                base_title=f"Badhak Planet: {heading.split('. ', 1)[-1]}",
                category="kundli",
                text=_prepare_markdown_for_bundle(body),
                tags=["kundli", "badhak", "badhakesh", "dosha", "dasha"],
                source_file="BADHAK-PLANET-CANON.md",
                chunk_size=750,
                overlap=80,
            )
        b.add_chunked(
            base_title="Badhak Planet: never wear its gemstone",
            category="kundli",
            text=(
                "Never wear the gemstone of the Badhak planet (बाधक ग्रह का रत्न कभी नहीं पहनना चाहिए / "
                "বাধক গ্রহের রত্ন কখনো পরা উচিত নয়). Use its mantra and charity instead. By Lagna: Aries and Taurus "
                "no Blue Sapphire; Gemini and Virgo no Yellow Sapphire; Cancer and Aquarius no Diamond; Leo and "
                "Capricorn no Red Coral; Libra no Ruby; Scorpio no Pearl; Sagittarius and Pisces no Emerald. "
                "This holds even when that planet rules the 9th or 10th house."
            ),
            tags=["kundli", "badhak", "badhakesh", "gemstone", "ratna", "remedy"],
            source_file="BADHAK-PLANET-CANON.md",
            chunk_size=750,
            overlap=80,
        )

    # 12. Face Reading Master Canon (43 Moles M/F, 3 Zones, 12 Palaces, ABCDE)
    face_canon_path = REPO_ROOT / "Resource Documents" / "FACE-READING-CANON.md"
    if face_canon_path.exists():
        face_md = face_canon_path.read_text(encoding="utf-8", errors="ignore")
        for heading, body in _split_markdown_by_heading(face_md, heading_prefix="## "):
            if heading.startswith(("0.", "7.", "8.", "9.", "10.", "11.", "12.", "14.")):
                continue
            b.add_chunked(
                base_title=f"Face Reading Canon: {heading or 'Rules'}",
                category="face_reading",
                text=_prepare_markdown_for_bundle(body),
                tags=["face_reading", "moleology", "til", "12_palaces", "samudrika"],
                source_file="FACE-READING-CANON.md",
                chunk_size=750,
                overlap=80,
            )

    # 13. Lal Kitab Complete House Remedies Canon + 1952 Lal Kitab v2 Tables
    lk_remedies_canon = REPO_ROOT / "Resource Documents" / "LAL-KITAB-REMEDIES-CANON.md"
    if lk_remedies_canon.exists():
        lk_md = lk_remedies_canon.read_text(encoding="utf-8", errors="ignore")
        for heading, body in _split_markdown_by_heading(lk_md, heading_prefix="### "):
            b.add_chunked(
                base_title=f"Lal Kitab Upay: {heading or 'Remedies'}",
                category="lal_kitab",
                text=_prepare_markdown_for_bundle(body),
                tags=["lal_kitab", "upay", "remedy", "precautions", "mahaupay"],
                source_file="LAL-KITAB-REMEDIES-CANON.md",
                chunk_size=750,
                overlap=80,
            )

    lk1952_blocks = [
        "1952 Lal Kitab Core Rules: Houses are numbered 1-12 (1=Aries..12=Pisces, signs do not alter house numbering). "
        f"Pakka Ghar (Fixed Houses): {dict(LK_PAKKA_GHAR)}. Exalted: {dict(LK_EXALTED)}. Debilitated: {dict(LK_DEBILITATED)}.",
        "1952 Lal Kitab Planetary Friendships & Enmities: "
        + "; ".join(f"{pl}: friends={v['friends']}, even={v['even']}, enemies={v['enemies']}" for pl, v in LK_RELATIONS.items()),
        f"1952 Lal Kitab Aspects (p.118-121): {list(LK_ASPECTS)}. Mutual House Relations (p.125-127): {LK_HOUSE_RELATIONS}. "
        f"House Awakeners (p.115): {HOUSE_AWAKENER}. Dormant triggers (blank->dormant): {list(BLANK_HOUSE_MAKES_DORMANT)}. "
        f"Blind Chart (Andha Teva, p.208): Malefics in 10th or planet-pairs {list(BLIND_COMBINATIONS[:8])}. 35-Year Cycle: {list(CYCLE_35)}.",
    ]
    for debt in LK_DEBTS:
        lk1952_blocks.append(
            f"Lal Kitab Debt ({debt['source']}) — {debt['name']['en']} ({debt['name']['bn']} / {debt['name']['hi']}): "
            f"Root={debt['root']}, Houses={debt['houses']}, Planets={debt['planets']}. "
            f"Remedy: {debt['remedy']['en']} ({debt['remedy']['bn']} / {debt['remedy']['hi']})."
        )
    lk1952_blocks.append(
        f"Lal Kitab Debt Collective Rule: {DEBT_REMEDY_RULES['en']} ({DEBT_REMEDY_RULES['bn']} / {DEBT_REMEDY_RULES['hi']})."
    )
    for ap in ARTIFICIAL_PLANETS:
        lk1952_blocks.append(
            f"Masnui (Artificial) Planet ({ap['source']}): {ap['pair'][0]} + {ap['pair'][1]} acts as {ap['acts_as']} "
            f"(variant={ap['variant'] or 'standard'})."
        )
    for pl_k, attr in LK_PLANET_ATTRS.items():
        lk1952_blocks.append(
            f"1952 Lal Kitab Planet Attribute ({pl_k}, {attr['source']}): Colour={attr['colour']['en']} ({attr['colour']['bn']}), "
            f"Kind={attr['kind']['en']}, Time={attr['time_of_effect']['en']}."
        )
    b.add_chunked(
        base_title="1952 Lal Kitab Master Tables (Pakka Ghar, Debts, Blind Teva, Masnui, 35-Yr Cycle)",
        category="lal_kitab",
        text="\n\n".join(lk1952_blocks),
        tags=["lal_kitab", "1952", "pakka_ghar", "rin", "debts", "masnui", "teva", "varshphal"],
        source_file="app/services/astrology/lal_kitab_rules.py",
        chunk_size=750,
        overlap=80,
    )

    # 14. Complete Numerology Engines (Compounds 10-100, A-Z, Mulank/Bhagyank, Vedic Grid, 45-Yr Dasha, Mobile Pairs)
    num_blocks = []
    for n_val, c_data in sorted(COMPOUND_NAMES.items()):
        num_blocks.append(
            f"Chaldean Compound Number {n_val} — {c_data.get('name', '')} [{c_data.get('quality', '')}]: {c_data.get('meaning', '')}"
        )
    for m_k, m_d in sorted(MULANK_MASTER.items()):
        num_blocks.append(
            f"Mulank (Driver) {m_k} ({m_d.get('planet', '')} / {m_d.get('planet_hi', '')}): Deity={m_d.get('deity', '')}, "
            f"Metal={m_d.get('metal', '')}, Gem={m_d.get('gemstone', '')}, Colors={m_d.get('colors', '')}, "
            f"Lucky={m_d.get('lucky_numbers', '')}, Unlucky={m_d.get('unlucky_numbers', '')}, Mantra={m_d.get('beej_mantra', '')}, Daan={m_d.get('grains_daan', '')}."
        )
    for n_k, prof_meta in sorted(num_prof.PROFILE_FACTS.items()):
        m_dict = num_prof.MULANK_TEXT.get(n_k, {})
        y_tri = num_prof.YEAR_TEXT.get(n_k, ("", "", ""))
        deity_tri = m_dict.get("deity", ("", "", ""))
        health_tri = m_dict.get("health", ("", "", ""))
        prof_tri = m_dict.get("profession", ("", "", ""))
        daan_tri = m_dict.get("daan", ("", "", ""))
        num_blocks.append(
            f"Mulank / Personal Profile {n_k}: Deity={deity_tri[0]} ({deity_tri[1]}), "
            f"Colors={prof_meta.get('colors')}, Unlucky={prof_meta.get('unlucky_colors')}, "
            f"LuckyNums={prof_meta.get('lucky_numbers')}, Days={prof_meta.get('lucky_days')}, Dates={prof_meta.get('lucky_dates')}, "
            f"Years={prof_meta.get('lucky_years')}, Mantra={prof_meta.get('beej_mantra')} ({prof_meta.get('jap_count')}x), Daan={daan_tri[0]} ({daan_tri[1]}).\n"
            f"Health Tendencies: {health_tri[0]} ({health_tri[1]})\n"
            f"Careers & Professions: {prof_tri[0]} ({prof_tri[1]})\n"
            f"Personal Year {n_k} (EN/BN/HI): {y_tri[0]} ({y_tri[1]} / {y_tri[2]})"
        )
    for d_k, cnt_map in sorted(num_dig.READ.items()):
        w_tri = num_dig.WORK.get(d_k, ("", "", ""))
        h_tri = num_dig.HEALTH.get(d_k, ("", "", ""))
        r_tri = num_dig.REMEDY.get(d_k, ("", "", ""))
        freq_parts = " | ".join(f"{c}x: {t[0]} ({t[1]})" for c, t in sorted(cnt_map.items()))
        num_blocks.append(
            f"Birth Grid Digit {d_k}: {freq_parts}\n"
            f"Work={w_tri[0]} ({w_tri[1]}) | Health={h_tri[0]} ({h_tri[1]}) | Remedy={r_tri[0]} ({r_tri[1]})"
        )
    for row_k, row_tri in num_dig.EMPTY_ROW.items():
        num_blocks.append(f"Vedic Grid Empty Row '{row_k}': {row_tri[0]} ({row_tri[1]} / {row_tri[2]})")
    for ch, lp in sorted(LETTER_PROFILES.items()):
        num_blocks.append(
            f"Letter {ch} (Graha={lp.get('ruling_graha', '')}, Element={lp.get('element', '')}, Dir={lp.get('direction', '')}): "
            f"{lp.get('archetype', '')} — {lp.get('vibration', '')} Vastu: {lp.get('vastu', '')} Health: {lp.get('health', '')}"
        )
    for snd, s_m in AUSPICIOUS_SOUNDS.items():
        num_blocks.append(f"Auspicious Name Sound '{snd}' ({s_m.get('category', '')}, {s_m.get('power', '')}): {s_m.get('meaning', '')}")
    for snd, s_m in INAUSPICIOUS_SOUNDS.items():
        num_blocks.append(f"Inauspicious Name Sound '{snd}' ({s_m.get('category', '')}): {s_m.get('hazard', '')} Remedy: {s_m.get('remedy', '')}")
    for c_k, c_m in VEDIC_CELL_META.items():
        r_tri = num_dig.REMEDY.get(c_k, ("", "", ""))
        num_blocks.append(
            f"Vedic Grid Number {c_k} ({c_m['planet_en']} / {c_m['planet_bn']} / {c_m['planet_hi']}, {c_m['dir_en']}): "
            f"{c_m['trait_en']} ({c_m['trait_bn']} / {c_m['trait_hi']}). Remedy: {r_tri[0]} ({r_tri[1]})."
        )
    for yog in VEDIC_YOGAS_DEF:
        num_blocks.append(
            f"Vedic Grid Yoga {yog['name_en']} ({yog['name_bn']}): {yog['desc_en']} ({yog['desc_bn']})"
        )
    for mob_k, mob_m in FRIENDSHIP_TABLE.items():
        num_blocks.append(
            f"Number {mob_k} friend/neutral/enemy table (names, mobiles, dates): Friends={mob_m.get('friends')}, Neutrals={mob_m.get('neutrals')}, Enemies={mob_m.get('enemies')}."
        )
    b.add_chunked(
        base_title="Numerology Engine Master Tables (Compounds 10-100, Letters, Vedic Grid & Mobile)",
        category="numerology",
        text="\n\n".join(num_blocks),
        tags=["numerology", "compound_numbers", "vedic_grid", "mobile_numerology", "mulank", "bhagyank", "name_sound"],
        source_file="app/services/astrology/numerology_engine.py",
        chunk_size=750,
        overlap=80,
    )

    # 15. Vastu 16-Zone, 32-Pada, Medical Vastu & Room Evaluation Master Canon
    vastu_compass_doc = REPO_ROOT / "Resource Documents" / "REUSABLE-FROM-NEWMERICCOMPASS.md"
    if vastu_compass_doc.exists():
        v_md = vastu_compass_doc.read_text(encoding="utf-8", errors="ignore")
        for heading, body in _split_markdown_by_heading(v_md, heading_prefix="## "):
            if "Executive Summary" in heading:
                continue
            b.add_chunked(
                base_title=f"Vastu 16-Zone & 32-Pada Spec: {heading}",
                category="vastu",
                text=_prepare_markdown_for_bundle(body),
                tags=["vastu", "mahavastu", "32_padas", "16_zones", "38_categories"],
                source_file="REUSABLE-FROM-NEWMERICCOMPASS.md",
                chunk_size=750,
                overlap=80,
            )

    vastu_lines = []
    for pd_d in PADA_DEFINITIONS:
        vastu_lines.append(
            f"Vastu Entrance Pada {pd_d['pada_id']} ({pd_d['quadrant']} {pd_d['center']} deg, Deity={pd_d['deity']}, "
            f"Auspicious={pd_d['auspicious']}): {pd_d['effects']} Challenge: {pd_d['challenge']}."
        )
    for z_k, z_m in ZONE_METADATA.items():
        vastu_lines.append(
            f"MahaVastu Zone {z_k} ({z_m.get('name', '')}, {z_m.get('center', '')} deg, Element={z_m.get('element', '')}): "
            f"Organs={z_m.get('organs', '')}, Life Area/Governs={z_m.get('governs', z_m.get('dosha', ''))}."
        )
    for mv in MEDICAL_VASTU_CATALOG:
        vastu_lines.append(
            f"Medical Vastu ({mv.name_en} / {mv.name_bn}): Zone={mv.affected_zone}, Element={mv.affected_element}, "
            f"Organ={mv.body_organ_bn}, Dosha={mv.dosha}. Root={mv.root_cause_bn}. Remedy={mv.remedy_bn}"
        )
    for av in ASTROVASTU_RULES:
        vastu_lines.append(
            f"Astro-Vastu {av.planet_name_bn} ({av.governing_direction}, {av.element}): {av.importance_during_dasha_bn} | "
            f"Do={'; '.join(av.critical_dos_bn[:3])} | Avoid={'; '.join(av.critical_donts_bn[:2])} | Talisman={av.talismanic_remedy_bn}"
        )
    for vr in VASTU_REMEDIES_CATALOG:
        vastu_lines.append(
            f"Vastu Remedy [{vr.get('category', '')}] {vr.get('title_bn', '')}: {vr.get('action_bn', '')}"
        )
    for r_k, r_m in ROOM_EVALUATION_RULES.items():
        vastu_lines.append(
            f"Vastu Room Placement — {r_k} ({r_m.get('name', '')}): Top Zones={sorted(r_m.get('scores', {}).items(), key=lambda x: -x[1])[:5]}."
        )
    b.add_chunked(
        base_title="Vastu 16-Zone, 32-Pada Entrances, Medical Vastu & Room Scores",
        category="vastu",
        text="\n\n".join(vastu_lines),
        tags=["vastu", "32_padas", "16_zones", "medical_vastu", "astro_vastu", "remedy"],
        source_file="app/services/astrology/vastu_engine.py",
        chunk_size=750,
        overlap=80,
    )

    # 16. 27 Nakshatra Profiles, Tarabala, Yogini Dasha, Jaimini & KP Sub-Lord Rules
    nak_master_lines = []
    for nm in NAKSHATRAS_MASTER:
        nak_master_lines.append(
            f"Nakshatra #{nm['index'] + 1} {nm['name_en']} ({nm['name_bn']} / {nm['name_hi']}): Lord={nm['lord']}, "
            f"Deity={nm['deity_en']}, Gana={nm['gana_en']}, Yoni={nm['yoni_en']}, Nadi={nm['nadi_en']}, "
            f"Mantra={nm['beej_mantra']}, Lucky={nm['lucky_color_en']} / {nm['lucky_gemstone_en']}. "
            f"Overview: {nm['overview']} Careers: {nm['career_fields']} Remedies: {nm['beneficial_actions_and_remedies']}"
        )
    for tb_m in TARABALA_DEFINITIONS:
        nak_master_lines.append(
            f"Tarabala #{tb_m['tara_index']} {tb_m['name_en']} ({tb_m['name_bn']} / {tb_m['name_hi']}, Auspicious={tb_m['is_auspicious']}): "
            f"{tb_m['significance_en']} ({tb_m['significance_bn']})"
        )
    for disp_m in DISPOSITIONS_MASTER:
        nak_master_lines.append(
            f"Nakshatra Disposition {disp_m['disposition_en']} ({disp_m['disposition_bn']}): "
            f"Varna={disp_m['caste_varna_en']}, Dir={disp_m['direction_en']}, Suitable={', '.join(disp_m['suitable_activities_en'][:4])}"
        )
    b.add_chunked(
        base_title="27 Nakshatra Master Profiles, Tarabala & Dispositions",
        category="nakshatra",
        text="\n\n".join(nak_master_lines),
        tags=["nakshatra", "27_nakshatras", "tarabala", "gana", "yoni", "nadi"],
        source_file="app/services/astrology/nakshatra_rules.py",
        chunk_size=750,
        overlap=80,
    )

    extra_kundli_lines = [
        "Jaimini Astrology Canon: Chara Karakas rank 7 planets by highest degree in sign (Atmakaraka AK=Soul/highest, Amatyakaraka AmK=Career, Bhratrukaraka BK=Siblings, Matrukaraka MK=Mother, Putrakaraka PK=Children, Gnatikaraka GK=Obstacles, Darakaraka DK=Spouse). Karakamsha is Atmakaraka's Navamsa (D9) sign. Arudha Lagna shows worldly image; Upapada Lagna (UL=12th Arudha) shows marriage stability.",
        f"Yogini Dasha 36-Year Cycle: 8 Yoginis starting from (Moon Nakshatra + 3) mod 8 — {list(YOGINIS)}.",
        "KP Astrology Sub-Lord Event Rules: Planet gives source, Starlord gives nature/results, Cuspal Sub-Lord (CSL) decides final YES/NO promise. Rahu and Ketu act as agents of conjunct planets, aspecting planets, sign lord, and starlord. Event combinations: Marriage=7th CSL signifying 2,7,11 (denial 1,6,10,12); Job/Career=6th/10th CSL signifying 2,6,10,11; Foreign Travel/Settlement=12th/9th CSL signifying 3,9,12; Property=4th CSL signifying 4,11,12; Dual Ruling Planets combine Birth + Casting Time (Day lord, Moon sign/star/sub, Lagna sign/star/sub).",
    ]
    b.add_chunked(
        base_title="Jaimini Chara Karakas, Yogini Dasha & KP Sub-Lord Promise Canon",
        category="kundli",
        text="\n\n".join(extra_kundli_lines),
        tags=["kundli", "jaimini", "chara_karaka", "yogini_dasha", "kp_astrology", "sublord"],
        source_file="app/services/astrology/jaimini.py",
        chunk_size=750,
        overlap=80,
    )

    # 17. Client Face Infographics & Palmistry Voice Note Biometrics
    b.add_chunked(
        base_title="Face Reading Infographics: 9-Graha Map & 14 Facial Mole Locations",
        category="face_reading",
        text=(
            "9 Graha Planet-Face Map (Basic of Face Reading chart): Ketu = Hair; Mercury = Forehead; "
            "Mars = Eyebrow; Sun = Right Eye; Moon = Left Eye; Jupiter = Nose; Venus = Cheeks; "
            "Rahu = Mouth; Saturn = Jaw.\n\n"
            "14 Facial Mole Meanings: Center of Forehead = Ties with parents/ancestry, social reputation; "
            "Above Eyebrow = Authority, leadership, influence; Inner Eyebrow Area = Siblings, social network support; "
            "Upper Cheekbone = Power, competitiveness; Side of Nostril = Assets, savings luck; "
            "Above Lips = Verbal talent, charm, luck through speech; Center of Chin = Later-life luck, family stability; "
            "Philtrum = Children & descendants luck; Nose Tip = Wealth luck, financial fortune; "
            "Center of Cheek = Relationships, social reputation; Under-Eye = Children luck, romantic affection; "
            "Outer Eye Corner = Romance & marriage luck, partner issues; Nose Bridge = Social status, ambition/drive.\n\n"
            "Lucky vs Unlucky Mole Summary: Forehead=Prosperity/career; Eyebrow=Career progress (lucky) or unstable bond (unlucky); "
            "Eyelid=Good fortune or hardships; Ear=Wealth & romance; Cheek=Kindness & sincerity; Nose=Self-respect & impulsiveness; "
            "Lip=Positive character & prosperity; Chin=Travel & adaptability (or unstable life)."
        ),
        tags=["face_reading", "moleology", "9_grahas", "til", "infographic"],
        source_file="03-Face-Reading-Samudrika/infographics",
        chunk_size=750,
        overlap=80,
    )
    b.add_chunked(
        base_title="Client Palmistry Audio Canon: Hand Length Biometric Height & Loop Rules",
        category="palmistry",
        text=(
            "Client Audio Note 1 (Hand Length -> Stature Formula): Measuring total palm+finger length correlates directly "
            "with native stature — e.g., a female hand length around 17 cm corresponds to 5 ft 0 in to 5 ft 5 in height, "
            "and each incremental palm length band maps proportionally to male and female height brackets.\n\n"
            "Client Audio Note 2 (Chirology Combination Priority): Heart Line formations, Mounts, Fingers/Thumb shape, "
            "Earth Line, Mercury/Health Line traits, and Loops (fingerprint/dermatoglyphic ulnar/radial loops and palm loops) "
            "must be synthesized together rather than judged in isolation."
        ),
        tags=["palmistry", "height_biometrics", "loops", "heart_line", "client_audio"],
        source_file="02-Palmistry/client-notes-audio-images",
        chunk_size=750,
        overlap=80,
    )

    # 18. Vastu 45 Devtas (Vastu Purusha Mandala), 156 Miraculous Remedies & 29x16 Room Matrix
    devta_lines = [
        f"Vastu Devta {name[0]} ({name[1]} / {name[2]}) [{layer}, Zone={zone}, Pada={pada}]: "
        f"{role[0]} ({role[1]}) — {eff[0]} ({eff[1]})"
        for _id, layer, zone, pada, name, role, eff in DEVTA_ENTRIES
    ]
    b.add_chunked(
        base_title="Vastu Purusha Mandala: All 45 Energy Fields / Devtas",
        category="vastu",
        text="\n\n".join(devta_lines),
        tags=["vastu", "45_devtas", "vastu_purusha_mandala", "brahmasthan", "padas"],
        source_file="app/services/astrology/vastu_mandala.py",
        chunk_size=750,
        overlap=80,
    )

    tips_lines = [
        f"Vastu Tip {tid} [{VASTU_TIP_CATS.get(cat, (cat,))[0]} | {VASTU_TIP_GROUPS.get(grp, (grp,))[0]} | Zone={zones or 'General'} | {kind}]: "
        f"{en} ({bn})"
        for tid, grp, cat, zones, kind, en, bn, _hi in VASTU_120_TIPS
    ]
    b.add_chunked(
        base_title="Vastu 120+ Miraculous Remedies & Problem Solutions (EN/BN)",
        category="vastu",
        text="\n\n".join(tips_lines),
        tags=["vastu", "120_remedies", "mahavastu", "non_demolition", "vastu_tips"],
        source_file="app/services/astrology/vastu_tips_data.py",
        chunk_size=750,
        overlap=80,
    )

    zone_eff_lines = []
    for room_name, zmap in VASTU_ZONE_EFFECTS.items():
        for zcode, (verdict, en, bn, _hi) in zmap.items():
            zone_eff_lines.append(
                f"Vastu Placement: {room_name.replace('_', ' ').title()} in Zone {zcode} [{verdict.upper()}]: {en} ({bn})"
            )
    b.add_chunked(
        base_title="Vastu Room & Object Placement Effects Across All 16 Zones",
        category="vastu",
        text="\n\n".join(zone_eff_lines),
        tags=["vastu", "room_placement", "16_zones", "toilet", "kitchen", "bedroom"],
        source_file="app/services/astrology/vastu_zone_effects.py",
        chunk_size=750,
        overlap=80,
    )

    # 19. Matchmaking Deep Rules: Dashakoot (10 Poruthams), Rajju 5 Types, Papasamya & Client Manglik Grading
    rajju_lines = [
        f"Rajju Dosha ({rtype} — {info.get('bn', '')}): Body Part={info.get('part', '')}, Impact={info.get('impact', '')}"
        for rtype, info in RAJJU_ANATOMY.items()
    ]
    match_deep_blocks = [
        "Dashakoot (South Indian 10 Poruthams) Compatibility Rules: Evaluates Dina (health/prosperity, 27-count), "
        "Gana (Deva/Manushya/Rakshasa temperament), Mahendra (progeny & wealth), Stree Deergha (girl's prosperity/longevity when boy star >= 13 ahead), "
        "Yoni (intimacy harmony), Rashi (lunar sign relationship — 2/12, 6/8 unfavorable), Rashi Adhipati (sign lords friendship), "
        "Vasya (mutual attraction), Rajju (sacred thread of Mangalya longevity — highest weight), and Vedha (opposing constellation affliction). "
        "Dina, Gana, Yoni, Rashi, and Rajju are the 5 essential Poruthams; Rajju Dosha is the most critical taboo if both stars fall in the same Rajju group (Shiro, Kantha, Udara/Nabhi, Kati, Pada) unless Arohana/Avarohana differ.",
        "Rajju Dosha 5 Groups & Remedies:\n" + "\n".join(rajju_lines),
        "Papasamya (Malefic Balance) Comparison: Sums planetary malefic weights from Lagna, Moon, and Venus in houses 1, 2, 4, 7, 8, 12 for Mars, Saturn, Sun, Rahu, Ketu. "
        "Ideally groom's Papa points should equal or slightly exceed bride's (tolerance <= 2 points); severe imbalance causes marital friction or health risk unless neutralized by Jupiter aspect or benefic Moon.",
        "Client Strength-Graded Manglik Rule (matching-pdf-english.pdf): Checks Mars, Sun, Saturn, Rahu, Ketu across Lagna & Moon (houses 1, 4, 7, 8, 12 + 2nd) by occupation and aspect. "
        "Mild percentage (< 18%, e.g. 10.5% or 16%) is graded non-afflicting ('very minor / not Manglik'); only higher uncancelled strength requires Manglik-to-Manglik match or Kumbh Vivah / Mangal Shanti.",
        "Vedha Pairs in Nakshatra Matchmaking (Mutual Obstruction): Ashwini-Jyeshtha, Bharani-Anuradha, Krittika-Vishakha, Rohini-Swati, "
        "Ardra-Shravana, Punarvasu-Uttarashadha, Pushya-Purvashadha, Ashlesha-Mula, Magha-Revati, Purvaphalguni-Uttarabhadrapada, "
        "Uttaraphalguni-Purvabhadrapada, Hasta-Shatabhisha, Mrigashira-Chitra-Dhanishta (triple mutual Vedha).",
    ]
    b.add_chunked(
        base_title="Matchmaking Canon: Dashakoot, Rajju, Vedha, Papasamya & Client Manglik Grading",
        category="matchmaking",
        text="\n\n".join(match_deep_blocks),
        tags=["matchmaking", "dashakoot", "rajju_dosha", "vedha", "papasamya", "manglik"],
        source_file="app/services/astrology/kundli_matching_service.py",
        chunk_size=750,
        overlap=80,
    )

    # 20. Panchang, Muhurat, Festivals/Ekadashi & Gochar Phaladeepika Rules
    chog_lines = [
        f"Choghadiya {m['en']} ({m['bn']} / {m['hi']}) [Lord={m['lord']}, Quality={m['quality']}]: {m['desc_en']} ({m['desc_bn']})"
        for m in CHOGHADIYA_META.values()
    ]
    chog_lines.append(
        "Daily Panchang 5 Limbs (Panchanga): Vara (sunrise-to-sunrise weekday), Tithi (12-deg lunar phase difference between Moon and Sun; Shukla 1-15, Krishna 16-30), "
        "Nakshatra (13°20' Moon star & Pada 3°20'), Yoga (27 Sun+Moon sum yogas), and Karana (6-deg half-tithi; Vishti/Bhadra karana is avoided for auspicious beginnings except Shiva Puja/defense). "
        "Key Auspicious Windows: Brahma Muhurat (~96m to 48m before sunrise, best for meditation/sadhana), Abhijit Muhurat (solar noon +/- 24m, universally auspicious except Wednesday travel), "
        "Vijaya Muhurat (victory & legal success), Godhuli Muhurat (sunset twilight +/- 12m, great for marriage/auspicious deeds), Amrit Kaal. "
        "Inauspicious Windows to Avoid: Rahu Kaal (1/8th of Dinamana sunset-sunrise), Yamaganda, Gulika Kaal, Durmuhurat, Panchak (Dhanishta half to Revati Moon transit), and Gandamoola Nakshatras (Ashwini, Ashlesha, Magha, Jyeshtha, Mula, Revati)."
    )
    chog_lines.append(
        f"Choghadiya Order by Day (sunrise 8 slots Mon=0..Sun=6): {DAY_CHOGHADIYA_ORDER} | Night: {NIGHT_CHOGHADIYA_ORDER}"
    )
    b.add_chunked(
        base_title="Vedic Panchang, Muhurat Windows & Choghadiya Reference",
        category="panchang",
        text="\n\n".join(chog_lines),
        tags=["panchang", "muhurat", "choghadiya", "rahu_kaal", "abhijit", "brahma_muhurat", "hora"],
        source_file="app/services/astrology/muhurat_engine.py",
        chunk_size=750,
        overlap=80,
    )

    ek_lines = [
        f"Ekadashi (Month {m_idx}, {'Shukla' if is_shukla else 'Krishna'} Paksha): {tri[0]} ({tri[1]} / {tri[2]})"
        for (m_idx, is_shukla), tri in sorted(_EKADASHI_NAMES.items())
    ]
    ek_lines.append(
        "Ekadashi Parana & Vrat Rule: Fast observed on Ekadashi tithi (Smartha/Vaishnava sunrise dashami-vidha rule) and broken on Dwadashi next morning after Harivasara ends. "
        "Amanta months end on Amavasya; Purnimanta months end on Purnima (Krishna Paksha shifts by 1 month name). Adhika Masa (Malamasa) occurs when two Amavasyas fall within one Solar Sankranti."
    )
    fest_lines = [
        f"Festival: {f['name']['en']} ({f['name']['bn']} / {f['name']['hi']}) — {f['tithi_desc']['en']}: "
        f"{f['desc']['en']} Mantra: {f.get('shloka', '')} Remedy: {f.get('remedy', {}).get('en', '')}"
        for f in FESTIVAL_DEFINITIONS
    ]
    b.add_chunked(
        base_title="Hindu Vrat, 24 Ekadashis & Major Vedic Festivals Calendar Canon",
        category="festival",
        text="\n\n".join(ek_lines + fest_lines),
        tags=["festival", "ekadashi", "vrat", "parana", "panchang", "amanta", "purnimanta"],
        source_file="app/services/astrology/festival_calculator.py",
        chunk_size=750,
        overlap=80,
    )

    gochar_lines = [
        f"Phaladeepika Gochar Auspicious Houses from Natal Moon & Vedha Obstruction Pairs — {planet}: "
        + ", ".join(f"Good House {h} (Vedha in {vh})" if vh else f"Good House {h} (No Vedha)" for h, vh in hmap.items())
        for planet, hmap in GOCHAR_VEDHA.items()
    ]
    gochar_lines.append(
        f"No-Vedha Classical Exceptions (Father-Son / mutual non-obstruction): {[sorted(list(pair)) for pair in GOCHAR_NO_VEDHA]} do not cause Vedha to each other. "
        "Ashtakavarga Transit Rule: A planet transiting a house yields Strong favorable results with 5-8 BAV bindus, Average/Mixed with 4 bindus, and Weak/Challenging with 0-3 bindus. "
        "Sade Sati occurs when Saturn transits 12th (Rising/Udaya), 1st (Peak/Madhya), and 2nd (Setting/Ast) from Natal Moon (+/- 45 deg exact orb); Kantaka Shani in 4th, Ashtama Shani in 8th from Moon."
    )
    b.add_chunked(
        base_title="Gochar (Planetary Transit), Vedha Exceptions, Sade Sati & Ashtakavarga Grading",
        category="gochar",
        text="\n\n".join(gochar_lines),
        tags=["gochar", "transit", "sade_sati", "dhaiya", "vedha", "ashtakavarga", "bav"],
        source_file="app/services/astrology/gochar.py",
        chunk_size=750,
        overlap=80,
    )

    # 21. Foreign Travel (Palm + Kundli Yogas) & Extended Palmistry Rules
    ft_lines: list[str] = []
    for k, (lbl, desc, src) in ftt.PALM_SIGNS.items():
        ft_lines.append(
            f"Foreign Travel Palm Sign [{k}] ({src}): {lbl[0]} ({lbl[1]} / {lbl[2]}) — "
            f"{desc[0]} ({desc[1]})"
        )
    for lbl, desc, src in ftt.CHECK_BY_EYE:
        ft_lines.append(
            f"Foreign Travel Palm Visual Check ({src}): {lbl[0]} ({lbl[1]} / {lbl[2]}) — "
            f"{desc[0]} ({desc[1]})"
        )
    for k, (lbl, desc) in ftt.KUNDLI_RULES.items():
        pts = foreign_yoga.RULE_POINTS.get(k, 0)
        ft_lines.append(
            f"Foreign Settlement Kundli Yoga [{k}, score={pts}]: {lbl[0]} ({lbl[1]} / {lbl[2]}) — "
            f"{desc[0]} ({desc[1]} / {desc[2]})"
        )
    for k, p_tri in ftt.PERIODS.items():
        ft_lines.append(f"Foreign Travel Timing [{k}]: {p_tri[0]} ({p_tri[1]} / {p_tri[2]})")
    for k, d_tri in ftt.DIRECTIONS.items():
        ft_lines.append(f"Travel Line Slope [{k}]: {d_tri[0]} ({d_tri[1]} / {d_tri[2]})")
    for k, c_tri in ftt.CAUTIONS.items():
        ft_lines.append(f"Travel Caution / Visa Delay [{k}]: {c_tri[0]} ({c_tri[1]} / {c_tri[2]})")
    for k, r_tri in ftt.REMEDIES.items():
        ft_lines.append(f"Foreign Travel Remedy [{k}]: {r_tri[0]} ({r_tri[1]} / {r_tri[2]})")
    for r in pre.SEED:
        opt = str(r.get("option", ""))
        b_h = pre.BN_HI.get(opt)
        bn_lbl = b_h[0] if b_h else ""
        hi_lbl = b_h[2] if b_h else ""
        ft_lines.append(
            f"Extended Palm Rule [{r.get('feature')}/{opt}] ({r.get('area')}): "
            f"{r.get('label')} ({bn_lbl} / {hi_lbl}) — {r.get('meaning')} "
            f"{(b_h[1] if b_h else '')}"
        )
    b.add_chunked(
        base_title="Foreign Travel Palmistry, Kundli Yogas, Visa Timing & Extended Palm Signs",
        category="palmistry",
        text="\n\n".join(ft_lines),
        tags=["palmistry", "foreign_travel", "visa", "pr", "moon_mount", "loops", "marriage_cards"],
        source_file="app/data/foreign_travel_text.py",
        chunk_size=750,
        overlap=80,
    )

    # 22. KP Astrology Extensions (43-Day Remedies, Gayatri, Pathy, Property 4th CSL, Career)
    kp_ext_lines: list[str] = []
    for g in kp_ext.PLANET_GAYATRI_9:
        kp_ext_lines.append(
            f"KP Planet Gayatri Mantra — {g['planet']}: {g['mantra_en']} ({g['mantra_bn']} / {g['mantra_hi']})"
        )
    for pr in kp_ext.SPECIAL_KP_PROTOCOLS:
        _, t_en, t_bn, t_hi = pr["key"]
        d_en, d_bn, d_hi = pr["desc"]
        kp_ext_lines.append(f"KP Special Protocol — {t_en} ({t_bn} / {t_hi}): {d_en} ({d_bn})")
    for row in kp_ext.PLANET_43DAY_BOOK_DATA:
        kp_ext_lines.append(
            f"KP 43-Day Remedy — {row['planet']}: Diseases={row['diseases'][0]} ({row['diseases'][1]}). "
            f"Remedy={row['remedy'][0]} ({row['remedy'][1]} / {row['remedy'][2]})."
        )
    for pl, dis_tri in kp_ext.DISEASE_PART_P22.items():
        pathy_tri = kp_ext.PATHY_P24.get(pl, ("", "", ""))
        prop_tri = kp_ext.PROPERTY_4CSL_P42_44.get(pl, ("", "", ""))
        kp_ext_lines.append(
            f"KP Medical & Property (6th/4th CSL {pl}): Body Part={dis_tri[0]} ({dis_tri[1]}); "
            f"Recommended Medical Pathy={pathy_tri[0]} ({pathy_tri[1]} / {pathy_tri[2]}); "
            f"4th CSL Property Source={prop_tri[0]} ({prop_tri[1]} / {prop_tri[2]})."
        )
    for h_num, (k_tag, k_en, k_bn, k_hi) in kp_ext.KARMA_GST_P15.items():
        kp_ext_lines.append(
            f"KP Karma Alignment (Dusthana House {h_num} {k_tag}): {k_en} ({k_bn} / {k_hi})"
        )
    for h_num, car_tri in kp_ext.GOLDEN_CAREER_P27.items():
        kp_ext_lines.append(
            f"KP Golden Career by House {h_num}: {car_tri[0]} ({car_tri[1]} / {car_tri[2]})"
        )
    b.add_chunked(
        base_title="KP Astrology Extensions: 43-Day Remedies, Gayatri, Pathy, 4th CSL Property & Career",
        category="kundli",
        text="\n\n".join(kp_ext_lines),
        tags=["kp", "kp_extensions", "43_day_remedy", "pathy", "property_4csl", "gayatri", "karma_gst"],
        source_file="app/services/astrology/kp_extensions.py",
        chunk_size=750,
        overlap=80,
    )

    # 23. Vastu Compass 38 Categories & 32 Entrance Padas (Element/Color/Metal Kits)
    vc_lines: list[str] = []
    for elem_key, (e_tri, c_tri, m_tri) in v_padas.ELEMENT_KIT.items():
        vc_lines.append(
            f"Vastu Pada Element Kit [{elem_key}]: Element={e_tri[0]} ({e_tri[1]}/{e_tri[2]}), "
            f"Balance Color={c_tri[0]} ({c_tri[1]}/{c_tri[2]}), Strip Metal={m_tri[0]} ({m_tri[1]}/{m_tri[2]})."
        )
    for pid, (rating, elem, eff_tri, rel_tri) in v_padas.ENTRANCE_PADAS.items():
        vc_lines.append(
            f"32 Vastu Entrance Pada {pid} ({rating}, element={elem}): "
            f"Effect={eff_tri[0]} ({eff_tri[1]}). Relationships={rel_tri[0]} ({rel_tri[1]})."
        )
    for slug, names, grp, _icon, _route, _key, _rule in v_comp._CATALOG:
        en_a = v_comp.category_analysis(slug, "en")
        bn_a = v_comp.category_analysis(slug, "bn")
        best_z = ", ".join(en_a.get("best_directions", []))
        avoid_z = ", ".join(en_a.get("avoid_directions", []))
        vc_lines.append(
            f"Vastu Compass 38-Category Placement — {names[0]} ({names[1]} / {names[2]}) [{grp}]: "
            f"Best={best_z or 'balanced'}; Avoid={avoid_z or 'none'}. "
            f"{en_a.get('headline', '')} ({bn_a.get('headline', '')})"
        )
    b.add_chunked(
        base_title="Vastu Compass 38 Categories & 32 Entrance Padas (Element/Color/Metal Kits)",
        category="vastu",
        text="\n\n".join(vc_lines),
        tags=["vastu", "vastu_compass", "38_categories", "entrance_padas", "32_padas", "element_kit"],
        source_file="app/services/astrology/vastu_compass.py",
        chunk_size=750,
        overlap=80,
    )

    # 24. Tajika Varshphal, Muntha, Panchadhikari & Annual Horoscope Rules
    taj_lines: list[str] = [
        f"Tajika Varshphal Method: {tajika_mod.METHOD_NOTE}",
        f"Tajika Muntha Auspicious Houses: {sorted(tajika_mod.MUNTHA_GOOD_HOUSES)} | "
        f"Friendly Tajika Aspects (3,5,9,11): {sorted(tajika_mod.TAJIKA_FRIENDLY)} | "
        f"Inimical Tajika Aspects (1,4,7,10): {sorted(tajika_mod.TAJIKA_INIMICAL)}.",
        "Annual Panchang Day Quality: Strong favorable days combine Chandra Bala (Moon in 1,3,6,7,10,11 from birth Moon) "
        "with good Tara Bala (2,4,6,8,9 from birth Nakshatra); avoid combined 4/8/12 Moon + 3/5/7 Tara.",
        "Varshphal Life Areas & Sahams: Career -> 10th house / Rajya Saham; Finance -> 2nd / Artha Saham; "
        "Health -> 1st / Roga Saham; Love/Marriage -> 7th / Vivaha Saham; Family -> 4th / Putra Saham; Luck -> 9th / Punya Saham.",
    ]
    for pl, (fr, en_s) in tajika_mod.FRIENDS.items():
        taj_lines.append(
            f"Tajika Panchavargiya Dignity & Friendship — {pl}: Exaltation={tajika_mod.EXALTATION.get(pl)} deg, "
            f"Tajika Friends={sorted(fr)}, Enemies={sorted(en_s)}."
        )
    b.add_chunked(
        base_title="Tajika Varshphal (Muntha, Mudda Dasha, Panchadhikari, Sahams) & Annual Forecast Rules",
        category="kundli",
        text="\n\n".join(taj_lines),
        tags=["varshphal", "tajika", "muntha", "mudda_dasha", "saham", "annual_horoscope", "panchadhikari"],
        source_file="app/services/astrology/tajika.py",
        chunk_size=750,
        overlap=80,
    )

    # 25. Dasha Planet Remedies, BNN Medical Triggers, Manglik Exemptions & Kaal Purusha Anatomy
    med_lines: list[str] = []
    for pl, dm in dasha_ext.PLANET_REMEDY_DATA.items():
        med_lines.append(
            f"Dasha Planet Remedy & Organ — {pl} ({dm['day'][0]} / {dm['day'][1]}): "
            f"Mantra={dm['mantra_en']} ({dm['mantra_dev']} / {dm['mantra_bn']}). "
            f"Charity={dm['charity'][0]} ({dm['charity'][1]}). "
            f"Anatomical Trigger={dm['organ'][0]} ({dm['organ'][1]})."
        )
    for pl, ret_tri in dasha_ext._RETRO_KARMA_BNN.items():
        med_lines.append(f"BNN Retrograde Past Karma — {pl}: {ret_tri[0]} ({ret_tri[1]} / {ret_tri[2]})")
    for s_idx, r_tri in dasha_ext._RASHI_MEDICAL_ZONES.items():
        med_lines.append(f"Rashi Medical Zone Sign #{s_idx + 1}: {r_tri[0]} ({r_tri[1]} / {r_tri[2]})")
    for pl, houses in bnn_mod.MEDICAL_CRITICAL_HOUSES.items():
        p_tri = bnn_mod._MEDICAL_PLANETS.get(pl, ("", "", ""))
        med_lines.append(
            f"BNN Medical Critical Houses for {pl} {houses}: {p_tri[0]} ({p_tri[1]})"
        )
    for s_num, m_tri in bnn_mod._MEDICAL_SIGNS.items():
        kp_organ, kp_dom = k_enrich.KAAL_PURUSHA_BODY_PARTS[s_num]
        med_lines.append(
            f"Kaal Purusha Sign {s_num} Anatomy & Signification: Organs={kp_organ[0]} ({kp_organ[1]} / {kp_organ[2]}); "
            f"Domain={kp_dom[0]}. Medical Detail={m_tri[0]}"
        )
    for d_k, dm in k_enrich.DIGIT_PLANET_META.items():
        med_lines.append(
            f"Kaal Purusha Digit-Planet Metadata {d_k} ({dm['planet']}): Gem={dm['gem'][0]}, "
            f"Color={dm['color'][0]}, Day={dm['day'][0]} ({dm['day'][1]}), Direction={dm['dir'][0]}."
        )
    med_lines.append(
        "Classical Manglik Bhanga (Cancellation Rules): Manglik dosha does not take effect when Mars occupies own sign "
        "(Aries or Scorpio) or exaltation (Capricorn), sits in house-exempt signs (H1 Aries/Scorpio/Cancer/Capricorn, "
        "H2 Gemini/Virgo, H4 Aries/Scorpio, H7/H8 Cancer/Capricorn, H12 Taurus/Libra), or is conjunct/aspected by Jupiter (5/7/9 aspect)."
    )
    b.add_chunked(
        base_title="Dasha Planet Remedies, BNN Medical Triggers, Manglik Exemptions & Kaal Purusha Anatomy",
        category="bnn_nadi",
        text="\n\n".join(med_lines),
        tags=["bnn_nadi", "medical_astrology", "dasha_remedy", "manglik", "kaal_purusha", "retrograde"],
        source_file="app/services/astrology/dasha_extensions.py",
        chunk_size=750,
        overlap=80,
    )

    # 26. Mobile PIN Numerology, Repetition Matrix & Royal Name Correction Rules
    nc_lines: list[str] = []
    for h_from, h_to, fa_en, fa_bn, fa_hi in num_adv.FOURTH_ASPECT_RULES:
        nc_lines.append(f"Mobile Pair 4th Aspect Rule ({h_from} -> {h_to}): {fa_en} ({fa_bn} / {fa_hi})")
    for pr_str, pr_tri in num_adv.AVOID_EXTRA_PAIRS_INFO.items():
        nc_lines.append(f"Mobile Pair Caution '{pr_str}': {pr_tri[0]} ({pr_tri[1]} / {pr_tri[2]})")
    for d_k, (two_tri, three_tri) in num_adv.MOBILE_REPETITION_RULES.items():
        four_tri = num_adv.EXTREME_REPETITION_4PLUS_03.get(d_k, ("", "", ""))
        nc_lines.append(
            f"Mobile Digit {d_k} Repetition: 2x={two_tri[0]} ({two_tri[1]}) | "
            f"3x+={three_tri[0]} ({three_tri[1]}) | 4x+ Warning={four_tri[0]} ({four_tri[1]})"
        )
    for prof_k, prof_m in num_adv.PROFESSION_COMBINATIONS_03.items():
        lbl = prof_m["label"]
        nc_lines.append(
            f"Mobile Profession Combination [{prof_k}] ({lbl[0]} / {lbl[1]}): Recommended Pairs/Digits={prof_m['combos']} (digits={prof_m['digits']})."
        )
    for p_item in num_adv.PURPOSE_PIN_CATALOG_03:
        p_tri = p_item["purpose"]
        nc_lines.append(
            f"Purpose ATM/Mobile PIN — {p_tri[0]} ({p_tri[1]} / {p_tri[2]}): Suggested 4-digit PINs={p_item['pins']}."
        )
    for s_k, s_tri in num_adv.SINGLE_DIGIT_NAME_RULES.items():
        nc_lines.append(f"Single-Root Name Rule {s_k}: {s_tri[0]} ({s_tri[1]} / {s_tri[2]})")
    for cmp_val, rule in sorted(name_corr.RULES.items()):
        flags = ", ".join(f for f in ("unlucky" if rule.unlucky else "", "weak" if rule.weak else "", "health" if rule.health else "") if f) or "balanced"
        nc_lines.append(
            f"Name Correction Compound {cmp_val} [{flags}]: OnlyFor={sorted(rule.only) or 'all'}, AvoidFor={sorted(rule.avoid) or 'none'}, "
            f"DayOnly={sorted(rule.day_only) or 'none'}, GoodDates={sorted(rule.good_dates) or 'none'}, Initials={rule.initials or 'any'}."
        )
    nc_lines.append(
        f"Royal Name Correction Targets: All auspicious={list(name_corr.TARGETS)}; "
        f"Universal For Everyone (Mercury 5/6 harmony)={sorted(name_corr.FOR_EVERYONE)}; "
        f"Prime Royal Compounds={sorted(name_corr.PRIME)}."
    )
    for mk, m_tri in sorted(name_corr._MISSING.items()):
        nc_lines.append(f"Missing Lo-Shu Number {mk} Caution in Name Correction: {m_tri[0]} ({m_tri[1]} / {m_tri[2]})")
    for sk, s_tri in sorted(name_corr._SUTRA_TITLE.items()):
        nc_lines.append(f"Name Correction Classical Sutra #{sk}: {s_tri[0]} ({s_tri[1]} / {s_tri[2]})")
    b.add_chunked(
        base_title="Mobile PIN Combinations, Repetition Effects & Royal Name Correction Canon",
        category="numerology",
        text="\n\n".join(nc_lines),
        tags=["numerology", "name_correction", "mobile_pin", "chaldean", "royal_compound", "repetition"],
        source_file="app/services/astrology/name_correction.py",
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

    _build_semantic_vectors(b.docs)

    return b.docs, counts


if __name__ == "__main__":
    docs, counts = build_bundle()
    max_len = max((len(d["content"]) for d in docs), default=0)
    min_len = min((len(d["content"]) for d in docs), default=0)
    size_kb = BUNDLE_PATH.stat().st_size / 1024.0
    vec_kb = VECTORS_PATH.stat().st_size / 1024.0 if VECTORS_PATH.exists() else 0.0
    print(f"Built {BUNDLE_PATH.name} v{BUNDLE_VERSION}: total={len(docs)} docs, size={size_kb:.1f} KB, vectors={vec_kb:.1f} KB")
    print(f"Length range: {min_len}..{max_len} chars")
    print("By category:", dict(sorted(counts.items(), key=lambda x: -x[1])))
