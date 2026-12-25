import pytest
from last_element import last_element


def test_ref_1():
    assert last_element([1, 2, 3]) == 3


def test_ref_2():
    assert last_element([]) is None


def test_ref_3():
    assert last_element([7]) == 7


def test_ref_4():
    assert last_element(['a', 'b']) == 'b'

