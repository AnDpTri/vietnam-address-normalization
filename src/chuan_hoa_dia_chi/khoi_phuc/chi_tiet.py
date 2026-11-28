from functools import lru_cache
import re
import unicodedata
from difflib import SequenceMatcher


DETAIL_NAMES = {
    "so_nha": "", "duong_pho": "đường", "ngo": "ngõ", "ngach": "ngách", "hem": "hẻm", "kiet": "kiệt", "thon": "thôn",
    "xom": "xóm", "lang": "làng", "ap": "ấp", "ban": "bản", "buon": "buôn", "phum": "phum", "soc": "sóc",
    "to_dan_pho": "tổ dân phố", "khu_pho": "khu phố", "khom": "khóm", "lo": "lô", "day_nha": "dãy nhà",
    "toa_nha": "tòa nhà", "tang": "tầng", "can_ho": "căn hộ", "phong": "phòng",
}

_NUMBER = re.compile(r"\d[\w/-]*\s*$", re.UNICODE)
_WORD = re.compile(r"[^\W_]+", re.UNICODE)
_COMMON_DIGITS = str.maketrans("013457", "oieast")


def _fold(text):
    base = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(char for char in base if not unicodedata.combining(char))


def _mark(text):
    return _fold(text).translate(_COMMON_DIGITS)


@lru_cache(maxsize=8192)
def _prefix_end(text, prefix):
    matches = list(_WORD.finditer(text))
    count = len(prefix.split())
    if len(matches) <= count:
        direct = _fold(text).startswith(_fold(prefix))
        end = len(prefix)
        return end if direct and len(text) > end and text[end].isdigit() else 0
    found = " ".join(_mark(match[0]) for match in matches[:count])
    expected = _mark(prefix)
    if found == expected or SequenceMatcher(a=found, b=expected).ratio() >= 0.70:
        return matches[count - 1].end()
    return 0


def normalize_detail(span):
    text = " ".join(span.text.strip().split())
    if span.label == "so_nha":
        number = _NUMBER.search(text)
        return number[0].strip() if number else text
    prefix = DETAIL_NAMES[span.label]
    offset = _prefix_end(text, prefix)
    value = text[offset:].lstrip(" ,.:")
    return f"{prefix} {value}" if value else text
