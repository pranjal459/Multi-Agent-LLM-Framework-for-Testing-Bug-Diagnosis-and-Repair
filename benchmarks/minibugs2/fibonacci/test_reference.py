import pytest
from fibonacci import fibonacci


def test_ref_1():
    assert fibonacci(5) == 5


def test_ref_2():
    assert fibonacci(10) == 55


def test_ref_3():
    assert fibonacci(0) == 0


def test_ref_4():
    assert fibonacci(1) == 1


def test_ref_5():
    assert fibonacci(2) == 1


def test_ref_6():
    assert fibonacci(20) == 6765

