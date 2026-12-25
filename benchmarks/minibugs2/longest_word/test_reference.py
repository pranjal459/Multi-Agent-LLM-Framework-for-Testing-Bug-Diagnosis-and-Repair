import pytest
from longest_word import longest_word


def test_ref_1():
    assert longest_word('I love programming') == 'programming'


def test_ref_2():
    assert longest_word('cat dog') == 'cat'


def test_ref_3():
    assert longest_word('') == ''


def test_ref_4():
    assert longest_word('a bb cc') == 'bb'


def test_ref_5():
    assert longest_word('hello') == 'hello'

