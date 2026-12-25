import pytest
from count_vowels import count_vowels


def test_ref_1():
    assert count_vowels('hello') == 2


def test_ref_2():
    assert count_vowels('rhythm') == 0


def test_ref_3():
    assert count_vowels('AEIOU') == 5


def test_ref_4():
    assert count_vowels('') == 0


def test_ref_5():
    assert count_vowels('Python Is Fun') == 3

