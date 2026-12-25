import pytest
from digit_sum import digit_sum


def test_ref_1():
    assert digit_sum(123) == 6


def test_ref_2():
    assert digit_sum(0) == 0


def test_ref_3():
    assert digit_sum(9) == 9


def test_ref_4():
    assert digit_sum(1005) == 6

