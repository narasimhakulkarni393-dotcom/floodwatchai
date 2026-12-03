"""Static Karnataka reference content used by the server-rendered pages.

Only well-documented facts are listed. Figures that differ between sources are marked
`approx=True` and rendered with a "figures vary by source" flag.
"""

from __future__ import annotations

ZONES = ["coastal", "malnad", "north_river_basin", "urban_flooding", "south_interior"]

RIVERS = [
    {"id": "krishna", "en": "Krishna", "kn": "ಕೃಷ್ಣಾ",
     "districts": ["belagavi", "bagalkot", "vijayapura", "yadgir", "raichur"]},
    {"id": "bhima", "en": "Bhima", "kn": "ಭೀಮಾ",
     "districts": ["vijayapura", "kalaburagi", "yadgir"]},
    {"id": "tungabhadra", "en": "Tungabhadra", "kn": "ತುಂಗಭದ್ರಾ",
     "districts": ["shivamogga", "davanagere", "haveri", "vijayanagara", "ballari", "koppal", "raichur"]},
    {"id": "cauvery", "en": "Cauvery", "kn": "ಕಾವೇರಿ",
     "districts": ["kodagu", "hassan", "mandya", "mysuru", "chamarajanagar", "ramanagara"]},
    {"id": "kali", "en": "Kali", "kn": "ಕಾಳಿ", "districts": ["uttara-kannada"]},
    {"id": "netravati", "en": "Netravati", "kn": "ನೇತ್ರಾವತಿ", "districts": ["dakshina-kannada"]},
    {"id": "sharavathi", "en": "Sharavathi", "kn": "ಶರಾವತಿ", "districts": ["shivamogga", "uttara-kannada"]},
]

RESERVOIRS = [
    {"id": "almatti", "en": "Almatti (Lal Bahadur Shastri Sagar)", "kn": "ಆಲಮಟ್ಟಿ ಜಲಾಶಯ",
     "river": "krishna", "district": "vijayapura"},
    {"id": "narayanpur", "en": "Narayanpur (Basava Sagar)", "kn": "ನಾರಾಯಣಪುರ (ಬಸವ ಸಾಗರ)",
     "river": "krishna", "district": "yadgir"},
    {"id": "krs", "en": "Krishna Raja Sagara (KRS)", "kn": "ಕೃಷ್ಣರಾಜ ಸಾಗರ (ಕೆಆರ್‌ಎಸ್)",
     "river": "cauvery", "district": "mandya"},
    {"id": "kabini", "en": "Kabini", "kn": "ಕಬಿನಿ ಜಲಾಶಯ", "river": "cauvery", "district": "mysuru"},
    {"id": "tb_dam", "en": "Tungabhadra Dam (Hosapete)", "kn": "ತುಂಗಭದ್ರಾ ಜಲಾಶಯ (ಹೊಸಪೇಟೆ)",
     "river": "tungabhadra", "district": "vijayanagara"},
]

# Each event's text lives in i18n under history.<id>; districts link to district pages.
HISTORY = [
    {"id": "y2009", "year": 2009, "approx": True,
     "districts": ["bagalkot", "belagavi", "vijayapura", "raichur", "koppal", "ballari", "gadag", "haveri", "dharwad", "yadgir"]},
    {"id": "y2018", "year": 2018, "approx": True, "districts": ["kodagu", "dakshina-kannada", "hassan", "chikkamagaluru"]},
    {"id": "y2019", "year": 2019, "approx": True,
     "districts": ["belagavi", "bagalkot", "vijayapura", "raichur", "yadgir", "kodagu", "uttara-kannada", "shivamogga", "haveri", "dharwad", "gadag"]},
    {"id": "y2022", "year": 2022, "approx": False, "districts": ["bengaluru-urban"]},
]

HELPLINES = [
    {"id": "national", "number": "112"},
    {"id": "state", "number": "1070"},
    {"id": "district", "number": "1077"},
    {"id": "ndrf", "number": "011-24363260"},
]

AUTHORITIES = [
    {"id": "ksndmc", "name": "KSNDMC", "url": "https://www.ksndmc.org/"},
    {"id": "ksdma", "name": "KSDMA", "url": "https://ksdma.karnataka.gov.in/"},
    {"id": "imd", "name": "IMD", "url": "https://mausam.imd.gov.in/"},
    {"id": "cwc", "name": "CWC", "url": "https://cwc.gov.in/"},
]


def rivers_for(slug: str) -> list[dict]:
    return [r for r in RIVERS if slug in r["districts"]]


def reservoirs_for(slug: str) -> list[dict]:
    return [r for r in RESERVOIRS if r["district"] == slug]


def history_for(slug: str) -> list[dict]:
    return [h for h in HISTORY if slug in h["districts"]]
