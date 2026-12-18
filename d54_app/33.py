def aaa (a, b):
    ho = []
    result = []

    if a > b:
        c = a - b
    if a < b:
        c = b - a

    for i in range(1, c + 1):
        if c % i == 0:
            ho.append(i)

    for n in range(len(ho)):
        if a % ho[n] == 0 and b % ho[n] == 0:
            result.append(ho[n])

    return max(result)

print(aaa(32212, 321322))

def aaa(a, b):
    while b != 0:
        a, b = b, a % b
    return a

print(aaa(321323232132, 12355132131512321))  # 2

