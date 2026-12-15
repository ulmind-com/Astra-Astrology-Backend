# Report Store — personalised PDF reports for sale

Status: **plan, 15 Dec 2026.** Decisions in §9 settled the same day; Phase 1
is being built.

The client wants what astrotalk.store/collections/kundli-reports sells:
one-time, personalised astrology reports, bought like a product and delivered
as a PDF. This file is the single plan: what is sold, which engine and which
client resource each part comes from, how money and files move, and what is
built in which phase.

---

## 1. What the reference store does (read 13 Dec 2026)

Seven products, all "Report" type, all `non_cancellable`, Shopify + GoKwik +
Razorpay checkout.

| Product | Price (shown MRP) | Life problem it sells |
| --- | --- | --- |
| Varshphal 2027 Kundali Report | ₹899 (₹1,699) | the year ahead, month by month |
| Dhan Yog Kundli | ₹649 (₹2,599) | money, savings, career growth |
| Karz Mukti Kundli | ₹1,199 (₹2,399) | debt, blocked money, when it clears |
| Accurate Kundli Report | ₹799 (₹1,599) | whole-life overview |
| Lal Kitab Kundli Report | ₹899 (₹2,599) | Lal Kitab reading and totkas |
| Bhagya Kundli | ₹999 (₹3,999) | luck, fortune, success |
| Kundli Milan Report | ₹899 (₹3,199) | marriage compatibility |

Flow: product page → **Buy Now opens a details form before payment** (report
is for: self/other, name, gender, date, time with an "I don't know my exact
birth time" box, place, partner's full details for Milan, mobile, email,
report language, discount code) → payment → "within 2 hours" → PDF on
WhatsApp and email. 7 languages including Hinglish. Each page lists six
"What's inside" chapters and names an astrologer.

**What we copy:** sell life problems rather than techniques; collect every
input before payment; one engine, several lenses; a clear "what's inside";
delivery to email and the app.

**What we do not copy** (legal and trust risk under the CCPA dark-pattern
guidelines, 2023, and the Consumer Protection (E-Commerce) Rules, 2020):

- the same page shows 50%, 47% and 72% off: MRP must be a real price;
- "hand-analysed by an astrologer" next to a 2-hour SLA at volume: a report
  is labelled for what it is (see §9, decision 2);
- review text that reads templated: only verified buyers' reviews.

---

## 2. What Astra already has (code read 13–15 Dec 2026)

| Product | Engine today | PDF today | Gap |
| --- | --- | --- | --- |
| Accurate Kundli | `kundli_service`, `kundli_pdf_generator.generate_comprehensive_kundli_pdf` (Horosoft/BPHS parity, `kundli_pdf_narrative` chapters, Tajika, Siddh #1–#704, BNN) | ✅ en/bn/hi | none: sell as is |
| Lal Kitab | `lal_kitab_engine`, `lal_kitab_rules` (incl. Debts p.134–136), `lal_kitab_pdf.generate_lal_kitab_pdf` | ✅ en/bn/hi | none: sell as is |
| Kundli Milan | `kundli_matching_service` (Ashtakoot 36, Dashakoot, Manglik by house + aspect, Vedha/Bhakut/Nadi/Rajju with cancellations, Avakahada comparison, 4-level Vimshottari, Papasamya), `milan.py` | ❌ | new PDF |
| Varshphal (year) | `tajika.calculate_varshaphala` (Year Lord, 40 Sahams, Tripataki, Harsha bala), `gochar.ingresses`/`transit_timeline`, `kundli_pdf_narrative.build_5_year_transit_and_sade_sati_story`, `build_monthly_gochar_story` | ❌ | new PDF; month-by-month needs Mudda dasha (not built) |
| Dhan Yog | Dhana yogas in `kundli_service`, houses 2/5/9/11, dasha timing, `build_domain_deep_narratives` | ❌ | new lens + PDF |
| Karz Mukti | houses 6/8/12, Lal Kitab Debts (`lal_kitab_rules.DEBTS`), dasha timing | ❌ | new lens + PDF |
| Bhagya | 9th house/lord, Bhagyank (`numerology_engine`), yogas | ❌ | new lens + PDF |

The PDF builders are **deterministic**: no LLM call, so a sale costs no AI
tokens. Keep it that way (Groq free tier has a daily cap); any AI text would
be a short optional summary only.

What the store reuses unchanged:

- **Job runner** `services/kundli_pdf_jobs.py`: Mongo-backed queue, one PDF
  at a time, recovery after a restart, `STALE_RUNNING` healing, idempotent keys.
- **Razorpay** `services/payments.py`: order creation, HMAC callback check,
  webhook with dedup, the `_dispatch` branch pattern already used by shop
  orders and puja bookings, and `payment.refund` (used in `purohit_service`).
- **Email** `services/email.py` (Resend) and the invoice pattern of
  `shop_invoice_service`.
- **Storage** `services/storage.py` (Cloudinary).
- **Web** `BirthPlaceField` (geocoded place + exact timezone), the coin/feature
  pages' birth forms, the shop's cart/checkout UI; **App** `BirthDetailsForm`.

---

## 3. Client resources and where each one goes

Every report section below names its source. Nothing from these files may be
dropped when a section is built; where a file is a *spec* (the matching sample),
every block in it must appear in our PDF.

| Resource | Used for |
| --- | --- |
| `01-Kundli-and-Rashi/Matchmaking/matching-pdf-english.pdf` (`_extracted/matchmaking-sample-report.txt`, 24 pp) | **Spec for the Milan PDF**: basic details; side-by-side astro details (varna, vashya, yoni, gan, nadi, sign lord, nakshatra + lord, yog, karan, tithi, yunja, tatva, name alphabet, paya); both planetary positions; Lagna, Chalit, Moon charts for both; current dasha to 4 levels; both Vimshottari tables; Manglik by house and by aspect, per person, match result; "What is Ashtakoot" + 8-koota table; "What is Dashakoot" + 10-koota table; Vedha, Bhakut, Nadi dosha analysis; koota-wise relationship readings |
| `01-Kundli-and-Rashi/Horosoft Hindi Lan Demo Module 7.pdf` | Kundli PDF layout (already followed by the Kundli PDF) |
| `01-Kundli-and-Rashi/Kundli/*` (4 books, OCR in `_extracted/kundli-ocr`) | nakshatra/house interpretation text for Dhan Yog, Bhagya, Karz lenses |
| `01-Kundli-and-Rashi/Rashi-KP/*` | KP sub-lord timing (marriage, money events) where a lens uses KP |
| `05-Lal-Kitab-and-Varshphal/lal kitab for bopok.docx` + `LAL-KITAB-REMEDIES-CANON.md` (108 planet × house + 7 life-problem Mahaupay) | Lal Kitab report (built); remedies chapter of every lens; Karz Mukti uses the debt Mahaupay |
| `05-Lal-Kitab-and-Varshphal/ॐ श्री गणेशाय नमः.docx` → `SIDDH-JYOTISH-SUTRA-CANON.md`, engine `siddh_sutras.py` (rules 1–704) | money/expense sutras (e.g. rule 1, 12th-house Venus), lagna compendium, Gochar life-event triggers, Jupiter and Saturn transit sutras → Dhan Yog, Karz Mukti, Varshphal |
| `BNN-NAADI-CANON.md`, engine `bnn_natal_engine.py` | Marriage canon (29 FAQs) → Milan; Property & assets → Dhan Yog; transit triggers + retrograde karma → Varshphal |
| `04-Numerology/*` (NEW NUMRO, vedic numero) | Bhagyank, personal year number → Bhagya and Varshphal lucky factors |
| `03-Face-Reading-Samudrika`, `02-Palmistry`, `06-Vastu`, `07-Tarot` | not used by these reports |

---

## 4. Customer journey

1. **Catalogue** — Web `/reports`, App `reports` tab under Tools; cards with
   title, one-line promise, real price and MRP (MRP shown only if set and
   higher), languages, rating from verified buyers only.
2. **Product page** — what's inside (6 chapters), sample pages (real renders
   of a demo chart), how it works, delivery time, FAQ, reviews.
3. **Details form, before payment** — for: myself / someone else; name,
   gender, date, time (or "I don't know": time set to 12:00 and the PDF says
   so on its cover and in every time-sensitive chapter), place through
   `BirthPlaceField` (geocoded, IANA zone; no default city), partner block for
   Milan, language (en/bn/hi), email (prefilled from the account). Signed-in
   users can pick a saved profile.
4. **Review & pay** — server-side price, optional coupon, Razorpay. The amount
   is always read from our catalogue, never from the client.
5. **Status** — "Preparing your report" with live state (queued / building /
   ready), safe to close; the app and email notify when ready.
6. **Delivery** — My Reports (web + app) with download; email with a link
   (and the PDF attached when under 8 MB).
7. **If it fails** — two attempts; then an automatic full refund and an email.

Login: required at payment (orders, downloads and refunds hang off the
account; our auth already supports email OTP and Google, so this is one step).

---

## 5. Backend design

### 5.1 Models (new)

`ReportProduct` (collection `report_products`, admin-managed)

- `slug` (unique), `template` (`kundli` | `lal_kitab` | `milan` | `varshphal` | `dhan_yog` | `karz_mukti` | `bhagya`)
- `title`, `subtitle`, `whats_inside[]`, `faq[]` — each `{en, bn, hi}`
- `price_paise`, `mrp_paise | null` (validated: `mrp > price` or null)
- `languages[]`, `input` (`single` | `couple`), `delivery_minutes_sla`
- `cover_image_url`, `sample_pages[]`, `active`, `sort`, timestamps

`ReportOrder` (collection `report_orders`)

- `order_number` (human, unique), `user_id`, `product_slug`,
  `product_snapshot` (title, template, price at purchase)
- `inputs` — validated birth details (person + optional partner), each with
  lat/lon, `timezone_name`, `time_known`; `language`; `email`
- money: `amount_paise`, `coupon_code`, `discount_paise`,
  `razorpay_order_id` (unique sparse), `razorpay_payment_id`, `paid_at`
- state (§5.2), `job_id`, `attempts`, `error_code`
- file: `file_public_id` (Cloudinary, authenticated), `file_bytes`,
  `delivered_at`, `email_sent_at`
- refund: `refund_id`, `refund_status`, `refunded_at`
- indexes: `user_id + created_at`, `status + updated_at`, `razorpay_order_id`

### 5.2 Order states

```text
created ──pay──▶ paid ──queue──▶ generating ──▶ ready (delivered)
   │                                 │
   └─ expired (unpaid 30 min)        └─ failed ×2 ──▶ refund_pending ──▶ refunded
```

Every transition is a conditional update (`status == expected`), so the
browser callback, the webhook and a restart can race safely.

### 5.3 Payment

- `POST /reports/orders` validates inputs and creates the Razorpay order with
  `notes.purpose = "report_order"`.
- `POST /reports/orders/{id}/verify` checks the HMAC, fetches the payment from
  Razorpay, compares amount and currency, marks `paid`, queues the job.
- Webhook: a new branch in `payments._dispatch`, beside shop and puja, does
  the same; whichever arrives first wins, the other is a no-op.
- A reconcile task picks up orders stuck in `created` with a captured payment.

### 5.4 Generation

- The job runner gets a template registry: `template → build(inputs, lang) -> bytes`.
  `kundli` and `lal_kitab` call the existing builders; new templates add one
  builder each. No coins are charged (already paid).
- Concurrency stays 1 on the t4g.small; queue position and ETA come from the
  queue.
- Output is uploaded to Cloudinary as `type=authenticated`, `resource_type=raw`;
  downloads go through `GET /reports/orders/{id}/download`, which checks the
  owner and streams or redirects to a short-lived signed URL.

### 5.5 Delivery, refund, email

- On ready: email with the download link (attachment when < 8 MB), realtime
  event to the user's socket, push in the app.
- After `MAX_ATTEMPTS` failures: `payment.refund(full)`, state
  `refund_pending → refunded` on Razorpay's `refund.processed` webhook, email.

### 5.6 Admin

Products: create/edit/translate, price and MRP, activate, sort, sample pages.
Orders: search, state, inputs, regenerate, resend email, refund. Dashboard:
sales per product, failure rate, average build time.

### 5.7 Safety

- Inputs validated server-side (date ranges, coordinates, zone name, partner
  required for couple products); place must be geocoded.
- Rate limits on order creation; one unpaid order per user + product + inputs
  (idempotency key).
- Birth details are personal data: only the owner and admins see them;
  retention rule to be set with the client.
- Sentry on every failure; structured logs with order numbers.

---

## 6. New report templates

### 6.1 Kundli Milan (Phase 1)

Chapters, in the order of the client's sample (§3), plus what buyers expect:

1. Cover, basic details of both
2. Astrological details side by side (all 15 avakahada rows of the sample)
3. Planetary positions, Lagna, Chalit and Moon charts, both
4. Current dasha (4 levels) and Vimshottari tables, both
5. Manglik: by house, by aspect, per person, match result and cancellations
6. Ashtakoot: what it is, 8-koota table, score, verdict band
7. Dashakoot: what it is, 10-koota table, score
8. Vedha, Bhakut, Nadi, Rajju dosha analysis with cancellations
9. Relationship readings per koota (sample's last section) + BNN marriage canon
10. Marriage timing windows (dasha + Jupiter/Saturn double transit) and Navamsa
11. Money, family and children compatibility (2nd, 4th, 5th, 11th)
12. Remedies (Lal Kitab canon + classical), and the method used

### 6.2 Varshphal (Phase 2)

Year chart (Tajika Year Lord as already chosen, Muntha, Sahams); Mudda dasha
month by month (**new code**: Vimshottari compressed into one solar year);
monthly ratings from Mudda lord + transits; 9 dated periods; Saturn, Jupiter,
Rahu/Ketu ingress dates and Sade Sati status; health and family; Siddh transit
sutras; remedies, lucky day, colour, number (numerology personal year).

### 6.3 Dhan Yog (Phase 2)

Houses 2, 5, 9, 11 and their lords; Dhana, Lakshmi, Raja and Viparita yogas
and the poverty yogas that cancel them; money periods by dasha; Siddh money
sutras; BNN property canon; Lal Kitab money remedies.

### 6.4 Karz Mukti and Bhagya (Phase 3)

Karz: houses 6, 8, 12, Lal Kitab Debts (Pitri/Swa/Matri/... with symptoms),
debt-clearing dasha windows, debt Mahaupay. Bhagya: 9th house and lord,
Bhagyank, fortune yogas, lucky periods.

---

## 7. Phases

| Phase | Scope |
| --- | --- |
| **1** | Backend models, catalogue API, orders, Razorpay + webhook, job registry, Cloudinary storage, email, refund, admin products + orders; Web catalogue, product page, details form, checkout, status, My Reports; App same; products: **Accurate Kundli, Lal Kitab, Kundli Milan (new PDF), Varshphal 2027 (new PDF with Mudda dasha)** |
| **2** | Dhan Yog |
| **3** | Karz Mukti, Bhagya, WhatsApp delivery, astrologer-verified option, more languages |

Each phase ships only when: unit tests for every engine piece, an end-to-end
test with Razorpay test keys (pay → build → email → download → refund on
forced failure), the PDF checked in en/bn/hi, and a live check after
`deploy/aws/deploy.sh`.

---

## 8. Measures

Product page → paid conversion; p95 time paid → ready; failure and refund
rate; reports per buyer; buyers who then book a chat/call or buy from the shop.

---

## 9. Decisions

Settled 15 Dec 2026: **(1) rupees through Razorpay, one-time; (2) labelled
honestly as made by the Vedic engine; login required before payment; Varshphal
2027 moves into Phase 1.** Still open: 3–6 below (prices and MRP are entered
in admin by the client).

### Original questions

1. **Price in rupees (Razorpay) or coins?** Recommended: rupees, one-time;
   coins optional later.
2. **How the report is labelled.** Recommended: "Prepared by DivinLink's Vedic
   engine from your exact birth chart"; optional paid "astrologer verified"
   later, done by real astrologers on the platform.
3. **WhatsApp delivery** needs a paid WhatsApp Business API provider →
   Phase 3; Phase 1 is email + app.
4. **Prices and MRP** per product are set in admin by the client; MRP only if
   it is a price the product really sold at.
5. **Delivery promise:** a PDF takes ~1–3 minutes here; promise "within 30
   minutes" to leave room for a queue.
6. **Retention of birth details and PDFs** (suggest: keep while the account
   exists; delete on account deletion).
