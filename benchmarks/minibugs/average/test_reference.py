import pytest
from average import average


def test_ref_1():
    assert average([2, 4, 6]) == pytest.approx(4.0)


def test_ref_2():
    assert average([]) == 0


def test_ref_3():
    assert average([-2, 2]) == pytest.approx(0.0)


def test_ref_4():
    assert average([5]) == pytest.approx(5.0)

