import pytest
from running_total import running_total


def test_ref_1():
    assert running_total([1, 2, 3, 4]) == [1, 3, 6, 10]


def test_ref_2():
    assert running_total([]) == []


def test_ref_3():
    assert running_total([5]) == [5]


def test_ref_4():
    assert running_total([2, -2, 2]) == [2, 0, 2]

