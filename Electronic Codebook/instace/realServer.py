from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import os
import random
import myArt

key = os.urandom(16)
FLAG = "DIMI{ECB is vulnerable to oracle attacks, right?}"

PASSWORD = b"~!3-12/Lv=oia.wnfFOI>@!>!@$&^"

Books = ["0123", "4567", "89ab", "cdef"]

hex2Kor = {
    "0": "!",
    "1": "한",
    "2": "국",
    "3": "띠",
    "4": "지",
    "5": "털",
    "6": "미",
    "7": "디",
    "8": "어",
    "9": "고",
    "a": "등",
    "b": "학",
    "c": "교",
    "d": "화",
    "e": "이",
    "f": "팅"
}


def register(uInput):
    global Books
    data = uInput + PASSWORD
    cipher = AES.new(key, AES.MODE_ECB)
    ct = cipher.encrypt(pad(data, 16)).hex()
    Books = [ct[i:i+4] for i in range(0, len(ct), 4)]


def show_books(book_list):
    print("전자 코드북 리스트입니다.")
    for i, book in enumerate(book_list):
        name = ""
        for char in book:
            name += hex2Kor[char]
        print(f'{i}."{name}"')


def floor1():
    print(myArt.artMain)
    print("전자 코드북 도서관에 오신 걸 환영합니다.")
    while True:
        print("\n1.전자 코드북 찾기")
        print("2.2층")
        print("3.지하실")
        x = input("> ")

        if x == "1":
            y = input("책 이름:").encode()
            register(y)
            print(f"책은 {random.randint(1,20)} 구역에 있어요.")
            continue

        elif x == "2":
            return "floor2"

        elif x == "3":
            return "vault"


def floor2():
    print(myArt.artKid)
    print("유아 도서 코너입니다.")
    while True:
        print("\n1.전자 코드북 보기")
        print("2.1층")
        print("3.3층")
        x = input("> ")

        if x == "1":
            show_books(Books[:len(Books)//2])
            continue

        elif x == "2":
            return "floor1"

        elif x == "3":
            return "floor3"


def floor3():
    print(myArt.artLightNovel)
    print("라이트 노벨 코너입니다.")
    while True:
        print("\n1.전자 코드북 보기")
        print("2.2층")
        print("3.옥상")
        x = input("> ")

        if x == "1":
            show_books(Books[len(Books)//2:])
            continue

        elif x == "2":
            return "floor2"

        elif x == "3":
            print("옥상 문이 잠겼습니다. 올라갈 수 없어요..")
            continue


def vault():
    print(myArt.artVault)
    print("지하실입니다. 관리자실 문은 잠겨있네요.")
    while True:
        print("\n1.관리자실 문 열기")
        print("2.1층")
        x = input("> ")

        if x == "1":
            y = input("비밀번호:").encode()
            if y == PASSWORD:
                print("관리자실에 오신 걸 환영해요.")
                print(FLAG)
            else:
                print("틀렸습니다.")
            continue

        elif x == "2":
            return "floor1"


def main():
    state = "floor1"

    while True:
        if state == "floor1":
            state = floor1()
        elif state == "floor2":
            state = floor2()
        elif state == "floor3":
            state = floor3()
        elif state == "vault":
            state = vault()


if __name__ == "__main__":
    main()
