import pytest
from reverse_words import reverse_words


def test_ref_1():
    assert reverse_words('hello big world') == 'world big hello'


def test_ref_2():
    assert reverse_words('a  b') == 'b a'


def test_ref_3():
    assert reverse_words('  x y ') == 'y x'


def test_ref_4():
    assert reverse_words('') == ''

