#prime_sieve.py
def primes_up_to(n: int) -> list[int]:
    if n < 2:
        return []
    sieve = bytearray([1]) * (n + 1)
    sieve[0] = sieve[1] = 0
    for i in range(2, int(n**0.5) + 1):
        if sieve[i]:
            sieve[i * i : n + 1 : i] = bytearray(len(range(i * i, n + 1, i)))
    return [i for i, is_p in enumerate(sieve) if is_p]

if __name__ == "__main__":
    print(primes_up_to(50))