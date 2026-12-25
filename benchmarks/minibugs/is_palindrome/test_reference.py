import pytest
from is_palindrome import is_palindrome


def test_ref_1():
    assert is_palindrome('racecar') == True


def test_ref_2():
    assert is_palindrome('hello') == False


def test_ref_3():
    assert is_palindrome('Racecar') == True


def test_ref_4():
    assert is_palindrome('A man, a plan, a canal: Panama') == True


def test_ref_5():
    assert is_palindrome('') == True

