from secrets import randbelow

FLAG = b"DIMI{1_h4te_M3th}"
P = (1 << 521) - 1
N = 100
MAX_QUERY = 140

x = int.from_bytes(FLAG, "big")
assert x < P

v = [pow(x, i, P) for i in range(N)]

def sample():
    c = [randbelow(P) for _ in range(N)]
    y = sum((ci * vi) % P for ci, vi in zip(c, v)) % P
    return c, y


def format_equation(c, y):
    lhs = " + ".join(f"{c[i]}*x^{i}" for i in range(N - 1, -1, -1))
    return f"{lhs} = {y}"

print("=== 연립99차방정식 수학 시험 ===")
print(f"P = {P}")
print(f"최대 시도 수 = {MAX_QUERY}")
print("모든 방정식은 GF(P) 안에 있습니다.")
print("menu: 1) 방정식 얻기")

for _ in range(MAX_QUERY):
    cmd = input("> ").strip()
    if cmd == "1":
        c, y = sample()
        print(format_equation(c, y))
    else:
        print("잘못된 입력입니다.")

