import pytest
from flatten import flatten


def test_ref_1():
    assert flatten([1, [2, 3], [[4]], 5]) == [1, 2, 3, 4, 5]


def test_ref_2():
    assert flatten([]) == []


def test_ref_3():
    assert flatten([[]]) == []


def test_ref_4():
    assert flatten([1, 2]) == [1, 2]


def test_ref_5():
    assert flatten([[1, [2, [3]]]]) == [1, 2, 3]

