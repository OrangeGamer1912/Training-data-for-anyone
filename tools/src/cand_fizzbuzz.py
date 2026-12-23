#fizzbuzz.py
#filename.py
def fizzbuzz(n: int) -> list[str]:
    out = []
    for i in range(1, n + 1):
        s = ""
        if i % 3 == 0:
            s += "Fizz"
        if i % 5 == 0:
            s += "Buzz"
        out.append(s if s else str(i))
    return out

if __name__ == "__main__":
    import sys
    print(fizzbuzz(int(sys.argv[1])))