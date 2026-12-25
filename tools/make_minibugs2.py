"""MiniBugs-2: 10 NEW bugs, written after the first experiment, as a fair test of the system.

None of these programs was used to design or tune any agent. Generated and validated exactly like MiniBugs
(correct version passes the held-out tests, buggy version fails them).   Usage: python tools/make_minibugs2.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_minibugs import ROOT, build  # noqa: E402

BUGS2 = [
    ("wrong-logic", "product_of_list", '''def product_of_list(nums):
    """Return the product of all numbers in the list (1 for an empty list).

    >>> product_of_list([2, 3, 4])
    24
    >>> product_of_list([5])
    5
    """
    result = 1
    for n in nums:
        result *= n
    return result
''', ("    for n in nums:\n", "    for n in nums[1:]:\n"),
     [("product_of_list([2, 3, 4])", "24"), ("product_of_list([5])", "5"), ("product_of_list([])", "1"),
      ("product_of_list([-2, 3])", "-6"), ("product_of_list([0, 9])", "0")]),

    ("boundary", "is_sorted", '''def is_sorted(nums):
    """Return True if the list is in non-decreasing order (equal neighbours are allowed).

    >>> is_sorted([1, 2, 3])
    True
    >>> is_sorted([3, 1, 2])
    False
    """
    for i in range(len(nums) - 1):
        if nums[i] > nums[i + 1]:
            return False
    return True
''', ("nums[i] > nums[i + 1]", "nums[i] >= nums[i + 1]"),
     [("is_sorted([1, 2, 3])", "True"), ("is_sorted([3, 1, 2])", "False"), ("is_sorted([1, 2, 2, 3])", "True"),
      ("is_sorted([])", "True"), ("is_sorted([5])", "True"), ("is_sorted([2, 2])", "True"), ("is_sorted([3, 2])", "False")]),

    ("edge-case", "rotate_left", '''def rotate_left(items, k):
    """Rotate the list left by k positions (k may be larger than the list); returns a new list.

    >>> rotate_left([1, 2, 3, 4, 5], 2)
    [3, 4, 5, 1, 2]
    """
    if not items:
        return []
    k %= len(items)
    return items[k:] + items[:k]
''', ("    k %= len(items)\n", ""),
     [("rotate_left([1, 2, 3, 4, 5], 2)", "[3, 4, 5, 1, 2]"), ("rotate_left([1, 2, 3, 4, 5], 7)", "[3, 4, 5, 1, 2]"),
      ("rotate_left([1, 2, 3], 0)", "[1, 2, 3]"), ("rotate_left([], 3)", "[]"), ("rotate_left([1, 2, 3], 3)", "[1, 2, 3]")]),

    ("wrong-variable", "percent_change", '''def percent_change(old, new):
    """Return the percentage change from old to new, or None when old is 0.

    >>> percent_change(100, 150)
    50.0
    >>> print(percent_change(0, 5))
    None
    """
    if old == 0:
        return None
    return (new - old) / old * 100
''', ("(new - old) / old * 100", "(new - old) / new * 100"),
     [("percent_change(100, 150)", "50.0"), ("percent_change(0, 5)", "None"), ("percent_change(200, 100)", "-50.0"),
      ("percent_change(50, 50)", "0.0")]),

    ("missing-case", "merge_sorted", '''def merge_sorted(a, b):
    """Merge two sorted lists into one sorted list.

    >>> merge_sorted([1, 3, 5], [2, 4, 6])
    [1, 2, 3, 4, 5, 6]
    """
    result = []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            result.append(a[i])
            i += 1
        else:
            result.append(b[j])
            j += 1
    result.extend(a[i:])
    result.extend(b[j:])
    return result
''', ("    result.extend(a[i:])\n    result.extend(b[j:])\n", ""),
     [("merge_sorted([1, 3, 5], [2, 4, 6])", "[1, 2, 3, 4, 5, 6]"), ("merge_sorted([], [1, 2])", "[1, 2]"),
      ("merge_sorted([1, 2], [])", "[1, 2]"), ("merge_sorted([1, 5], [2, 3, 4])", "[1, 2, 3, 4, 5]"),
      ("merge_sorted([2, 2], [2])", "[2, 2, 2]")]),

    ("missing-guard", "to_binary", '''def to_binary(n):
    """Return the binary representation of a non-negative integer as a string (no prefix).

    >>> to_binary(5)
    '101'
    >>> to_binary(8)
    '1000'
    """
    if n == 0:
        return "0"
    digits = []
    while n > 0:
        digits.append(str(n % 2))
        n //= 2
    return "".join(reversed(digits))
''', ('    if n == 0:\n        return "0"\n', ""),
     [("to_binary(5)", "'101'"), ("to_binary(8)", "'1000'"), ("to_binary(0)", "'0'"), ("to_binary(1)", "'1'"),
      ("to_binary(255)", "'11111111'")]),

    ("boundary", "longest_word", '''def longest_word(sentence):
    """Return the longest word in the sentence (the first one if several are equally long),
    or an empty string if there are no words.

    >>> longest_word("I love programming")
    'programming'
    """
    best = ""
    for w in sentence.split():
        if len(w) > len(best):
            best = w
    return best
''', ("len(w) > len(best)", "len(w) >= len(best)"),
     [("longest_word('I love programming')", "'programming'"), ("longest_word('cat dog')", "'cat'"),
      ("longest_word('')", "''"), ("longest_word('a bb cc')", "'bb'"), ("longest_word('hello')", "'hello'")]),

    ("off-by-one", "chunk_list", '''def chunk_list(items, size):
    """Split a list into consecutive chunks of at most `size` items.

    >>> chunk_list([1, 2, 3, 4], 2)
    [[1, 2], [3, 4]]
    """
    return [items[i:i + size] for i in range(0, len(items), size)]
''', ("range(0, len(items), size)", "range(0, len(items) - 1, size)"),
     [("chunk_list([1, 2, 3, 4], 2)", "[[1, 2], [3, 4]]"), ("chunk_list([1, 2, 3, 4, 5], 2)", "[[1, 2], [3, 4], [5]]"),
      ("chunk_list([], 3)", "[]"), ("chunk_list([1], 3)", "[[1]]"), ("chunk_list([1, 2, 3], 5)", "[[1, 2, 3]]")]),

    ("string-handling", "is_anagram", '''def is_anagram(a, b):
    """Return True if a and b contain the same letters, ignoring case and spaces.

    >>> is_anagram("listen", "silent")
    True
    >>> is_anagram("abc", "abd")
    False
    """
    return sorted(a.replace(" ", "").lower()) == sorted(b.replace(" ", "").lower())
''', ('sorted(b.replace(" ", "").lower())', 'sorted(b.replace(" ", ""))'),
     [("is_anagram('listen', 'silent')", "True"), ("is_anagram('Listen', 'Silent')", "True"),
      ("is_anagram('dormitory', 'dirty room')", "True"), ("is_anagram('abc', 'abd')", "False"),
      ("is_anagram('a', 'b')", "False")]),

    ("off-by-one", "fibonacci", '''def fibonacci(n):
    """Return the n-th Fibonacci number, with fibonacci(0) = 0 and fibonacci(1) = 1.

    >>> fibonacci(5)
    5
    >>> fibonacci(10)
    55
    """
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
''', ("for _ in range(n):", "for _ in range(n - 1):"),
     [("fibonacci(5)", "5"), ("fibonacci(10)", "55"), ("fibonacci(0)", "0"), ("fibonacci(1)", "1"),
      ("fibonacci(2)", "1"), ("fibonacci(20)", "6765")]),
]

if __name__ == "__main__":
    sys.exit(build(BUGS2, ROOT / "benchmarks" / "minibugs2"))
