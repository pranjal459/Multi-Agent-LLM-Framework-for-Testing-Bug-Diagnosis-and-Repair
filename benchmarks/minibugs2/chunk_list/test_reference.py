import pytest
from chunk_list import chunk_list


def test_ref_1():
    assert chunk_list([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]


def test_ref_2():
    assert chunk_list([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]


def test_ref_3():
    assert chunk_list([], 3) == []


def test_ref_4():
    assert chunk_list([1], 3) == [[1]]


def test_ref_5():
    assert chunk_list([1, 2, 3], 5) == [[1, 2, 3]]

