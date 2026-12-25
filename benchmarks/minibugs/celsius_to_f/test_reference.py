import pytest
from celsius_to_f import celsius_to_f


def test_ref_1():
    assert celsius_to_f(0) == pytest.approx(32.0)


def test_ref_2():
    assert celsius_to_f(100) == pytest.approx(212.0)


def test_ref_3():
    assert celsius_to_f(-40) == pytest.approx(-40.0)


def test_ref_4():
    assert celsius_to_f(37) == pytest.approx(98.6)

