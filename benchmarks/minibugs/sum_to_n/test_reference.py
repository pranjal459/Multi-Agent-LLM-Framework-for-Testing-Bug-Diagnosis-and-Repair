import pytest
from sum_to_n import sum_to_n


def test_ref_1():
    assert sum_to_n(4) == 10


def test_ref_2():
    assert sum_to_n(1) == 1


def test_ref_3():
    assert sum_to_n(0) == 0


def test_ref_4():
    assert sum_to_n(10) == 55

