import pytest
from merge_sorted import merge_sorted


def test_ref_1():
    assert merge_sorted([1, 3, 5], [2, 4, 6]) == [1, 2, 3, 4, 5, 6]


def test_ref_2():
    assert merge_sorted([], [1, 2]) == [1, 2]


def test_ref_3():
    assert merge_sorted([1, 2], []) == [1, 2]


def test_ref_4():
    assert merge_sorted([1, 5], [2, 3, 4]) == [1, 2, 3, 4, 5]


def test_ref_5():
    assert merge_sorted([2, 2], [2]) == [2, 2, 2]

