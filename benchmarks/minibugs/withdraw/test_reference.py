import pytest
from withdraw import withdraw


def test_ref_1():
    assert withdraw(100, 30) == 70


def test_ref_2():
    assert withdraw(100, 100) == 0


def test_ref_3():
    assert withdraw(100, 0) == 100


def test_ref_4():
    with pytest.raises(ValueError):
        withdraw(50, 60)

