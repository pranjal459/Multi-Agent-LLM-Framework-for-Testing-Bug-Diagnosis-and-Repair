import pytest
from percent_change import percent_change


def test_ref_1():
    assert percent_change(100, 150) == pytest.approx(50.0)


def test_ref_2():
    assert percent_change(0, 5) is None


def test_ref_3():
    assert percent_change(200, 100) == pytest.approx(-50.0)


def test_ref_4():
    assert percent_change(50, 50) == pytest.approx(0.0)

