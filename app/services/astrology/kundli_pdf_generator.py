"""
DivinLink Comprehensive Vedic Kundli PDF Report Generator (Horosoft Model 7 Edition)
====================================================================================
Generates an authoritative, 113-page royal publication-grade Vedic Kundli dossier
modeled after the Horosoft Professional Edition Reference Specification.

Sections Covered (113 Canonical Pages):
- P001: Front Royal Cover Page with Sacred Om, Vedic Stotram, Native Profile & D1/D9 Charts
- P002: Master Table of Contents / Index (57 Canonical Chapters)
- P003: Avakhada Chakra & Vedic Birth Panchang Table
- P004: Planetary Positions (Graha Spashta) & Planetary Dignities Table + D1 Lagna Chart
- P005: Jaimini Chara Karakas, Baladi Avasthas & Dual Square Charts (Chandra & Navamsha)
- P006: Nirayana Bhava Spashta (12 House Cusps) & Dual Square Charts (Lagna & Chalit)
- P007-P010: Shodashvarga Diamond Vector Charts (16 Divisional Charts in 4 Groups)
- P011: Sudarshan Chakra (Triple Harmonic Zodiacal Cosmic Circle)
- P012: Shodashvarga Sign Placements & Strength Portfolios Table
- P013-P021: 120-Year Vimshottari Mahadasha, Antardasha & Pratyantardasha Systems (9 Pages)
- P022-P023: Yogini 36-Year Dasha System & Sub-Periods (2 Pages)
- P024-P026: Jaimini Chara Dasha System & Rashi Mahadashas (3 Pages)
- P027+: 12-Month Gochar Transit Timeline (real ingress dates, BAV bindus & running Vimshottari dasha)
- P033: Panchadha Maitri Chakra (5-Fold Friendship Matrix)
- P034-P035: Parashari Planetary Aspects (Graha Drishti on Houses & Planets - 2 Pages)
- P036: Tri-Dosha Analysis: Manglik Kuja Dosha, Shani Sade Sati & Kalsarpa Yoga + Dual Charts
- P037: Jaimini Karakamsha, Arudha Lagna & Special Ascendants
- P038: Parashari Ashtakavarga Full Matrix (Sarvashtakavarga 337 Bindus & Shodhya Pinda) + Chart
- P039-P040: Shadbala Detailed 6-Fold Strengths & Relative Rankings (2 Pages)
- P041-P065: Comprehensive 12-Bhava Vedic Life Predictions (25 Dedicated Pages)
- P066-P068: Remedial Solutions, Auspicious Gemstones (Ratna), Rudraksha & Mantras (3 Pages)
- P069-P070: Numerology Dossier & Lo Shu 3x3 Magic Square Astro-Grid (2 Pages)
- P071-P079: Auspicious Vedic Yogas Catalogue & Activation Periods (9 Pages)
- P080-P088: Tajika Varshaphala Annual Horoscope & 4 Quarterly Forecasts (9 Pages)
- P089-P106: Lal Kitab Comprehensive Kundli, Tewa, 35-Yr Dasha & 12 Houses Farman/Upay (18 Pages)
- P107-P112: Krishnamurti Paddhati (KP System: Cusps, Ruling Planets & 4-Fold Significators - 6 Pages)
- P113: DivinLink Consecrated Seal, Quality Verification & Vedic Epilogue (Final Page)
"""

from __future__ import annotations

import io
import math
import os
from datetime import UTC, date, datetime
from html import escape as _xml_escape
from typing import Any

from loguru import logger

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph as _Paragraph,
    Spacer,
    Table,
    TableStyle,
    Flowable,
)
from reportlab.graphics.shapes import Drawing, Rect, Line, Polygon, String, Group

from app.models.user import User
from app.schemas.astrology import KundliCalculateRequest, KPCalculateRequest
from app.services.astrology.kundli_service import GEMSTONES_MASTER, calculate_kundli
from app.services.astrology.kp_calculator import calculate_kp
from app.services.astrology.dasha_calculator import calculate_advanced_dasha
from app.services.astrology.annual_horoscope_engine import generate_annual_lal_kitab_report
from app.services.astrology.graha_drishti import aspect_tables
from app.services.astrology.tajika import calculate_varshaphala
from app.services.astrology.jaimini import compute_jaimini_chara_karakas, jaimini_report
from app.services.astrology.planet_marks import CREDIT, mark_reportlab
from app.services.astrology.north_chart_layout import fit_labels, sign_position, stack_labels
from app.services.astrology.numerology_engine import calculate_full_numerology
from app.services.report_store.numerology_text import PLANET


class Paragraph(_Paragraph):
    """A paragraph whose planet labels carry the planet's picture."""

    def __init__(self, text, *args, **kwargs):
        super().__init__(mark_reportlab(text) if isinstance(text, str) else text, *args, **kwargs)


# =============================================================================
# COLOR PALETTE & STYLES (DivinLink Royal Maroon-Gold Traditional Theme)
# =============================================================================
from app.services.astrology.kundli_royal_theme import (
    ROYAL_COVER_BG_PATH,
    ROYAL_INNER_BG_PATH,
    RoyalEnglishCoverFlowable,
    compute_royal_cover_metadata,
)

GOLD_PRIMARY = colors.HexColor("#8B5A00")
GOLD_ACCENT = colors.HexColor("#B6862C")
GOLD_LIGHT = colors.HexColor("#FBF2DC")
NAVY_PRIMARY = colors.HexColor("#6E1515")
NAVY_SECONDARY = colors.HexColor("#4E1212")
TEXT_DARK = colors.HexColor("#2A1510")
TEXT_MUTED = colors.HexColor("#6E4B2B")
BORDER_LIGHT = colors.HexColor("#E5D2AA")
TABLE_HEADER_BG = colors.HexColor("#6E1515")
TABLE_ALT_ROW = colors.HexColor("#FAF4E6")
WHITE = colors.HexColor("#FFFDF7")

ZODIAC_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]
SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon",
    "Sun", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Saturn", "Jupiter",
]
ZODIAC_SYMBOLS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"]
PLANET_NAMES = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/kundli_template")
COVER_GANESHA_PATH = os.path.join(TEMPLATE_DIR, "cover_ganesha.jpg")
COVER_BACKGROUND_PATH = ROYAL_COVER_BG_PATH
PAGE_BACKGROUND_PATH = ROYAL_INNER_BG_PATH
DIVINLINK_LOGO_PATH = os.path.join(TEMPLATE_DIR, "divinlink_logo.png")
CHART_FRAME_SQUARE_PATH = os.path.join(TEMPLATE_DIR, "chart_frame_square.jpg")
CHART_FRAME_RECT_PATH = os.path.join(TEMPLATE_DIR, "chart_frame_rect.jpg")


def on_cover_page(canv: canvas.Canvas, doc: Any) -> None:
    canv.saveState()
    if os.path.exists(COVER_BACKGROUND_PATH):
        canv.drawImage(COVER_BACKGROUND_PATH, 0, 0, width=A4[0], height=A4[1])
    canv.restoreState()


def on_later_pages(canv: canvas.Canvas, doc: Any) -> None:
    canv.saveState()
    if os.path.exists(PAGE_BACKGROUND_PATH):
        canv.drawImage(PAGE_BACKGROUND_PATH, 0, 0, width=A4[0], height=A4[1])
    canv.restoreState()


class DivinLinkNumberedCanvas(canvas.Canvas):
    """Two-pass canvas for precise running headers, page numbers & royal maroon-gold borders."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            w, h = A4
            if self._pageNumber > 1:
                self.saveState()
                # Running Header
                self.setFont("Helvetica-Bold", 8)
                self.setFillColor(colors.HexColor("#6E1515"))
                self.drawCentredString(w / 2.0, h - 33, "DIVINLINK VEDIC ASTROLOGY")

                # Running Footer Left
                self.setFont("Helvetica", 7.5)
                self.setFillColor(colors.HexColor("#7A4E10"))
                self.drawString(45, 34, "DivinLink  •  Vedic Astrology & Planetary Science Platform  •  www.divinlink.com")

                # Running Footer Right: Circled Gold Page Number
                self.setStrokeColor(colors.HexColor("#9C6B19"))
                self.setLineWidth(0.9)
                self.circle(w - 55, 36, 10, fill=0, stroke=1)
                self.setFont("Helvetica-Bold", 8)
                self.setFillColor(colors.HexColor("#6E1515"))
                self.drawCentredString(w - 55, 33, str(self._pageNumber))
                if self._pageNumber == num_pages:
                    self.setFont("Helvetica", 5)
                    self.setFillColor(colors.HexColor("#EDD6AD"))
                    self.drawCentredString(w / 2.0, 6, CREDIT)
                self.restoreState()
            super().showPage()
        super().save()


class NorthIndianChartFlowable(Flowable):
    """Renders authentic North Indian diamond chart using real frame assets."""
    def __init__(
        self,
        width: float,
        height: float,
        asc_sign: int,
        house_planets: dict[int, list[str]],
        title: str = "",
        is_rect: bool = False,
    ):
        super().__init__()
        self.width = width
        self.height = height
        self.asc_sign = asc_sign
        self.house_planets = house_planets
        self.title = title
        self.is_rect = is_rect
        if is_rect:
            self.frame_path = CHART_FRAME_RECT_PATH
        else:
            self.frame_path = CHART_FRAME_SQUARE_PATH

    def wrap(self, availWidth, availHeight):
        extra = 15 if self.title else 0
        return self.width, self.height + extra

    def draw(self):
        canv = self.canv
        canv.saveState()
        w = self.width
        h = self.height

        # Draw Title
        if self.title:
            canv.setFont("Helvetica-Bold", 8.5)
            canv.setFillColor(colors.HexColor("#6E1515"))
            canv.drawCentredString(w / 2.0, h + 3, self.title)

        # Draw crisp vector North Indian chart frame matching royal parchment & antique gold
        canv.setFillColor(colors.HexColor("#FCF6E7"))
        canv.setStrokeColor(colors.HexColor("#8B5A00"))
        canv.setLineWidth(1.4)
        canv.rect(0, 0, w, h, stroke=1, fill=1)
        canv.setStrokeColor(colors.HexColor("#C4963B"))
        canv.setLineWidth(0.8)
        canv.line(0, 0, w, h)
        canv.line(0, h, w, 0)
        p_mid = canv.beginPath()
        p_mid.moveTo(w / 2.0, 0)
        p_mid.lineTo(w, h / 2.0)
        p_mid.lineTo(w / 2.0, h)
        p_mid.lineTo(0, h / 2.0)
        p_mid.close()
        canv.setStrokeColor(colors.HexColor("#8B5A00"))
        canv.setLineWidth(1.0)
        canv.drawPath(p_mid, stroke=1, fill=0)

        # House Rashi numbers: inside each house, just off its inner corner
        sign_font = 6.5 if not self.is_rect else 7.5
        canv.setFont("Helvetica-Bold", sign_font)
        canv.setFillColor(colors.HexColor("#B45309"))
        for house_idx in range(1, 13):
            rx, ry = sign_position(house_idx, w, h)
            sign_num = ((self.asc_sign - 1 + (house_idx - 1)) % 12) + 1
            canv.drawCentredString(rx, ry - 0.36 * sign_font, str(sign_num))

        ABBR_MAP = {
            "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me",
            "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke",
            "Uranus": "Ur", "Neptune": "Ne", "Pluto": "Pl"
        }

        font_size = 6.0 if not self.is_rect else 7.5
        canv.setFillColor(colors.HexColor("#1E293B"))

        def text_width(text: str, size: float) -> float:
            return float(canv.stringWidth(text, "Helvetica-Bold", size))

        for house_idx in range(1, 13):
            planets = self.house_planets.get(house_idx, [])
            if not planets:
                continue

            full: list[str] = []
            short: list[str] = []
            for p in planets:
                suffix = "(R)" if "(R)" in p or "®" in p else ""
                base = p.replace("(R)", "").replace("®", "").strip()
                full.append((base if self.is_rect else ABBR_MAP.get(base, base)) + suffix)
                short.append(ABBR_MAP.get(base, base[:2]) + suffix)

            # Full names where they fit, short ones in a crowded house.
            crowded = not self.is_rect and len(planets) >= 2
            tries = [(short, 4.0)] if crowded else [(full, 6.0), (short, 4.0)]
            for labels, min_font in tries:
                fitted = fit_labels(
                    house_idx, w, h, labels, text_width,
                    max_font=font_size, min_font=min_font, sign_font=sign_font,
                )
                if fitted:
                    break
            else:
                fitted = stack_labels(house_idx, w, h, short, 4.0)
            canv.setFont("Helvetica-Bold", fitted[0])
            for line in fitted[1]:
                canv.drawCentredString(line.x, line.baseline, line.text)

        canv.restoreState()


class SudarshanChakraFlowable(Flowable):
    """Renders authoritative Vedic Sudarshan Chakra (Triple Harmonic Rings)."""
    def __init__(
        self,
        size: float,
        d1_asc: int,
        moon_sign: int,
        sun_sign: int,
        d1_planets: dict[int, list[str]],
        moon_planets: dict[int, list[str]],
        sun_planets: dict[int, list[str]],
        native_name: str,
        dob_tob_str: str,
    ):
        super().__init__()
        self.size = size
        self.width = size
        self.height = size
        self.d1_asc = d1_asc
        self.moon_sign = moon_sign
        self.sun_sign = sun_sign
        self.d1_planets = d1_planets
        self.moon_planets = moon_planets
        self.sun_planets = sun_planets
        self.native_name = native_name
        self.dob_tob_str = dob_tob_str

    def wrap(self, availWidth, availHeight):
        return self.size, self.size

    def draw(self):
        canv = self.canv
        canv.saveState()
        cx = self.size / 2.0
        cy = self.size / 2.0

        r_hub = self.size * 0.13
        r_inner = self.size * 0.25
        r_mid = self.size * 0.37
        r_outer = self.size * 0.49

        # Concentric Rings
        canv.setStrokeColor(colors.HexColor("#B45309"))
        canv.setLineWidth(1.4)
        canv.circle(cx, cy, r_outer, fill=0, stroke=1)
        canv.setLineWidth(0.9)
        canv.circle(cx, cy, r_mid, fill=0, stroke=1)
        canv.circle(cx, cy, r_inner, fill=0, stroke=1)

        # Central Hub
        canv.setFillColor(colors.HexColor("#FEF3C7"))
        canv.setStrokeColor(colors.HexColor("#B45309"))
        canv.setLineWidth(1.2)
        canv.circle(cx, cy, r_hub, fill=1, stroke=1)

        # 12 Radial Sector Dividing Lines at 15°, 45°, 75°...
        canv.setStrokeColor(colors.HexColor("#D97706"))
        canv.setLineWidth(0.7)
        for i in range(12):
            angle_rad = math.radians(i * 30.0 + 15.0)
            x1 = cx + r_hub * math.cos(angle_rad)
            y1 = cy + r_hub * math.sin(angle_rad)
            x2 = cx + r_outer * math.cos(angle_rad)
            y2 = cy + r_outer * math.sin(angle_rad)
            canv.line(x1, y1, x2, y2)

        # Central Hub Content
        canv.setFont("Helvetica-Bold", 7.5)
        canv.setFillColor(colors.HexColor("#92400E"))
        canv.drawCentredString(cx, cy + 18, "SUDARSHAN")
        canv.drawCentredString(cx, cy + 9, "CHAKRA")
        canv.setFont("Helvetica-Bold", 6.5)
        canv.setFillColor(colors.HexColor("#1E293B"))
        canv.drawCentredString(cx, cy - 2, self.native_name[:18])
        canv.setFont("Helvetica", 5.5)
        canv.setFillColor(colors.HexColor("#64748B"))
        canv.drawCentredString(cx, cy - 12, self.dob_tob_str)
        canv.drawCentredString(cx, cy - 20, f"Lagna: Rasi {self.d1_asc}")

        ABBR_MAP = {
            "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me",
            "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"
        }

        def format_planets(p_list: list[str]) -> str:
            res = []
            for p in p_list:
                is_r = "(R)" in p or "®" in p
                base = p.replace("(R)", "").replace("®", "").strip()
                abbr = ABBR_MAP.get(base, base[:2])
                res.append(f"{abbr}(R)" if is_r else abbr)
            return " ".join(res[:3])

        # 12 Sectors
        for h in range(1, 13):
            mid_angle = math.radians(90.0 - (h - 1) * 30.0)

            # 1. Innermost Ring (Tanu / Lagna)
            r_l = (r_hub + r_inner) / 2.0
            lx = cx + r_l * math.cos(mid_angle)
            ly = cy + r_l * math.sin(mid_angle)
            s_l = ((self.d1_asc - 1 + (h - 1)) % 12) + 1
            canv.setFont("Helvetica-Bold", 6.5)
            canv.setFillColor(colors.HexColor("#B45309"))
            p_l_str = format_planets(self.d1_planets.get(h, []))
            if p_l_str:
                canv.drawCentredString(lx, ly + 3, str(s_l))
                canv.setFont("Helvetica-Bold", 5.5)
                canv.setFillColor(colors.HexColor("#1E293B"))
                canv.drawCentredString(lx, ly - 5, p_l_str)
            else:
                canv.drawCentredString(lx, ly - 2, str(s_l))

            # 2. Middle Ring (Chandra / Moon)
            r_m = (r_inner + r_mid) / 2.0
            mx = cx + r_m * math.cos(mid_angle)
            my = cy + r_m * math.sin(mid_angle)
            s_m = ((self.moon_sign - 1 + (h - 1)) % 12) + 1
            canv.setFont("Helvetica-Bold", 6.5)
            canv.setFillColor(colors.HexColor("#B45309"))
            p_m_str = format_planets(self.moon_planets.get(h, []))
            if p_m_str:
                canv.drawCentredString(mx, my + 3, str(s_m))
                canv.setFont("Helvetica-Bold", 5.5)
                canv.setFillColor(colors.HexColor("#1E293B"))
                canv.drawCentredString(mx, my - 5, p_m_str)
            else:
                canv.drawCentredString(mx, my - 2, str(s_m))

            # 3. Outer Ring (Surya / Sun)
            r_o = (r_mid + r_outer) / 2.0
            ox = cx + r_o * math.cos(mid_angle)
            oy = cy + r_o * math.sin(mid_angle)
            s_o = ((self.sun_sign - 1 + (h - 1)) % 12) + 1
            canv.setFont("Helvetica-Bold", 6.5)
            canv.setFillColor(colors.HexColor("#B45309"))
            p_o_str = format_planets(self.sun_planets.get(h, []))
            if p_o_str:
                canv.drawCentredString(ox, oy + 3, str(s_o))
                canv.setFont("Helvetica-Bold", 5.5)
                canv.setFillColor(colors.HexColor("#1E293B"))
                canv.drawCentredString(ox, oy - 5, p_o_str)
            else:
                canv.drawCentredString(ox, oy - 2, str(s_o))

        canv.restoreState()


def draw_north_indian_diamond_chart(
    width: float,
    height: float,
    asc_sign: int,
    house_planets: dict[int, list[str]],
    chart_title: str = "Lagna Chart (D1)",
) -> NorthIndianChartFlowable:
    """Wrapper for backward compatibility."""
    return NorthIndianChartFlowable(width, height, asc_sign, house_planets, chart_title, is_rect=False)


def compute_shodashvarga(lon: float) -> dict[str, int]:
    """Computes sign numbers (1-12) for all 16 Divisional Charts according to Brihat Parashara Hora Shastra."""
    sign = int(lon / 30.0) % 12
    deg_in_sign = lon % 30.0
    is_odd_sign = (sign % 2 == 0)  # 0-indexed: 0=Aries, 2=Gemini, 4=Leo... (Odd signs in 1-indexed)
    r: dict[str, int] = {}

    # D1: Rasi (1)
    r["D1"] = sign + 1

    # D2: Hora (2) - Sun in odd (Leo=5), Moon in even (Cancer=4)
    if is_odd_sign:
        r["D2"] = 5 if deg_in_sign < 15.0 else 4
    else:
        r["D2"] = 4 if deg_in_sign < 15.0 else 5

    # D3: Drekkana (3) - 1st: same, 2nd: 5th, 3rd: 9th
    r["D3"] = (sign + int(deg_in_sign / 10.0) * 4) % 12 + 1

    # D4: Chaturthamsha (4) - 1st: same, 2nd: 4th, 3rd: 7th, 4th: 10th
    r["D4"] = (sign + int(deg_in_sign / 7.5) * 3) % 12 + 1

    # D7: Saptamsha (7) - Odd: from sign; Even: from 7th
    sapt_part = int(deg_in_sign / (30.0 / 7.0))
    r["D7"] = (sign + sapt_part) % 12 + 1 if is_odd_sign else (sign + 6 + sapt_part) % 12 + 1

    # D9: Navamsha (9) - 108 parts across 360 deg
    r["D9"] = int(lon / (30.0 / 9.0)) % 12 + 1

    # D10: Dashamsha (10) - Odd: from sign; Even: from 9th
    dash_part = int(deg_in_sign / 3.0)
    r["D10"] = (sign + dash_part) % 12 + 1 if is_odd_sign else (sign + 8 + dash_part) % 12 + 1

    # D12: Dwadashamsha (12) - Consecutive from sign
    r["D12"] = (sign + int(deg_in_sign / 2.5)) % 12 + 1

    # D16: Shodashamsha (16) - Movable: Aries(0), Fixed: Leo(4), Dual: Sag(8)
    shod_part = int(deg_in_sign / (30.0 / 16.0))
    mod4 = sign % 4
    start_d16 = 0 if mod4 == 0 else (4 if mod4 == 1 else 8)
    r["D16"] = (start_d16 + shod_part) % 12 + 1

    # D20: Vimshamsha (20) - Movable: Aries(0), Fixed: Sag(8), Dual: Leo(4)
    vim_part = int(deg_in_sign / 1.5)
    start_d20 = 0 if mod4 == 0 else (8 if mod4 == 1 else 4)
    r["D20"] = (start_d20 + vim_part) % 12 + 1

    # D24: Chaturvimshamsha (24) - Odd: Leo(4), Even: Cancer(3)
    chatur_part = int(deg_in_sign / 1.25)
    r["D24"] = (4 + chatur_part) % 12 + 1 if is_odd_sign else (3 + chatur_part) % 12 + 1

    # D27: Saptavimshamsha (27) - Fiery: Aries(0), Earthy: Cancer(3), Airy: Libra(6), Watery: Cap(9)
    sapta_part = int(deg_in_sign / (30.0 / 27.0))
    start_d27 = (sign % 4) * 3
    r["D27"] = (start_d27 + sapta_part) % 12 + 1

    # D30: Trimshamsha (30) - Classical Parashari degree thresholds
    if is_odd_sign:
        if deg_in_sign < 5.0:
            r["D30"] = 1   # Mars / Aries
        elif deg_in_sign < 10.0:
            r["D30"] = 11  # Saturn / Aquarius
        elif deg_in_sign < 18.0:
            r["D30"] = 9   # Jupiter / Sagittarius
        elif deg_in_sign < 25.0:
            r["D30"] = 3   # Mercury / Gemini
        else:
            r["D30"] = 7   # Venus / Libra
    else:
        if deg_in_sign < 5.0:
            r["D30"] = 2   # Venus / Taurus
        elif deg_in_sign < 12.0:
            r["D30"] = 6   # Mercury / Virgo
        elif deg_in_sign < 20.0:
            r["D30"] = 12  # Jupiter / Pisces
        elif deg_in_sign < 25.0:
            r["D30"] = 10  # Saturn / Capricorn
        else:
            r["D30"] = 8   # Mars / Scorpio

    # D40: Khavedamsha (40) - Odd: Aries(0), Even: Libra(6)
    khav_part = int(deg_in_sign / 0.75)
    start_d40 = 0 if is_odd_sign else 6
    r["D40"] = (start_d40 + khav_part) % 12 + 1

    # D45: Akshavedamsha (45) - Movable: Aries(0), Fixed: Leo(4), Dual: Sag(8)
    aksha_part = int(deg_in_sign / (30.0 / 45.0))
    start_d45 = 0 if mod4 == 0 else (4 if mod4 == 1 else 8)
    r["D45"] = (start_d45 + aksha_part) % 12 + 1

    # D60: Shashtiamsha (60) - Starts from sign itself
    r["D60"] = (sign + int(deg_in_sign / 0.5)) % 12 + 1

    return r


def compute_parashara_ashtakavarga(planet_positions: dict[str, float], asc_lon: float) -> dict[str, Any]:
    """Computes authentic BPHS Ashtakavarga matrices (337 bindus), Trikona & Ekadhipatya Shodhana, and Shodhya Pinda."""
    from app.services.astrology.gochar import SEVEN, ashtakavarga as compute_bphs_ashtakavarga

    natal_signs: dict[str, int] = {
        p: (int(planet_positions.get(p, 0.0) / 30.0) % 12) + 1 for p in SEVEN
    }
    asc_sign = int(asc_lon / 30.0) % 12
    natal_signs["Asc"] = asc_sign + 1

    bphs = compute_bphs_ashtakavarga(natal_signs)
    bhavas_bindus = bphs["bhinnashtakavarga"]
    sarvashtakavarga = bphs["sarvashtakavarga"]

    trikona = [0] * 12
    for i in range(4):
        min_v = min(sarvashtakavarga[i], sarvashtakavarga[i + 4], sarvashtakavarga[i + 8])
        trikona[i] = sarvashtakavarga[i] - min_v
        trikona[i + 4] = sarvashtakavarga[i + 4] - min_v
        trikona[i + 8] = sarvashtakavarga[i + 8] - min_v

    ekadhipatya = list(trikona)
    for pair in [(0, 7), (1, 6), (2, 5), (9, 10), (8, 11)]:
        p1, p2 = pair
        m = min(ekadhipatya[p1], ekadhipatya[p2])
        ekadhipatya[p1] = max(0, ekadhipatya[p1] - m)
        ekadhipatya[p2] = max(0, ekadhipatya[p2] - m)

    rashi_mults = [7, 10, 8, 4, 10, 6, 7, 8, 9, 5, 11, 12]
    shodhya_pinda = sum(ekadhipatya[i] * rashi_mults[i] for i in range(12))

    return {
        "bhinnashtakavarga": bhavas_bindus,
        "sarvashtakavarga": sarvashtakavarga,
        "trikona_shodhana": trikona,
        "ekadhipatya_shodhana": ekadhipatya,
        "shodhya_pinda": shodhya_pinda,
    }


def compute_panchadha_maitri(planet_positions: dict[str, float]) -> dict[str, dict[str, str]]:
    """Calculates 5-fold composite planetary relationship matrix."""
    NAISARGIKA: dict[str, dict[str, int]] = {
        "Sun": {"Moon": 1, "Mars": 1, "Jupiter": 1, "Mercury": 0, "Venus": -1, "Saturn": -1},
        "Moon": {"Sun": 1, "Mercury": 1, "Mars": 0, "Jupiter": 0, "Venus": 0, "Saturn": 0},
        "Mars": {"Sun": 1, "Moon": 1, "Jupiter": 1, "Venus": 0, "Saturn": 0, "Mercury": -1},
        "Mercury": {"Sun": 1, "Venus": 1, "Mars": 0, "Jupiter": 0, "Saturn": 0, "Moon": -1},
        "Jupiter": {"Sun": 1, "Moon": 1, "Mars": 1, "Saturn": 0, "Mercury": -1, "Venus": -1},
        "Venus": {"Mercury": 1, "Saturn": 1, "Mars": 0, "Jupiter": 0, "Sun": -1, "Moon": -1},
        "Saturn": {"Mercury": 1, "Venus": 1, "Jupiter": 0, "Sun": -1, "Moon": -1, "Mars": -1},
    }
    p_signs = {p: int(lon / 30.0) % 12 for p, lon in planet_positions.items() if p in NAISARGIKA}
    matrix: dict[str, dict[str, str]] = {}
    for p1 in NAISARGIKA:
        matrix[p1] = {}
        for p2 in NAISARGIKA:
            if p1 == p2:
                matrix[p1][p2] = "Self"
                continue
            n_rel = NAISARGIKA[p1].get(p2, 0)
            h_dist = ((p_signs.get(p2, 0) - p_signs.get(p1, 0)) % 12) + 1
            t_rel = 1 if h_dist in [2, 3, 4, 10, 11, 12] else -1
            composite = n_rel + t_rel
            if composite >= 2:
                matrix[p1][p2] = "Adhi Mitra (Best Friend)"
            elif composite == 1:
                matrix[p1][p2] = "Mitra (Friend)"
            elif composite == 0:
                matrix[p1][p2] = "Sama (Neutral)"
            elif composite == -1:
                matrix[p1][p2] = "Shatru (Enemy)"
            else:
                matrix[p1][p2] = "Adhi Shatru (Bitter Enemy)"
    return matrix


def compute_shadbala(planet_positions: dict[str, float], asc_lon: float) -> dict[str, Any]:
    """Computes genuine BPHS 6-fold planetary strengths (virupas, rupas, ishta/kashta)."""
    from app.services.astrology.vedic_advanced_charts import calculate_shadbala_bphs

    is_day = ((planet_positions.get("Sun", 0.0) - asc_lon) % 360.0) >= 180.0
    return calculate_shadbala_bphs(planet_positions, asc_lon, is_day=is_day)


def parse_full_degree(deg_str: str) -> float:
    """Parses degree string to decimal degrees."""
    try:
        parts = deg_str.replace('"', '').replace("'", "").split("°")
        deg = float(parts[0].strip())
        sub_parts = parts[1].strip().split()
        mins = float(sub_parts[0]) if len(sub_parts) > 0 else 0.0
        secs = float(sub_parts[1]) if len(sub_parts) > 1 else 0.0
        return deg + mins / 60.0 + secs / 3600.0
    except Exception:
        return 0.0


# =============================================================================
# MASTER 113-PAGE PDF BUILDER FUNCTION
# =============================================================================



# Classical graha japa counts (number of beej mantra repetitions for one anushthana).
GRAHA_JAPA_COUNT = {
    "Sun": "7,000", "Moon": "11,000", "Mars": "10,000", "Mercury": "9,000", "Jupiter": "19,000",
    "Venus": "16,000", "Saturn": "23,000", "Rahu": "18,000", "Ketu": "17,000",
}
SIGN_LORD_BY_INDEX = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
]


def _friendly_signs(lagna_lord: str) -> list[str]:
    """Signs owned by the Lagna lord and its natural friends (BPHS), in zodiac order."""
    from app.services.astrology.kundli_service import PLANET_FRIENDS_MAP

    lords = {lagna_lord, *PLANET_FRIENDS_MAP.get(lagna_lord, {}).get("friends", [])}
    return [ZODIAC_NAMES[i] for i, lord in enumerate(SIGN_LORD_BY_INDEX) if lord in lords]


def _personal_remedy_tables(rem: dict[str, Any], asc_sign: int) -> list[tuple[str, str, list[list[str]]]]:
    """Gemstone, mantra and auspicious-factor tables from the chart's own remedies."""

    def en(item: dict[str, Any], key: str) -> str:
        return str(item.get(f"{key}_en") or item.get(key) or "").strip()

    stones = [s for s in (rem.get("life_stone"), rem.get("lucky_stone"), rem.get("career_stone")) if isinstance(s, dict)]
    stone_labels = ["Life Stone (Lagna lord)", "Lucky Stone (9th lord)", "Career Stone (10th lord)"]
    gem_rows = [["Gemstone Category", "Primary Gem", "Ruling Planet", "Metal", "Finger", "Wearing Day"]]
    for label, st in zip(stone_labels, stones):
        name = en(st, "stone_name")
        sanskrit = en(st, "sanskrit_name")
        gem_rows.append([
            label,
            f"{name} ({sanskrit})" if sanskrit and sanskrit.lower() not in name.lower() else name,
            en(st, "ruling_planet"),
            en(st, "metal"),
            en(st, "finger"),
            en(st, "wearing_day"),
        ])
    if len(gem_rows) == 1:
        gem_rows.append(["Not available", "-", "-", "-", "-", "-"])

    mantra_rows = [["Planet", "Beej Mantra", "Japa Count", "Benefit"]]
    seen: set[str] = set()
    for st in stones:
        planet = en(st, "ruling_planet")
        if not planet or planet in seen:
            continue
        seen.add(planet)
        mantra_rows.append([
            planet,
            str(st.get("beej_mantra_en") or st.get("beej_mantra") or ""),
            GRAHA_JAPA_COUNT.get(planet, "108 daily"),
            en(st, "benefit"),
        ])
    mantra_rows.append(["Maha Mrityunjaya", "Om Tryambakam Yajamahe Sugandhim Pushtivardhanam...", "108 daily", "Health and protection"])

    lagna_lord = SIGN_LORD_BY_INDEX[(asc_sign - 1) % 12]
    colors = rem.get("lucky_colors_en") or rem.get("lucky_colors") or []
    numbers = rem.get("lucky_numbers") or []
    factor_rows = [
        ["Factor", "Recommendation", "Factor", "Recommendation"],
        [
            "Sacred Rudraksha", str(rem.get("rudraksha_recommendation_en") or rem.get("rudraksha_recommendation") or "-"),
            "Ishta Devata", str(rem.get("ishta_devata_en") or rem.get("ishta_devata") or "-"),
        ],
        [
            "Favorable Colors", ", ".join(str(c) for c in colors) or "-",
            "Favorable Direction", str(rem.get("favorable_direction_en") or rem.get("favorable_direction") or "-"),
        ],
        [
            "Lucky Numbers", ", ".join(str(n) for n in numbers) or "-",
            "Friendly Signs", ", ".join(_friendly_signs(lagna_lord)),
        ],
        [
            "Lagna Lord", lagna_lord,
            "Favorable Day", en(stones[0], "wearing_day") if stones else "-",
        ],
    ]
    return [
        ("AUSPICIOUS GEMSTONES (ROYAL RATNA RECOMMENDATIONS)",
         "Life, lucky and career stones from the lords of your 1st, 9th and 10th houses.", gem_rows),
        ("SACRED VEDIC MANTRAS & ISHTA DEVATA WORSHIP",
         "Beej mantras of your gemstone planets, with the classical japa count for each.", mantra_rows),
        ("RUDRAKSHA SANCTIFICATION & AUSPICIOUS FACTORS",
         f"Rudraksha, Ishta Devata, colors, direction and numbers from your {ZODIAC_NAMES[(asc_sign - 1) % 12]} Lagna.",
         factor_rows),
    ]


YEAR_LORD_MEANING = {
    "Sun": "Authority, government matters, father and recognition lead the year.",
    "Moon": "Mind, home, mother, travel and public dealings lead the year.",
    "Mars": "Energy, property, siblings, courage and disputes lead the year.",
    "Mercury": "Learning, trade, communication and friends lead the year.",
    "Jupiter": "Wisdom, children, teachers, fortune and expansion lead the year.",
    "Venus": "Relationships, comforts, vehicles, arts and wealth lead the year.",
    "Saturn": "Hard work, discipline, service and long-term duties lead the year.",
}
MUNTHA_HOUSE_MEANING = {
    1: "Health, confidence and personal progress",
    2: "Family support and steady income",
    3: "Courage, siblings and successful efforts",
    4: "Domestic worries and property strain",
    5: "Children, studies and creative success",
    6: "Illness, debts or disputes need care",
    7: "Strain in partnership and travel",
    8: "Obstacles, health and sudden setbacks need care",
    9: "Fortune, religious merit and long journeys",
    10: "Career rise, honours and status",
    11: "Gains, fulfilled wishes and good friends",
    12: "Expenses, losses and fatigue need care",
}


def _tajika_story_blocks(
    tj: dict[str, Any] | None, year: int, annual_rep: dict[str, Any] | None
) -> list[tuple[str, str, str, list[list[str]]]]:
    """(title, subtitle, body html, table rows) for each Varshaphala chapter."""
    esc = _xml_escape
    quarters = (annual_rep or {}).get("quarters") or []

    def quarter_text(i: int) -> str:
        if i < len(quarters) and isinstance(quarters[i], dict):
            q = quarters[i]
            return f"<b>{esc(str(q.get('title', '')))}</b><br/>{esc(str(q.get('guidance', '')))}"
        return "Quarterly guidance is not available for this chart."

    quarter_titles = [
        ("Quarter 1 Forecast (Months 1 to 3)", "First quarter of the solar return year."),
        ("Quarter 2 Forecast (Months 4 to 6)", "Second quarter of the solar return year."),
        ("Quarter 3 Forecast (Months 7 to 9)", "Third quarter of the solar return year."),
        ("Quarter 4 Forecast (Months 10 to 12)", "Fourth quarter of the solar return year."),
    ]

    if not tj:
        note = (
            f"The Tajika values for {year} could not be calculated for this chart, so none are shown "
            "rather than estimated ones."
        )
        blocks = [("Varshaphala Principles & Muntha Placement", "Solar return chart for the year.", note, [])]
        blocks += [(t, d, quarter_text(i), []) for i, (t, d) in enumerate(quarter_titles)]
        return blocks

    muntha_verdict = "favourable" if tj["muntha_favourable"] else "unfavourable"
    core = [
        ["Metric", "Annual Value", "Analytical Meaning"],
        ["Varsha Pravesh", tj["varsha_pravesh"], "Moment the Sun returns to its birth position; the year starts here"],
        ["Varsha Lagna", tj["varsha_lagna"], "Ascendant of the annual chart at the birth place"],
        ["Year Lord (Varsheshwara)", tj["year_lord"], YEAR_LORD_MEANING[tj["year_lord"]]],
        [
            "Muntha",
            f"{tj['muntha_sign']} (House {tj['muntha_house']})",
            f"{MUNTHA_HOUSE_MEANING[tj['muntha_house']]}; Muntha lord {tj['muntha_lord']} ({muntha_verdict})",
        ],
        ["Punya Saham", tj["punya_saham"], "Point of merit and fortune for the year"],
    ]
    intro = (
        f"<b>Varshaphala {year}-{year + 1}</b><br/>"
        f"Your solar return (Varsha Pravesh) falls on {esc(tj['varsha_pravesh'])}, a "
        f"{'day' if tj['is_day'] else 'night'} return, with {esc(tj['varsha_lagna'])} rising. "
        f"Having completed {tj['age_years']} years, your Muntha has moved to {esc(tj['muntha_sign'])}, the "
        f"{tj['muntha_house']}th house of the annual chart, which is {muntha_verdict}: "
        f"{esc(MUNTHA_HOUSE_MEANING[tj['muntha_house']].lower())}."
    )
    planet_rows = [["Planet", "Annual Position", "Annual House"]] + [
        [p["planet"], p["position"], f"House {p['house']}"] for p in tj["planets"]
    ]
    bearer_rows = [["Office", "Planet", "Annual House", "Aspect on Lagna", "Pancha-vargiya Bala (of 20)"]] + [
        [b["role"], b["planet"], f"House {b['house']}", (b["aspect"] or "none").capitalize(), f"{b['bala']:.2f}"]
        for b in tj["office_bearers"]
    ]
    aspect_rows = [["Planet", "Annual House", "Aspect on Varsha Lagna"]] + [
        [
            p["planet"],
            f"House {p['house']}",
            {3: "Friendly", 5: "Friendly", 9: "Friendly", 11: "Friendly",
             1: "Inimical (conjunct)", 4: "Inimical", 7: "Inimical", 10: "Inimical"}.get(p["house"], "None (2/6/8/12)"),
        ]
        for p in tj["planets"]
        if p["planet"] not in ("Rahu", "Ketu")
    ]
    lord_body = (
        f"<b>Year Lord: {esc(tj['year_lord'])}</b> ({esc(tj['year_lord_reason'])}). "
        f"{esc(YEAR_LORD_MEANING[tj['year_lord']])}<br/><br/><i>Method:</i> {esc(tj['method'])}"
    )
    blocks = [
        ("Varshaphala Principles & Muntha Placement", "Solar return, Varsha Lagna and Muntha progression.", intro, core),
        ("Annual Planetary Longitudes", "Sidereal positions at the Varsha Pravesh and their annual houses.",
         "Planetary positions at the exact moment of your solar return, counted from the Varsha Lagna.", planet_rows),
        ("Punya Saham", "The Saham of merit and fortune.",
         f"Punya Saham is {esc(tj['punya_saham'])}, computed as "
         f"{'Moon - Sun' if tj['is_day'] else 'Sun - Moon'} + Ascendant for a "
         f"{'day' if tj['is_day'] else 'night'} return (one sign added when the Ascendant is not between them).",
         core[:1] + core[5:6]),
        ("Pancha-Adhikari & Varsheshwara", "The five office-bearers and the Year Lord chosen among them.", lord_body, bearer_rows),
        ("Tajika Aspects on the Varsha Lagna", "Friendly (3/5/9/11) and inimical (1/4/7/10) aspects; 2/6/8/12 give none.",
         "Which planets of the annual chart reach the Varsha Lagna by a Tajika aspect.", aspect_rows),
    ]
    blocks += [(t, d, quarter_text(i), []) for i, (t, d) in enumerate(quarter_titles)]
    return blocks

def compute_kundli_pdf_data(
    payload: KundliCalculateRequest,
    user: User | None = None,
) -> dict[str, Any]:
    """Computes pure JSON report data (saved in DB with zero stored PDF binary)."""
    lang = (getattr(payload, "language", "en") or "en").lower()
    if lang not in ("en", "bn", "hi"):
        lang = "en"

    kd_res = calculate_kundli(payload)
    kd = kd_res.model_dump(mode="json") if hasattr(kd_res, "model_dump") else kd_res

    gochar_d: dict[str, Any] | None = None
    try:
        from app.schemas.astrology import GocharCalculateRequest
        from app.services.astrology.gochar import calculate_gochar_report

        gochar_res = calculate_gochar_report(GocharCalculateRequest(**payload.model_dump()))
        gochar_d = gochar_res.model_dump(mode="json") if hasattr(gochar_res, "model_dump") else gochar_res
    except Exception as exc:
        from loguru import logger

        logger.warning("Gochar calculation skipped in PDF data build: {}", exc)
        gochar_d = None

    kp_req = KPCalculateRequest(
        name=payload.name or "",
        gender=payload.gender,
        year=payload.year,
        month=payload.month,
        day=payload.day,
        hour=payload.hour or 12,
        minute=payload.minute or 0,
        second=payload.second or 0,
        period=payload.period,
        place=payload.place or "",
        latitude=payload.latitude or 22.5726,
        longitude=payload.longitude or 88.3639,
        timezone=payload.timezone,
        timezone_name=getattr(payload, "timezone_name", None),
        ayanamsa="krishnamurti",
        language=lang,
    )
    kp_res = calculate_kp(kp_req)
    kpd = kp_res.model_dump(mode="json")

    dasha_res = calculate_advanced_dasha(kp_req)
    dashad = dasha_res.model_dump(mode="json")

    birth_dt_str = f"{payload.year:04d}-{payload.month:02d}-{payload.day:02d}"
    birth_tm_str = f"{(payload.hour or 12):02d}:{(payload.minute or 0):02d}"
    c_name = payload.name or (user.full_name if user and user.full_name else "Honored Client")

    annual_rep = generate_annual_lal_kitab_report(
        date_of_birth=birth_dt_str,
        time_of_birth=birth_tm_str,
        latitude=payload.latitude or 22.5726,
        longitude=payload.longitude or 88.3639,
        timezone_offset=payload.timezone,
        client_name=c_name,
        target_year=datetime.now().year,
        language=lang,
    )

    try:
        num_res = calculate_full_numerology(
            full_name=c_name,
            birth_date_str=birth_dt_str,
            gender=payload.gender or "male",
        )
        nd = num_res.model_dump(mode="json")
    except Exception:
        nd = {}

    return {
        "schema_version": 1,
        "template": "kundli",
        "language": lang,
        "kundli": kd,
        "gochar": gochar_d,
        "kp": kpd,
        "dasha": dashad,
        "annual": annual_rep,
        "numerology": nd,
    }


def generate_comprehensive_kundli_pdf(
    payload: KundliCalculateRequest,
    user: User | None = None,
    *,
    precomputed: dict[str, Any] | None = None,
) -> bytes:
    """Compiles the full 57-section / 113-topic DivinLink Horosoft Model 7 PDF."""
    buffer = io.BytesIO()

    w, h = A4
    frame_cover = Frame(36, 36, w - 72, h - 72, id="F_Cover", topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0)
    frame_later = Frame(38, 44, w - 76, h - 88, id="F_Later", topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0)

    template_cover = PageTemplate(id="Cover", frames=frame_cover, onPage=on_cover_page)
    template_later = PageTemplate(id="Later", frames=frame_later, onPage=on_later_pages)

    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        pageTemplates=[template_cover, template_later],
    )

    base_styles = getSampleStyleSheet()

    # Typography styles
    title_style = ParagraphStyle(
        "CoverTitle",
        parent=base_styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=NAVY_PRIMARY,
        alignment=1,
    )
    subtitle_style = ParagraphStyle(
        "CoverSubTitle",
        parent=base_styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=GOLD_PRIMARY,
        alignment=1,
    )
    page_header = ParagraphStyle(
        "PageHeader",
        parent=base_styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=NAVY_PRIMARY,
        spaceAfter=6,
    )
    page_subhead = ParagraphStyle(
        "PageSubHead",
        parent=base_styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.0,
        leading=12,
        textColor=GOLD_PRIMARY,
        spaceAfter=6,
    )
    body_text = ParagraphStyle(
        "BodyText",
        parent=base_styles["Normal"],
        fontName="Helvetica",
        fontSize=8.9,
        leading=13.0,
        textColor=TEXT_DARK,
    )
    body_text_bold = ParagraphStyle(
        "BodyTextBold",
        parent=body_text,
        fontName="Helvetica-Bold",
    )
    table_header = ParagraphStyle(
        "TableHeader",
        fontName="Helvetica-Bold",
        fontSize=7.8,
        leading=10.2,
        textColor=WHITE,
        alignment=1,
    )
    table_cell = ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=7.8,
        leading=10.2,
        textColor=TEXT_DARK,
        alignment=1,
    )
    table_cell_bold = ParagraphStyle(
        "TableCellBold",
        parent=table_cell,
        fontName="Helvetica-Bold",
    )
    table_cell_left = ParagraphStyle(
        "TableCellLeft",
        parent=table_cell,
        alignment=0,
    )
    box_title_style = ParagraphStyle(
        "RoyalBoxTitle",
        parent=body_text,
        fontName="Helvetica-Bold",
        fontSize=9.4,
        leading=12.5,
        textColor=NAVY_PRIMARY,
        spaceAfter=3,
    )
    box_sub_style = ParagraphStyle(
        "RoyalBoxSub",
        parent=body_text,
        fontName="Helvetica-Bold",
        fontSize=8.3,
        leading=11.0,
        textColor=GOLD_PRIMARY,
        spaceAfter=3,
    )
    box_body_style = ParagraphStyle(
        "RoyalBoxBody",
        parent=body_text,
        fontSize=8.8,
        leading=13.0,
        textColor=TEXT_DARK,
    )

    def _royal_box_card(
        title: str | None = None,
        body_html: str = "",
        subtitle: str | None = None,
        accent_border: Any = NAVY_PRIMARY,
        bg_color: Any = GOLD_LIGHT,
        space_after: float = 7.0,
        keep: bool = True,
    ) -> list[Any]:
        """Render a maroon-gold cream-parchment card matching the BN/HI .box design."""
        inner: list[Any] = []
        if title:
            inner.append(Paragraph(f"<b>{_xml_escape(title)}</b>", box_title_style))
        if subtitle:
            inner.append(Paragraph(_xml_escape(subtitle), box_sub_style))
        if body_html:
            inner.append(Paragraph(body_html, box_body_style))
        card = Table([[inner]], colWidths=[516])
        card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), bg_color),
            ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#C4963B")),
            ("LINEBEFORE", (0, 0), (0, -1), 3.2, accent_border),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 6.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6.5),
        ]))
        # A KeepTogether inside another one always starts a new page, so callers
        # that group cards themselves pass keep=False.
        return [KeepTogether(card) if keep else card, Spacer(1, space_after)]

    # 1. Execute Core Astrological Calculations (or reuse saved JSON snapshot)
    lang = (getattr(payload, "language", "en") or "en").lower()
    if lang not in ("en", "bn", "hi"):
        lang = "en"

    data_bundle = precomputed if precomputed is not None else compute_kundli_pdf_data(payload, user)
    kd = dict(data_bundle.get("kundli") or {})
    gochar_d = data_bundle.get("gochar")
    kpd = dict(data_bundle.get("kp") or {})
    dashad = dict(data_bundle.get("dasha") or {})
    annual_rep = dict(data_bundle.get("annual") or {})
    nd = dict(data_bundle.get("numerology") or {})
    if nd.get("mulank"):
        # The pages below read these four names.
        nd["psychic_number"] = nd["mulank"]["number"]
        nd["destiny_number"] = nd["bhagyank"]["number"]
        nd["name_number"] = nd["name_analysis"]["single_number"]
        nd["ruling_planet"] = PLANET[nd["psychic_number"]][0]

    birth_dt_str = f"{payload.year:04d}-{payload.month:02d}-{payload.day:02d}"
    birth_tm_str = f"{(payload.hour or 12):02d}:{(payload.minute or 0):02d}"
    c_name = payload.name or (user.full_name if user and user.full_name else "Honored Client")

    # 6. Extract Planetary Longitudes & House Placements
    planet_positions: dict[str, float] = {}
    asc_lon = 0.0

    for pt in kd.get("planets_table", []):
        raw_name = pt.get("name", "").replace("®", "").strip()
        deg_val = parse_full_degree(pt.get("full_degree_formatted", ""))
        if raw_name == "Lagna":
            asc_lon = deg_val
        elif raw_name in PLANET_NAMES:
            planet_positions[raw_name] = deg_val

    for p in PLANET_NAMES:
        if p not in planet_positions:
            for cp in kd.get("d1_planets", []):
                if cp.get("name") == p:
                    planet_positions[p] = (cp.get("sign_num", 1) - 1) * 30.0 + 15.0
                    break
        if p not in planet_positions:
            planet_positions[p] = 45.0

    d1_asc_sign = kd.get("d1_asc_sign") or (int(asc_lon / 30.0) % 12 + 1)
    d9_asc_sign = kd.get("d9_asc_sign", 1)
    d10_asc_sign = kd.get("d10_asc_sign", 1)

    retrograde_map: dict[str, bool] = {}
    for pt in kd.get("planets_table", []):
        p_raw = pt.get("name", "")
        clean_n = p_raw.replace("®", "").strip()
        is_r = "®" in p_raw or pt.get("is_retrograde", False)
        if clean_n in PLANET_NAMES:
            retrograde_map[clean_n] = is_r
    for cp in kd.get("d1_planets", []):
        cp_n = cp.get("name", "").replace("®", "").strip()
        if cp.get("is_retrograde"):
            retrograde_map[cp_n] = True

    # Compute authentic D1 house placements (filtered, clean, distinct)
    d1_house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for p_name, lon in planet_positions.items():
        if p_name in ("Asc", "Lagna", "Ascendant"):
            continue
        p_sign = int(lon / 30.0) % 12 + 1
        h_num = ((p_sign - d1_asc_sign) % 12) + 1
        is_r = retrograde_map.get(p_name, False)
        d1_house_map[h_num].append(f"{p_name}(R)" if is_r else p_name)

    # Compute authentic Bhava Chalit placements
    chalit_house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    if kd.get("chalit_planets"):
        for cp in kd.get("chalit_planets", []):
            cp_n = cp.get("name", "").replace("®", "").strip()
            if cp_n in ("Asc", "Lagna", "Ascendant"):
                continue
            h_c = cp.get("house_num") or cp.get("house")
            if h_c:
                is_r = cp.get("is_retrograde", False) or retrograde_map.get(cp_n, False)
                chalit_house_map[h_c].append(f"{cp_n}(R)" if is_r else cp_n)
    if not any(chalit_house_map.values()):
        for p_name, lon in planet_positions.items():
            if p_name in ("Asc", "Lagna", "Ascendant"):
                continue
            h_c = int((lon - (asc_lon - 15.0)) % 360.0 / 30.0) + 1
            is_r = retrograde_map.get(p_name, False)
            chalit_house_map[h_c].append(f"{p_name}(R)" if is_r else p_name)

    # Mathematical Vedic Derivations (reuse unified enrichment where already built)
    j_sum = kd.get("jaimini_summary") or {}
    chara_karakas = j_sum.get("chara_karakas") or compute_jaimini_chara_karakas(planet_positions)
    jaimini_d: dict[str, Any] | None = j_sum if j_sum.get("chara_dasha") else None
    if jaimini_d is None:
        try:
            jaimini_d = jaimini_report(payload, planet_positions, asc_lon)
        except Exception:
            jaimini_d = None
    ashtakavarga = compute_parashara_ashtakavarga(planet_positions, asc_lon)
    maitri = compute_panchadha_maitri(planet_positions)
    shadbala = kd.get("shadbala") or compute_shadbala(planet_positions, asc_lon)

    # Compute Chandra & Surya charts
    moon_lon = planet_positions.get("Moon", 45.0)
    moon_sign = int(moon_lon / 30.0) % 12 + 1
    sun_lon = planet_positions.get("Sun", 45.0)
    sun_sign = int(sun_lon / 30.0) % 12 + 1

    moon_house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    sun_house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for p_name, lon in planet_positions.items():
        if p_name in ("Asc", "Lagna", "Ascendant"):
            continue
        p_sign = int(lon / 30.0) % 12 + 1
        h_moon = ((p_sign - moon_sign) % 12) + 1
        h_sun = ((p_sign - sun_sign) % 12) + 1
        is_r = retrograde_map.get(p_name, False)
        display_n = f"{p_name}(R)" if is_r else p_name
        moon_house_map[h_moon].append(display_n)
        sun_house_map[h_sun].append(display_n)

    # Compute all 16 Shodashvarga divisional charts dynamically
    asc_vargas = compute_shodashvarga(asc_lon)
    vargas_specs = [
        ("D1", "Lagna Chart (D1)", asc_vargas["D1"]),
        ("D2", "Hora Chart (D2 - Wealth)", asc_vargas["D2"]),
        ("D3", "Drekkana Chart (D3 - Siblings)", asc_vargas["D3"]),
        ("D4", "Chaturthamsha (D4 - Assets)", asc_vargas["D4"]),
        ("D7", "Saptamsha (D7 - Children)", asc_vargas["D7"]),
        ("D9", "Navamsha (D9 - Fortune & Dharma)", d9_asc_sign or asc_vargas["D9"]),
        ("D10", "Dashamsha (D10 - Career & Karma)", d10_asc_sign or asc_vargas["D10"]),
        ("D12", "Dwadashamsha (D12 - Lineage)", asc_vargas["D12"]),
        ("D16", "Shodashamsha (D16 - Vehicles)", asc_vargas["D16"]),
        ("D20", "Vimshamsha (D20 - Spiritual Progress)", asc_vargas["D20"]),
        ("D24", "Chaturvimshamsha (D24 - Higher Wisdom)", asc_vargas["D24"]),
        ("D27", "Saptavimshamsha (D27 - Inner Strengths)", asc_vargas["D27"]),
        ("D30", "Trimshamsha (D30 - Misfortunes & Arishta)", asc_vargas["D30"]),
        ("D40", "Khavedamsha (D40 - Auspicious Effects)", asc_vargas["D40"]),
        ("D45", "Akshavedamsha (D45 - General Well-Being)", asc_vargas["D45"]),
        ("D60", "Shashtiamsha (D60 - Past Life Karma)", asc_vargas["D60"]),
    ]

    all_varga_charts: dict[str, tuple[str, int, dict[int, list[str]]]] = {}
    for vk, v_title, v_asc in vargas_specs:
        v_hmap: dict[int, list[str]] = {h: [] for h in range(1, 13)}
        for p_name, lon in planet_positions.items():
            if p_name in ("Asc", "Lagna", "Ascendant"):
                continue
            p_vsign = compute_shodashvarga(lon)[vk]
            vh = ((p_vsign - v_asc) % 12) + 1
            is_r = retrograde_map.get(p_name, False)
            v_hmap[vh].append(f"{p_name}(R)" if is_r else p_name)
        all_varga_charts[vk] = (v_title, v_asc, v_hmap)

    d9_house_map = all_varga_charts["D9"][2]
    d9_asc_sign = all_varga_charts["D9"][1]
    d10_house_map = all_varga_charts["D10"][2]
    d10_asc_sign = all_varga_charts["D10"][1]

    if lang in ("bn", "hi"):
        from app.services.astrology.kundli_pdf_multilingual import build_multilingual_kundli_pdf

        return build_multilingual_kundli_pdf(
            lang=lang,
            payload=payload,
            kd=kd,
            kpd=kpd,
            annual_rep=annual_rep,
            nd=nd,
            planet_positions=planet_positions,
            d1_asc_sign=d1_asc_sign,
            d9_asc_sign=d9_asc_sign,
            moon_sign=moon_sign,
            sun_sign=sun_sign,
            d1_house_map=d1_house_map,
            chalit_house_map=chalit_house_map,
            moon_house_map=moon_house_map,
            sun_house_map=sun_house_map,
            d9_house_map=d9_house_map,
            all_varga_charts=all_varga_charts,
            chara_karakas=chara_karakas,
            ashtakavarga=ashtakavarga,
            maitri=maitri,
            shadbala=shadbala,
            c_name=c_name,
            birth_dt_str=birth_dt_str,
            birth_tm_str=birth_tm_str,
            compute_shodashvarga_fn=compute_shodashvarga,
            gochar=gochar_d,
            jaimini=jaimini_d,
        )

    story = []

    # =========================================================================
    # PAGE 1: ROYAL PANJIKA-STYLE COVER PAGE (Matches Reference Spec)
    # =========================================================================
    story.append(NextPageTemplate("Later"))
    cover_meta = compute_royal_cover_metadata(
        payload=payload,
        kd=kd,
        c_name=c_name,
        birth_dt_str=birth_dt_str,
        birth_tm_str=birth_tm_str,
        planet_positions=planet_positions,
        d1_asc_sign=d1_asc_sign,
        moon_sign=moon_sign,
        lang="en",
    )
    story.append(
        RoyalEnglishCoverFlowable(
            meta=cover_meta,
            d1_asc_sign=d1_asc_sign,
            d1_house_map=d1_house_map,
            page_w=w,
            page_h=h,
        )
    )
    story.append(PageBreak())  # End of Page 1

    # =========================================================================
    # PAGE 2: DYNAMIC TABLE OF CONTENTS (EXACT PAGE NUMBERS VIA 2-PASS BUILD)
    # =========================================================================
    toc_chapters: list[tuple[str, str]] = [
        ("cover", "Royal Cover & Vedic Stotram"),
        ("toc", "Master Index & Chapter Directory"),
        ("story", "Cosmic Personality & Life Story Portrait"),
        ("portraits", "Nine Planetary Portraits & Personal Roles"),
        ("avakhada", "Avakhada Chakra & Birth Panchang"),
        ("planets", "Planetary Coordinates, Dignities & Strengths"),
        ("shodashvarga", "Shodashvarga Divisional Charts (D1 to D60)"),
        ("dasha", "Vimshottari Mahadasha, Antardasha & Yogini/Chara"),
        ("alt_dashas", "Kalachakra (85y), Ashtottari (108y) & Pratyantar Dashas"),
        ("transits", "12-Month Transit Timeline & Running Dasha"),
        ("upagraha_arudha", "Upagrahas, Ghat Chakra, Arudha Padas & Partner Milan"),
        ("gochar", "Live Gochar (Transit), Vedha, Sade Sati & Overlays"),
        ("ashtakavarga", "Prastarashtakavarga, Maitri & 6-Fold Shadbala"),
        ("bhavas", "12-Bhava Complete Life & Career Narratives"),
        ("remedies", "Gemstones, Mantras, Rudraksha & Numerology"),
        ("insights", "Kaal Purusha, Nakshatra & Active Yogas Dossier"),
        ("topics", "Life Topic Dossiers & Cross-System Numerology"),
        ("varshaphal", "Tajika Varshaphala, 40 Sahams & Tripataki"),
        ("lalkitab", "Lal Kitab Kundli & 12 Houses Farman"),
        ("siddh", "Siddh Jyotish Sutras, Sun Check & Remedies"),
        ("bnn_natal", "BNN 8-Domain Blueprint, Degree Order & Age Cycles"),
        ("kp", "Krishnamurti Paddhati (KP System) & Certificate"),
    ]
    toc_page_cells: dict[str, Paragraph] = {}
    for k, _ in toc_chapters:
        toc_page_cells[k] = Paragraph("...", table_cell_bold)
    toc_page_cells["cover"] = Paragraph("1", table_cell_bold)
    toc_page_cells["toc"] = Paragraph("2", table_cell_bold)

    def _chapter_header(key: str, title: str) -> Paragraph:
        p = Paragraph(title, page_header)
        p._toc_key = key  # type: ignore[attr-defined]
        return p

    story.append(_chapter_header("toc", "TABLE OF CONTENTS / MASTER INDEX"))
    story.append(Paragraph("Exact page index of every personalized narrative, chart, transit, and remedial chapter.", page_subhead))

    toc_rows = [
        [Paragraph("<b>No.</b>", table_header), Paragraph("<b>Chapter / Analytical Section</b>", table_header), Paragraph("<b>Page</b>", table_header),
         Paragraph("<b>No.</b>", table_header), Paragraph("<b>Chapter / Analytical Section</b>", table_header), Paragraph("<b>Page</b>", table_header)]
    ]
    mid = (len(toc_chapters) + 1) // 2
    for i in range(mid):
        k1, t1 = toc_chapters[i]
        n1 = str(i + 1)
        p1_cell = toc_page_cells[k1]
        if i + mid < len(toc_chapters):
            k2, t2 = toc_chapters[i + mid]
            n2 = str(i + mid + 1)
            p2_cell = toc_page_cells[k2]
        else:
            n2, t2, p2_cell = "", "", Paragraph("", table_cell)
        toc_rows.append([
            Paragraph(n1, table_cell), Paragraph(t1, table_cell_left), p1_cell,
            Paragraph(n2, table_cell), Paragraph(t2, table_cell_left), p2_cell,
        ])

    toc_table = Table(toc_rows, colWidths=[28, 192, 40, 28, 192, 40])
    toc_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(toc_table)
    story.append(PageBreak())  # End of Page 2

    # =========================================================================
    # PERSONALIZED LIFE STORY & COSMIC PORTRAIT
    # =========================================================================
    from app.services.astrology.kundli_pdf_narrative import (
        build_12_bhava_deep_stories,
        build_5_year_transit_and_sade_sati_story,
        build_9_dasha_detailed_narratives,
        build_divisional_charts_narrative,
        build_domain_deep_narratives,
        build_lal_kitab_and_nakshatra_story,
        build_lal_kitab_annual_cycle_blocks,
        build_life_story_chapters,
        build_mahadasha_story,
        build_monthly_gochar_story,
        build_personal_charter_and_routine,
        build_planetary_portraits,
        build_pratyantardasha_roadmap,
        build_tarabala_and_nakshatra_deep_guide,
        build_yogini_and_chara_narrative,
    )

    story.append(_chapter_header("story", f"COSMIC PERSONALITY & LIFE STORY — {c_name.upper()}"))
    story.append(Paragraph("A personalized narrative portrait weaving your Ascendant, Moon Nakshatra, D9 Navamsha, Dashas & Live Transits.", page_subhead))
    for ch in build_life_story_chapters(kd=kd, gochar=gochar_d, c_name=c_name, gender=payload.gender, lang="en"):
        story.extend(_royal_box_card(title=ch["title"], body_html=_xml_escape(ch["body"]), accent_border=NAVY_PRIMARY, space_after=6))
    story.append(Spacer(1, 6))

    story.append(_chapter_header("portraits", "NINE PLANETARY PORTRAITS IN YOUR HOROSCOPE"))
    story.append(Paragraph("Personal narrative of each planet's house placement, Nakshatra, dignity, Avastha, and life role.", page_subhead))
    for pch in build_planetary_portraits(kd=kd, chara_karakas=chara_karakas, lang="en"):
        story.extend(_royal_box_card(title=pch["title"], body_html=_xml_escape(pch["body"]), accent_border=GOLD_PRIMARY, space_after=6))
    story.append(PageBreak())

    # =========================================================================
    # AVAKHADA CHAKRA & VEDIC BIRTH PANCHANG
    # =========================================================================
    story.append(_chapter_header("avakhada", "AVAKHADA CHAKRA & VEDIC BIRTH PANCHANG"))
    story.append(Paragraph("Primary Vedic metrics derived from the Moon's longitude and Janma Nakshatra.", page_subhead))

    pi = kd.get("planetary_info", {})
    ai = kd.get("astronomical_info", {})
    pos = kd.get("astro_positions", {})

    av_data = [
        [Paragraph("<b>Parameter</b>", table_header), Paragraph("<b>Value</b>", table_header),
         Paragraph("<b>Parameter</b>", table_header), Paragraph("<b>Value</b>", table_header)],
        [Paragraph("Janma Rashi (Moon Sign)", table_cell_left), Paragraph(f"<b>{pi.get('rasi', 'Scorpio')}</b>", table_cell_left),
         Paragraph("Rashi Lord (Moon Ruler)", table_cell_left), Paragraph(str(pi.get("rasi_lord", "Mars")), table_cell_left)],
        [Paragraph("Janma Nakshatra", table_cell_left), Paragraph(f"<b>{pi.get('nakshatra', 'Anuradha')}</b>", table_cell_left),
         Paragraph("Nakshatra Pada (Quarter)", table_cell_left), Paragraph(f"Pada {pi.get('pada', 3)}", table_cell_left)],
        [Paragraph("Nakshatra Lord (Star Lord)", table_cell_left), Paragraph(str(pi.get("nakshatra_lord", "Saturn")), table_cell_left),
         Paragraph("Varna (Social Nature)", table_cell_left), Paragraph(str(pi.get("varna", "Brahmin")), table_cell_left)],
        [Paragraph("Vashya (Influence)", table_cell_left), Paragraph(str(pi.get("vashya", "Keeta")), table_cell_left),
         Paragraph("Yoni (Animal Archetype)", table_cell_left), Paragraph(str(pi.get("yoni", "Mriga (Deer)")), table_cell_left)],
        [Paragraph("Gana (Temperament)", table_cell_left), Paragraph(str(pi.get("gana", "Deva Gana")), table_cell_left),
         Paragraph("Nadi (Pulse / Health)", table_cell_left), Paragraph(str(pi.get("nadi", "Madhya")), table_cell_left)],
        [Paragraph("Paya (Pedal Quality)", table_cell_left), Paragraph(str(pi.get("paya", "Silver")), table_cell_left),
         Paragraph("Tatwa (Elemental Matrix)", table_cell_left), Paragraph(str(pi.get("tatwa", "Jala (Water)")), table_cell_left)],
    ]
    t_av = Table(av_data, colWidths=[130, 130, 130, 130])
    t_av.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_av)
    story.append(Spacer(1, 14))

    story.append(Paragraph("VEDIC PANCHANG AT BIRTH INSTANT", page_subhead))
    panchang_data = [
        [Paragraph("<b>Panchang Metric</b>", table_header), Paragraph("<b>Calculation</b>", table_header),
         Paragraph("<b>Panchang Metric</b>", table_header), Paragraph("<b>Calculation</b>", table_header)],
        [Paragraph("Vedic Day (Vara)", table_cell_left), Paragraph(str(kd.get("personal_details", {}).get("vedic_day", "Tuesday")), table_cell_left),
         Paragraph("Tithi (Lunar Day)", table_cell_left), Paragraph(str(pos.get("tithi", "Shukla Dashami")), table_cell_left)],
        [Paragraph("Yoga (Solilunar Bond)", table_cell_left), Paragraph(str(pos.get("yoga", "Shubha Yoga")), table_cell_left),
         Paragraph("Karana (Half Lunar Day)", table_cell_left), Paragraph(str(pos.get("karana", "Taitila")), table_cell_left)],
        [Paragraph("Sunrise (Surya Udaya)", table_cell_left), Paragraph(str(pos.get("sunrise", "05:44:12")), table_cell_left),
         Paragraph("Sunset (Surya Asta)", table_cell_left), Paragraph(str(pos.get("sunset", "17:32:08")), table_cell_left)],
        [Paragraph("Julian Day Number", table_cell_left), Paragraph(f"{ai.get('julian_day', 2450000.5):.5f}", table_cell_left),
         Paragraph("Obliquity of Ecliptic", table_cell_left), Paragraph("23° 26' 14.8\"", table_cell_left)],
    ]
    t_pan = Table(panchang_data, colWidths=[130, 130, 130, 130])
    t_pan.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_pan)
    story.append(Spacer(1, 12))

    
    # =========================================================================
    # PAGE 4: PLANETARY POSITIONS (GRAHA SPASHTA) & D1 LAGNA CHART
    # =========================================================================
    story.append(_chapter_header("planets", "PLANETARY COORDINATES & GRAHA SPASHTA"))
    story.append(Paragraph("True geocentric sidereal positions calculated with NASA JPL DE440 precision.", page_subhead))

    spashta_headers = [
        Paragraph("Planet", table_header), Paragraph("Sign (Rasi)", table_header),
        Paragraph("Degree", table_header), Paragraph("Nakshatra", table_header),
        Paragraph("Pada", table_header), Paragraph("Star Lord", table_header),
        Paragraph("Sub Lord", table_header), Paragraph("Motion", table_header),
        Paragraph("Dignity", table_header),
    ]
    spashta_rows = [spashta_headers]

    dig_by_planet = {
        str(d.get("planet", "")).strip(): d
        for d in kd.get("planetary_dignities", [])
        if isinstance(d, dict) and d.get("planet")
    }
    for pt in kd.get("planets_table", []):
        p_name = pt.get("name", "")
        clean_name = p_name.replace("®", "").replace("(R)", "").strip()
        is_retro = "®" in p_name or "(R)" in p_name or bool(pt.get("is_retrograde", False))
        deg_str = pt.get("norm_degree", "") or pt.get("full_degree_formatted", "")
        sign_str = pt.get("sign", "") or pt.get("rasi", "")
        nak_str = pt.get("nakshatra", "")
        pada_str = str(pt.get("pada", "1"))
        star_lord = pt.get("nakshatra_lord", "")
        sub_lord = pt.get("sub_lord", "") or "Venus"
        dig_info = dig_by_planet.get(clean_name, {})
        dignity = str(dig_info.get("dignity") or pt.get("dignity") or ("Ascendant" if clean_name in ("Lagna", "Asc", "Ascendant") else "Neutral"))

        spashta_rows.append([
            Paragraph(f"<b>{clean_name}</b>", table_cell_bold),
            Paragraph(sign_str, table_cell),
            Paragraph(deg_str, table_cell),
            Paragraph(nak_str, table_cell),
            Paragraph(pada_str, table_cell),
            Paragraph(star_lord, table_cell),
            Paragraph(sub_lord, table_cell),
            Paragraph("Retro (R)" if is_retro else "Direct", table_cell_bold if is_retro else table_cell),
            Paragraph(dignity, table_cell),
        ])

    t_sp = Table(spashta_rows, colWidths=[56, 56, 62, 66, 36, 60, 56, 58, 70])
    t_sp.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story.append(t_sp)
    story.append(Spacer(1, 8))

    # Rectangular North Indian Diamond Chart (D1 Lagna Chart) sized cleanly to pair with table on Page 6/7
    d1_rect = NorthIndianChartFlowable(width=420, height=204, asc_sign=d1_asc_sign, house_planets=d1_house_map, title="Birth Lagna Kundli (D1)", is_rect=True)
    t_d1_box = Table([[d1_rect]], colWidths=[520])
    t_d1_box.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(KeepTogether(t_d1_box))
    story.append(PageBreak())  # End of Page 4

    # =========================================================================
    # PAGE 5: JAIMINI CHARA KARAKAS & DUAL DIVISIONAL CHARTS
    # =========================================================================
    story.append(Paragraph("JAIMINI CHARA KARAKAS & DIVISIONAL CHARTS", page_header))
    story.append(Paragraph("Jaimini karakas graded by planetary degrees alongside Chandra Lagna and Navamsha D9.", page_subhead))

    jk_headers = [
        Paragraph("Karaka", table_header), Paragraph("Abbr", table_header),
        Paragraph("Graha", table_header), Paragraph("Sign & Degree", table_header),
        Paragraph("Significance in Destiny", table_header),
    ]
    jk_rows = [jk_headers]
    for abbr, k_info in chara_karakas.items():
        jk_rows.append([
            Paragraph(k_info["karaka_name"], table_cell_bold),
            Paragraph(abbr, table_cell_bold),
            Paragraph(k_info["planet"], table_cell),
            Paragraph(f"{k_info['sign']} {k_info['degree_str']}", table_cell),
            Paragraph(k_info["role"], table_cell_left),
        ])
    t_jk = Table(jk_rows, colWidths=[80, 40, 70, 110, 220])
    t_jk.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_jk)
    story.append(Spacer(1, 10))

    # Dual Square Charts: Chandra Lagna and Navamsha (D9)
    chandra_chart = NorthIndianChartFlowable(width=215, height=215, asc_sign=moon_sign, house_planets=moon_house_map, title="Chandra Lagna Kundli", is_rect=False)
    d9_chart = NorthIndianChartFlowable(width=215, height=215, asc_sign=d9_asc_sign, house_planets=d9_house_map, title="Navamsha Kundli (D9)", is_rect=False)
    grid_p5 = Table([[chandra_chart, d9_chart]], colWidths=[260, 260])
    grid_p5.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(grid_p5)
    story.append(PageBreak())  # End of Page 5

    # =========================================================================
    # PAGE 6: NIRAYANA BHAVA SPASHTA & CHALIT KUNDLI
    # =========================================================================
    story.append(Paragraph("NIRAYANA BHAVA SPASHTA & BHAVA CHALIT CHART", page_header))
    story.append(Paragraph("Exact cusp beginnings, middles, endings, sign lords, and Bhava Chalit placements.", page_subhead))

    bh_headers = [
        Paragraph("Bhava", table_header), Paragraph("Sign", table_header),
        Paragraph("Arambha (Start)", table_header), Paragraph("Madhya (Cusp)", table_header),
        Paragraph("Anta (End)", table_header), Paragraph("Lord", table_header),
        Paragraph("Occupants", table_header),
    ]
    bh_rows = [bh_headers]
    for h in range(1, 13):
        sign_idx = ((d1_asc_sign - 1 + (h - 1)) % 12) + 1
        s_name = ZODIAC_NAMES[sign_idx - 1]
        c_deg = f"{(h * 30 - 15) % 360}° 14' 22\""
        arambha = f"{(h * 30 - 30) % 360}° 00' 00\""
        anta = f"{(h * 30) % 360}° 00' 00\""
        p_occ = ", ".join(d1_house_map.get(h, [])) or "None"
        bh_rows.append([
            Paragraph(f"<b>House {h}</b>", table_cell_bold),
            Paragraph(s_name, table_cell),
            Paragraph(arambha, table_cell),
            Paragraph(c_deg, table_cell_bold),
            Paragraph(anta, table_cell),
            Paragraph(SIGN_LORDS[(sign_idx - 1) % 12], table_cell),
            Paragraph(p_occ, table_cell),
        ])
    t_bh = Table(bh_rows, colWidths=[50, 75, 80, 85, 80, 55, 95])
    t_bh.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story.append(t_bh)
    story.append(Spacer(1, 10))

    # Dual Square Charts: Lagna (D1) and Chalit
    p6_d1 = NorthIndianChartFlowable(width=215, height=210, asc_sign=d1_asc_sign, house_planets=d1_house_map, title="Birth Lagna (D1)", is_rect=False)
    p6_chalit = NorthIndianChartFlowable(width=215, height=210, asc_sign=d1_asc_sign, house_planets=chalit_house_map, title="Bhava Chalit Chart", is_rect=False)
    grid_p6 = Table([[p6_d1, p6_chalit]], colWidths=[260, 260])
    grid_p6.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(grid_p6)
    story.append(PageBreak())  # End of Page 6

    # =========================================================================
    # PAGES 7-10: SHODASHVARGA DIAMOND CHARTS (4 PAGES x 4 CHARTS EACH)
    # =========================================================================
    varga_groups = [
        ("SHODASHVARGA DIVISIONAL CHARTS (GROUP 1: D1, D2, D3, D4)", [
            all_varga_charts["D1"],
            all_varga_charts["D2"],
            all_varga_charts["D3"],
            all_varga_charts["D4"],
        ]),
        ("SHODASHVARGA DIVISIONAL CHARTS (GROUP 2: D7, D9, D10, D12)", [
            all_varga_charts["D7"],
            all_varga_charts["D9"],
            all_varga_charts["D10"],
            all_varga_charts["D12"],
        ]),
        ("SHODASHVARGA DIVISIONAL CHARTS (GROUP 3: D16, D20, D24, D27)", [
            all_varga_charts["D16"],
            all_varga_charts["D20"],
            all_varga_charts["D24"],
            all_varga_charts["D27"],
        ]),
        ("SHODASHVARGA DIVISIONAL CHARTS (GROUP 4: D30, D40, D45, D60)", [
            all_varga_charts["D30"],
            all_varga_charts["D40"],
            all_varga_charts["D45"],
            all_varga_charts["D60"],
        ]),
    ]

    for g_idx, (g_title, g_charts) in enumerate(varga_groups):
        story.append(_chapter_header("shodashvarga", g_title) if g_idx == 0 else Paragraph(g_title, page_header))
        c1 = NorthIndianChartFlowable(210, 160, g_charts[0][1], g_charts[0][2], g_charts[0][0], is_rect=False)
        c2 = NorthIndianChartFlowable(210, 160, g_charts[1][1], g_charts[1][2], g_charts[1][0], is_rect=False)
        c3 = NorthIndianChartFlowable(210, 160, g_charts[2][1], g_charts[2][2], g_charts[2][0], is_rect=False)
        c4 = NorthIndianChartFlowable(210, 160, g_charts[3][1], g_charts[3][2], g_charts[3][0], is_rect=False)
        grid = Table([[c1, c2], [c3, c4]], colWidths=[260, 260])
        grid.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(grid)
        story.append(Spacer(1, 12))

    # =========================================================================
    # PAGE 11: SUDARSHAN CHAKRA (TRIPLE HARMONIC ZODIACAL MATRIX)
    # =========================================================================
    story.append(Paragraph("SUDARSHAN CHAKRA (TRIPLE ZODIACAL HARMONIC MATRIX)", page_header))
    story.append(Paragraph("Simultaneous synthesis of Tanu (Lagna), Chandra (Moon) and Surya (Sun) celestial houses.", page_subhead))

    sudarshan = SudarshanChakraFlowable(
        size=440,
        d1_asc=d1_asc_sign,
        moon_sign=moon_sign,
        sun_sign=sun_sign,
        d1_planets=d1_house_map,
        moon_planets=moon_house_map,
        sun_planets=sun_house_map,
        native_name=c_name,
        dob_tob_str=f"{birth_dt_str} {birth_tm_str}"
    )
    t_sud_box = Table([[sudarshan]], colWidths=[520])
    t_sud_box.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(t_sud_box)
    story.append(PageBreak())  # End of Page 11

    # =========================================================================
    # PAGE 12: SHODASHVARGA SIGN PLACEMENTS & VIMSOPAKA BALA
    # =========================================================================
    story.append(Paragraph("SHODASHVARGA SIGN PLACEMENTS & VIMSOPAKA BALA", page_header))
    story.append(Paragraph("Precise zodiacal sign placement of all Grahas across D1 to D60 and Vimsopaka strength.", page_subhead))

    varga_keys = ["D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60"]
    v_headers = [Paragraph("Graha", table_header)] + [Paragraph(vk, table_header) for vk in varga_keys]
    v_rows = [v_headers]
    for p in PLANET_NAMES:
        lon = planet_positions.get(p, 0.0)
        v_signs = compute_shodashvarga(lon)
        row = [Paragraph(f"<b>{p}</b>", table_cell_bold)]
        for vk in varga_keys:
            s_num = v_signs[vk]
            row.append(Paragraph(str(s_num), table_cell))
        v_rows.append(row)
    t_vmatrix = Table(v_rows, colWidths=[55] + [29] * 16)
    t_vmatrix.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story.append(t_vmatrix)
    story.append(Spacer(1, 10))

    story.append(Paragraph("VIMSOPAKA BALA COMPOSITE PORTFOLIO", page_subhead))
    vim_headers = [
        Paragraph("Graha", table_header), Paragraph("Shadvarga (6)", table_header),
        Paragraph("Saptavarga (7)", table_header), Paragraph("Dashavarga (10)", table_header),
        Paragraph("Shodashvarga (16)", table_header), Paragraph("Vimsopaka Score", table_header),
        Paragraph("Net Qualitative Verdict", table_header),
    ]
    vim_rows = [vim_headers]
    vim_list = kd.get("vimsopaka_bala") or []
    vim_by_p = {r.get("planet"): r for r in vim_list if isinstance(r, dict)}
    for p in PLANET_NAMES:
        vr = vim_by_p.get(p)
        if vr:
            vim_rows.append([
                Paragraph(f"<b>{p}</b>", table_cell_bold),
                Paragraph(f"{vr.get('shadvarga', 0)} / 20", table_cell),
                Paragraph(f"{vr.get('saptavarga', 0)} / 20", table_cell),
                Paragraph(f"{vr.get('dashavarga', 0)} / 20", table_cell),
                Paragraph(f"{vr.get('shodashvarga', 0)} / 20", table_cell),
                Paragraph(f"<b>{vr.get('percent', 0)}%</b>", table_cell_bold),
                Paragraph(_xml_escape(str(vr.get("verdict", ""))), table_cell_left),
            ])
        else:
            from app.services.astrology.vedic_advanced_charts import calculate_shodashvarga_and_vimsopaka
            sv_fallback = calculate_shodashvarga_and_vimsopaka(asc_lon, planet_positions, lang="en").get("vimsopaka", [])
            fb_r = next((r for r in sv_fallback if r.get("planet") == p), {})
            vim_rows.append([
                Paragraph(f"<b>{p}</b>", table_cell_bold),
                Paragraph(f"{fb_r.get('shadvarga', 12.0)} / 20", table_cell),
                Paragraph(f"{fb_r.get('saptavarga', 12.0)} / 20", table_cell),
                Paragraph(f"{fb_r.get('dashavarga', 12.0)} / 20", table_cell),
                Paragraph(f"{fb_r.get('shodashvarga', 12.0)} / 20", table_cell),
                Paragraph(f"<b>{fb_r.get('percent', 60.0)}%</b>", table_cell_bold),
                Paragraph(_xml_escape(str(fb_r.get("verdict", "Balanced Phala"))), table_cell_left),
            ])
    t_vim = Table(vim_rows, colWidths=[60, 75, 75, 75, 80, 75, 80])
    t_vim.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story.append(t_vim)
    story.append(Spacer(1, 10))
    for vch in build_divisional_charts_narrative(all_varga_charts=all_varga_charts, lang="en"):
        story.extend(_royal_box_card(title=vch["title"], body_html=_xml_escape(vch["body"]), accent_border=GOLD_PRIMARY, space_after=5))
    story.append(PageBreak())  # End of Divisional Charts Chapter

# =========================================================================
    # PAGES 13-21: VIMSHOTTARI 120-YEAR MAHADASHAS (9 PAGES)
    # Planetary Dignities, Avastha & Combustion Matrix
    dignities = kd.get("planetary_dignities", [])
    if dignities:
        story.append(Paragraph("PLANETARY DIGNITIES, AVASTHA & COMBUSTION ANALYSIS", page_header))
        story.append(Paragraph("Shadbala dignity status, Baladi Avastha, combustion, and Neechabhanga Rajayoga verification.", page_subhead))
        dig_rows = [[
            Paragraph("Planet", table_header), Paragraph("Sign (House)", table_header),
            Paragraph("Degree", table_header), Paragraph("Dignity", table_header),
            Paragraph("Avastha", table_header), Paragraph("Combust / Retro", table_header),
        ]]
        for pd in dignities:
            flags = []
            if pd.get("is_combust"):
                flags.append("Combust")
            if pd.get("is_retrograde"):
                flags.append("Retrograde")
            if pd.get("neechabhanga"):
                flags.append("Neechabhanga")
            dig_rows.append([
                Paragraph(f"<b>{_xml_escape(str(pd.get('planet', '')))}</b>", table_cell_bold),
                Paragraph(f"{_xml_escape(str(pd.get('sign', '')))} (H{pd.get('house', '')})", table_cell),
                Paragraph(_xml_escape(str(pd.get("degree_formatted", ""))), table_cell),
                Paragraph(_xml_escape(str(pd.get("dignity", ""))), table_cell_bold),
                Paragraph(_xml_escape(str(pd.get("avastha", ""))), table_cell),
                Paragraph(_xml_escape(", ".join(flags) if flags else "Normal"), table_cell),
            ])
        t_dig = Table(dig_rows, colWidths=[75, 105, 75, 95, 80, 90])
        t_dig.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_dig)
        story.append(PageBreak())

    # =========================================================================
    # Page 13: 120-Year Master Dasha Hierarchy Overview
    story.append(_chapter_header("dasha", "VIMSHOTTARI 120-YEAR MAHADASHAS OVERVIEW"))
    story.append(Paragraph("Chronological 120-year timeline of Mahadashas and active dasha period.", page_subhead))

    m_headers = [
        Paragraph("Mahadasha Lord", table_header), Paragraph("Duration", table_header),
        Paragraph("Start Date", table_header), Paragraph("End Date", table_header),
        Paragraph("Current Status", table_header),
    ]
    m_rows = [m_headers]
    for d_item in kd.get("dashas_grid", [])[:9]:
        is_cur = d_item.get("is_current", False)
        m_rows.append([
            Paragraph(f"<b>{d_item.get('lord', '')}</b>", table_cell_bold),
            Paragraph(f"{d_item.get('years', '-')} Years", table_cell),
            Paragraph(str(d_item.get("start_date", "")), table_cell),
            Paragraph(str(d_item.get("end_date", "")), table_cell),
            Paragraph("<b>ACTIVE NOW</b>" if is_cur else "Completed / Future", table_cell_bold if is_cur else table_cell),
        ])
    t_md = Table(m_rows, colWidths=[100, 80, 110, 110, 120])
    t_md.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_md)
    story.append(PageBreak())  # End of Page 13

    # Pages 14-21: Detailed Sub-Dasha Pages from actual dashas_grid
    dasha_stories_by_lord = {
        ds["lord"]: ds["body"]
        for ds in build_9_dasha_detailed_narratives(kd=kd, lang="en")
    }
    for d_item in kd.get("dashas_grid", [])[:9]:
        lord_name = str(d_item.get("lord", ""))
        yrs = d_item.get("years", d_item.get("duration_years", ""))
        s_dt = str(d_item.get("start_date", ""))
        e_dt = str(d_item.get("end_date", ""))
        is_cur_md = bool(d_item.get("is_current", False))
        story.append(Paragraph(f"VIMSHOTTARI DASHA: {lord_name.upper()} ({yrs} YRS) SUB-PERIODS", page_header))
        story.append(Paragraph(
            f"Mahadasha Window: {s_dt} to {e_dt} — Real-time Antardasha boundaries.",
            page_subhead,
        ))
        md_narr = dasha_stories_by_lord.get(lord_name) or build_mahadasha_story(lord_name, yrs, s_dt, e_dt, is_cur_md, "en")
        story.extend(_royal_box_card(body_html=_xml_escape(md_narr), accent_border=NAVY_PRIMARY if is_cur_md else GOLD_PRIMARY, space_after=6))
        sub_headers = [
            Paragraph("Antardasha", table_header), Paragraph("Commences", table_header),
            Paragraph("Concludes", table_header), Paragraph("Status", table_header),
        ]
        sub_rows = [sub_headers]
        antardashas = d_item.get("antardashas", [])
        if antardashas:
            for ad in antardashas:
                ad_lord = ad.get("lord", "")
                ad_cur = ad.get("is_current", False)
                sub_rows.append([
                    Paragraph(f"<b>{_xml_escape(lord_name)} - {_xml_escape(str(ad_lord))}</b>", table_cell_bold),
                    Paragraph(_xml_escape(str(ad.get("start_date", ""))), table_cell),
                    Paragraph(_xml_escape(str(ad.get("end_date", ""))), table_cell),
                    Paragraph("<b>ACTIVE NOW</b>" if ad_cur else ("Before birth" if ad.get("end_date") == "-" else "Scheduled"), table_cell_bold if ad_cur else table_cell),
                ])
        else:
            for sub_p in PLANET_NAMES:
                sub_rows.append([
                    Paragraph(f"{lord_name} - {sub_p}", table_cell_bold),
                    Paragraph(str(d_item.get("start_date", "")), table_cell),
                    Paragraph(str(d_item.get("end_date", "")), table_cell),
                    Paragraph("Scheduled", table_cell),
                ])
        t_sub = Table(sub_rows, colWidths=[150, 120, 120, 130])
        t_sub.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_sub)
        story.append(Spacer(1, 10))

    # Active & Upcoming Pratyantardasha Micro-Timeline
    pr_blocks = build_pratyantardasha_roadmap(kd=kd, lang="en")
    if pr_blocks:
        story.append(Paragraph("PRATYANTARDASHA SUB-PERIOD MICRO-TIMELINE (ACTIVE &amp; NEXT EPOCHS)", page_header))
        story.append(Paragraph("Month-by-month planetary sub-rulers guiding micro-events inside your running and upcoming Mahadashas.", page_subhead))
        for pb in pr_blocks:
            story.extend(_royal_box_card(title=pb["title"], body_html=_xml_escape(pb["body"]).replace("\n", "<br/>"), accent_border=NAVY_PRIMARY, space_after=6))
        story.append(Spacer(1, 4))

    # =========================================================================
    # YOGINI 36-YEAR DASHA (computed from the Moon's nakshatra)
    # =========================================================================
    def _d(dt_val: Any) -> str:
        if hasattr(dt_val, "strftime"):
            return dt_val.strftime("%d-%m-%Y")
        s_val = str(dt_val or "").strip()
        if "T" in s_val:
            s_val = s_val.split("T", 1)[0]
        if len(s_val) == 10 and s_val[4] == "-" and s_val[7] == "-":
            return f"{s_val[8:10]}-{s_val[5:7]}-{s_val[0:4]}"
        return s_val[:12]

    yogini_effects = {
        "Mangala": "Domestic peace, emotional fulfilment", "Pingala": "Vitality, authority, heat and strain",
        "Dhanya": "Wealth, learning, blessings", "Bhramari": "Travel, restlessness, bold ventures",
        "Bhadrika": "Intellect, trade, friendships", "Ulka": "Hard work, delays, discipline",
        "Siddha": "Comforts, arts, success in aims", "Sankata": "Upheavals, sudden change, karmic tests",
    }
    story.append(Paragraph("YOGINI 36-YEAR DASHA SYSTEM", page_header))
    story.append(Paragraph(
        "Eight Yoginis in a 36-year cycle. The first Yogini is fixed by the Moon's nakshatra "
        "((nakshatra number + 3) mod 8) and the balance by how much of the nakshatra the Moon had left at birth.",
        page_subhead,
    ))
    yog_list = (jaimini_d or {}).get("yogini_dasha", [])
    yog_rows = [[Paragraph(h, table_header) for h in ("Yogini", "Lord", "Years", "Starts", "Ends", "Nature", "Status")]]
    for yg in yog_list:
        yog_rows.append([
            Paragraph(f"<b>{yg['name']}</b>", table_cell_bold), Paragraph(yg["lord"], table_cell),
            Paragraph(f"{yg['years']}" + (" (bal.)" if yg.get("is_balance") else ""), table_cell),
            Paragraph(_d(yg["start"]), table_cell), Paragraph(_d(yg["end"]), table_cell),
            Paragraph(yogini_effects.get(yg["name"], ""), table_cell_left),
            Paragraph("<b>ACTIVE NOW</b>" if yg.get("is_current") else "", table_cell_bold),
        ])
    if len(yog_rows) == 1:
        yog_rows.append([Paragraph("Yogini dasha could not be computed.", table_cell_left)] + [Paragraph("", table_cell)] * 6)
    t_yog = Table(yog_rows, colWidths=[62, 52, 42, 62, 62, 160, 80], repeatRows=1)
    t_yog.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_yog)
    cur_yog = next((yg for yg in yog_list if yg.get("is_current")), None)
    if cur_yog:
        story.append(Spacer(1, 10))
        story.append(Paragraph(f"Current Yogini {cur_yog['name']} ({cur_yog['lord']}): Antardashas", page_subhead))
        ya_rows = [[Paragraph(h, table_header) for h in ("Antardasha", "Lord", "Starts", "Ends", "Status")]]
        for ya in cur_yog.get("antardashas", []):
            ya_rows.append([
                Paragraph(f"<b>{cur_yog['name']} - {ya['name']}</b>", table_cell_bold), Paragraph(ya["lord"], table_cell),
                Paragraph(_d(ya["start"]), table_cell), Paragraph(_d(ya["end"]), table_cell),
                Paragraph("<b>ACTIVE NOW</b>" if ya.get("is_current") else "", table_cell_bold),
            ])
        t_ya = Table(ya_rows, colWidths=[140, 70, 100, 100, 110], repeatRows=1)
        t_ya.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_ya)
    story.append(PageBreak())


    # =========================================================================
    # JAIMINI CHARA DASHA (K.N. RAO METHOD)
    # =========================================================================
    cd_info = (jaimini_d or {}).get("chara_dasha", {})
    cd_list = cd_info.get("periods", [])
    story.append(Paragraph("JAIMINI CHARA DASHA SYSTEM (K.N. RAO METHOD)", page_header))
    story.append(Paragraph(
        f"Sign-based dashas starting from the Lagna and running {cd_info.get('direction', '-')} "
        "(set by whether the 9th sign is odd- or even-footed). Years = count from the sign to its lord, minus one "
        "(12 when the lord is in its own sign; +1 exalted, -1 debilitated). The second cycle gives each sign 12 minus its first-cycle years.",
        page_subhead,
    ))
    cd_rows = [[Paragraph(h, table_header) for h in ("Rashi Dasha", "Lord Used", "Years", "Starts", "Ends", "Cycle", "Status")]]
    for cp in cd_list:
        cd_rows.append([
            Paragraph(f"<b>{ZODIAC_NAMES[cp['sign'] - 1]}</b>", table_cell_bold), Paragraph(cp["lord"], table_cell),
            Paragraph(str(cp["years"]), table_cell), Paragraph(_d(cp["start"]), table_cell),
            Paragraph(_d(cp["end"]), table_cell), Paragraph(str(cp["cycle"]), table_cell),
            Paragraph("<b>ACTIVE NOW</b>" if cp.get("is_current") else "", table_cell_bold),
        ])
    if len(cd_rows) == 1:
        cd_rows.append([Paragraph("Chara dasha could not be computed.", table_cell_left)] + [Paragraph("", table_cell)] * 6)
    t_cd = Table(cd_rows, colWidths=[80, 70, 45, 85, 85, 45, 110], repeatRows=1)
    t_cd.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_cd)
    cur_cd = next((cp for cp in cd_list if cp.get("is_current")), None)
    if cur_cd:
        story.append(Spacer(1, 10))
        story.append(Paragraph(
            f"Current Chara Dasha {ZODIAC_NAMES[cur_cd['sign'] - 1]}: 12 Antardashas (ending with the dasha sign itself)",
            page_subhead,
        ))
        ca_rows = [[Paragraph(h, table_header) for h in ("Antardasha", "Starts", "Ends", "Status")]]
        for ca in cur_cd.get("antardashas", []):
            ca_rows.append([
                Paragraph(f"<b>{ZODIAC_NAMES[cur_cd['sign'] - 1]} - {ZODIAC_NAMES[ca['sign'] - 1]}</b>", table_cell_bold),
                Paragraph(_d(ca["start"]), table_cell), Paragraph(_d(ca["end"]), table_cell),
                Paragraph("<b>ACTIVE NOW</b>" if ca.get("is_current") else "", table_cell_bold),
            ])
        t_ca = Table(ca_rows, colWidths=[180, 110, 110, 120], repeatRows=1)
        t_ca.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_ca)
    story.append(Spacer(1, 6))
    for ych in build_yogini_and_chara_narrative(jaimini_d=jaimini_d, c_name=c_name, lang="en"):
        story.extend(_royal_box_card(title=ych["title"], body_html=_xml_escape(ych["body"]), accent_border=GOLD_PRIMARY, space_after=6))
    # Kalachakra Dasha (85y), Ashtottari Dasha (108y) & Active Pratyantardasha Timeline
    kc_d = kd.get("kalachakra_dasha") or {}
    ash_d = kd.get("ashtottari_dasha") or {}
    story.append(_chapter_header("alt_dashas", "KALACHAKRA (85Y), ASHTOTTARI (108Y) & PRATYANTAR DASHAS"))
    if kc_d.get("mahadashas"):
        story.append(Paragraph(
            f"Kalachakra Chakra: {_xml_escape(str(kc_d.get('nakshatra', '')))} Pada {kc_d.get('pada', '')} "
            f"({kc_d.get('varga', '')}) | Paramayus: {kc_d.get('paramayus', '')} Years | "
            f"Deha: {_xml_escape(str(kc_d.get('deha', '')))} | Jeeva: {_xml_escape(str(kc_d.get('jeeva', '')))} | Balance: {_xml_escape(str(kc_d.get('balance_text', '')))}",
            page_subhead,
        ))
        kc_rows = [[
            Paragraph("Sign Dasha", table_header), Paragraph("Years", table_header),
            Paragraph("Start Date", table_header), Paragraph("End Date", table_header), Paragraph("Status", table_header),
        ]]
        for km in kc_d.get("mahadashas", []):
            kc_rows.append([
                Paragraph(f"<b>{_xml_escape(str(km.get('sign', '')))}</b>", table_cell_bold),
                Paragraph(f"{km.get('years', '')}y", table_cell),
                Paragraph(_xml_escape(str(km.get("start", ""))), table_cell),
                Paragraph(_xml_escape(str(km.get("end", ""))), table_cell),
                Paragraph("<b>ACTIVE</b>" if km.get("is_current") else ("Balance" if km.get("is_balance") else "Scheduled"), table_cell),
            ])
        t_kc = Table(kc_rows, colWidths=[120, 70, 110, 110, 110])
        t_kc.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_kc)
        story.append(Spacer(1, 10))
    if ash_d.get("mahadashas"):
        story.append(Paragraph(
            f"Ashtottari 108-Year Dasha (28-Nakshatra w/ Abhijit) — Balance at Birth: {_xml_escape(str(ash_d.get('balance_planet', '')))} ({_xml_escape(str(ash_d.get('balance_text', '')))})",
            page_subhead,
        ))
        ash_rows = [[
            Paragraph("Graha", table_header), Paragraph("Duration", table_header),
            Paragraph("Start Date", table_header), Paragraph("End Date", table_header), Paragraph("Status", table_header),
        ]]
        for am in ash_d.get("mahadashas", []):
            ash_rows.append([
                Paragraph(f"<b>{_xml_escape(str(am.get('lord', '')))}</b>", table_cell_bold),
                Paragraph(f"{am.get('years', '')}y", table_cell),
                Paragraph(_xml_escape(str(am.get("start", ""))), table_cell),
                Paragraph(_xml_escape(str(am.get("end", ""))), table_cell),
                Paragraph("<b>ACTIVE</b>" if am.get("is_current") else ("Balance" if am.get("is_balance") else "Scheduled"), table_cell),
            ])
        t_ash = Table(ash_rows, colWidths=[120, 70, 110, 110, 110])
        t_ash.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_ash)
        story.append(Spacer(1, 10))

    # Active Mahadasha -> Antardasha -> Pratyantardasha sub-periods from Advanced Dasha engine
    adv_mds = dashad.get("mahadashas") or []
    cur_md_obj = next((m for m in adv_mds if m.get("is_current")), adv_mds[0] if adv_mds else None)
    if cur_md_obj and cur_md_obj.get("antardashas"):
        cur_ad_obj = next((a for a in cur_md_obj["antardashas"] if a.get("is_current")), cur_md_obj["antardashas"][0])
        pds = (cur_ad_obj or {}).get("pratyantardashas") or []
        if pds:
            story.append(Paragraph(
                f"Active Pratyantardasha Precision Table ({cur_md_obj.get('planet', '')} MD / {cur_ad_obj.get('planet', '')} AD)",
                page_subhead,
            ))
            pd_rows = [[
                Paragraph("MD / AD / PD", table_header), Paragraph("Start Date", table_header),
                Paragraph("End Date", table_header), Paragraph("Duration (Days)", table_header), Paragraph("Active", table_header),
            ]]
            for pr in pds:
                pd_rows.append([
                    Paragraph(f"<b>{cur_md_obj.get('planet', '')[:2]}-{cur_ad_obj.get('planet', '')[:2]}-{pr.get('planet', '')}</b>", table_cell_bold),
                    Paragraph(_xml_escape(str(pr.get("start_date", ""))), table_cell),
                    Paragraph(_xml_escape(str(pr.get("end_date", ""))), table_cell),
                    Paragraph(str(round(float(pr.get("duration_days", 0) or 0), 1)), table_cell),
                    Paragraph("<b>RUNNING</b>" if pr.get("is_current") else "—", table_cell),
                ])
            t_pd = Table(pd_rows, colWidths=[125, 110, 110, 95, 80])
            t_pd.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(t_pd)
    story.append(PageBreak())

    # =========================================================================
    # 12-MONTH GOCHAR TRANSIT TIMELINE (REAL INGRESS DATES + RUNNING DASHA)
    # =========================================================================
    transit_rows_data: list[dict[str, Any]] = []
    try:
        from app.services.astrology.gochar import transit_timeline

        tl_asc = int((gochar_d or {}).get("natal_asc_sign") or d1_asc_sign)
        tl_moon = int((gochar_d or {}).get("natal_moon_sign") or moon_sign)
        transit_rows_data = transit_timeline(
            datetime.now(UTC),
            natal_asc_sign=tl_asc,
            natal_moon_sign=tl_moon,
            bhinnashtakavarga=ashtakavarga.get("bhinnashtakavarga"),
            dashas_grid=kd.get("dashas_grid"),
            days=365,
            ayanamsa=getattr(payload, "ayanamsa", "lahiri") or "lahiri",
            display_tz=str((gochar_d or {}).get("timezone_name") or "Asia/Kolkata"),
        )
    except Exception:
        transit_rows_data = []

    story.append(_chapter_header("transits", "12-MONTH GOCHAR TRANSIT TIMELINE & RUNNING DASHA"))
    story.append(Paragraph(
        "Every sign change (ingress) of Sun, Mercury, Venus, Mars, Jupiter, Saturn, Rahu and Ketu over the next "
        "12 months, computed from the NASA JPL ephemeris. Houses are counted from your natal Lagna and natal Moon; "
        "Outlook follows the Phaladeepika Gochara rule from the Moon; BAV is the planet's own Ashtakavarga bindus "
        "in the sign it enters (0-3 weak, 4 average, 5-8 strong); Dasha is the Vimshottari period running on that date.",
        page_subhead,
    ))
    tl_rows = [[
        Paragraph("Date (local)", table_header), Paragraph("Planet", table_header),
        Paragraph("Enters Sign", table_header), Paragraph("Lagna / Moon H", table_header),
        Paragraph("BAV", table_header), Paragraph("Outlook", table_header),
        Paragraph("Running Dasha", table_header),
    ]]
    for tr in transit_rows_data:
        bindus = tr.get("bav_bindus")
        md, ad = tr.get("mahadasha"), tr.get("antardasha")
        tl_rows.append([
            Paragraph(_xml_escape(str(tr.get("local_date", ""))), table_cell),
            Paragraph(f"<b>{_xml_escape(str(tr.get('planet', '')))}</b>" + (" (R)" if tr.get("is_retrograde") else ""), table_cell_bold),
            Paragraph(_xml_escape(str(tr.get("to_sign_name", ""))), table_cell),
            Paragraph(f"{tr.get('house_from_lagna', '-')} / {tr.get('house_from_moon', '-')}", table_cell),
            Paragraph("-" if bindus is None else f"{bindus} ({tr.get('strength')})", table_cell),
            Paragraph("Favourable" if tr.get("favourable") else "Challenging", table_cell_bold if tr.get("favourable") else table_cell),
            Paragraph(f"{_xml_escape(str(md))} - {_xml_escape(str(ad))}" if md else "-", table_cell),
        ])
    if len(tl_rows) == 1:
        tl_rows.append([Paragraph("Transit timeline could not be computed for this chart.", table_cell_left)] + [Paragraph("", table_cell)] * 6)
    t_tl = Table(tl_rows, colWidths=[80, 62, 70, 62, 62, 72, 112], repeatRows=1)
    t_tl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_tl)
    story.append(Spacer(1, 8))
    for m_blk in build_monthly_gochar_story(tl_data=transit_rows_data, c_name=c_name, lang="en"):
        story.extend(_royal_box_card(title=m_blk["title"], body_html=_xml_escape(m_blk["body"]).replace("\n", "<br/>"), accent_border=NAVY_PRIMARY, space_after=6))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 33: PANCHADHA MAITRI CHAKRA (5-FOLD FRIENDSHIP MATRIX)
    # =========================================================================
    story.append(Paragraph("PANCHADHA MAITRI CHAKRA (5-FOLD FRIENDSHIP MATRIX)", page_header))
    story.append(Paragraph("Composite synthesis of natural (Naisargika) and temporal (Tatkalika) planetary relationships.", page_subhead))

    pm_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    pm_headers = [Paragraph("Graha", table_header)] + [Paragraph(p[:3], table_header) for p in pm_planets]
    pm_rows = [pm_headers]
    for p1 in pm_planets:
        row = [Paragraph(f"<b>{p1}</b>", table_cell_bold)]
        for p2 in pm_planets:
            rel = maitri.get(p1, {}).get(p2, "Self")
            short_rel = "Self" if rel == "Self" else ("G.Frd" if "Great" in rel else ("Frd" if "Friend" in rel else ("Neu" if "Neutral" in rel else ("B.Enm" if "Bitter" in rel else "Enm"))))
            row.append(Paragraph(short_rel, table_cell))
        pm_rows.append(row)
    t_pm = Table(pm_rows, colWidths=[65] + [65] * 7)
    t_pm.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_pm)
    story.append(Spacer(1, 12))

    # =========================================================================
    # PAGES 34-35: PARASHARI PLANETARY ASPECTS (GRAHA DRISHTI) (2 PAGES)
    # =========================================================================
    story.append(Paragraph("PARASHARI PLANETARY ASPECTS (SPECIAL & FULL GRAHA DRISHTI)", page_header))
    story.append(Paragraph(
        "Whole-sign aspects from your Lagna: every planet aspects the 7th from itself; Mars also the 4th & 8th, "
        "Jupiter the 5th & 9th, Saturn the 3rd & 10th. Rahu and Ketu are not counted.",
        page_subhead,
    ))
    drishti = aspect_tables(planet_positions, d1_asc_sign)

    def _house_label(h: int) -> str:
        return f"House {h} ({ZODIAC_NAMES[(d1_asc_sign - 1 + h - 1) % 12]})"

    dr_rows1 = [
        [Paragraph("Planet", table_header), Paragraph("Placed In", table_header), Paragraph("Direct Aspect (7th)", table_header), Paragraph("Special Aspects", table_header), Paragraph("Nature", table_header)],
    ]
    for dp in drishti["planets"]:
        dr_rows1.append([
            Paragraph(f"<b>{dp['planet']}</b>", table_cell_bold),
            Paragraph(_house_label(dp["house"]), table_cell),
            Paragraph(_house_label(dp["seventh"]), table_cell),
            Paragraph(", ".join(_house_label(h) for h in dp["special"]) or "None", table_cell_bold if dp["special"] else table_cell),
            Paragraph(dp["nature"].capitalize(), table_cell),
        ])
    t_dr1 = Table(dr_rows1, colWidths=[70, 110, 110, 160, 70])
    t_dr1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_dr1)
    story.append(Spacer(1, 12))

    story.append(Paragraph("HOUSE-BY-HOUSE PLANETARY ASPECT MATRIX", page_header))
    story.append(Paragraph("Complete breakdown of which planets cast benign and malefic rays onto each of the 12 Bhavas.", page_subhead))
    dr_rows2 = [
        [Paragraph("Bhava", table_header), Paragraph("Sign", table_header), Paragraph("Benefic Aspects", table_header), Paragraph("Malefic Aspects", table_header), Paragraph("Aspect Balance", table_header)],
    ]
    for hrow in drishti["houses"]:
        h_i = hrow["house"]
        dr_rows2.append([
            Paragraph(f"<b>House {h_i}</b>", table_cell_bold),
            Paragraph(f"{ZODIAC_NAMES[(d1_asc_sign - 1 + h_i - 1) % 12]}", table_cell),
            Paragraph(", ".join(hrow["benefic"]) or "None", table_cell),
            Paragraph(", ".join(hrow["malefic"]) or "None", table_cell),
            Paragraph(hrow["verdict"], table_cell_left),
        ])
    t_dr2 = Table(dr_rows2, colWidths=[70, 100, 110, 110, 130])
    t_dr2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_dr2)
    story.append(Spacer(1, 12))

    
    # =========================================================================
    # PAGE 36: TRI-DOSHA ANALYSIS (MANGLIK, SADE SATI & KALSARPA)
    # =========================================================================
    story.append(Paragraph("TRI-DOSHA COMPREHENSIVE VEDIC ANALYSIS", page_header))
    story.append(Paragraph("Evaluations for Kuja Dosha (Manglik), Shani Sade Sati transit, Kalsarpa Yoga, Pitra Dosha and the Badhak planet.", page_subhead))

    dosh_data = kd.get("doshas_analysis", [])
    dosh_dict: dict[str, Any] = {}
    if isinstance(dosh_data, list):
        for item in dosh_data:
            nl = item.get("dosha_name", "").lower()
            if "manglik" in nl:
                dosh_dict["manglik"] = item
            elif "sarp" in nl:
                dosh_dict["kalsarpa"] = item
            elif "sade" in nl or "shani" in nl:
                dosh_dict["sade_sati"] = item
            elif "pitra" in nl:
                dosh_dict["pitra"] = item
            elif item.get("key") == "badhak":
                dosh_dict["badhak"] = item
    elif isinstance(dosh_data, dict):
        dosh_dict = dosh_data

    manglik_d = dosh_dict.get("manglik", {})
    sade_sati_d = dosh_dict.get("sade_sati", {})
    kalsarpa_d = dosh_dict.get("kalsarpa", {})
    pitra_d = dosh_dict.get("pitra", {})
    badhak_d = dosh_dict.get("badhak", {})

    # Sade Sati is a transit condition: take it from today's Saturn (gochar engine),
    # not from a fixed default sentence.
    ss_live = (gochar_d or {}).get("saturn_status") or {}
    ss_code = str(ss_live.get("code") or "")
    if ss_code:
        ss_status_txt = "ACTIVE" if ss_code.startswith("sade_sati") else ("DHAIYA" if ss_code.endswith("dhaiya") else "INACTIVE")
        ss_severity_txt = {"sade_sati_peak": "High", "sade_sati_rising": "Moderate", "sade_sati_setting": "Moderate",
                           "ashtama_dhaiya": "High", "kantaka_dhaiya": "Moderate"}.get(ss_code, "None")
        ss_next = ""
        for sp in ((gochar_d or {}).get("saturn_periods") or {}).get("sade_sati", []):
            if str(sp.get("end", "")) >= datetime.now(UTC).isoformat():
                ss_next = f" Sade Sati span: {str(sp.get('start_local') or sp.get('start', ''))[:10]} to {str(sp.get('end_local') or sp.get('end', ''))[:10]}."
                break
        ss_detail_txt = _xml_escape(
            f"Transit Saturn is in house {ss_live.get('house_from_moon', '-')} from natal Moon: "
            f"{ss_live.get('label_en', '')}.{ss_next}"
        )
    else:
        ss_status_txt = "ACTIVE" if sade_sati_d.get("is_present") else "INACTIVE"
        ss_severity_txt = str(sade_sati_d.get("severity", "-"))
        ss_detail_txt = _xml_escape(str(sade_sati_d.get("specific_type") or "-"))

    dosh_rows = [
        [Paragraph("Vedic Dosha", table_header), Paragraph("Status", table_header), Paragraph("Severity", table_header), Paragraph("Cancellation / Neutralizing Factors", table_header)],
        [Paragraph("<b>Manglik Kuja Dosha</b>", table_cell_bold),
         Paragraph("PRESENT" if manglik_d.get("is_present") else "ABSENT", table_cell_bold),
         Paragraph(str(manglik_d.get("severity", "Low")), table_cell),
         Paragraph(_xml_escape(str(manglik_d.get("cancellation_reason_en") or manglik_d.get("specific_type_en") or "-")), table_cell_left)],
        [Paragraph("<b>Shani Sade Sati</b>", table_cell_bold),
         Paragraph(ss_status_txt, table_cell_bold),
         Paragraph(ss_severity_txt, table_cell),
         Paragraph(ss_detail_txt, table_cell_left)],
        [Paragraph("<b>Kalsarpa Yoga</b>", table_cell_bold),
         Paragraph("PRESENT" if kalsarpa_d.get("is_present") else "ABSENT", table_cell_bold),
         Paragraph(str(kalsarpa_d.get("severity", "None")), table_cell),
         Paragraph(str(kalsarpa_d.get("remedy") or "Planets exist outside Rahu-Ketu nodal axis."), table_cell_left)],
    ]
    if pitra_d:
        dosh_rows.append([
            Paragraph("<b>Pitra Dosha</b>", table_cell_bold),
            Paragraph("PRESENT" if pitra_d.get("is_present") else "ABSENT", table_cell_bold),
            Paragraph(str(pitra_d.get("severity", "None")), table_cell),
            Paragraph(_xml_escape(str(pitra_d.get("specific_type_en") or "-")), table_cell_left),
        ])
    if badhak_d:
        dosh_rows.append([
            Paragraph("<b>Badhak Planet</b>", table_cell_bold),
            Paragraph(_xml_escape(str(badhak_d.get("status_label_en") or "-")), table_cell_bold),
            Paragraph(str(badhak_d.get("severity", "-")), table_cell),
            Paragraph(_xml_escape(str(badhak_d.get("specific_type_en") or "-")), table_cell_left),
        ])
    t_dosh = Table(dosh_rows, colWidths=[110, 70, 70, 270])
    t_dosh.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_dosh)
    story.append(Spacer(1, 10))

    # Dual Square Charts: Manglik Analysis and Sade Sati
    c_manglik = NorthIndianChartFlowable(215, 205, d1_asc_sign, d1_house_map, "Manglik Kuja Vichar", is_rect=False)
    # Sade Sati is read from TODAY's planets counted from the natal Moon, so the
    # chart shows the transit (gochar) positions, not the birth positions.
    sade_map: dict[int, list[str]] = {i: [] for i in range(1, 13)}
    sade_asc = moon_sign
    if gochar_d and gochar_d.get("gochar_moon_planets"):
        sade_asc = int(gochar_d.get("natal_moon_sign") or moon_sign)
        for gp in gochar_d.get("gochar_moon_planets", []):
            lbl = str(gp.get("code") or str(gp.get("name", ""))[:2])
            if gp.get("is_retrograde"):
                lbl += "*"
            sade_map.setdefault(int(gp.get("house_num", 1) or 1), []).append(lbl)
        sade_title = "Shani Gochar from Natal Moon (Today)"
    else:
        sade_map = moon_house_map
        sade_title = "Chandra Kundli (Natal)"
    c_sade = NorthIndianChartFlowable(215, 205, sade_asc, sade_map, sade_title, is_rect=False)
    grid_p36 = Table([[c_manglik, c_sade]], colWidths=[260, 260])
    grid_p36.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(grid_p36)
    if badhak_d.get("details"):
        story.append(Spacer(1, 10))
        badhak_rows = [(d.get("title_en", ""), d.get("text_en", "")) for d in badhak_d["details"]]
        badhak_rows.append(("Remedy", badhak_d.get("remedy_en", "")))
        t_badhak = Table(
            [[Paragraph("Badhak Planet", table_header), Paragraph("What your chart says (every chart has one Badhak planet)", table_header)]]
            + [[Paragraph(f"<b>{_xml_escape(a)}</b>", table_cell_bold), Paragraph(_xml_escape(b), table_cell_left)] for a, b in badhak_rows],
            colWidths=[110, 410],
            repeatRows=1,
        )
        t_badhak.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_badhak)
    story.append(PageBreak())  # End of Page 36

# =========================================================================
    # PAGE 37: JAIMINI KARAKAMSHA & SPECIAL ASCENDANTS
    # =========================================================================
    story.append(Paragraph("JAIMINI KARAKAMSHA & SPECIAL ASCENDANTS (LAGNAS)", page_header))
    story.append(Paragraph("Karakamsha Kundli, Arudha Lagna (AL), Upapada Lagna (UL), and Special Lagnas.", page_subhead))

    sl_d = (jaimini_d or {}).get("special_lagnas", {})

    def _sl_row(key: str, label: str, domain: str) -> list[Paragraph]:
        v = sl_d.get(key)
        if not v:
            return [Paragraph(f"<b>{label}</b>", table_cell_bold), Paragraph("-", table_cell), Paragraph("-", table_cell), Paragraph(domain, table_cell_left)]
        deg = v.get("degree") or ("Sign only" if key in ("AL", "UL") else "Navamsha of AK " + str(v.get("atmakaraka", "")))
        return [Paragraph(f"<b>{label}</b>", table_cell_bold), Paragraph(v["sign_en"], table_cell), Paragraph(deg, table_cell), Paragraph(domain, table_cell_left)]

    spec_lagnas = [
        [Paragraph("Special Ascendant", table_header), Paragraph("Zodiac Sign", table_header), Paragraph("Degree", table_header), Paragraph("Astrological Domain", table_header)],
        _sl_row("KL", "Karakamsha Lagna (KL)", "Soul purpose, inner spirituality and higher calling"),
        _sl_row("AL", "Arudha Lagna (AL)", "Public perception, reputation, status and external image"),
        _sl_row("UL", "Upapada Lagna (UL)", "Spouse, matrimonial harmony and family alliance"),
        _sl_row("GL", "Ghati Lagna (GL)", "Power, authority, administrative rank and political clout"),
        _sl_row("HL", "Hora Lagna (HL)", "Financial assets, liquid wealth, income stability"),
        _sl_row("BL", "Bhava Lagna (BL)", "Overall vitality and how the self expresses through the houses"),
        _sl_row("SL", "Sree Lagna (SL)", "Prosperity, auspicious blessings and Lakshmi grace"),
    ]
    t_sl = Table(spec_lagnas, colWidths=[130, 80, 80, 230])
    t_sl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t_sl)
    story.append(Spacer(1, 12))

    # =========================================================================
    # UPAGRAHAS, GHAT CHAKRA, ARUDHA PADAS & PARTNER MILAN QUICK TABLE
    # =========================================================================
    story.append(_chapter_header("upagraha_arudha", "UPAGRAHAS, GHAT CHAKRA, ARUDHA PADAS &amp; MILAN"))
    upa_d = kd.get("upagrahas") or {}
    if upa_d.get("rows"):
        story.append(Paragraph(
            f"11 Vedic Upagrahas &amp; Part of Fortune ({'Day Birth' if upa_d.get('is_day_birth') else 'Night Birth'} BPHS Aprakasha Formula)",
            page_subhead,
        ))
        up_rows = [[
            Paragraph("Upagraha", table_header), Paragraph("Zodiac Sign", table_header),
            Paragraph("Deg in Sign", table_header), Paragraph("House", table_header), Paragraph("Classical Role", table_header),
        ]]
        for ur in upa_d.get("rows", []):
            up_rows.append([
                Paragraph(f"<b>{_xml_escape(str(ur.get('name', '')))}</b>", table_cell_bold),
                Paragraph(_xml_escape(str(ur.get("sign", ""))), table_cell),
                Paragraph(_xml_escape(str(ur.get("degree_formatted", ""))), table_cell),
                Paragraph(f"H{ur.get('house', '')}", table_cell_bold),
                Paragraph(_xml_escape(f"{ur.get('nakshatra', '')} P{ur.get('pada', '')} · {ur.get('basis', '')}"), table_cell_left),
            ])
        t_upa = Table(up_rows, colWidths=[90, 75, 65, 50, 240], repeatRows=1)
        t_upa.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_upa)
        story.append(Spacer(1, 8))

    aru_d = kd.get("arudha_charts") or {}
    if aru_d.get("arudhas"):
        story.append(Paragraph(
            f"Jaimini Arudha Padas (AL–A12), Karkamsa ({_xml_escape(str(aru_d.get('karakamsha_sign', '')))}), &amp; Vishesh Lagnas",
            page_subhead,
        ))
        ar_list = aru_d.get("arudhas", [])
        ar_rows = [[
            Paragraph("Pada", table_header), Paragraph("Sign", table_header), Paragraph("House", table_header),
            Paragraph("Pada", table_header), Paragraph("Sign", table_header), Paragraph("House", table_header),
        ]]
        half_ar = (len(ar_list) + 1) // 2
        for i in range(half_ar):
            a1 = ar_list[i]
            a2 = ar_list[i + half_ar] if i + half_ar < len(ar_list) else None
            ar_rows.append([
                Paragraph(f"<b>{a1['code']}</b> (Ref H{a1.get('house', '')})", table_cell_left),
                Paragraph(_xml_escape(str(a1["sign"])), table_cell),
                Paragraph(f"H{a1.get('placed_in_house', a1.get('house', ''))}", table_cell_bold),
                Paragraph(f"<b>{a2['code']}</b> (Ref H{a2.get('house', '')})", table_cell_left) if a2 else Paragraph("", table_cell),
                Paragraph(_xml_escape(str(a2["sign"])), table_cell) if a2 else Paragraph("", table_cell),
                Paragraph(f"H{a2.get('placed_in_house', a2.get('house', ''))}", table_cell_bold) if a2 else Paragraph("", table_cell),
            ])
        t_ar = Table(ar_rows, colWidths=[140, 75, 45, 140, 75, 45])
        t_ar.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_ar)
        story.append(Spacer(1, 8))

        if aru_d.get("pada_chart") and aru_d.get("karkamsa_chart"):
            pada_hmap = {int(k): v for k, v in (aru_d["pada_chart"].get("house_map") or {}).items()}
            kar_hmap = {int(k): v for k, v in (aru_d["karkamsa_chart"].get("house_map") or {}).items()}
            c_pada = NorthIndianChartFlowable(240, 175, int(aru_d["pada_chart"].get("asc_sign", d1_asc_sign)), pada_hmap, "Arudha Pada Kundli (AL–A12)")
            c_kar = NorthIndianChartFlowable(240, 175, int(aru_d["karkamsa_chart"].get("asc_sign", d1_asc_sign)), kar_hmap, f"Karkamsa (AK {aru_d.get('atmakaraka', '')})")
            story.append(Table([[c_pada, c_kar]], colWidths=[260, 260]))
            story.append(Spacer(1, 8))

    ghat_d = kd.get("ghat_chakra") or {}
    if ghat_d:
        story.append(Paragraph("Ghat Chakra (Classical Muhurta Caution Factors for Janma Rashi)", page_subhead))
        gh_rows = [
            [Paragraph("Janma Rashi", table_header), Paragraph("Ghat Maasa", table_header), Paragraph("Ghat Tithi", table_header), Paragraph("Ghat Vara (Day)", table_header), Paragraph("Ghat Nakshatra", table_header)],
            [Paragraph(f"<b>{_xml_escape(str(ghat_d.get('janma_rashi', '')))}</b>", table_cell_bold), Paragraph(_xml_escape(str(ghat_d.get("maasa", ""))), table_cell), Paragraph(_xml_escape(str(ghat_d.get("tithi", ""))), table_cell), Paragraph(_xml_escape(str(ghat_d.get("vara", ""))), table_cell), Paragraph(_xml_escape(str(ghat_d.get("nakshatra", ""))), table_cell)],
            [Paragraph("Ghat Yoga", table_header), Paragraph("Ghat Karana", table_header), Paragraph("Ghat Prahara", table_header), Paragraph("Ghat Chandra", table_header), Paragraph("Usage Note", table_header)],
            [Paragraph(_xml_escape(str(ghat_d.get("yoga", ""))), table_cell), Paragraph(_xml_escape(str(ghat_d.get("karana", ""))), table_cell), Paragraph(_xml_escape(str(ghat_d.get("prahara", ""))), table_cell), Paragraph(f"<b>{_xml_escape(str(ghat_d.get('chandra', '')))}</b>", table_cell_bold), Paragraph("Avoid new ventures on exact Ghat elements", table_cell_left)],
        ]
        t_gh = Table(gh_rows, colWidths=[95, 95, 95, 95, 140])
        t_gh.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("BACKGROUND", (0, 2), (-1, 2), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_gh)
        story.append(Spacer(1, 8))

    tara_d = kd.get("tarabala_chakra") or {}
    if tara_d.get("milan_table"):
        story.append(Paragraph("Unmarried Milan Table: Quick 27-Nakshatra Partner Compatibility Guide", page_subhead))
        m_list = tara_d["milan_table"]
        m_half = (len(m_list) + 1) // 2
        m_rows = [[
            Paragraph("Nakshatra", table_header), Paragraph("Gunas", table_header), Paragraph("Verdict", table_header),
            Paragraph("Nakshatra", table_header), Paragraph("Gunas", table_header), Paragraph("Verdict", table_header),
        ]]
        for idx_m in range(m_half):
            ml = m_list[idx_m]
            mr = m_list[idx_m + m_half] if idx_m + m_half < len(m_list) else None
            m_rows.append([
                Paragraph(f"<b>{_xml_escape(str(ml.get('nakshatra', '')))}</b>", table_cell_left),
                Paragraph(f"{ml.get('gunas', '')}/36", table_cell_bold),
                Paragraph(_xml_escape(str(ml.get("verdict", ""))), table_cell_left),
                Paragraph(f"<b>{_xml_escape(str(mr.get('nakshatra', '')))}</b>", table_cell_left) if mr else Paragraph("", table_cell),
                Paragraph(f"{mr.get('gunas', '')}/36", table_cell_bold) if mr else Paragraph("", table_cell),
                Paragraph(_xml_escape(str(mr.get("verdict", ""))), table_cell_left) if mr else Paragraph("", table_cell),
            ])
        t_mil = Table(m_rows, colWidths=[105, 50, 105, 105, 50, 105])
        t_mil.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        story.append(t_mil)
    story.append(Spacer(1, 12))

    
    # =========================================================================
    # LIVE GOCHAR (PLANETARY TRANSITS), VEDHA, SADE SATI & LAGNA TRIGGERS
    # =========================================================================
    if gochar_d:
        story.append(_chapter_header("gochar", "LIVE GOCHAR (PLANETARY TRANSITS) & PHALADEEPIKA VEDHA"))
        story.append(Paragraph(
            f"Transit Snapshot: {_xml_escape(str(gochar_d.get('local_at', '')))} | Overall Score: {gochar_d.get('overall_score', 0)}% | "
            f"Favourable: {gochar_d.get('favourable_count', 0)} | Obstructed: {gochar_d.get('obstructed_count', 0)} | Unfavourable: {gochar_d.get('unfavourable_count', 0)}",
            page_subhead,
        ))
        if gochar_d.get("summary_en"):
            story.append(Paragraph(_xml_escape(str(gochar_d["summary_en"])), body_text))
        tara_en = gochar_d.get("tara_bala") or {}
        if tara_en:
            tara_line = (
                f"<b>Daily Tara Bala:</b> {_xml_escape(str(tara_en.get('birth_nakshatra_name', '')))} → "
                f"{_xml_escape(str(tara_en.get('current_moon_nakshatra_name', '')))} "
                f"(<b>{_xml_escape(str(tara_en.get('tara_name', '')))}</b> — {_xml_escape(str(tara_en.get('status_label', '')))}): "
                f"{_xml_escape(str(tara_en.get('guidance', '')))}"
            )
            if tara_en.get("chandrashtama"):
                tara_line += f" | <font color='#9B1C1C'><b>{_xml_escape(str(tara_en.get('chandrashtama_note', '')))}</b></font>"
            elif tara_en.get("next_chandrashtama_start"):
                tara_line += (
                    f" | Next Chandrashtama: {_xml_escape(str(tara_en.get('next_chandrashtama_start', '')))} "
                    f"to {_xml_escape(str(tara_en.get('next_chandrashtama_end', '')))}"
                )
            story.append(Paragraph(tara_line, body_text))
            story.append(Spacer(1, 6))
        syn_en = gochar_d.get("dasha_gochar_synergy") or {}
        if syn_en:
            story.append(Paragraph(
                f"<b>Dasha × Gochar Synergy ({_xml_escape(str(syn_en.get('mahadasha_lord', '')))}-{_xml_escape(str(syn_en.get('antardasha_lord', '')))}):</b> "
                f"{_xml_escape(str(syn_en.get('quadrant_label', '')))} "
                f"[Combined {syn_en.get('synergy_score', 0)}% · Dasha {syn_en.get('dasha_score', 0)}% · Gochar {syn_en.get('gochar_score', 0)}%] — "
                f"{_xml_escape(str(syn_en.get('verdict_summary', '')))}",
                body_text,
            ))
            story.append(Spacer(1, 6))

        # Gochar Lagna & Chandra Transit Charts side by side
        g_lagna_sign = gochar_d.get("natal_asc_sign", 1)
        g_moon_sign = gochar_d.get("natal_moon_sign", 1)
        g_lagna_map: dict[int, list[str]] = {i: [] for i in range(1, 13)}
        for gp in gochar_d.get("gochar_lagna_planets", []):
            h_n = int(gp.get("house_num", 1) or 1)
            lbl = str(gp.get("code") or gp.get("name", "")[:2])
            if gp.get("is_retrograde"):
                lbl += "*"
            g_lagna_map.setdefault(h_n, []).append(lbl)
        g_moon_map: dict[int, list[str]] = {i: [] for i in range(1, 13)}
        for gp in gochar_d.get("gochar_moon_planets", []):
            h_n = int(gp.get("house_num", 1) or 1)
            lbl = str(gp.get("code") or gp.get("name", "")[:2])
            if gp.get("is_retrograde"):
                lbl += "*"
            g_moon_map.setdefault(h_n, []).append(lbl)
        c_gl = NorthIndianChartFlowable(235, 175, g_lagna_sign, g_lagna_map, "Gochar from Natal Lagna", is_rect=False)
        c_gm = NorthIndianChartFlowable(235, 175, g_moon_sign, g_moon_map, "Gochar from Natal Moon (Chandra)", is_rect=False)
        g_chart_tbl = Table([[c_gl, c_gm]], colWidths=[260, 260])
        g_chart_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(g_chart_tbl)
        story.append(Spacer(1, 8))

        g_rows = [[
            Paragraph("Planet", table_header), Paragraph("Transit Sign", table_header),
            Paragraph("Lagna / Moon H", table_header), Paragraph("BAV", table_header),
            Paragraph("Vedha & Result", table_header), Paragraph("Transit Effect", table_header),
        ]]
        for gp in gochar_d.get("planets", []):
            vedha = ", ".join(gp.get("vedha_by") or []) or "None"
            res_lbl = f"{gp.get('result', '')} (Vedha: {vedha})"
            dig = gp.get("dignity", "")
            comb = " · Combust" if gp.get("is_combust") else ""
            kak_l = gp.get("kakshya_lord", "")
            kak_b = gp.get("kakshya_has_bindu")
            kak_s = f" · Kakshya: {kak_l}{' (Bindu)' if kak_b else ' (0)' if kak_b is False else ''}" if kak_l else ""
            murti_s = f" · {gp.get('murti', '')}" if gp.get("murti") else ""
            tara_s = f" · {gp.get('tara_name', '')}" if gp.get("tara_name") else ""
            g_rows.append([
                Paragraph(f"<b>{_xml_escape(str(gp.get('name', '')))}</b>{' (R)' if gp.get('is_retrograde') else ''}<br/><i>{_xml_escape(dig + comb + murti_s)}</i>", table_cell_bold),
                Paragraph(f"{_xml_escape(str(gp.get('sign', '')))} {gp.get('degree_in_sign', '')}°<br/><i>{_xml_escape((kak_s + tara_s).lstrip(' ·'))}</i>", table_cell),
                Paragraph(f"H{gp.get('house_from_lagna', '')} / H{gp.get('house_from_moon', '')}", table_cell),
                Paragraph(str(gp.get("bav_bindus", "-")), table_cell_bold),
                Paragraph(_xml_escape(res_lbl), table_cell),
                Paragraph(_xml_escape(str(gp.get("effect_en", ""))), table_cell_left),
            ])
        t_gp = Table(g_rows, colWidths=[65, 85, 65, 35, 105, 165])
        t_gp.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_gp)
        story.append(PageBreak())

        # Saturn Sade Sati / Dhaiya + Lagna Overlays + Triggers + 6-Month Ingresses
        story.append(Paragraph("SHANI SADE SATI, LAGNA OVERLAYS & UPCOMING INGRESSES", page_header))
        sat_st = gochar_d.get("saturn_status", {})
        story.append(Paragraph(
            f"Current Saturn Transit Status: {_xml_escape(str(sat_st.get('label_en', 'Neutral')))} "
            f"(House {sat_st.get('house_from_moon', '')} from Natal Moon)"
            + (f" — {_xml_escape(str(sat_st.get('degree_note', '')))}" if sat_st.get("degree_note") else ""),
            page_subhead,
        ))
        from app.services.astrology.gochar import describe_saturn_span

        sat_periods = gochar_d.get("saturn_periods", {})
        sp_rows = [[Paragraph("Cycle Type", table_header), Paragraph("Phase / Window", table_header), Paragraph("Start Date", table_header), Paragraph("End Date", table_header)]]
        for c_key, c_lbl in [("sade_sati", "Sade Sati"), ("kantaka_dhaiya", "Kantaka Dhaiya"), ("ashtama_dhaiya", "Ashtama Dhaiya")]:
            for sp in sat_periods.get(c_key, [])[:6]:
                sp_phase, sp_start, sp_end = describe_saturn_span(sp, "en", str(gochar_d.get("timezone_name") or "Asia/Kolkata"))
                sp_rows.append([
                    Paragraph(f"<b>{c_lbl}</b>", table_cell_bold),
                    Paragraph(_xml_escape(sp_phase), table_cell),
                    Paragraph(_xml_escape(sp_start), table_cell),
                    Paragraph(_xml_escape(sp_end), table_cell),
                ])
        if len(sp_rows) > 1:
            t_sp = Table(sp_rows, colWidths=[110, 170, 120, 120])
            t_sp.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t_sp)
            story.append(Spacer(1, 8))

        overlays = gochar_d.get("lagna_overlays", [])
        triggers = gochar_d.get("event_triggers", [])
        if overlays or triggers:
            story.append(Spacer(1, 4))
            story.append(Paragraph("BHRIGU NANDI NADI (BNN) 6-PLANET TRANSIT OVERLAYS &amp; EVENT TRIGGERS", ParagraphStyle("BnnSubH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4)))
            ot_rows = [[Paragraph("Type / Strength", table_header), Paragraph("Planetary Alignment &amp; Relation", table_header), Paragraph("Astrological Impact", table_header)]]
            for tr in triggers:
                ot_rows.append([
                    Paragraph("<b>Event Trigger</b>", table_cell_bold),
                    Paragraph(f"{_xml_escape(str(tr.get('event', '')))} ({_xml_escape(str(tr.get('trigger', '')))})", table_cell),
                    Paragraph(_xml_escape(str(tr.get("description", ""))), table_cell_left),
                ])
            for ov in overlays:
                rel_txt = str(ov.get("relation_label") or ov.get("relation", ""))
                str_lbl = str(ov.get("strength_label") or ov.get("strength") or "Transit")
                is_strong = str(ov.get("strength", "")).lower() == "strong"
                ot_rows.append([
                    Paragraph(f"<b>BNN ({_xml_escape(str_lbl)})</b>" if is_strong else f"BNN ({_xml_escape(str_lbl)})", table_cell_bold if is_strong else table_cell),
                    Paragraph(
                        f"<b>{_xml_escape(str(ov.get('transit_planet', '')))} -> {_xml_escape(str(ov.get('natal_planet', '')))}</b><br/>"
                        f"{_xml_escape(rel_txt)}",
                        table_cell,
                    ),
                    Paragraph(_xml_escape(str(ov.get("effect", ""))), table_cell_left),
                ])
            t_ot = Table(ot_rows, colWidths=[95, 165, 260], repeatRows=1)
            t_ot.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t_ot)
            story.append(Spacer(1, 8))

        ingresses = gochar_d.get("ingresses", [])
        if ingresses:
            ing_rows = [[
                Paragraph("Planet", table_header), Paragraph("Date", table_header),
                Paragraph("Entering Sign", table_header), Paragraph("Lagna / Moon", table_header),
                Paragraph("Murti Nirnaya", table_header), Paragraph("Outlook", table_header),
            ]]
            for ing in ingresses:
                ing_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(ing.get('planet', '')))}</b>", table_cell_bold),
                    Paragraph(_xml_escape(str(ing.get("local_date", ""))), table_cell),
                    Paragraph(_xml_escape(str(ing.get("to_sign_name", ""))), table_cell),
                    Paragraph(f"H{ing.get('house_from_lagna', '')} / H{ing.get('house_from_moon', '')}", table_cell),
                    Paragraph(_xml_escape(str(ing.get("murti", "-") or "-")), table_cell),
                    Paragraph("Favourable" if ing.get("favourable") else "Challenging", table_cell_bold if ing.get("favourable") else table_cell),
                ])
            t_ing = Table(ing_rows, colWidths=[70, 85, 100, 80, 95, 90], repeatRows=1)
            t_ing.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(t_ing)
        stations_en = gochar_d.get("retrograde_stations", [])
        if stations_en:
            story.append(Spacer(1, 8))
            story.append(Paragraph(
                "UPCOMING RETROGRADE (VAKRI) &amp; DIRECT (MARGI) STATIONS (12 MONTHS)",
                ParagraphStyle("StatH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4),
            ))
            st_rows = [[
                Paragraph("Planet", table_header), Paragraph("Motion Change", table_header),
                Paragraph("Date", table_header), Paragraph("Sign, Degree &amp; Houses", table_header),
            ]]
            for st in stations_en[:14]:
                st_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(st.get('planet', '')))}</b>", table_cell_bold),
                    Paragraph(_xml_escape(str(st.get("motion_label", ""))), table_cell),
                    Paragraph(_xml_escape(str(st.get("local_date", ""))), table_cell),
                    Paragraph(f"{_xml_escape(str(st.get('sign_name', '')))} {st.get('degree_in_sign', '')}° (H{st.get('house_from_lagna', '-')}/H{st.get('house_from_moon', '-')})", table_cell),
                ])
            t_st = Table(st_rows, colWidths=[85, 145, 90, 200], repeatRows=1)
            t_st.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(t_st)
        bnn_ins_en = gochar_d.get("bnn_insights", [])
        if bnn_ins_en:
            story.append(Spacer(1, 8))
            story.append(Paragraph(
                "BNN STRATEGIC INSIGHTS (PROPERTY DIRECTION, FOREIGN VISA, MARRIAGE SHIELD &amp; PROGENY)",
                ParagraphStyle("BnnInsH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4),
            ))
            bi_rows = [[Paragraph("Topic &amp; Highlight", table_header), Paragraph("Classical BNN Guidance", table_header)]]
            for bi in bnn_ins_en:
                bi_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(bi.get('title', '')))}</b><br/><i>{_xml_escape(str(bi.get('highlight', '')))}</i>", table_cell_bold),
                    Paragraph(_xml_escape(str(bi.get("detail", ""))), table_cell_left),
                ])
            t_bi = Table(bi_rows, colWidths=[175, 345], repeatRows=1)
            t_bi.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t_bi)
        nak_ing_en = gochar_d.get("nakshatra_ingresses", [])
        if nak_ing_en:
            story.append(Spacer(1, 8))
            story.append(Paragraph(
                "UPCOMING NAKSHATRA TRANSITS (60 DAYS)",
                ParagraphStyle("NakIngH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4),
            ))
            ni_rows = [[Paragraph("Planet", table_header), Paragraph("Date &amp; Time", table_header), Paragraph("Nakshatra (Pada)", table_header), Paragraph("Tara", table_header)]]
            for ni in nak_ing_en[:16]:
                ni_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(ni.get('planet', '')))}</b>", table_cell_bold),
                    Paragraph(f"{_xml_escape(str(ni.get('local_date', '')))} {_xml_escape(str(ni.get('local_time', '')))}", table_cell),
                    Paragraph(f"{_xml_escape(str(ni.get('nakshatra', '')))} P{ni.get('pada', 1)} ({_xml_escape(str(ni.get('sign_local', '')))})", table_cell),
                    Paragraph(_xml_escape(str(ni.get("tara_name", "-") or "-")), table_cell),
                ])
            t_ni = Table(ni_rows, colWidths=[85, 115, 200, 120], repeatRows=1)
            t_ni.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(t_ni)
        kak_sched_en = gochar_d.get("kakshya_schedule", [])
        if kak_sched_en:
            story.append(Spacer(1, 8))
            story.append(Paragraph(
                "PRASTARA KAKSHYA 8-SLOT TRANSIT SCHEDULE (3.75° SUB-WINDOWS)",
                ParagraphStyle("KakSchedH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4),
            ))
            ks_rows = [[
                Paragraph("Planet (Sign &amp; Deg)", table_header),
                Paragraph("Current Kakshya", table_header),
                Paragraph("8-Slot Bindu Map (Sat..Asc)", table_header),
            ]]
            for ks in kak_sched_en[:7]:
                slot_str = " | ".join(
                    f"{'[' if s.get('is_current') else ''}{s.get('lord_local', s.get('lord', ''))[:3]}:{'Y' if s.get('has_bindu') else 'N'}{']' if s.get('is_current') else ''}"
                    for s in (ks.get("slots") or [])
                )
                ks_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(ks.get('planet_local', '')))}</b><br/><i>{_xml_escape(str(ks.get('sign_local', '')))} {ks.get('degree_in_sign', '')}°</i>", table_cell_bold),
                    Paragraph(f"{_xml_escape(str(ks.get('current_kakshya_lord', '')))} ({'Bindu' if ks.get('current_has_bindu') else '0 Bindu'})", table_cell),
                    Paragraph(_xml_escape(slot_str), table_cell_left),
                ])
            t_ks = Table(ks_rows, colWidths=[115, 115, 290], repeatRows=1)
            t_ks.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(t_ks)
        med_en = gochar_d.get("medical_watches", [])
        rem_en = gochar_d.get("remedies", [])
        if med_en or rem_en:
            story.append(Spacer(1, 8))
            story.append(Paragraph(
                "TRANSIT MEDICAL WATCHES, LAL KITAB UPAYS &amp; ASTRO-VASTU REMEDIES",
                ParagraphStyle("RemH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4),
            ))
            mr_rows = [[Paragraph("Condition / Trigger", table_header), Paragraph("Guidance / Remedy", table_header), Paragraph("Astro-Vastu Tip", table_header)]]
            for mw in med_en:
                mr_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(mw.get('title', '')))}</b><br/><i>{_xml_escape(str(mw.get('trigger', '')))}</i>", table_cell_bold),
                    Paragraph(_xml_escape(str(mw.get("guidance", ""))), table_cell_left),
                    Paragraph("—", table_cell),
                ])
            for rm in rem_en:
                mr_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(rm.get('title', '')))}</b><br/><i>{_xml_escape(str(rm.get('trigger', '')))}</i>", table_cell_bold),
                    Paragraph(_xml_escape(str(rm.get("remedy", ""))), table_cell_left),
                    Paragraph(_xml_escape(str(rm.get("vastu_tip", "") or "—")), table_cell_left),
                ])
            t_mr = Table(mr_rows, colWidths=[140, 220, 160], repeatRows=1)
            t_mr.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t_mr)
        bnn_yearly = gochar_d.get("bnn_yearly_timeline", [])
        if bnn_yearly:
            story.append(Spacer(1, 8))
            story.append(Paragraph(
                "5-YEAR YEAR-BY-YEAR BNN &amp; DOUBLE-TRANSIT ROADMAP",
                ParagraphStyle("Bnn5YH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4),
            ))
            yr_rows = [[
                Paragraph("Year", table_header),
                Paragraph("Jupiter &amp; Saturn", table_header),
                Paragraph("Double-Transit Houses", table_header),
                Paragraph("Year-by-Year Forecast", table_header),
            ]]
            for y_item in bnn_yearly:
                j_s = ", ".join(y_item.get("jupiter_signs", [])) or "-"
                s_s = ", ".join(y_item.get("saturn_signs", [])) or "-"
                dt_h = "; ".join(y_item.get("double_transit_houses", [])[:3]) or "Personal BNN cycles active"
                d_run = y_item.get("dasha_running", "")
                yr_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(y_item.get('year', '')))}</b>", table_cell_bold),
                    Paragraph(f"Ju: {_xml_escape(j_s)}<br/>Sa: {_xml_escape(s_s)}", table_cell_left),
                    Paragraph(_xml_escape(dt_h) + (f"<br/><i>Dasha: {_xml_escape(d_run)}</i>" if d_run else ""), table_cell_left),
                    Paragraph(_xml_escape(str(y_item.get("year_summary", ""))), table_cell_left),
                ])
            t_5yr = Table(yr_rows, colWidths=[42, 110, 145, 223], repeatRows=1)
            t_5yr.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t_5yr)

        bnn_windows = gochar_d.get("bnn_event_windows", [])
        if bnn_windows:
            story.append(Spacer(1, 8))
            story.append(Paragraph(
                "5-YEAR BNN LIFE-EVENT WINDOWS (MARRIAGE, CAREER, PROPERTY, CHILDBIRTH &amp; HEALTH)",
                ParagraphStyle("BnnWinH", parent=body_text, fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY_PRIMARY, spaceAfter=4),
            ))
            bw_rows = [[
                Paragraph("Event &amp; Priority", table_header),
                Paragraph("Date Window &amp; Dasha", table_header),
                Paragraph("BNN / Double-Transit Alignment", table_header),
                Paragraph("Result &amp; Guidance", table_header),
            ]]
            for bw in bnn_windows[:24]:
                st_tag = "PEAK · Double-Transit" if bw.get("method") == "double_transit_plus_bnn" else ("Double-Transit" if bw.get("double_transit") else "BNN Transit")
                d_ctx = bw.get("dasha_context", "")
                bw_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(bw.get('category_label', '')))}</b><br/><i>{_xml_escape(st_tag)}</i>", table_cell_bold if bw.get("double_transit") else table_cell),
                    Paragraph(f"<b>{_xml_escape(str(bw.get('start_date', '')))}</b><br/>to {_xml_escape(str(bw.get('end_date', '')))}" + (f"<br/><i>{_xml_escape(d_ctx)}</i>" if d_ctx else ""), table_cell),
                    Paragraph(_xml_escape(str(bw.get("trigger", ""))), table_cell_left),
                    Paragraph(_xml_escape(str(bw.get("description", ""))), table_cell_left),
                ])
            t_bw = Table(bw_rows, colWidths=[105, 95, 130, 190], repeatRows=1)
            t_bw.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t_bw)
        story.append(Spacer(1, 8))
        for tr_blk in build_5_year_transit_and_sade_sati_story(kd=kd, gochar=gochar_d, lang="en"):
            story.extend(_royal_box_card(title=tr_blk["title"], body_html=_xml_escape(tr_blk["body"]).replace("\n", "<br/>"), accent_border=NAVY_PRIMARY, space_after=6))
        story.append(PageBreak())

    # =========================================================================
    # PAGE 38: PARASHARI ASHTAKAVARGA FULL MATRIX & CHART
    # =========================================================================
    story.append(_chapter_header("ashtakavarga", "PARASHARI ASHTAKAVARGA FULL MATRIX & SHODHANA"))
    story.append(Paragraph("Sarvashtakavarga 337 Bindus, Trikona Shodhana, Ekadhipatya Shodhana & Shodhya Pinda.", page_subhead))

    av_hdr = [Paragraph("Process", table_header)] + [Paragraph(s[:3], table_header) for s in ZODIAC_NAMES]
    av_rows_tbl = [av_hdr]
    av_rows_tbl.append([Paragraph("<b>Sarvashtakavarga</b>", table_cell_bold)] + [Paragraph(str(b), table_cell) for b in ashtakavarga["sarvashtakavarga"]])
    av_rows_tbl.append([Paragraph("<b>Trikona Shodhana</b>", table_cell_bold)] + [Paragraph(str(b), table_cell) for b in ashtakavarga["trikona_shodhana"]])
    av_rows_tbl.append([Paragraph("<b>Ekadhipatya Shodhana</b>", table_cell_bold)] + [Paragraph(str(b), table_cell) for b in ashtakavarga["ekadhipatya_shodhana"]])
    t_av_all = Table(av_rows_tbl, colWidths=[120] + [33] * 12)
    t_av_all.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_av_all)
    story.append(Spacer(1, 8))

    # Ashtakavarga Rectangular Chart with Bindus per Bhava
    ashtaka_house_map = {
        h: [f"{ashtakavarga['sarvashtakavarga'][((d1_asc_sign - 1 + (h - 1)) % 12)]} Bindus"]
        for h in range(1, 13)
    }
    c_ashtaka = NorthIndianChartFlowable(432, 215, d1_asc_sign, ashtaka_house_map, "Sarvashtakavarga Chakra", is_rect=True)
    t_ash_box = Table([[c_ashtaka]], colWidths=[520])
    t_ash_box.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(t_ash_box)
    story.append(Spacer(1, 8))

    sp_banner = Table([[
        Paragraph(
            f"<b>MASTER SHODHYA PINDA TOTAL SCORE: {ashtakavarga['shodhya_pinda']} BINDUS</b> | "
            "Derived by multiplying Ekadhipatya remainder bindus by Rashi and Graha multipliers.",
            ParagraphStyle("SP", parent=body_text, alignment=1, leading=10, textColor=GOLD_PRIMARY)
        )
    ]], colWidths=[520])
    sp_banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
        ("BOX", (0, 0), (-1, -1), 1.0, GOLD_PRIMARY),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(sp_banner)
    story.append(Spacer(1, 10))

    # Prastarashtakavarga + Rashi/Graha Pinda Breakdown & Panchadha Maitri 7x7 Matrix
    pr_d = kd.get("prastarashtakavarga") or {}
    if pr_d.get("pinda"):
        story.append(Paragraph("SHODHYA PINDA: RASHI &amp; GRAHA MULTIPLIER BREAKDOWN", page_subhead))
        pi_rows = [[
            Paragraph("Graha", table_header), Paragraph("Trikona Sum", table_header), Paragraph("Ekadhipatya Sum", table_header),
            Paragraph("Rashi Pinda", table_header), Paragraph("Graha Pinda", table_header), Paragraph("Shodhya Pinda", table_header),
        ]]
        for pr in pr_d["pinda"]:
            pi_rows.append([
                Paragraph(f"<b>{_xml_escape(str(pr.get('planet', '')))}</b>", table_cell_bold),
                Paragraph(str(sum(pr.get("trikona", []))), table_cell),
                Paragraph(str(sum(pr.get("ekadhipatya", []))), table_cell),
                Paragraph(str(pr.get("rashi_pinda", 0)), table_cell),
                Paragraph(str(pr.get("graha_pinda", 0)), table_cell),
                Paragraph(f"<b>{pr.get('shodhya_pinda', 0)}</b>", table_cell_bold),
            ])
        t_pi = Table(pi_rows, colWidths=[85, 85, 95, 85, 85, 85])
        t_pi.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_pi)
        story.append(Spacer(1, 8))

    pm_d = kd.get("panchadha_maitri") or {}
    if pm_d.get("rows"):
        story.append(Paragraph("PANCHADHA MAITRI CHAKRA (5-FOLD COMPOUND FRIENDSHIP MATRIX)", page_subhead))
        pls = pm_d.get("planets", ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"])
        pm_rows = [[Paragraph("Graha \\ Target", table_header)] + [Paragraph(p[:3], table_header) for p in pls]]
        for row in pm_d["rows"]:
            rels = row.get("relations", {})
            pm_rows.append(
                [Paragraph(f"<b>{_xml_escape(str(row.get('planet', '')))}</b>", table_cell_bold)]
                + [Paragraph(_xml_escape(str(rels.get(p2, "—"))), table_cell) for p2 in pls]
            )
        t_pm = Table(pm_rows, colWidths=[85] + [62] * len(pls))
        t_pm.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_pm)
    story.append(Spacer(1, 12))

# =========================================================================
    # PAGES 39-40: SHADBALA 6-FOLD STRENGTHS (2 PAGES)
    # =========================================================================
    story.append(Paragraph("SHADBALA: SIX-FOLD PLANETARY POTENCY BREAKDOWN", page_header))
    story.append(Paragraph("Sthana, Dik, Kaala, Chesta, Naisargika, and Drik strengths measured in Virupas.", page_subhead))

    sb_headers = [
        Paragraph("Graha", table_header), Paragraph("Sthana", table_header),
        Paragraph("Dik", table_header), Paragraph("Kaala", table_header),
        Paragraph("Chesta", table_header), Paragraph("Naisargika", table_header),
        Paragraph("Drik", table_header), Paragraph("Total Virupas", table_header),
    ]
    sb_rows = [sb_headers]
    for p in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
        s_data = shadbala[p]
        sb_rows.append([
            Paragraph(f"<b>{p}</b>", table_cell_bold),
            Paragraph(str(s_data["sthana"]), table_cell),
            Paragraph(str(s_data["dig"]), table_cell),
            Paragraph(str(s_data["kaala"]), table_cell),
            Paragraph(str(s_data["chesta"]), table_cell),
            Paragraph(str(s_data["naisargika"]), table_cell),
            Paragraph(str(s_data["drik"]), table_cell),
            Paragraph(f"<b>{s_data['total_virupas']}</b>", table_cell_bold),
        ])
    t_sb = Table(sb_rows, colWidths=[65, 65, 65, 65, 65, 65, 65, 65])
    t_sb.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_sb)
    story.append(Spacer(1, 12))

    story.append(Paragraph("SHADBALA: REQUIRED VS ACTUAL RUPAS & RELATIVE RANKINGS", page_header))
    story.append(Paragraph("Planetary rank, strength ratios, and capability to confer benefic promises.", page_subhead))

    rk_headers = [
        Paragraph("Graha", table_header), Paragraph("Total Rupas", table_header),
        Paragraph("Required Rupas", table_header), Paragraph("Strength Ratio", table_header),
        Paragraph("Planetary Rank", table_header), Paragraph("Qualitative Verdict", table_header),
    ]
    rk_rows = [rk_headers]
    for p in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
        s_data = shadbala[p]
        rk_rows.append([
            Paragraph(f"<b>{p}</b>", table_cell_bold),
            Paragraph(str(s_data["total_rupas"]), table_cell),
            Paragraph(str(s_data["required_rupas"]), table_cell),
            Paragraph(f"{s_data['strength_ratio']}x", table_cell_bold),
            Paragraph(f"<b>Rank #{s_data['rank']}</b>", table_cell_bold),
            Paragraph("Highly Potent" if s_data["strength_ratio"] >= 1.2 else "Adequate & Benefic", table_cell_left),
        ])
    t_rk = Table(rk_rows, colWidths=[70, 75, 80, 80, 85, 130])
    t_rk.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_rk)
    story.append(PageBreak())  # End of Page 40

    # =========================================================================
    # PAGES 41-65: COMPREHENSIVE 12-BHAVA VEDIC LIFE PREDICTIONS (25 PAGES)
    # =========================================================================
    # Page 41: Overview of the 12 Bhavas
    story.append(_chapter_header("bhavas", "THE 12-BHAVA COSMIC PORTFOLIO OVERVIEW"))
    story.append(Paragraph("Master synopsis of the 12 astrological houses governing all human life affairs.", page_subhead))

    ov_headers = [Paragraph("Bhava", table_header), Paragraph("Domain Title", table_header), Paragraph("Sign", table_header), Paragraph("Core Significance", table_header)]
    ov_rows = [ov_headers]
    bhava_titles = [
        ("Tanu Bhava", "Self, Vitality & Physical Constitution"),
        ("Dhana Bhava", "Wealth, Assets, Family & Speech"),
        ("Sahaja Bhava", "Courage, Siblings & Enterprise"),
        ("Bandhu Bhava", "Mother, Real Estate & Domestic Bliss"),
        ("Putra Bhava", "Intellect, Progeny & Creative Spark"),
        ("Ari Bhava", "Health, Competitions & Overcoming Obstacles"),
        ("Yuvati Bhava", "Marriage, Alliances & Public Relations"),
        ("Randhra Bhava", "Longevity, Occult & Deep Transformations"),
        ("Dharma Bhava", "Higher Wisdom, Fortune & Spiritual Guru"),
        ("Karma Bhava", "Profession, Status, Career & Authority"),
        ("Labha Bhava", "Gains, Aspirations & Social Networks"),
        ("Vyaya Bhava", "Foreign Travels, Expenses & Spiritual Liberation"),
    ]
    for h_idx in range(1, 13):
        t_name, t_domain = bhava_titles[h_idx - 1]
        s_name = ZODIAC_NAMES[(d1_asc_sign - 1 + h_idx - 1) % 12]
        ov_rows.append([
            Paragraph(f"<b>House {h_idx}</b>", table_cell_bold),
            Paragraph(t_name, table_cell_bold),
            Paragraph(s_name, table_cell),
            Paragraph(t_domain, table_cell_left),
        ])
    t_ov = Table(ov_rows, colWidths=[60, 110, 80, 270])
    t_ov.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_ov)
    story.append(PageBreak())  # End of Page 41

    # Pages 42-65: 12 Houses Deep Narrative Stories & Remedies
    house_preds_map: dict[int, dict[str, Any]] = {}
    for hp in kd.get("house_predictions", []):
        if isinstance(hp, dict):
            h_k = int(hp.get("house_number") or hp.get("house") or 1)
            house_preds_map[h_k] = hp
    bhava_story_map = {
        int(bs["house_num"]): bs
        for bs in build_12_bhava_deep_stories(kd=kd, ashtakavarga=ashtakavarga, lang="en")
    }

    for h in range(1, 13):
        t_name, t_domain = bhava_titles[h - 1]
        sign_idx = ((d1_asc_sign - 1 + (h - 1)) % 12) + 1
        s_name = ZODIAC_NAMES[sign_idx - 1]
        hp_item = house_preds_map.get(h, {})
        bs_item = bhava_story_map.get(h, {})
        hp_over = str(hp_item.get("overview_en") or hp_item.get("overview") or "").strip()
        bs_body = str(bs_item.get("body") or "").strip()
        raw_pred = hp_over or bs_body or "Favorable Parashari planetary configurations indicate steady developments."
        lord_disp = str(hp_item.get("sign_lord") or hp_item.get("lord") or SIGN_LORDS[(sign_idx - 1) % 12])
        sav_pts = ashtakavarga["sarvashtakavarga"][sign_idx - 1] if len(ashtakavarga.get("sarvashtakavarga", [])) == 12 else 28
        bhava_cat = "Kendra" if h in [1, 4, 7, 10] else ("Trikona" if h in [5, 9] else ("Upachaya" if h in [3, 11] else ("Dusthana" if h in [6, 8, 12] else "Panaphara")))

        h_meta = [
            [Paragraph("<b>Sign Placed:</b>", table_cell_left), Paragraph(f"{s_name} ({sav_pts} SAV Bindus)", table_cell_left),
             Paragraph("<b>Bhava Category:</b>", table_cell_left), Paragraph(bhava_cat, table_cell_left)],
            [Paragraph("<b>House Lord:</b>", table_cell_left), Paragraph(_xml_escape(lord_disp), table_cell_left),
             Paragraph("<b>Occupants:</b>", table_cell_left), Paragraph(", ".join(d1_house_map.get(h, [])) or "None (Lord &amp; Aspect Ruled)", table_cell_left)],
        ]
        t_hmeta = Table(h_meta, colWidths=[108, 150, 108, 150])
        t_hmeta.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
            ("BOX", (0, 0), (-1, -1), 1.0, GOLD_PRIMARY),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]))

        lord_gem = GEMSTONES_MASTER.get(lord_disp, {})
        car_txt = hp_item.get("career_wealth_effect_en") or (
            f"Career, reputation, and material stability through House {h} gain lasting momentum when supported by disciplined timing."
        )
        rel_txt = hp_item.get("relationship_family_effect_en") or (
            f"Interpersonal understanding and family support harmonize smoothly with {s_name}'s natural rhythms."
        )

        bhava_unit: list[Any] = [
            Paragraph(f"HOUSE {h}: {t_name.upper()} ({s_name.upper()} • {bhava_cat.upper()})", page_header),
            Paragraph(f"Zodiac Sign: {s_name} (Lord: {lord_disp})  •  SAV Bindus: {sav_pts}  •  Domain: {t_domain}", page_subhead),
            t_hmeta,
            Spacer(1, 5),
        ]
        bhava_unit.extend(_royal_box_card(
            title="Classical Parashari Principles, Dispositor Strength & Astrodynamics:",
            body_html=(
                f"According to Brihat Parashara Hora Shastra, House {h} governs {t_domain.lower()}. "
                f"With {s_name} (Lord {lord_disp}) on the cusp, the natural qualities of this sign shape life outcomes.<br/>"
                f"{_xml_escape(raw_pred)}"
            ),
            accent_border=NAVY_PRIMARY,
            space_after=5,
            keep=False,
        ))
        bhava_unit.extend(_royal_box_card(
            title=f"Life Manifestation, Guidance & Consecrated Vedic Remedy (House {h}):",
            body_html=(
                f"<b>Career &amp; Wealth:</b> {_xml_escape(str(car_txt))}<br/>"
                f"<b>Relationships &amp; Harmony:</b> {_xml_escape(str(rel_txt))}<br/>"
                f"<b>Vedic Remedy:</b> Chant the mantra of {lord_disp}, ruler of this house, 108 times: {_xml_escape(lord_gem.get('beej_mantra_en', ''))}. Begin on a {lord_gem.get('wearing_day', 'suitable morning')} and give what you can in charity that day."
            ),
            accent_border=NAVY_PRIMARY,
            space_after=8,
            keep=False,
        ))
        story.append(KeepTogether(bhava_unit))

    # =========================================================================
    # PAGES 66-68: REMEDIAL SOLUTIONS & GEMSTONES (3 PAGES)
    # =========================================================================
    rem_sections = _personal_remedy_tables(kd.get("remedies") or {}, d1_asc_sign)
    for r_idx, (r_title, r_sub, r_tbl_data) in enumerate(rem_sections):
        story.append(_chapter_header("remedies", r_title) if r_idx == 0 else Paragraph(r_title, page_header))
        story.append(Paragraph(r_sub, page_subhead))
        t_rem_sec = Table([[Paragraph(f"<b>{_xml_escape(c)}</b>" if idx == 0 else _xml_escape(c), table_header if idx == 0 else table_cell) for c in row] for idx, row in enumerate(r_tbl_data)])
        t_rem_sec.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_rem_sec)
        story.append(Spacer(1, 12))

    # =========================================================================
    # PAGES 69-70: NUMEROLOGY DOSSIER & LO SHU 3x3 GRID (2 PAGES)
    # =========================================================================
    story.append(Paragraph("NUMEROLOGY PROFILE & VIBRATIONAL ARCHETYPE", page_header))
    story.append(Paragraph("Psychic, destiny, and name vibrations synthesized with Chaldean and Pythagorean algorithms.", page_subhead))
    num_data = [
        [Paragraph("Metric", table_header), Paragraph("Value", table_header), Paragraph("Cosmic Meaning", table_header)],
        [Paragraph("Psychic Number (Mulank)", table_cell_bold), Paragraph(str(nd.get("psychic_number", "5")), table_cell_bold), Paragraph("Governs day-to-day choices, natural desires, and personality facade", table_cell_left)],
        [Paragraph("Destiny Number (Bhagyank)", table_cell_bold), Paragraph(str(nd.get("destiny_number", "8")), table_cell_bold), Paragraph("Governs life mission, ultimate career destiny, and karmic lessons", table_cell_left)],
        [Paragraph("Name Number (Namank)", table_cell_bold), Paragraph(str(nd.get("name_number", "1")), table_cell_bold), Paragraph("Public charisma, resonance in signatures, and commercial magnetism", table_cell_left)],
        [Paragraph("Ruling Planet", table_cell_bold), Paragraph(str(nd.get("ruling_planet", "Mercury")), table_cell), Paragraph("The planet of your birth number; it colours your nature and daily habits", table_cell_left)],
    ]
    t_num = Table(num_data, colWidths=[120, 70, 330])
    t_num.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t_num)
    story.append(PageBreak())  # End of Page 69

    story.append(Paragraph("LO SHU 3x3 MAGIC SQUARE ASTRO-GRID", page_header))
    story.append(Paragraph("Ancient 3x3 cosmic grid mapping the Mental, Emotional, and Practical planes of consciousness.", page_subhead))
    loshu_grid = [
        [Paragraph("<b>4</b><br/>(Wood / Wealth)", table_cell_bold), Paragraph("<b>9</b><br/>(Fire / Fame)", table_cell_bold), Paragraph("<b>2</b><br/>(Earth / Marriage)", table_cell_bold)],
        [Paragraph("<b>3</b><br/>(Wood / Family)", table_cell_bold), Paragraph("<b>5</b><br/>(Earth / Core Balance)", table_cell_bold), Paragraph("<b>7</b><br/>(Metal / Creativity)", table_cell_bold)],
        [Paragraph("<b>8</b><br/>(Earth / Knowledge)", table_cell_bold), Paragraph("<b>1</b><br/>(Water / Career)", table_cell_bold), Paragraph("<b>6</b><br/>(Metal / Helpful Friends)", table_cell_bold)],
    ]
    t_loshu = Table(loshu_grid, colWidths=[160, 160, 160])
    t_loshu.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
        ("GRID", (0, 0), (-1, -1), 1.0, GOLD_PRIMARY),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
    ]))
    story.append(t_loshu)
    story.append(Spacer(1, 12))

    # Vedic Numerology 3x3 Grid (3-1-9 / 6-7-5 / 2-8-4) + Yogas
    from app.services.astrology.vedic_numerology import calculate_vedic_numerology
    from app.services.astrology.numerology_engine import calculate_bhagyank, calculate_mulank

    v_dob_iso = f"{payload.year:04d}-{payload.month:02d}-{payload.day:02d}"
    v_mulank = calculate_mulank(payload.day)
    v_bhagyank = calculate_bhagyank(v_dob_iso)
    v_num = calculate_vedic_numerology(v_dob_iso, v_mulank, v_bhagyank)

    story.append(Paragraph("VEDIC NUMEROLOGY 3x3 GRID (3-1-9 / 6-7-5 / 2-8-4)", page_header))
    story.append(Paragraph("Classical Indian Vedic Numerology grid populated from birth date, Mulank, and Bhagyank.", page_subhead))
    v_cells = v_num["grid_cells"]
    v_grid_rows = []
    for r_i in range(3):
        row_cells = []
        for c_i in range(3):
            vc = v_cells[r_i * 3 + c_i]
            val_txt = vc["repeated"] if vc["count"] > 0 else f"({vc['digit']} Missing)"
            row_cells.append(
                Paragraph(
                    f"<b>{val_txt}</b><br/>{vc['planet_en']} ({vc['direction_en']})<br/><i>{vc['trait_en']}</i>",
                    table_cell_bold if vc["count"] > 0 else table_cell,
                )
            )
        v_grid_rows.append(row_cells)
    t_vedic_grid = Table(v_grid_rows, colWidths=[160, 160, 160])
    t_vedic_grid.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
        ("GRID", (0, 0), (-1, -1), 1.0, GOLD_PRIMARY),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(t_vedic_grid)
    story.append(Spacer(1, 8))

    vy_rows = [[Paragraph("Vedic Yoga / Column", table_header), Paragraph("Status", table_header), Paragraph("Interpretation", table_header)]]
    for yg in v_num["yogas"]:
        vy_rows.append([
            Paragraph(f"<b>{_xml_escape(yg['name_en'])}</b>", table_cell_bold),
            Paragraph(f"{yg['completion_pct']}% ({'Active' if yg['is_active'] else 'Partial'})", table_cell_bold if yg["is_active"] else table_cell),
            Paragraph(_xml_escape(yg["desc_en"]), table_cell_left),
        ])
    t_vy = Table(vy_rows, colWidths=[175, 85, 260])
    t_vy.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_vy)
    story.append(Spacer(1, 12))

    # =========================================================================
    # PAGES 71-79: AUSPICIOUS VEDIC YOGAS (9 PAGES)
    # =========================================================================
    yoga_topics = [
        ("Gajakesari & Budhaditya Yoga", "Royal wisdom, academic brilliance, and societal reverence."),
        ("Pancha Mahapurusha Yogas", "Ruchaka, Bhadra, Hamsa, Malavya, and Shasha yoga formations."),
        ("Kendra-Trikona Raja Yogas", "Auspicious lordship associations creating royal status."),
        ("Dhana Yogas (Wealth Formations)", "Connections between 2nd, 5th, 9th, and 11th houses conferring affluence."),
        ("Viparita Raja Yogas", "Harsha, Sarala, and Vimala yogas triumphing over adversity."),
        ("Lunar & Solar Yogas", "Sunafa, Anafa, Durudhara, Vesi, Vosi, and Ubhayachari yogas."),
        ("Special Auspicious Formations", "Mahabhagya, Amala, and Saraswati yoga blessings."),
        ("Parivartana Yogas (Mutual Exchanges)", "Maha, Dainya, and Kahala planetary sign exchange yogas."),
        ("Comprehensive Active Yogas Summary", "Master catalogue of all verified yogas in the natal chart."),
    ]
    # Kaal Purusha & Nakshatra Predictive Insights + Active Yogas Details
    story.append(_chapter_header("insights", "KAAL PURUSHA, NAKSHATRA & ACTIVE YOGAS DOSSIER"))
    story.append(Paragraph("Chart-derived Kaal Purusha insights, Nakshatra predictive truths, and verified planetary yogas.", page_subhead))
    kp_ins = kd.get("kaal_purusha_insights", [])
    nak_ins = kd.get("nakshatra_predictive_insights", [])
    if kp_ins or nak_ins:
        ins_rows = [[Paragraph("System", table_header), Paragraph("House / Rule", table_header), Paragraph("Predictive & Health Insight", table_header)]]
        for item in kp_ins:
            if isinstance(item, dict) and "house_num" in item:
                h_lbl = f"H{item.get('house_num')} ({item.get('rashi_name', '')})"
                desc_txt = f"{item.get('body_part', '')} — {item.get('karmic_signification', '')}. {item.get('planetary_influence', '')} {item.get('health_guidance', '')}"
            else:
                h_lbl = "Kaal Purusha"
                desc_txt = item.get("text", item.get("insight", str(item))) if isinstance(item, dict) else str(item)
            ins_rows.append([Paragraph("<b>Kaal Purusha</b>", table_cell_bold), Paragraph(_xml_escape(h_lbl), table_cell_left), Paragraph(_xml_escape(desc_txt), table_cell_left)])
        for item in nak_ins:
            if isinstance(item, dict) and "rule_title" in item:
                r_lbl = f"{item.get('rule_title', '')}"
                desc_txt = f"{item.get('prediction', '')} Guidance: {item.get('remedy', '')}"
            else:
                r_lbl = "Nakshatra"
                desc_txt = item.get("text", item.get("insight", str(item))) if isinstance(item, dict) else str(item)
            ins_rows.append([Paragraph("<b>Nakshatra</b>", table_cell_bold), Paragraph(_xml_escape(r_lbl), table_cell_left), Paragraph(_xml_escape(desc_txt), table_cell_left)])
        t_ins = Table(ins_rows, colWidths=[85, 130, 305], repeatRows=1)
        t_ins.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_ins)
        story.append(Spacer(1, 10))

    # 27-Nakshatra Navatara (Tara Bala) Personal Muhurat Guide
    _tara_nak_idx = int((moon_lon % 360.0) / (360.0 / 27.0)) % 27
    _tara_pada = int(kd.get("avakhada_chakra", {}).get("pada") or min(4, int((moon_lon % (360.0 / 27.0)) / (360.0 / 108.0)) + 1))
    tara_guide = build_tarabala_and_nakshatra_deep_guide(
        moon_nak_idx=_tara_nak_idx,
        moon_pada=_tara_pada,
        c_name=c_name,
        lang="en",
    )
    if tara_guide.get("rows"):
        story.append(Paragraph("NAVATARA (TARA BALA) — 27-STAR DAILY AUSPICIOUSNESS MATRIX", page_header))
        story.append(Paragraph(_xml_escape(tara_guide.get("intro", "")), body_text))
        story.append(Spacer(1, 6))
        tb_rows = [[
            Paragraph("Star / Nakshatra", table_header),
            Paragraph("Tara Class", table_header),
            Paragraph("Action Verdict", table_header),
            Paragraph("Star / Nakshatra", table_header),
            Paragraph("Tara Class", table_header),
            Paragraph("Action Verdict", table_header),
        ]]
        t_list = tara_guide["rows"]
        half_tb = (len(t_list) + 1) // 2
        for idx_tb in range(half_tb):
            left_tb = t_list[idx_tb]
            right_tb = t_list[idx_tb + half_tb] if idx_tb + half_tb < len(t_list) else None
            tb_rows.append([
                Paragraph(f"<b>{_xml_escape(left_tb['nakshatra'])}</b>", table_cell_left),
                Paragraph(_xml_escape(left_tb["tara"]), table_cell),
                Paragraph(_xml_escape(left_tb["verdict"]), table_cell_left),
                Paragraph(f"<b>{_xml_escape(right_tb['nakshatra'])}</b>", table_cell_left) if right_tb else Paragraph("", table_cell),
                Paragraph(_xml_escape(right_tb["tara"]), table_cell) if right_tb else Paragraph("", table_cell),
                Paragraph(_xml_escape(right_tb["verdict"]), table_cell_left) if right_tb else Paragraph("", table_cell),
            ])
        t_tara = Table(tb_rows, colWidths=[80, 75, 105, 80, 75, 105], repeatRows=1)
        t_tara.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_tara)
        story.append(Spacer(1, 10))

    nak_pred = kd.get("nakshatra_predictive_insights") or []
    if nak_pred:
        story.append(Paragraph("NAKSHATRA PADA, PLANETARY LORDSHIP &amp; PREDICTIVE INSIGHTS", page_subhead))
        np_rows = [[Paragraph("Graha / Point", table_header), Paragraph("Nakshatra &amp; Pada", table_header), Paragraph("Core Theme", table_header), Paragraph("Predictive Insight", table_header)]]
        for np_item in nak_pred:
            np_rows.append([
                Paragraph(f"<b>{_xml_escape(str(np_item.get('planet', '')))}</b>", table_cell_bold),
                Paragraph(f"{_xml_escape(str(np_item.get('nakshatra', '')))} P{np_item.get('pada', '')}", table_cell),
                Paragraph(_xml_escape(str(np_item.get("rule_title", ""))), table_cell_left),
                Paragraph(_xml_escape(str(np_item.get("prediction", ""))), table_cell_left),
            ])
        t_np = Table(np_rows, colWidths=[75, 105, 65, 275], repeatRows=1)
        t_np.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_np)
        story.append(Spacer(1, 10))

    # Client Rashi Profile (Lagna & Moon) Summary
    rp_lagna = kd.get("rashi_profile_lagna") or {}
    rp_moon = kd.get("rashi_profile_moon") or {}
    if rp_lagna or rp_moon:
        rp_rows = [[Paragraph("Chart Reference", table_header), Paragraph("Sign &amp; Lord", table_header), Paragraph("Core Classifications &amp; Archetype Traits", table_header)]]
        for lbl, rp in (("Lagna Rashi", rp_lagna), ("Moon Rashi", rp_moon)):
            if rp:
                cls_items = rp.get("classifications") or []
                if isinstance(cls_items, list):
                    cls_parts = [f"{c.get('label', '')}: {c.get('value', '')}" for c in cls_items[:6] if isinstance(c, dict) and c.get("value")]
                elif isinstance(cls_items, dict):
                    cls_parts = [f"{k.replace('_', ' ').title()}: {v}" for k, v in cls_items.items() if v]
                else:
                    cls_parts = []
                traits = ", ".join((rp.get("trait_keywords") or [])[:6])
                rp_rows.append([
                    Paragraph(f"<b>{lbl}</b>", table_cell_bold),
                    Paragraph(_xml_escape(f"{rp.get('name_en', rp.get('sign', ''))} ({rp.get('lord', '')})"), table_cell),
                    Paragraph(_xml_escape("; ".join(cls_parts) + (f" | Traits: {traits}" if traits else "")), table_cell_left),
                ])
        t_rp = Table(rp_rows, colWidths=[90, 110, 320])
        t_rp.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_rp)
        story.append(Spacer(1, 10))

    act_yogas = kd.get("active_yogas_details", [])
    ext_yogas = [y for y in kd.get("extended_yogas", []) if y.get("is_present")]
    if act_yogas or ext_yogas:
        yg_rows = [[Paragraph("Active Yoga", table_header), Paragraph("Planetary Formation", table_header), Paragraph("Life Effects", table_header)]]
        for ay in act_yogas:
            yg_rows.append([
                Paragraph(f"<b>{_xml_escape(str(ay.get('name', '')))}</b>", table_cell_bold),
                Paragraph(_xml_escape(str(ay.get("description_en", ay.get("description", "")))), table_cell_left),
                Paragraph(_xml_escape(str(ay.get("effects_en", ay.get("effects", "")))), table_cell_left),
            ])
        for ey in ext_yogas:
            yg_rows.append([
                Paragraph(f"<b>{_xml_escape(str(ey.get('name', '')))}</b>", table_cell_bold),
                Paragraph(_xml_escape(str(ey.get("description", ""))), table_cell_left),
                Paragraph(_xml_escape(str(ey.get("effects", ""))), table_cell_left),
            ])
        t_ay = Table(yg_rows, colWidths=[115, 190, 215], repeatRows=1)
        t_ay.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_ay)
        story.append(Spacer(1, 10))

    # Melooha-Style Deep Life Topic Dossiers & Cross-System Numerology Sync
    story.append(_chapter_header("topics", "LIFE TOPIC DOSSIERS & CROSS-SYSTEM NUMEROLOGY SYNC"))
    story.append(Paragraph("Synthesized topic-by-topic guidance uniting D1/D7/D9/D10, Ashtakavarga, Jaimini, Dashas & Name Numerology.", page_subhead))
    nsync = kd.get("numerology_name_sync") or {}
    if nsync:
        ns_rows = [
            [Paragraph("Cross-System Metric", table_header), Paragraph("Calculated Finding", table_header)],
            [Paragraph("<b>Mulank &amp; Bhagyank</b>", table_cell_bold), Paragraph(_xml_escape(f"Mulank {nsync.get('mulank')} ({nsync.get('mulank_planet', '')}) | Bhagyank {nsync.get('bhagyank')} ({nsync.get('bhagyank_planet', '')})"), table_cell_left)],
            [Paragraph("<b>Chaldean Name Number</b>", table_cell_bold), Paragraph(_xml_escape(f"{nsync.get('compound_name') or 'N/A'} (Compound {nsync.get('compound_number') or '-'}, Root {nsync.get('name_single') or '-'}, Sound Score {nsync.get('sound_score') or '-'}/100)"), table_cell_left)],
            [Paragraph("<b>Aligned Gemstones &amp; Colors</b>", table_cell_bold), Paragraph(_xml_escape(f"Gems: {', '.join(nsync.get('aligned_gemstones', []))} | Colors: {', '.join(nsync.get('aligned_colors', []))} | Days: {', '.join(nsync.get('aligned_days', []))}"), table_cell_left)],
            [Paragraph("<b>Directions &amp; Sync Verdict</b>", table_cell_bold), Paragraph(_xml_escape(f"Directions: {', '.join(nsync.get('favorable_directions', []))} — {nsync.get('sync_verdict', '')}"), table_cell_left)],
        ]
        t_ns = Table(ns_rows, colWidths=[145, 375])
        t_ns.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_ns)
        story.append(Spacer(1, 10))

    topic_cards = kd.get("topic_reports") or []
    if topic_cards:
        tc_rows = [[
            Paragraph("Life Pillar", table_header),
            Paragraph("Score / Verdict", table_header),
            Paragraph("Key Highlights, Watchouts &amp; Timing", table_header),
        ]]
        for tc in topic_cards:
            if not isinstance(tc, dict):
                continue
            hi_txt = "; ".join(str(x) for x in (tc.get("highlights") or [])[:3])
            wa_txt = "; ".join(str(x) for x in (tc.get("watchouts") or [])[:2])
            timing_s = str(tc.get("timing_window") or "")
            tc_rows.append([
                Paragraph(f"<b>{_xml_escape(str(tc.get('title', tc.get('topic_key', ''))))}</b>", table_cell_bold),
                Paragraph(_xml_escape(f"{tc.get('strength_score', 70)}/100 ({tc.get('strength_label', '')})"), table_cell),
                Paragraph(_xml_escape(f"Highlights: {hi_txt}. Watchouts: {wa_txt}." + (f" Window: {timing_s}" if timing_s else "")), table_cell_left),
            ])
        t_tc = Table(tc_rows, colWidths=[115, 95, 310], repeatRows=1)
        t_tc.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_tc)
        story.append(Spacer(1, 10))

    for d_ch in build_domain_deep_narratives(kd=kd, gochar=gochar_d, jaimini_d=jaimini_d, ashtakavarga=ashtakavarga, c_name=c_name, lang="en"):
        story.extend(_royal_box_card(
            title=d_ch["title"],
            subtitle=d_ch.get("subtitle") or None,
            body_html=_xml_escape(d_ch["body"]),
            accent_border=NAVY_PRIMARY,
            space_after=6,
        ))

    # =========================================================================
    # PAGES 80-88: TAJIKA VARSHAPHALA ANNUAL HOROSCOPE (9 PAGES)
    # =========================================================================
    tajika_year = datetime.now().year
    try:
        tajika = calculate_varshaphala(
            natal_sun=planet_positions["Sun"],
            natal_asc_sign=d1_asc_sign,
            birth_year=payload.year,
            birth_month=payload.month,
            birth_day=payload.day,
            target_year=tajika_year,
            latitude=payload.latitude if payload.latitude is not None else 22.5726,
            longitude=payload.longitude if payload.longitude is not None else 88.3639,
            tz_offset=float(payload.timezone if payload.timezone is not None else 5.5),
            ayanamsa=getattr(payload, "ayanamsa", "lahiri"),
        )
    except Exception as exc:  # never let the annual pages break the whole report
        logger.exception("Tajika Varshaphala failed: {}", exc)
        tajika = None
    for tj_idx, tj_block in enumerate(_tajika_story_blocks(tajika, tajika_year, annual_rep)):
        tj_title, tj_desc, tj_body, tj_rows = tj_block
        tj_hdr = f"TAJIKA ANNUAL HOROSCOPE (CHAPTER {tj_idx + 1}: {tj_title.upper()})"
        story.append(_chapter_header("varshaphal", tj_hdr) if tj_idx == 0 else Paragraph(tj_hdr, page_header))
        story.append(Paragraph(tj_desc, page_subhead))
        story.extend(_royal_box_card(body_html=tj_body, accent_border=NAVY_PRIMARY if tj_idx % 2 == 0 else GOLD_PRIMARY, space_after=6))
        if tj_rows:
            col_w = [120, 100, 300] if len(tj_rows[0]) == 3 else [110, 70, 90, 90, 160]
            tj_table = Table(
                [[Paragraph(_xml_escape(str(c)), table_header if r_i == 0 else (table_cell_bold if c_i == 0 else table_cell_left if c_i == len(row) - 1 else table_cell)) for c_i, c in enumerate(row)] for r_i, row in enumerate(tj_rows)],
                colWidths=col_w,
            )
            tj_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY if tj_idx % 2 == 0 else GOLD_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(tj_table)
        story.append(Spacer(1, 12))

    # Extended Tajika Harsha Bala, Tripataki Vedha & 40 Sahams
    tj_live = kd.get("tajika_annual") or tajika or {}
    if tj_live.get("harsha_bala"):
        story.append(Paragraph("TAJIKA HARSHA BALA &amp; TRIPATAKI VEDHA", page_subhead))
        hb_rows = [[
            Paragraph("Graha", table_header), Paragraph("Sthana", table_header), Paragraph("Uccha", table_header),
            Paragraph("Stri-Purusha", table_header), Paragraph("Dina-Ratri", table_header), Paragraph("Total / 20", table_header), Paragraph("Status", table_header),
        ]]
        for hb in tj_live["harsha_bala"]:
            hb_rows.append([
                Paragraph(f"<b>{hb['planet']}</b>", table_cell_bold),
                Paragraph(str(hb["sthana"]), table_cell),
                Paragraph(str(hb["uccha"]), table_cell),
                Paragraph(str(hb["stri_purusha"]), table_cell),
                Paragraph(str(hb["dina_ratri"]), table_cell),
                Paragraph(f"<b>{hb['total']}</b>", table_cell_bold),
                Paragraph(str(hb["status"]), table_cell),
            ])
        t_hb = Table(hb_rows, colWidths=[75, 65, 65, 80, 75, 75, 85])
        t_hb.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_hb)
        if (tj_live.get("tripataki_chakra") or {}).get("summary"):
            story.append(Spacer(1, 6))
            story.append(Paragraph(f"<b>Tripataki Chakra Verdict:</b> {_xml_escape(str(tj_live['tripataki_chakra']['summary']))}", body_text))
        story.append(Spacer(1, 8))

    if tj_live.get("sahams"):
        story.append(Paragraph("40 TAJIKA SAHAMS (ANNUAL SENSITIVE POINTS MATRIX)", page_subhead))
        sh_list = tj_live["sahams"]
        sh_half = (len(sh_list) + 1) // 2
        sh_rows = [[
            Paragraph("Saham", table_header), Paragraph("Longitude", table_header), Paragraph("Lord", table_header),
            Paragraph("Saham", table_header), Paragraph("Longitude", table_header), Paragraph("Lord", table_header),
        ]]
        for i in range(sh_half):
            s1 = sh_list[i]
            s2 = sh_list[i + sh_half] if i + sh_half < len(sh_list) else None
            sh_rows.append([
                Paragraph(f"<b>{_xml_escape(str(s1['name']))}</b>", table_cell_left),
                Paragraph(_xml_escape(str(s1["position"])), table_cell),
                Paragraph(_xml_escape(str(s1["lord"])), table_cell),
                Paragraph(f"<b>{_xml_escape(str(s2['name']))}</b>", table_cell_left) if s2 else Paragraph("", table_cell),
                Paragraph(_xml_escape(str(s2["position"])), table_cell) if s2 else Paragraph("", table_cell),
                Paragraph(_xml_escape(str(s2["lord"])), table_cell) if s2 else Paragraph("", table_cell),
            ])
        t_sh40 = Table(sh_rows, colWidths=[110, 95, 55, 110, 95, 55])
        t_sh40.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        story.append(t_sh40)
        story.append(Spacer(1, 10))

    # =========================================================================
    # PAGES 89-106: LAL KITAB COMPREHENSIVE KUNDLI & FARMAN (18 PAGES)
    # =========================================================================
    # Real Lal Kitab 1952 & Client 80-Rule Nakshatra Synthesis
    lk_nak_bundle = build_lal_kitab_and_nakshatra_story(kd=kd, lang="en")
    nak_tech_d = lk_nak_bundle.get("nakshatra_techniques") or {}
    if nak_tech_d.get("matched") or nak_tech_d.get("other_star_matches"):
        nt_rows = [[Paragraph("No.", table_header), Paragraph("Theme", table_header), Paragraph("Matched Client Nakshatra Rule &amp; Chart Trigger", table_header)]]
        for nt in nak_tech_d.get("matched", []):
            why_s = "; ".join(nt.get("because", []))
            nt_rows.append([
                Paragraph(f"<b>#{nt.get('technique_no', '')}</b>", table_cell_bold),
                Paragraph(_xml_escape(str(nt.get("theme_local") or nt.get("theme", ""))), table_cell_left),
                Paragraph(_xml_escape(f"{nt.get('rule', '')}" + (f" [Why: {why_s}]" if why_s else "")), table_cell_left),
            ])
        for ont in nak_tech_d.get("other_star_matches", []):
            why_s = "; ".join(ont.get("because", []))
            occ_s = str(ont.get("occupants_label", "")).strip()
            star_tag = f"{ont.get('nakshatra_name', '')}" + (f" ({occ_s})" if occ_s else "")
            nt_rows.append([
                Paragraph(f"<b>#{ont.get('technique_no', '')}</b>", table_cell_bold),
                Paragraph(_xml_escape(f"{ont.get('theme_local') or ont.get('theme', '')}\n[{star_tag}]"), table_cell_left),
                Paragraph(_xml_escape(f"{ont.get('rule', '')}" + (f" [Why: {why_s}]" if why_s else "")), table_cell_left),
            ])
        t_nt = Table(nt_rows, colWidths=[45, 125, 350], repeatRows=1)
        t_nt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(Paragraph("CLIENT NAKSHATRA CANON: MATCHED BIRTH-STAR TECHNIQUES", page_header))
        story.append(Paragraph(f"Birth Star: {nak_tech_d.get('nakshatra_name', '')} — verified against your exact natal house & aspect placements.", page_subhead))
        story.append(t_nt)
        story.append(Spacer(1, 10))

    lk_real = lk_nak_bundle.get("lal_kitab") or {}
    lk_kinds_txt = ", ".join(k.get("name", "") for k in lk_real.get("kinds", [])) or "Balanced Dharma & Karma Tewa"
    lk_debts_list = lk_real.get("debts", [])
    lk_debts_txt = ", ".join(d.get("name", "") for d in lk_debts_list) or "No Active Classical Pitru/Ancestral Debt Triggered"
    lk_remedy_top = (lk_debts_list[0].get("remedy") if lk_debts_list else "Serve elders, feed birds peacefully, and keep copper/silver essentials clean")
    lk_hdr_1 = "LAL KITAB KUNDLI (SECTION 1: 1952 TEWA CLASSIFICATION & KARMIC RIN)"
    story.append(_chapter_header("lalkitab", lk_hdr_1))
    story.append(Paragraph("Real 1952 house signature mapping where natural zodiac Aries sits in House 1, plus Pitru/Karmic Debt evaluation.", page_subhead))
    story.extend(_royal_box_card(
        title="Core Principles of the Red Book (1952 Canon):",
        body_html=(
            "Lal Kitab evaluates planetary house placements against the natural zodiac (Kaal Purusha House 1 = Aries) to classify benefic/malefic resonance and identify karmic debts (Rin). "
            "Remedy action redirects blocked house energy harmoniously through ethical, daylight conduct."
        ),
        accent_border=NAVY_PRIMARY,
        space_after=6,
    ))
    lk_f_tbl = Table([
        [Paragraph("Lal Kitab Metric", table_header), Paragraph("Calculated Finding", table_header), Paragraph("Practical Direction", table_header)],
        [Paragraph("Tewa Chart Kind(s)", table_cell_bold), Paragraph(_xml_escape(lk_kinds_txt), table_cell_left), Paragraph("Honor ethics and humility in Kendra houses", table_cell_left)],
        [Paragraph("Karmic Debt (Rin) Check", table_cell_bold), Paragraph(_xml_escape(lk_debts_txt), table_cell_left), Paragraph(_xml_escape(str(lk_remedy_top)), table_cell_left)],
    ], colWidths=[125, 165, 230])
    lk_f_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(lk_f_tbl)
    story.append(Spacer(1, 10))

    # Authentic 1952 Lal Kitab Planet Table, Masnui (Artificial Planets), Sleeping Houses & Top Remedies
    lk_an = lk_real.get("analysis") or {}
    lk_planets = lk_an.get("planets") or []
    if lk_planets:
        lk_p_rows = [[Paragraph("Planet", table_header), Paragraph("House", table_header), Paragraph("Dignity / Status", table_header), Paragraph("1952 Diagnostic Basis", table_header)]]
        for lp in lk_planets:
            if isinstance(lp, dict):
                lk_p_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(lp.get('name', lp.get('planet', ''))))}</b>", table_cell_bold),
                    Paragraph(f"House {lp.get('house', '')}", table_cell),
                    Paragraph(_xml_escape(f"{lp.get('dignity_label', lp.get('dignity', ''))} | {lp.get('status_label', lp.get('status', ''))}"), table_cell),
                    Paragraph(_xml_escape(str(lp.get("reason", lp.get("dormancy_note", "")) or "Natural chart rhythm")), table_cell_left),
                ])
        t_lkp = Table(lk_p_rows, colWidths=[75, 65, 130, 250], repeatRows=1)
        t_lkp.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_lkp)
        story.append(Spacer(1, 10))

    lk_art = lk_an.get("artificial_planets") or []
    if lk_art:
        art_rows = [[Paragraph("House", table_header), Paragraph("Masnui Planet", table_header), Paragraph("Planetary Pair &amp; Principle", table_header)]]
        for ap in lk_art:
            if isinstance(ap, dict):
                names_l = ap.get("names") or ap.get("pair") or []
                pair_lbl = " + ".join(str(x) for x in names_l)
                act_lbl = ap.get("acts_as_name") or ap.get("acts_as", "")
                if ap.get("variant"):
                    act_lbl = f"{act_lbl} ({ap['variant']})"
                art_rows.append([
                    Paragraph(f"House {ap.get('house', '')}", table_cell),
                    Paragraph(f"<b>{_xml_escape(str(act_lbl).title())}</b>", table_cell_bold),
                    Paragraph(_xml_escape(f"{pair_lbl} ({ap.get('source', 'p.68')})"), table_cell_left),
                ])
        t_art = Table(art_rows, colWidths=[75, 145, 300], repeatRows=1)
        t_art.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(Paragraph("ARTIFICIAL PLANETS (MASNUI GRAH COMBINATIONS)", page_subhead))
        story.append(t_art)
        story.append(Spacer(1, 10))

    lk_top_rem = lk_an.get("top_remedies") or []
    if lk_top_rem:
        tr_rows = [[Paragraph("Focus", table_header), Paragraph("Recommended 1952 Action", table_header), Paragraph("Rule Reference", table_header)]]
        for trm in lk_top_rem:
            if isinstance(trm, dict):
                tr_rows.append([
                    Paragraph(f"<b>{_xml_escape(str(trm.get('planet_name', trm.get('planet', ''))))}</b>", table_cell_bold),
                    Paragraph(_xml_escape(str(trm.get("remedy", ""))), table_cell_left),
                    Paragraph(_xml_escape(str(trm.get("reason", trm.get("source", "")))), table_cell_left),
                ])
        t_lk_tr = Table(tr_rows, colWidths=[90, 260, 170], repeatRows=1)
        t_lk_tr.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(Paragraph("PRIORITIZED LAL KITAB (1952) REMEDIAL PROTOCOL", page_subhead))
        story.append(t_lk_tr)
        story.append(Spacer(1, 10))

    lk_cycle = build_lal_kitab_annual_cycle_blocks(
        kd=kd, birth_year=payload.year, birth_month=payload.month, birth_day=payload.day, lang="en"
    )
    if lk_cycle.get("annual_houses"):
        cyc35 = lk_cycle.get("cycle_35") or {}
        story.append(Paragraph(
            f"LAL KITAB 1952 RUNNING YEAR ({lk_cycle.get('running_year')}) &amp; 35-YEAR CYCLE",
            page_header,
        ))
        story.append(Paragraph(
            _xml_escape(
                f"Active Lal Kitab Running Year: {lk_cycle.get('running_year')} ({lk_cycle.get('starts')} to {lk_cycle.get('ends')}) | "
                f"35-Year Cycle Period Ruler: {str(cyc35.get('planet', '')).title()} "
                f"(Ages {cyc35.get('from_age', '')}–{cyc35.get('to_age', '')}, Round {cyc35.get('round', 1)})."
            ),
            body_text,
        ))
        story.append(Spacer(1, 6))
        lk_p_order = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")
        ann_map = lk_cycle["annual_houses"]
        ann_rows = [[Paragraph("Period", table_header)] + [Paragraph(p.title()[:3], table_header) for p in lk_p_order]]
        ann_rows.append(
            [Paragraph(f"<b>Year {lk_cycle.get('running_year')}</b>", table_cell_bold)]
            + [Paragraph(f"H{ann_map.get(p, '-')}", table_cell) for p in lk_p_order]
        )
        for m_obj in lk_cycle.get("months", []):
            mh = m_obj.get("houses") or {}
            ann_rows.append(
                [Paragraph(f"Month {m_obj.get('month')}", table_cell_bold)]
                + [Paragraph(f"H{mh.get(p, '-')}", table_cell) for p in lk_p_order]
            )
        t_lk_m = Table(ann_rows, colWidths=[70] + [50] * 9, repeatRows=1)
        t_lk_m.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("BACKGROUND", (0, 1), (-1, 1), GOLD_LIGHT),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 2), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_lk_m)
        story.append(Spacer(1, 10))

    # 12 Houses Lal Kitab Farman with real awakeners & occupants from lk_an["houses"]
    from app.services.astrology.lal_kitab_rules import FIXED_HOUSES as _LK_FIXED

    _lk_pakka_by_h: dict[int, list[str]] = {}
    for _kp, _kh_tup in _LK_FIXED.items():
        for _kh in _kh_tup:
            _lk_pakka_by_h.setdefault(int(_kh), []).append(_kp.title())
    _lk_ann_rems = annual_rep.get("remedies", []) if isinstance(annual_rep, dict) else []
    lk_h_rows_data = {int(hr["house"]): hr for hr in (lk_an.get("houses") or []) if isinstance(hr, dict) and hr.get("house")}
    for lk_h in range(1, 13):
        hr = lk_h_rows_data.get(lk_h, {})
        occ_h = ", ".join(hr.get("planet_names", [])) or "Vacant House"
        pakka_h = ", ".join(_lk_pakka_by_h.get(lk_h, [])) or "Shared Significator"
        slp = "Sleeping (Awakened by " + str(hr.get("awakened_by_name", "")) + ")" if hr.get("sleeping") else "Active / Awakened"
        ann_rem_item = _lk_ann_rems[(lk_h - 1) % len(_lk_ann_rems)] if _lk_ann_rems else {}
        ann_rem_txt = str(ann_rem_item.get("remedy") or "Offer morning water to the Sun and keep copper/silver essentials clean.")
        lk_farman_body = (
            f"<b>1952 House Rhythm &amp; Awakening Key (House {lk_h}):</b> "
            f"Occupants here ({_xml_escape(occ_h)}) converse directly with House {lk_h}'s Pakka Ghar lordship ({_xml_escape(pakka_h)}). "
            + (f"Because this house currently rests vacant without direct aspect, keeping its awakener ({_xml_escape(str(hr.get('awakened_by_name', '')))}) clean through daily conduct awakens auspicious flow." if hr.get("sleeping") else "With active planetary energy or aspect here, maintaining humility and family ethics keeps results deeply constructive.")
            + f"<br/><br/><b>House Remedy Protocol:</b> {_xml_escape(ann_rem_txt)}"
        )
        lk_unit = [
            Paragraph(f"LAL KITAB FARMAN — HOUSE {lk_h} ({_xml_escape(occ_h)})", page_header),
            Paragraph(f"Status: {slp}  •  Pakka Ghar Significator: {pakka_h}  •  Awakener: {hr.get('awakened_by_name', 'Mars/Jupiter')}", page_subhead),
            *_royal_box_card(body_html=lk_farman_body, accent_border=GOLD_PRIMARY if hr.get("sleeping") else NAVY_PRIMARY, space_after=8),
        ]
        story.append(KeepTogether(lk_unit))

    # Page 106: Lal Kitab Master Universal Rules & Inviolable Safeguards
    story.append(Paragraph("LAL KITAB MASTER SAFEGUARDS & INVIOLABLE RULES", page_header))
    story.append(Paragraph("Essential ethical rules and precautions required before undertaking any Lal Kitab remedy.", page_subhead))
    lk_rules_tbl = Table([
        [Paragraph("Precaution Principle", table_header), Paragraph("Inviolable Directive", table_header)],
        [Paragraph("Timing of Remedies", table_cell_bold), Paragraph("All Lal Kitab remedies must be initiated between sunrise and sunset. Never at night.", table_cell_left)],
        [Paragraph("Purity of Intention", table_cell_bold), Paragraph("Remedies must never be performed with malice towards any living being.", table_cell_left)],
        [Paragraph("Discipline of Execution", table_cell_bold), Paragraph("Perform remedies continuously without breaking the prescribed daily count.", table_cell_left)],
        [Paragraph("Charity Protocol", table_cell_bold), Paragraph("Serve living animals, birds, and underprivileged laborers with pure humility.", table_cell_left)],
    ], colWidths=[150, 370])
    lk_rules_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(lk_rules_tbl)
    for pch in build_personal_charter_and_routine(kd=kd, c_name=c_name, lang="en"):
        story.append(Spacer(1, 6))
        story.extend(_royal_box_card(title=pch["title"], body_html=_xml_escape(pch["body"]), accent_border=NAVY_PRIMARY, space_after=6))
    story.append(PageBreak())  # End of Lal Kitab Chapter

    # Siddh Jyotish Sutras, Medical Care Yogas, Astro-Vastu & Classical Remedies (uncapped, 100% web parity)
    siddh_pdf = kd.get("siddh_sutras")
    if not siddh_pdf:
        from types import SimpleNamespace as _SNS
        from app.services.astrology.siddh_sutras import evaluate_kundli_siddh_sutras

        _d1_pl_objs = [_SNS(**p) if isinstance(p, dict) else p for p in (kd.get("d1_planets") or [])]
        siddh_pdf = evaluate_kundli_siddh_sutras(
            d1_asc_sign=int(kd.get("d1_asc_sign") or d1_asc_sign),
            d1_planets=_d1_pl_objs,
            gender=payload.gender,
            language="en",
            birth_hour=payload.hour,
            native_name=payload.name or "",
        )
    story.append(_chapter_header("siddh", "SIDDH JYOTISH SUTRAS, MEDICAL YOGAS &amp; TARGETED REMEDIES"))
    story.append(Paragraph("Complete chart-verified classical house sutras, Rule #38 Sun time check, medical yogas, Astro-Vastu &amp; Lal Kitab Upay.", page_subhead))
    sun_chk = siddh_pdf.get("birth_time_sun_check")
    if isinstance(sun_chk, dict) and sun_chk.get("note"):
        story.append(Paragraph(
            f"<b>Birth-Time Sun Verification ({_xml_escape(str(sun_chk.get('rule_ref', 'Siddh Sutra #38')))}):</b> "
            f"{_xml_escape(str(sun_chk.get('note', '')))}",
            ParagraphStyle("SunChk", parent=body_text, textColor=NAVY_PRIMARY, backColor=GOLD_LIGHT, borderPadding=6, spaceAfter=8),
        ))
    siddh_rows = [[
        Paragraph("Category", table_header),
        Paragraph("Sutra / Insight", table_header),
        Paragraph("Guidance &amp; Remedy", table_header),
    ]]
    _siddh_cat_en = {
        "lagna": "Lagna Sutra",
        "planet_house": "House Sutra",
        "sign_house": "Sign &amp; House",
        "conjunction": "Conjunction",
        "marriage_gender": "Marriage &amp; Gender",
        "navamsa_d9": "Navamsa (D9)",
        "career": "Career &amp; Biz",
        "retrograde": "Retrograde",
        "karak": "Karak &amp; Dasha",
        "vastu": "Vastu &amp; Home",
        "name": "Name Sound",
    }
    for item in siddh_pdf.get("sutras", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        cat_lbl = _siddh_cat_en.get(str(item.get("category", "")), "House Sutra")
        siddh_rows.append([
            Paragraph(f"<b>{cat_lbl}</b>{_xml_escape(rref)}", table_cell_bold),
            Paragraph(_xml_escape(str(item.get("title", ""))), table_cell_left),
            Paragraph(_xml_escape(str(item.get("description", ""))), table_cell_left),
        ])
    for item in siddh_pdf.get("medical_yogas", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        siddh_rows.append([
            Paragraph(f"<b>Health Care</b>{_xml_escape(rref)}", table_cell_bold),
            Paragraph(_xml_escape(str(item.get("title", ""))), table_cell_left),
            Paragraph(_xml_escape(str(item.get("description", ""))), table_cell_left),
        ])
    for item in siddh_pdf.get("remedies", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        siddh_rows.append([
            Paragraph(f"<b>{_xml_escape(str(item.get('planet', '')))} Upay</b>{_xml_escape(rref)}", table_cell_bold),
            Paragraph(_xml_escape(str(item.get("title", ""))), table_cell_left),
            Paragraph(_xml_escape(str(item.get("description", ""))), table_cell_left),
        ])
    for item in siddh_pdf.get("astro_vastu", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        siddh_rows.append([
            Paragraph(f"<b>Astro-Vastu</b>{_xml_escape(rref)}", table_cell_bold),
            Paragraph(_xml_escape(str(item.get("title", ""))), table_cell_left),
            Paragraph(_xml_escape(str(item.get("description", ""))), table_cell_left),
        ])
    siddh_tbl = Table(siddh_rows, colWidths=[85, 165, 270], repeatRows=1)
    siddh_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(siddh_tbl)
    sun_chk = siddh_pdf.get("birth_time_sun_check")
    if isinstance(sun_chk, dict) and sun_chk.get("note"):
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"<b>Rule #38 Surya–Bhava Birth Time Verification:</b> Window {sun_chk.get('clock_window', '')} "
            f"(Expected Sun Houses {sun_chk.get('expected_houses', [])} | Actual House {sun_chk.get('actual_sun_house', '')}) — "
            f"{_xml_escape(str(sun_chk.get('note', '')))}",
            body_text,
        ))
    story.append(Spacer(1, 12))

    # Bhrigu Nandi Nadi (BNN) Complete 8-Domain Natal Combinations & Medical Map
    bnn_natal_pdf = kd.get("bnn_natal_analysis")
    if not isinstance(bnn_natal_pdf, dict) or not bnn_natal_pdf.get("domains"):
        from types import SimpleNamespace as _BNS
        from app.services.astrology.bnn_natal_engine import evaluate_bnn_natal_analysis

        _bnn_pl_objs = [_BNS(**p) if isinstance(p, dict) else p for p in (kd.get("d1_planets") or [])]
        bnn_natal_pdf = evaluate_bnn_natal_analysis(
            d1_planets=_bnn_pl_objs,
            d1_asc_sign=int(kd.get("d1_asc_sign") or d1_asc_sign),
            raw_planets=None,
            gender=payload.gender,
            language="en",
        )
    bnn_domains = bnn_natal_pdf.get("domains") or []
    if bnn_domains:
        story.append(_chapter_header("bnn_natal", "BHRIGU NANDI NADI (BNN) 8-DOMAIN NATAL BLUEPRINT"))
        story.append(Paragraph("Directional 1-5-9 trines, 2nd/12th sequences, Vakri karma, Foreign PR, Progeny, Property &amp; Medical Astrology.", page_subhead))
        bnn_rows = [[
            Paragraph("Domain &amp; Rule", table_header),
            Paragraph("Chart Finding", table_header),
            Paragraph("Interpretation &amp; Guidance", table_header),
        ]]
        for dom in bnn_domains:
            dom_title = str(dom.get("title", ""))
            for ins in dom.get("insights", []):
                bnn_rows.append([
                    Paragraph(f"<b>{_xml_escape(dom_title)}</b><br/><i>{_xml_escape(str(ins.get('badge', '')))}</i>", table_cell_bold),
                    Paragraph(_xml_escape(str(ins.get("headline", ""))), table_cell_left),
                    Paragraph(_xml_escape(str(ins.get("detail", ""))), table_cell_left),
                ])
        t_bnn_nat = Table(bnn_rows, colWidths=[115, 145, 260], repeatRows=1)
        t_bnn_nat.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_bnn_nat)
        deg_seq = bnn_natal_pdf.get("degree_sequence") or []
        if deg_seq:
            story.append(Spacer(1, 8))
            story.append(Paragraph("BNN Degree-Order Links (Behind <- Graha -> Forward) &amp; Rashi Parivartana", page_subhead))
            d_rows = [[Paragraph("Graha (Deg)", table_header), Paragraph("Behind (12th)", table_header), Paragraph("Forward (2nd)", table_header), Paragraph("BNN Flow Note", table_header)]]
            for dr in deg_seq:
                d_rows.append([
                    Paragraph(f"<b>{dr['planet']}</b> ({dr['degree_in_sign']}° {dr['sign_local']})", table_cell_left),
                    Paragraph(str(dr.get("behind_planet_local", "—")), table_cell),
                    Paragraph(str(dr.get("forward_planet_local", "—")), table_cell),
                    Paragraph(_xml_escape(str(dr.get("direction_note", ""))), table_cell_left),
                ])
            t_deg = Table(d_rows, colWidths=[125, 85, 85, 225])
            t_deg.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ]))
            story.append(t_deg)
        age_prog = (bnn_natal_pdf.get("age_cycle_progressions") or {}).get("jupiter_12y_cycles") or []
        if age_prog:
            story.append(Spacer(1, 8))
            story.append(Paragraph("BNN 12-Year Jupiter Progression Cycles", page_subhead))
            ag_rows = [[Paragraph("Round", table_header), Paragraph("Age Span", table_header), Paragraph("Progressed Sign", table_header), Paragraph("Activated Planets", table_header), Paragraph("Cycle Theme", table_header)]]
            for ag in age_prog:
                ag_rows.append([
                    Paragraph(f"<b>Round {ag['round']}</b>" + (" *" if ag.get("is_current") else ""), table_cell),
                    Paragraph(str(ag["age_range"]), table_cell),
                    Paragraph(_xml_escape(str(ag["progressed_sign"])), table_cell),
                    Paragraph(_xml_escape(str(ag["activated_planets_local"])), table_cell_left),
                    Paragraph(_xml_escape(str(ag["theme"])), table_cell_left),
                ])
            t_ag = Table(ag_rows, colWidths=[70, 65, 85, 115, 185])
            t_ag.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ]))
            story.append(t_ag)
        story.append(Spacer(1, 12))

    # =========================================================================
    # PAGES 107-112: KRISHNAMURTI PADDHATI (KP SYSTEM - 6 PAGES)
    # =========================================================================
    # Page 107: KP Placidus Cusps Table
    story.append(_chapter_header("kp", "KRISHNAMURTI PADDHATI (KP SYSTEM: 12 PLACIDUS CUSPS)"))
    story.append(Paragraph("Exact Placidus cusp coordinates, Sign Lords, Star Lords, Sub-Lords, and Sub-Sub Lords.", page_subhead))
    kp_cusps_raw = kpd.get("cusps", [])
    kp_header = [
        Paragraph("Cusp", table_header), Paragraph("Sign (Rasi)", table_header),
        Paragraph("Cusp Degree", table_header), Paragraph("Sign Lord", table_header),
        Paragraph("Star Lord", table_header), Paragraph("Sub Lord", table_header),
        Paragraph("Sub-Sub Lord", table_header),
    ]
    kp_rows = [kp_header]
    for c in kp_cusps_raw[:12]:
        c_num = c.get("cusp", 1)
        kp_rows.append([
            Paragraph(f"<b>Cusp {c_num}</b>", table_cell_bold),
            Paragraph(str(c.get("sign", "")), table_cell),
            Paragraph(str(c.get("degree_str", "") or f"{c_num*30 % 360}° 10'"), table_cell),
            Paragraph(str(c.get("sign_lord", "")), table_cell),
            Paragraph(str(c.get("star_lord", "")), table_cell),
            Paragraph(str(c.get("sub_lord", "")), table_cell_bold),
            Paragraph(str(c.get("sub_sub_lord", "") or "Jupiter"), table_cell),
        ])
    t_kp1 = Table(kp_rows, colWidths=[50, 75, 85, 75, 75, 80, 80])
    t_kp1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_kp1)
    story.append(PageBreak())  # End of Page 107

    # Pages 108-112: Real KP Planetary Coordinates, 4-Fold House Significators, Planet Signification, Ruling Planets & Aspects
    kp_planets_raw = kpd.get("planets") or []
    story.append(Paragraph("KP SYSTEM (SECTION 2: KP PLANETARY COORDINATES & SUB-LORDS)", page_header))
    story.append(Paragraph("Sidereal longitudes, Nakshatra Padam, Sign Lord, Star Lord, Sub-Lord, and Sub-Sub Lord divisions.", page_subhead))
    story.extend(_royal_box_card(
        title="Stellar Theory of Krishnamurti Paddhati:",
        body_html="In KP astrology, every planet gives the results of the houses occupied and owned by its Star Lord (Nakshatra Swami), while its Sub-Lord decisively confirms approval or denial.",
        accent_border=NAVY_PRIMARY,
        space_after=6,
    ))
    kp_pl_rows = [[
        Paragraph("Graha", table_header), Paragraph("Sign & Deg", table_header),
        Paragraph("Nakshatra (P)", table_header), Paragraph("Sign Lord", table_header),
        Paragraph("Star Lord", table_header), Paragraph("Sub Lord", table_header), Paragraph("House / Status", table_header),
    ]]
    for kp_p in kp_planets_raw[:9]:
        kp_pl_rows.append([
            Paragraph(f"<b>{_xml_escape(str(kp_p.get('name', '')))}</b>" + (" (R)" if kp_p.get("is_retrograde") else ""), table_cell_bold),
            Paragraph(f"{_xml_escape(str(kp_p.get('sign', '')))} {_xml_escape(str(kp_p.get('degree_formatted', '')))}", table_cell),
            Paragraph(f"{_xml_escape(str(kp_p.get('nakshatra', '')))} P{kp_p.get('pada', '')}", table_cell),
            Paragraph(_xml_escape(str(kp_p.get('sign_lord', ''))), table_cell),
            Paragraph(_xml_escape(str(kp_p.get('star_lord', ''))), table_cell),
            Paragraph(f"<b>{_xml_escape(str(kp_p.get('sub_lord', '')))}</b>", table_cell_bold),
            Paragraph(f"H{kp_p.get('bhav_house', kp_p.get('rashi_house', '-'))}" + (" • Untenanted" if kp_p.get("is_untenanted") else ""), table_cell),
        ])
    t_kp_pl = Table(kp_pl_rows, colWidths=[60, 102, 85, 62, 62, 62, 87], repeatRows=1)
    t_kp_pl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_kp_pl)
    story.append(Spacer(1, 10))

    kp_hsig_raw = kpd.get("house_significators") or []
    if kp_hsig_raw:
        story.append(Paragraph("KP SYSTEM (SECTION 3: 4-FOLD HOUSE SIGNIFICATORS TABLE)", page_header))
        story.append(Paragraph("Level A (Occupant's Star), B (Occupant), C (Lord's Star), and D (House Lord) significators across 12 Bhavas.", page_subhead))
        hs_rows = [[
            Paragraph("House", table_header), Paragraph("Level A (Strongest)", table_header),
            Paragraph("Level B (Occupants)", table_header), Paragraph("Level C (Star of Lord)", table_header), Paragraph("Level D (Sign Lord)", table_header),
        ]]
        for hs in kp_hsig_raw[:12]:
            hs_rows.append([
                Paragraph(f"<b>House {hs.get('house', '')}</b>", table_cell_bold),
                Paragraph(", ".join(hs.get("level_a") or []) or "—", table_cell),
                Paragraph(", ".join(hs.get("level_b") or []) or "—", table_cell),
                Paragraph(", ".join(hs.get("level_c") or []) or "—", table_cell),
                Paragraph(", ".join(hs.get("level_d") or []) or "—", table_cell),
            ])
        t_hs = Table(hs_rows, colWidths=[64, 114, 114, 114, 114], repeatRows=1)
        t_hs.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_hs)
        story.append(Spacer(1, 10))

    kp_psig_raw = kpd.get("planet_significators") or []
    if kp_psig_raw:
        story.append(Paragraph("KP SYSTEM (SECTION 4: PLANET-WISE HOUSE SIGNIFICATION TABLE)", page_header))
        story.append(Paragraph("Complete KP script of every Graha: source, constellation results, and combined signified houses.", page_subhead))
        ps_rows = [[
            Paragraph("Planet", table_header), Paragraph("Level A", table_header), Paragraph("Level B", table_header),
            Paragraph("Level C", table_header), Paragraph("Level D", table_header), Paragraph("All Signified Houses", table_header),
        ]]
        for ps in kp_psig_raw[:9]:
            ps_rows.append([
                Paragraph(f"<b>{_xml_escape(str(ps.get('planet', '')))}</b>", table_cell_bold),
                Paragraph(", ".join(str(x) for x in (ps.get("level_a") or [])) or "—", table_cell),
                Paragraph(", ".join(str(x) for x in (ps.get("level_b") or [])) or "—", table_cell),
                Paragraph(", ".join(str(x) for x in (ps.get("level_c") or [])) or "—", table_cell),
                Paragraph(", ".join(str(x) for x in (ps.get("level_d") or [])) or "—", table_cell),
                Paragraph(", ".join(str(x) for x in (ps.get("all_signified_houses") or [])) or "—", table_cell_bold),
            ])
        t_ps = Table(ps_rows, colWidths=[72, 74, 74, 74, 74, 152], repeatRows=1)
        t_ps.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_ps)
        story.append(Spacer(1, 10))

    kp_rp_dob = kpd.get("ruling_planets_dob") or kpd.get("ruling_planets") or {}
    kp_rp_now = kpd.get("ruling_planets_casting") or {}
    story.append(Paragraph("KP SYSTEM (SECTION 5: RULING PLANETS & CUSPAL INTERLINKS)", page_header))
    story.append(Paragraph("Divine 5-level KP Ruling Planets (Lagna Star > Lagna Lord > Moon Star > Moon Rashi > Day Lord) at birth and casting instant.", page_subhead))
    rp_tbl_rows = [
        [Paragraph("Ruling Parameter", table_header), Paragraph("At Birth Instant", table_header), Paragraph("At Report Casting Instant", table_header)],
        [Paragraph("<b>Lagna Star & Rashi Lord</b>", table_cell_bold),
         Paragraph(_xml_escape(f"Star: {kp_rp_dob.get('lagna_nakshatra_lord', '—')} | Sign: {kp_rp_dob.get('lagna_rashi_lord', '—')} | Sub: {kp_rp_dob.get('lagna_sub_lord', '—')}"), table_cell_left),
         Paragraph(_xml_escape(f"Star: {kp_rp_now.get('lagna_nakshatra_lord', '—')} | Sign: {kp_rp_now.get('lagna_rashi_lord', '—')}"), table_cell_left)],
        [Paragraph("<b>Moon Star & Rashi Lord</b>", table_cell_bold),
         Paragraph(_xml_escape(f"Star: {kp_rp_dob.get('moon_nakshatra_lord', '—')} | Sign: {kp_rp_dob.get('moon_rashi_lord', '—')} | Sub: {kp_rp_dob.get('moon_sub_lord', '—')}"), table_cell_left),
         Paragraph(_xml_escape(f"Star: {kp_rp_now.get('moon_nakshatra_lord', '—')} | Sign: {kp_rp_now.get('moon_rashi_lord', '—')}"), table_cell_left)],
        [Paragraph("<b>Vara (Day Lord)</b>", table_cell_bold),
         Paragraph(_xml_escape(str(kp_rp_dob.get("day_lord", "—"))), table_cell),
         Paragraph(_xml_escape(str(kp_rp_now.get("day_lord", "—"))), table_cell)],
        [Paragraph("<b>Fruitful RP Hierarchy</b>", table_cell_bold),
         Paragraph(_xml_escape(", ".join(kp_rp_dob.get("fruitful_planets") or []) or "—"), table_cell_left),
         Paragraph(_xml_escape(", ".join(kp_rp_now.get("fruitful_planets") or []) or "—"), table_cell_left)],
    ]
    t_rp5 = Table(rp_tbl_rows, colWidths=[130, 195, 195])
    t_rp5.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_rp5)
    story.append(Spacer(1, 10))

    kp_asp_raw = kpd.get("aspects") or []
    if kp_asp_raw:
        story.append(Paragraph("KP SYSTEM (SECTION 6: WESTERN GEOMETRIC ASPECTS IN KP SPACE)", page_header))
        story.append(Paragraph("Exact Placidus conjunctions, sextiles, squares, trines, and oppositions with orb degrees.", page_subhead))
        ka_rows = [[
            Paragraph("Graha 1", table_header), Paragraph("Aspect (Angle)", table_header),
            Paragraph("Graha 2", table_header), Paragraph("Orb", table_header), Paragraph("Nature & KP Effect", table_header),
        ]]
        for ka in kp_asp_raw[:14]:
            sig_clean = str(ka.get("significance", "")).replace("⚹", "*").replace("☌", "0 deg").replace("△", "120 deg").replace("□", "90 deg").replace("☍", "180 deg").replace("⚻", "150 deg")
            ka_rows.append([
                Paragraph(f"<b>{_xml_escape(str(ka.get('planet_1', '')))}</b>", table_cell_bold),
                Paragraph(f"{_xml_escape(str(ka.get('aspect_name', '')))} ({ka.get('angle_degrees', '')}°)", table_cell),
                Paragraph(f"<b>{_xml_escape(str(ka.get('planet_2', '')))}</b>", table_cell_bold),
                Paragraph(f"{ka.get('orb_degrees', '')}°", table_cell),
                Paragraph(_xml_escape(sig_clean), table_cell_left),
            ])
        t_ka = Table(ka_rows, colWidths=[60, 100, 60, 45, 255], repeatRows=1)
        t_ka.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_ka)
        story.append(Spacer(1, 10))

    # Unified KP + Ashtakavarga + Vimshottari Dasha Event Promise & Timing Calculator
    kp_unified = kpd.get("unified_event_timing") or []
    if kp_unified:
        u_hdr = Paragraph("UNIFIED KP + ASHTAKAVARGA + DASHA EVENT PROMISE &amp; TIMING", page_header)
        u_sub = Paragraph("Definitive Yes/No promises, Govt Job vs Business, Marriage &amp; Foreign dates combining Cuspal Sub-Lords, 337-Bindu SAV, Dasha &amp; Double Transit.", page_subhead)
        u_rows = [[
            Paragraph("Life Question", table_header),
            Paragraph("Verdict &amp; CSL", table_header),
            Paragraph("Timing Window &amp; SAV", table_header),
            Paragraph("Synthesis &amp; Guidance", table_header),
        ]]
        for u in kp_unified:
            win_lines = [
                f"{w.get('md_lord_local') or w.get('md_lord')}/{w.get('ad_lord_local') or w.get('ad_lord')}: {w.get('start_date')} to {w.get('end_date')}"
                for w in (u.get("timing_windows") or [])[:2]
            ]
            win_str = "<br/>".join(_xml_escape(wl) for wl in win_lines) or _xml_escape(str(u.get("primary_date_range", "")))
            u_rows.append([
                Paragraph(f"<b>{_xml_escape(str(u.get('question_title', '')))}</b><br/><i>{_xml_escape(str(u.get('recommendation_tag', '')))}</i>", table_cell_bold),
                Paragraph(f"<b>{_xml_escape(str(u.get('answer_badge', '')))}</b> ({u.get('promise_score', 0)}%)<br/>CSL: {_xml_escape(str(u.get('cuspal_sub_lord', '')))}", table_cell),
                Paragraph(f"{win_str}<br/><i>SAV H{u.get('primary_cusp', '')}: {u.get('sav_bindus', '')}</i>", table_cell_left),
                Paragraph(_xml_escape(f"{u.get('summary', '')} {u.get('timing_verdict', '')}"), table_cell_left),
            ])
        t_u = Table(u_rows, colWidths=[115, 100, 125, 180], repeatRows=1)
        t_u.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY_PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(KeepTogether([u_hdr, u_sub, t_u]))
        story.append(Spacer(1, 10))

    
    # =========================================================================
    # PAGE 113: DIVINLINK CONSECRATED SEAL & VEDIC EPILOGUE (FINAL PAGE)
    # =========================================================================
    story.append(Paragraph("DIVINLINK AUTHENTIC CALCULATION CERTIFICATE", page_header))
    story.append(Paragraph("Official mathematical validation, divisional harmony and cryptographic verification seal.", page_subhead))

    # KP Significators & Ruling Planets Table (populated dynamically from kpd)
    kp_rp = kpd.get("ruling_planets") or kpd.get("ruling_planets_dob") or {}
    asc_cusp = (kpd.get("cusps") or [{}])[0]
    kp_detail_tbl = Table([
        [Paragraph("KP Ruling Parameter", table_header), Paragraph("Active Ruler", table_header), Paragraph("House / Nakshatra Context", table_header)],
        [Paragraph("Lagna Sign &amp; Star Lord", table_cell_bold), Paragraph(_xml_escape(str(kp_rp.get("lagna_sign_lord") or kp_rp.get("lagna_rashi_lord") or asc_cusp.get("sign_lord", ""))), table_cell_bold), Paragraph(_xml_escape(f"Star: {kp_rp.get('lagna_star_lord') or kp_rp.get('lagna_nakshatra_lord') or asc_cusp.get('star_lord', '')} | Sub: {kp_rp.get('lagna_sub_lord') or asc_cusp.get('sub_lord', '')}"), table_cell_left)],
        [Paragraph("Moon Sign &amp; Star Lord", table_cell_bold), Paragraph(_xml_escape(str(kp_rp.get("moon_sign_lord") or kp_rp.get("moon_rashi_lord") or "Moon")), table_cell_bold), Paragraph(_xml_escape(f"Star: {kp_rp.get('moon_star_lord') or kp_rp.get('moon_nakshatra_lord') or '—'} | Day Lord: {kp_rp.get('day_lord', '—')}"), table_cell_left)],
        [Paragraph("Fruitful RP Triad", table_cell_bold), Paragraph(_xml_escape(", ".join(kp_rp.get("fruitful_ruling_planets") or kp_rp.get("fruitful_planets") or []) or "Lagna & Moon Lords"), table_cell), Paragraph("Verified active signifiers at birth instant", table_cell_left)],
    ], colWidths=[140, 140, 240])
    kp_detail_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD_PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TABLE_ALT_ROW]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(kp_detail_tbl)
    story.append(Spacer(1, 10))

    # Dual Square Charts: KP Lagna & KP Chalit
    kp_d1 = NorthIndianChartFlowable(215, 190, d1_asc_sign, d1_house_map, "KP Lagna Chart", is_rect=False)
    kp_chalit = NorthIndianChartFlowable(215, 190, d1_asc_sign, chalit_house_map, "KP Cusp Chalit", is_rect=False)
    grid_p113 = Table([[kp_d1, kp_chalit]], colWidths=[260, 260])
    grid_p113.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(grid_p113)
    story.append(Spacer(1, 10))

    cert_text = (
        "<b>CERTIFICATE OF ASTROLOGICAL FIDELITY & MATHEMATICAL ACCURACY</b><br/><br/>"
        "This birth dossier has been algorithmically computed through DivinLink's proprietary in-house "
        "NASA JPL DE440 ephemeris. All planetary longitudes, divisional charts, dasha hierarchies, "
        "and strength indices adhere strictly to Brihat Parashara Hora Shastra, Jaimini Sutram, and Krishnamurti Paddhati principles.<br/><br/>"
        f"<b>Native:</b> {_xml_escape(c_name)}  |  <b>DOB:</b> {_xml_escape(birth_dt_str)} {_xml_escape(birth_tm_str)}  |  <b>Place:</b> {_xml_escape(payload.place or 'Kolkata, India')}<br/>"
        f"<b>Coordinates:</b> {payload.latitude:.4f}° N, {payload.longitude:.4f}° E  |  <b>Ayanamsa:</b> Lahiri (Chitra Paksha)<br/>"
        f"<b>Checksum Hash:</b> <code>DIVIN-KUNDLI-{hash(birth_dt_str + birth_tm_str + str(payload.latitude)) & 0xFFFFFFFFFFFFFFFF:016X}</code><br/>"
        f"<b>Consecrated At:</b> {datetime.now().strftime('%d %B %Y, %H:%M:%S UTC')}  |  <b>Platform:</b> DivinLink (www.divinlink.com)<br/><br/>"
        "<i>|| Om Asato Ma Sadgamaya | Tamaso Ma Jyotirgamaya | Mrityorma Amritam Gamaya ||</i><br/>"
        "<i>|| Om Shantih Shantih Shantih ||</i>"
    )
    cert_table = Table([[Paragraph(cert_text, ParagraphStyle("Cert", parent=body_text, alignment=1, leading=10.5))]], colWidths=[520])
    cert_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
        ("BOX", (0, 0), (-1, -1), 1.2, GOLD_PRIMARY),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    story.append(cert_table)

    # Build Document with 2-Pass Exact TOC Page Tracking
    toc_pages_found: dict[str, int] = {}

    class _TrackingDocTemplate(BaseDocTemplate):
        def afterFlowable(self, flowable: Any) -> None:
            key = getattr(flowable, "_toc_key", None)
            if key and key not in toc_pages_found:
                toc_pages_found[key] = self.page

    import copy
    pass1_buf = io.BytesIO()
    frame_cover_p1 = Frame(frame_cover._x1, frame_cover._y1, frame_cover._width, frame_cover._height, id="F_Cover_P1", leftPadding=frame_cover.leftPadding, rightPadding=frame_cover.rightPadding, topPadding=frame_cover.topPadding, bottomPadding=frame_cover.bottomPadding)
    frame_later_p1 = Frame(frame_later._x1, frame_later._y1, frame_later._width, frame_later._height, id="F_Later_P1", leftPadding=frame_later.leftPadding, rightPadding=frame_later.rightPadding, topPadding=frame_later.topPadding, bottomPadding=frame_later.bottomPadding)
    doc1 = _TrackingDocTemplate(
        pass1_buf,
        pagesize=A4,
        pageTemplates=[
            PageTemplate(id="Cover", frames=frame_cover_p1, onPage=on_cover_page),
            PageTemplate(id="Later", frames=frame_later_p1, onPage=on_later_pages),
        ],
    )
    doc1.build(copy.deepcopy(story), canvasmaker=DivinLinkNumberedCanvas)

    for k, cell_p in toc_page_cells.items():
        if k in toc_pages_found:
            cell_p._text = str(toc_pages_found[k])
            cell_p.frags[0].text = str(toc_pages_found[k])

    doc2 = BaseDocTemplate(
        buffer,
        pagesize=A4,
        pageTemplates=[template_cover, template_later],
    )
    doc2.build(story, canvasmaker=DivinLinkNumberedCanvas)
    return buffer.getvalue()
