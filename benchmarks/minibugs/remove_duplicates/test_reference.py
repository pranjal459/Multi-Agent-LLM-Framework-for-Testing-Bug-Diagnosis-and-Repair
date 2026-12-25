import pytest
from remove_duplicates import remove_duplicates


def test_ref_1():
    assert remove_duplicates([1, 2, 2, 3, 1]) == [1, 2, 3]


def test_ref_2():
    assert remove_duplicates([3, 1, 3, 2]) == [3, 1, 2]


def test_ref_3():
    assert remove_duplicates([]) == []


def test_ref_4():
    assert remove_duplicates(['b', 'a', 'b']) == ['b', 'a']

