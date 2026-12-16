"""Turns a paid order into pure JSON (for MongoDB) and renders PDF bytes on demand.

No PDF binary is stored in MongoDB or Cloudinary for Report Store orders:
1. `build_data(order, user)` computes the deterministic JSON report snapshot saved in `ReportOrder.report_data`.
2. `build(order, user)` / `render_from_data(order, data, user)` renders PDF bytes in memory when downloaded.
"""

from __future__ import annotations

import asyncio
import os
import re
from typing import Any

from beanie import PydanticObjectId

from app.models.report_store import ReportOrder, ReportPerson, ReportTemplate

FONT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/fonts")
)

_UNKNOWN_TIME_NOTE = {
    "en": "Birth time not known: this report uses 12:00 noon. The Ascendant, houses and "
    "every timing that depends on them may differ from your true chart.",
    "bn": "জন্মের সময় জানা নেই: এই রিপোর্টে দুপুর ১২টা ধরা হয়েছে। লগ্ন, ভাব এবং তার উপর "
    "নির্ভরশীল সব সময়-গণনা আপনার আসল কুণ্ডলী থেকে আলাদা হতে পারে।",
    "hi": "जन्म समय ज्ञात नहीं: इस रिपोर्ट में दोपहर 12 बजे माना गया है। लग्न, भाव और उन पर "
    "निर्भर हर समय-गणना आपकी असली कुंडली से अलग हो सकती है।",
}

_FILE_PREFIX = {
    ReportTemplate.KUNDLI: "Kundli",
    ReportTemplate.LAL_KITAB: "LalKitab",
    ReportTemplate.MILAN: "KundliMilan",
    ReportTemplate.VARSHPHAL: "Varshphal",
    ReportTemplate.NUMEROLOGY: "Numerology",
}


def report_filename(order: ReportOrder) -> str:
    def safe(name: str) -> str:
        return re.sub(r"[^A-Za-z0-9_-]+", "", name.replace(" ", "_"))[:40] or "Seeker"

    prefix = _FILE_PREFIX[order.template]
    if order.template == ReportTemplate.VARSHPHAL:
        prefix += str(order.template_options.get("year") or "")
    names = safe(order.person.name)
    if order.partner is not None:
        names += "_" + safe(order.partner.name)
    return f"DivinLink_{prefix}_{names}.pdf"


def couple_roles(order: ReportOrder) -> tuple[ReportPerson, ReportPerson]:
    """(groom, bride) as the matching tables expect them."""
    assert order.partner is not None
    a, b = order.person, order.partner
    if a.gender == "female" and b.gender != "female":
        return b, a
    return a, b


def _kundli_payload(order: ReportOrder) -> Any:
    from app.schemas.astrology import KundliCalculateRequest

    p = order.person
    return KundliCalculateRequest(
        name=p.name,
        gender=p.gender,  # type: ignore[arg-type]
        day=p.day,
        month=p.month,
        year=p.year,
        hour=p.hour,
        minute=p.minute,
        second=0,
        period="24H",
        place=p.place,
        latitude=p.latitude,
        longitude=p.longitude,
        timezone=p.timezone,
        timezone_name=p.timezone_name,
        language=order.language,  # type: ignore[arg-type]
    )


def _lal_kitab_payload(order: ReportOrder) -> Any:
    from app.schemas.astrology import LalKitabRequest

    p = order.person
    return LalKitabRequest(
        name=p.name,
        day=p.day,
        month=p.month,
        year=p.year,
        hour=p.hour,
        minute=p.minute,
        second=0,
        period="24H",
        place=p.place,
        latitude=p.latitude,
        longitude=p.longitude,
        timezone=p.timezone,
        timezone_name=p.timezone_name,
        language=order.language,  # type: ignore[arg-type]
        sections="full",
    )


def build_data(order: ReportOrder, user: Any | None = None) -> dict[str, Any]:
    """Synchronous: compute the pure JSON report snapshot stored in MongoDB."""
    if order.template == ReportTemplate.KUNDLI:
        from app.services.astrology import kundli_pdf_generator

        return kundli_pdf_generator.compute_kundli_pdf_data(_kundli_payload(order), user)

    if order.template == ReportTemplate.LAL_KITAB:
        from app.services.astrology import lal_kitab_engine

        report = lal_kitab_engine.build_report(_lal_kitab_payload(order))
        return {
            "schema_version": 1,
            "template": "lal_kitab",
            "language": order.language,
            "report": report,
        }

    if order.template == ReportTemplate.MILAN:
        from app.services.report_store import milan_pdf

        groom, bride = couple_roles(order)
        return milan_pdf.build_milan_data(groom, bride, order.language)

    if order.template == ReportTemplate.VARSHPHAL:
        from app.services.report_store import varshphal_pdf

        year = int(order.template_options.get("year") or 0)
        return varshphal_pdf.build_varshphal_data(order.person, year, order.language)

    if order.template == ReportTemplate.NUMEROLOGY:
        from app.services.report_store import numerology_pdf

        opts = dict(order.template_options or {})
        year = opts.get("prediction_year")
        return numerology_pdf.build_numerology_data(
            order.person,
            order.person.mobile,
            order.language,
            year=int(year) if year else None,
            options=opts,
        )

    raise ValueError(f"unknown template {order.template}")


def stamp_notice(pdf: bytes, text: str, lang: str) -> bytes:
    """Prints a notice across the top of page 1 (used when the birth time is unknown)."""
    import pymupdf

    css_font = {
        "bn": "@font-face{font-family:N;src:url(NotoSansBengali-Regular.ttf)}body{font-family:N}",
        "hi": "@font-face{font-family:N;src:url(NotoSansDevanagari-Regular.ttf)}body{font-family:N}",
    }.get(lang, "body{font-family:Helvetica}")
    css = css_font + " body{font-size:8pt;color:#7f1d1d;margin:0}"
    archive = pymupdf.Archive(FONT_DIR) if lang in ("bn", "hi") else None
    with pymupdf.open("pdf", pdf) as doc:
        page = doc[0]
        band = pymupdf.Rect(24, 4, page.rect.width - 24, 34)
        shape = page.new_shape()
        shape.draw_rect(band)
        shape.finish(color=(0.94, 0.27, 0.27), fill=(1.0, 0.95, 0.95), width=0.6)
        shape.commit()
        inner = pymupdf.Rect(band.x0 + 6, band.y0 + 3, band.x1 - 6, band.y1 - 2)
        kwargs: dict[str, Any] = {"css": css}
        if archive is not None:
            kwargs["archive"] = archive
        page.insert_htmlbox(inner, f"<p>{text}</p>", **kwargs)
        return doc.tobytes(deflate=True, garbage=3)


def build(
    order: ReportOrder,
    user: Any | None = None,
    *,
    precomputed: dict[str, Any] | None = None,
) -> bytes:
    """Synchronous: render PDF bytes on-demand (reusing `order.report_data` when present)."""
    data = precomputed if precomputed is not None else order.report_data

    if order.template == ReportTemplate.KUNDLI:
        from app.services.astrology import kundli_pdf_generator

        pdf = kundli_pdf_generator.generate_comprehensive_kundli_pdf(
            _kundli_payload(order),
            user,
            precomputed=data,
        )
    elif order.template == ReportTemplate.LAL_KITAB:
        from app.services.astrology import lal_kitab_pdf

        lk_report = data.get("report") if isinstance(data, dict) else None
        pdf = lal_kitab_pdf.generate_lal_kitab_pdf(
            _lal_kitab_payload(order),
            precomputed_report=lk_report,
        )
    elif order.template == ReportTemplate.MILAN:
        from app.services.report_store import milan_pdf

        groom, bride = couple_roles(order)
        if isinstance(data, dict) and "matching" in data:
            pdf = milan_pdf.render_milan_pdf_from_data(groom, bride, order.language, data)
        else:
            pdf = milan_pdf.generate_milan_pdf(groom, bride, order.language)
    elif order.template == ReportTemplate.VARSHPHAL:
        from app.services.report_store import varshphal_pdf

        year = int(order.template_options.get("year") or 0)
        if isinstance(data, dict) and "natal" in data:
            pdf = varshphal_pdf.render_varshphal_pdf_from_data(
                order.person, year, order.language, data
            )
        else:
            pdf = varshphal_pdf.generate_varshphal_pdf(order.person, year, order.language)
    elif order.template == ReportTemplate.NUMEROLOGY:
        from app.services.report_store import numerology_pdf

        if not (isinstance(data, dict) and "numerology" in data):
            opts = dict(order.template_options or {})
            year = opts.get("prediction_year")
            data = numerology_pdf.build_numerology_data(
                order.person,
                order.person.mobile,
                order.language,
                year=int(year) if year else None,
                options=opts,
            )
        # Numerology uses no birth time, so it never carries the unknown-time notice.
        return numerology_pdf.render_numerology_pdf_from_data(order.person, order.language, data)
    else:  # pragma: no cover - the enum is closed
        raise ValueError(f"unknown template {order.template}")

    people = [order.person] + ([order.partner] if order.partner else [])
    if any(not p.time_known for p in people):
        pdf = stamp_notice(
            pdf, _UNKNOWN_TIME_NOTE.get(order.language, _UNKNOWN_TIME_NOTE["en"]), order.language
        )
    return pdf


async def build_for_order(order_id: str) -> bytes:
    order = await ReportOrder.get(PydanticObjectId(order_id))
    if order is None:
        raise LookupError(f"report order {order_id} not found")
    return await asyncio.to_thread(build, order)
