import random
import unicodedata
from itertools import permutations
from functools import lru_cache

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ{}"

# Unicode CJK Unified Ideographs + Extensions A~J
CJK_RANGES = [
    (0x4E00, 0x9FFF),    # CJK Unified Ideographs
    (0x3400, 0x4DBF),    # Extension A
    (0x20000, 0x2A6DF),  # Extension B
    (0x2A700, 0x2B73F),  # Extension C
    (0x2B740, 0x2B81F),  # Extension D
    (0x2B820, 0x2CEAF),  # Extension E
    (0x2CEB0, 0x2EBEF),  # Extension F
    (0x30000, 0x3134F),  # Extension G
    (0x31350, 0x323AF),  # Extension H
    (0x2EBF0, 0x2EE5F),  # Extension I
    (0x323B0, 0x3347F),  # Extension J
]


def load_total_strokes(unihan_path: str) -> dict[str, int]:
    strokes = {}
    with open(unihan_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            parts = line.split("\t")
            if len(parts) != 3:
                continue

            code, prop, value = parts
            if prop != "kTotalStrokes":
                continue
            if not code.startswith("U+"):
                continue

            cp = int(code[2:], 16)
            ch = chr(cp)
            first = value.split()[0]
            if first.isdigit():
                strokes[ch] = int(first)
    return strokes


def is_assigned_han(cp: int) -> bool:
    ch = chr(cp)
    name = unicodedata.name(ch, "")
    return (
        name.startswith("CJK UNIFIED IDEOGRAPH-")
        or name.startswith("CJK COMPATIBILITY IDEOGRAPH-")
    )


def build_han_pool(strokes_map: dict[str, int]) -> list[str]:
    pool = []
    for start, end in CJK_RANGES:
        for cp in range(start, end + 1):
            ch = chr(cp)
            if ch in strokes_map and is_assigned_han(cp):
                pool.append(ch)
    return pool


def pick_random_hanzi(pool: list[str], n: int = 5) -> list[str]:
    if len(pool) < n:
        raise ValueError("후보 한자 수가 부족합니다.")
    return random.sample(pool, n)


def make_random_groups(chars: list[str], group_len: int = 3, count: int = 28) -> list[str]:
    all_groups = [''.join(p) for p in permutations(chars, group_len)]
    if count > len(all_groups):
        raise ValueError(f"가능한 조합 수({len(all_groups)})보다 count가 큽니다.")
    return random.sample(all_groups, count)


def format_groups_text(groups: list[str]) -> str:
    return 'GROUPS_TEXT = """\n' + "\n".join(groups) + '\n"""'


def build_stroke_map_from_groups(groups: list[str], strokes_map: dict[str, int]) -> dict[str, int]:
    used = {}
    for group in groups:
        for ch in group:
            if ch not in strokes_map:
                raise KeyError(f"획수 정보 없음: {ch} U+{ord(ch):04X}")
            used[ch] = strokes_map[ch]
    return used


def build_char_map(groups_text: str) -> dict[str, str]:
    groups = [line.strip() for line in groups_text.strip().splitlines() if line.strip()]
    if len(groups) != len(ALPHABET):
        raise ValueError("ValueError. Please report this to Admin")
    return dict(zip(ALPHABET, groups))


def normalize_encoded_text(s: str) -> str:
    return "".join(ch for ch in s if not ch.isspace())


def merge_groups(left: str, right: str, stroke_map: dict[str, int]) -> str:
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


def matches_required_prefix(candidate: str, required_prefix: str | None) -> bool:
    if required_prefix is None:
        return True
    n = min(len(candidate), len(required_prefix))
    return candidate[:n] == required_prefix[:n]


def decode_candidates(
    encoded: str,
    char_map: dict[str, str],
    stroke_map: dict[str, int],
    max_results: int | None = None,
    max_plain_len: int | None = None,
    max_state_results: int | None = None,
    required_prefix: str | None = None,
) -> list[str]:
    encoded = normalize_encoded_text(encoded)

    if not encoded:
        return [""]

    unknown = sorted({ch for ch in encoded if ch not in stroke_map})
    if unknown:
        raise ValueError(f"Encoded string contains unsupported chars: {unknown}")

    group_to_char = {v: k for k, v in char_map.items()}
    groups = tuple(group_to_char.items())
    hanzi = tuple(stroke_map.keys())

    by_keep_drop: dict[str, list[tuple[str, str]]] = {}
    by_keep_full: dict[str, list[tuple[str, str]]] = {}
    by_rev_drop: dict[str, list[tuple[str, str, str]]] = {}
    by_rev_full: dict[str, list[tuple[str, str, str]]] = {}

    for g, plain_ch in groups:
        rr = g[::-1]
        by_keep_drop.setdefault(g[1:], []).append((g, plain_ch))
        by_keep_full.setdefault(g, []).append((g, plain_ch))
        by_rev_drop.setdefault(rr[1:], []).append((g, plain_ch, rr))
        by_rev_full.setdefault(rr, []).append((g, plain_ch, rr))

    @lru_cache(maxsize=None)
    def parents(i: int, last: str) -> tuple[tuple[int, str, str], ...]:
        out: list[tuple[int, str, str]] = []
        seen: set[tuple[int, str, str]] = set()

        s2 = encoded[i - 2] + last if i >= 2 else None
        s3 = encoded[i - 3] + encoded[i - 2] + last if i >= 3 else None

        # Case 1: current = left + right[1:]
        if i >= 3 and s2 in by_keep_drop:
            left_last = encoded[i - 3]
            s1 = stroke_map[left_last]

            for g, plain_ch in by_keep_drop[s2]:
                if s1 > stroke_map[g[0]]:
                    item = (i - 2, left_last, plain_ch)
                    if item not in seen:
                        seen.add(item)
                        out.append(item)

        # Case 2: current = left + right
        if i >= 4 and s3 in by_keep_full:
            left_last = encoded[i - 4]
            s1 = stroke_map[left_last]

            for g, plain_ch in by_keep_full[s3]:
                if s1 == stroke_map[g[0]]:
                    item = (i - 3, left_last, plain_ch)
                    if item not in seen:
                        seen.add(item)
                        out.append(item)

        # Case 3: current = left + rr[1:]
        if i >= 3 and s2 in by_rev_drop:
            left_last = encoded[i - 3]
            s1 = stroke_map[left_last]

            for g, plain_ch, rr in by_rev_drop[s2]:
                if s1 < stroke_map[g[0]] and s1 > stroke_map[rr[0]]:
                    item = (i - 2, left_last, plain_ch)
                    if item not in seen:
                        seen.add(item)
                        out.append(item)

        # Case 4 / 5
        if i >= 3 and s3 in by_rev_full:
            for g, plain_ch, rr in by_rev_full[s3]:
                s2_orig = stroke_map[g[0]]
                s2_rev = stroke_map[rr[0]]

                # Case 4: current = left + rr
                if i >= 4:
                    left_last = encoded[i - 4]
                    s1 = stroke_map[left_last]
                    if s1 < s2_orig and s1 == s2_rev:
                        item = (i - 3, left_last, plain_ch)
                        if item not in seen:
                            seen.add(item)
                            out.append(item)

                # Case 5: current = left[:-1] + rr
                for h in hanzi:
                    s1 = stroke_map[h]
                    if s1 < s2_orig and s1 < s2_rev:
                        item = (i - 2, h, plain_ch)
                        if item not in seen:
                            seen.add(item)
                            out.append(item)

        return tuple(out)

    @lru_cache(maxsize=None)
    def solve(i: int, last: str) -> tuple[str, ...]:
        results: list[str] = []

        if i == 3:
            cur = encoded[:2] + last
            plain_ch = group_to_char.get(cur)
            if plain_ch is not None:
                if (max_plain_len is None or 1 <= max_plain_len) and matches_required_prefix(plain_ch, required_prefix):
                    results.append(plain_ch)

        for pi, plast, plain_ch in parents(i, last):
            for prefix in solve(pi, plast):
                cand = prefix + plain_ch

                if max_plain_len is not None and len(cand) > max_plain_len:
                    continue
                if not matches_required_prefix(cand, required_prefix):
                    continue

                results.append(cand)

        dedup = list(dict.fromkeys(results))

        if max_state_results is not None:
            dedup = dedup[:max_state_results]

        return tuple(dedup)

    out = list(solve(len(encoded), encoded[-1]))

    if max_results is not None:
        out = out[:max_results]

    return out


if __name__ == "__main__":
    UNIHAN_PATH = "Unihan_IRGSources.txt"

    # random.seed(1234)

    all_strokes = load_total_strokes(UNIHAN_PATH)
    han_pool = build_han_pool(all_strokes)

    selected_chars = pick_random_hanzi(han_pool, 5)
    groups = make_random_groups(selected_chars, group_len=3, count=len(ALPHABET))

    GROUPS_TEXT = "\n".join(groups)
    STROKE_MAP = build_stroke_map_from_groups(groups, all_strokes)
    CHAR_MAP = build_char_map(GROUPS_TEXT)

    for i in range(50):
        print("You only have 50 tries to find the flag in this session.")
        print("Translate this!", encode_text("DIMI{KINGSEJONGTHEGOATILOVEYOU}", CHAR_MAP, STROKE_MAP))

        user_input = input("INPUT (A-Z, {, }): ").strip()
        try:
            encoded = encode_text(user_input, CHAR_MAP, STROKE_MAP)
            print(encoded)
            import time
            time.sleep(2)
        except Exception as e:
            print("ERROR: " + str(e))
        print()
    print("Done.")
