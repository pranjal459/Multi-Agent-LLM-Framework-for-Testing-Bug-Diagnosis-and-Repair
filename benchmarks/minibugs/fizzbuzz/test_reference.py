import pytest
from fizzbuzz import fizzbuzz


def test_ref_1():
    assert fizzbuzz(5) == [1, 2, 'Fizz', 4, 'Buzz']


def test_ref_2():
    assert fizzbuzz(15)[-1] == 'FizzBuzz'


def test_ref_3():
    assert fizzbuzz(0) == []


def test_ref_4():
    assert fizzbuzz(3) == [1, 2, 'Fizz']

