"""Turning face measurements into a reading.

The browser measures; this decides what the measurements mean. Nothing here
sees a photograph — by the time a request arrives it is roughly twenty ratios,
each already normalised against the subject's own face so that camera distance,
image size and lens have cancelled out.

Matching is deliberately simple and entirely data-driven: for each feature,
take the enabled rules whose conditions all hold, and keep the highest
priority. If none hold, the feature's default rule is used, so a reading never
comes back with a section missing. Every number lives in the database, because
every number is a judgement that will be revised.

Charging happens **after** the reading is composed. A wallet should not be
debited for a reading that then failed to build.
"""

import hashlib
from functools import lru_cache
from typing import Any

from beanie import PydanticObjectId
from loguru import logger

from app.core.exceptions import BadRequestError, ServiceUnavailableError
from app.core.pagination import Keyset, Page, PageRequest, keyset_page
from app.models.face_reading import Condition, FaceFeature, FaceReading, FaceRule, ReadingSection
from app.models.user import User

# A capture below this is not read at all. Face landmarking stays confident
# well past the point where the *proportions* stop being trustworthy — a head
# turned far enough foreshortens one side, and every width ratio is then wrong
# in a way nothing downstream can detect.
MIN_QUALITY = 0.55

# Sanity bounds. A ratio outside these did not come from a face, so the whole
# payload is refused rather than read. Signed offsets like eye_tilt or lip_corner
# can dip slightly below 0 on certain face geometries.
METRIC_BOUNDS = (-2.0, 10.0)


# A face has one shape. Everything else has independent aspects that can both
# be true at once — lips are full *and* upturned, a nose long *and* broad — and
# collapsing those to one verdict throws away a reading the rules already hold.
SINGLE_CHOICE = {FaceFeature.FACE_SHAPE}
MAX_PER_FEATURE = 2


def _pick(rules: list[FaceRule], measurements: dict[str, float]) -> list[FaceRule]:
    """Every rule that should speak for one feature, best first.

    Matched rules are evaluated in descending priority. A higher-priority rule
    claims all metrics present in its conditions, preventing redundant or overlapping
    lower-priority rules from double-reporting on the same facial aspect.
    """
    matched = [
        rule
        for rule in rules
        if rule.conditions and all(c.matches(measurements) for c in rule.conditions)
    ]

    if not matched:
        default = next((rule for rule in rules if rule.is_default), None)
        return [default] if default else []

    feature = matched[0].feature
    limit = 1 if feature in SINGLE_CHOICE else MAX_PER_FEATURE

    chosen: list[FaceRule] = []
    used_metrics: set[str] = set()

    for rule in sorted(matched, key=lambda r: r.priority, reverse=True):
        rule_metrics = {c.metric for c in rule.conditions}
        # If this rule does not overlap with metrics already claimed by higher-priority rules
        if not (rule_metrics & used_metrics):
            chosen.append(rule)
            used_metrics.update(rule_metrics)
            if len(chosen) >= limit:
                break

    return chosen


async def compose(measurements: dict[str, float]) -> list[ReadingSection]:
    """Builds every section of a reading, in a fixed order."""
    rules = await FaceRule.find(FaceRule.enabled == True).to_list()  # noqa: E712

    by_feature: dict[str, list[FaceRule]] = {}
    for rule in rules:
        by_feature.setdefault(rule.feature, []).append(rule)

    sections: list[ReadingSection] = []
    for feature in FaceFeature.ALL:
        chosen = _pick(by_feature.get(feature, []), measurements)
        if not chosen:
            # No rule at all for this feature: skip it rather than invent one.
            # Ears have none on purpose; a front photo cannot show them.
            if feature != FaceFeature.EARS:
                logger.warning("Face reading: no rule for feature {}", feature)
            continue
        for rule in chosen:
            sections.append(
                ReadingSection(
                    feature=feature,
                    feature_label=FaceFeature.LABELS.get(feature, feature.title()),
                    option=rule.option,
                    label=rule.label,
                    meaning=rule.meaning,
                    area=rule.area,
                )
            )
    return sections


def localize(section: dict[str, Any]) -> dict[str, Any]:
    """Adds the Bengali and Hindi of one section, at read time.

    Done on the way out rather than stored, so readings saved before the
    translations existed get them too. Text an admin has rewritten is left as
    it is: we hold no translation of it.
    """
    from app.data.face_rule_text import AREA_NAMES, FEATURE_NAMES, RULE_TEXT
    from app.services.face_cv.face_details import feature_tip

    out = dict(section)
    if name := FEATURE_NAMES.get(section["feature"]):
        out["feature_label"], out["feature_label_bn"], out["feature_label_hi"] = name
    if area := AREA_NAMES.get(section.get("area") or ""):
        out["area_label_en"], out["area_label_bn"], out["area_label_hi"] = area
    key = f"{section['feature']}:{section['option']}"
    out |= feature_tip(key)
    ours = _seed_text().get(key)
    text = RULE_TEXT.get(key)
    if ours is None or text is None:
        return out
    if _is_legacy_text(key, section["meaning"]):
        out["label"], out["meaning"] = ours
    if out["meaning"] == ours[1]:
        out["meaning_bn"], out["meaning_hi"] = text["meaning"]
    if out["label"] == ours[0]:
        out["label_bn"], out["label_hi"] = text["label"]
    return out


@lru_cache(maxsize=1)
def _seed_text() -> dict[str, tuple[str, str]]:
    from app.data.face_rules_seed import RULES

    return {f"{r['feature']}:{r['option']}": (r["label"], r["meaning"]) for r in RULES}


def _is_legacy_text(key: str, meaning: str) -> bool:
    from app.data.face_rules_legacy import LEGACY

    row = LEGACY.get(key)
    return bool(row) and hashlib.sha1(meaning.encode()).hexdigest()[:12] == row["meaning_sha1"]


def validate(measurements: dict[str, float], quality: float) -> None:
    """Refuses a capture that cannot produce an honest reading."""
    if quality < MIN_QUALITY:
        raise BadRequestError(
            "That photo was taken at too much of an angle to measure. "
            "Face the camera straight on, in even light, and try again.",
            error_code="poor_capture",
        )
    if not measurements:
        raise BadRequestError("No measurements were sent.", error_code="no_measurements")

    low, high = METRIC_BOUNDS
    for name, value in measurements.items():
        if not isinstance(value, (int, float)) or value != value:  # NaN
            raise BadRequestError(
                f"Measurement '{name}' is not a number.", error_code="bad_measurement"
            )
        if not low <= value <= high:
            raise BadRequestError(
                f"Measurement '{name}' is out of range.", error_code="bad_measurement"
            )


def has_birth_details_for_kundli(birth_details: dict[str, Any] | None) -> bool:
    """Return True only when explicit birth date fields were supplied for Kundli sync."""
    if not isinstance(birth_details, dict) or not birth_details:
        return False
    if str(birth_details.get("dob") or "").strip():
        return True
    return bool(birth_details.get("day") and birth_details.get("month") and birth_details.get("year"))


def resolve_subject_name_and_lang(
    user: User,
    *,
    birth_details: dict[str, Any] | None = None,
    explicit_name: str | None = None,
    explicit_lang: str | None = None,
    accept_language: str | None = None,
) -> tuple[str, str]:
    """Resolve the scanned person's name and language cleanly with user-profile fallback."""
    bd = birth_details if isinstance(birth_details, dict) else {}
    subject_name = (
        str(explicit_name or "").strip()
        or str(bd.get("name") or "").strip()
        or str(bd.get("full_name") or "").strip()
        or str(getattr(user, "numerology_name", None) or "").strip()
        or str(getattr(user, "full_name", None) or "").strip()
        or str(getattr(user, "first_name", None) or "").strip()
    )
    raw_lang = (
        str(explicit_lang or "").strip()
        or str(bd.get("language") or "").strip()
        or str(getattr(user, "language", None) or "").strip()
        or str(getattr(user, "preferred_language", None) or "").strip()
        or str(accept_language or "bn").strip()
    ).lower()
    if "hi" in raw_lang:
        chosen_lang = "hi"
    elif "en" in raw_lang:
        chosen_lang = "en"
    else:
        chosen_lang = "bn"
    return subject_name, chosen_lang


async def create(
    *,
    user: User,
    measurements: dict[str, float],
    quality: float,
    birth_details: dict[str, Any] | None = None,
    tri_zone_analysis: dict[str, Any] | None = None,
    pancha_mahabhuta: dict[str, Any] | None = None,
    kundli_sync: dict[str, Any] | None = None,
    name_vibration_insight: dict[str, Any] | None = None,
) -> FaceReading:
    """Reads a face, charges for it, and keeps the result."""

    from app.models.enums import TransactionReason
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.face_cv.measurements import (
        calculate_pancha_mahabhuta,
        calculate_tri_zone_analysis,
    )
    from app.services.face_reading_kundli import synchronize_face_with_kundli

    platform = await settings_service.get_settings()
    if not platform.face_reading_enabled:
        raise ServiceUnavailableError(
            "Face reading is not available right now.",
            error_code="face_reading_disabled",
        )

    validate(measurements, quality)

    sections = await compose(measurements)
    if not sections:
        # Means the rule set is empty or broken. Charging for an empty reading
        # would be worse than refusing it.
        raise ServiceUnavailableError(
            "Face reading is being updated. Please try again shortly.",
            error_code="rules_unavailable",
        )

    if tri_zone_analysis is None:
        tri_zone_analysis = calculate_tri_zone_analysis(measurements=measurements)
    if pancha_mahabhuta is None:
        pancha_mahabhuta = calculate_pancha_mahabhuta(measurements)

    if kundli_sync is None and has_birth_details_for_kundli(birth_details):
        kundli_sync = synchronize_face_with_kundli(
            birth_data=birth_details or {},
            measurements=measurements,
            tri_zone=tri_zone_analysis,
            mahabhuta=pancha_mahabhuta,
        )

    subject_name, chosen_lang = resolve_subject_name_and_lang(
        user,
        birth_details=birth_details,
    )
    if name_vibration_insight is None:
        from app.services.astrology.numerology_engine import generate_name_vibration_insight
        name_vibration_insight = generate_name_vibration_insight(subject_name, language=chosen_lang)

    from app.services.face_cv.face_insights import build_insights

    reading = FaceReading(
        user_id=user.id,
        measurements=measurements,
        face_insights=build_insights(measurements),
        sections=sections,
        coins_charged=platform.face_reading_coins,
        quality=round(quality, 3),
        tri_zone_analysis=tri_zone_analysis,
        pancha_mahabhuta=pancha_mahabhuta,
        kundli_sync=kundli_sync,
        subject_name=subject_name or None,
        name_vibration_insight=name_vibration_insight,
    )
    # Inserted first so the charge can carry its id, which is what makes the
    # debit idempotent — a retried request cannot be billed twice.
    await reading.insert()

    if platform.face_reading_coins > 0:
        try:
            await wallet_service.debit(
                user_id=user.id,
                amount_coins=platform.face_reading_coins,
                reason=TransactionReason.CONSULTATION,
                idempotency_key=f"face-reading:{reading.id}",
                note="Face reading",
            )
        except Exception:
            # Nothing was delivered, so nothing is kept. Without this a failed
            # payment would still leave a readable reading in their history.
            await reading.delete()
            raise

    logger.info(
        "Face reading {} for {} — {} sections, {} coins",
        reading.id,
        user.email,
        len(sections),
        reading.coins_charged,
    )
    return reading


async def for_user(user_id: PydanticObjectId, page: PageRequest | None = None) -> Page[FaceReading]:
    """Newest first. Without paging, the latest 20, as before."""
    return await keyset_page(
        FaceReading,
        [FaceReading.user_id == user_id],
        Keyset(field="created_at", direction=-1, scope="face:mine"),
        page or PageRequest(),
        legacy_cap=20,
    )


async def public_rules() -> list[dict]:
    """The rule set, for anyone who wants to see how a reading is decided.

    Served without the meanings: those are the paid part. What this exposes is
    the shape — which features are read, which options exist, and the bands —
    so the method is inspectable even though the text is not free.
    """
    rules = await FaceRule.find(FaceRule.enabled == True).to_list()  # noqa: E712
    return [
        {
            "feature": r.feature,
            "feature_label": FaceFeature.LABELS.get(r.feature, r.feature),
            "option": r.option,
            "label": r.label,
            "conditions": [c.model_dump() for c in r.conditions],
            "is_default": r.is_default,
        }
        for r in rules
    ]


async def seed(force: bool = False) -> dict[str, int]:
    """Loads the starting rule set.

    Existing rows are left alone unless `force` is passed, so re-running this
    after an admin has corrected a threshold does not undo their work.
    """
    from app.data.face_rules_seed import RULES

    created = updated = skipped = 0
    for row in RULES:
        existing = await FaceRule.find_one(
            FaceRule.feature == row["feature"], FaceRule.option == row["option"]
        )
        conditions = [Condition(**c) for c in row.get("conditions", [])]

        if existing is None:
            await FaceRule(
                feature=row["feature"],
                option=row["option"],
                label=row["label"],
                conditions=conditions,
                meaning=row["meaning"],
                area=row.get("area"),
                priority=row.get("priority", 0),
                is_default=row.get("is_default", False),
                bands_version=BANDS_VERSION,
            ).insert()
            created += 1
        elif force:
            existing.label = row["label"]
            existing.conditions = conditions
            existing.meaning = row["meaning"]
            existing.area = row.get("area")
            existing.priority = row.get("priority", 0)
            existing.is_default = row.get("is_default", False)
            existing.bands_version = BANDS_VERSION
            await existing.save()
            updated += 1
        else:
            skipped += 1

    return {"created": created, "updated": updated, "skipped": skipped}


# Raised when the seed's bands are re-derived.
BANDS_VERSION = 2


async def upgrade_rules() -> dict[str, int]:
    """Moves untouched live rows to the measured bands. Safe to run every start.

    Only fields still equal to the first seed are changed; whatever an admin
    has edited stays. Rows for things a front photo cannot show are switched
    off (not deleted). Each row is looked at once, then marked.
    """
    from app.data.face_rules_legacy import LEGACY
    from app.data.face_rules_seed import RULES

    seed_rows = {f"{r['feature']}:{r['option']}": r for r in RULES}
    done = {"moved": 0, "switched_off": 0, "left": 0}
    async for rule in FaceRule.find({"bands_version": {"$not": {"$gte": BANDS_VERSION}}}):
        key = f"{rule.feature}:{rule.option}"
        old, new = LEGACY.get(key), seed_rows.get(key)
        change: dict[str, Any] = {"bands_version": BANDS_VERSION}
        if old:
            bands = [c.model_dump(exclude_none=True) for c in rule.conditions]
            same_bands = bands == old["conditions"]
            if new is None:
                if same_bands:
                    change["enabled"] = False
            else:
                if same_bands and rule.priority == old["priority"]:
                    change["conditions"] = [
                        Condition(**c).model_dump() for c in new.get("conditions", [])
                    ]
                    change["priority"] = new.get("priority", 0)
                if rule.label == old["label"]:
                    change["label"] = new["label"]
                if _is_legacy_text(key, rule.meaning):
                    change["meaning"] = new["meaning"]
        # One write per row, matched on what was read, so an admin saving at
        # the same moment is not overwritten.
        await FaceRule.find_one(
            {"_id": rule.id, "updated_at": rule.updated_at}
        ).update({"$set": change})
        kind = "switched_off" if "enabled" in change else "moved" if len(change) > 1 else "left"
        done[kind] += 1
    if done["moved"] or done["switched_off"]:
        logger.info("Face rules upgraded: {}", done)
    return done


async def unmatched_features(measurements: dict[str, float]) -> list[str]:
    """Features that fell through to their default.

    Not shown to the user. It is how we find out, from real faces, which bands
    are set wrongly — a feature that always falls through has thresholds nobody
    reaches.
    """
    rules = await FaceRule.find(FaceRule.enabled == True).to_list()  # noqa: E712
    by_feature: dict[str, list[FaceRule]] = {}
    for rule in rules:
        by_feature.setdefault(rule.feature, []).append(rule)

    fell_through = []
    for feature, group in by_feature.items():
        chosen = _pick(group, measurements)
        if chosen and all(r.is_default for r in chosen):
            fell_through.append(feature)
    return fell_through


__all__ = [
    "MIN_QUALITY",
    "compose",
    "create",
    "for_user",
    "localize",
    "public_rules",
    "seed",
    "unmatched_features",
    "upgrade_rules",
    "validate",
]
