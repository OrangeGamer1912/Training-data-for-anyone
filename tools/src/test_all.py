#test_all.py
import sys

EXPECTED_FIZZBUZZ = ['1','2','Fizz','4','Buzz','Fizz','7','8','Fizz','Buzz','11','Fizz','13','14','FizzBuzz']

def test_fizzbuzz():
    from cand_fizzbuzz import fizzbuzz
    got = fizzbuzz(15)
    assert got == EXPECTED_FIZZBUZZ, f"first 15 mismatch: {got}"
    got30 = fizzbuzz(30)
    assert got30[:15] == EXPECTED_FIZZBUZZ
    assert got30[29] == "FizzBuzz"
    assert fizzbuzz(0) == []
    print("fizzbuzz ok")

def test_fib():
    from cand_fib import fib
    assert [fib(i) for i in range(10)] == [0,1,1,2,3,5,8,13,21,34]
    assert fib(100) == 354224848179261915075
    try:
        fib(-1)
        raise AssertionError("negative n should raise")
    except ValueError:
        pass
    print("fib ok")

def test_anagrams():
    from cand_anagrams import group_anagrams
    g = group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
    assert g["aet"] == ["eat", "tea", "ate"]
    assert g["ant"] == ["tan", "nat"]
    assert g["abt"] == ["bat"]
    print("anagrams ok")

def test_csv():
    from cand_csv import summarize
    rows = [
        {"category": "food", "amount": "12.50"},
        {"category": "transport", "amount": "3.00"},
        {"category": "food", "amount": "7.50"},
    ]
    s = summarize(rows)
    assert s == {"food": 20.0, "transport": 3.0}
    assert summarize([]) == {}
    print("csv ok")

def test_sieve():
    from cand_sieve import primes_up_to
    assert primes_up_to(50) == [2,3,5,7,11,13,17,19,23,29,31,37,41,43,47]
    assert primes_up_to(0) == []
    assert primes_up_to(1) == []
    assert primes_up_to(2) == [2]
    print("sieve ok")

TESTS = [test_fizzbuzz, test_fib, test_anagrams, test_csv, test_sieve]

if __name__ == "__main__":
    fails = 0
    for t in TESTS:
        try:
            t()
        except AssertionError as e:
            fails += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"{len(TESTS) - fails}/{len(TESTS)} passed")
    sys.exit(1 if fails else 0)