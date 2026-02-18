RSA에 대해 알아볼까요?

XOR은 아래 함수를 사용하세요.
```
def xor_bytes(data, key_int):
    k = long_to_bytes(key_int)
    return bytes(b ^ k[i % len(k)] for i, b in enumerate(data))
```
