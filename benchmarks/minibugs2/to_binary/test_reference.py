import pytest
from to_binary import to_binary


def test_ref_1():
    assert to_binary(5) == '101'


def test_ref_2():
    assert to_binary(8) == '1000'


def test_ref_3():
    assert to_binary(0) == '0'


def test_ref_4():
    assert to_binary(1) == '1'


def test_ref_5():
    assert to_binary(255) == '11111111'

