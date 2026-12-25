"""Generate and VALIDATE the MiniBugs benchmark (28 small Python programs, one injected bug each).

For every program the script checks that
  * the correct version passes the held-out reference tests, and
  * the buggy version fails at least one of them,
and records whether the docstring examples alone already expose the bug (the agents see those
examples as the specification; the reference tests are held out and never shown to any agent).

Usage:  python tools/make_minibugs.py
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mas_debugger.agents import CodeAnalysisAgent, TestGenerationAgent  # noqa: E402
from mas_debugger.sandbox import run_tests  # noqa: E402

OUT = ROOT / "benchmarks" / "minibugs"

# kind, name, correct source, (old, new) bug injection, reference tests [(call, expected)]
BUGS = [
    ("missing-guard", "average", '''def average(nums):
    """Return the mean of a list of numbers; an empty list has mean 0.

    >>> average([2, 4, 6])
    4.0
    >>> average([10])
    10.0
    """
    if not nums:
        return 0
    return sum(nums) / len(nums)
''', ("    if not nums:\n        return 0\n", ""),
     [("average([2, 4, 6])", "4.0"), ("average([])", "0"), ("average([-2, 2])", "0.0"), ("average([5])", "5.0")]),

    ("off-by-one", "sum_to_n", '''def sum_to_n(n):
    """Return 1 + 2 + ... + n (0 when n is 0).

    >>> sum_to_n(4)
    10
    >>> sum_to_n(1)
    1
    """
    total = 0
    for i in range(1, n + 1):
        total += i
    return total
''', ("range(1, n + 1)", "range(1, n)"),
     [("sum_to_n(4)", "10"), ("sum_to_n(1)", "1"), ("sum_to_n(0)", "0"), ("sum_to_n(10)", "55")]),

    ("boundary", "is_adult", '''def is_adult(age):
    """Return True if the person is 18 or older.

    >>> is_adult(30)
    True
    >>> is_adult(10)
    False
    """
    return age >= 18
''', (">= 18", "> 18"),
     [("is_adult(18)", "True"), ("is_adult(30)", "True"), ("is_adult(17)", "False"), ("is_adult(0)", "False")]),

    ("off-by-one", "last_element", '''def last_element(items):
    """Return the last element of a list, or None if the list is empty.

    >>> last_element([1, 2, 3])
    3
    >>> print(last_element([]))
    None
    """
    if not items:
        return None
    return items[len(items) - 1]
''', ("return items[len(items) - 1]", "return items[len(items)]"),
     [("last_element([1, 2, 3])", "3"), ("last_element([])", "None"), ("last_element([7])", "7"),
      ("last_element(['a', 'b'])", "'b'")]),

    ("wrong-operator", "celsius_to_f", '''def celsius_to_f(c):
    """Convert degrees Celsius to Fahrenheit.

    >>> celsius_to_f(0)
    32.0
    >>> celsius_to_f(100)
    212.0
    """
    return c * 9 / 5 + 32
''', ("+ 32", "- 32"),
     [("celsius_to_f(0)", "32.0"), ("celsius_to_f(100)", "212.0"), ("celsius_to_f(-40)", "-40.0"),
      ("celsius_to_f(37)", "98.6")]),

    ("off-by-one", "factorial", '''def factorial(n):
    """Return n! (factorial of a non-negative integer); 0! is 1.

    >>> factorial(5)
    120
    >>> factorial(1)
    1
    """
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result
''', ("range(2, n + 1)", "range(2, n)"),
     [("factorial(5)", "120"), ("factorial(0)", "1"), ("factorial(1)", "1"), ("factorial(3)", "6"),
      ("factorial(10)", "3628800")]),

    ("string-handling", "is_palindrome", '''def is_palindrome(text):
    """Return True if text reads the same backwards, ignoring case, spaces and punctuation.

    >>> is_palindrome("racecar")
    True
    >>> is_palindrome("hello")
    False
    """
    cleaned = [ch.lower() for ch in text if ch.isalnum()]
    return cleaned == cleaned[::-1]
''', ("ch.lower() for ch", "ch for ch"),
     [("is_palindrome('racecar')", "True"), ("is_palindrome('hello')", "False"), ("is_palindrome('Racecar')", "True"),
      ("is_palindrome('A man, a plan, a canal: Panama')", "True"), ("is_palindrome('')", "True")]),

    ("wrong-order", "fizzbuzz", '''def fizzbuzz(n):
    """Return the list for 1..n: 'FizzBuzz' for multiples of 15, 'Fizz' for multiples of 3,
    'Buzz' for multiples of 5, otherwise the number itself.

    >>> fizzbuzz(5)
    [1, 2, 'Fizz', 4, 'Buzz']
    """
    out = []
    for i in range(1, n + 1):
        if i % 15 == 0:
            out.append("FizzBuzz")
        elif i % 3 == 0:
            out.append("Fizz")
        elif i % 5 == 0:
            out.append("Buzz")
        else:
            out.append(i)
    return out
''', ('if i % 15 == 0:\n            out.append("FizzBuzz")\n        elif i % 3 == 0:\n            out.append("Fizz")',
      'if i % 3 == 0:\n            out.append("Fizz")\n        elif i % 15 == 0:\n            out.append("FizzBuzz")'),
     [("fizzbuzz(5)", "[1, 2, 'Fizz', 4, 'Buzz']"), ("fizzbuzz(15)[-1]", "'FizzBuzz'"), ("fizzbuzz(0)", "[]"),
      ("fizzbuzz(3)", "[1, 2, 'Fizz']")]),

    ("wrong-init", "max_of_list", '''def max_of_list(nums):
    """Return the largest number in a non-empty list.

    >>> max_of_list([3, 9, 2])
    9
    >>> max_of_list([1])
    1
    """
    best = nums[0]
    for n in nums:
        if n > best:
            best = n
    return best
''', ("best = nums[0]", "best = 0"),
     [("max_of_list([3, 9, 2])", "9"), ("max_of_list([1])", "1"), ("max_of_list([-5, -2, -9])", "-2"),
      ("max_of_list([-1])", "-1")]),

    ("string-handling", "count_vowels", '''def count_vowels(text):
    """Count the vowels (a, e, i, o, u) in text, ignoring case.

    >>> count_vowels("hello")
    2
    >>> count_vowels("rhythm")
    0
    """
    return sum(1 for ch in text if ch.lower() in "aeiou")
''', ("ch.lower() in", "ch in"),
     [("count_vowels('hello')", "2"), ("count_vowels('rhythm')", "0"), ("count_vowels('AEIOU')", "5"),
      ("count_vowels('')", "0"), ("count_vowels('Python Is Fun')", "3")]),

    ("boundary", "binary_search", '''def binary_search(items, target):
    """Return the index of target in the sorted list items, or -1 if it is absent.

    >>> binary_search([1, 3, 5, 7, 9], 7)
    3
    >>> binary_search([1, 3, 5, 7, 9], 4)
    -1
    """
    lo, hi = 0, len(items) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''', ("while lo <= hi:", "while lo < hi:"),
     [("binary_search([1, 3, 5, 7, 9], 7)", "3"), ("binary_search([1, 3, 5, 7, 9], 4)", "-1"),
      ("binary_search([5], 5)", "0"), ("binary_search([], 1)", "-1"), ("binary_search([1, 3], 3)", "1")]),

    ("infinite-recursion", "gcd", '''def gcd(a, b):
    """Return the greatest common divisor of two non-negative integers.

    >>> gcd(35, 21)
    7
    >>> gcd(17, 0)
    17
    """
    if b == 0:
        return a
    return gcd(b, a % b)
''', ("gcd(b, a % b)", "gcd(a % b, b)"),
     [("gcd(35, 21)", "7"), ("gcd(17, 0)", "17"), ("gcd(13, 13)", "13"), ("gcd(37, 600)", "1"), ("gcd(0, 5)", "5")]),

    ("string-handling", "reverse_words", '''def reverse_words(sentence):
    """Return the sentence with its words in reverse order, separated by single spaces.

    >>> reverse_words("hello big world")
    'world big hello'
    """
    return " ".join(reversed(sentence.split()))
''', ("sentence.split()", 'sentence.split(" ")'),
     [("reverse_words('hello big world')", "'world big hello'"), ("reverse_words('a  b')", "'b a'"),
      ("reverse_words('  x y ')", "'y x'"), ("reverse_words('')", "''")]),

    ("wrong-logic", "flatten", '''def flatten(nested):
    """Flatten arbitrarily nested lists into one flat list.

    >>> flatten([1, [2, 3], [[4]], 5])
    [1, 2, 3, 4, 5]
    """
    result = []
    for item in nested:
        if isinstance(item, list):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result
''', ("result.extend(flatten(item))", "result.append(flatten(item))"),
     [("flatten([1, [2, 3], [[4]], 5])", "[1, 2, 3, 4, 5]"), ("flatten([])", "[]"), ("flatten([[]])", "[]"),
      ("flatten([1, 2])", "[1, 2]"), ("flatten([[1, [2, [3]]]])", "[1, 2, 3]")]),

    ("edge-case", "second_largest", '''def second_largest(nums):
    """Return the second largest DISTINCT value in nums, or None if there is none.

    >>> second_largest([3, 1, 2])
    2
    >>> print(second_largest([4]))
    None
    """
    distinct = sorted(set(nums))
    if len(distinct) < 2:
        return None
    return distinct[-2]
''', ("sorted(set(nums))", "sorted(nums)"),
     [("second_largest([3, 1, 2])", "2"), ("second_largest([4])", "None"), ("second_largest([5, 5, 3])", "3"),
      ("second_largest([7, 7])", "None")]),

    ("wrong-variable", "clamp", '''def clamp(x, low, high):
    """Limit x to the range [low, high].

    >>> clamp(5, 0, 10)
    5
    >>> clamp(-3, 0, 10)
    0
    """
    return min(max(x, low), high)
''', ("min(max(x, low), high)", "max(min(x, low), high)"),
     [("clamp(5, 0, 10)", "5"), ("clamp(-3, 0, 10)", "0"), ("clamp(15, 0, 10)", "10"), ("clamp(0, 0, 10)", "0")]),

    ("off-by-one", "is_prime", '''def is_prime(n):
    """Return True if n is a prime number.

    >>> is_prime(7)
    True
    >>> is_prime(10)
    False
    """
    if n < 2:
        return False
    for d in range(2, int(n ** 0.5) + 1):
        if n % d == 0:
            return False
    return True
''', ("int(n ** 0.5) + 1", "int(n ** 0.5)"),
     [("is_prime(7)", "True"), ("is_prime(10)", "False"), ("is_prime(9)", "False"), ("is_prime(4)", "False"),
      ("is_prime(2)", "True"), ("is_prime(1)", "False"), ("is_prime(25)", "False"), ("is_prime(29)", "True")]),

    ("wrong-operator", "collatz_steps", '''def collatz_steps(n):
    """Return how many steps the Collatz process needs to reach 1 from n.
    Even numbers are halved, odd numbers become 3n + 1.

    >>> collatz_steps(6)
    8
    >>> collatz_steps(1)
    0
    """
    steps = 0
    while n != 1:
        if n % 2 == 0:
            n //= 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps
''', ("n = 3 * n + 1", "n = 3 * n - 1"),
     [("collatz_steps(6)", "8"), ("collatz_steps(1)", "0"), ("collatz_steps(7)", "16"), ("collatz_steps(3)", "7")]),

    ("wrong-operator", "running_total", '''def running_total(nums):
    """Return the list of cumulative sums.

    >>> running_total([1, 2, 3, 4])
    [1, 3, 6, 10]
    """
    out = []
    total = 0
    for n in nums:
        total += n
        out.append(total)
    return out
''', ("total += n", "total = n"),
     [("running_total([1, 2, 3, 4])", "[1, 3, 6, 10]"), ("running_total([])", "[]"), ("running_total([5])", "[5]"),
      ("running_total([2, -2, 2])", "[2, 0, 2]")]),

    ("wrong-logic", "remove_duplicates", '''def remove_duplicates(items):
    """Remove duplicates but keep the first occurrence and the original order.

    >>> remove_duplicates([1, 2, 2, 3, 1])
    [1, 2, 3]
    """
    seen = set()
    out = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
''', ("    seen = set()\n    out = []\n    for x in items:\n        if x not in seen:\n            seen.add(x)\n            out.append(x)\n    return out\n",
      "    return list(set(items))\n"),
     [("remove_duplicates([1, 2, 2, 3, 1])", "[1, 2, 3]"), ("remove_duplicates([3, 1, 3, 2])", "[3, 1, 2]"),
      ("remove_duplicates([])", "[]"), ("remove_duplicates(['b', 'a', 'b'])", "['b', 'a']")]),

    ("string-handling", "capitalize_words", '''def capitalize_words(text):
    """Capitalise the first letter of every word and lower-case the rest.

    >>> capitalize_words("hello wORLD")
    'Hello World'
    """
    return " ".join(w.capitalize() for w in text.split(" "))
''', ("w.capitalize()", "w[:1].upper() + w[1:]"),
     [("capitalize_words('hello wORLD')", "'Hello World'"), ("capitalize_words('')", "''"),
      ("capitalize_words('ab')", "'Ab'"), ("capitalize_words('mIxEd cAsE')", "'Mixed Case'")]),

    ("wrong-variable", "transpose", '''def transpose(matrix):
    """Return the transpose of a rectangular matrix (list of rows).

    >>> transpose([[1, 2], [3, 4]])
    [[1, 3], [2, 4]]
    """
    rows, cols = len(matrix), len(matrix[0])
    return [[matrix[r][c] for r in range(rows)] for c in range(cols)]
''', ("for c in range(cols)", "for c in range(rows)"),
     [("transpose([[1, 2], [3, 4]])", "[[1, 3], [2, 4]]"), ("transpose([[1, 2, 3], [4, 5, 6]])", "[[1, 4], [2, 5], [3, 6]]"),
      ("transpose([[1], [2], [3]])", "[[1, 2, 3]]")]),

    ("wrong-logic", "invert_dict", '''def invert_dict(d):
    """Map each value to the list of keys that have it.

    >>> invert_dict({"a": 1, "b": 2})
    {1: ['a'], 2: ['b']}
    """
    inv = {}
    for k, v in d.items():
        inv.setdefault(v, []).append(k)
    return inv
''', ("inv.setdefault(v, []).append(k)", "inv[v] = [k]"),
     [("invert_dict({'a': 1, 'b': 2})", "{1: ['a'], 2: ['b']}"), ("invert_dict({'a': 1, 'b': 1})", "{1: ['a', 'b']}"),
      ("invert_dict({})", "{}")]),

    ("missing-case", "median", '''def median(nums):
    """Return the median of a non-empty list of numbers.

    >>> median([3, 1, 2])
    2
    >>> median([5])
    5
    """
    s = sorted(nums)
    mid = len(s) // 2
    if len(s) % 2 == 1:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2
''', ("return (s[mid - 1] + s[mid]) / 2", "return s[mid]"),
     [("median([3, 1, 2])", "2"), ("median([5])", "5"), ("median([1, 2, 3, 4])", "2.5"), ("median([4, 2])", "3.0")]),

    ("wrong-logic", "is_leap_year", '''def is_leap_year(year):
    """Return True for leap years: divisible by 4, except centuries, unless divisible by 400.

    >>> is_leap_year(2024)
    True
    >>> is_leap_year(2023)
    False
    """
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
''', ("(year % 100 != 0 or year % 400 == 0)", "year % 100 != 0"),
     [("is_leap_year(2024)", "True"), ("is_leap_year(2023)", "False"), ("is_leap_year(2000)", "True"),
      ("is_leap_year(1900)", "False"), ("is_leap_year(2100)", "False"), ("is_leap_year(1996)", "True")]),

    ("boundary", "withdraw", '''def withdraw(balance, amount):
    """Return the new balance after withdrawing amount. Raises ValueError if amount
    is more than the balance (withdrawing exactly the balance is allowed).

    >>> withdraw(100, 30)
    70
    """
    if amount > balance:
        raise ValueError("insufficient funds")
    return balance - amount
''', ("amount > balance", "amount >= balance"),
     [("withdraw(100, 30)", "70"), ("withdraw(100, 100)", "0"), ("withdraw(100, 0)", "100"),
      ("withdraw(50, 60)", "RAISES:ValueError")]),

    ("infinite-loop", "digit_sum", '''def digit_sum(n):
    """Return the sum of the decimal digits of a non-negative integer.

    >>> digit_sum(123)
    6
    >>> digit_sum(0)
    0
    """
    total = 0
    while n > 0:
        total += n % 10
        n //= 10
    return total
''', ("        n //= 10\n", ""),
     [("digit_sum(123)", "6"), ("digit_sum(0)", "0"), ("digit_sum(9)", "9"), ("digit_sum(1005)", "6")]),

    ("string-handling", "count_words", '''def count_words(text):
    """Count the words in text; words are separated by any amount of whitespace.

    >>> count_words("the quick brown fox")
    4
    """
    return len(text.split())
''', ("text.split()", 'text.split(" ")'),
     [("count_words('the quick brown fox')", "4"), ("count_words('')", "0"), ("count_words('a  b')", "2"),
      ("count_words('  hi ')", "1"), ("count_words('x\\ty')", "2")]),
]


def reference_tests(name: str, fn: str, ref) -> str:
    lines = ["import pytest", f"from {name} import {fn}", "", ""]
    for i, (call, exp) in enumerate(ref, 1):
        lines.append(f"def test_ref_{i}():")
        if exp.startswith("RAISES:"):
            lines += [f"    with pytest.raises({exp[7:]}):", f"        {call}"]
        elif exp == "None":
            lines.append(f"    assert {call} is None")
        elif isinstance(ast.literal_eval(exp), float):
            lines.append(f"    assert {call} == pytest.approx({exp})")
        else:
            lines.append(f"    assert {call} == {exp}")
        lines += ["", ""]
    return "\n".join(lines)


def build(bugs=None, out=None) -> int:
    bugs = bugs or BUGS
    out = out or OUT
    out.mkdir(parents=True, exist_ok=True)
    manifest, problems = [], []
    for kind, name, correct, (old, new), ref in bugs:
        if correct.count(old) != 1:
            problems.append(f"{name}: bug pattern must occur exactly once")
            continue
        buggy = correct.replace(old, new)
        tests = reference_tests(name, name, ref)

        good = run_tests(name, correct, tests, test_timeout=3)
        bad = run_tests(name, buggy, tests, test_timeout=3)
        if not good.ok:
            problems.append(f"{name}: CORRECT version fails reference tests: {[c.message for c in good.failed]} {good.error}")
        if not bad.failed:
            problems.append(f"{name}: buggy version passes all reference tests (bug not exposed)")

        # does the docstring spec alone expose the bug?  (what the agents can see without inventing tests)
        spec = TestGenerationAgent(edge=False).run(CodeAnalysisAgent().run(buggy, name))
        spec_on_good = run_tests(name, correct, spec.code, test_timeout=3)
        spec_on_bad = run_tests(name, buggy, spec.code, test_timeout=3)
        if not spec_on_good.ok:
            problems.append(f"{name}: docstring examples are wrong for the correct code")
        d = out / name
        d.mkdir(exist_ok=True)
        (d / f"{name}.py").write_text(buggy)
        (d / "correct.py").write_text(correct)
        (d / "test_reference.py").write_text(tests)
        manifest.append({"name": name, "kind": kind, "tests": len(ref),
                         "failing_ref_tests": len(bad.failed),
                         "spec_exposes_bug": bool(spec_on_bad.failed),
                         "bug": f"{old.strip()!r} -> {new.strip()!r}"})
        print(f"{name:20s} {kind:18s} ref-fail {len(bad.failed)}/{len(ref)}  spec_exposes_bug={bool(spec_on_bad.failed)}")

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    hidden = sum(1 for m in manifest if not m["spec_exposes_bug"])
    print(f"\n{len(manifest)} bugs; {hidden} are NOT exposed by the docstring examples alone "
          f"(an agent must write its own tests to even notice them)")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


def main() -> int:
    return build()


if __name__ == "__main__":
    sys.exit(main())
