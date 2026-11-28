import re


_POSITIVE_REWRITE = re.compile(
    r"(?<!đừng )(?<!không )\b(?:ghi|điền|chọn|lấy|dùng|sửa sang)\s+(?:theo\s+)?"
    r"địa\s+chỉ\s+(?:cũ|mới|đúng)\b[^.;!?\n:]{0,30}:",
    re.IGNORECASE,
)
_NEGATIVE = re.compile(
    r"\b(?:không\s+phải|đừng\s+(?:gửi|giao|dùng|lấy)|không\s+(?:giao|gửi|dùng|lấy))\b",
    re.IGNORECASE,
)
_POSITIVE_ADDRESS = re.compile(r"\b(?:ship|giao|gửi|nhận|chuyển)\s+(?:đến|tới|tại|về|qua)\b", re.IGNORECASE)


def target_spans(text, spans):
    """Keep spans on the accepted side of an explicit correction or negation."""
    rewrite = list(_POSITIVE_REWRITE.finditer(text))
    if rewrite:
        return [span for span in spans if span.start >= rewrite[-1].end()]
    negative = _NEGATIVE.search(text)
    if not negative:
        return spans
    right = _POSITIVE_ADDRESS.search(text, negative.end())
    if right:
        return [span for span in spans if span.start >= right.end()]
    return [span for span in spans if span.end <= negative.start()]
