GROUPS_TEXT = """
偿孿淶
荛莠暏
烚汦豎
声刎翶
孀幨俐
黜贚媐
刍皸遏
蹚绸瓧
嬮誣嬣
堏傼凛
徠祱鞗
憩烠踹
祹順獉
璒陽靳
窗層娼
禙剴椥
盎秽恲
渜疀亥
姕饰黖
姛巏礩
油赀胚
濋蔅鍚
顢誤儊
芉莦弧
鎖鮭央
偟嬰怑
镱舀阚
徣仁黶
"""

STROKE_MAP = {
    "偿": 11, "孿": 22, "淶": 11,
    "荛": 9,  "莠": 10, "暏": 12,
    "烚": 10, "汦": 7,  "豎": 15,
    "声": 7,  "刎": 6,  "翶": 17,
    "孀": 20, "幨": 16, "俐": 9,
    "黜": 17, "贚": 23, "媐": 13,
    "刍": 5,  "皸": 14, "遏": 12,
    "蹚": 18, "绸": 11, "瓧": 7,
    "嬮": 17, "誣": 14, "嬣": 17,
    "堏": 11, "傼": 13, "凛": 15,
    "徠": 11, "祱": 11, "鞗": 15,
    "憩": 16, "烠": 10, "踹": 16,
    "祹": 12, "順": 12, "獉": 13,
    "璒": 16, "陽": 11, "靳": 13,
    "窗": 12, "層": 15, "娼": 11,
    "禙": 13, "剴": 12, "椥": 12,
    "盎": 10, "秽": 11, "恲": 9,
    "渜": 12, "疀": 16, "亥": 6,
    "姕": 9,  "饰": 8,  "黖": 16,
    "姛": 9,  "巏": 20, "礩": 20,
    "油": 8,  "赀": 10, "胚": 9,
    "濋": 16, "蔅": 14, "鍚": 17,
    "顢": 20, "誤": 14, "儊": 15,
    "芉": 6,  "莦": 10, "弧": 8,
    "鎖": 18, "鮭": 17, "央": 5,
    "偟": 11, "嬰": 17, "怑": 8,
    "镱": 18, "舀": 10, "阚": 14,
    "徣": 11, "仁": 4,  "黶": 26,
}

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ{}"


def build_char_map(groups_text: str) -> dict[str, str]:
    groups = [line.strip() for line in groups_text.strip().splitlines() if line.strip()]
    if len(groups) != len(ALPHABET):
        raise ValueError("ValueError. Please report this to Admin")
    return dict(zip(ALPHABET, groups))


CHAR_MAP = build_char_map(GROUPS_TEXT)


def merge_groups(left: str, right: str, stroke_map: dict[str, int]) -> str:
    """
    규칙:
    1) left 마지막 획수 > right 처음 획수:
       right의 첫 글자를 지우고 이어붙임
    2) 같으면:
       그냥 이어붙임
    3) left 마지막 획수 < right 처음 획수:
       right를 뒤집고 다시 비교
       - 뒤집은 후 left 마지막 > right 처음: right 첫 글자 지우고 이어붙임
       - 뒤집은 후 left 마지막 == right 처음: 그냥 이어붙임
       - 뒤집은 후에도 left 마지막 < right 처음: left 마지막 글자 지우고 이어붙임
    """
    if not left:
        return right
    if not right:
        return left

    left_last = left[-1]
    right_first = right[0]

    s1 = stroke_map[left_last]
    s2 = stroke_map[right_first]

    if s1 > s2:
        return left + right[1:]
    elif s1 == s2:
        return left + right
    else:
        right = right[::-1]
        right_first = right[0]
        s2 = stroke_map[right_first]

        if s1 > s2:
            return left + right[1:]
        elif s1 == s2:
            return left + right
        else:
            return left[:-1] + right


def encode_text(user_input: str, char_map: dict[str, str], stroke_map: dict[str, int]) -> str:
    if not user_input:
        return ""

    invalid = [ch for ch in user_input if ch not in char_map]
    if invalid:
        raise ValueError(f"Not supported: {invalid}")

    groups = [char_map[ch] for ch in user_input]

    result = groups[0]
    for group in groups[1:]:
        result = merge_groups(result, group, stroke_map)

    return result


if __name__ == "__main__":

    while True:
        user_input = input("INPUT (A-Z, {, }): ").strip()
        encoded = encode_text(user_input, CHAR_MAP, STROKE_MAP)

        print(encoded)
