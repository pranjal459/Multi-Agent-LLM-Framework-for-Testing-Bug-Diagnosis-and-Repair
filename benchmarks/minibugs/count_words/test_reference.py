import pytest
from count_words import count_words


def test_ref_1():
    assert count_words('the quick brown fox') == 4


def test_ref_2():
    assert count_words('') == 0


def test_ref_3():
    assert count_words('a  b') == 2


def test_ref_4():
    assert count_words('  hi ') == 1


def test_ref_5():
    assert count_words('x\ty') == 2

