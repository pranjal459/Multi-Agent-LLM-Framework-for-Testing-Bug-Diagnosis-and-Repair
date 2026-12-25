import pytest
from median import median


def test_ref_1():
    assert median([3, 1, 2]) == 2


def test_ref_2():
    assert median([5]) == 5


def test_ref_3():
    assert median([1, 2, 3, 4]) == pytest.approx(2.5)


def test_ref_4():
    assert median([4, 2]) == pytest.approx(3.0)

