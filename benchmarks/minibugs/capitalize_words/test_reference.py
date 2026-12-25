import pytest
from capitalize_words import capitalize_words


def test_ref_1():
    assert capitalize_words('hello wORLD') == 'Hello World'


def test_ref_2():
    assert capitalize_words('') == ''


def test_ref_3():
    assert capitalize_words('ab') == 'Ab'


def test_ref_4():
    assert capitalize_words('mIxEd cAsE') == 'Mixed Case'

