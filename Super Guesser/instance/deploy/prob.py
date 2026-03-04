import random

guessy = random.randint(0, 9999999999999)

print("=== Only Super Guesser can guess this! ===")
print("Pick the lucky number! (0 ~ 9999999999999)")

try:
    lucky = input("> ")
except Exception:
    print("invalid input")
    exit(0)

if lucky == guessy:
    print("wow! correct!")
    print(open("flag").read())
else:
    print("nope!")