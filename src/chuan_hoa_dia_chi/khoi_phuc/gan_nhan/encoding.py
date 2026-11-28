from array import array


KINDS = (
    "ap", "ban", "buon", "can_ho", "dac_khu", "day_nha", "duong_pho", "hem", "huyen", "khom",
    "khu_pho", "kiet", "lang", "lo", "ngach", "ngo", "phong", "phum", "phuong", "quan", "so_nha",
    "soc", "tang", "thanh_pho", "thi_tran", "thi_xa", "thon", "tinh", "to_dan_pho", "toa_nha", "xa", "xom",
)

TAGS = ("O",) + tuple(f"{prefix}-{kind}" for kind in KINDS for prefix in ("B", "I"))

TAG_ID = {tag: index for index, tag in enumerate(TAGS)}

def decode_bio(ids: list[int]) -> list[tuple[int, int, str]]:
    spans = []
    start = 0
    active = None
    for position, tag in enumerate(ids):
        # Đầu PhoBERT có thể bắt đầu bằng I. Xem I đứng một mình như điểm bắt đầu.
        kind = KINDS[(tag - 1) // 2] if tag else None
        is_start = tag % 2 == 1
        if kind != active or is_start:
            if active is not None:
                spans.append((start, position, active))
            start, active = position, kind
    if active is not None:
        spans.append((start, len(ids), active))
    return spans

def trim_span_edges(text, spans):
    result = []
    for start, end, kind in spans:
        while start < end and text[start].isspace():
            start += 1
        while start < end and text[end - 1].isspace():
            end -= 1
        if start < end:
            result.append((start, end, kind))
    return result


def encode_chars(text, alphabet):
    return array("I", (alphabet.get(char, 1) for char in text))
