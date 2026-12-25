import pytest
from is_anagram import is_anagram


def test_ref_1():
    assert is_anagram('listen', 'silent') == True


def test_ref_2():
    assert is_anagram('Listen', 'Silent') == True


def test_ref_3():
    assert is_anagram('dormitory', 'dirty room') == True


def test_ref_4():
    assert is_anagram('abc', 'abd') == False


def test_ref_5():
    assert is_anagram('a', 'b') == False

