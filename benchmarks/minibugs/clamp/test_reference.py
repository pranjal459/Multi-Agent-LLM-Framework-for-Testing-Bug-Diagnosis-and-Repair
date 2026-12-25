import pytest
from clamp import clamp


def test_ref_1():
    assert clamp(5, 0, 10) == 5


def test_ref_2():
    assert clamp(-3, 0, 10) == 0


def test_ref_3():
    assert clamp(15, 0, 10) == 10


def test_ref_4():
    assert clamp(0, 0, 10) == 0

