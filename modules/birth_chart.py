"""Deterministic birth chart feature calculator for UI/UX demonstration.

Provides consistent Vedic (Sidereal / Lahiri) and Western (Tropical) sign,
ascendant, planetary positions, house placements, aspects, and Dasha estimates.
"""

from __future__ import annotations

from datetime import date, time
import hashlib
import math

ZODIAC_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

ELEMENTS = {
    "Aries": "Fire", "Leo": "Fire", "Sagittarius": "Fire",
    "Taurus": "Earth", "Virgo": "Earth", "Capricorn": "Earth",
    "Gemini": "Air", "Libra": "Air", "Aquarius": "Air",
    "Cancer": "Water", "Scorpio": "Water", "Pisces": "Water",
}

CITY_COORDS: dict[str, tuple[float, float]] = {
    "Ahmedabad": (23.0225, 72.5714),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.7041, 77.1025),
    "Bengaluru": (12.9716, 77.5946),
    "Pune": (18.5204, 73.8567),
    "Surat": (21.1702, 72.8311),
    "Jaipur": (26.9124, 75.7873),
    "Chennai": (13.0827, 80.2707),
    "Kolkata": (22.5726, 88.3639),
    "Hyderabad": (17.3850, 78.4867),
}

DASHA_LORDS = [
    "Ketu", "Venus", "Sun", "Moon", "Mars",
    "Rahu", "Jupiter", "Saturn", "Mercury",
]


def _sign_from_longitude(lon: float) -> tuple[str, float]:
    lon = lon % 360.0
    idx = int(lon // 30)
    deg = round(lon % 30.0, 2)
    return ZODIAC_SIGNS[idx], deg


def calculate_birth_chart(
    dob: date,
    tob: time,
    place: str,
    system: str = "Vedic (Sidereal - Lahiri)",
) -> dict:
    """Compute a deterministic birth chart summary, planets, and aspects."""
    day_of_year = dob.timetuple().tm_yday
    ayanamsa = 24.1 if "Vedic" in system else 0.0

    sun_tropical = ((day_of_year - 80) / 365.25) * 360.0
    sun_lon = (sun_tropical - ayanamsa) % 360.0
    sun_sign, sun_deg = _sign_from_longitude(sun_lon)

    days_since_ref = (dob - date(1990, 1, 1)).days + (tob.hour + tob.minute / 60.0) / 24.0
    moon_tropical = (days_since_ref / 27.32166) * 360.0 + 45.0
    moon_lon = (moon_tropical - ayanamsa) % 360.0
    moon_sign, moon_deg = _sign_from_longitude(moon_lon)

    lat, lon = CITY_COORDS.get(place, (23.0225, 72.5714))
    lst_hours = (tob.hour + tob.minute / 60.0 + (lon - 82.5) / 15.0) % 24.0
    asc_lon = (sun_lon + (lst_hours - 6.0) * 15.0 + lat * 0.15) % 360.0
    asc_sign, asc_deg = _sign_from_longitude(asc_lon)
    asc_idx = ZODIAC_SIGNS.index(asc_sign)

    seed_str = f"{dob.isoformat()}-{tob.isoformat()}-{place}-{system}"
    digest = int(hashlib.sha256(seed_str.encode()).hexdigest()[:12], 16)

    planet_specs = [
        ("Sun", sun_lon, False),
        ("Moon", moon_lon, False),
        ("Mercury", (sun_lon + ((digest >> 4) % 48) - 24) % 360.0, (digest % 5) == 0),
        ("Venus", (sun_lon + ((digest >> 8) % 90) - 45) % 360.0, (digest % 7) == 0),
        ("Mars", (days_since_ref * 0.524 - ayanamsa) % 360.0, (digest % 9) == 0),
        ("Jupiter", (days_since_ref * 0.083 - ayanamsa + 120) % 360.0, (digest % 4) == 0),
        ("Saturn", (days_since_ref * 0.0334 - ayanamsa + 260) % 360.0, (digest % 3) == 0),
        ("Rahu", (360.0 - (days_since_ref * 0.0529) - ayanamsa) % 360.0, True),
        ("Ketu", (180.0 - (days_since_ref * 0.0529) - ayanamsa) % 360.0, True),
    ]

    planets = []
    longitudes = {}
    for i, (name, plon, retro) in enumerate(planet_specs):
        sign, deg = _sign_from_longitude(plon)
        sign_idx = ZODIAC_SIGNS.index(sign)
        house = ((sign_idx - asc_idx) % 12) + 1
        strength = round(45 + 50 * abs(math.sin((plon + i * 19) * math.pi / 180.0)), 1)
        longitudes[name] = plon
        planets.append(
            {
                "Planet": name,
                "Sign": sign,
                "Element": ELEMENTS[sign],
                "Degree": f"{deg:.2f}°",
                "House": house,
                "Retrograde": "Yes" if retro else "No",
                "Strength": strength,
            }
        )

    # Calculate major planetary aspects (Conjunction 0°, Sextile 60°, Square 90°, Trine 120°, Opposition 180°)
    aspect_defs = [
        ("Conjunction", 0, 8),
        ("Sextile", 60, 6),
        ("Square", 90, 7),
        ("Trine", 120, 7),
        ("Opposition", 180, 8),
    ]
    aspects = []
    p_names = list(longitudes.keys())
    for i in range(len(p_names)):
        for j in range(i + 1, len(p_names)):
            p1, p2 = p_names[i], p_names[j]
            diff = abs(longitudes[p1] - longitudes[p2])
            if diff > 180:
                diff = 360 - diff
            for aname, angle, orb in aspect_defs:
                if abs(diff - angle) <= orb:
                    aspects.append(
                        {
                            "Planet 1": p1,
                            "Aspect": aname,
                            "Planet 2": p2,
                            "Orb": f"{abs(diff - angle):.1f}°",
                        }
                    )
                    break

    nakshatra_idx = int((moon_lon % 360.0) / (360.0 / 27.0))
    mahadasha = DASHA_LORDS[nakshatra_idx % 9]
    antardasha = DASHA_LORDS[(nakshatra_idx + (dob.year % 9)) % 9]

    return {
        "latitude": lat,
        "longitude": lon,
        "timezone": "Asia/Kolkata (UTC+05:30)",
        "sun_sign": sun_sign,
        "sun_deg": sun_deg,
        "moon_sign": moon_sign,
        "moon_deg": moon_deg,
        "ascendant": asc_sign,
        "asc_deg": asc_deg,
        "mahadasha": mahadasha,
        "antardasha": antardasha,
        "element_balance": {
            el: sum(1 for p in planets if p["Element"] == el)
            for el in ["Fire", "Earth", "Air", "Water"]
        },
        "planets": planets,
        "aspects": aspects,
    }
