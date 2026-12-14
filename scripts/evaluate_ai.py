"""Put a set of real questions through the live assistant and score what comes back.

"The AI is not answering properly" is not something that can be fixed by
guessing. This exists so the claim can be checked: run it, read the table, and
see which questions actually fail and why.

    uv run uvicorn app.main:app --port 8000      # in another terminal
    uv run python scripts/evaluate_ai.py
    uv run python scripts/evaluate_ai.py --gap 30 --out results.json

**Mind the gap.** The free Groq tier allows 8,000 tokens a minute, account
wide, and a reading costs two to three thousand. Asking faster than one
question every ~25 seconds exhausts the allowance and every later answer falls
back to canned text — which looks exactly like a broken assistant and is not
one. The first run of this harness used a 14-second gap and reported six
failures; all six were rate limits. The default here is deliberately slower
than feels necessary.

What each verdict means:

    ok          answered by the model, with tools where appropriate
    FALLBACK    the model could not be reached; local synthesis answered
    REFUSED     the gate judged the question off-subject
    ASKS-BIRTH  answered, but asked for birth details it should have had
"""

from __future__ import annotations

import argparse
import gzip
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

DEFAULT_URL = "http://localhost:8000/api/v1/ai-astrologer/chat"

#: A stand-in native, so questions that need a chart can get one.
BIRTH = {
    "name": "Test Native",
    "gender": "male",
    "day": 14,
    "month": 7,
    "year": 1995,
    "hour": 9,
    "minute": 25,
    "place": "Kolkata",
    "lat": 22.5726,
    "lon": 88.3639,
}

#: What people actually ask, across every discipline, language and register.
#: Add to this whenever a real question is reported as badly answered — a case
#: here is a regression that cannot quietly come back.
CASES: list[tuple[str, str]] = [
    ("chart", "আমার কুন্ডলীতে কোন রাজযোগ আছে?"),
    ("chart", "আমার লগ্ন কী এবং তার ফল কী?"),
    ("dasha", "আমার বর্তমান মহাদশা ও অন্তর্দশা কেমন?"),
    ("dasha", "শনির সাড়ে সাতি কি আমার চলছে?"),
    ("timing", "আজকের দিনটা আমার কেমন যাবে?"),
    ("timing", "বিয়ের শুভ দিন কবে?"),
    ("career", "আমার job কবে হবে?"),
    ("career", "আমি কি ব্যবসা করব নাকি চাকরি?"),
    ("marriage", "আমার বিয়ে কবে হবে?"),
    ("marriage", "আমার কি মাঙ্গলিক দোষ আছে?"),
    ("money", "আমার আর্থিক অবস্থা কেমন হবে?"),
    ("health", "আমার স্বাস্থ্য নিয়ে কিছু বলুন"),
    ("remedy", "আমার জন্য কোন রত্ন শুভ?"),
    ("remedy", "শনির প্রতিকার কী?"),
    ("numerology", "আমার মূলাঙ্ক কত এবং তার ফল?"),
    ("vastu", "রান্নাঘর কোন দিকে হওয়া উচিত?"),
    ("vastu", "মূল প্রবেশদ্বার কোন দিকে ভালো?"),
    ("palm", "হস্তরেখায় বিবাহ রেখা কী বলে?"),
    ("guide", "কুন্ডলী ফিচারটা কীভাবে ব্যবহার করব?"),
    ("guide", "ওয়ালেট রিচার্জ কীভাবে করব?"),
    ("hindi", "मेरी कुंडली में कौन से राजयोग हैं?"),
    ("hindi", "मेरी शादी कब होगी?"),
    ("english", "What is my current dasha and what does it mean?"),
    ("english", "Which gemstone should I wear and why?"),
    ("romanised", "amar biye kobe hobe bolun"),
    ("romanised", "mera career kaisa rahega"),
    ("followup", "আর কিছু বলুন"),
    ("greeting", "নমস্কার"),
]

#: Phrasings that mean "I need your birth details", in the three languages.
_ASKS_BIRTH = ("জন্মতারিখ", "জন্মসময়", "জন্মস্থান", "birth date", "birth time", "जन्म")

#: The refusal, which the gate returns verbatim.
_REFUSAL_MARK = "ক্ষমা করবেন"

#: "I am handling a lot of charts" — what a non-Bengali reader gets when the
#: model is unreachable. It carries no `tools_called` marker, so without this
#: the harness scored it as a success and hid real failures behind a polite
#: sentence. Matched on a distinctive fragment of each translation.
_BUSY_MARKS = (
    "handling a lot of charts",
    "बहुत सारी कुंडलियाँ",
    "நிறைய ஜாதகங்களை",
    "చాలా జాతకాలు",
    "ധാരാളം ജാതകങ്ങൾ",
    "ಹಲವು ಜಾತಕಗಳನ್ನು",
    "ઘણી કુંડળીઓ",
    "ਕਈ ਕੁੰਡਲੀਆਂ",
    "ଅନେକ କୁଣ୍ଡଳୀ",
    "بہت سی کنڈلیاں",
)


def ask(url: str, message: str, timeout: float) -> tuple[dict, float]:
    body = json.dumps(
        {"message": message, "preferred_language": "bn", "birth_details": BIRTH}
    ).encode()
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    started = time.time()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)
    return payload.get("data") or {}, time.time() - started


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument(
        "--gap",
        type=float,
        default=26.0,
        help="seconds between questions; below ~25 the free tier runs out",
    )
    parser.add_argument("--timeout", type=float, default=200.0)
    parser.add_argument("--out", default="", help="write the full replies to this file")
    parser.add_argument(
        "--rag-eval",
        action="store_true",
        help="run the offline 32-query multilingual Hybrid RAG Recall@5 & MRR benchmark",
    )
    args = parser.parse_args()

    if args.rag_eval:
        return run_rag_eval()

    rows: list[dict] = []
    for index, (category, question) in enumerate(CASES, start=1):
        try:
            data, seconds = ask(args.url, question, args.timeout)
        except (urllib.error.URLError, TimeoutError) as exc:
            rows.append({"category": category, "question": question, "error": str(exc)})
            print(f"{index:3}/{len(CASES)} {category:11} ERROR      {exc}")
            time.sleep(args.gap)
            continue

        reply = (data.get("reply") or "").strip()
        tools = data.get("tools_called") or []
        row = {
            "category": category,
            "question": question,
            "chars": len(reply),
            "seconds": round(seconds, 1),
            "tools": tools,
            "fallback": (
                "local_astrology_rules_engine" in tools
                or any(mark in reply for mark in _BUSY_MARKS)
            ),
            "refused": _REFUSAL_MARK in reply,
            # Explaining a screen is not asking for the data. A guide answer
            # naturally says "enter your date, time and place" because that is
            # step two of using the feature — flagging it as a failure made a
            # correct reply look broken.
            "asks_birth": (
                "app_guide_tool" not in tools
                and any(mark in reply for mark in _ASKS_BIRTH)
            ),
            "reply": reply,
        }
        rows.append(row)

        verdict = (
            "FALLBACK"
            if row["fallback"]
            else "REFUSED"
            if row["refused"]
            else "ASKS-BIRTH"
            if row["asks_birth"]
            else "ok"
        )
        print(
            f"{index:3}/{len(CASES)} {category:11} {verdict:10} "
            f"{row['chars']:5}c {row['seconds']:5.1f}s  {question[:40]}"
        )
        time.sleep(args.gap)

    answered = sum(
        1
        for r in rows
        if not r.get("error") and not r.get("fallback") and not r.get("refused")
    )
    print()
    print(f"answered by the model : {answered}/{len(CASES)}")
    print(f"fell back             : {sum(1 for r in rows if r.get('fallback'))}")
    print(f"refused               : {sum(1 for r in rows if r.get('refused'))}")
    print(f"asked for birth data  : {sum(1 for r in rows if r.get('asks_birth'))}")
    print(f"errors                : {sum(1 for r in rows if r.get('error'))}")

    if args.out:
        Path(args.out).write_text(
            json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print(f"\nfull replies written to {args.out}")

    # A fallback is not a crash, so this does not fail the run. Read the table.
    return 0


# (discipline, query, chart_tags, expected_keywords_any, expected_sources_any)
_RAG_GOLDEN_CASES: list[tuple[str, str, tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = [
    ("bnn_legal", "কোর্ট কেস ছাড়াই মিউচুয়াল সেটেলমেন্ট হবে কি?", (), ("mutual", "compromise", "court", "settlement"), ("BNN-NAADI-CANON",)),
    ("bnn_retro", "saturn retrograde marriage separation bnn", ("retrograde",), ("retrograde", "saturn", "separation", "marriage"), ("BNN-NAADI-CANON", "RESOURCES-MASTER")),
    ("bnn_ex", "will my ex come back patch up breakup bnn", (), ("ex", "reconcil", "ketu", "venus", "mars"), ("BNN-NAADI-CANON",)),
    ("bnn_foreign", "বিদেশে যাওয়ার যোগ আর গ্রিন কার্ড কবে পাব?", (), ("foreign", "settlement", "rahu", "12th", "9th"), ("BNN-NAADI-CANON", "siddh_sutras_data")),
    ("bnn_property", "বাড়ি জমি কেনার যোগ বা প্রপার্টি রেজিস্ট্রি", (), ("property", "mars", "house", "4th"), ("BNN-NAADI-CANON", "siddh_sutras_data")),
    ("bnn_alimony", "divorce alimony maintenance venus rahu saturn", (), ("alimony", "maintenance", "divorce", "venus"), ("BNN-NAADI-CANON",)),
    ("lal_kitab", "Lal Kitab Sun in 1st house remedy", ("lal_kitab",), ("sun", "1st house", "সূর্য", "remedy"), ("lal_kitab_data", "LAL-KITAB-REMEDIES")),
    ("lal_kitab_hi", "लाल किताब पक्का घर और पितृ ऋण के उपाय", ("rin",), ("debt", "rin", "pakka", "पितृ"), ("lal_kitab_rules", "LAL-KITAB-REMEDIES", "lal_kitab_data")),
    ("lal_kitab_bn", "লাল কিতাব অনুযায়ী শনির সাড়ে সাতি ও শনি ১০ম ঘরের প্রতিকার", ("sade sati",), ("saturn", "10th", "শনি", "remedy"), ("lal_kitab_data", "LAL-KITAB-REMEDIES")),
    ("siddh_sutra", "সপ্তম ভাবে শুক্র ও দাম্পত্য সুখ সিদ্ধ সূত্র", (), ("venus", "7th", "marriage", "শুক্র"), ("siddh_sutras_data", "SIDDH-JYOTISH-SUTRA")),
    ("siddh_hi", "मंगल दोष मांगलिक निवारण वैदिक उपाय", ("manglik",), ("manglik", "mars", "kuja", "मांगलिक"), ("siddh_sutras_data", "SIDDH-JYOTISH-SUTRA")),
    ("nakshatra_en", "Ashwini nakshatra pada 1 career health traits", ("ashwini",), ("ashwini", "nakshatra", "ketu"), ("nakshatra", "part1-nakshatras")),
    ("nakshatra_bn", "অনুরাধা নক্ষত্রের স্বভাব ও কর্মফল কী?", ("anuradha",), ("anuradha", "saturn", "নক্ষত্র"), ("nakshatra", "part2-nakshatras")),
    ("vastu_bn", "রান্নাঘর কোন দিকে হওয়া উচিত বাস্তু মতে?", (), ("kitchen", "south-east", "agni", "রান্নাঘর"), ("vastu",)),
    ("vastu_hi", "मुख्य प्रवेश द्वार वास्तु दिशा और दोष निवारण", (), ("entrance", "main door", "vastu", "प्रवेश"), ("vastu",)),
    ("vastu_se", "toilet in north east corner vastu remedy", (), ("toilet", "north-east", "ishaan", "remedy"), ("vastu",)),
    ("palm_bn", "হস্তরেখায় বিবাহ রেখা ও হৃদয়রেখা কী বলে?", (), ("marriage line", "heart line", "palm", "mount"), ("palmistry", "PALMISTRY")),
    ("palm_hi", "हस्तरेखा में जीवन रेखा और भाग्य रेखा का फल", (), ("life line", "fate line", "palm"), ("palmistry", "PALMISTRY")),
    ("palm_loop", "rajalakshana loop on palm mount meaning", (), ("loop", "palm", "mount"), ("PALMISTRY", "palmistry")),
    ("face_en", "mole on forehead or cheek samudrika shastra meaning", (), ("mole", "forehead", "cheek", "til"), ("FACE-READING-CANON", "face")),
    ("face_bn", "মুখমণ্ডল ও কপালের রেখা সামুদ্রিক শাস্ত্র ফল", (), ("forehead", "zone", "face", "palace"), ("FACE-READING-CANON", "face")),
    ("numero_bn", "মূলাঙ্ক ৪ বা ৫ ও ভাগ্যাঙ্কের ক্যারিয়ার ফল", (), ("mulank", "bhagyank", "numerology", "4", "5"), ("numerology", "NAME-SOUND-NUMEROLOGY", "REUSABLE-FROM")),
    ("numero_hi", "मोबाइल नंबर में 2 और 8 का प्रभाव न्यूमेरोलॉजी", (), ("mobile", "2", "8", "numerology"), ("mobile-", "RESOURCES-MASTER", "numerology")),
    ("numero_name", "chaldean name number compound 24 vs 26", (), ("chaldean", "24", "26", "compound"), ("NAME-SOUND-NUMEROLOGY", "REUSABLE-FROM")),
    ("tarot_en", "The Tower major arcana reversed love career meaning", (), ("tower", "arcana", "reversed"), ("tarot",)),
    ("tarot_bn", "ট্যারো কার্ড রিডিং প্রেম ও বিবাহ", (), ("tarot", "lovers", "cups", "love"), ("tarot",)),
    ("jaimini_en", "Jaimini Chara Karaka Atmakaraka and Darakaraka spouse", (), ("atmakaraka", "darakaraka", "jaimini"), ("jaimini", "SIDDH-JYOTISH", "kundli")),
    ("kp_en", "KP cuspal sub lord 7th house marriage denial rule 12th", (), ("cuspal", "sub-lord", "sub lord", "7th", "marriage"), ("kp-astrology", "kundli")),
    ("career_bn", "আমি কি ব্যবসা করব নাকি সরকারি চাকরি?", (), ("business", "job", "government", "10th", "sun"), ("siddh_sutras_data", "BNN-NAADI-CANON", "nakshatra")),
    ("health_en", "medical astrology 6th house 8th house chronic illness remedy", (), ("medical", "6th", "8th", "health", "illness"), ("siddh_sutras_data", "BNN-NAADI-CANON")),
    ("dasha_en", "Rahu Mahadasha effects and remedies in Vedic astrology", ("rahu",), ("rahu", "mahadasha", "remedy"), ("lal_kitab", "siddh_sutras_data", "nakshatra")),
    ("rom_bn", "amar biye kobe hobe shani rahu gochar", (), ("marriage", "saturn", "rahu", "transit", "biye"), ("BNN-NAADI-CANON", "siddh_sutras_data")),
]


def run_rag_eval() -> int:
    """Offline Recall@5, MRR@5, Source Diversity & Latency benchmark over the 4.5k-doc bundle."""
    from app.services.ai import knowledge_service as ks
    from app.services.ai import retrieval

    bundle_path = ROOT / "app" / "data" / "ai_knowledge_bundle.json.gz"
    if not bundle_path.exists():
        print(f"ERROR: Bundle missing at {bundle_path}")
        return 1

    with gzip.open(bundle_path, "rt", encoding="utf-8") as fh:
        raw = json.load(fh)
    items = raw["docs"] if isinstance(raw, dict) else raw
    docs = [
        ks._CorpusDoc(
            id=str(i),
            title=str(d.get("title", "") or ""),
            category=str(d.get("category", "") or ""),
            content=str(d.get("content", "") or ""),
            tags=tuple(str(t) for t in (d.get("tags") or ()) if t),
            source_file=str(d.get("source_file", "") or ""),
            content_hash=retrieval.doc_content_hash(str(d.get("content", "") or "")),
        )
        for i, d in enumerate(items)
        if d.get("content")
    ]
    t_snap0 = time.perf_counter()
    snap = ks._build_corpus_snapshot(docs)
    t_snap1 = time.perf_counter()

    # Warm the vector & BM25 token caches on a throwaway query
    warm_terms = retrieval.expand(retrieval.tokenize("saturn marriage"), bidirectional=True)
    warm_cands = ks._snapshot_candidates(snap, warm_terms, None)
    retrieval.hybrid_rank("saturn marriage", warm_cands, top_k=5)

    hits_at_5 = 0
    mrr_sum = 0.0
    diversity_counts: list[int] = []
    latencies_ms: list[float] = []
    failures: list[str] = []

    for label, query, ctags, exp_kw, exp_src in _RAG_GOLDEN_CASES:
        t0 = time.perf_counter()
        terms = retrieval.expand(retrieval.tokenize(query), bidirectional=True)
        cands = ks._snapshot_candidates(snap, terms, None)
        ranked = retrieval.hybrid_rank(query, cands, top_k=5, chart_tags=ctags, max_per_source=2)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(dt_ms)

        rr = 0.0
        sources = set()
        for rank_pos, sc in enumerate(ranked, start=1):
            src = sc.doc.source_file or sc.doc.category
            sources.add(retrieval._source_bucket(sc.doc))
            blob = f"{sc.doc.title} {sc.doc.source_file} {sc.doc.content[:500]}".lower()
            kw_ok = any(k.lower() in blob for k in exp_kw)
            src_ok = any(s.lower() in src.lower() for s in exp_src)
            if (kw_ok or src_ok) and rr == 0.0 and kw_ok:
                rr = 1.0 / rank_pos
        if rr > 0:
            hits_at_5 += 1
        else:
            top1 = ranked[0].doc.title[:50] if ranked else "NONE"
            failures.append(f"{label}: '{query[:45]}' -> top1='{top1}'")
        mrr_sum += rr
        diversity_counts.append(len(sources))

    n = len(_RAG_GOLDEN_CASES)
    recall_5 = hits_at_5 / n
    mrr_5 = mrr_sum / n
    mean_ms = statistics.mean(latencies_ms)
    p95_ms = sorted(latencies_ms)[min(n - 1, int(0.95 * n))]
    mean_div = statistics.mean(diversity_counts)

    print(f"Snapshot built: {len(docs)} docs in {(t_snap1 - t_snap0) * 1000:.1f}ms")
    print(f"Queries        : {n} (EN / BN / HI / Romanised)")
    print(f"Recall@5       : {hits_at_5}/{n} ({recall_5 * 100:.1f}%)")
    print(f"MRR@5          : {mrr_5:.3f}")
    print(f"Avg Sources/5  : {mean_div:.2f}")
    print(f"Mean / p95 ms  : {mean_ms:.1f}ms / {p95_ms:.1f}ms")
    if failures:
        print("Misses:")
        for f in failures:
            print("  -", f)
    return 0 if recall_5 >= 0.90 else 1


if __name__ == "__main__":
    raise SystemExit(main())
