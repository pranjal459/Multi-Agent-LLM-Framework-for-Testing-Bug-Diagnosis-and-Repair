import pytest
from invert_dict import invert_dict


def test_ref_1():
    assert invert_dict({'a': 1, 'b': 2}) == {1: ['a'], 2: ['b']}


def test_ref_2():
    assert invert_dict({'a': 1, 'b': 1}) == {1: ['a', 'b']}


def test_ref_3():
    assert invert_dict({}) == {}

