"""Planet positions from NASA JPL DE440, with the call shapes of `swisseph`.

Replaces Swiss Ephemeris (dual AGPL / paid licence) with permissively licensed
parts only: NASA's DE440 ephemeris (public domain), `jplephem` and `skyfield`
(both MIT). `app.services.astrology.ephemeris.swe` exposes this module under the
names the rest of the code already uses, so callers do not change.

Conventions copied from Swiss Ephemeris, and checked against it:

* `calc_ut` returns apparent geocentric positions: light-time, annual
  aberration, precession and nutation, on the true ecliptic of date.
* With `FLG_SIDEREAL` the longitude is taken from the mean equinox of date and
  the ayanamsa is subtracted: sidereal = tropical - nutation - ayanamsa.
* Ayanamsas are the IAU 2006 general precession plus a fixed offset per school
  (the star-based "true" ones follow their star).

The hot path is plain Python: a Kundli makes over a thousand position calls, so
per-call cost matters more than vectorised throughput. The precession-nutation
matrix and delta-T are cached in 0.02-day buckets, which moves nothing by more
than about 0.002 arcseconds.
"""

from __future__ import annotations

import math
import os
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------- constants
# Same numeric values as pyswisseph, so code and stored data keep working.

SUN, MOON, MERCURY, VENUS, MARS, JUPITER, SATURN = 0, 1, 2, 3, 4, 5, 6
MEAN_NODE, TRUE_NODE = 10, 11
ECL_NUT = -1

FLG_JPLEPH, FLG_SWIEPH, FLG_MOSEPH = 1, 2, 4
FLG_SPEED = 256
FLG_SIDEREAL = 65536

CALC_RISE, CALC_SET = 1, 2
BIT_DISC_CENTER = 256

JUL_CAL, GREG_CAL = 0, 1

SIDM_FAGAN_BRADLEY = 0
SIDM_LAHIRI = 1
SIDM_RAMAN = 3
SIDM_KRISHNAMURTI = 5
SIDM_YUKTESHWAR = 7
SIDM_SURYASIDDHANTA = 21
SIDM_TRUE_PUSHYA = 29
SIDM_TRUE_MULA = 35

version = "DE440 (NASA JPL) via jplephem/skyfield"


class Error(Exception):
    """Raised where Swiss Ephemeris raises `swisseph.Error`."""


# ---------------------------------------------------------------- ephemeris file

_AU_KM = 149_597_870.7
_C_KM_PER_DAY = 299_792.458 * 86_400.0
_DEG = math.pi / 180.0
_ARCSEC = _DEG / 3600.0

_DEFAULT_FILES = ("de440.bsp", "de440s.bsp")


def _find_ephemeris() -> Path:
    explicit = os.environ.get("JPL_EPHEMERIS_FILE")
    if explicit:
        return Path(explicit)
    roots = [
        Path(os.environ.get("JPL_EPHEMERIS_DIR", "")),
        Path(__file__).resolve().parents[3] / "data" / "ephemeris",
        Path("/app/data/ephemeris"),
    ]
    for root in roots:
        for name in _DEFAULT_FILES:
            candidate = root / name
            if str(root) and candidate.is_file():
                return candidate
    raise Error(
        "JPL ephemeris file not found. Put de440.bsp in data/ephemeris/ or set JPL_EPHEMERIS_FILE."
    )


class _Segment:
    """One Chebyshev segment of the SPK file, evaluated in plain Python."""

    __slots__ = ("init", "intlen", "count", "_coef", "_cache")

    def __init__(self, segment: Any) -> None:
        init, intlen, coef = segment.load_array()  # days, days, (3, n_intervals, n_coef)
        self.init = float(init)
        self.intlen = float(intlen)
        self.count = coef.shape[1]
        self._coef = coef
        self._cache: dict[int, tuple[list[float], list[float], list[float]]] = {}

    def state(self, tdb: float) -> tuple[float, float, float, float, float, float]:
        """Position (km) and velocity (km/day) at TDB Julian day `tdb`."""
        idx = int((tdb - self.init) // self.intlen)
        if idx < 0 or idx >= self.count:
            if idx == self.count and tdb - self.init <= self.count * self.intlen + 1e-9:
                idx -= 1
            else:
                raise Error(f"date outside the ephemeris range (JD {tdb:.1f})")
        coefs = self._cache.get(idx)
        if coefs is None:
            block = self._coef[:, idx, :]
            coefs = (block[0].tolist(), block[1].tolist(), block[2].tolist())
            if len(self._cache) > 4096:
                self._cache.clear()
            self._cache[idx] = coefs
        s = 2.0 * (tdb - (self.init + idx * self.intlen)) / self.intlen - 1.0
        n = len(coefs[0])
        # Chebyshev T_k(s) and their derivatives dT_k/ds.
        t = [1.0, s]
        d = [0.0, 1.0]
        s2 = 2.0 * s
        for k in range(2, n):
            t.append(s2 * t[k - 1] - t[k - 2])
            d.append(2.0 * t[k - 1] + s2 * d[k - 1] - d[k - 2])
        scale = 2.0 / self.intlen
        cx, cy, cz = coefs
        x = y = z = vx = vy = vz = 0.0
        for k in range(n):
            tk = t[k]
            dk = d[k]
            x += cx[k] * tk
            y += cy[k] * tk
            z += cz[k] * tk
            vx += cx[k] * dk
            vy += cy[k] * dk
            vz += cz[k] * dk
        return x, y, z, vx * scale, vy * scale, vz * scale


class _Ephemeris:
    def __init__(self, path: Path) -> None:
        from jplephem.spk import SPK

        self.path = path
        self._spk = SPK.open(str(path))
        self.seg = {(s.center, s.target): _Segment(s) for s in self._spk.segments}

    def ssb(self, target: int, tdb: float) -> tuple[float, ...]:
        """Barycentric state of a body: 10 Sun, 1..9 planet barycentres, 399 Earth, 301 Moon."""
        if target in (399, 301):
            a = self.seg[(0, 3)].state(tdb)
            b = self.seg[(3, target)].state(tdb)
            return tuple(a[i] + b[i] for i in range(6))
        return self.seg[(0, target)].state(tdb)

    def geo_moon(self, tdb: float) -> tuple[float, ...]:
        a = self.seg[(3, 301)].state(tdb)
        b = self.seg[(3, 399)].state(tdb)
        return tuple(a[i] - b[i] for i in range(6))


_eph: _Ephemeris | None = None
_eph_lock = threading.Lock()


def _ephemeris() -> _Ephemeris:
    global _eph
    if _eph is None:
        with _eph_lock:
            if _eph is None:
                _eph = _Ephemeris(_find_ephemeris())
    return _eph


# ---------------------------------------------------------------- time and frames


@lru_cache(maxsize=1)
def _timescale() -> Any:
    from skyfield.api import load

    return load.timescale(builtin=True)


_BUCKET = 50.0  # buckets per day: 0.02 day


class _Frame:
    """Values that change slowly enough to share across a 0.02-day bucket."""

    __slots__ = ("jd", "dt_days", "rot", "dpsi", "deps", "eps_mean", "eps_true", "star_offsets")

    def __init__(self, jd_ut: float) -> None:
        from skyfield.framelib import ecliptic_frame
        from skyfield.nutationlib import iau2000b

        t = _timescale().ut1_jd(jd_ut)
        # IAU 2000B nutation (77 terms) instead of Skyfield's default 2000A
        # (1365 terms): within 0.001" of it, and about twenty times cheaper.
        t._nutation_angles = iau2000b(t.tt)
        self.jd = jd_ut
        self.star_offsets: dict[int, float] = {}
        self.dt_days = float(t.tt - jd_ut)
        m = ecliptic_frame.rotation_at(t)  # ICRS -> true ecliptic and equinox of date
        self.rot = tuple(tuple(float(v) for v in row) for row in m)
        dpsi, deps = t._nutation_angles_radians
        self.dpsi = float(dpsi) / _DEG
        self.deps = float(deps) / _DEG
        self.eps_mean = float(t._mean_obliquity_radians) / _DEG
        self.eps_true = self.eps_mean + self.deps


_frames: dict[int, _Frame] = {}


def _frame(jd_ut: float) -> _Frame:
    key = int(math.floor(jd_ut * _BUCKET + 0.5))
    fr = _frames.get(key)
    if fr is None:
        fr = _Frame(key / _BUCKET)
        if len(_frames) > 20000:
            _frames.clear()
        _frames[key] = fr
    return fr


def _rotate(
    rot: tuple[tuple[float, ...], ...], x: float, y: float, z: float
) -> tuple[float, float, float]:
    r0, r1, r2 = rot
    return (
        r0[0] * x + r0[1] * y + r0[2] * z,
        r1[0] * x + r1[1] * y + r1[2] * z,
        r2[0] * x + r2[1] * y + r2[2] * z,
    )


# ---------------------------------------------------------------- ayanamsa

_T_PER_CENTURY = 36525.0


def _general_precession_arcsec(jd: float) -> float:
    """IAU 2006 general precession in longitude, p_A (Capitaine et al. 2003)."""
    t = (jd - 2451545.0) / _T_PER_CENTURY
    return (
        5028.796195 * t
        + 1.1054348 * t * t
        + 0.00007964 * t**3
        - 0.000023857 * t**4
        - 0.0000000383 * t**5
    )


# Ayanamsa = p_A(jd_ut) + offset, in arcseconds. Offsets reproduce each school's
# definition at its epoch (checked against Swiss Ephemeris to 0.002" over
# 1800-2100; Surya Siddhanta to 0.04").
_AYANAMSA_OFFSET_ARCSEC: dict[int, float] = {
    SIDM_LAHIRI: 85885.532,
    SIDM_KRISHNAMURTI: 85536.864,
    SIDM_RAMAN: 80678.847,
    SIDM_YUKTESHWAR: 80923.691,
    SIDM_SURYASIDDHANTA: 75222.217,
}

# Star-based ("true") ayanamsas: the star's apparent longitude (mean equinox of
# date) minus the sidereal longitude the school fixes for it. Hipparcos (2007
# reduction) astrometry. Matches Swiss Ephemeris to 0.03".
_STAR_AYANAMSA: dict[int, tuple[float, dict[str, Any]]] = {
    # delta Cancri (Pushya) at 16 Cancer 00'
    SIDM_TRUE_PUSHYA: (
        106.0,
        {
            "ra_hours": (8, 44, 41.09921),
            "dec_degrees": (18, 9, 15.5034),
            "ra_mas_per_year": -17.67,
            "dec_mas_per_year": -228.46,
            "parallax_mas": 23.97,
            "radial_km_per_s": 17.14,
        },
    ),
    # lambda Scorpii (Mula) at 0 Sagittarius
    SIDM_TRUE_MULA: (
        240.0,
        {
            "ra_hours": (17, 33, 36.52012),
            "dec_degrees": (-37, 6, 13.7648),
            "ra_mas_per_year": -8.53,
            "dec_mas_per_year": -30.80,
            "parallax_mas": 5.71,
            "radial_km_per_s": -3.0,
        },
    ),
}


@lru_cache(maxsize=1)
def _sky_earth() -> Any:
    from skyfield.api import load_file

    return load_file(str(_ephemeris().path))["earth"]


@lru_cache(maxsize=8)
def _sky_star(mode: int) -> Any:
    from skyfield.api import Star

    return Star(**_STAR_AYANAMSA[mode][1])


def _star_offset_arcsec(mode: int, fr: _Frame) -> float:
    """(ayanamsa - general precession) at the frame's bucket time, in arcseconds."""
    off = fr.star_offsets.get(mode)
    if off is None:
        from skyfield.framelib import ecliptic_frame

        t = _timescale().ut1_jd(fr.jd)
        app = _sky_earth().at(t).observe(_sky_star(mode)).apparent()
        _, lon, _ = app.frame_latlon(ecliptic_frame)
        ayan = (float(lon.degrees) - fr.dpsi - _STAR_AYANAMSA[mode][0]) % 360.0
        if ayan > 180.0:
            ayan -= 360.0
        off = ayan * 3600.0 - _general_precession_arcsec(fr.jd)
        fr.star_offsets[mode] = off
    return off


def get_ayanamsa_ut(jd_ut: float, *, sid_mode: int = SIDM_LAHIRI) -> float:
    """Ayanamsa in degrees, mean equinox of date (like `swe.get_ayanamsa_ut`)."""
    base = _general_precession_arcsec(jd_ut)
    if sid_mode in _STAR_AYANAMSA:
        return (base + _star_offset_arcsec(sid_mode, _frame(jd_ut))) / 3600.0
    offset = _AYANAMSA_OFFSET_ARCSEC.get(sid_mode)
    if offset is None:
        raise Error(f"unsupported ayanamsa mode {sid_mode}")
    return (base + offset) / 3600.0


# ---------------------------------------------------------------- positions

_NAIF = {SUN: 10, MERCURY: 1, VENUS: 2, MARS: 4, JUPITER: 5, SATURN: 6}


def _apparent(
    body: int, jd_ut: float, fr: _Frame
) -> tuple[float, float, float, float, float, float]:
    """Apparent geocentric position on the true ecliptic of date.

    Returns (lon_deg, lat_deg, dist_au, lon_speed, lat_speed, dist_speed) per day.
    """
    eph = _ephemeris()
    tdb = jd_ut + fr.dt_days
    ex, ey, ez, evx, evy, evz = eph.ssb(399, tdb)

    if body == MOON:
        # Geocentric directly: light time of ~1.3 s, one iteration is plenty.
        gx, gy, gz, gvx, gvy, gvz = eph.geo_moon(tdb)
        lt = math.sqrt(gx * gx + gy * gy + gz * gz) / _C_KM_PER_DAY
        gx, gy, gz, gvx, gvy, gvz = eph.geo_moon(tdb - lt)
        # The Earth moved during that light time too; use its position at tdb.
        mx, my, mz = gx, gy, gz
        bx, by, bz, *_ = eph.ssb(399, tdb - lt)
        gx = mx + bx - ex
        gy = my + by - ey
        gz = mz + bz - ez
    else:
        target = _NAIF[body]
        lt = 0.0
        for _ in range(3):
            px, py, pz, pvx, pvy, pvz = eph.ssb(target, tdb - lt)
            gx, gy, gz = px - ex, py - ey, pz - ez
            new_lt = math.sqrt(gx * gx + gy * gy + gz * gz) / _C_KM_PER_DAY
            if abs(new_lt - lt) < 1e-12:
                break
            lt = new_lt
        gvx, gvy, gvz = pvx - evx, pvy - evy, pvz - evz

    dist = math.sqrt(gx * gx + gy * gy + gz * gz)
    ux, uy, uz = gx / dist, gy / dist, gz / dist

    if body != SUN and body != MOON:
        # Light bending by the Sun (IERS Conventions 2010, eq. 7.6 form), up to
        # about 1" near conjunction. The Moon is too close for it to matter.
        sx, sy, sz, *_ = eph.ssb(10, tdb)
        qx, qy, qz = (gx + ex) - sx, (gy + ey) - sy, (gz + ez) - sz  # Sun -> body
        nx, ny, nz = ex - sx, ey - sy, ez - sz  # Sun -> Earth
        qd = math.sqrt(qx * qx + qy * qy + qz * qz)
        nd = math.sqrt(nx * nx + ny * ny + nz * nz)
        qx, qy, qz = qx / qd, qy / qd, qz / qd
        nx, ny, nz = nx / nd, ny / nd, nz / nd
        denom = 1.0 + (qx * nx + qy * ny + qz * nz)
        if denom > 1e-9:
            g = 2.0 * 9.8706e-9 / (nd / _AU_KM) / denom  # 2*GM_sun/(c^2 AU) = 1.974e-8
            uq = ux * qx + uy * qy + uz * qz
            nu = nx * ux + ny * uy + nz * uz
            ux += g * (uq * nx - nu * qx)
            uy += g * (uq * ny - nu * qy)
            uz += g * (uq * nz - nu * qz)
            un = math.sqrt(ux * ux + uy * uy + uz * uz)
            ux, uy, uz = ux / un, uy / un, uz / un

    # Annual aberration (special relativity), Earth's barycentric velocity.
    bx, by, bz = evx / _C_KM_PER_DAY, evy / _C_KM_PER_DAY, evz / _C_KM_PER_DAY
    ub = ux * bx + uy * by + uz * bz
    b2 = bx * bx + by * by + bz * bz
    rg = math.sqrt(1.0 - b2)
    f1 = 1.0 + ub
    f2 = 1.0 + ub / (1.0 + rg)
    ax = (rg * ux + f2 * bx) / f1
    ay = (rg * uy + f2 * by) / f1
    az = (rg * uz + f2 * bz) / f1

    x, y, z = _rotate(fr.rot, ax, ay, az)
    vx, vy, vz = _rotate(fr.rot, gvx / dist, gvy / dist, gvz / dist)

    rxy2 = x * x + y * y
    lon = math.atan2(y, x) / _DEG % 360.0
    lat = math.atan2(z, math.sqrt(rxy2)) / _DEG
    lon_speed = (x * vy - y * vx) / rxy2 / _DEG
    r2 = rxy2 + z * z
    lat_speed = (vz * rxy2 - z * (x * vx + y * vy)) / (r2 * math.sqrt(rxy2)) / _DEG
    rdot = (gx * gvx + gy * gvy + gz * gvz) / dist
    return lon, lat, dist / _AU_KM, lon_speed, lat_speed, rdot / _AU_KM


def _mean_node(jd_ut: float, fr: _Frame) -> tuple[float, float]:
    """Mean lunar ascending node, mean equinox of date (Meeus / ELP), degrees and deg/day."""
    t = (jd_ut + fr.dt_days - 2451545.0) / _T_PER_CENTURY
    om = 125.0445479 - 1934.1362891 * t + 0.0020754 * t * t + t**3 / 467441.0 - t**4 / 60616000.0
    speed = (-1934.1362891 + 2 * 0.0020754 * t + 3 * t * t / 467441.0) / _T_PER_CENTURY
    return om % 360.0, speed


def _true_node(jd_ut: float, fr: _Frame) -> tuple[float, float]:
    """Osculating lunar node from the Moon's geometric geocentric state, mean equinox of date."""
    eph = _ephemeris()
    tdb = jd_ut + fr.dt_days

    def node_at(t_tdb: float) -> float:
        x, y, z, vx, vy, vz = eph.geo_moon(t_tdb)
        x, y, z = _rotate(fr.rot, x, y, z)
        vx, vy, vz = _rotate(fr.rot, vx, vy, vz)
        hx = y * vz - z * vy
        hy = z * vx - x * vz
        return math.atan2(hx, -hy) / _DEG

    lon = node_at(tdb)
    h = 0.01
    speed = (((node_at(tdb + h) - node_at(tdb - h)) + 180.0) % 360.0 - 180.0) / (2 * h)
    # rot is the true ecliptic of date; take nutation out to get the mean equinox.
    return (lon - fr.dpsi) % 360.0, speed


def calc_ut(
    jd_ut: float, body: int, flags: int = FLG_SWIEPH, *, sid_mode: int = SIDM_LAHIRI
) -> tuple[tuple[float, float, float, float, float, float], int]:
    """Like `swe.calc_ut`: ((lon, lat, dist, lon_speed, lat_speed, dist_speed), retflag)."""
    fr = _frame(jd_ut)

    if body == ECL_NUT:
        return (fr.eps_true, fr.eps_mean, fr.dpsi, fr.deps, 0.0, 0.0), flags

    sidereal = bool(flags & FLG_SIDEREAL)
    if body in (MEAN_NODE, TRUE_NODE):
        lon_mean, speed = _mean_node(jd_ut, fr) if body == MEAN_NODE else _true_node(jd_ut, fr)
        if sidereal:
            lon = (lon_mean - get_ayanamsa_ut(jd_ut, sid_mode=sid_mode)) % 360.0
        else:
            lon = (lon_mean + fr.dpsi) % 360.0
        out = (lon, 0.0, 0.0025695552898463476, speed, 0.0, 0.0)
    elif body in _NAIF or body == MOON:
        lon, lat, dist, slon, slat, sdist = _apparent(body, jd_ut, fr)
        if sidereal:
            lon = (lon - fr.dpsi - get_ayanamsa_ut(jd_ut, sid_mode=sid_mode)) % 360.0
        out = (lon, lat, dist, slon, slat, sdist)
    else:
        raise Error(f"unsupported body {body}")

    if not flags & FLG_SPEED:
        out = (out[0], out[1], out[2], 0.0, 0.0, 0.0)
    return out, (flags & (FLG_SPEED | FLG_SIDEREAL)) | FLG_JPLEPH


# ---------------------------------------------------------------- calendar


def julday(year: int, month: int, day: int, hour: float = 12.0, cal: int = GREG_CAL) -> float:
    """Julian day number (Meeus, Astronomical Algorithms ch. 7), like `swe.julday`."""
    y, m = year, month
    if m <= 2:
        y -= 1
        m += 12
    b = 0
    if cal == GREG_CAL:
        a = math.floor(y / 100)
        b = 2 - a + math.floor(a / 4)
    jd = math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + day + b - 1524.5
    return jd + hour / 24.0


def revjul(jd: float, cal: int = GREG_CAL) -> tuple[int, int, int, float]:
    """Calendar date from a Julian day, like `swe.revjul`: (year, month, day, hour)."""
    z = math.floor(jd + 0.5)
    f = jd + 0.5 - z
    if cal == GREG_CAL:
        alpha = math.floor((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - math.floor(alpha / 4)
    else:
        a = z
    b = a + 1524
    c = math.floor((b - 122.1) / 365.25)
    d = math.floor(365.25 * c)
    e = math.floor((b - d) / 30.6001)
    day = b - d - math.floor(30.6001 * e)
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    return int(year), int(month), int(day), f * 24.0


# ---------------------------------------------------------------- sidereal time and houses


def _gast_deg(jd_ut: float, fr: _Frame) -> float:
    """Greenwich apparent sidereal time in degrees (IAU 1982 GMST + equation of the equinoxes)."""
    t = (jd_ut - 2451545.0) / _T_PER_CENTURY
    gmst = (
        280.46061837
        + 360.98564736629 * (jd_ut - 2451545.0)
        + 0.000387933 * t * t
        - t**3 / 38710000.0
    )
    return (gmst + fr.dpsi * math.cos(fr.eps_true * _DEG)) % 360.0


def _mc(armc: float, eps: float) -> float:
    a = armc * _DEG
    return math.atan2(math.sin(a), math.cos(a) * math.cos(eps * _DEG)) / _DEG % 360.0


def _asc(oa: float, lat: float, eps: float) -> float:
    """Ecliptic point rising at oblique ascension `oa` (the Ascendant for ARMC = oa - 90)."""
    a = (oa - 90.0) * _DEG
    e = eps * _DEG
    return (
        math.atan2(math.cos(a), -(math.sin(a) * math.cos(e) + math.tan(lat * _DEG) * math.sin(e)))
        / _DEG
        % 360.0
    )


def _placidus_cusp(armc: float, lat: float, eps: float, frac: float, below: bool) -> float:
    e = eps * _DEG
    tanf = math.tan(lat * _DEG)
    ra = (armc + 180.0 - frac * 90.0) if below else (armc + frac * 90.0)
    for _ in range(100):
        lon = math.atan2(math.sin(ra * _DEG), math.cos(ra * _DEG) * math.cos(e))
        dec = math.asin(math.sin(e) * math.sin(lon))
        x = tanf * math.tan(dec)
        if x > 1.0 or x < -1.0:
            raise Error("Placidus cusp undefined at this latitude")
        ad = math.asin(x) / _DEG
        new_ra = (armc + 180.0 - frac * (90.0 - ad)) if below else (armc + frac * (90.0 + ad))
        if abs(((new_ra - ra) + 180.0) % 360.0 - 180.0) < 1e-10:
            ra = new_ra
            break
        ra = new_ra
    lon = math.atan2(math.sin(ra * _DEG), math.cos(ra * _DEG) * math.cos(e))
    return lon / _DEG % 360.0


def _tropical_houses(
    armc: float, lat: float, eps: float, hsys: bytes
) -> tuple[list[float], float, float]:
    code = hsys.decode() if isinstance(hsys, (bytes, bytearray)) else str(hsys)
    asc = _asc(armc + 90.0, lat, eps)
    mc = _mc(armc, eps)
    if code in ("P", "K") and abs(lat) >= 90.0 - eps:
        raise Error("house system undefined inside the polar circles")
    if code == "P":
        c11 = _placidus_cusp(armc, lat, eps, 1.0 / 3.0, False)
        c12 = _placidus_cusp(armc, lat, eps, 2.0 / 3.0, False)
        c2 = _placidus_cusp(armc, lat, eps, 2.0 / 3.0, True)
        c3 = _placidus_cusp(armc, lat, eps, 1.0 / 3.0, True)
        cusps = [
            asc,
            c2,
            c3,
            (mc + 180.0) % 360.0,
            (c11 + 180.0) % 360.0,
            (c12 + 180.0) % 360.0,
            (asc + 180.0) % 360.0,
            (c2 + 180.0) % 360.0,
            (c3 + 180.0) % 360.0,
            mc,
            c11,
            c12,
        ]
    elif code == "K":
        e = eps * _DEG
        sina = math.sin(mc * _DEG) * math.sin(e) / math.cos(lat * _DEG)
        sina = max(-1.0, min(1.0, sina))
        cosa = math.sqrt(1.0 - sina * sina)
        c = math.atan(math.tan(lat * _DEG) / cosa)
        ad3 = math.asin(math.sin(c) * sina) / _DEG / 3.0
        c11 = _asc(armc + 30.0 - 2.0 * ad3, lat, eps)
        c12 = _asc(armc + 60.0 - ad3, lat, eps)
        c2 = _asc(armc + 120.0 + ad3, lat, eps)
        c3 = _asc(armc + 150.0 + 2.0 * ad3, lat, eps)
        cusps = [
            asc,
            c2,
            c3,
            (mc + 180.0) % 360.0,
            (c11 + 180.0) % 360.0,
            (c12 + 180.0) % 360.0,
            (asc + 180.0) % 360.0,
            (c2 + 180.0) % 360.0,
            (c3 + 180.0) % 360.0,
            mc,
            c11,
            c12,
        ]
    elif code in ("E", "A", "W"):
        cusps = [(asc + 30.0 * i) % 360.0 for i in range(12)]
    else:
        raise Error(f"unsupported house system {code!r}")
    return cusps, asc, mc


def _vertex(armc: float, lat: float, eps: float) -> float:
    """Western intersection of the prime vertical with the ecliptic."""
    th, ph, e = armc * _DEG, lat * _DEG, eps * _DEG
    zx, zy, zz = math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)
    ex, ey = -math.sin(th), math.cos(th)  # east point, ez = 0
    nx, ny, nz = -zz * ey, zz * ex, zx * ey - zy * ex  # zenith x east
    kx, ky, kz = 0.0, -math.sin(e), math.cos(e)  # ecliptic pole
    dx, dy, dz = ny * kz - nz * ky, nz * kx - nx * kz, nx * ky - ny * kx
    if dx * ex + dy * ey > 0.0:
        dx, dy, dz = -dx, -dy, -dz
    return math.atan2(dy * math.cos(e) + dz * math.sin(e), dx) / _DEG % 360.0


def _ascmc(armc: float, lat: float, eps: float, asc: float, mc: float) -> tuple[float, ...]:
    colat = (90.0 - lat) if lat >= 0 else (-90.0 - lat)
    return (
        asc,
        mc,
        armc % 360.0,
        _vertex(armc, lat, eps),
        _asc(armc + 90.0, 0.0, eps),  # equatorial ascendant
        (_asc(armc - 90.0, lat, eps) + 180.0) % 360.0,  # co-ascendant (Koch)
        _asc(armc + 90.0, colat, eps),  # co-ascendant (Munkasey)
        _asc(armc - 90.0, lat, eps),  # polar ascendant
    )


def houses_ex(
    jd_ut: float,
    lat: float,
    lon: float,
    hsys: bytes = b"P",
    flags: int = 0,
    *,
    sid_mode: int = SIDM_LAHIRI,
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Like `swe.houses_ex`: (12 cusps, 8 ascmc values)."""
    fr = _frame(jd_ut)
    armc = (_gast_deg(jd_ut, fr) + lon) % 360.0
    eps = fr.eps_true
    cusps, asc, mc = _tropical_houses(armc, lat, eps, hsys)
    ascmc = list(_ascmc(armc, lat, eps, asc, mc))
    if flags & FLG_SIDEREAL:
        shift = get_ayanamsa_ut(jd_ut, sid_mode=sid_mode) + fr.dpsi
        cusps = [(c - shift) % 360.0 for c in cusps]
        for i in (0, 1, 3, 4, 5, 6, 7):
            ascmc[i] = (ascmc[i] - shift) % 360.0
        code = hsys.decode() if isinstance(hsys, (bytes, bytearray)) else str(hsys)
        if code == "W":
            start = math.floor(ascmc[0] / 30.0) * 30.0
            cusps = [(start + 30.0 * i) % 360.0 for i in range(12)]
    elif (hsys.decode() if isinstance(hsys, (bytes, bytearray)) else str(hsys)) == "W":
        start = math.floor(asc / 30.0) * 30.0
        cusps = [(start + 30.0 * i) % 360.0 for i in range(12)]
    return tuple(cusps), tuple(ascmc)


def houses_armc(
    armc: float, lat: float, eps: float, hsys: bytes = b"P"
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Like `swe.houses_armc`: tropical houses from ARMC and obliquity."""
    cusps, asc, mc = _tropical_houses(armc, lat, eps, hsys)
    if (hsys.decode() if isinstance(hsys, (bytes, bytearray)) else str(hsys)) == "W":
        start = math.floor(asc / 30.0) * 30.0
        cusps = [(start + 30.0 * i) % 360.0 for i in range(12)]
    return tuple(cusps), _ascmc(armc, lat, eps, asc, mc)


# ---------------------------------------------------------------- sunrise and sunset

_SUN_RADIUS_ARCSEC_AT_1AU = 959.63
_HORIZON_REFRACTION_DEG = (
    0.60988  # refraction (1013.25 hPa, 0 C) plus solar parallax, as Swiss uses
)
_EARTH_EQUATORIAL_KM = 6378.137
_MOON_RADIUS_KM = 1737.4
_AU_KM = 149597870.7


def _body_equatorial(body: int, jd_ut: float) -> tuple[float, float, float, float]:
    """Apparent RA and declination of a body (radians), its distance (AU), and GAST (deg)."""
    fr = _frame(jd_ut)
    lam, beta, dist, *_ = _apparent(body, jd_ut, fr)
    e = fr.eps_true * _DEG
    lr, br = lam * _DEG, beta * _DEG
    dec = math.asin(math.sin(br) * math.cos(e) + math.cos(br) * math.sin(e) * math.sin(lr))
    ra = math.atan2(math.sin(lr) * math.cos(e) - math.tan(br) * math.sin(e), math.cos(lr))
    return ra, dec, dist, _gast_deg(jd_ut, fr)


def _body_altitude(body: int, jd_ut: float, lat: float, lon: float) -> tuple[float, float]:
    """Geocentric true altitude of a body's centre (deg) and its distance (AU)."""
    ra, dec, dist, gast = _body_equatorial(body, jd_ut)
    ha = (gast + lon) * _DEG - ra
    phi = lat * _DEG
    alt = math.asin(math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(ha))
    return alt / _DEG, dist


def _h0(dist: float, disc_center: bool, body: int = SUN) -> float:
    if body == MOON:
        dist_km = max(1000.0, dist * _AU_KM)
        parallax_deg = math.asin(min(1.0, _EARTH_EQUATORIAL_KM / dist_km)) / _DEG
        # _HORIZON_REFRACTION_DEG includes tiny solar parallax (~0.0024 deg); use pure 34' (~0.5667) + Moon parallax
        h0 = -0.5667 + parallax_deg
        if not disc_center:
            h0 -= math.asin(min(1.0, _MOON_RADIUS_KM / dist_km)) / _DEG
        return h0
    h0 = -_HORIZON_REFRACTION_DEG
    if not disc_center:
        h0 -= _SUN_RADIUS_ARCSEC_AT_1AU / dist / 3600.0
    return h0


def _event_near(
    t: float, lat: float, lon: float, rising: bool, disc_center: bool, body: int = SUN
) -> float | None:
    """Rise (or set) closest to `t`, by iterating on the hour angle. None if it fails."""
    phi = lat * _DEG
    turn_rate = 360.98564736629 if body == SUN else 347.805  # Moon lags ~13.18 deg/day
    for _ in range(15):
        ra, dec, dist, gast = _body_equatorial(body, t)
        cos_h0 = (math.sin(_h0(dist, disc_center, body) * _DEG) - math.sin(phi) * math.sin(dec)) / (
            math.cos(phi) * math.cos(dec)
        )
        if not -1.0 < cos_h0 < 1.0:
            return None
        h0 = math.acos(cos_h0) / _DEG
        target = -h0 if rising else h0
        ha = (gast + lon - ra / _DEG) % 360.0
        dt = (((target - ha) + 180.0) % 360.0 - 180.0) / turn_rate
        t += dt
        if abs(dt) < 2e-8:  # ~2 ms
            return t
    return None


def _scan_event(
    jd_ut: float, lat: float, lon: float, rising: bool, disc_center: bool, body: int = SUN
) -> float | None:
    """Slow, robust search used where the hour-angle iteration does not converge."""

    def f(t: float) -> float:
        alt, dist = _body_altitude(body, t, lat, lon)
        return alt - _h0(dist, disc_center, body)

    step = 1.0 / 24.0
    t0 = jd_ut
    f0 = f(t0)
    for _ in range(int(1.6 / step)):
        t1 = t0 + step
        f1 = f(t1)
        if (f0 < 0.0 <= f1) if rising else (f0 > 0.0 >= f1):
            a, b, fa, fb = t0, t1, f0, f1
            for _ in range(60):
                m = b - fb * (b - a) / (fb - fa) if fb != fa else 0.5 * (a + b)
                if not (a < m < b):
                    m = 0.5 * (a + b)
                fm = f(m)
                if abs(fm) < 1e-9 or (b - a) < 1e-8:
                    return m
                if (fa < 0.0) == (fm < 0.0):
                    a, fa = m, fm
                else:
                    b, fb = m, fm
            return 0.5 * (a + b)
        t0, f0 = t1, f1
    return None


def rise_trans(
    jd_ut: float,
    body: int,
    rsmi: int,
    geopos: tuple[float, float, float],
    atpress: float = 0.0,
    attemp: float = 0.0,
    flags: int = 0,
) -> tuple[int, tuple[float, ...]]:
    """Like `swe.rise_trans` for the Sun and Moon: the next rise or set after `jd_ut`.

    Returns (0, (jd, 0, ...)) when found, (-2, zeros) when the body stays above
    or below the horizon (polar day or night).
    """
    if body not in (SUN, MOON):
        raise Error("rise_trans supports Sun and Moon only")
    lon, lat = float(geopos[0]), float(geopos[1])
    rising = bool(rsmi & CALC_RISE)
    if not rising and not rsmi & CALC_SET:
        raise Error("rise_trans needs CALC_RISE or CALC_SET")
    disc_center = bool(rsmi & BIT_DISC_CENTER)

    found: float | None = None
    t = jd_ut
    for _ in range(3):
        ev = _event_near(t, lat, lon, rising, disc_center, body)
        if ev is None:
            found = None
            break
        if ev > jd_ut:
            found = ev
            break
        t = ev + 1.0
    if found is None:
        found = _scan_event(jd_ut, lat, lon, rising, disc_center, body)
    if found is None:
        return -2, (0.0,) * 10
    return 0, (found, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)


# ---------------------------------------------------------------- eclipse geometry

_SUN_RADIUS_KM = 696_000.0


def _equatorial_km(body: int, jd_ut: float) -> tuple[tuple[float, float, float], float]:
    """Geocentric equatorial vector of a body in km, and GAST in degrees."""
    ra, dec, dist, gast = _body_equatorial(body, jd_ut)
    r = dist * _AU_KM
    c = math.cos(dec)
    return (r * c * math.cos(ra), r * c * math.sin(ra), r * math.sin(dec)), gast


def _norm(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _angle_deg(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    cx = a[1] * b[2] - a[2] * b[1]
    cy = a[2] * b[0] - a[0] * b[2]
    cz = a[0] * b[1] - a[1] * b[0]
    dot = a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    return math.atan2(math.sqrt(cx * cx + cy * cy + cz * cz), dot) / _DEG


def sun_moon_seen_from(
    jd_ut: float, lat: float, lon: float
) -> tuple[float, float, float, float, float]:
    """The Sun and Moon as a person at (lat, lon) sees them, all in degrees.

    Returns (separation, Sun radius, Moon radius, Sun altitude, Moon altitude).
    Altitudes are of the centres, without refraction.
    """
    sun, gast = _equatorial_km(SUN, jd_ut)
    moon, _ = _equatorial_km(MOON, jd_ut)
    # Observer on the WGS84 ellipsoid at sea level.
    phi, theta = lat * _DEG, (gast + lon) * _DEG
    flat = 1.0 / 298.257223563
    c = 1.0 / math.sqrt(math.cos(phi) ** 2 + (1.0 - flat) ** 2 * math.sin(phi) ** 2)
    rxy = _EARTH_EQUATORIAL_KM * c * math.cos(phi)
    ox, oy = rxy * math.cos(theta), rxy * math.sin(theta)
    oz = _EARTH_EQUATORIAL_KM * c * (1.0 - flat) ** 2 * math.sin(phi)
    up = (math.cos(phi) * math.cos(theta), math.cos(phi) * math.sin(theta), math.sin(phi))
    s = (sun[0] - ox, sun[1] - oy, sun[2] - oz)
    m = (moon[0] - ox, moon[1] - oy, moon[2] - oz)
    return (
        _angle_deg(s, m),
        math.asin(_SUN_RADIUS_KM / _norm(s)) / _DEG,
        math.asin(_MOON_RADIUS_KM / _norm(m)) / _DEG,
        90.0 - _angle_deg(up, s),
        90.0 - _angle_deg(up, m),
    )


def moon_shadow_on_earth(jd_ut: float) -> tuple[float, float, float, float]:
    """The Moon's shadow in the plane through the Earth's centre, in Earth radii.

    Returns (axis distance from the centre, penumbra radius, umbra radius, umbra
    radius on the surface nearest the Moon). A negative umbra means the dark
    cone reaches that far, so the eclipse is total there; positive is annular.
    """
    sun, _ = _equatorial_km(SUN, jd_ut)
    moon, _ = _equatorial_km(MOON, jd_ut)
    d = (moon[0] - sun[0], moon[1] - sun[1], moon[2] - sun[2])
    dist = _norm(d)
    u = (d[0] / dist, d[1] / dist, d[2] / dist)
    z = -(moon[0] * u[0] + moon[1] * u[1] + moon[2] * u[2])
    px, py, pz = moon[0] + z * u[0], moon[1] + z * u[1], moon[2] + z * u[2]
    re = _EARTH_EQUATORIAL_KM
    gamma = math.sqrt(px * px + py * py + pz * pz) / re
    f1 = math.asin((_SUN_RADIUS_KM + _MOON_RADIUS_KM) / dist)
    f2 = math.asin((_SUN_RADIUS_KM - _MOON_RADIUS_KM) / dist)
    pen = (z + _MOON_RADIUS_KM / math.sin(f1)) * math.tan(f1) / re
    umb = (z - _MOON_RADIUS_KM / math.sin(f2)) * math.tan(f2) / re
    z_top = z - re * math.sqrt(max(0.0, 1.0 - gamma * gamma))
    umb_top = (z_top - _MOON_RADIUS_KM / math.sin(f2)) * math.tan(f2) / re
    return gamma, pen, umb, umb_top


def moon_in_earth_shadow(jd_ut: float) -> tuple[float, float, float]:
    """(Moon's distance from the shadow's centre, Moon radius, umbra radius), degrees."""
    sun, _ = _equatorial_km(SUN, jd_ut)
    moon, _ = _equatorial_km(MOON, jd_ut)
    ds, dm = _norm(sun), _norm(moon)
    par_m = math.asin(_EARTH_EQUATORIAL_KM / dm) / _DEG
    par_s = math.asin(_EARTH_EQUATORIAL_KM / ds) / _DEG
    r_s = math.asin(_SUN_RADIUS_KM / ds) / _DEG
    # The atmosphere widens the shadow by a fiftieth, as almanacs count it.
    umbra = 1.02 * (0.99834 * par_m + par_s - r_s)
    sep = _angle_deg((-sun[0], -sun[1], -sun[2]), moon)
    return sep, math.asin(_MOON_RADIUS_KM / dm) / _DEG, umbra
