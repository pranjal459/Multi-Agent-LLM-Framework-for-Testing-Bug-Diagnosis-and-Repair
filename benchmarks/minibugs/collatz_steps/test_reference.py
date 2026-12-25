import pytest
from collatz_steps import collatz_steps


def test_ref_1():
    assert collatz_steps(6) == 8


def test_ref_2():
    assert collatz_steps(1) == 0


def test_ref_3():
    assert collatz_steps(7) == 16


def test_ref_4():
    assert collatz_steps(3) == 7

