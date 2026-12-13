"""High-reliability astrology geocoding engine with multi-source fallback and offline cache.

Designed to prevent rate-limit blocks (OSM Nominatim HTTP 429), ensure <5ms instant
lookups for Indian/Bengali localities (Deulia, Kolaghat, Mecheda, Tamluk) AND 70,000+
worldwide cities (Australia, Nepal, Bangladesh, US, UK, UAE, etc.), and provide
worldwide online fallback via Open-Meteo, Photon, and Nominatim with exact historical/DST
IANA timezone resolution.
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
import math
import threading
import time
import unicodedata
from pathlib import Path
from typing import Any

import httpx
from loguru import logger

from app.services.astrology.timezone_resolver import (
    offset_for_zone_at,
    zone_for_coordinates,
)

# ---------------------------------------------------------------------------
# High-Priority Curated Directory: West Bengal Localities, Indian Metros & Hubs
# Ensures instant (0ms) zero-dependency suggestions for common birth places.
# ---------------------------------------------------------------------------
CURATED_PLACES: list[dict[str, Any]] = [
    # Purba Medinipur & Kolaghat Area
    {
        "place": "Kolaghat",
        "display_name": "Kolaghat, Purba Medinipur, West Bengal, 721134, India",
        "city": "Kolaghat",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4325,
        "longitude": 87.8594,
        "aliases": ["kolaghat", "kola ghat", "কোলাঘাট", "kolaghat thermal"],
    },
    {
        "place": "Deulia",
        "display_name": "Deulia, Kolaghat, Purba Medinipur, West Bengal, 721154, India",
        "city": "Kolaghat",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4348,
        "longitude": 87.8724,
        "aliases": [
            "deulia",
            "deuliya",
            "deulia bazar",
            "deulia kolaghat",
            "deulia purba medinipur",
            "দেউলিয়া",
            "দেউলিয়া",
            "deulia station",
        ],
    },
    {
        "place": "Deulia (South 24 Parganas)",
        "display_name": "Deulia, Magrahat - I, South 24 Parganas, West Bengal, 743375, India",
        "city": "Magrahat",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.2536,
        "longitude": 88.3582,
        "aliases": ["deulia south 24 parganas", "deula", "deula station"],
    },
    {
        "place": "Mecheda",
        "display_name": "Mecheda, Kolaghat, Purba Medinipur, West Bengal, 721137, India",
        "city": "Mecheda",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4367,
        "longitude": 87.8683,
        "aliases": ["mecheda", "mechada", "মেচেদা"],
    },
    {
        "place": "Panskura",
        "display_name": "Panskura, Purba Medinipur, West Bengal, 721139, India",
        "city": "Panskura",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4174,
        "longitude": 87.7126,
        "aliases": ["panskura", "পাঁশকুড়া", "pashkura"],
    },
    {
        "place": "Tamluk",
        "display_name": "Tamluk, Purba Medinipur, West Bengal, 721636, India",
        "city": "Tamluk",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.3008,
        "longitude": 87.9259,
        "aliases": ["tamluk", "tamralipta", "তমলুক"],
    },
    {
        "place": "Haldia",
        "display_name": "Haldia, Purba Medinipur, West Bengal, 721607, India",
        "city": "Haldia",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.0667,
        "longitude": 88.0698,
        "aliases": ["haldia", "হলদিয়া"],
    },
    {
        "place": "Contai (Kanthi)",
        "display_name": "Contai, Purba Medinipur, West Bengal, 721401, India",
        "city": "Contai",
        "state": "West Bengal",
        "country": "India",
        "latitude": 21.7781,
        "longitude": 87.7516,
        "aliases": ["contai", "kanthi", "কাঁথি"],
    },
    {
        "place": "Digha",
        "display_name": "Digha, Purba Medinipur, West Bengal, 721428, India",
        "city": "Digha",
        "state": "West Bengal",
        "country": "India",
        "latitude": 21.6266,
        "longitude": 87.5074,
        "aliases": ["digha", "দীঘা"],
    },
    {
        "place": "Mahishadal",
        "display_name": "Mahishadal, Purba Medinipur, West Bengal, 721628, India",
        "city": "Mahishadal",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.1866,
        "longitude": 87.9867,
        "aliases": ["mahishadal", "মহিষাদল"],
    },
    {
        "place": "Nandigram",
        "display_name": "Nandigram, Purba Medinipur, West Bengal, 721631, India",
        "city": "Nandigram",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.0075,
        "longitude": 87.9842,
        "aliases": ["nandigram", "নন্দীগ্রাম"],
    },
    {
        "place": "Egra",
        "display_name": "Egra, Purba Medinipur, West Bengal, 721429, India",
        "city": "Egra",
        "state": "West Bengal",
        "country": "India",
        "latitude": 21.9000,
        "longitude": 87.5333,
        "aliases": ["egra", "এগরা"],
    },
    {
        "place": "Moyna",
        "display_name": "Moyna, Purba Medinipur, West Bengal, 721629, India",
        "city": "Moyna",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.2500,
        "longitude": 87.7800,
        "aliases": ["moyna", "ময়না", "maina"],
    },
    # Howrah & Nearby
    {
        "place": "Bagnan",
        "display_name": "Bagnan, Howrah, West Bengal, 711303, India",
        "city": "Bagnan",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4678,
        "longitude": 87.9717,
        "aliases": ["bagnan", "বাগনান"],
    },
    {
        "place": "Uluberia",
        "display_name": "Uluberia, Howrah, West Bengal, 711315, India",
        "city": "Uluberia",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4700,
        "longitude": 88.1100,
        "aliases": ["uluberia", "উলুবেড়িয়া", "uluberia station"],
    },
    {
        "place": "Amta",
        "display_name": "Amta, Howrah, West Bengal, 711401, India",
        "city": "Amta",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.5700,
        "longitude": 88.0167,
        "aliases": ["amta", "আমতা"],
    },
    {
        "place": "Howrah",
        "display_name": "Howrah, West Bengal, 711101, India",
        "city": "Howrah",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.5958,
        "longitude": 88.2636,
        "aliases": ["howrah", "haora", "হাওড়া", "howrah station"],
    },
    # Paschim Medinipur & Jhargram
    {
        "place": "Kharagpur",
        "display_name": "Kharagpur, Paschim Medinipur, West Bengal, 721301, India",
        "city": "Kharagpur",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.3460,
        "longitude": 87.2320,
        "aliases": ["kharagpur", "খড়গপুর", "kgp"],
    },
    {
        "place": "Midnapore",
        "display_name": "Midnapore, Paschim Medinipur, West Bengal, 721101, India",
        "city": "Midnapore",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4250,
        "longitude": 87.3190,
        "aliases": ["midnapore", "medinipur", "মেদিনীপুর"],
    },
    {
        "place": "Ghatal",
        "display_name": "Ghatal, Paschim Medinipur, West Bengal, 721212, India",
        "city": "Ghatal",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.6700,
        "longitude": 87.7200,
        "aliases": ["ghatal", "ঘাটাল"],
    },
    {
        "place": "Debra",
        "display_name": "Debra, Paschim Medinipur, West Bengal, 721126, India",
        "city": "Debra",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.3900,
        "longitude": 87.5700,
        "aliases": ["debra", "ডেবরা"],
    },
    {
        "place": "Jhargram",
        "display_name": "Jhargram, West Bengal, 721507, India",
        "city": "Jhargram",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4500,
        "longitude": 86.9800,
        "aliases": ["jhargram", "ঝাড়গ্রাম"],
    },
    # Kolkata & 24 Parganas
    {
        "place": "Kolkata",
        "display_name": "Kolkata, West Bengal, 700001, India",
        "city": "Kolkata",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "aliases": ["kolkata", "calcutta", "কলকাতা"],
    },
    {
        "place": "Bidhannagar (Salt Lake)",
        "display_name": "Bidhannagar, Salt Lake, Kolkata, West Bengal, 700064, India",
        "city": "Kolkata",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.5800,
        "longitude": 88.4200,
        "aliases": ["salt lake", "bidhannagar", "সল্টলেক"],
    },
    {
        "place": "New Town",
        "display_name": "New Town, Rajarhat, North 24 Parganas, West Bengal, 700156, India",
        "city": "New Town",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.5867,
        "longitude": 88.4754,
        "aliases": ["new town", "newtown", "rajarhat", "নিউ টাউন", "নিউটাউন"],
    },
    {
        "place": "Barasat",
        "display_name": "Barasat, North 24 Parganas, West Bengal, 700124, India",
        "city": "Barasat",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.7200,
        "longitude": 88.4800,
        "aliases": ["barasat", "বারাসাত"],
    },
    {
        "place": "Barrackpore",
        "display_name": "Barrackpore, North 24 Parganas, West Bengal, 700120, India",
        "city": "Barrackpore",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.7600,
        "longitude": 88.3700,
        "aliases": ["barrackpore", "ব্যারাকপুর"],
    },
    {
        "place": "Sonarpur",
        "display_name": "Sonarpur, South 24 Parganas, West Bengal, 700150, India",
        "city": "Sonarpur",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.4400,
        "longitude": 88.4300,
        "aliases": ["sonarpur", "সোনারপুর"],
    },
    {
        "place": "Baruipur",
        "display_name": "Baruipur, South 24 Parganas, West Bengal, 700144, India",
        "city": "Baruipur",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.3700,
        "longitude": 88.4400,
        "aliases": ["baruipur", "বারুইপুর"],
    },
    {
        "place": "Diamond Harbour",
        "display_name": "Diamond Harbour, South 24 Parganas, West Bengal, 743331, India",
        "city": "Diamond Harbour",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.1900,
        "longitude": 88.1900,
        "aliases": ["diamond harbour", "ডায়মন্ড হারবার"],
    },
    # Hooghly & Bardhaman
    {
        "place": "Chinsurah (Hooghly)",
        "display_name": "Chinsurah, Hooghly, West Bengal, 712101, India",
        "city": "Chinsurah",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.9000,
        "longitude": 88.3900,
        "aliases": ["chinsurah", "hooghly", "হুগলী", "চুঁচুড়া"],
    },
    {
        "place": "Serampore",
        "display_name": "Serampore, Hooghly, West Bengal, 712201, India",
        "city": "Serampore",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.7500,
        "longitude": 88.3400,
        "aliases": ["serampore", "শ্রীরামপুর"],
    },
    {
        "place": "Chandannagar",
        "display_name": "Chandannagar, Hooghly, West Bengal, 712136, India",
        "city": "Chandannagar",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.8700,
        "longitude": 88.3800,
        "aliases": ["chandannagar", "চন্দননগর"],
    },
    {
        "place": "Tarakeswar",
        "display_name": "Tarakeswar, Hooghly, West Bengal, 712410, India",
        "city": "Tarakeswar",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.8900,
        "longitude": 88.0200,
        "aliases": ["tarakeswar", "তারকেশ্বর"],
    },
    {
        "place": "Singur",
        "display_name": "Singur, Hooghly, West Bengal, 712409, India",
        "city": "Singur",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.8100,
        "longitude": 88.2300,
        "aliases": ["singur", "সিঙ্গুর"],
    },
    {
        "place": "Arambagh",
        "display_name": "Arambagh, Hooghly, West Bengal, 712601, India",
        "city": "Arambagh",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.8800,
        "longitude": 87.7800,
        "aliases": ["arambagh", "আরামবাগ"],
    },
    {
        "place": "Bardhaman (Burdwan)",
        "display_name": "Bardhaman, Purba Bardhaman, West Bengal, 713101, India",
        "city": "Bardhaman",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.2324,
        "longitude": 87.8615,
        "aliases": ["bardhaman", "burdwan", "বর্ধমান"],
    },
    {
        "place": "Durgapur",
        "display_name": "Durgapur, Paschim Bardhaman, West Bengal, 713201, India",
        "city": "Durgapur",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.5204,
        "longitude": 87.3119,
        "aliases": ["durgapur", "দুর্গাপুর"],
    },
    {
        "place": "Asansol",
        "display_name": "Asansol, Paschim Bardhaman, West Bengal, 713301, India",
        "city": "Asansol",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.6739,
        "longitude": 86.9524,
        "aliases": ["asansol", "আসানসোল"],
    },
    # Other Districts of West Bengal
    {
        "place": "Bolpur (Santiniketan)",
        "display_name": "Bolpur, Santiniketan, Birbhum, West Bengal, 731204, India",
        "city": "Bolpur",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.6700,
        "longitude": 87.6900,
        "aliases": ["bolpur", "santiniketan", "শান্তিনিকেতন", "বোলপুর"],
    },
    {
        "place": "Suri",
        "display_name": "Suri, Birbhum, West Bengal, 731101, India",
        "city": "Suri",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.9100,
        "longitude": 87.5300,
        "aliases": ["suri", "সিউড়ী", "siuri"],
    },
    {
        "place": "Krishnanagar",
        "display_name": "Krishnanagar, Nadia, West Bengal, 741101, India",
        "city": "Krishnanagar",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.4000,
        "longitude": 88.5000,
        "aliases": ["krishnanagar", "কৃষ্ণনগর"],
    },
    {
        "place": "Kalyani",
        "display_name": "Kalyani, Nadia, West Bengal, 741235, India",
        "city": "Kalyani",
        "state": "West Bengal",
        "country": "India",
        "latitude": 22.9750,
        "longitude": 88.4344,
        "aliases": ["kalyani", "কল্যাণী"],
    },
    {
        "place": "Berhampore",
        "display_name": "Berhampore, Murshidabad, West Bengal, 742101, India",
        "city": "Berhampore",
        "state": "West Bengal",
        "country": "India",
        "latitude": 24.1000,
        "longitude": 88.2500,
        "aliases": ["berhampore", "বহরমপুর", "baharampur"],
    },
    {
        "place": "Malda (English Bazar)",
        "display_name": "Malda, West Bengal, 732101, India",
        "city": "Malda",
        "state": "West Bengal",
        "country": "India",
        "latitude": 25.0000,
        "longitude": 88.1500,
        "aliases": ["malda", "মালদা", "english bazar"],
    },
    {
        "place": "Siliguri",
        "display_name": "Siliguri, Darjeeling, West Bengal, 734001, India",
        "city": "Siliguri",
        "state": "West Bengal",
        "country": "India",
        "latitude": 26.7271,
        "longitude": 88.3953,
        "aliases": ["siliguri", "শিলিগুড়ি"],
    },
    {
        "place": "Darjeeling",
        "display_name": "Darjeeling, West Bengal, 734101, India",
        "city": "Darjeeling",
        "state": "West Bengal",
        "country": "India",
        "latitude": 27.0410,
        "longitude": 88.2663,
        "aliases": ["darjeeling", "দার্জিলিং"],
    },
    {
        "place": "Bankura",
        "display_name": "Bankura, West Bengal, 722101, India",
        "city": "Bankura",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.2300,
        "longitude": 87.0700,
        "aliases": ["bankura", "বাঁকুড়া"],
    },
    {
        "place": "Purulia",
        "display_name": "Purulia, West Bengal, 723101, India",
        "city": "Purulia",
        "state": "West Bengal",
        "country": "India",
        "latitude": 23.3300,
        "longitude": 86.3700,
        "aliases": ["purulia", "পুরুলিয়া"],
    },
    # Major Indian Metros and Capitals
    {
        "place": "New Delhi",
        "display_name": "New Delhi, Delhi, 110001, India",
        "city": "New Delhi",
        "state": "Delhi",
        "country": "India",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "aliases": ["delhi", "new delhi", "নয়াদিল্লি", "दिल्ली"],
    },
    {
        "place": "Mumbai",
        "display_name": "Mumbai, Maharashtra, 400001, India",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "aliases": ["mumbai", "bombay", "মুম্বাই", "मुंबई"],
    },
    {
        "place": "Bengaluru",
        "display_name": "Bengaluru, Karnataka, 560001, India",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aliases": ["bengaluru", "bangalore", "বেঙ্গালুরু"],
    },
    {
        "place": "Hyderabad",
        "display_name": "Hyderabad, Telangana, 500001, India",
        "city": "Hyderabad",
        "state": "Telangana",
        "country": "India",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "aliases": ["hyderabad", "হায়দ্রাবাদ"],
    },
    {
        "place": "Chennai",
        "display_name": "Chennai, Tamil Nadu, 600001, India",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "country": "India",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "aliases": ["chennai", "madras", "চেন্নাই"],
    },
    {
        "place": "Pune",
        "display_name": "Pune, Maharashtra, 411001, India",
        "city": "Pune",
        "state": "Maharashtra",
        "country": "India",
        "latitude": 18.5204,
        "longitude": 73.8567,
        "aliases": ["pune", "poona", "পুনে"],
    },
    {
        "place": "Ahmedabad",
        "display_name": "Ahmedabad, Gujarat, 380001, India",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "country": "India",
        "latitude": 23.0225,
        "longitude": 72.5714,
        "aliases": ["ahmedabad", "amdavad", "আহমেদাবাদ"],
    },
    {
        "place": "Patna",
        "display_name": "Patna, Bihar, 800001, India",
        "city": "Patna",
        "state": "Bihar",
        "country": "India",
        "latitude": 25.5941,
        "longitude": 85.1376,
        "aliases": ["patna", "পাটনা"],
    },
    {
        "place": "Ranchi",
        "display_name": "Ranchi, Jharkhand, 834001, India",
        "city": "Ranchi",
        "state": "Jharkhand",
        "country": "India",
        "latitude": 23.3441,
        "longitude": 85.3096,
        "aliases": ["ranchi", "রাঁচি"],
    },
    {
        "place": "Bhubaneswar",
        "display_name": "Bhubaneswar, Odisha, 751001, India",
        "city": "Bhubaneswar",
        "state": "Odisha",
        "country": "India",
        "latitude": 20.2961,
        "longitude": 85.8245,
        "aliases": ["bhubaneswar", "ভুবনেশ্বর"],
    },
    {
        "place": "Jaipur",
        "display_name": "Jaipur, Rajasthan, 302001, India",
        "city": "Jaipur",
        "state": "Rajasthan",
        "country": "India",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "aliases": ["jaipur", "জয়পুর"],
    },
    {
        "place": "Lucknow",
        "display_name": "Lucknow, Uttar Pradesh, 226001, India",
        "city": "Lucknow",
        "state": "Uttar Pradesh",
        "country": "India",
        "latitude": 26.8467,
        "longitude": 80.9462,
        "aliases": ["lucknow", "লখনউ"],
    },
    {
        "place": "Varanasi",
        "display_name": "Varanasi, Uttar Pradesh, 221001, India",
        "city": "Varanasi",
        "state": "Uttar Pradesh",
        "country": "India",
        "latitude": 25.3176,
        "longitude": 82.9739,
        "aliases": ["varanasi", "banaras", "kashi", "বারাণসী"],
    },
    {
        "place": "Guwahati",
        "display_name": "Guwahati, Assam, 781001, India",
        "city": "Guwahati",
        "state": "Assam",
        "country": "India",
        "latitude": 26.1445,
        "longitude": 91.7362,
        "aliases": ["guwahati", "gauhati", "গুয়াহাটি"],
    },
    # South Asian Hubs
    {
        "place": "Dhaka",
        "display_name": "Dhaka, Bangladesh",
        "city": "Dhaka",
        "state": "Dhaka Division",
        "country": "Bangladesh",
        "latitude": 23.8103,
        "longitude": 90.4125,
        "aliases": ["dhaka", "dacca", "ঢাকা"],
    },
    {
        "place": "Kathmandu",
        "display_name": "Kathmandu, Bagmati Province, Nepal",
        "city": "Kathmandu",
        "state": "Bagmati Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 1442271,
        "latitude": 27.7172,
        "longitude": 85.3240,
        "aliases": ["kathmandu", "katmandu", "কাঠমান্ডু", "काठमाडौँ", "काठमाडौं"],
    },
    {
        "place": "Pokhara",
        "display_name": "Pokhara, Gandaki Pradesh, Nepal",
        "city": "Pokhara",
        "state": "Gandaki Pradesh",
        "country": "Nepal",
        "country_code": "NP",
        "population": 518452,
        "latitude": 28.2096,
        "longitude": 83.9856,
        "aliases": ["pokhara", "kaski", "পোখরা", "पोखरा"],
    },
    {
        "place": "Lalitpur (Patan)",
        "display_name": "Lalitpur (Patan), Bagmati Province, Nepal",
        "city": "Lalitpur",
        "state": "Bagmati Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 299283,
        "latitude": 27.6644,
        "longitude": 85.3188,
        "aliases": ["lalitpur", "patan", "ললিতপুর", "ललितपुर"],
    },
    {
        "place": "Bharatpur (Chitwan)",
        "display_name": "Bharatpur, Chitwan, Bagmati Province, Nepal",
        "city": "Bharatpur",
        "state": "Bagmati Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 369377,
        "latitude": 27.6833,
        "longitude": 84.4333,
        "aliases": ["chitwan", "bharatpur chitwan", "চিতওয়ান", "चितवन", "भरतपुर"],
    },
    {
        "place": "Bhaktapur",
        "display_name": "Bhaktapur, Bagmati Province, Nepal",
        "city": "Bhaktapur",
        "state": "Bagmati Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 79136,
        "latitude": 27.6710,
        "longitude": 85.4298,
        "aliases": ["bhaktapur", "bhadgaon", "khwopa", "भक्तपुर"],
    },
    {
        "place": "Biratnagar",
        "display_name": "Biratnagar, Koshi Province, Nepal",
        "city": "Biratnagar",
        "state": "Koshi Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 244750,
        "latitude": 26.4525,
        "longitude": 87.2718,
        "aliases": ["biratnagar", "morang", "विराटनगर"],
    },
    {
        "place": "Birgunj",
        "display_name": "Birgunj, Madhesh Province, Nepal",
        "city": "Birgunj",
        "state": "Madhesh Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 268273,
        "latitude": 27.0104,
        "longitude": 84.8774,
        "aliases": ["birgunj", "birganj", "parsa", "वीरगंज"],
    },
    {
        "place": "Butwal",
        "display_name": "Butwal, Lumbini Province, Nepal",
        "city": "Butwal",
        "state": "Lumbini Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 195054,
        "latitude": 27.7006,
        "longitude": 83.4484,
        "aliases": ["butwal", "rupandehi", "बुटवल"],
    },
    {
        "place": "Dharan",
        "display_name": "Dharan, Koshi Province, Nepal",
        "city": "Dharan",
        "state": "Koshi Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 173096,
        "latitude": 26.8125,
        "longitude": 87.2835,
        "aliases": ["dharan", "sunsari", "धरान"],
    },
    {
        "place": "Itahari",
        "display_name": "Itahari, Koshi Province, Nepal",
        "city": "Itahari",
        "state": "Koshi Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 198098,
        "latitude": 26.6646,
        "longitude": 87.2718,
        "aliases": ["itahari", "इटहरी"],
    },
    {
        "place": "Damak",
        "display_name": "Damak, Jhapa, Koshi Province, Nepal",
        "city": "Damak",
        "state": "Koshi Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 107410,
        "latitude": 26.6594,
        "longitude": 87.6947,
        "aliases": ["damak", "jhapa", "birtamod", "दमक", "झापा"],
    },
    {
        "place": "Hetauda",
        "display_name": "Hetauda, Bagmati Province, Nepal",
        "city": "Hetauda",
        "state": "Bagmati Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 195951,
        "latitude": 27.4284,
        "longitude": 85.0322,
        "aliases": ["hetauda", "makwanpur", "हेटौडा"],
    },
    {
        "place": "Janakpur",
        "display_name": "Janakpur, Madhesh Province, Nepal",
        "city": "Janakpur",
        "state": "Madhesh Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 195438,
        "latitude": 26.7288,
        "longitude": 85.9263,
        "aliases": ["janakpur", "janakpurdham", "जनकपुर"],
    },
    {
        "place": "Nepalgunj",
        "display_name": "Nepalgunj, Lumbini Province, Nepal",
        "city": "Nepalgunj",
        "state": "Lumbini Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 166258,
        "latitude": 28.0500,
        "longitude": 81.6167,
        "aliases": ["nepalgunj", "banke", "नेपालगंज"],
    },
    {
        "place": "Dhangadhi",
        "display_name": "Dhangadhi, Sudurpashchim Province, Nepal",
        "city": "Dhangadhi",
        "state": "Sudurpashchim Province",
        "country": "Nepal",
        "country_code": "NP",
        "population": 204788,
        "latitude": 28.6852,
        "longitude": 80.5877,
        "aliases": ["dhangadhi", "kailali", "धनगढी"],
    },
    {
        "place": "Jomsom (Mustang)",
        "display_name": "Jomsom, Mustang, Gandaki Province, Nepal",
        "city": "Jomsom",
        "state": "Gandaki Pradesh",
        "country": "Nepal",
        "country_code": "NP",
        "population": 14452,
        "latitude": 28.7811,
        "longitude": 83.7294,
        "aliases": ["mustang", "jomsom", "मुस्ताङ"],
    },
    # Australian Hubs & Nepali Community Suburbs
    {
        "place": "Sydney",
        "display_name": "Sydney, New South Wales, Australia",
        "city": "Sydney",
        "state": "New South Wales",
        "country": "Australia",
        "country_code": "AU",
        "population": 5312163,
        "latitude": -33.8688,
        "longitude": 151.2093,
        "aliases": ["sydney", "sydney nsw", "সিডনি", "सिडनी"],
    },
    {
        "place": "Melbourne",
        "display_name": "Melbourne, Victoria, Australia",
        "city": "Melbourne",
        "state": "Victoria",
        "country": "Australia",
        "country_code": "AU",
        "population": 5078193,
        "latitude": -37.8136,
        "longitude": 144.9631,
        "aliases": ["melbourne", "melbourne vic", "মেলবোর্ন", "मेलबर्न"],
    },
    {
        "place": "Brisbane",
        "display_name": "Brisbane, Queensland, Australia",
        "city": "Brisbane",
        "state": "Queensland",
        "country": "Australia",
        "country_code": "AU",
        "population": 2514184,
        "latitude": -27.4698,
        "longitude": 153.0251,
        "aliases": ["brisbane", "brisbane qld"],
    },
    {
        "place": "Perth",
        "display_name": "Perth, Western Australia, Australia",
        "city": "Perth",
        "state": "Western Australia",
        "country": "Australia",
        "country_code": "AU",
        "population": 2085973,
        "latitude": -31.9505,
        "longitude": 115.8605,
        "aliases": ["perth", "perth wa"],
    },
    {
        "place": "Adelaide",
        "display_name": "Adelaide, South Australia, Australia",
        "city": "Adelaide",
        "state": "South Australia",
        "country": "Australia",
        "country_code": "AU",
        "population": 1359760,
        "latitude": -34.9285,
        "longitude": 138.6007,
        "aliases": ["adelaide", "adelaide sa"],
    },
    {
        "place": "Canberra",
        "display_name": "Canberra, Australian Capital Territory, Australia",
        "city": "Canberra",
        "state": "Australian Capital Territory",
        "country": "Australia",
        "country_code": "AU",
        "population": 462213,
        "latitude": -35.2809,
        "longitude": 149.1300,
        "aliases": ["canberra", "canberra act"],
    },
    {
        "place": "Rockdale",
        "display_name": "Rockdale, New South Wales, Australia",
        "city": "Rockdale",
        "state": "New South Wales",
        "country": "Australia",
        "country_code": "AU",
        "population": 16500,
        "latitude": -33.9522,
        "longitude": 151.1397,
        "aliases": ["rockdale", "rockdale nsw", "rockdale sydney"],
    },
    {
        "place": "Parramatta",
        "display_name": "Parramatta, New South Wales, Australia",
        "city": "Parramatta",
        "state": "New South Wales",
        "country": "Australia",
        "country_code": "AU",
        "population": 30211,
        "latitude": -33.8150,
        "longitude": 151.0011,
        "aliases": ["parramatta", "parramatta nsw"],
    },
    {
        "place": "Hurstville",
        "display_name": "Hurstville, New South Wales, Australia",
        "city": "Hurstville",
        "state": "New South Wales",
        "country": "Australia",
        "country_code": "AU",
        "population": 29744,
        "latitude": -33.9675,
        "longitude": 151.1025,
        "aliases": ["hurstville", "hurstville nsw"],
    },
    {
        "place": "Kogarah",
        "display_name": "Kogarah, New South Wales, Australia",
        "city": "Kogarah",
        "state": "New South Wales",
        "country": "Australia",
        "country_code": "AU",
        "population": 16416,
        "latitude": -33.9631,
        "longitude": 151.1332,
        "aliases": ["kogarah", "kogarah nsw"],
    },
    {
        "place": "Blacktown",
        "display_name": "Blacktown, New South Wales, Australia",
        "city": "Blacktown",
        "state": "New South Wales",
        "country": "Australia",
        "country_code": "AU",
        "population": 46942,
        "latitude": -33.7686,
        "longitude": 150.9063,
        "aliases": ["blacktown", "blacktown nsw"],
    },
]

# ---------------------------------------------------------------------------
# Query Normalization, Country/Region Hints & Offline Gazetteer Index
# ---------------------------------------------------------------------------
_GAZETTEER_PATH = Path(__file__).resolve().parents[2] / "assets" / "global_cities.tsv.gz"
_GAZETTEER_LOCK = threading.Lock()
_GAZETTEER_ROWS: list[tuple[str, str, str, str, str, str, float, float, int]] = []
# Maps 2-char ASCII prefixes of city name / word tokens -> row indices in _GAZETTEER_ROWS
_GAZETTEER_PREFIX_IDX: dict[str, list[int]] = {}
_GAZETTEER_LOADED = False

# Date-independent raw geocoding cache (coordinates + place metadata, NOT birth-date offset)
_RAW_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_CACHE_TTL_SECONDS = 86400  # 24 hours in-memory
_REDIS_CACHE_TTL_SECONDS = 604800  # 7 days in Upstash Redis
_MAX_CACHE_SIZE = 10000

_HTTP_CLIENT: httpx.AsyncClient | None = None

_COUNTRY_ALIASES: dict[str, str] = {
    "australia": "AU",
    "aus": "AU",
    "au": "AU",
    "nepal": "NP",
    "np": "NP",
    "india": "IN",
    "bharat": "IN",
    "in": "IN",
    "bangladesh": "BD",
    "bd": "BD",
    "united states": "US",
    "usa": "US",
    "united kingdom": "GB",
    "uk": "GB",
    "england": "GB",
    "canada": "CA",
    "new zealand": "NZ",
    "nz": "NZ",
    "uae": "AE",
    "united arab emirates": "AE",
    "singapore": "SG",
    "sg": "SG",
    "pakistan": "PK",
    "sri lanka": "LK",
    "bhutan": "BT",
    "germany": "DE",
    "france": "FR",
    "japan": "JP",
    "malaysia": "MY",
    "qatar": "QA",
    "saudi arabia": "SA",
}

_STATE_ABBR_TO_COUNTRY_REGION: dict[str, tuple[str, str]] = {
    "nsw": ("AU", "new south wales"),
    "vic": ("AU", "victoria"),
    "qld": ("AU", "queensland"),
    "wa": ("AU", "western australia"),
    "sa": ("AU", "south australia"),
    "act": ("AU", "australian capital territory"),
    "tas": ("AU", "tasmania"),
    "nt": ("AU", "northern territory"),
    "wb": ("IN", "west bengal"),
}


def _normalize_text(text: str) -> str:
    """Fold Unicode diacritics (Pātan -> patan, Īṭahari̇̄ -> itahari), strip punctuation, and lowercase."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", text)
    cleaned = "".join(
        ch if (not unicodedata.combining(ch) and (ch.isalnum() or ch.isspace())) else ("" if unicodedata.combining(ch) else " ")
        for ch in decomposed
    )
    return " ".join(cleaned.lower().split())


def ensure_gazetteer_loaded() -> int:
    """Thread-safely loads and indexes the ~70K global cities gazetteer once."""
    global _GAZETTEER_LOADED
    if _GAZETTEER_LOADED:
        return len(_GAZETTEER_ROWS)

    with _GAZETTEER_LOCK:
        if _GAZETTEER_LOADED:
            return len(_GAZETTEER_ROWS)

        if not _GAZETTEER_PATH.exists():
            logger.warning(f"Offline global gazetteer not found at {_GAZETTEER_PATH}")
            _GAZETTEER_LOADED = True
            return 0

        t0 = time.perf_counter()
        rows: list[tuple[str, str, str, str, str, str, float, float, int]] = []
        idx: dict[str, list[int]] = {}
        try:
            with gzip.open(_GAZETTEER_PATH, "rt", encoding="utf-8") as f:
                for line in f:
                    cols = line.rstrip("\n").split("\t")
                    if len(cols) < 8:
                        continue
                    name = cols[0]
                    ascii_name = cols[1] or name
                    state = cols[2]
                    country = cols[3]
                    cc = cols[4]
                    try:
                        lat = float(cols[5])
                        lon = float(cols[6])
                        pop = int(cols[7])
                    except ValueError:
                        continue

                    norm_name = _normalize_text(ascii_name)
                    if not norm_name:
                        norm_name = _normalize_text(name)
                    row_id = len(rows)
                    rows.append((name, norm_name, state, country, cc, ascii_name, lat, lon, pop))

                    seen_keys: set[str] = set()
                    for token in norm_name.split():
                        if len(token) >= 2:
                            key = token[:2]
                            if key not in seen_keys:
                                seen_keys.add(key)
                                idx.setdefault(key, []).append(row_id)

            _GAZETTEER_ROWS.clear()
            _GAZETTEER_ROWS.extend(rows)
            _GAZETTEER_PREFIX_IDX.clear()
            _GAZETTEER_PREFIX_IDX.update(idx)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            logger.info(
                f"Loaded {len(_GAZETTEER_ROWS)} global cities into offline gazetteer in {elapsed_ms:.1f}ms"
            )
        except Exception as exc:
            logger.warning(f"Failed loading offline gazetteer: {exc}")
        finally:
            _GAZETTEER_LOADED = True

    return len(_GAZETTEER_ROWS)


def _get_http_client() -> httpx.AsyncClient:
    """Shared keep-alive AsyncClient to avoid per-request DNS/TLS overhead."""
    global _HTTP_CLIENT
    if _HTTP_CLIENT is None or _HTTP_CLIENT.is_closed:
        _HTTP_CLIENT = httpx.AsyncClient(
            timeout=3.0,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )
    return _HTTP_CLIENT


async def close_http_client() -> None:
    """Cleanly closes shared geocoder HTTP client on app shutdown."""
    global _HTTP_CLIENT
    if _HTTP_CLIENT is not None and not _HTTP_CLIENT.is_closed:
        await _HTTP_CLIENT.aclose()
        _HTTP_CLIENT = None


def _parse_query(raw_query: str) -> tuple[str, str | None, str | None]:
    """Extracts (city_part, country_code_hint, region_hint) from user input.

    Examples:
        "Sydney, Australia"  -> ("sydney", "AU", None)
        "Sydney NSW"         -> ("sydney", "AU", "new south wales")
        "Bharatpur, Nepal"   -> ("bharatpur", "NP", None)
        "Pokhara"            -> ("pokhara", None, None)
    """
    cleaned = " ".join(raw_query.strip().split())
    country_hint: str | None = None
    region_hint: str | None = None

    # First check comma-separated clauses (e.g., "Bharatpur, Nepal" or "Sydney, NSW, Australia")
    if "," in cleaned:
        parts = [p.strip() for p in cleaned.split(",") if p.strip()]
        city_parts: list[str] = []
        for idx, part in enumerate(parts):
            norm_part = _normalize_text(part)
            if idx > 0 and norm_part in _COUNTRY_ALIASES:
                country_hint = _COUNTRY_ALIASES[norm_part]
            elif idx > 0 and norm_part in _STATE_ABBR_TO_COUNTRY_REGION:
                cc, reg = _STATE_ABBR_TO_COUNTRY_REGION[norm_part]
                country_hint = country_hint or cc
                region_hint = reg
            elif idx > 0:
                # Could be state/province name like "New South Wales" or "Bagmati"
                region_hint = norm_part if not region_hint else f"{region_hint} {norm_part}"
            else:
                city_parts.append(part)
        city_raw = ", ".join(city_parts) if city_parts else parts[0]
        return city_raw.strip(), country_hint, region_hint

    # Space-separated hints at end (e.g., "Sydney NSW" or "Chitwan Nepal")
    tokens = cleaned.split()
    if len(tokens) >= 2:
        last_norm = _normalize_text(tokens[-1])
        if last_norm in _COUNTRY_ALIASES:
            return " ".join(tokens[:-1]).strip(), _COUNTRY_ALIASES[last_norm], region_hint
        if last_norm in _STATE_ABBR_TO_COUNTRY_REGION:
            cc, reg = _STATE_ABBR_TO_COUNTRY_REGION[last_norm]
            return " ".join(tokens[:-1]).strip(), cc, reg
        if len(tokens) >= 3:
            last_two = _normalize_text(" ".join(tokens[-2:]))
            if last_two in _COUNTRY_ALIASES:
                return " ".join(tokens[:-2]).strip(), _COUNTRY_ALIASES[last_two], region_hint

    return cleaned, country_hint, region_hint


def _attach_timezone(
    raw_item: dict[str, Any],
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
) -> dict[str, Any]:
    """Resolves historical / DST UTC offset for a raw location at the birth date."""
    zone_name = raw_item.get("zone_name") or zone_for_coordinates(
        float(raw_item["latitude"]), float(raw_item["longitude"])
    )
    offset_hours: float | None = None
    offset_label: str | None = None
    abbreviation: str | None = None
    is_dst = False

    if zone_name:
        try:
            resolved = offset_for_zone_at(
                zone_name,
                year or 2000,
                month or 1,
                day or 1,
                12,
            )
            offset_hours = round(resolved.offset_hours, 6)
            offset_label = resolved.offset_label
            abbreviation = resolved.abbreviation
            is_dst = resolved.is_dst
        except Exception:
            zone_name = None

    return {
        "display_name": raw_item["display_name"],
        "place": raw_item["place"],
        "city": raw_item["city"],
        "state": raw_item["state"],
        "country": raw_item["country"],
        "latitude": round(float(raw_item["latitude"]), 6),
        "longitude": round(float(raw_item["longitude"]), 6),
        "timezone_name": zone_name,
        "timezone": offset_hours,
        "timezone_label": offset_label,
        "timezone_abbreviation": abbreviation,
        "is_dst": is_dst,
    }


def _score_candidate(
    item: dict[str, Any],
    city_norm: str,
    country_hint_cc: str | None,
    region_hint: str | None,
) -> float:
    """Computes deterministic relevance + population + region match score."""
    score = 0.0
    place_norm = _normalize_text(item.get("place", ""))
    city_field_norm = _normalize_text(item.get("city", ""))
    state_norm = _normalize_text(item.get("state", ""))
    country_norm = _normalize_text(item.get("country", ""))
    cc = (item.get("country_code") or "").upper()

    # 1. Text match quality
    if place_norm == city_norm or city_field_norm == city_norm:
        score += 120.0
    elif place_norm.startswith(city_norm) or city_field_norm.startswith(city_norm):
        score += 80.0
    elif any(w.startswith(city_norm) for w in place_norm.split()):
        score += 55.0
    elif city_norm in place_norm:
        score += 25.0

    # 2. Curated priority bonus
    if item.get("_source") == "curated":
        score += float(item.get("_curated_bonus", 45.0))

    # 3. Country / Region hint match (e.g. "Bharatpur, Nepal" or "Sydney NSW")
    if country_hint_cc:
        if cc == country_hint_cc or _COUNTRY_ALIASES.get(country_norm) == country_hint_cc:
            score += 180.0
        else:
            score -= 60.0

    if region_hint and (
        region_hint in state_norm
        or region_hint in _normalize_text(item.get("display_name", ""))
    ):
        score += 90.0

    # 4. Population weight (breaks international ties cleanly: Sydney AU >> Sydney FL/NS)
    pop = int(item.get("population") or 0)
    if pop > 0:
        score += math.log10(pop + 1) * 16.0

    # 5. Penalize non-city POIs returned by OSM/Photon when actual settlements exist
    disp_lower = (item.get("display_name") or "").lower()
    if any(
        noise in disp_lower
        for noise in ("airport", "canine centre", "school of", "temple", "park", "lane")
    ):
        score -= 40.0

    return score


def _match_curated(
    raw_query: str,
    city_norm: str,
    country_hint_cc: str | None,
    region_hint: str | None,
) -> list[dict[str, Any]]:
    """Fast in-memory lookup against curated places."""
    q_full = _normalize_text(raw_query)
    if not city_norm and not q_full:
        return []

    matched: list[dict[str, Any]] = []
    for entry in CURATED_PLACES:
        place_norm = _normalize_text(entry["place"])
        aliases_norm = [_normalize_text(a) for a in entry.get("aliases", [])]
        raw_aliases = [a.lower() for a in entry.get("aliases", [])]

        bonus = 0.0
        raw_lower = raw_query.strip().lower()
        if raw_lower == entry["place"].lower() or raw_lower in raw_aliases:
            bonus = 75.0
        elif place_norm == city_norm or city_norm in aliases_norm:
            bonus = 70.0
        elif place_norm.startswith(city_norm) or any(a.startswith(city_norm) for a in aliases_norm):
            bonus = 45.0
        elif any(w.startswith(city_norm) for w in place_norm.split()) or any(
            any(w.startswith(city_norm) for w in a.split()) for a in aliases_norm
        ):
            bonus = 30.0
        elif len(city_norm) >= 3 and (
            city_norm in place_norm or any(city_norm in a for a in aliases_norm)
        ):
            bonus = 15.0

        if bonus <= 0.0:
            continue

        item = {
            "display_name": entry["display_name"],
            "place": entry["place"],
            "city": entry.get("city", ""),
            "state": entry.get("state", ""),
            "country": entry.get("country", ""),
            "country_code": entry.get("country_code", "IN"),
            "population": entry.get("population", 50000),
            "latitude": entry["latitude"],
            "longitude": entry["longitude"],
            "_source": "curated",
            "_curated_bonus": bonus,
        }
        item["_score"] = _score_candidate(item, city_norm, country_hint_cc, region_hint)
        matched.append(item)

    matched.sort(key=lambda x: x["_score"], reverse=True)
    return matched[:8]


def _search_offline_gazetteer(
    city_norm: str,
    country_hint_cc: str | None,
    region_hint: str | None,
) -> list[dict[str, Any]]:
    """Instant (<3ms) lookup across ~70K GeoNames cities worldwide."""
    ensure_gazetteer_loaded()
    if not _GAZETTEER_ROWS or len(city_norm) < 2:
        return []

    first_token = city_norm.split()[0]
    bucket_key = first_token[:2]
    row_ids = _GAZETTEER_PREFIX_IDX.get(bucket_key, [])
    if not row_ids:
        return []

    results: list[dict[str, Any]] = []
    # Scan only matching 2-char prefix bucket (~100-500 rows max)
    for row_id in row_ids:
        name, norm_name, state, country, cc, ascii_name, lat, lon, pop = _GAZETTEER_ROWS[row_id]
        if country_hint_cc and cc != country_hint_cc:
            # Allow cross-country fallback only if query didn't strictly name the country,
            # wait: when user explicitly asks "Bharatpur, Nepal", keep non-matching lower or skipped.
            pass
        if not (
            norm_name.startswith(city_norm)
            or any(w.startswith(city_norm) for w in norm_name.split())
            or (len(city_norm) >= 4 and city_norm in norm_name)
        ):
            continue

        display_name = ", ".join(p for p in (ascii_name or name, state, country) if p)
        item = {
            "display_name": display_name,
            "place": ascii_name or name,
            "city": ascii_name or name,
            "state": state,
            "country": country,
            "country_code": cc,
            "population": pop,
            "latitude": lat,
            "longitude": lon,
            "_source": "gazetteer",
        }
        item["_score"] = _score_candidate(item, city_norm, country_hint_cc, region_hint)
        results.append(item)

    results.sort(key=lambda x: x["_score"], reverse=True)
    return results[:16]


async def _fetch_open_meteo(
    city_query: str,
    country_hint_cc: str | None,
) -> list[dict[str, Any]]:
    """Open-Meteo Geocoding: Global coverage of 3M+ places, supports clean city names."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params: dict[str, Any] = {"name": city_query, "count": 8, "language": "en", "format": "json"}
    if country_hint_cc:
        params["countryCode"] = country_hint_cc
    headers = {"User-Agent": "AstraAstrology/1.0"}
    items: list[dict[str, Any]] = []

    try:
        client = _get_http_client()
        resp = await client.get(url, params=params, headers=headers)
        if resp.status_code == 200:
            results = (resp.json() or {}).get("results", []) or []
            for r in results:
                lat = float(r.get("latitude") or 0.0)
                lon = float(r.get("longitude") or 0.0)
                name = r.get("name") or ""
                admin1 = r.get("admin1") or ""
                country = r.get("country") or ""
                cc = (r.get("country_code") or "").upper()
                pop = int(r.get("population") or 0)
                parts = [p for p in [name, admin1, country] if p]
                items.append(
                    {
                        "display_name": ", ".join(parts),
                        "place": name,
                        "city": name,
                        "state": admin1,
                        "country": country,
                        "country_code": cc,
                        "population": pop,
                        "latitude": lat,
                        "longitude": lon,
                        "_source": "open_meteo",
                    }
                )
    except Exception as exc:
        logger.debug(f"Open-Meteo geocoding failed for {city_query!r}: {exc}")

    return items


async def _fetch_nominatim(
    query: str,
    country_hint_cc: str | None,
) -> list[dict[str, Any]]:
    """Nominatim OSM Geocoding: English labels + optional country filter."""
    url = "https://nominatim.openstreetmap.org/search"
    headers = {
        "User-Agent": "AstraAstrology/1.0 (info@divinlink.com)",
        "Accept-Language": "en",
    }
    params: dict[str, Any] = {
        "q": query,
        "format": "json",
        "addressdetails": "1",
        "accept-language": "en",
        "limit": "6",
    }
    if country_hint_cc:
        params["countrycodes"] = country_hint_cc.lower()
    items: list[dict[str, Any]] = []

    try:
        client = _get_http_client()
        resp = await client.get(url, params=params, headers=headers)
        if resp.status_code == 200:
            data = resp.json() or []
            for d in data:
                try:
                    lat = float(d.get("lat"))
                    lon = float(d.get("lon"))
                except (TypeError, ValueError):
                    continue

                addr = d.get("address") or {}
                city = (
                    addr.get("city")
                    or addr.get("town")
                    or addr.get("village")
                    or addr.get("suburb")
                    or addr.get("municipality")
                    or addr.get("county")
                    or ""
                )
                cc = (addr.get("country_code") or "").upper()
                place_name = city or d.get("display_name", "").split(",")[0].strip()
                items.append(
                    {
                        "display_name": d.get("display_name", ""),
                        "place": place_name,
                        "city": city or place_name,
                        "state": addr.get("state", ""),
                        "country": addr.get("country", ""),
                        "country_code": cc,
                        "population": int((d.get("importance") or 0) * 10000),
                        "latitude": lat,
                        "longitude": lon,
                        "_source": "nominatim",
                    }
                )
    except Exception as exc:
        logger.debug(f"Nominatim lookup failed for {query!r}: {exc}")

    return items


async def _fetch_photon(query: str) -> list[dict[str, Any]]:
    """Photon Komoot Geocoding: Fuzzy OSM Elasticsearch search in English."""
    url = "https://photon.komoot.io/api/"
    params = {"q": query, "limit": "6", "lang": "en"}
    headers = {"User-Agent": "AstraAstrology/1.0"}
    items: list[dict[str, Any]] = []

    try:
        client = _get_http_client()
        resp = await client.get(url, params=params, headers=headers)
        if resp.status_code == 200:
            features = (resp.json() or {}).get("features", []) or []
            for f in features:
                props = f.get("properties", {}) or {}
                geom = f.get("geometry", {}) or {}
                coords = geom.get("coordinates") or []
                if len(coords) < 2:
                    continue
                lon, lat = float(coords[0]), float(coords[1])
                name = props.get("name") or ""
                state = props.get("state") or ""
                country = props.get("country") or ""
                cc = (props.get("countrycode") or "").upper()
                city = props.get("city") or props.get("district") or name
                parts = [p for p in [name, props.get("district"), state, country] if p]
                display_name = ", ".join(parts) or name
                items.append(
                    {
                        "display_name": display_name,
                        "place": name,
                        "city": city,
                        "state": state,
                        "country": country,
                        "country_code": cc,
                        "population": 1000 if props.get("osm_value") in ("city", "town") else 100,
                        "latitude": lat,
                        "longitude": lon,
                        "_source": "photon",
                    }
                )
    except Exception as exc:
        logger.debug(f"Photon lookup failed for {query!r}: {exc}")

    return items


def _is_duplicate(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Checks whether two locations represent essentially the same spot (~4 km)."""
    lat1, lon1 = float(a.get("latitude", 0.0)), float(a.get("longitude", 0.0))
    lat2, lon2 = float(b.get("latitude", 0.0)), float(b.get("longitude", 0.0))
    return abs(lat1 - lat2) < 0.04 and abs(lon1 - lon2) < 0.04


async def _read_redis_geo(cache_key: str) -> list[dict[str, Any]] | None:
    try:
        from app.core.redis import get_redis

        client = get_redis()
        if client is None:
            return None
        redis_key = "ast:geo:" + hashlib.sha256(cache_key.encode("utf-8")).hexdigest()[:24]
        raw = await asyncio.wait_for(client.get(redis_key), timeout=0.6)
        if not raw:
            return None
        parsed = json.loads(raw) if isinstance(raw, str) else raw
        return parsed if isinstance(parsed, list) else None
    except Exception:
        return None


async def _write_redis_geo(cache_key: str, raw_items: list[dict[str, Any]]) -> None:
    if not raw_items:
        return
    try:
        from app.core.redis import get_redis

        client = get_redis()
        if client is None:
            return
        redis_key = "ast:geo:" + hashlib.sha256(cache_key.encode("utf-8")).hexdigest()[:24]
        payload = json.dumps(raw_items, separators=(",", ":"))
        await asyncio.wait_for(client.set(redis_key, payload, ex=_REDIS_CACHE_TTL_SECONDS), timeout=0.8)
    except Exception:
        pass


async def geocode_place(
    query: str,
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
) -> list[dict[str, Any]]:
    """Main geocoding pipeline with offline gazetteer, smart query parsing, ranking, and L1/L2 cache."""
    clean_q = query.strip()
    if not clean_q or len(clean_q) < 2:
        return []

    city_part, country_hint_cc, region_hint = _parse_query(clean_q)
    city_norm = _normalize_text(city_part) or _normalize_text(clean_q)
    cache_key = f"{city_norm}|{country_hint_cc or ''}|{region_hint or ''}"

    now = time.time()
    cached = _RAW_CACHE.get(cache_key)
    raw_items: list[dict[str, Any]] | None = None
    if cached and (now - cached[0] < _CACHE_TTL_SECONDS):
        raw_items = cached[1]
    else:
        # Step 1: Curated local hubs + Offline 70K GeoNames index (<5ms)
        curated_matches = _match_curated(clean_q, city_norm, country_hint_cc, region_hint)
        offline_matches = _search_offline_gazetteer(city_norm, country_hint_cc, region_hint)
        local_candidates = curated_matches + offline_matches
        top_local_score = max((c.get("_score", 0.0) for c in local_candidates), default=0.0)
        top_local_pop = max((int(c.get("population") or 0) for c in local_candidates), default=0)

        # Short-circuit fast path when curated hubs match or the offline index has rich
        # coverage (e.g. a 250k+ metro or 5+ distinct matches). Ambiguous small towns like
        # "anandpur" (only 2 small entries in GeoNames) still fan out once to Redis/remote
        # so users see Madhya Pradesh, Jharkhand, Gujarat, Rajasthan, etc.
        has_strong_local = (
            (top_local_score >= 180.0 and top_local_pop >= 250_000)
            or (len(local_candidates) >= 5 and top_local_score >= 165.0)
        )
        has_exact_curated = any(
            c.get("_source") == "curated" and c.get("_score", 0.0) >= 140.0
            for c in local_candidates
        )

        if has_strong_local or has_exact_curated:
            candidates = local_candidates
        else:
            # Step 2: Check L2 Redis cache before falling back to third-party APIs
            redis_hit = await _read_redis_geo(cache_key)
            if redis_hit:
                raw_items = redis_hit
                candidates = []
            else:
                # Step 3: Parallel remote geocoders for small villages / streets
                search_city = city_part if len(city_part) >= 2 else clean_q
                tasks = [
                    _fetch_open_meteo(search_city, country_hint_cc),
                    _fetch_photon(clean_q),
                    _fetch_nominatim(clean_q, country_hint_cc),
                ]
                remote_results = await asyncio.gather(*tasks, return_exceptions=True)
                candidates = list(local_candidates)
                for res in remote_results:
                    if isinstance(res, list):
                        for item in res:
                            item["_score"] = _score_candidate(
                                item, city_norm, country_hint_cc, region_hint
                            )
                            candidates.append(item)

        if raw_items is None:
            candidates.sort(key=lambda c: c.get("_score", 0.0), reverse=True)
            merged: list[dict[str, Any]] = []
            for c in candidates:
                lat = float(c.get("latitude") or 0.0)
                if not c.get("place") or lat == 0.0:
                    continue
                if any(_is_duplicate(c, existing) for existing in merged):
                    continue
                merged.append(
                    {
                        "display_name": c["display_name"],
                        "place": c["place"],
                        "city": c.get("city") or c["place"],
                        "state": c.get("state") or "",
                        "country": c.get("country") or "",
                        "latitude": round(lat, 6),
                        "longitude": round(float(c.get("longitude") or 0.0), 6),
                        "zone_name": zone_for_coordinates(lat, float(c.get("longitude") or 0.0)),
                    }
                )
                if len(merged) >= 8:
                    break

            raw_items = merged
            if raw_items:
                if len(_RAW_CACHE) >= _MAX_CACHE_SIZE:
                    _RAW_CACHE.clear()
                _RAW_CACHE[cache_key] = (now, raw_items)
                # Persist remote hits to Upstash Redis in background-safe bounded call
                if not (has_strong_local or has_exact_curated):
                    await _write_redis_geo(cache_key, raw_items)

    return [_attach_timezone(item, year=year, month=month, day=day) for item in (raw_items or [])]


