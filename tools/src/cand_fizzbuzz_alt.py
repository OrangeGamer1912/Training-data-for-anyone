#fizzbuzz_alt.py
def fizzbuzz(n: int) -> list[str]:
    table = {i: str(i) for i in range(1, n + 1)}
    for i in range(3, n + 1, 3):
        table[i] = table[i].replace(str(i), "Fizz", 1) if str(i) in table[i] else table[i]
    return list(table.values())

if __name__ == "__main__":
    print(fizzbuzz(15))