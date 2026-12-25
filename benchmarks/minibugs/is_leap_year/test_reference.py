import pytest
from is_leap_year import is_leap_year


def test_ref_1():
    assert is_leap_year(2024) == True


def test_ref_2():
    assert is_leap_year(2023) == False


def test_ref_3():
    assert is_leap_year(2000) == True


def test_ref_4():
    assert is_leap_year(1900) == False


def test_ref_5():
    assert is_leap_year(2100) == False


def test_ref_6():
    assert is_leap_year(1996) == True

