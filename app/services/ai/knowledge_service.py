"""Knowledge management and retrieval service for Astra AI Astrologer.

Handles:
- Ingestion of classical shastras & client resource documents into MongoDB
- Ingestion of image-extracted rules (Palmistry 12 Marriage Cards, 11 Loops, Face Palaces, 148 Vastu Remedies)
- Ingestion of code-based classical rules (80 Nakshatra techniques, 15 Rashi groups, Face/Palm seeds)
- Fast hybrid keyword & semantic retrieval (RAG)
- 35+ Authoritative classical Parashari & Client custom rules
- Self-learning / Human-in-the-loop approval of corrected questions
"""

import asyncio
import gzip
import hashlib
import json
import os
import re
import time
from bisect import bisect_left
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from beanie import PydanticObjectId
from loguru import logger
from pydantic import BaseModel

from app.core.redis import cached_fetch, invalidate_l1
from app.models.ai_astrologer import (
    AIChatFeedback,
    AICustomRule,
    AIKnowledgeDoc,
)
from app.services.ai import retrieval


class _TitleTags(BaseModel):
    """Projection for the vocabulary build: titles and tags, never bodies."""

    title: str = ""
    tags: list[str] = []


def _clean_text(text: str) -> str:
    """Removes excessive whitespace while preserving paragraph structure."""
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


#: Sentence ends in the three scripts this corpus is written in. The Bengali and
#: Hindi danda (।) is a sentence end exactly as a full stop is, and leaving it
#: out meant native-script passages had no split points at all.
_SENTENCE_END = re.compile(r"(?<=[.!?\u0964\u0965])\s+")


def _split_long(text: str, limit: int) -> list[str]:
    """Break one over-long block into pieces no larger than `limit`.

    Tries sentence boundaries first, and only cuts mid-sentence when a single
    sentence is itself longer than the limit — which happens in PDF extracts
    where the text came out as one unbroken run.
    """
    pieces: list[str] = []
    buffer = ""
    for sentence in _SENTENCE_END.split(text):
        if not sentence:
            continue
        # A single sentence bigger than the limit has to be cut by length. Cut
        # at the last space that fits rather than at the character limit: a cut
        # through the middle of a word leaves that word in neither piece, so it
        # can never be retrieved again.
        while len(sentence) > limit:
            if buffer:
                pieces.append(buffer.strip())
                buffer = ""
            cut = sentence.rfind(" ", 0, limit + 1)
            if cut <= 0:
                # One unbroken token longer than the limit; nothing to do but
                # cut it, and nothing is lost that was ever a word.
                cut = limit
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].lstrip()
        if len(buffer) + len(sentence) + 1 > limit and buffer:
            pieces.append(buffer.strip())
            buffer = sentence
        else:
            buffer = f"{buffer} {sentence}".strip() if buffer else sentence
    if buffer.strip():
        pieces.append(buffer.strip())
    return [p for p in pieces if p]


def _chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """Split a document into passages of roughly `chunk_size` characters.

    This used to split on blank lines only. A PDF extracted as one unbroken run
    of text has none, so the whole document came back as a single "chunk" — the
    live corpus held passages of 100,000 characters against a requested 800,
    which made every one of them match every question, made the context sent to
    the model useless, and meant a single query pulled 1.3 MB out of Atlas.

    Over-long blocks are now broken at sentence boundaries, and mid-sentence
    only when one sentence is itself longer than the limit.
    """
    if chunk_size <= 0:
        return [text] if text.strip() else []

    blocks: list[str] = []
    for para in text.split("\n\n"):
        para = para.strip()
        if not para:
            continue
        if len(para) > chunk_size:
            blocks.extend(_split_long(para, chunk_size))
        else:
            blocks.append(para)

    chunks: list[str] = []
    current: list[str] = []
    current_length = 0

    for block in blocks:
        block_len = len(block)
        if current and current_length + block_len > chunk_size:
            chunks.append("\n\n".join(current))
            # Carry the tail of the last chunk into the next one, so a fact
            # split across a boundary is still whole in one of them.
            tail = current[-1]
            if len(current) > 1 and len(tail) <= overlap:
                current = [tail, block]
                current_length = len(tail) + block_len
            else:
                current = [block]
                current_length = block_len
        else:
            current.append(block)
            current_length += block_len

    if current:
        chunks.append("\n\n".join(current))

    return [c for c in chunks if c.strip()]


async def seed_initial_knowledge_from_resources(force_reseed: bool = False) -> int:
    """Seeds verified classical shastras & client resources into AIKnowledgeDoc.

    Loads the pre-built, zero-garble, chunk-bounded `app/data/ai_knowledge_bundle.json.gz`
    first (available in all production & Render deployments). Also automatically upgrades
    legacy v1 corpora missing Lal Kitab / Tarot docs without touching admin-learned rules.
    """
    global _vocabulary_cache
    from app.db.mongodb import is_ready

    if not is_ready():
        return 0

    existing_count = await AIKnowledgeDoc.find(AIKnowledgeDoc.is_active == True).count()
    tarot_count = await AIKnowledgeDoc.find(
        AIKnowledgeDoc.category == "tarot", AIKnowledgeDoc.is_active == True
    ).count()
    lal_kitab_count = await AIKnowledgeDoc.find(
        AIKnowledgeDoc.category == "lal_kitab", AIKnowledgeDoc.is_active == True
    ).count()
    bnn_count = await AIKnowledgeDoc.find(
        AIKnowledgeDoc.category == "bnn_nadi", AIKnowledgeDoc.is_active == True
    ).count()
    panchang_count = await AIKnowledgeDoc.find(
        AIKnowledgeDoc.category == "panchang", AIKnowledgeDoc.is_active == True
    ).count()
    gochar_count = await AIKnowledgeDoc.find(
        AIKnowledgeDoc.category == "gochar", AIKnowledgeDoc.is_active == True
    ).count()
    # Present only from bundle v9 on, so an older corpus is replaced once.
    v9_sentinel = await AIKnowledgeDoc.find_one(
        AIKnowledgeDoc.source_file == "app/services/face_cv/face_knowledge.py#life",
        AIKnowledgeDoc.is_active == True,
    )
    general_leak = await AIKnowledgeDoc.find_one(
        AIKnowledgeDoc.source_file == "siddh-jyotish-sutra-evam-upay.txt",
        AIKnowledgeDoc.category == "general",
        AIKnowledgeDoc.is_active == True,
    )

    needs_upgrade = (
        existing_count < 6350
        or tarot_count == 0
        or lal_kitab_count < 600
        or bnn_count < 100
        or panchang_count == 0
        or gochar_count == 0
        or v9_sentinel is None
        or general_leak is not None
    )
    if not force_reseed and not needs_upgrade:
        await _seed_default_custom_rules(force_reseed=False)
        return existing_count

    bundle_path = Path(__file__).resolve().parents[2] / "data" / "ai_knowledge_bundle.json.gz"
    if bundle_path.exists():
        await AIKnowledgeDoc.find_all().delete()
        with gzip.open(bundle_path, "rt", encoding="utf-8") as fh:
            payload = json.load(fh)
        raw_docs = payload.get("docs", [])
        docs_to_insert = [
            AIKnowledgeDoc(
                title=str(d.get("title", "Astrology Rule"))[:200],
                category=str(d.get("category", "general"))[:60],
                content=str(d.get("content", "")),
                tags=list(d.get("tags", [])),
                source_file=str(d.get("source_file", "")),
                is_active=True,
            )
            for d in raw_docs
            if d.get("content")
        ]
        seeded = 0
        for i in range(0, len(docs_to_insert), 500):
            batch = docs_to_insert[i : i + 500]
            await AIKnowledgeDoc.insert_many(batch)
            seeded += len(batch)

        _vocabulary_cache = None
        invalidate_corpus_cache()
        await _seed_default_custom_rules(force_reseed=True)
        logger.info("Seeded {} knowledge chunks from {}", seeded, bundle_path.name)
        return seeded

    if force_reseed:
        await AIKnowledgeDoc.find_all().delete()

    workspace_root = Path(__file__).resolve().parents[4]
    extracted_dir = workspace_root / "Resource Documents" / "_extracted"

    if not extracted_dir.exists():
        alt_path = Path("/Users/samiran/ULMIND/Astra Astrology/Resource Documents/_extracted")
        if alt_path.exists():
            extracted_dir = alt_path
        else:
            return 0

    seeded = 0

    # Categorization mapping based on directory / filename
    category_map = {
        "bnn": "bnn_nadi",
        "kundli": "kundli",
        "kaal-purusha": "kundli",
        "nakshatra": "nakshatra",
        "rashi": "rashi",
        "01-decoded": "rashi",
        "kp": "kp_astrology",
        "palm": "palmistry",
        "heart-line": "palmistry",
        "earth-line": "palmistry",
        "health-palm": "palmistry",
        "loops": "palmistry",
        "numerology": "numerology",
        "numero": "numerology",
        "numro": "numerology",
        "name-sound": "numerology",
        "mobile": "numerology",
        "matchmaking": "matchmaking",
        "vastu": "vastu",
        "face": "face_reading",
        "samudrik": "face_reading",
    }

    # 1. Traverse all txt files in extracted_dir recursively
    for root, _, files in os.walk(extracted_dir):
        for file in sorted(files):
            if not file.endswith(".txt") or file.startswith("."):
                continue

            file_path = Path(root) / file
            rel_path = file_path.relative_to(extracted_dir)
            rel_str = str(rel_path).lower()

            category = "general"
            for key, cat in category_map.items():
                if key in rel_str:
                    category = cat
                    break

            try:
                raw_text = file_path.read_text(encoding="utf-8", errors="ignore")
                cleaned = _clean_text(raw_text)
                if len(cleaned) < 80:
                    continue

                chunks = _chunk_text(cleaned, chunk_size=900, overlap=150)
                # Allow up to 40 chunks per file for comprehensive coverage
                for i, chunk in enumerate(chunks[:40]):
                    doc_title = f"{file_path.stem.replace('-', ' ').replace('_', ' ').title()} (Part {i + 1})"
                    tags = [category, file_path.stem.lower(), "client_resource"]

                    doc = AIKnowledgeDoc(
                        title=doc_title,
                        category=category,
                        content=chunk,
                        tags=tags,
                        source_file=str(rel_path),
                        is_active=True,
                    )
                    await doc.insert()
                    seeded += 1
            except Exception as e:
                print(f"Error seeding knowledge file {file}: {e}")

    # 2. Ingest Image-derived Rule Sets (Palmistry 12 Marriage Cards, 11 Loops, 148 Vastu remedies)
    image_rules = [
        {
            "title": "Palmistry: Marriage Line Rule Cards (Cards 1 to 12 Analysis)",
            "category": "palmistry",
            "content": """Client's Hand-drawn Marriage Palmistry Cards (IMG_2718 to IMG_2729):
1. Card 1 - Single Deep Line: A clear, unbroken, deep marriage line situated midway between the Heart line and Little finger root indicates a loyal, loving, and long-lasting marital union.
2. Card 2 - Fork at Commencement or Termination: A fork at the start indicates initial delays and misunderstandings. A fork towards the palm interior indicates geographical separation or divergence of temperaments.
3. Card 3 - Island on Marriage Line: Indicates emotional grief, sudden friction, or prolonged illness of the partner during that phase of life.
4. Card 4 - Drooping towards Heart Line: When the marriage line curves downward and touches or cuts the Heart Line, it warns of deep emotional anguish or sudden loss of spouse.
5. Card 5 - Line from Mount of Moon cutting Fate Line: Signifies romantic attachment initiated through an external stranger or foreigner that decisively changes native's career and destiny.
6. Card 6 - Upward Curve towards Little Finger: Native prioritizes personal autonomy and spiritual or professional pursuits over traditional matrimonial bond.
7. Card 7 - Two Parallel Strong Lines: Indicates two profound emotional bonds or intense commitments of equal gravity.
8. Card 8 - Black Dot or Cross: An abrupt obstacle, family opposition, or temporary disruption in marital negotiations.
9. Card 9 - Ascending Fine Branches: Great financial prosperity, social elevation, and good fortune entering the native's life following marriage.
10. Card 10 - Descending Fine Branches: Partner's physical constitution or health requires persistent care and medical attention.
11. Card 11 - Two Equal Marriage Lines: Two significant, deep partnerships in the native's emotional trajectory.
12. Card 12 - Chained or Broken Marriage Line: Indicates initial emotional instability, non-committal hesitation, or a prolonged testing period before marital stability.""",
            "tags": ["palmistry", "marriage_line", "img_2718_2729", "client_images"],
            "source_file": "Plam Reading/marriagepalmistry.zip",
        },
        {
            "title": "Palmistry: 11 Loop Positions on Hand & 4 Finger Elements",
            "category": "palmistry",
            "content": """Client's Typeset Slides on Loops on Hand (photo_2023-04-28_*):
1. Loop of Industry (Between Middle and Ring finger): Marks relentless discipline, strong work ethic, dedication to enterprise and duty.
2. Loop of Leisure (Between Ring and Little finger): Deep appreciation of fine arts, music, nature, theatre, and relaxed recreation.
3. Loop of Raja / Leadership (Mount of Jupiter): Natural executive presence, administrative authority, noble demeanor, and dignified standing.
4. Loop of Courage (Lower Mars): Fearless physical stamina, moral tenacity, readiness to defend others and face adversity head-on.
5. Loop of Memory (Upper Mars): Exceptional retention, photographic recall, retention of minute details, historical and technical aptitude.
6. Loop of Sensitivity (Between Index and Middle finger): Profound emotional empathy, heightened moral sensitivity, vulnerability to harsh speech.
7. Loop of Nature (Inner/Outer variation): Innate affinity for open spaces, gardening, wildlife, environmental sciences, and organic living.
8. Loop of Rhythm / Music (Base of Thumb/Mount of Venus): Natural sense of rhythm, melodic intuition, poetic cadence, and dance appreciation.
9. Loop of Inspiration (Mount of Sun / Apollo): Flashes of creative brilliance, aesthetic insight, design genius, and artistic inspiration.
10. Whorl of Imagination (Mount of Moon): Visionary mental faculty, psychic intuition, vivid dreams, inventive thinking.
11. Composite Loop (Mount of Moon): Complex analytical mind that deliberates from dual viewpoints before reaching balanced conviction.

Finger Elemental Governance:
- Index Finger (Jupiter): Hot Water element — spiritual expansiveness, wisdom, benevolence, and visionary governance.
- Middle Finger (Saturn): Earth element — grounding, endurance, patience, structure, karmic balance, and perseverance.
- Ring Finger (Sun/Apollo): Fire element — radiance, charisma, fame, artistic passion, and dynamic vitality.
- Little Finger (Mercury): Air element — commerce, articulate speech, swift agility, diplomacy, and analytical trade.""",
            "tags": ["palmistry", "hand_loops", "finger_elements", "client_images"],
            "source_file": "Plam Reading/photo_2023-04-28_loops.jpg",
        },
        {
            "title": "Vastu Shastra: 148 Classical Practical Remedies (120 Miracle Solutions)",
            "category": "vastu",
            "content": """Client's 148 Vastu Tips & Remedies from `vastu-6ab2d85272f5ea7e.txt`:
1. Financial Growth & Cash Flow:
   - Cash Problem occurs if Blue or Black Color is present in SOUTH-EAST (Agneya) Zone.
   - Frequent appliance breakdown: Remove green color from SOUTH-SOUTH-EAST (SSE) and use warm red/pink accents.
   - Power & Brand Strength: Place 12 Running Red Horses on the wall in SOUTH Vastu zone.
   - Clarity & Creative Innovation: An anticlockwise staircase in NORTH-EAST gives mental clarity.
   - Attract Abundant Wealth: Ideal entrance in NORTH (N3-N4 zones). Never keep a red doormat at North entrance.
   - Recovery of Blocked Payments: Fix a 0-watt Red Bulb or Red Pyramidal light in SOUTH-EAST zone.
   - Kuber Blessings: Place a Brass Kuber or Money Plant in NORTH zone.
   - Profits & Gains: West is the area of gains. Remove green plants from West. Keep jewelry box in WEST for wealth accumulation.
   - Financial Stability: Remove fire elements (red, kitchen, gas stove) from SOUTH-WEST zone.

2. Delay in Marriage Remedies:
   - Major Causes: Disturbed SOUTH-WEST (toilet or cut zone), or weak SOUTH-EAST (water, mirror, blue color in SE).
   - Remedy: Paint light cream/yellow in SW toilet or cut corner; place a Pair of Love Birds (হাঁস-মিথুন) in SOUTH-WEST.
   - Keep green plants with red flowers in SOUTH-EAST. Remove all mirrors from South-East. Marriage occurs within 3-6 months.

3. Health & Organ Mappings (16 Zones):
   - North-East (NE): Brain, memory, mental disorders, paralysis. Keep ultra-clean, white/light-blue, place holy water.
   - East-North-East (ENE): Immunity and vitality.
   - East (E): Liver, eyes, social circle. Place Brass Sun.
   - South-East (SE): Blood, reproductive fire, cash flow.
   - South-South-West (SSW): Disposal zone — ideal for toilet.
   - South-West (SW): Ancestral stability, relationship, bones/joints.""",
            "tags": ["vastu", "148_remedies", "16_zones", "cash_flow", "marriage_delay"],
            "source_file": "Rahul Pandat PDFs/Vastu Rules/6ab2d85272f5ea7e.pdf",
        },
        {
            "title": "Face Reading: 12 Palaces & Forehead Lines (Samudrik Shastra)",
            "category": "face_reading",
            "content": """Client's Samudrik Shastra Manual (`Face_20Reading_20AIFAS.txt` & `4c94778ed2ccd92d.pdf`):
1. The 12 Facial Palaces:
   - Life Palace (Between Eyebrows / Glabella): Clear, radiant space indicates high spiritual intelligence, unhindered luck. Dark mole or crease indicates early career struggles.
   - Wealth Palace (Nose Tip & Nostrils): Fleshy, rounded nose tip (Lion nose) with hidden nostrils indicates extraordinary capital accumulation. Exposed nostrils indicate rapid expenditures.
   - Career Palace (Center of Forehead): Smooth, blemish-free forehead denotes smooth elevation in corporate or governmental authority.
   - Marriage Palace (Corners of Eyes / Temples): Clean, wrinkle-free temple indicates harmonious matrimonial partnership. Black moles or scars indicate friction.
   - Health Palace (Bridge of Nose): Straight, strong bridge reflects strong constitution and disease resistance.

2. Forehead Horizontal Lines:
   - Top Line (Saturn Line): Reflects philosophical wisdom, longevity, perseverance. An unbroken line brings long life.
   - Middle Line (Jupiter Line): Reflects nobility, royal favor, executive command, and intellectual leadership.
   - Lower Line (Mars Line): Reflects physical courage, combativeness, athletic vigor, and decisive action.

3. Facial Moles (Til) Classical Judgments:
   - Mole between eyebrows: High spiritual intuition, fame after age 30, blessed with divine guidance.
   - Mole on right cheek: Great prosperity, devoted spouse, harmonious domestic life.
   - Mole on nose tip: Sudden monetary windfall, but propensity for spontaneous spending.
   - Mole on chin: Relocation, frequent travel, love for novel experiences and real estate acquisitions.""",
            "tags": ["face_reading", "samudrik_shastra", "12_palaces", "forehead_lines", "facial_moles"],
            "source_file": "Rahul Pandat PDFs/Face Reading/Face_20Reading_20AIFAS.pdf",
        },
    ]

    for ir in image_rules:
        doc = AIKnowledgeDoc(
            title=ir["title"],
            category=ir["category"],
            content=ir["content"],
            tags=ir["tags"],
            source_file=ir["source_file"],
            is_active=True,
        )
        await doc.insert()
        seeded += 1

    # 3. Ingest Nakshatra Prediction Techniques from client_nakshatra_rules.py
    try:
        from app.services.astrology.client_nakshatra_rules import NAKSHATRA_NAMES, TECHNIQUES
        nak_grouped: dict[int, list[dict[str, Any]]] = {}
        for t in TECHNIQUES:
            nak_idx = t.get("nak", 0)
            nak_grouped.setdefault(nak_idx, []).append(t)

        for nak_idx, tech_list in nak_grouped.items():
            nak_name = NAKSHATRA_NAMES[nak_idx] if nak_idx < len(NAKSHATRA_NAMES) else f"Nakshatra {nak_idx}"
            tech_lines: list[str] = [f"# {nak_name} নক্ষত্র ভবিষ্যৎবাণী কৌশল (Client Saptarishis Vedic Resource)\n"]
            for tech in tech_list:
                rule_bn = tech.get("rule", {}).get("bn", "")
                rule_en = tech.get("rule", {}).get("en", "")
                theme = tech.get("theme", "জ্যোতিষ সূত্র")
                source = tech.get("source", "")
                tech_lines.append(f"### সূত্র {tech.get('no', '')}: {theme} ({source})")
                tech_lines.append(f"**বাংলা শাস্ত্রীয় ব্যাখ্যা:** {rule_bn}")
                tech_lines.append(f"**English:** {rule_en}\n")

            content_text = "\n".join(tech_lines)
            doc = AIKnowledgeDoc(
                title=f"{nak_name} নক্ষত্র শাস্ত্রীয় ভবিষ্যৎবাণী সূত্রাবলী (Predictive Techniques)",
                category="nakshatra",
                content=content_text,
                tags=["nakshatra", nak_name.lower(), "client_book", "predictive_techniques", "saptarishis"],
                source_file="client_nakshatra_rules.py",
                is_active=True,
            )
            await doc.insert()
            seeded += 1
    except Exception as e:
        logger.warning("Nakshatra techniques ingestion notice: {}", e)

    # 4. Ingest Face Reading Rules
    try:
        from app.models.face_reading import FaceRule
        face_rules = await FaceRule.find(FaceRule.enabled == True).limit(60).to_list()
        if face_rules:
            face_chunks: list[str] = ["# সমুদ্রিক শাস্ত্র মুখমণ্ডল বিচার নির্দেশিকা (Samudrik Shastra Face Reading Rules)\n"]
            for fr in face_rules:
                face_chunks.append(f"• **{fr.label} ({fr.feature} - {fr.option}):** {fr.meaning}")
            doc = AIKnowledgeDoc(
                title="সমুদ্রিক শাস্ত্র: মুখমণ্ডলের বৈশিষ্ট্য ও ভাগ্য বিচার বিধি",
                category="face_reading",
                content="\n\n".join(face_chunks),
                tags=["face_reading", "samudrik_shastra", "facial_features", "moles", "client_rules"],
                source_file="Face_Reading_AIFAS.pdf",
                is_active=True,
            )
            await doc.insert()
            seeded += 1
    except Exception as e:
        logger.warning("Face rules ingestion notice: {}", e)

    # 5. Ingest Palm Reading Rules
    try:
        from app.models.palm_reading import PalmRule
        palm_rules = await PalmRule.find(PalmRule.enabled == True).limit(150).to_list()
        if palm_rules:
            palm_chunks: list[str] = ["# হস্তরেখা শাস্ত্র ক্লায়েন্ট নির্দেশিকা (Palmistry Master Guidelines)\n"]
            for pr in palm_rules:
                palm_chunks.append(f"• **{pr.label} ({pr.feature} - {pr.option}):** {pr.meaning}")
            doc = AIKnowledgeDoc(
                title="হস্তরেখা শাস্ত্র: পর্বত, রেখা ও বিশেষ চিহ্নের ফলাফল নির্দেশিকা",
                category="palmistry",
                content="\n\n".join(palm_chunks),
                tags=["palmistry", "mounts", "lines", "client_cards", "hasta_rekha"],
                source_file="Plam Reading",
                is_active=True,
            )
            await doc.insert()
            seeded += 1
    except Exception as e:
        logger.warning("Palm rules ingestion notice: {}", e)

    # Seed 30 Comprehensive Trilingual Classical & Client Custom Rules (preserving learned rules)
    _vocabulary_cache = None
    await _seed_default_custom_rules(force_reseed=force_reseed or needs_upgrade)

    return seeded


async def _seed_default_custom_rules(force_reseed: bool = False) -> None:
    """Seeds authoritative classical & client rules while preserving admin-learned rules."""
    non_learned_count = await AICustomRule.find(
        AICustomRule.category != "learned", AICustomRule.is_active == True
    ).count()
    if non_learned_count >= 44 and not force_reseed:
        return

    # Always preserve admin-approved feedback rules (`category == "learned"`)
    await AICustomRule.find(AICustomRule.category != "learned").delete()

    defaults = [
        # --- KUNDLI & DOSHAS ---
        AICustomRule(
            rule_title="মাঙ্গলিক দোষ (Manglik Dosha) ও শাস্ত্রীয় পরিহার",
            trigger_keywords=["মাঙ্গলিক", "মঙ্গল দোষ", "manglik", "mars dosha", "ভৌমিক দোষ"],
            category="kundli",
            response_bn="বৃহৎ পরাশর হোরাশাস্ত্র ও ফলদীপিকা মতে লগ্ন, চন্দ্র বা শুক্র থেকে ১ম, ৪র্থ, ৭ম, ৮ম বা ১২শ ভাবে মঙ্গল অবস্থান করলে মাঙ্গলিক দোষ গঠিত হয়। শাস্ত্রীয় পরিহার: মঙ্গল মেষ রাশিতে ১ম ভাবে, বৃশ্চিকে ৪র্থ ভাবে, মকরে ৭ম ভাবে, কর্কটে ৮ম ভাবে বা ধনুতে ১২শ ভাবে অবস্থান করলে দোষ পূর্ণরূপে ভঙ্গ হয়। এছাড়া বৃহস্পতি মঙ্গলকে দৃষ্টি দিলে বা পাত্র-পাত্রী উভয়ই মাঙ্গলিক হলে একে অপরের দোষ খণ্ডিত হয়।",
            response_en="Manglik Dosha forms when Mars is in 1st, 4th, 7th, 8th or 12th from Lagna, Moon or Venus. It cancels when Mars is in own/exalted sign or when both partners are Manglik.",
            remedy_bn="প্রতি মঙ্গলবার হনুমান চালিসা পাঠ, রক্তচন্দনের তিলক, তামার পাত্রে জল পান এবং ঘট বিবাহ বা পিপল বিবাহ শাস্ত্রীয়ভাবে অত্যন্ত ফলপ্রসূ প্রতিকার।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="বাধক গ্রহ ও বাধকেশ (Badhak Planet, बाधक ग्रह)",
            trigger_keywords=["বাধক", "बाधक", "badhak", "badhok"],
            category="kundli",
            response_bn="চর লগ্নে (মেষ, কর্কট, তুলা, মকর) ১১শ, স্থির লগ্নে (বৃষ, সিংহ, বৃশ্চিক, কুম্ভ) ৯ম, দ্বিস্বভাব লগ্নে (মিথুন, কন্যা, ধনু, মীন) ৭ম ঘরের অধিপতি বাধক গ্রহ। মেষ: শনি, বৃষ: শনি, মিথুন: বৃহস্পতি, কর্কট: শুক্র, সিংহ: মঙ্গল, কন্যা: বৃহস্পতি, তুলা: সূর্য, বৃশ্চিক: চন্দ্র, ধনু: বুধ, মকর: মঙ্গল, কুম্ভ: শুক্র, মীন: বুধ। এটি সবার ছকে থাকে, ভয়ের কিছু নয়। কোন ঘরে আছে, কার সঙ্গে আছে, কে দেখছে ও দশা চলছে কি না, একসঙ্গে দেখে বলুন; শুধু মহাদশা দেখে নয়।",
            response_en="The Badhak planet rules the 11th house for a movable Lagna, the 9th for a fixed one and the 7th for a dual one. Aries: Saturn, Taurus: Saturn, Gemini: Jupiter, Cancer: Venus, Leo: Mars, Virgo: Jupiter, Libra: Sun, Scorpio: Moon, Sagittarius: Mercury, Capricorn: Mars, Aquarius: Venus, Pisces: Mercury. Every chart has one, so never frighten. Judge its house, the planets with it, the planets looking at it and its dasha together, never the Mahadasha alone.",
            response_hi="चर लग्न (मेष, कर्क, तुला, मकर) में 11वें, स्थिर (वृषभ, सिंह, वृश्चिक, कुंभ) में 9वें और द्विस्वभाव (मिथुन, कन्या, धनु, मीन) में 7वें भाव का स्वामी बाधक ग्रह है। मेष: शनि, वृषभ: शनि, मिथुन: गुरु, कर्क: शुक्र, सिंह: मंगल, कन्या: गुरु, तुला: सूर्य, वृश्चिक: चंद्र, धनु: बुध, मकर: मंगल, कुंभ: शुक्र, मीन: बुध। यह हर कुंडली में होता है, डरने की बात नहीं। भाव, युति, दृष्टि और दशा एक साथ देखकर बताएँ, केवल महादशा से नहीं।",
            remedy_bn="বাধক গ্রহের রত্ন কখনো পরবেন না; তার মন্ত্র জপ ও তার বারে দান করুন।",
            remedy_en="Never wear the Badhak planet's gemstone; chant its mantra and give charity on its day.",
            remedy_hi="बाधक ग्रह का रत्न कभी न पहनें; उसका मंत्र जपें और उसके वार को दान करें।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="কালসর্প দোষ (Kaal Sarp Dosha) ও ১২ প্রকার রূপভেদ",
            trigger_keywords=["কালসর্প", "কাল সর্প", "kaal sarp", "rahu ketu dosha", "অনন্ত কালসর্প"],
            category="kundli",
            response_bn="রাহু ও কেতুর অক্ষের একদিকে সমস্ত সাতটি গ্রহ আবদ্ধ হয়ে পড়লে কালসর্প যোগ গঠিত হয়। অনন্ত, কুলিক, বাসুকী, শঙ্খপাল, পদ্ম, মহাপদ্ম, তক্ষক, শঙ্খচূড়, ঘাতক, বিষধর ও শেষনাগ সহ ১২ প্রকার কালসর্প দোষ ভেদে জীবনে সংগ্রাম আসে। ৩৩ বছর বয়সের পর সাধারণত এর কুপ্রভাব প্রশমিত হয়ে প্রবল সফলতা দেখা দেয়।",
            response_en="Kaal Sarp Dosha occurs when all seven planets are hemmed between Rahu and Ketu across 12 distinct forms.",
            remedy_bn="উজ্জয়িনী বা ত্র্যম্বকেশ্বর মহামৃত্যুঞ্জয় জপ, শিবলিঙ্গে কাঁচা দুধ ও বিল্বপত্র অর্পণ এবং নাগপঞ্চমীতে রৌপ্য নাগ-নাগিনী বিসর্জন সর্বোত্তম প্রতিকার।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="শনির সাড়ে সাতি (Shani Sade Sati) ও ঢাইয়া মার্গদর্শন",
            trigger_keywords=["সাড়ে সাতি", "সাড়েসাতি", "শনি", "sade sati", "shani dasha", "ঢাইয়া", "কন্টক শনি"],
            category="rashi",
            response_bn="জন্মরাশির দ্বাদশ, জন্মরাশি এবং দ্বিতীয় ভাবে শনির গোচরকালীন সাড়ে সাত বছর সময়কালকে শনির সাড়ে সাতি বলা হয়। ৪র্থ বা ৮ম ভাবে শনির গোচরকে শনির ঢাইয়া (কন্টক ও অষ্টমা শনি) বলা হয়। শনি হলেন ন্যায়ের দেবতা ও কর্মফলদাতা। এই সময়ে অহংকার ত্যাগ করে সততা ও নিষ্ঠার সাথে কর্ম সম্পাদন করলে শনিদেব বিপুল স্থায়িত্ব ও প্রতিষ্ঠা দান করেন।",
            response_en="Saturn's 7.5-year transit through 12th, 1st and 2nd from natal Moon is Sade Sati. 4th and 8th transits are Dhaiyas.",
            remedy_bn="শনিবার সন্ধ্যায় অশ্বত্থ বৃক্ষমূলে সরিষার তেলের প্রদীপ প্রজ্জ্বলন, শনি চালিসা পাঠ এবং কালো তিল, লোহার পাত্র ও কালো কম্বল দান পরম শুভ।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="গজকেশরী যোগ (Gajakesari Yoga) ও দেবগুরু আশীর্বাদ",
            trigger_keywords=["গজকেশরী", "গজ কেশরী", "gajakesari", "বৃহস্পতি চন্দ্র", "রাজযোগ"],
            category="kundli",
            response_bn="চন্দ্র থেকে বৃহস্পতি কেন্দ্রস্থানে (১ম, ৪র্থ, ৭ম বা ১০ম ভাবে) অবস্থান করলে অত্যন্ত শক্তিশালী গজকেশরী যোগ সৃষ্টি হয়। জাতক সমাজে প্রভূত সম্মান, অগাধ পাণ্ডিত্য, রাজকীয় ঐশ্বর্য এবং সৎ গুণের অধিকারী হন। বৃহস্পতি ও চন্দ্র উভয়ের শুভ বলাবল থাকলে ব্যক্তি দীর্ঘায়ু ও অপ্রতিদ্বন্দ্বী প্রভাবশালী হন।",
            response_en="Gajakesari Yoga forms when Jupiter is in a Kendra (1st, 4th, 7th, 10th) from Moon, conferring majesty and intellect.",
            remedy_bn="প্রতি বৃহস্পতিবার হলুদ বস্ত্র পরিধান, ছোলার ডাল ও কলা দান এবং 'ॐ বৃহস্পতয়ে নমঃ' ১০৮ বার জপ শুভ ফল বৃদ্ধি করে।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="পঞ্চ মহাপুরুষ যোগ (Pancha Mahapurusha Yogas)",
            trigger_keywords=["পঞ্চ মহাপুরুষ", "রুচক", "ভদ্র", "হংস", "মালব্য", "শশ যোগ", "mahapurusha"],
            category="kundli",
            response_bn="মঙ্গল, বুধ, বৃহস্পতি, শুক্র বা শনি স্বক্ষেত্র বা তুঙ্গী হয়ে কেন্দ্রে (১, ৪, ৭, ১০ম ভাবে) অবস্থান করলে পঞ্চ মহাপুরুষ যোগ গঠিত হয়: মঙ্গল সৃষ্টি করে 'রুচক' যোগ (পরাক্রম ও সেনাপতি), বুধ সৃষ্টি করে 'ভদ্র' যোগ (মেধা ও বাণিজ্য), বৃহস্পতি সৃষ্টি করে 'হংস' যোগ (ধর্ম ও পাণ্ডিত্য), শুক্র সৃষ্টি করে 'মালব্য' যোগ (সৌন্দর্য, কলা ও প্রাচুর্য), এবং শনি সৃষ্টি করে 'শশ' যোগ (জননেতা ও দীর্ঘস্থায়ী স্থায়িত্ব)।",
            response_en="Pancha Mahapurusha yogas: Ruchaka (Mars), Bhadra (Mercury), Hamsa (Jupiter), Malavya (Venus), Sasa (Saturn) exalted/own sign in Kendras.",
            remedy_bn="সংশ্লিষ্ট মহাপুরুষ যোগের কারক গ্রহের রত্ন ধারণ ও স্তোত্র পাঠ জাতকের রাজযোগের শক্তি বহুগুণ জাগ্রত করে।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="নীচভঙ্গ রাজযোগ (Neechbhanga Raj Yoga)",
            trigger_keywords=["নীচভঙ্গ", "নীচ ভঙ্গ", "neechbhanga", "গ্রহ নীচ", "রাজযোগ"],
            category="kundli",
            response_bn="কোনো গ্রহ নীচ রাশিতে অবস্থান করা সত্ত্বেও যদি সেই নীচ রাশির অধিপতি অথবা সেই রাশিতে তুঙ্গী হওয়া গ্রহ কেন্দ্রস্থানে অবস্থান করে, তবে নীচভঙ্গ রাজযোগ সৃষ্টি হয়। জীবনের প্রথমার্ধে প্রবল সংগ্রাম আসলেও মধ্যবয়স থেকে ব্যক্তি রাজতুল্য সাফল্য ও অকল্পনীয় খ্যাতি অর্জন করেন।",
            response_en="Neechbhanga Raj Yoga turns planetary debilitation into royal elevation through dispositor or exaltation-lord Kendra placement.",
            remedy_bn="সংশ্লিষ্ট নীচ গ্রহের বীজমন্ত্র জপ এবং তার অধিপতি দেবতার আরাধনা দ্রুত সাফল্য নিশ্চিত করে।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="বুধাদিত্য যোগ (Budhaditya Yoga) ও মেধা বিকাশ",
            trigger_keywords=["বুধাদিত্য", "সূর্য বুধ", "budhaditya", "মেধা যোগ"],
            category="kundli",
            response_bn="একই রাশিতে সূর্য ও বুধের যুগল অবস্থানকে বুধাদিত্য যোগ বলা হয়। বুধ সূর্যের অতি সন্নিকটে দগ্ধ (Combust) না হলে ব্যক্তি তীক্ষ্ণ মেধা, চমৎকার যোগাযোগ দক্ষতা, সরকারি সম্মান ও সফল ব্যবসায়ী হিসেবে প্রতিষ্ঠিত হন। বিশেষ করে লগ্ন, ৫ম বা ১০ম ভাবে এই যোগ পরম শুভ।",
            response_en="Budhaditya Yoga (Sun + Mercury) confers razor-sharp intellect, administrative authority, and oratory brilliance.",
            remedy_bn="প্রতিদিন সূর্য প্রণাম, গায়ত্রী মন্ত্র জপ এবং বুধবার সবুজ মুগ ডাল দান ও পন্না বা পান্না রত্ন ধারণ অত্যন্ত উপযোগী।",
            priority=8,
            is_active=True,
        ),
        AICustomRule(
            rule_title="গুরু চণ্ডাল দোষ (Guru Chandal Dosha) ও রাহু-বৃহস্পতি যোগ",
            trigger_keywords=["গুরু চণ্ডাল", "guru chandal", "রাহু বৃহস্পতি", "চণ্ডাল যোগ"],
            category="kundli",
            response_bn="কুণ্ডলীতে দেবগুরু বৃহস্পতির সাথে ছায়াগ্রহ রাহুর সহাবস্থান বা প্রত্যক্ষ দৃষ্টি থাকলে গুরু চণ্ডাল দোষ গঠিত হয়। এর ফলে গুরুজনদের সাথে মতবিরোধ, ধর্মের প্রতি সন্দেহ ও নীতিভ্রষ্ট সিদ্ধান্ত গ্রহণের ঝুঁকি তৈরি হয়। তবে বৃহস্পতির ডিগ্রি শক্তিশালী হলে ব্যক্তি প্রথাগত চিন্তার বাইরে গিয়ে আধুনিক গবেষণায় বৈপ্লবিক সাফল্য লাভ করেন।",
            response_en="Guru Chandal Dosha forms when Jupiter is conjunct Rahu, creating philosophical conflicts and unorthodox intellect.",
            remedy_bn="ভগবান শ্রীবিষ্ণুর সহস্রনাম পাঠ, বৃহস্পতিবার হলুদ ছোলার ডাল দান এবং রাহুর শান্তিকল্পে দুর্গা সপ্তশতী পাঠ মহৌষধ।",
            priority=8,
            is_active=True,
        ),
        AICustomRule(
            rule_title="কেমদ্রুম যোগ (Kemadruma Yoga) ও চন্দ্র শক্তি",
            trigger_keywords=["কেমদ্রুম", "কেমদ্রুম যোগ", "kemadruma", "চন্দ্র একা"],
            category="kundli",
            response_bn="জন্মকুণ্ডলীতে চন্দ্রের ২য় এবং ১২শ উভয় স্থানেই কোনো গ্রহ (সূর্য, রাহু, কেতু ব্যতীত) না থাকলে কেমদ্রুম যোগ গঠিত হয়। এর ফলে মানসিক একাকীত্ব ও আর্থিক উত্থান-পতন আসতে পারে। তবে চন্দ্র কেন্দ্রে থাকলে বা কোনো শুভ গ্রহ দ্বারা দৃষ্ট হলে এই যোগ তৎক্ষণাৎ ভঙ্গ হয়ে শুভ ফল প্রদান করে।",
            response_en="Kemadruma Yoga forms when 2nd and 12th from Moon are vacant of planets, mitigated by Kendra placement or Jupiter aspect.",
            remedy_bn="প্রতি সোমবার শিবলিঙ্গে কাঁচা দুধ ও শ্বেতচন্দন অর্পণ, 'ॐ সোঁ সোমায় নমঃ' জপ এবং রূপার আংটিতে মুক্তা বা চন্দ্রকান্ত মণি ধারণ শুভ।",
            priority=8,
            is_active=True,
        ),
        AICustomRule(
            rule_title="পিতৃদোষ (Pitra Dosha) লক্ষণ ও প্রতিকার",
            trigger_keywords=["পিতৃদোষ", "পিতৃ দোষ", "pitra dosha", "নবম ভাব দোষ"],
            category="kundli",
            response_bn="কুণ্ডলীতে ৯ম ভাবে সূর্য বা বৃহস্পতির সাথে রাহু, কেতু বা শনির অশুভ সংযোগ ঘটলে পিতৃদোষ গঠিত হয়। বংশবৃদ্ধি ও পারিবারিক উন্নতিতে বাধা এর প্রধান লক্ষণ।",
            response_en="Pitra Dosha occurs when 9th house or Sun/Jupiter is afflicted by Rahu, Ketu or Saturn.",
            remedy_bn="অমাবস্যা তিথিতে পূর্বপুরুষদের উদ্দেশ্যে তর্পণ, গয়ায় পিণ্ডদান, বটবৃক্ষে জল অর্পণ এবং ব্রাহ্মণ ও দুঃস্থদের অন্নদান মহৌষধ।",
            priority=8,
            is_active=True,
        ),
        # --- MATCHMAKING ---
        AICustomRule(
            rule_title="অষ্টকূট বিবাহ মেলাক (Ashtakoot Kundli Matching - 36 Points)",
            trigger_keywords=["কুন্ডলী মেলাক", "বিবাহ মিল", "ashtakoot", "gun milan", "নাড়ী দোষ", "ভকূট দোষ", "যোটক বিচার"],
            category="matchmaking",
            response_bn="বৈদিক জ্যোতিষে ৩৬ গুণের মধ্যে ১৮ বা তদূর্ধ্ব গুণ শুভ বিবাহ হিসেবে বিবেচিত হয় (বর্ণ ১, বশ্য ২, তারা ৩, যোনি ৪, গ্রহ মৈত্রী ৫, গণ ৬, ভকূট ৭, নাড়ী ৮)। নাড়ী দোষ (৮ নম্বর) ও ভকূট দোষ (৭ নম্বর) সবচেয়ে গুরুত্বপূর্ণ। তবে বর-কন্যার জন্মরাশি এক কিন্তু নক্ষত্র ভিন্ন হলে, অথবা নক্ষত্র এক কিন্তু পদ ভিন্ন হলে নাড়ী দোষ স্বয়ংক্রিয়ভাবে খণ্ডিত হয়।",
            response_en="Ashtakoot assesses 36 points across 8 kootas. 18+ is acceptable. Nadi (8) and Bhakoot (7) cancellations are classical.",
            remedy_bn="নাড়ী দোষ থাকলে মহামৃত্যুঞ্জয় হোম, স্বর্ণ দান এবং বিষ্ণু-লক্ষ্মী আরাধনা দাম্পত্য জীবনে পরম রক্ষা কবচ হিসেবে কাজ করে।",
            priority=10,
            is_active=True,
        ),
        # --- NUMEROLOGY ---
        AICustomRule(
            rule_title="মূলাঙ্ক ও ভাগ্যাঙ্ক নির্ণয় পদ্ধতি (Numerology Mulank & Bhagyank)",
            trigger_keywords=["মূলাঙ্ক", "ভাগ্যাঙ্ক", "mulank", "bhagyank", "driver number", "conductor number", "লাইফ পাথ"],
            category="numerology",
            response_bn="মাসের জন্ম তারিখের একক যোগফল হলো মূলাঙ্ক (Psychic/Driver Number), যা জাতকের অভ্যন্তরীণ স্বভাব ও ব্যক্তিত্ব নির্দেশ করে। সম্পূর্ণ জন্মতারিখের (দিন+মাস+বছর) সমষ্টি হলো ভাগ্যাঙ্ক (Destiny/Conductor Number), যা জীবনের কর্মক্ষেত্র ও ভাগ্যরেখা নির্দেশ করে। সংখ্যা ১ (সূর্য), ২ (চন্দ্র), ৩ (গুরু), ৪ (রাহু), ৫ (বুধ), ৬ (শুক্র), ৭ (কেতু), ৮ (শনি), ৯ (মঙ্গল) দ্বারা শাসিত।",
            response_en="Mulank is the day reduced to single digit 1-9; Bhagyank is full birth date sum. Governed by 9 planets.",
            remedy_bn="আপনার মূলাঙ্ক ও ভাগ্যাঙ্কের মিত্র সংখ্যার রঙ ব্যবহার এবং সংশ্লিষ্ট গ্রহের বীজমন্ত্র জপ জীবনের অগ্রগতিতে তীব্র গতি এনে দেয়।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="মোবাইল নিউমেরোলজি ও শুভ অঙ্ক-জোড়ী (Mobile Number Vibration)",
            trigger_keywords=["মোবাইল নম্বর", "মোবাইল নিউমেরোলজি", "mobile numerology", "lucky mobile number", "অঙ্ক জোড়ী"],
            category="numerology",
            response_bn="মোবাইল নম্বরের ১০টি অঙ্কের মোট যোগফল (Compound Number) এবং তার একক শক্তি জাতকের মূলাঙ্ক ও ভাগ্যাঙ্কের মিত্র হওয়া আবশ্যক। ক্লায়েন্টের নির্দেশিকা মতে শুভ অঙ্ক-জোড়ী: ১৫/৫১ (অর্থ ও যোগাযোগ বৃদ্ধি), ১৯/৯১ (উচ্চ পদ ও নেতৃত্ব), ৩৭/৭৩ (বিপুল সমৃদ্ধি ও সৌভাগ্য), ২৪/৪২ (সম্পর্ক ও সামাজিক প্রতিপত্তি)। প্রতিকূল জোড়ী: ১৮/৮১ (বিলম্ব ও আর্থিক চাপ), ৪৮/৮৪ (আইনি জটিলতা)।",
            response_en="Mobile total must align with Mulank & Bhagyank. Benefic pairs include 15/51, 19/91, 37/73, 24/42. Malefic pairs: 18/81, 48/84.",
            remedy_bn="মোবাইল নম্বরের একক যোগফল যেন কখনোই আপনার মূলাঙ্কের শত্রু সংখ্যা (যেমন ১ এর জন্য ৮ বা ৬) না হয় তা নিশ্চিত করুন।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="চ্যালডিয়ান নামতত্ত্ব ও নাম সংশোধন (Chaldean Name Numerology)",
            trigger_keywords=["নাম সংখ্যা", "name sound", "chaldean", "নাম সংশোধন", "নামের অর্থ"],
            category="numerology",
            response_bn="চ্যালডিয়ান পদ্ধতিতে ইংরেজি বর্ণমালার অক্ষর ১ থেকে ৮ সংখ্যার সাথে সম্পর্কিত (৯ সংখ্যাটি পবিত্র বলে এতে যুক্ত নয়)। নামের আদ্যক্ষর ব্যক্তির শোবার ঘরের বাস্তু, বসার দিক ও স্বাস্থ্য নিয়ন্ত্রণ করে। সম্পূর্ণ নামের যৌগিক সংখ্যা যেন জাতকের মূলাঙ্ক ও ভাগ্যাঙ্কের সাথে সুষম কম্পাঙ্কে থাকে, তবেই জীবনে সাফল্য সুনিশ্চিত হয়।",
            response_en="Chaldean assigns letters A-Z to numbers 1-8. Name vibration governs bedroom vastu and aligns with core numbers.",
            remedy_bn="নামের স্পেলিং সংশোধন করে ১, ৩, ৫ বা ৬ যৌগিক সংখ্যায় আনা ব্যবসা ও প্রতিষ্ঠার জন্য অত্যন্ত কার্যকরী।",
            priority=8,
            is_active=True,
        ),
        # --- PALMISTRY ---
        AICustomRule(
            rule_title="বিবাহ রেখা ও ক্লায়েন্টের ১২টি কার্ডের নিয়ম (Marriage Palmistry)",
            trigger_keywords=["বিবাহ রেখা", "marriage line", "হস্তরেখা বিবাহ", "বিয়ে কবে হবে", "ডিভোর্স রেখা"],
            category="palmistry",
            response_bn="কনিষ্ঠা আঙুলের মূল ও হৃদয়রেখার মধ্যবর্তী স্থানে বুধ পর্বতে বিবাহ রেখা থাকে। ক্লায়েন্টের হস্তরেখা কার্ড নির্দেশিকা অনুযায়ী: ১টি সুস্পষ্ট গভীর রেখা সুখী ও দীর্ঘস্থায়ী বিবাহ নির্দেশ করে। রেখার মুখে বা শেষে কাঁটা (Fork) থাকলে প্রাথমিক মতবিরোধ বা দূরত্ব নির্দেশ করে। রেখায় দ্বীপ (Island) মানসিক আঘাত নির্দেশ করে। রেখা যদি নিচের দিকে নেমে হৃদয়রেখাকে স্পর্শ করে তবে তা দাম্পত্য জীবনে তীব্র সংকট বা বিচ্ছেদের ইঙ্গিত দেয়।",
            response_en="Marriage line sits on Mercury mount. 1 deep line = loyal union; fork = distance; downward curve touching heart line = grief.",
            remedy_bn="শুক্রবার দেবী লক্ষ্মী ও মা কাত্যায়নীর চরণে লাল গোলাপ অর্পণ এবং ওপাল বা সাদা জারকন ধারণ দাম্পত্য কলহ নিবারণ করে।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="হাতের ১১টি লুপ ও ৪টি আঙুলের তত্ত্ব (Loops on Hand & Finger Elements)",
            trigger_keywords=["হাতের লুপ", "loop of industry", "loop of raja", "আঙুলের তত্ত্ব", "palm loops"],
            category="palmistry",
            response_bn="ক্লায়েন্টের নির্দেশিকা স্লাইড অনুসারে হাতের ১১টি লুপ: তর্জনী ও মধ্যমার মাঝে সংবেদনশীলতার লুপ (Sensitivity), মধ্যমা ও অনামিকার মাঝে শিল্পের লুপ (Industry), অনামিকা ও কনিষ্ঠার মাঝে অবসরের লুপ (Leisure), বৃহস্পতি পর্বতে রাজকীয় নেতৃত্বের লুপ (Loop of Raja), নিম্ন মঙ্গলে সাহসের লুপ (Courage), উচ্চ মঙ্গলে অসাধারণ স্মৃতির লুপ (Memory)। তর্জনী হলো গরম জল (জলীয় বিস্তার), মধ্যমা মৃত্তিকা (ধৈর্য ও স্থায়িত্ব), অনামিকা অগ্নি (তেজ ও সৃজনশীলতা), কনিষ্ঠা বায়ু (যোগাযোগ ও বাণিজ্য)।",
            response_en="11 Loop positions define Raja leadership, Industry, Memory, Leisure. Fingers govern Hot Water, Earth, Fire, Air.",
            remedy_bn="হাতের যে গুণটি দুর্বল, সংশ্লিষ্ট আঙুলের ধাতু ও রত্ন ধারণের মাধ্যমে সেই শক্তিকে জাগ্রত করা যায়।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="হস্তরেখায় ভাগ্যরেখা ও রবিরেখা (Fate Line & Sun Line)",
            trigger_keywords=["ভাগ্যরেখা", "রবিরেখা", "fate line", "sun line", "অর্থ রেখা", "খ্যাতি রেখা"],
            category="palmistry",
            response_bn="মনিবন্ধ বা চন্দ্র পর্বত থেকে সোজা শনি পর্বতের দিকে উত্থিত রেখাকে ভাগ্যরেখা (Line of Saturn) বলা হয়। অনামিকার মূলস্থিত রবি পর্বতের দিকে ঊর্ধ্বমুখী রেখাকে রবিরেখা বা সূর্যরেখা বলা হয়। রবিরেখা সুস্পষ্ট ও খণ্ডনহীন হলে ব্যক্তি সমাজে বিপুল খ্যাতি, রাষ্ট্রীয় সম্মান ও যশ লাভ করেন।",
            response_en="Fate line governs career stability towards Saturn; Sun line grants fame and recognition on Apollo mount.",
            remedy_bn="প্রতি রবিবার সূর্যপ্রণাম এবং বুধবার গণেশ স্তোত্র পাঠ ভাগ্যরেখা ও রবিরেখার শক্তিকে প্রবলভাবে জাগ্রত করে।",
            priority=9,
            is_active=True,
        ),
        # --- FACE READING ---
        AICustomRule(
            rule_title="সমুদ্রিক শাস্ত্র: মুখের ১২টি স্থান ও কপাল রেখা (12 Facial Palaces)",
            trigger_keywords=["মুখমণ্ডল বিচার", "face reading", "সমুদ্রিক শাস্ত্র", "কপালের রেখা", "১২টি স্থান", "তিল বিচার"],
            category="face_reading",
            response_bn="সমুদ্রিক শাস্ত্র অনুযায়ী মুখমণ্ডলের ১২টি স্থান মানুষের ভাগ্য নির্ধারণ করে: দুই ভ্রূর মধ্যবর্তী অংশ হলো জীবন স্থান (Life Palace), নাসিকাগ্র ও নাসারন্ধ্র হলো ধন স্থান (Wealth Palace), কপাল হলো কর্ম ও খ্যাতি স্থান। কপালের সবচেয়ে উপরের রেখা শনি রেখা (জ্ঞান ও দীর্ঘায়ু), মাঝেরটি বৃহস্পতি রেখা (মর্যাদা ও আধিপত্য), এবং নিচেরটি মঙ্গল রেখা (সাহস ও শৌর্য)। নাসিকাগ্রে তিল থাকলে আকস্মিক ধনলাভ হয় কিন্তু ব্যয়ের প্রবণতা বেশি থাকে।",
            response_en="Samudrik Shastra governs 12 Facial Palaces. Forehead features Saturn, Jupiter, Mars lines.",
            remedy_bn="ভ্রূ যুগলের মাঝে তৃতীয় নেত্রে চন্দন বা জাফরানের তিলক ধারণ করলে ভাগ্য স্থান ও মানসিক তেজ অভূতপূর্ব বৃদ্ধি পায়।",
            priority=9,
            is_active=True,
        ),
        # --- VASTU SHASTRA ---
        AICustomRule(
            rule_title="বাস্তুশাস্ত্র: ১৬টি দিক ও মহাবাস্তু নিয়ম (16 Vastu Zones)",
            trigger_keywords=["বাস্তু", "বাস্তুশাস্ত্র", "vastu", "রান্নাঘর বাস্তু", "ঈশান কোণ", "নৈঋত কোণ", "বাস্তু প্রতিকার"],
            category="vastu",
            response_bn="মহাবাস্তু মতে বাড়ি ১৬টি অঞ্চলে বিভক্ত। উত্তর-পূর্ব (ঈশান) হলো দৈব ও আধ্যাত্মিক দিক (পূজাঘর/ধ্যান)। দক্ষিণ-পূর্ব (অগ্নি) হলো আর্থিক প্রবাহ ও রন্ধনশালা। দক্ষিণ-পশ্চিম (নৈঋত) হলো স্থায়িত্ব ও সম্পর্কের ক্ষেত্র (মাস্টার বেডরুম)। উত্তর (কুবের) হলো নতুন সুযোগ ও ধনাগম। ক্লায়েন্টের ১৪৮টি মহৌষধির মধ্যে: দক্ষিণ-পূর্বে নীল বা কালো রঙ থাকলে নগদ অর্থের টানাটানি হয় (প্রতিকার: লাল বা গোলাপী আলোর ব্যবহার)। বিবাহে বিলম্ব হলে দক্ষিণ-পশ্চিমে টয়লেট বা কাটা অংশ পরীক্ষা করে সেখানে একজোড়া প্রেমের পাখি স্থাপন করুন।",
            response_en="16 Zones: NE for Mandir, SE for Kitchen, SW for Master Bed, N for Wealth. Blue in SE blocks cash. Love birds in SW cure marriage delay.",
            remedy_bn="ভাঙচুর ছাড়া বাস্তু প্রতিকার: সঠিক রঙের টেপ বা তামার তার দিয়ে অনুচিত জোন কেটে দেওয়া এবং দক্ষিণ-পূর্বে লাল বাল্ব জ্বালানো মহৌষধ।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="রত্ন ও রুদ্রাক্ষ ধারণের শাস্ত্রীয় বিধি (Gemstone & Rudraksha Selection)",
            trigger_keywords=[
                "রত্ন", "রত্নপাথর", "gemstone", "রুদ্রাক্ষ", "rudraksha", "কোন রত্ন পরব", "रत्न", "रुद्राक्ष",
                "মুক্তা", "প্রবাল", "নীলা", "পোখরাজ", "হীরা", "পান্না", "চুনি", "মাণিক্য",
                "मोती", "मूंगा", "नीलम", "पुखराज", "हीरा", "पन्ना", "माणिक",
                "pearl", "red coral", "sapphire", "emerald", "ruby", "wear diamond", "moonga", "neelam", "pukhraj", "ratna", "ratno",
            ],
            category="remedies",
            response_bn="জ্যোতিষশাস্ত্র মতে কখনোই অশুভ বা মারক গ্রহের রত্ন ধারণ করা উচিত নয়। রত্ন সর্বদা শুভ ত্রিকোণপতি (১ম লগ্নপতি, ৫ম ভাবপতি, ৯ম ভাগ্যপতি) গ্রহের ধারণ করতে হয়। যেমন: বৃশ্চিক লগ্নে মাণিক্য বা প্রবাল অমৃতসম কিন্তু শুক্রের হীরা বিষতুল্য। বাধক গ্রহের রত্ন কখনোই পরা উচিত নয়, সে ৯ম বা ১০ম ভাবের অধিপতি হলেও (চর লগ্নে ১১শ, স্থির লগ্নে ৯ম, দ্বিস্বভাব লগ্নে ৭ম ভাবের অধিপতি বাধক)। রুদ্রাক্ষ হলো শিবের পবিত্র অশ্রু—১ মুখী (সূর্য), ২ মুখী (চন্দ্র), ৩ মুখী (মঙ্গল), ৪ মুখী (বুধ), ৫ মুখী (বৃহস্পতি), ৬ মুখী (শুক্র), ৭ মুখী (শনি), ৮ মুখী (রাহু), ৯ মুখী (কেতু)। রুদ্রাক্ষের কোনো পার্শ্বপ্রতিক্রিয়া নেই।",
            response_en="Gemstones must only be worn for benefic Yogakaraka / Trikona lords (1, 5, 9), and never for the Badhak planet, even when it rules the 9th or 10th (lord of the 11th for a movable Lagna, 9th for fixed, 7th for dual). Rudrakshas align with planetary lords without adverse effects.",
            response_hi="रत्न केवल शुभ त्रिकोण (1, 5, 9) या योगकारक ग्रहों के ही धारण करने चाहिए; मारक ग्रह का रत्न न पहनें। बाधक ग्रह का रत्न कभी न पहनें, चाहे वह नवम या दशम का स्वामी हो (चर लग्न में 11वें, स्थिर में 9वें, द्विस्वभाव में 7वें भाव का स्वामी बाधक है)। रुद्राक्ष बिना किसी दुष्प्रभाव के ग्रहों को संतुलित करता है।",
            remedy_bn="শুক্লপক্ষের শুভ নক্ষত্র ও গ্রহের হোরায় যথাযথ প্রাণপ্রতিষ্ঠা করে উপযুক্ত ধাতু সহকারে রত্ন ধারণ করা বিধেয়।",
            remedy_en="Wear certified gemstones consecrated in the planet's auspicious Hora during Shukla Paksha in the prescribed metal ring.",
            remedy_hi="शुक्ल पक्ष के शुभ नक्षत्र और संबंधित ग्रह की होरा में प्राण-प्रतिष्ठा कर उपयुक्त धातु में रत्न धारण करें।",
            priority=10,
            is_active=True,
        ),
        # --- NEW & UPDATED CLIENT CANONS (LAL KITAB, TAROT, NEW PALMISTRY, ROYAL NAME, KP, LO SHU) ---
        AICustomRule(
            rule_title="লাল কিতাব মহাউপায় ও সতর্কতা (Lal Kitab Mahaupay & Precautions)",
            trigger_keywords=["লাল কিতাব", "lal kitab", "লাল किताब", "लाल किताब", "mahaupay", "মহাউপায়", "তমো উপায়"],
            category="lal_kitab",
            response_bn="লাল কিতাব অনুসারে গ্রহ কেবল ১২টি পাকা ঘর ও কর্মের দ্বারা ফল দেয়। কোনো গ্রহের প্রতিকারের আগে তার সতর্কতা (পরহেজ) মানা বাধ্যতামূলক—যেমন সূর্যের প্রতিকারের আগে চরিত্র শুদ্ধি ও গুড়/তামার ব্যবহার, শনির জন্য কাক-কুকুরকে খাদ্য ও নেশা বর্জন, এবং রাহুর জন্য মাটির পাত্রে জৌ বা তামার মুদ্রা প্রবাহিত করা।",
            response_en="Lal Kitab evaluates planets purely by fixed houses (Pakka Ghar) and karmic conduct. Always follow precautions (Parhez) alongside remedies: feed cows/crows/dogs, offer copper coin in running water for Rahu, jaggery+wheat on Sundays for Sun, and avoid wrong addictions for Saturn.",
            response_hi="लाल किताब के अनुसार ग्रह पक्के घर और कर्मों के आधार पर फल देते हैं। किसी भी उपाय से पहले सावधानियाँ (परहेज) अनिवार्य हैं—जैसे सूर्य के लिए गुड़ व तांबे का दान, राहु के लिए बहते जल में तांबे का सिक्का, तथा शनि के लिए कबूतर-कुत्ते को भोजन व नशे से दूर रहना।",
            remedy_bn="একটানা ৪৩ দিন ধরে সূর্যোদয়ের পর তামার ঘট থেকে সূর্যকে অর্ঘ্য দিন এবং পিতৃঋণ/মাতৃঋণ মুক্তিতে গরু ও কন্যাদের সেবা করুন।",
            remedy_en="Perform remedies continuously for 43 days after sunrise; feed Kanyas/cows and keep a square piece of silver for mental calm.",
            remedy_hi="उपाय लगातार 43 दिनों तक सूर्योदय के बाद करें; गौसेवा व कन्या पूजन करें तथा मन की शांति के लिए चांदी का चौकोर टुकड़ा रखें।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="ট্যারো কার্ড সময় ও বৈদিক গ্রহ সংযোগ (Tarot Speeds & Vedic Graha)",
            trigger_keywords=["ট্যারো", "তারোট", "tarot", "टैरो", "major arcana", "minor arcana", "tarot timing"],
            category="tarot",
            response_bn="ট্যারো মাস্টার কোর্স অনুযায়ী Major Arcana গভীর নিয়তি ও দীর্ঘমেয়াদী পরিবর্তনের (সৌর মাস থেকে বছর) নির্দেশক। Minor Arcana-র ৪টি স্যুটের গতি ভিন্ন: Wands (অগ্নি — দিন/সপ্তাহ, দ্রুত কর্ম), Swords (বায়ু — সপ্তাহ, চিন্তা ও সিদ্ধান্ত), Cups (জল — মাস, আবেগ ও সম্পর্ক), Pentacles (মৃত্তিকা — বছর, স্থায়ী অর্থ ও সম্পত্তি)। প্রতিটি কার্ড নির্দিষ্ট বৈদিক গ্রহ ও নক্ষত্রীয় সৌর-গোচরের সাথে যুক্ত।",
            response_en="Tarot timing follows elemental speeds: Major Arcana = Fated/Years+Solar Ingress; Wands (Fire) = Days; Swords (Air) = Weeks; Cups (Water) = Months; Pentacles (Earth) = Years. Each card resonates directly with a Vedic Graha.",
            response_hi="टैरो मास्टर कोर्स के अनुसार Major Arcana भाग्य व दीर्घकालीन परिवर्तन (वर्ष) दर्शाता है। Minor Arcana की चार गतियाँ हैं: Wands (अग्नि — दिन), Swords (वायु — सप्ताह), Cups (जल — मास), और Pentacles (पृथ्वी — वर्ष)। प्रत्येक कार्ड एक वैदिक ग्रह से जुड़ा है।",
            remedy_bn="কোনো কার্ড নেতিবাচক বা বাধা নির্দেশ করলে সংশ্লিষ্ট বৈদিক গ্রহের বীজমন্ত্র জপ ও নির্দিষ্ট রঙের পোশাক ধারণ দ্রুত ভারসাম্য আনে।",
            remedy_en="Balance challenging cards through the mapped Vedic Graha mantra and supportive elemental color.",
            remedy_hi="चुनौतीपूर्ण कार्ड का संतुलन उससे जुड़े वैदिक ग्रह के मंत्र और शुभ रंग से करें।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="ট্যারো কোর্ট কার্ড ব্যক্তিত্ব, সংখ্যা-গ্রহ ও সপ্তাহের দিন (Court Cards Age/Gender & P8 Numerology)",
            trigger_keywords=["court card", "page", "knight", "queen", "king", "tarot numerology", "তারোট সংখ্যা", "কোর্ট কার্ড"],
            category="tarot",
            response_bn="দীপালি (Psychdoor) ট্যারো মাস্টার কোর্স অনুযায়ী কোর্ট কার্ড বাস্তব মানুষের বয়স ও স্বভাব বোঝায়: Page = শিশু বা তরুণ, Knight = ২০–৩৫ বছরের তেজস্বী পুরুষ, Queen = পরিণত মমতাময়ী/সচেতন নারী, King = পরিণত প্রভাবশালী পুরুষ। সংখ্যার গ্রহ-বার (P8): ১=সূর্য (রবি), ২=চন্দ্র (সোম), ৩=বৃহস্পতি (বৃহঃ), ৪=রাহু/ইউরেনাস (মঙ্গল/শনি), ৫=বুধ (বুধ), ৬=শুক্র (শুক্র), ৭=কেতু/নেপচুন (শনি), ৮=শনি (শনি), ৯=মঙ্গল (মঙ্গল)।",
            response_en="Tarot Master Course Court Personas (P38): Page=child/young person, Knight=20-35 masculine seeker, Queen=mature feminine, King=mature masculine. Numerology->Planet->Day (P8): 1=Sun(Sun), 2=Moon(Mon), 3=Jupiter(Thu), 4=Rahu/Uranus(Tue/Sat), 5=Mercury(Wed), 6=Venus(Fri), 7=Ketu/Neptune(Sat), 8=Saturn(Sat), 9=Mars(Tue).",
            response_hi="टैरो मास्टर कोर्स (P38) कोर्ट कार्ड व्यक्तित्व: Page=युवा/किशोर, Knight=20-35 वर्षीय पुरुष, Queen=परिपक्व महिला, King=परिपक्व पुरुष। अंक-ग्रह-दिन (P8): 1=सूर्य(रवि), 2=चंद्र(सोम), 3=गुरु(गुरु), 4=राहु(मंगल/शनि), 5=बुध(बुध), 6=शुक्र(शुक्र), 7=केतु(शनि), 8=शनि(शनि), 9=मंगल(मंगल)।",
            remedy_bn="কোর্ট কার্ড বা পুনরাবৃত্ত সংখ্যা এলে সংশ্লিষ্ট গ্রহের দিনে শুভ রঙের পোশাক ও বীজমন্ত্র জপ করুন।",
            remedy_en="Align actions with the ruling planet's weekday and supportive color whenever strong court or number patterns appear.",
            remedy_hi="कोर्ट कार्ड या दोहराए गए अंक आने पर संबंधित ग्रह के वार व रंग का उपयोग करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="ট্যারো মেজর আর্খানা আর্কিটাইপ, আকাশ তত্ত্ব ও Yes/No নিয়ম (PDF P13–P34, P44)",
            trigger_keywords=["hermit tarot", "two of wands", "yes no tarot", "space element", "আকাশ তত্ত্ব", "ট্যারো হ্যাঁ না", "মেজর আর্খানা"],
            category="tarot",
            response_bn="ট্যারো মাস্টার কোর্স অনুযায়ী ২২টি মেজর আর্খানা পঞ্চম 'আকাশ তত্ত্ব' (Space + মূল উপাদান) বহন করে এবং প্রতিটির বিশেষ উপাধি আছে (যেমন Magician=Manifestation/Rev:Cheating, Empress=Fertility, Hierophant=Teacher, Lovers=Soulmate, Wheel=Karmic, Sun=Life Force, World=Completion)। Yes/No বিধি: The Hermit=NO কার্ড, Two of Wands=Maybe কার্ড, Justice=Maybe, Hanged Man/Death/Devil/Tower/Moon দুই দিকেই NO।",
            response_en="All 22 Major Arcana carry the 5th Space/Akasha element alongside Fire/Water/Air/Earth and unique archetypes (Magician=Manifestation, Empress=Fertility, Hermit=Solitude/NO Card, Two of Wands=Maybe Card, Wheel=Karmic, Sun=Life Force). Reversals turn upright YES cards into caution/NO.",
            response_hi="सभी 22 मेजर आर्काना पाँचवें 'आकाश तत्व' (Space) के साथ आते हैं। प्रमुख टैग: Magician=प्रकटीकरण, Empress=सृजन, Hermit=एकांत (NO कार्ड), Two of Wands=Maybe कार्ड, Wheel=कार्मिक, Sun=प्राणशक्ति। उल्टा (Reversed) आने पर सकारात्मक कार्ड सावधानी या 'नहीं' का संकेत देते हैं।",
            remedy_bn="কোনো প্রশ্ন 'না' বা 'অপেক্ষা' সংকেত দিলে তাড়াহুড়ো না করে সংশ্লিষ্ট গ্রহের উপায় ও ধৈর্য অবলম্বন করুন।",
            remedy_en="When Hermit or reversed cards advise patience/NO, pause major commitments and balance the ruling Graha first.",
            remedy_hi="यदि कार्ड 'नहीं' या धैर्य का संकेत दे तो जल्दबाज़ी रोकें और संबंधित ग्रह की शांति करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="ট্যারো স্যুট ও বিশেষ জীবন-ইঙ্গিত (Time Events P57, Wands/Cups/Swords/Pentacles)",
            trigger_keywords=["wands", "cups", "swords", "pentacles", "time events tarot", "ace of cups", "ten of swords", "ট্যারো সময়"],
            category="tarot",
            response_bn="PDF P57 Time Events অনুযায়ী Wands=গ্রীষ্মকাল (ঘণ্টা-দিন, মেষ/সিংহ/ধনু — নতুন চাকরি ও নতুন বাড়ি), Swords=বসন্তকাল (দিন-সপ্তাহ, কুম্ভ/মিথুন/তুলা — চুক্তি ও স্পষ্ট চিন্তা), Cups=শরৎকাল (সপ্তাহ-মাস, মীন/কর্কট/বৃশ্চিক — প্রেম ও Ace of Cups-এ গর্ভধারণ/সন্তানযোগ), Pentacles=শীতকাল (মাস-বছর, বৃষ/কন্যা/মকর — অর্থ, সম্পত্তি ও স্বাস্থ্য)।",
            response_en="PDF P57 Time Events: Wands=Summer/Hours-to-Days (action, new job/house), Swords=Spring/Days-to-Weeks (ideas, contracts, clarity), Cups=Autumn/Weeks-to-Months (love, Ace of Cups pregnancy/fertility), Pentacles=Winter/Months-to-Years (money, property, steady health).",
            response_hi="PDF P57 समय नियम: Wands=ग्रीष्म (घंटों-दिन, नई नौकरी/घर), Swords=वसंत (दिन-सप्ताह, विचार व अनुबंध), Cups=शरद (सप्ताह-मास, प्रेम व Ace of Cups में संतान योग), Pentacles=शीत (मास-वर्ष, धन व संपत्ति)।",
            remedy_bn="স্যুট অনুযায়ী সঠিক ঋতু ও সপ্তাহের দিন মিলিয়ে গুরুত্বপূর্ণ পদক্ষেপ নিলে সাফল্যের হার বহুগুণ বাড়ে।",
            remedy_en="Align launches with the dominant suit speed and planetary day while balancing opposing elemental friction.",
            remedy_hi="प्रमुख सूट की गति और शुभ वार के अनुसार कार्य प्रारंभ करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="হস্তরেখা বায়োমেট্রিক উচ্চতা ও বৃদ্ধাঙ্গুষ্ঠ বিধি (Biometric Palm Height & Thumb)",
            trigger_keywords=["হাতের মাপ", "palm height", "height prediction", "হাত দেখে উচ্চতা", "wrist to finger", "বৃদ্ধাঙ্গুষ্ঠ", "thumb angle"],
            category="palmistry",
            response_bn="ক্লায়েন্টের বায়োমেট্রিক হস্তরেখা সূত্র অনুসারে, মধ্যমা আঙুলের ডগা থেকে মনিবন্ধ পর্যন্ত হাতের দৈর্ঘ্য (সেমি) ও লিঙ্গ থেকে ব্যক্তির শারীরিক উচ্চতা নির্ণয় করা যায় (পুরুষ ও নারীর পৃথক রিগ্রেশন সারণি: ১৭.০ থেকে ২২.৫ সেমি দৈর্ঘ্যে ৫ ফুট ০ ইঞ্চি থেকে ৬ ফুট ৭ ইঞ্চি পর্যন্ত)। নমনীয় বৃদ্ধাঙ্গুষ্ঠ অভিযোজন ক্ষমতা ও দৃঢ় অনমনীয় বৃদ্ধাঙ্গুষ্ঠ একরোখা সংকল্প নির্দেশ করে।",
            response_en="Measured palm length from middle-finger tip to wrist crease correlates with biological height using gender-calibrated tables (17.0–22.5 cm mapping across 5'0\"–6'7\"). Flexible thumb shows adaptability; stiff thumb signals fixed determination.",
            response_hi="मध्यमा उंगली की नोक से कलाई (मणिबंध) तक हथेली की लंबाई (सेमी) और लिंग के आधार पर शारीरिक ऊँचाई का सटीक अनुमान लगाया जाता है। लचीला अंगूठा अनुकूलनशीलता तथा सख्त अंगूठा दृढ़ निश्चय दर्शाता है।",
            remedy_bn="বৃদ্ধাঙ্গুষ্ঠের প্রথম পর্ব (ইচ্ছাশক্তি) ও দ্বিতীয় পর্ব (যুক্তিবোধ) সমান হলে জীবনে ভারসাম্যপূর্ণ সাফল্য আসে।",
            remedy_en="Balance willpower (1st phalanx) with logic (2nd phalanx) before taking impulsive financial or relationship steps.",
            remedy_hi="इच्छाशक्ति और तर्कशक्ति में संतुलन रखकर ही बड़े आर्थिक या पारिवारिक निर्णय लें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="ক্লিনিক্যাল হেলথ পামিস্ট্রি ও নখের লুনুলা (Health Palmistry & Lunula Fading)",
            trigger_keywords=["নখের চাঁদ", "lunula", "নখ দেখে", "health palmistry", "স্বাস্থ্য রেখা", "mercury line", "hepatic line"],
            category="palmistry",
            response_bn="স্বাস্থ্য হস্তরেখা ও নখবিজ্ঞান অনুসারে নখের গোড়ায় সাদা অর্ধচন্দ্র বা লুনুলা কনিষ্ঠা থেকে ক্ষয় পেতে শুরু করে ক্রমে বৃদ্ধাঙ্গুষ্ঠে পৌঁছালে তা হজমশক্তি হ্রাস ও কোলেস্টেরল/লিপিড বৃদ্ধির পূর্বাভাস দেয়। পাতলা বা সাদা নখ রক্তাল্পতা ও অ্যাসিডিটি, ছিদ্রযুক্ত নখ স্নায়বিক চাপ, লম্বা খাঁজ খনিজের অভাব এবং নখে সাদা দাগ (Leukonychia) জিঙ্ক ও মিনারেলের ঘাটতি নির্দেশ করে।",
            response_en="Clinical health palmistry tracks nail lunula fading from Mercury pinky toward Thumb (metabolic/lipid decline), pinholes (CNS stress), vertical ridges (mineral deficit), white nails (anemia/hyperacidity), and blue tint (oxygenation/circulation).",
            response_hi="हेल्थ पामिस्ट्री के अनुसार नाखून का सफेद अर्धचंद्र (लूनुला) यदि कनिष्ठा से घटते हुए अंगूठे की ओर जाए तो यह पाचन कमजोरी व लिपिड वृद्धि का संकेत है। सफेद नाखून एनीमिया, खड़ी रेखाएँ मिनरल कमी तथा नीलापन रक्त संचार कमी दर्शाता है।",
            remedy_bn="স্বাস্থ্যরেখায় দ্বীপ বা ভাঙন থাকলে খাদ্যাভ্যাসে শৃঙ্খলা, প্রাণায়াম এবং বুধবার বিষ্ণু-বুধ আরাধনা অত্যন্ত সহায়ক।",
            remedy_en="Combine medical checkups with disciplined nutrition, pranayama, and Mercury/Sun vitality balancing.",
            remedy_hi="नियमित चिकित्सा जाँच के साथ संतुलित आहार, प्राणायाम और बुध-सूर्य के उपाय अपनाएँ।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="সমুদ্রিক হস্তরেখা: ৪ বলয়, রাহু-কেতু পর্বত ও ১০ চক্র (4 Valayas, Rahu-Ketu & Chakras)",
            trigger_keywords=["রাহু পর্বত", "কেতু পর্বত", "বলয়", "valaya", "গুরু বলয়", "শুক্র বলয়", "চক্র চিহ্ন", "matsya", "মাছের চিহ্ন"],
            category="palmistry",
            response_bn="অরুণ পণ্ডিতের সামুদ্রিক শাস্ত্র ও ক্লায়েন্টের রিসোর্স অনুসারে হাতের কেন্দ্রে রাহু পর্বত আকস্মিক ধন-ক্ষমতা ও মণিবন্ধে কেতু পর্বত পৈতৃক আশীর্বাদ, বিদেশ ও মোক্ষ নির্দেশ করে। আঙুলে মোট চক্র সংখ্যা: ৭ চক্র (যোগী), ৮ (আর্থিক পরীক্ষা), ৯ (রাজতুল্য ঐশ্বর্য), ১০ (উচ্চ রাজপদ ও ভক্তি)। ৪ বলয়: বৃহস্পতি বলয় (নেতৃত্ব ও তন্ত্রজ্ঞান), শুক্র বলয় (সৃজনশীল আকর্ষণ), সূর্য বলয় (আত্মবিশ্বাসের পরীক্ষা) ও শনি বলয় (আত্মসংযম)।",
            response_en="Samudrika Shastra maps Rahu mount (center palm: sudden surge/wealth) and Ketu mount (wrist base: ancestral wisdom/foreign/moksha). Fingertip Chakras: 7=Yogi, 8=Financial test, 9=Kingly prosperity, 10=High State authority. Four Valayas: Brihaspati (Solomon), Shukra (Venus Girdle), Surya, Shani.",
            response_hi="सामुद्रिक शास्त्र के अनुसार हथेली के मध्य में राहु पर्वत आकस्मिक धन व मणिबंध पर केतु पर्वत पैतृक ज्ञान, विदेश व मोक्ष दर्शाता है। उंगलियों पर चक्र: 7=योगी, 8=संघर्ष, 9=राजसी वैभव, 10=उच्च राजपद। चार वलय: बृहस्पति, शुक्र, सूर्य और शनि वलय।",
            remedy_bn="হাতের ত্বকের রঙ, মাছ বা পদ্ম চিহ্নের অবস্থান বিচার করে সংশ্লিষ্ট পর্বতের গ্রহমন্ত্র জপ শুভ ফল বহুগুণ বৃদ্ধি করে।",
            remedy_en="Recite the specific Graha mantra corresponding to the mount holding rare Flag, Lotus, Fish, or Solomonic signs.",
            remedy_hi="मत्स्य, कमल, ध्वज या वलय जिस पर्वत पर हो, उस ग्रह के मंत्र का नियमित जप करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="সুওন রেখা ও আর্থ/ওয়াটার/এয়ার লাইন তত্ত্ব (Suwon Crease & Elemental Chirology)",
            trigger_keywords=["suwon", "সুওন", "water line", "earth line", "air line", "fire line", "parasite line"],
            category="palmistry",
            response_bn="ক্লায়েন্টের এলিমেন্টাল চিরোলজি অনুসারে হৃদয়রেখাকে Water Line বলা হয়—শনি পর্বতের নিচে সোজা শেষ হলে তা 'Hermit Line' (স্বাধীনচেতা); গুরু-শনির মাঝে গেলে যুক্তিবাদী; আর হৃদয়রেখা ভেঙে/বাঁকিয়ে অর্থ বা ক্ষমতার দিকে ছুটলে তা 'Suwon Crease' (সম্পর্ক-প্রিয় কিন্তু আগে আর্থিক সুরক্ষা প্রাধান্য দেয়)। আর্থ লাইনের (জীবনরেখা) শাখা চন্দ্র পর্বতে গেলে বিদেশে স্থায়ী বসবাস, আর শুক্রে ফিরে এলে দেশে প্রত্যাবর্তন বোঝায়।",
            response_en="Elemental Chirology classifies Heart=Water (Hermit under Saturn, Rational between Jupiter-Saturn, Caring high on Jupiter, Suwon Crease for security-first ambition), Head=Air, Life=Earth (6 paths: branch toward Moon=foreign settlement; curve back to Venus=homeland return; Ketu=renunciation).",
            response_hi="एलिमेंटल काइरोलॉजी में हृदय रेखा को Water Line, मस्तिष्क रेखा को Air Line तथा जीवन रेखा को Earth Line कहा जाता है। Suwon Crease व्यावहारिक व सुरक्षा-प्रमुख स्वभाव दर्शाता है, जबकि चंद्र पर्वत की ओर मुड़ती Earth Line विदेश में बसने का संकेत देती है।",
            remedy_bn="হৃদয় ও মস্তিষ্করেখার দূরত্ব খুব কম হলে উদারতা ও ধ্যান চর্চা মানসিক সংকীর্ণতা দূর করে।",
            remedy_en="Cultivate emotional openness and stress release if the Air-Water gap (quadrangle) is overly narrow.",
            remedy_hi="यदि हृदय और मस्तिष्क रेखा के बीच की दूरी कम हो तो ध्यान और उदारता का अभ्यास करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="রাজকীয় নাম সংশোধন ও ৪৩ দিনের লাল কালির বিধি (Royal Name Harmonizer & Red Ink Activation)",
            trigger_keywords=["রাজকীয় নাম", "royal name", "name harmonizer", "নাম সংশোধন", "লাল কালি", "৪৩ দিন", "red ink", "compound number"],
            category="numerology",
            response_bn="চ্যালডিয়ান রাজকীয় নাম সংশোধন বিধি অনুসারে নামের যৌগিক যোগফল (Compound Total) ১৯, ২৩, ৩৭, ৪১, ৪৬, ৫৫ অথবা ১৫, ২৪, ৩২, ৪৫ হওয়া অত্যন্ত শুভ; পাশাপাশি নামের মধ্যে BAL, RAT, RAN, SAD, WAR, END-এর মতো অশুভ ধ্বনিখণ্ড থাকা উচিত নয়। নতুন বানানটি প্রতিদিন সকালে সাদা কাগজে লাল কালিতে ১১ বার করে টানা ৪৩ দিন লিখলে শুভ কম্পন অবচেতন মনে সক্রিয় হয়।",
            response_en="Chaldean Royal Name Harmonizer targets auspicious royal compounds (19, 23, 37, 41, 46, 55, plus 15, 24, 32, 45) harmonized with Driver/Destiny and screens challenging phonetic segments (BAL, RAT, RAN, SAD, WAR, END). Write the revised spelling 11 times daily in red ink for 43 consecutive days.",
            response_hi="कैल्डियन रॉयल नेम हार्मोनाइज़र में 19, 23, 37, 41, 46, 55 तथा 15, 24, 32, 45 जैसे शुभ यौगिक अंक चुने जाते हैं और नकारात्मक ध्वनि-खंडों से बचा जाता है। नए नाम की वर्तनी लगातार 43 दिनों तक प्रतिदिन सुबह लाल स्याही से 11 बार लिखकर सक्रिय करें।",
            remedy_bn="অফিসিয়াল নথি অবিলম্বে বদল না করেও ভিজিটিং কার্ড, ইমেল স্বাক্ষর ও সোশ্যাল মিডিয়া প্রোফাইলে সংশোধিত বানান ব্যবহার শুরু করা যায়।",
            remedy_en="Begin using the harmonized spelling on social profiles, email signatures, and business cards before altering legal IDs.",
            remedy_hi="आधिकारिक दस्तावेज़ बदलने से पहले इसे विज़िटिंग कार्ड, ईमेल सिग्नेचर और सोशल मीडिया प्रोफ़ाइल में अपनाएँ।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="লো-শু গ্রিড ও রাজযোগ তীর (Lo Shu Grid Planes & Golden/Silver Arrows)",
            trigger_keywords=["লো শু", "lo shu", "loshu", "৪-৫-৬", "4-5-6", "২-৫-৮", "2-5-8", "missing number", "অনুপস্থিত সংখ্যা"],
            category="numerology",
            response_bn="বৈদিক ও লো-শু ৩×৩ গ্রিডে ৪-৯-২ হলো মানসিক সমতল, ৩-৫-৭ আবেগ ও সৃজনশীল সমতল, ৮-১-৬ ব্যবহারিক ও কর্ম সমতল। ৪-৫-৬ কর্ণকে গোল্ডেন রাজযোগ (সুবর্ণ ভাগ্য ও সম্পত্তি) এবং ২-৫-৮ কর্ণকে সিলভার বা ভূমি রাজযোগ বলা হয়। অনুপস্থিত সংখ্যার প্রতিকার সংশ্লিষ্ট ধাতু, রঙ বা ক্রিস্টাল ব্যবহারে করা হয়।",
            response_en="Lo Shu 3x3 grid maps Planes: Mental (4-9-2), Emotional (3-5-7), Practical (8-1-6), Will (9-5-1), Thought (4-3-8), Action (2-7-6), Golden Rajayoga (4-5-6), and Silver/Earth Rajayoga (2-5-8). Missing digits are balanced via elemental remedies.",
            response_hi="लो-शु ग्रिड में 4-9-2 मानसिक, 3-5-7 भावनात्मक, 8-1-6 व्यावहारिक तथा 4-5-6 (गोल्डन) व 2-5-8 (सिल्वर) राजयोग विकर्ण बनते हैं। जन्म कुंडली में अनुपस्थित अंकों का संतुलन तत्व-उपायों से किया जाता है।",
            remedy_bn="যেমন ৪ না থাকলে সবুজ কাঠের পেন, ৫ না থাকলে সবুজ ব্রেসলেট বা বুদ্ধমন্ত্র, এবং ৬ না থাকলে সোনা/সিলভার ঘড়ি শুভ।",
            remedy_en="Remedy missing 5 with emerald-green balance/5-mukhi rudraksha; missing 6 with golden strap/brass; missing 1 with copper Sun water.",
            remedy_hi="अंक 5 की कमी में हरा रंग/बुध उपाय, अंक 6 की कमी में गोल्डन घड़ी और अंक 1 के लिए तांबे से सूर्य अर्घ्य दें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="কেপি জ্যোতিষ: সাব-লর্ড ও কাস্পাল বিচার (KP Astrology Sub-Lord Promise)",
            trigger_keywords=["কেপি", "kp astrology", "sub-lord", "sublord", "সাব লর্ড", "सबलॉर्ड", "কাস্পাল", "ruling planets"],
            category="kundli",
            response_bn="কৃষ্ণমূর্তি পদ্ধতি (KP Astrology) অনুসারে প্রতিটি ভাবের চূড়ান্ত ফলাফল নির্ধারণ করে সেই ভাবের কাস্পাল সাব-লর্ড (Cuspal Sub-Lord)। গ্রহ নিজে হলো ঘটনার উৎস, নক্ষত্রাধিপতি (Starlord) বলে কী ফল ঘটবে, আর সাব-লর্ড (Sub-Lord) চূড়ান্ত হ্যাঁ বা না (স্বীকৃতি ও মান) নির্ধারণ করে। বিবাহের জন্য ৭ম সাব-লর্ডের ২, ৭, ১১ ভাবের সাথে সংযোগ এবং চাকরির জন্য ৬ষ্ঠ ও ১০ম সাব-লর্ডের ২, ৬, ১০, ১১ সংযোগ অত্যাবশ্যক।",
            response_en="In KP Astrology, the Planet is the source, the Starlord shows the nature of results, and the Sub-Lord gives the final YES/NO promise. Marriage needs 7th CSL signifying 2,7,11; career needs 6th/10th CSL signifying 2,6,10,11; foreign settlement needs 12th CSL signifying 3,9,12.",
            response_hi="कृष्णमूर्ति पद्धति (KP) में ग्रह स्रोत होता है, नक्षत्र स्वामी परिणाम का रूप बताता है और सब-लॉर्ड (Sub-Lord) घटना के होने या न होने का अंतिम निर्णय करता है। विवाह के लिए 7वें भाव का सब-लॉर्ड 2, 7, 11 तथा करियर के लिए 2, 6, 10, 11 भावों का कारक होना चाहिए।",
            remedy_bn="সঠিক কেপি বিচারের জন্য জন্মসময়ের এক সেকেন্ডের নির্ভুলতা ও লগ্ন-রাহু-চন্দ্র শাসক গ্রহ (Ruling Planets) মিলিয়ে নেওয়া অত্যন্ত গুরুত্বপূর্ণ।",
            remedy_en="Verify accurate birth time and Ruling Planets (Lagna lord/starlord, Moon lord/starlord, Day lord) for precision timing.",
            remedy_hi="सटीक केपी फलकथन के लिए सही जन्म समय और रूलिंग प्लैनेट्स का मिलान आवश्यक है।",
            priority=9,
            is_active=True,
        ),
        # --- BHRIGU NANDI NADI (BNN) & MEDICAL ASTROLOGY MASTER RULES ---
        AICustomRule(
            rule_title="ভৃগু নন্দী নাড়ী (BNN): বিবাহ, প্রেম, পুনর্মিলন ও বিশ্বস্ততা সূত্র",
            trigger_keywords=["bnn", "nadi", "ভৃগু নন্দী", "নন্দী নাড়ী", "ex return", "প্রাক্তন", "পুনর্মিলন", "reconciliation", "loyalty", "ভালোবাসা"],
            category="bnn_nadi",
            response_bn="ভৃগু নন্দী নাড়ী (BNN) মতে পুরুষের জন্য শুক্র এবং নারীর জন্য মঙ্গল বিবাহ ও সম্পর্কের মূল কারক। গোচরের বৃহস্পতি যখন জন্মকালীন শুক্র/মঙ্গলের ১-৫-৭-৯ ত্রিকোণে আসে, তখন বিবাহ বা গভীর সম্পর্কের যোগ সক্রিয় হয়। শুক্র+বুধ (১-৫-৯ বা ২য়ে) আকর্ষণ, শুক্র+মঙ্গল+রাহু/বুধ প্রেমজ/আন্তঃসাংস্কৃতিক বিবাহ এবং জন্মছকে বক্রী শুক্র/মঙ্গল বা গোচর বক্রী গ্রহ প্রাক্তন সঙ্গীর ফিরে আসা (Patch-up) নির্দেশ করে। কারকের সাথে বৃহস্পতি+সূর্য থাকলে ১০০% বিশ্বস্ততা ও রাহু+বুধ থাকলে গোপন/দ্বৈত আকর্ষণ সতর্কতা দেখা যায়।",
            response_en="In BNN, Venus is the wife/relationship Karaka for men and Mars is the husband Karaka for women. Marriage triggers when transit Jupiter connects 1/5/7/9 with the Karaka (primary cycle ages 25–36; early 13–24). Venus+Mars+Mercury/Rahu shows love/inter-cultural bonds; natal/transit retrograde Venus/Mars sparks Ex-partner patch-up; Jupiter+Sun with Karaka ensures loyalty while Ketu causes sudden breakup unless Jupiter intervenes.",
            response_hi="भृगु नंदी नाड़ी (BNN) के अनुसार पुरुष में शुक्र और महिला में मंगल विवाह कारक हैं। गोचर गुरु जब कारक से 1-5-7-9 संबंध बनाता है तब विवाह होता है। शुक्र+बुध आकर्षण, शुक्र+मंगल+राहु/बुध प्रेम विवाह, वक्री शुक्र/मंगल एक्स-पार्टनर की वापसी, तथा गुरु+सूर्य संबंध पूर्ण निष्ठा दर्शाता है।",
            remedy_bn="গোচর বৃহস্পতির শুভ সংযোগ পর্যন্ত সম্পর্কের ক্ষেত্রে ধৈর্য ও স্বচ্ছ কথোপকথন বজায় রাখুন; বৃহস্পতি ও বিবাহ-কারকের উপাসনা সম্পর্ক স্থায়ী করে।",
            remedy_en="Practice transparent communication and wait for transit Jupiter blessings over natal Venus/Mars before major relationship shifts.",
            remedy_hi="गोचर गुरु के कारक से जुड़ने तक धैर्य व स्पष्ट संवाद रखें; बृहस्पतिवार के उपाय वैवाहिक स्थिरता देते हैं।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="BNN দাম্পত্য বিরোধ, বিবাহবিচ্ছেদ, ভরণপোষণ ও আইনি মীমাংসা",
            trigger_keywords=["divorce", "বিবাহবিচ্ছেদ", "alimony", "ভরণপোষণ", "custody", "মামলা", "settlement", "out of court", "মীমাংসা", "तलाक", "एलिमनी"],
            category="bnn_nadi",
            response_bn="BNN বিবাহ-বিবাদ শাস্ত্র মতে শুক্র/মঙ্গলের ২য় ভাবে কেতু 'ভাব-বিচ্ছেদ' তৈরি করে এবং পাপ-কর্তরী যোগ দাম্পত্য দূরত্ব বাড়ায়। তবে কেতুর পর বৃহস্পতি বা বুধ থাকলে আলোচনায় মীমাংসা হয়ে বিবাহ টিকে যায়। শনি ও মঙ্গলের মাঝে বুধ থাকলে আদালতের বাইরে (Out-of-court) সমঝোতা হয়; শুক্র+রাহু+শনি (পুরুষ) বা মঙ্গল+রাহু (নারী) আর্থিক নিষ্পত্তি/ভরণপোষণ নির্দেশ করে। সন্তানের কাস্টডি বৃহস্পতি থেকে বুধ ও কেতুর নিকটতম ডিগ্রি অনুযায়ী বিচার হয়।",
            response_en="BNN Marriage Dispute Rules: Ketu in 2nd (Bhava-Viccheda) or 1-5-9 from Venus/Mars without Jupiter signals separation, whereas Ketu followed by Jupiter/Mercury brings mediation & saves the marriage. Mercury between Saturn & Mars produces out-of-court settlement; transit Jupiter crossing Mars/Saturn/Rahu ends litigation; Venus+Rahu+Saturn (male) / Mars+Rahu (female) signal alimony settlement; child custody aligns with closest degree of Mercury/Ketu to Jupiter.",
            response_hi="BNN विवाद व कानूनी नियम: कारक से दूसरे या त्रिकोण में केतु अलगाव देता है, पर केतु के आगे गुरु या बुध हो तो मध्यस्थता से विवाह बच जाता है। शनि-मंगल के मध्य बुध कोर्ट के बाहर समझौता कराता है। गुरु का गोचर मंगल/शनि/राहु को पार करते ही मुकदमा समाप्त होता है; संतान कस्टडी गुरु से बुध/केतु के निकटतम अंश से देखी जाती है।",
            remedy_bn="আইনি জটিলতা চলাকালীন সমস্ত আর্থিক নথি স্বচ্ছ রাখুন এবং গুরুজনদের (বৃহস্পতি+সূর্য+শনি) মধ্যস্থতা গ্রহণ করুন।",
            remedy_en="Keep joint financial records clean and favor mediated elders' settlement whenever Mercury bridges Saturn and Mars.",
            remedy_hi="वित्तीय अभिलेख स्पष्ट रखें और बुजुर्गों व मध्यस्थता के माध्यम से शांत समाधान को प्राथमिकता दें।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="BNN বিদেশ যাত্রা, উচ্চশিক্ষা, দেশ-দিক, ভিসা ও PR (স্থায়ী বসবাস)",
            trigger_keywords=["foreign", "বিদেশ", "abroad", "visa", "ভিসা", "green card", "pr", "অভিবাসন", "study abroad", "onsite", "mnc", "विदेश", "वीजा"],
            category="bnn_nadi",
            response_bn="BNN মতে বৃহস্পতি+চন্দ্র মূল ভ্রমণ যোগ; রাহু দীর্ঘ দূরত্ব/বিদেশ এবং কেতু স্বল্প/তীর্থযাত্রা দেয়। মকরে বৃহস্পতি, ধনুতে চন্দ্র, রাহু-কেতু অক্ষের বাইরে শনি এবং ৪র্থ ভাবে পাপগ্রহ প্রবাস ও বিদেশ-আয় নিশ্চিত করে। শনি+রাহু+বুধ (IT/ইঞ্জিনিয়ারিং), শনি+রাহু+শুক্র (হোটেল/লাক্সারি), শনি+সূর্য+রাহু (MNC ট্রান্সফার), এবং বুধ+বৃহস্পতি+রাহু বিদেশে উচ্চশিক্ষা ও বৃত্তি দেয়। দিক নির্ণয়: পূর্ব/অস্ট্রেলিয়া-জাপান (১,৫,৯ রাশি), পশ্চিম/USA-UK-কানাডা (৩,৭,১১ রাশি), উত্তর/ইউরোপ-রাশিয়া (৪,৮,১২ রাশি)। সূর্য+রাহু ২২-২৪ ও ২৭-৩০ বয়সে PR/ভিসা সাফল্য আনে।",
            response_en="BNN Foreign Travel Canon: Jupiter+Moon gives travel (Rahu=overseas, Ketu=short). Jupiter in Capricorn, Moon in Sagittarius, Saturn outside Rahu-Ketu axis, and malefics in 4th favor living/earning abroad. Saturn+Rahu+Mercury=IT/Engg, +Venus=Hotel, +Sun=MNC transfer. Study abroad=Mercury+Jupiter+Rahu. Country Directions: East signs (1,5,9)=Australia/Japan/East Asia; West (3,7,11)=USA/UK/Canada; North (4,8,12)=N.Europe/Russia. Un-afflicted Sun+Rahu grants PR around ages 22–24 & 27–30; Moon conjunction/2nd shows travel companions.",
            response_hi="BNN विदेश यात्रा नियम: गुरु+चंद्र यात्रा कराते हैं (राहु=विदेश, केतु=छोटी यात्रा)। मकर में गुरु, धनु में चंद्र, राहु-केतु अक्ष से बाहर शनि विदेश निवास पक्का करते हैं। शनि+राहु+बुध=IT, +शुक्र=होटल, +सूर्य=MNC। शिक्षा दिशाएं: 1,5,9=पूर्व (ऑस्ट्रेलिया/जापान), 3,7,11=पश्चिम (USA/UK/कनाडा), 4,8,12=उत्तर (उत्तरी यूरोप)। सूर्य+राहु 22-24 व 27-30 उम्र में PR दिलाता है।",
            remedy_bn="ভিসা ও PR অনুমোদনের আগে জন্মকালীন সূর্য-বুধের ওপর বৃহস্পতি বা রাহু গোচরের সময় আবেদন করা অত্যন্ত ফলদায়ক।",
            remedy_en="Apply for key visas/PR when transit Jupiter or Rahu aspects natal Mercury+Sun; verify compliance carefully if Mars/Ketu afflicts Sun+Rahu.",
            remedy_hi="वीजा व PR आवेदन तब करें जब गोचर गुरु या राहु जन्म के बुध+सूर्य से शुभ संबंध बनाए।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="BNN সন্তান প্রাপ্তি, সময়, গর্ভপাত প্রতিরোধ, IVF ও যমজ যোগ",
            trigger_keywords=["childbirth", "progeny", "সন্তান", "পুত্ৰ", "কন্যা", "ivf", "twins", "যমজ", "miscarriage", "adoption", "দত্তক", "संतान", "जुड़वां"],
            category="bnn_nadi",
            response_bn="BNN সন্তান সূত্র (নারীর ছক প্রধান) মতে সূর্য প্রথম পুত্র (মঙ্গল ২য় পুত্র) এবং শুক্র প্রথম কন্যা (বুধ ২য় কন্যা ও ৩য় সন্তান) নির্দেশ করে; জীবকারক বৃহস্পতি থেকে ১, ২, ৩, ৫, ৭, ৯ বা ১১শ ভাবে সূর্য/শুক্র থাকলে সন্তান নিশ্চিত। শনি সংযোগ বা সূর্য-শনি-বৃহস্পতির সংযোগহীনতায় ৯–১২ বছর বিলম্ব হতে পারে। বৃহস্পতি-মঙ্গল সরাসরি সংযোগে সিজারিয়ান, বৃহস্পতির ৫মে চন্দ্র/কর্কটে দত্তক, মঙ্গল+চন্দ্রে IVF, এবং সূর্য+রাহু/কেতু গ্রহণে প্রসবকালীন বিশেষ চিকিৎসা-যত্ন আবশ্যক।",
            response_en="BNN Childbirth Rules: Sun (1st son), Venus (1st daughter), Mars (2nd son), Mercury (2nd daughter / 3rd child) in houses 1,2,3,5,7,9,11 from Jupiter promise progeny. Absent Sun–Saturn–Jupiter connection delays childbirth by 9–12 years. Moon/Cancer 5th from Jupiter = Adoption; Moon+Mars 5th from Jupiter = IVF; direct Jupiter–Mars link = C-section delivery; Sun+Rahu = twins/medical care; Sun+Ketu or 5th/7th malefics require prenatal vigilance.",
            response_hi="BNN संतान सूत्र: गुरु से 1,2,3,5,7,9,11वें भाव में सूर्य (पुत्र) या शुक्र (पुत्री) होने पर संतान सुनिश्चित है; दूसरा पुत्र मंगल व दूसरी पुत्री/तीसरी संतान बुध से देखी जाती है। सूर्य-शनि-गुरु संबंध न हो तो 9-12 वर्ष विलंब संभव है। गुरु से 5वें चंद्र/कर्क में गोद लेने का योग, मंगल+चंद्र से IVF, गुरु+मंगल से सी-सेक्शन व सूर्य+राहु से जुड़वां संतान योग बनता है।",
            remedy_bn="গর্ভাবস্থার প্রথম ৩ মাসে গোচর বৃহস্পতির অবস্থান ও সূর্য-চন্দ্র-বৃহস্পতির শান্তি এবং নিয়মিত স্ত্রীরোগ বিশেষজ্ঞের পরামর্শ মেনে চলুন।",
            remedy_en="Combine regular medical prenatal monitoring with Jupiter/Sun vitality support whenever Sun+Rahu/Ketu or Jupiter Paap-Kartari appears.",
            remedy_hi="नियमित चिकित्सीय देखरेख के साथ बृहस्पति और सूर्य की शांति हेतु उपाय करें।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="BNN সম্পত্তি, নিজস্ব গৃহ, রেন্টাল ইনকাম, লোন ও দলিল সুরক্ষা",
            trigger_keywords=["property", "real estate", "সম্পত্তি", "বাড়ি", "জমি", "flat", "rental", "ভাড়া", "emi", "home loan", "संपत्ति", "मकान", "किराया"],
            category="bnn_nadi",
            response_bn="BNN সম্পত্তি জ্যোতিষ মতে মঙ্গল (জমি/প্লট), শুক্র (রেডি ফ্ল্যাট/বাংলো), শনি (পুরনো বাড়ি/নির্মাণ/কৃষিজমি), বুধ (দোকান/একাধিক সম্পত্তি), রাহু (কর্নার/বিদেশি জমি) ও কেতু (সঙ্কীর্ণ গলি/বিবাদ) মূল কারক। জীবকারক বৃহস্পতির সাথে মঙ্গল/শুক্র যুক্ত হলে নিজস্ব গৃহ নিশ্চিত। মঙ্গল+শুক্র+রাহু বিলাসবহুল বাড়ি, মঙ্গল+বুধ+শুক্র আজীবন রেন্টাল ইনকাম এবং শনি+মঙ্গল+বৃহস্পতি শুভ ঋণ/EMI-তে বাড়ি দেয়। রাশি দিক: ১/৫/৯=পূর্ব, ২/৬/১০=দক্ষিণ, ৩/৭/১১=পশ্চিম, ৪/৮/১২=উত্তর। দুর্বল মঙ্গলে স্ত্রী/সন্তানের নামে নিবন্ধন শুভ।",
            response_en="BNN Property Canon: Jupiter connected to Mars (land) or Venus (flat/home) assures own house; transit Jupiter over Mars/Venus times first purchase while transit Saturn over Mars starts construction. Mars+Venus+Rahu = luxury bungalow; Mars+Mercury+Venus = steady rental income; Saturn+Mars+Jupiter = safe EMI/home loan; Mars+Mercury = commercial/multiple properties; Mars+Saturn/Moon = village/agri land. Directions by Mars/trine sign: 1,5,9=East; 2,6,10=South; 3,7,11=West; 4,8,12=North.",
            response_hi="BNN संपत्ति सूत्र: गुरु का मंगल (भूमि) या शुक्र (फ्लैट/मकान) से संबंध अपना घर पक्का करता है। मंगल+शुक्र+राहु=आलीशान बंगला, मंगल+बुध+शुक्र=नियमित रेंटल आय, शनि+मंगल+गुरु=शुभ होम लोन, मंगल+केतु/राहु पीड़ित होने पर कानूनी दस्तावेजों की जांच जरूरी। कमजोर मंगल में जीवनसाथी/संतान के नाम संपत्ति शुभ होती है।",
            remedy_bn="মঙ্গল-রাহু বা মঙ্গল-কেতুর সংযোগ থাকলে জমি/ফ্ল্যাট কেনার আগে টাইটেল ডিড, সরকারি কাগজ ও পারিবারিক সম্মতি যাচাই করুন।",
            remedy_en="Verify title deeds & sibling clarity thoroughly before closing deals when Mars connects closely with Ketu or Rahu.",
            remedy_hi="मंगल-राहु या मंगल-केतु योग में रजिस्ट्री से पहले सभी टाइटल दस्तावेज भली-भांति जांचें।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="BNN মেডিকেল জ্যোতিষ (নবগ্রহ ও ১২ রাশি) এবং বক্রী গ্রহের পূর্বকর্ম",
            trigger_keywords=["medical astrology", "মেডিকেল জ্যোতিষ", "vakri", "বক্রী গ্রহ", "retrograde karma", "রোগ নির্ণয়", "वक्री ग्रह", "मेडिकल ज्योतिष"],
            category="bnn_nadi",
            response_bn="BNN মেডিকেল জ্যোতিষ অনুসারে সূর্য (৬/৭/৮ — হজম, চোখ, বিপি, অ্যাসিডিটি), চন্দ্র (৬/৮/৯/১২ — বুক, ফুসফুস, কফ, ঘুম), মঙ্গল (৪/৬/৮ — রক্ত, ফোঁড়া, চোট, কিডনি স্টোন, PCOD), বুধ (৬/৮/১২ — স্নায়ু, চুল পড়া, দাঁত, আলসার), বৃহস্পতি (১/৬/৮ — শ্বাস, লিভার, পিঠ/ঘাড়), শুক্র (৬/৮ — কিডনি, গলব্লাডার স্টোন, প্রজনন), শনি (একা ব্যথা, ৬/৮-এ অন্য গ্রহের সাথে যুক্ত হলে সেই রোগ দীর্ঘায়িত করে), রাহু (অ্যালার্জি/অবসাদ) ও কেতু (ব্লকেজ/স্নায়ু/হার্নিয়া) নির্দেশ করে। বক্রী মঙ্গল (ছোট ভাই/জমি), বক্রী শনি (বড় ভাই/বিলম্বিত কর্মফল), বক্রী বৃহস্পতি (গুরু/পিতা/পুত্র), বক্রী শুক্র (প্রাক্তন/স্ত্রী) ও বক্রী বুধ (পড়াশোনার থেকে আলাদা পেশা) এর অসমাপ্ত কর্ম জাগ্রত করে।",
            response_en="BNN Medical Astrology maps ailments across houses & Malefics: Sun(6,7,8: digestion/BP/eyes/acidity), Moon(6,8,9,12: lungs/phlegm/sleep), Mars(4,6,8: blood/BP/boils/stones/PCOD), Mercury(6,8,12: nerves/hair/ulcers), Jupiter(1,6,8: liver/asthma/back), Venus(6,8: kidney/GB stone/reproductive), Saturn(pain alone; prolongs conjunct planet's illness in 6/8), Rahu(allergies/anxiety), Ketu(blockages/nerves/hernia), plus 12 Rashi body zones. Retrograde planets (Vakri) trigger pending past karma: Mars(brother/land), Saturn(elder brother/delayed work reward), Jupiter(guru/father), Venus(past love/spouse), Mercury(education vs profession shift).",
            response_hi="BNN मेडिकल ज्योतिष: सूर्य (6,7,8: पाचन/बीपी/नेत्र), चंद्र (6,8,9,12: फेफड़े/कफ/नींद), मंगल (4,6,8: रक्त/चोट/स्टोन/PCOD), बुध (6,8,12: नसें/बाल/अल्सर), गुरु (1,6,8: लिवर/श्वास), शुक्र (6,8: किडनी/स्टोन), शनि (अकेले दर्द, 6/8 में साथ बैठे ग्रह के रोग को लंबा करता है), राहु (एलर्जी/नींद) व केतु (ब्लॉकेज/नसें)। वक्री ग्रह लंबित पूर्वकर्म सक्रिय करते हैं।",
            remedy_bn="মেডিকেল যোগ কেবল প্রতিরোধমূলক সতর্কতা; উপসর্গ দেখা দিলে সর্বদা যোগ্য চিকিৎসকের পরামর্শের পাশাপাশি সংশ্লিষ্ট গ্রহের উপায় পালন করুন।",
            remedy_en="Treat BNN medical flags as preventive awareness alongside qualified medical diagnosis and balanced planetary discipline.",
            remedy_hi="मेडिकल ज्योतिष को निवारक जागरूकता मानें और लक्षण होने पर योग्य चिकित्सक की सलाह अवश्य लें।",
            priority=10,
            is_active=True,
        ),
        # --- NEW CANON COVERAGE (FACE MOLES, 1952 LAL KITAB, VASTU 32-PADA, COMPOUND/MOBILE PAIRS, SIDDH SUTRAS, JAIMINI) ---
        AICustomRule(
            rule_title="মুখমণ্ডলের তিল বিচার, ৩ মণ্ডল ও ১২ প্রাসাদ (Face Reading Moles & Palaces)",
            trigger_keywords=["তিল", "mole", "moles", "till", "तिल", "facial mole", "glabella", "cheek mole", "12 palaces", "three zones"],
            category="face_reading",
            response_bn="সামুদ্রিক শাস্ত্র ও তিল-শাস্ত্র (৪৩টি অবস্থান, পুরুষ-ডান / নারী-বাম শুভ নিয়ম) অনুযায়ী ভ্রু-মধ্যস্থ তিল ৩৬-এর পরে যশ ও আধ্যাত্মিক প্রজ্ঞা আনে, ডান গালে তিল পুরুষের দাম্পত্য-অর্থশক্তি বাড়ায়, নাকের ডগার তিল হঠাৎ অর্থব্যয় বা ভ্রমণপ্রিয়তা ও চিবুকের তিল ভ্রমণ ও সম্পত্তি নির্দেশ করে। ১২ প্রাসাদের মধ্যে কপাল কর্ম, ভ্রু-মধ্য ভাগ্য, নাক ধন, চোখের কোণ দাম্পত্য ও চিবুক বার্ধক্য প্রকাশ করে। তিলের আকার বা রঙ বদলালে ABCDE মেডিকেল সতর্কতা মেনে চর্মরোগ বিশেষজ্ঞ দেখানো উচিত।",
            response_en="Samudrika Face Canon covers 43 mole locations calibrated by Left/Right gender rules, Three Zones (mental/emotional/material), and 12 Facial Palaces (Life at Glabella, Wealth at Nose, Career at Forehead, Marriage at Eye Corners, Old Age at Chin). Check changing/irregular moles with clinical ABCDE screening.",
            response_hi="सामुद्रिक एवं तिल-शास्त्र (43 स्थान, पुरुष-दायाँ / महिला-बायाँ नियम) में भृकुटि के बीच तिल अध्यात्म व यश, गाल पर समृद्धि, नाक पर अचानक खर्च/यात्रा व ठोड़ी पर संपत्ति दर्शाता है। असामान्य या बदलते तिल पर ABCDE मेडिकल सावधानी रखें।",
            remedy_bn="চেহারার প্রাসাদ অনুযায়ী ত্বকের পরিচ্ছন্নতা, প্রাণায়াম ও সংশ্লিষ্ট গ্রহের (রবি-কপাল, শুক্র-গাল, বুধ-নাক) মন্ত্র জপ শুভ ফল বাড়ায়।",
            remedy_en="Align facial zone vitality through pranayama and corresponding Graha remedies (Sun for forehead, Venus for cheeks, Mercury for nose).",
            remedy_hi="चेहरे के 12 महलों के संतुलन हेतु प्राणायाम व संबंधित ग्रह (सूर्य, शुक्र, बुध) के उपाय करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="১৯৫২ লাল কিতাব: কর্মঋণ (৯ ঋণ), অন্ধ টেভা ও মসনুঈ গ্রহ (1952 Debts, Blind Teva & Masnui)",
            trigger_keywords=["পিতৃঋণ", "মাতৃঋণ", "স্ত্রীঋণ", "মসনুঈ", "অন্ধ টেভা", "masnui", "pitri rin", "matri rin", "stri rin", "blind chart", "andha teva", "pakka ghar", "তেভা"],
            category="lal_kitab",
            response_bn="১৯৫২ লাল কিতাব অনুসারে প্রতিটি ঘরের স্থায়ী অধিপতি পাকা ঘর (Sun H1, Moon H4, Mars H3/8, Mercury H7/6, Jupiter H2/5/9/11/12, Venus H7, Saturn H8/10, Rahu H12, Ketu H6) অনুযায়ী ফল নির্ধারিত হয়। ৯টি কর্মঋণ (পিতৃঋণ, স্ব-ঋণ, মাতৃঋণ, স্ত্রীঋণ, আত্মীয় ঋণ, বোন-কন্যা ঋণ, নির্দয় ঋণ, অজন্মা ঋণ ও দৈব ঋণ) কেবল জন্মছক থেকে বিচার্য এবং রক্তের সম্পর্কের সবার সমান অংশগ্রহণে ৪০–৪৩ দিনে একটি করে প্রতিকার করতে হয়। দুটি গ্রহ একসাথে বসলে মসনুঈ (কৃত্রিম) গ্রহ গঠিত হয় এবং শত্রু-যোগ বা পাপগ্রহে অন্ধ/নাবালক টেভা দেখা দেয়।",
            response_en="1952 Lal Kitab judges planets strictly by Houses 1–12 Pakka Ghar, Karmic Debts (9 Rins such as Pitri, Matri, Stri, Swa, Nirdayi, Daivik—shared equally by blood relatives for 40–43 days, one remedy at a time), Blind/Nabalig/Dharmi charts, Awakener planets, 35-Year Cycle, and Masnui (Artificial) planetary pairs.",
            response_hi="1952 लाल किताब में पक्के घर (1–12 भाव), 9 कर्म ऋण (पितृ, मातृ, स्त्री, स्व, निर्दयी, दैवीय — जिनमें सभी रक्त संबंधियों की बराबर हिस्सेदारी व एक बार में एक 40-43 दिन का उपाय अनिवार्य), अंधा टेवा, जगाने वाले ग्रह, 35-वर्षीय चक्र और मसनूई (कृत्रिम) ग्रह योग देखे जाते हैं।",
            remedy_bn="কোনো ঋণ থাকলে একসঙ্গে একাধিক প্রতিকার করবেন না; একটি ৪৩ দিনের উপায় শেষ করে কয়েক দিন বিরতি দিয়ে পরবর্তী উপায় শুরু করুন।",
            remedy_en="Never mix multiple Rin remedies at once; complete one 40–43 day family-shared remedy, rest briefly, then begin the next.",
            remedy_hi="एक साथ कई ऋण उपाय न करें; परिवार के सहयोग से 40-43 दिन का एक उपाय पूरा कर विराम के बाद अगला करें।",
            priority=10,
            is_active=True,
        ),
        AICustomRule(
            rule_title="মহা-বাস্তু ১৬ জোন, ৩২ পদ প্রবেশদ্বার ও মেডিকেল বাস্তু (Vastu 16 Zones, 32 Padas & Organs)",
            trigger_keywords=["৩২ পদ", "32 pada", "pada", "পাদ", "১৬ জোন", "16 zone", "medical vastu", "মেডিকেল বাস্তু", "মহা বাস্তু", "sepTic", "pantry", "wnw", "ssw", "ese", "n3", "n4", "e3", "e4"],
            category="vastu",
            response_bn="মহা-বাস্তু ১৬ জোন ও ৩২ পদ বিজ্ঞান অনুসারে উত্তর N3-N4, পূর্ব E3-E4, দক্ষিণ S3-S4 এবং পশ্চিম W4-W5 শুভ প্রবেশদ্বার (উদাহরণ: N3 মুখ্যাম্, N4 ভল্লাট, E3 জয়ন্ত, E4 মহেন্দ্র)। গুরুত্বপূর্ণ ভারসাম্য: NE-তে টয়লেট বা আগুন নয়; SE-তে নীল/কালো রঙ থাকলে ক্যাশ-ফ্লো আটকে যায়; WNW-এ টয়লেট মানসিক বিষণ্ণতা আনে; SSW হলো ডিস্পোজাল (টয়লেটের উপযুক্ত) জোন; SW-তে লাল/আগুন থাকলে সম্পর্ক ও স্থায়িত্ব নষ্ট হয়।",
            response_en="16-Zone MahaVastu & 32-Pada Compass Science maps auspicious entrances (N3-N4 Mukhya/Bhallat, E3-E4 Jayant/Mahendra, S3-S4 Vitatha/Grihakshat, W4-W5 Pushpadant/Varuna) alongside Zone × Organ medical correlations (WNW/Depression, ENE/Immunity, SE/Blood-Cashflow, SSW/Disposal, SW/Ancestors & Joints).",
            response_hi="16-ज़ोन महावास्तु एवं 32-पद विज्ञान के अनुसार N3-N4, E3-E4, S3-S4 व W4-W5 शुभ प्रवेशद्वार हैं। दिशा-रोग मानचित्र: NE में शौचालय/अग्नि वर्जित, SE में नीला-काला रंग कैश-फ्लो रोकता है, WNW में शौचालय अवसाद लाता है और SSW टॉयलेट के लिए उपयुक्त है।",
            remedy_bn="কোনো জোনে টয়লেট বা অ্যান্টি-কালার দোষ থাকলে ভাঙাভাঙি ছাড়াই ধাতব পাত (কপার/ব্রাস/অ্যালুমিনিয়াম স্ট্রিপ) ও রঙ সংশোধনের মাধ্যমে জোন লক করা যায়।",
            remedy_en="Correct Vastu zone defects non-destructively using metal floor strips (copper, brass, aluminum, stainless steel) and elemental color therapy.",
            remedy_hi="तोड़फोड़ के बिना तांबा, पीतल या एल्युमिनियम की पट्टी व रंग संतुलन से वास्तु दोष दूर करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="রাজকীয় যৌগিক সংখ্যা (১০–১০০) ও মোবাইল ৮১ পেয়ার তত্ত্ব (Compounds 10–100 & 81 Mobile Pairs)",
            trigger_keywords=["compound number", "যৌগিক সংখ্যা", "10 to 100", "mobile pair", "মোবাইল পেয়ার", "81 pairs", "sepharial", "l-shape", "vedic grid", "45 year"],
            category="numerology",
            response_bn="চ্যালডিয়ান ও মোবাইল সংখ্যাতত্ত্ব অনুসারে ১০–১০০ যৌগিক সংখ্যার প্রতিটির নিজস্ব ফল আছে (যেমন: ১০=Wheel of Fortune, ১৯=Prince of Heaven, ২৩=Royal Star of Lion, ২৪=Love/Harmony, ৩৭=Royal Friendships, ৪১/৪৫/৪৬/৫৫=উচ্চ সাফল্য ও রাজযোগ; কিন্তু ২৬, ২৯, ৩৫, ৪৪, ৪৮, ৫৮ বিশেষ সতর্কতা দাবি করে)। ১০ সংখ্যার মোবাইলে ৮টি ২-অঙ্কের পেয়ারের মধ্যে শেষের ৪টি পেয়ার ৬০% প্রভাব ফেলে এবং সেফারিয়াল ৩×৩ বৈদিক গ্রিডের (৩-১-৯ / ৬-৭-৫ / ২-৮-৪) ১৬টি L-শেপ ও ৪৫-বর্ষীয় সংখ্যাতত্ত্ব দশা জীবন-ঘটনার সময় নির্দেশ করে।",
            response_en="Chaldean Name & Mobile Numerology evaluates compound totals 10–100 (auspicious Royal compounds 19, 23, 24, 32, 37, 41, 45, 46, 55; cautious 18, 26, 29, 35, 44, 48), 8 two-digit pairs in 10-digit numbers (last pairs carry 60% weight), Sepharial 3×3 Vedic Grid (3-1-9 / 6-7-5 / 2-8-4), 16 L-shapes, and the 45-year Sequential Vedic Numerology Dasha.",
            response_hi="कैल्डियन एवं मोबाइल अंकशास्त्र में 10–100 यौगिक अंक (शुभ 19, 23, 24, 32, 37, 41, 45, 46, 55; सावधानी वाले 26, 29, 44, 48), 10 अंकों में अंतिम जोड़ों का 60% प्रभाव, वैदिक 3×3 ग्रिड व 45-वर्षीय दशा से भविष्यकथन किया जाता है।",
            remedy_bn="মোবাইল নম্বর বা নামের মোট যোগফল সর্বদা মূলাঙ্ক ও ভাগ্যাঙ্কের মিত্র বা সম সংখ্যায় রাখা উচিত—শত্রু সংখ্যায় নয়।",
            remedy_en="Ensure both Name Compound and Mobile Number totals align as Friend or Neutral to your Driver (Mulank) and Conductor (Bhagyank).",
            remedy_hi="नाम और मोबाइल नंबर का कुल योग सदैव मूलांक व भाग्यांक के मित्र या सम अंक में रखें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="সিদ্ধ জ্যোতিষ সূত্র #১–#৭০৪ ও অ্যাস্ট্রো-বাস্তু (Siddh Sutras #1–#704 & Gochar)",
            trigger_keywords=["সিদ্ধ সূত্র", "siddh sutra", "সূত্র #", "rule #38", "birth time sun", "12th venus", "কনজুস", "siddh jyotish"],
            category="kundli",
            response_bn="সিদ্ধ জ্যোতিষ সূত্র (#১–#৭০৪) অনুযায়ী: #৩৮ জন্ম-সময় ও সূর্যের ভাব মিলিয়ে সময় যাচাই; দ্বাদশ শুক্র থাকলে বিলাসিতায় সংযত না হয়ে সুস্থ ভোগ ও দান করলে হাসপাতাল-ব্যয় কমে; ৫ম রাহু হলে উচ্চাভিলাষ ও বিভ্রম সামলানো জরুরি; বক্রী গ্রহের ভাব পেন্ডিং কর্ম দেখায়; এবং লগ্ন কুণ্ডলীতে বৃহস্পতি ও শনির গোচর (১-৫-৯-৭-২-১২-৩-১১) বিবাহ, সন্তান, কর্ম, সম্পত্তি ও স্বাস্থ্য ট্রিগার করে।",
            response_en="Siddh Jyotish Sutras (#1–#704) codify verified house, Lagna, conjunction, retrograde pending-karma, Astro-Vastu, Name-initial (#477+), Rule #38 solar birth-time verification, medical yogas (#441, #531–536), and 6-planet Lagna Gochar overlays.",
            response_hi="सिद्ध ज्योतिष सूत्र (#1–#704) में लग्न, भाव, युति, वक्री लंबित कर्म, एस्ट्रो-वास्तु, नामाक्षर सूत्र, सूत्र #38 सूर्य-समय जांच, मेडिकल योग व 6-ग्रह गोचर ओवरले शामिल हैं।",
            remedy_bn="লগ্ন ও ভাবের অ্যাস্ট্রো-বাস্তু জোন পরিষ্কার রেখে নিয়মিত গ্রহের উপায় করলে পেন্ডিং কর্মের চাপ দ্রুত লাঘব হয়।",
            remedy_en="Cleanse the active house's Astro-Vastu zone alongside targeted planetary upay to ease pending karmic friction.",
            remedy_hi="लग्न व भाव से जुड़े एस्ट्रो-वास्तु क्षेत्र को शुद्ध रखकर संबंधित ग्रह के उपाय करें।",
            priority=9,
            is_active=True,
        ),
        AICustomRule(
            rule_title="জৈমিনি চর কারক, যোগিনী দশা ও ২৭ নক্ষত্র তারাবল (Jaimini, Yogini & 27 Nakshatra Rules)",
            trigger_keywords=["জৈমিনি", "jaimini", "আত্মকারক", "atmakaraka", "darakaraka", "যোগিনী", "yogini", "তারাবল", "tarabala", "গণ্ডান্ত", "gandanta", "পুষ্কর", "pushkara"],
            category="nakshatra",
            response_bn="জৈমিনি মতে রাশিতে সর্বোচ্চ ডিগ্রির গ্রহ হলো আত্মকারক (আত্মা/লক্ষ্য), দ্বিতীয় অমাত্যকারক (কর্ম) ও সর্বনিম্ন দারকারক (জীবনসঙ্গী); নবাংশে আত্মকারকের রাশি 'কারকাংশ' নামে পরিচিত। অরুঢ় লগ্ন বাহ্যিক সম্মান ও উপপদ লগ্ন (UL) বিবাহ-স্থায়িত্ব বিচার করে। ৩৬-বর্ষীয় যোগিনী দশা (মঙ্গলা থেকে সংকটা) এবং ২৭ নক্ষত্রের ৯-তারাবল, গণ্ডান্ত ও পুষ্কর অংশ মুহুর্ত ও ফল বিচারে অপরিহার্য।",
            response_en="Jaimini ranks planets by degree within a sign into 7 Chara Karakas (Atmakaraka AK to Darakaraka DK), Karakamsha (AK in D9), Arudha/Upapada Lagna, and Chara Dasha. Alongside the 36-year Yogini Dasha, all 27 Nakshatras use 9-fold Tarabala, Gandanta junctions, and Pushkara Bhaga/Navamsha for precision timing.",
            response_hi="जैमिनी ज्योतिष में राशि के सर्वाधिक अंश वाला ग्रह आत्मकारक (AK) और सबसे कम अंश वाला दारकारक (DK) होता है; चर दशा, कारकांश, उपपद लग्न व 36-वर्षीय योगिनी दशा के साथ 27 नक्षत्रों का ताराबल, गंडांत व पुष्कर भाग देखा जाता है।",
            remedy_bn="জন্ম নক্ষত্রে গণ্ডান্ত থাকলে শাস্ত্রীয় শান্তি ও শুভ তারাবল দিনে গুরুত্বপূর্ণ কাজ শুরু করা অত্যন্ত ফলপ্রসূ।",
            remedy_en="Check Tarabala before major launches and perform Gandanta shanti when the Moon sits near water-fire sign junctions.",
            remedy_hi="शुभ कार्य ताराबल देखकर प्रारंभ करें और गंडांत नक्षत्र संधि में शांति पूजा कराएँ।",
            priority=9,
            is_active=True,
        ),
    ]

    await AICustomRule.insert_many(defaults)


#: What may follow a keyword and make it another word: Saturday is not Saturn,
#: and the sign Virgo is not a daughter.
_NOT_THE_KEYWORD = {
    "শনি": ("বার",), "মঙ্গল": ("বার",), 
    "কন্যা": (" রাশি", " লগ্ন", "রাশি", "লগ্ন"),
}  # fmt: skip


def keyword_in(keyword: str, query: str) -> bool:
    """Whether a rule's trigger is really a word of the question.

    A plain substring test found "pr" in "problem", "ese" in "these" and
    "king" in "making", and each hit put an unrelated rule in front of the
    model marked as mandatory.
    """
    kw = (keyword or "").strip().lower()
    if not kw:
        return False
    if kw.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?:s|'s|er|e|r)?(?![a-z0-9])", query) is not None
    # Bengali and Hindi add endings, so only the start has to be a word's start.
    tail = "|".join(re.escape(x) for x in _NOT_THE_KEYWORD.get(kw, ()))
    guard = f"(?!{tail})" if tail else ""
    return re.search(rf"(?<![\u0900-\u09FF]){re.escape(kw)}{guard}", query) is not None


async def match_custom_rules(query: str) -> list[AICustomRule]:
    """Finds active custom rules where trigger keywords appear in the user query."""
    from app.db.mongodb import is_ready

    if not is_ready():
        return []

    query_lower = query.lower()
    rules = await AICustomRule.find(AICustomRule.is_active == True).sort(-AICustomRule.priority).to_list()
    matched: list[AICustomRule] = []

    for rule in rules:
        for kw in rule.trigger_keywords:
            if keyword_in(kw, query_lower):
                matched.append(rule)
                break

    return matched


#: How many candidates the text index is asked for before re-ranking.
#: Wide enough that the right passage is almost certainly inside it, small
#: enough that it is a bounded query rather than the whole collection.
_CANDIDATE_LIMIT = 400

#: Below this many candidates the text index is assumed to have missed — it
#: stems for English and merely tokenises Bengali and Hindi — and a token scan
#: is run as well so a native-script question is not left with nothing.
_THIN_CANDIDATES = 3

#: A hard ceiling on the fallback scan, so the bad old behaviour (fetch
#: everything, every time) cannot come back through the back door.
_FALLBACK_LIMIT = 1500


async def _text_candidates(
    query: str, category: str | None, limit: int
) -> list[AIKnowledgeDoc]:
    """Candidates from the MongoDB text index.

    The index on (title, content) has existed since this model was written and
    was never queried — the old search fetched the entire collection and scored
    it in Python. Asking the index instead is what turns this from a full scan
    into a bounded lookup.
    """
    criteria: dict[str, Any] = {"$text": {"$search": query}, "is_active": True}
    if category:
        criteria["category"] = category
    try:
        return await AIKnowledgeDoc.find(criteria).limit(limit).to_list()
    except Exception as exc:  # noqa: BLE001 - a missing index must not break chat
        logger.warning("Text search unavailable, falling back to scan: {}", exc)
        return []


async def _token_candidates(
    terms: list[str], category: str | None, limit: int
) -> list[AIKnowledgeDoc]:
    """Candidates by matching any query word, for scripts the index does not stem.

    Still a database query rather than a scan into Python: the regex is anchored
    on word boundaries so "ram" cannot match inside "program", which is the bug
    the old substring scoring had.
    """
    if not terms:
        return []
    patterns = [
        {"content": {"$regex": rf"(?<![\w\u0980-\u09FF\u0900-\u097F]){re.escape(t)}", "$options": "i"}}
        for t in terms[:12]
    ]
    criteria: dict[str, Any] = {"is_active": True, "$or": patterns}
    if category:
        criteria["category"] = category
    try:
        return await AIKnowledgeDoc.find(criteria).limit(limit).to_list()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Token candidate query failed: {}", exc)
        return []


_CATEGORY_ALIASES: dict[str, str] = {
    "bnn": "bnn_nadi",
    "nadi": "bnn_nadi",
    "naadi": "bnn_nadi",
    "bhrigu": "bnn_nadi",
    "medical": "bnn_nadi",
    "medical_astrology": "bnn_nadi",
    "kp": "kundli",
    "kp_astrology": "kundli",
    "dasha": "kundli",
    "siddh_sutras": "kundli",
    "jaimini": "kundli",
    "tajika": "kundli",
    "muntha": "kundli",
    "foreign_travel": "palmistry",
    "remedy": "lal_kitab",
    "remedies": "lal_kitab",
    "varshphal": "lal_kitab",
    "palm": "palmistry",
    "face": "face_reading",
    "samudrika": "face_reading",
    "loshu": "numerology",
    "mobile": "numerology",
    "name": "numerology",
    "vastu_shastra": "vastu",
    "mahavastu": "vastu",
    "milan": "matchmaking",
    "ashtakoot": "matchmaking",
    "muhurat": "panchang",
    "muhurta": "panchang",
    "choghadiya": "panchang",
    "hora": "panchang",
    "ekadashi": "festival",
    "vrat": "festival",
    "festivals": "festival",
    "transit": "gochar",
    "sade_sati": "gochar",
}


_CORPUS_TTL_SECONDS = 1800.0


@dataclass(frozen=True, slots=True)
class _CorpusDoc:
    """Lightweight immutable snapshot of an active AIKnowledgeDoc (~11 MB for 4.5k docs)."""

    id: str
    title: str
    category: str
    content: str
    tags: tuple[str, ...]
    source_file: str
    content_hash: str = ""


@dataclass(slots=True)
class _CorpusSnapshot:
    """Zero-network in-process knowledge base + inverted token index."""

    docs: tuple[_CorpusDoc, ...]
    postings: dict[str, tuple[int, ...]]
    vocab_sorted: list[str]
    by_cat: dict[str, set[int]]
    built_at: float


_CORPUS_SNAPSHOT: _CorpusSnapshot | None = None
_CORPUS_LOCK: asyncio.Lock | None = None


def invalidate_corpus_cache() -> None:
    """Clear in-process corpus snapshot, BM25 token cache, and L1 RAG query cache."""
    global _CORPUS_SNAPSHOT, _vocabulary_cache
    _CORPUS_SNAPSHOT = None
    _vocabulary_cache = None
    retrieval.clear_index_cache()
    invalidate_l1("ai_kb_v6:")


def _build_corpus_snapshot(docs: Sequence[_CorpusDoc]) -> _CorpusSnapshot:
    postings_lists: dict[str, list[int]] = {}
    by_cat: dict[str, set[int]] = {}
    for idx, doc in enumerate(docs):
        cat_norm = (doc.category or "").strip().lower()
        if cat_norm:
            by_cat.setdefault(cat_norm, set()).add(idx)
        seen_tokens: set[str] = set()
        seen_tokens.update(retrieval.tokenize(doc.title))
        seen_tokens.update(retrieval.tokenize(" ".join(doc.tags)))
        seen_tokens.update(retrieval.tokenize(doc.content))
        for tok in seen_tokens:
            postings_lists.setdefault(tok, []).append(idx)
    postings = {tok: tuple(idxs) for tok, idxs in postings_lists.items()}
    vocab_sorted = sorted(postings)
    return _CorpusSnapshot(
        docs=tuple(docs),
        postings=postings,
        vocab_sorted=vocab_sorted,
        by_cat=by_cat,
        built_at=time.monotonic(),
    )


async def _get_corpus_snapshot() -> _CorpusSnapshot | None:
    """Load and cache all active AIKnowledgeDoc records once per 30 minutes."""
    global _CORPUS_SNAPSHOT, _CORPUS_LOCK
    now = time.monotonic()
    snap = _CORPUS_SNAPSHOT
    if snap is not None and (now - snap.built_at) < _CORPUS_TTL_SECONDS:
        return snap

    if _CORPUS_LOCK is None:
        _CORPUS_LOCK = asyncio.Lock()

    async with _CORPUS_LOCK:
        now = time.monotonic()
        snap = _CORPUS_SNAPSHOT
        if snap is not None and (now - snap.built_at) < _CORPUS_TTL_SECONDS:
            return snap
        try:
            coll = AIKnowledgeDoc.get_pymongo_collection()
            cursor = coll.find(
                {"is_active": True},
                {"_id": 1, "title": 1, "category": 1, "content": 1, "tags": 1, "source_file": 1},
            )
            raw_list = await cursor.to_list(length=10000)
        except Exception as exc:
            logger.debug("In-process corpus snapshot skipped (fallback to DB query): {}", exc)
            return None

        if not raw_list:
            return None

        corpus_docs = [
            _CorpusDoc(
                id=str(row.get("_id", "")),
                title=str(row.get("title", "") or ""),
                category=str(row.get("category", "") or ""),
                content=str(row.get("content", "") or ""),
                tags=tuple(str(t) for t in (row.get("tags") or ()) if t),
                source_file=str(row.get("source_file", "") or ""),
                content_hash=retrieval.doc_content_hash(str(row.get("content", "") or "")),
            )
            for row in raw_list
            if row.get("content")
        ]
        if not corpus_docs:
            return None

        _CORPUS_SNAPSHOT = _build_corpus_snapshot(corpus_docs)
        logger.debug("Built in-process RAG corpus snapshot: {} active docs", len(corpus_docs))
        return _CORPUS_SNAPSHOT


def _snapshot_candidates(
    snap: _CorpusSnapshot,
    terms: list[str],
    norm_cat: str | None,
    *,
    max_lex: int = 240,
    max_sem: int = 60,
) -> list[_CorpusDoc]:
    """Sub-5ms candidate gatherer combining exact/prefix inverted postings + semantic top hits."""
    allowed_set = snap.by_cat.get(norm_cat) if norm_cat else None
    lex_counts: Counter[int] = Counter()
    vocab = snap.vocab_sorted
    postings = snap.postings

    for idx_t, term in enumerate(terms):
        # Prioritize rare, discriminating terms + original query tokens (first 6) so
        # generic words ("spouse", "house") never crowd out exact canonical subjects.
        recency = 1.5 if idx_t < 6 else 1.0
        if len(term) < retrieval.MIN_PREFIX:
            doc_list = postings.get(term, ())
            df = len(doc_list)
            if df:
                weight = recency * max(1.0, min(8.0, 120.0 / (df + 15.0)))
                for doc_idx in doc_list:
                    if allowed_set is None or doc_idx in allowed_set:
                        lex_counts[doc_idx] += weight
        else:
            lo = bisect_left(vocab, term)
            hi = bisect_left(vocab, term + "\uffff")
            matched_slices = [postings[vocab[vi]] for vi in range(lo, min(hi, lo + 28))]
            df = sum(len(s) for s in matched_slices)
            if df:
                weight = recency * max(1.0, min(8.0, 120.0 / (df + 15.0)))
                for doc_list in matched_slices:
                    for doc_idx in doc_list:
                        if allowed_set is None or doc_idx in allowed_set:
                            lex_counts[doc_idx] += weight

    # If a strict category returned too few lexical hits, widen cleanly across full corpus.
    if allowed_set is not None and len(lex_counts) < 3:
        lex_counts.clear()
        allowed_set = None
        for idx_t, term in enumerate(terms):
            weight = 2 if idx_t < 6 else 1
            if len(term) < retrieval.MIN_PREFIX:
                for doc_idx in postings.get(term, ()):
                    lex_counts[doc_idx] += weight
            else:
                lo = bisect_left(vocab, term)
                hi = bisect_left(vocab, term + "\uffff")
                for vi in range(lo, min(hi, lo + 28)):
                    for doc_idx in postings[vocab[vi]]:
                        lex_counts[doc_idx] += weight

    cand_indices: list[int] = [doc_idx for doc_idx, _ in lex_counts.most_common(max_lex)]
    seen = set(cand_indices)

    # Pull top semantic candidates across full/filtered snapshot so pure paraphrases never miss
    sem_scores = retrieval._semantic_scores(terms, snap.docs)
    if sem_scores:
        added_sem = 0
        for doc_idx, sim in sorted(sem_scores.items(), key=lambda kv: kv[1], reverse=True):
            if sim < 0.20:
                break
            if allowed_set is not None and doc_idx not in allowed_set:
                continue
            if doc_idx not in seen:
                seen.add(doc_idx)
                cand_indices.append(doc_idx)
                added_sem += 1
                if added_sem >= max_sem:
                    break

    return [snap.docs[i] for i in cand_indices]


_RASHI_WORDS = (
    "aries", "taurus", "gemini", "cancer", "leo", "virgo",
    "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
    "mesha", "vrishabha", "mithuna", "karka", "simha", "kanya",
    "tula", "vrishchika", "dhanu", "makara", "kumbha", "meena",
)
_NAKSHATRA_WORDS = (
    "ashwini", "bharani", "krittika", "rohini", "mrigashira", "ardra",
    "punarvasu", "pushya", "ashlesha", "magha", "purva phalguni", "uttara phalguni",
    "hasta", "chitra", "swati", "vishakha", "anuradha", "jyeshtha",
    "mula", "purva ashadha", "uttara ashadha", "shravana", "dhanishta",
    "shatabhisha", "purva bhadrapada", "uttara bhadrapada", "revati",
)
_PLANET_WORDS = (
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu",
)


def extract_chart_rag_tags(
    *,
    chart_text: str = "",
    lal_kitab_text: str = "",
    natal_data: dict[str, Any] | None = None,
    lk_data: dict[str, Any] | None = None,
) -> tuple[str, ...]:
    """Extract high-signal astrological metadata tags from a native's chart or Lal Kitab report.

    Used by hybrid_rank to gently boost classical/BNN/Nakshatra/Lal Kitab passages matching
    the user's active Lagna, Janma Nakshatra, Dasha lord, retrograde planets, and Doshas.
    """
    tags: list[str] = []
    seen: set[str] = set()

    def _add(tag: str) -> None:
        clean = retrieval.normalise(tag).strip()
        if clean and len(clean) >= 3 and clean not in seen:
            seen.add(clean)
            tags.append(clean)

    # 1. Structured Kundli dict if present
    if isinstance(natal_data, dict):
        asc = str(natal_data.get("ascendant_sign") or natal_data.get("lagna") or "")
        if asc:
            _add(asc)
        moon_sign = str(natal_data.get("moon_sign") or natal_data.get("rashi") or "")
        if moon_sign:
            _add(moon_sign)
        nak = str(natal_data.get("nakshatra") or natal_data.get("janma_nakshatra") or "")
        if nak:
            _add(nak)
        md = str(natal_data.get("current_mahadasha") or natal_data.get("mahadasha") or "")
        if md:
            _add(md)
        planets = natal_data.get("planets") or natal_data.get("d1_planets") or []
        if isinstance(planets, list):
            for p in planets:
                if isinstance(p, dict) and (p.get("is_retrograde") or p.get("retrograde")):
                    _add("retrograde")
                    break

    # 2. Structured Lal Kitab dict if present
    if isinstance(lk_data, dict):
        debts = lk_data.get("debts") or lk_data.get("karmic_debts") or []
        if any(isinstance(d, dict) and d.get("present") for d in debts):
            _add("debt")
            _add("rin")
        kind = str(lk_data.get("chart_kind") or "")
        if "blind" in kind.lower() or "andha" in kind.lower():
            _add("andha")

    # 3. Text extraction over compact chart digest / Lal Kitab context
    combined = f"{chart_text}\n{lal_kitab_text}".lower()
    if combined.strip():
        if re.search(
            r"(?:\b(?:retro|retrograde|vakri)\b|(?:^|[\s,(])(?:\[r\]|\(r\))(?=$|[\s,.)]))",
            combined,
        ):
            _add("retrograde")
        if "sade sati" in combined or "saade saati" in combined or "সাড়ে সাতি" in combined:
            _add("sade sati")
        if "dhaiya" in combined or "ashtama shani" in combined:
            _add("dhaiya")
        if "manglik" in combined or "kuja dosha" in combined:
            _add("manglik")
        if "kaal sarp" in combined or "kal sarp" in combined:
            _add("kaal sarp")
        for rashi in _RASHI_WORDS:
            if re.search(rf"\b{re.escape(rashi)}\b", combined):
                _add(rashi)
        for nak in _NAKSHATRA_WORDS:
            if nak in combined:
                _add(nak)
        # Extract Mahadasha / Antardasha lord specifically so we don't tag all 9 planets
        for m in re.finditer(
            r"(?:mahadasha|antardasha|dasha|active planetary period)[^.\n]{0,40}?\b("
            + "|".join(_PLANET_WORDS)
            + r")\b",
            combined,
        ):
            _add(m.group(1))
        if lal_kitab_text.strip():
            if "rin" in combined or "debt" in combined:
                _add("rin")
            if "pakka ghar" in combined:
                _add("pakka ghar")

    return tuple(tags[:12])


async def search_knowledge(
    query: str,
    category: str | None = None,
    top_k: int = 5,
    chart_tags: Sequence[str] = (),
) -> list[dict[str, Any]]:
    """Find the passages that can answer this question via Hybrid RAG (BM25 + Int8 LSA + RRF).

    Uses an in-process zero-network corpus snapshot + inverted index (~3–10ms per query)
    backed by L1 + Upstash Redis query caching (`ai_kb_v4:*`), falling back to bounded MongoDB
    text/token lookups only when the in-process snapshot is unavailable (e.g. cold mock tests).
    """
    from app.db.mongodb import is_ready

    if not is_ready():
        return []

    terms = retrieval.expand(retrieval.tokenize(query), bidirectional=True)
    if not terms:
        return []

    norm_cat = _CATEGORY_ALIASES.get(category.strip().lower(), category.strip().lower()) if category else None
    norm_q = re.sub(r"\s+", " ", retrieval.normalise(query)).strip()
    tags_sig = ",".join(sorted({retrieval.normalise(str(t)) for t in chart_tags if t})[:10])
    cache_digest = hashlib.sha1(
        f"{norm_q}|{norm_cat or '*'}|{top_k}|{tags_sig}".encode()
    ).hexdigest()[:20]
    cache_key = f"ai_kb_v6:{cache_digest}"

    async def _compute() -> list[dict[str, Any]]:
        snap = await _get_corpus_snapshot()
        candidates: Sequence[Any]
        if snap is not None:
            candidates = _snapshot_candidates(snap, terms, norm_cat)
        else:
            db_cands = await _text_candidates(" ".join(terms), norm_cat, _CANDIDATE_LIMIT)
            if len(db_cands) < _THIN_CANDIDATES:
                seen = {str(d.id) for d in db_cands}
                for doc in await _token_candidates(terms, norm_cat, _FALLBACK_LIMIT):
                    if str(doc.id) not in seen:
                        db_cands.append(doc)
                        seen.add(str(doc.id))
            if norm_cat and len(db_cands) < 2:
                seen = {str(d.id) for d in db_cands}
                for doc in await _text_candidates(" ".join(terms), None, _CANDIDATE_LIMIT):
                    if str(doc.id) not in seen:
                        db_cands.append(doc)
                        seen.add(str(doc.id))
                if len(db_cands) < _THIN_CANDIDATES:
                    for doc in await _token_candidates(terms, None, _FALLBACK_LIMIT):
                        if str(doc.id) not in seen:
                            db_cands.append(doc)
                            seen.add(str(doc.id))
            candidates = db_cands

        if not candidates:
            return []

        ranked = retrieval.hybrid_rank(
            query,
            candidates,
            top_k=top_k,
            chart_tags=chart_tags,
            max_per_source=2,
        )

        return [
            {
                "id": str(s.doc.id),
                "title": s.doc.title,
                "category": s.doc.category,
                "content": s.doc.content,
                "source_file": s.doc.source_file,
                "score": round(s.score, 4),
                "matched_terms": s.matched,
            }
            for s in ranked
        ]

    # Do not cache empty responses from transiently unseeded DBs in Redis for 1h.
    snap = await _get_corpus_snapshot()
    if snap is None:
        return await _compute()

    return await cached_fetch(cache_key, _compute, ttl_seconds=3600, l1_ttl_seconds=300)


#: Subject words taken from the knowledge base itself, so seeding new material
#: widens the gate without anyone editing the lexicon by hand. Titles, tags and
#: rule triggers only — never passage bodies, which would mean the full scan
#: this module just stopped doing.
_vocabulary_cache: set[str] | None = None


async def corpus_vocabulary(refresh: bool = False) -> set[str]:
    """Words the knowledge base uses in its titles, tags and rule triggers."""
    global _vocabulary_cache
    if _vocabulary_cache is not None and not refresh:
        return _vocabulary_cache

    from app.db.mongodb import is_ready

    if not is_ready():
        return set()

    words: set[str] = set()
    try:
        async for doc in AIKnowledgeDoc.find(
            AIKnowledgeDoc.is_active == True
        ).project(_TitleTags):
            words.update(retrieval.tokenize(doc.title))
            for tag in doc.tags or []:
                words.update(retrieval.tokenize(tag))
        async for rule in AICustomRule.find(AICustomRule.is_active == True):
            words.update(retrieval.tokenize(rule.rule_title))
            for kw in rule.trigger_keywords or []:
                words.update(retrieval.tokenize(kw))
    except Exception as exc:  # noqa: BLE001 - the gate falls back to its lexicon
        logger.warning("Could not build corpus vocabulary: {}", exc)
        return _vocabulary_cache or set()

    _vocabulary_cache = words
    return words


async def save_user_feedback(
    session_id: str,
    message_index: int,
    user_query: str,
    ai_response: str,
    rating: int,
    feedback_reason: str = "",
    admin_corrected_response: str = "",
) -> AIChatFeedback:
    """Saves user satisfaction feedback or expert correction on an AI response."""
    feedback = AIChatFeedback(
        session_id=session_id,
        message_index=message_index,
        user_query=user_query,
        ai_response=ai_response,
        rating=rating,
        feedback_reason=feedback_reason,
        reviewed_by_admin=False,
        admin_corrected_response=admin_corrected_response,
        added_to_knowledge=False,
    )
    await feedback.insert()
    return feedback


async def approve_feedback_and_learn(
    feedback_id: str,
    admin_corrected_response: str,
    rule_title: str | None = None,
    keywords: list[str] | None = None,
    admin_notes: str | None = None,
) -> AICustomRule:
    """Approves an astrologer-corrected feedback and converts it directly into a high-priority AICustomRule."""
    fb = await AIChatFeedback.get(PydanticObjectId(feedback_id))
    if not fb:
        raise ValueError("Feedback record not found")

    fb.reviewed_by_admin = True
    fb.admin_corrected_response = admin_corrected_response
    fb.added_to_knowledge = True
    await fb.save()

    # Extract keywords from user query if not passed
    if not keywords:
        tokens = [t.lower() for t in re.findall(r"[\w\u0980-\u09FF]+", fb.user_query or "") if len(t) >= 3]
        unique_keywords = list(dict.fromkeys(tokens))[:6]
    else:
        unique_keywords = keywords

    final_title = rule_title or f"Astrologer Learned Rule: {(fb.user_query or 'Question')[:35]}"

    rule = AICustomRule(
        rule_title=final_title,
        trigger_keywords=unique_keywords or [(fb.user_query or "vedic")[:25]],
        category="learned",
        response_bn=admin_corrected_response,
        response_en=admin_notes or "",
        remedy_bn="শাস্ত্রীয় বিধান অনুযায়ী সংগৃহীত ও অনুমোদিত সমাধান।",
        priority=15,
        is_active=True,
    )
    await rule.insert()
    return rule
