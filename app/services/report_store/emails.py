"""Emails for Report Store orders, in the order's language."""

from __future__ import annotations

import base64
import html

from loguru import logger

from app.core.config import settings
from app.models.report_store import ReportOrder

#: Attach the PDF only below this size; bigger files are fetched from My Reports.
ATTACH_LIMIT_BYTES = 8 * 1024 * 1024

_READY = {
    "en": {
        "subject": "Your {title} is ready — Order {number}",
        "headline": "Your report is ready",
        "lead": "Namaste {name}, your <b>{title}</b> has been prepared from your birth details.",
        "attached": "Your saved report is available inside your DivinLink profile under Saved Reports, where you can read it anytime or download the PDF.",
        "not_attached": "Open Saved Reports in your profile anytime to view the report and download the PDF.",
        "button": "Open Saved Reports",
        "order": "Order",
        "paid": "Amount paid",
        "note": "This report is prepared by DivinLink's Vedic engine from your exact birth chart.",
    },
    "bn": {
        "subject": "আপনার {title} তৈরি — অর্ডার {number}",
        "headline": "আপনার রিপোর্ট তৈরি",
        "lead": "নমস্কার {name}, আপনার জন্মের তথ্য থেকে <b>{title}</b> তৈরি হয়ে গেছে।",
        "attached": "আপনার প্রোফাইলের 'Saved Reports'-এ রিপোর্টটি সেভ করা আছে — যেকোনো সময় দেখতে ও PDF ডাউনলোড করতে পারবেন।",
        "not_attached": "প্রোফাইলের 'Saved Reports' থেকে যেকোনো সময় রিপোর্ট দেখুন ও PDF ডাউনলোড করুন।",
        "button": "Saved Reports খুলুন",
        "order": "অর্ডার",
        "paid": "প্রদত্ত মূল্য",
        "note": "এই রিপোর্ট DivinLink-এর বৈদিক ইঞ্জিন আপনার সঠিক জন্মছক থেকে তৈরি করেছে।",
    },
    "hi": {
        "subject": "आपकी {title} तैयार है — ऑर्डर {number}",
        "headline": "आपकी रिपोर्ट तैयार है",
        "lead": "नमस्ते {name}, आपके जन्म विवरण से <b>{title}</b> तैयार हो गई है।",
        "attached": "आपकी रिपोर्ट आपकी DivinLink प्रोफ़ाइल के 'Saved Reports' में सहेजी गई है — कभी भी देखें और PDF डाउनलोड करें।",
        "not_attached": "प्रोफ़ाइल के 'Saved Reports' से कभी भी रिपोर्ट देखें और PDF डाउनलोड करें।",
        "button": "Saved Reports खोलें",
        "order": "ऑर्डर",
        "paid": "भुगतान राशि",
        "note": "यह रिपोर्ट DivinLink के वैदिक इंजन ने आपकी सटीक जन्मकुंडली से तैयार की है।",
    },
}

_REFUND = {
    "en": {
        "subject": "Refund started for order {number}",
        "headline": "We could not prepare your report",
        "lead": "Namaste {name}, we tried twice but could not prepare your <b>{title}</b>. "
        "We are sorry. The full amount of <b>{amount}</b> is being refunded to your original "
        "payment method.",
        "when": "Banks usually show it within 5–7 working days.",
        "button": "Open My Reports",
        "order": "Order",
    },
    "bn": {
        "subject": "অর্ডার {number}-এর রিফান্ড শুরু হয়েছে",
        "headline": "আপনার রিপোর্ট তৈরি করা গেল না",
        "lead": "নমস্কার {name}, দু'বার চেষ্টা করেও আপনার <b>{title}</b> তৈরি করা যায়নি, আমরা দুঃখিত। "
        "পুরো <b>{amount}</b> আপনার পেমেন্টের মাধ্যমেই ফেরত পাঠানো হচ্ছে।",
        "when": "সাধারণত ৫–৭ কর্মদিবসের মধ্যে ব্যাংকে দেখা যায়।",
        "button": "আমার রিপোর্ট খুলুন",
        "order": "অর্ডার",
    },
    "hi": {
        "subject": "ऑर्डर {number} का रिफंड शुरू हो गया है",
        "headline": "आपकी रिपोर्ट तैयार नहीं हो सकी",
        "lead": "नमस्ते {name}, दो बार कोशिश करने पर भी आपकी <b>{title}</b> तैयार नहीं हो सकी, हमें खेद है। "
        "पूरी <b>{amount}</b> राशि आपके भुगतान माध्यम में वापस भेजी जा रही है।",
        "when": "आमतौर पर 5–7 कार्य दिवसों में बैंक में दिखती है।",
        "button": "मेरी रिपोर्ट खोलें",
        "order": "ऑर्डर",
    },
}


def _reports_url() -> str:
    return f"{(settings.FRONTEND_URL or 'https://divinlink.com').rstrip('/')}/account/reports"


def _rupees(paise: int) -> str:
    return f"₹{paise / 100:,.2f}".replace(".00", "")


def _button(label: str, url: str) -> str:
    return (
        f'<p style="margin:24px 0;text-align:center;"><a href="{html.escape(url)}" '
        'style="background:#FFC83D;color:#1f2937;text-decoration:none;font-weight:700;'
        f'padding:12px 22px;border-radius:999px;display:inline-block;">{html.escape(label)}</a></p>'
    )


_COINS = {"en": "coins", "bn": "কয়েন", "hi": "कॉइन"}


async def send_ready(order: ReportOrder, pdf: bytes | None) -> bool:
    from app.services.email import send_email
    from app.services.email_templates import render_email

    t = _READY.get(order.language, _READY["en"])
    title = html.escape(order.title)
    name = html.escape(order.person.name)
    attach = pdf is not None and len(pdf) <= ATTACH_LIMIT_BYTES
    body = (
        f"<p>{t['lead'].format(name=name, title=title)}</p>"
        f"<p>{t['attached'] if attach else t['not_attached']}</p>"
        f"{_button(t['button'], _reports_url())}"
        f"<p style='font-size:13px;color:#6b7280;'>{t['order']}: <b>{html.escape(order.order_number)}</b>"
        + (f" · {t['paid']}: <b>{_rupees(order.amount_paise)}</b>" if order.amount_paise else "")
        + (
            f" · {t['paid']}: <b>{order.amount_coins} {_COINS.get(order.language, 'coins')}</b>"
            if order.amount_coins and not order.amount_paise
            else ""
        )
        + "</p>"
        f"<p style='font-size:12px;color:#9ca3af;'>{t['note']}</p>"
    )
    page = render_email(
        t["subject"].format(title=title, number=order.order_number),
        body,
        preheader=t["headline"],
        headline=t["headline"],
    )
    attachments = (
        [
            {
                "filename": order.filename or "DivinLink_Report.pdf",
                "content": base64.b64encode(pdf).decode(),
            }
        ]
        if attach and pdf is not None
        else None
    )
    try:
        sent = await send_email(
            to=order.email,
            subject=t["subject"].format(title=order.title, number=order.order_number),
            html=page,
            text=f"{t['headline']}. {order.order_number}. {_reports_url()}",
            attachments=attachments,
        )
    except Exception as exc:  # noqa: BLE001 - the sweep retries
        logger.warning("Report ready email for {} failed: {!r}", order.order_number, exc)
        return False
    return sent is not None or not settings.resend_configured


async def send_refund_started(order: ReportOrder) -> bool:
    from app.services.email import send_email
    from app.services.email_templates import render_email

    t = _REFUND.get(order.language, _REFUND["en"])
    body = (
        f"<p>{t['lead'].format(name=html.escape(order.person.name), title=html.escape(order.title), amount=_rupees(order.amount_paise))}</p>"
        f"<p>{t['when']}</p>"
        f"{_button(t['button'], _reports_url())}"
        f"<p style='font-size:13px;color:#6b7280;'>{t['order']}: <b>{html.escape(order.order_number)}</b></p>"
    )
    page = render_email(
        t["subject"].format(number=order.order_number),
        body,
        preheader=t["headline"],
        headline=t["headline"],
    )
    try:
        sent = await send_email(
            to=order.email,
            subject=t["subject"].format(number=order.order_number),
            html=page,
            text=f"{t['headline']}. {order.order_number}.",
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Report refund email for {} failed: {!r}", order.order_number, exc)
        return False
    return sent is not None or not settings.resend_configured
