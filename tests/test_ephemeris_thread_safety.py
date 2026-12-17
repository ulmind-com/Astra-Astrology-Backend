"""Parallel requests with different ayanamsas must not change each other's results."""

import threading
import time

import pytest

from app.services.astrology import calculator, ephem_engine, gochar, kp_calculator, kundli_service
from app.services.astrology.ephemeris import current_sid_mode, swe

JD = 2446080.5  # 1985-01-15


def sun(mode: int) -> float:
    swe.set_sid_mode(mode)
    return swe.calc_ut(JD, swe.SUN, swe.FLG_SIDEREAL)[0][0]


def test_every_module_uses_the_thread_safe_wrapper():
    for module in (calculator, gochar, kp_calculator, kundli_service):
        assert module.swe is swe


def test_mode_is_per_thread():
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    seen = []
    t = threading.Thread(target=lambda: seen.append(current_sid_mode()[0]))
    t.start()
    t.join()
    assert seen == [swe.SIDM_LAHIRI]  # a new thread starts on Lahiri
    assert current_sid_mode()[0] == swe.SIDM_KRISHNAMURTI
    swe.set_sid_mode(swe.SIDM_LAHIRI)


def test_parallel_threads_keep_their_own_ayanamsa():
    expected = {}
    for mode in (swe.SIDM_LAHIRI, swe.SIDM_KRISHNAMURTI, swe.SIDM_RAMAN):
        expected[mode] = ephem_engine.calc_ut(JD, swe.SUN, swe.FLG_SIDEREAL, sid_mode=mode)[0][0]
    assert len(set(expected.values())) == 3  # the modes really differ

    wrong = []
    stop = time.time() + 1.5

    def loop(mode: int) -> None:
        while time.time() < stop:
            value = sun(mode)
            if value != expected[mode]:
                wrong.append((mode, value))

    threads = [threading.Thread(target=loop, args=(m,)) for m in expected]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert wrong == []


def test_passthrough_of_constants_errors_and_pure_helpers():
    assert swe.SIDM_LAHIRI == ephem_engine.SIDM_LAHIRI == 1  # same numbers as pyswisseph
    assert swe.Error is ephem_engine.Error
    assert swe.julday(2000, 1, 1, 12.0) == 2451545.0
    assert swe.revjul(2451545.25) == (2000, 1, 1, 18.0)
    with pytest.raises(swe.Error):
        swe.set_sid_mode(12345)
    with pytest.raises(AttributeError):
        _ = swe.no_such_function
