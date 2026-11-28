import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re


SLOT = re.compile(r"\{\{([A-Z]+)\}\}")
GY_CASES = (*range(1, 11), *range(14, 21))
CONTEXTUAL = {10, 19, 20}
CASE_NAMES = (
    "Đối chứng sạch", "Chữ thường", "Chữ hoa", "Viết tắt từ chỉ cấp", "Bỏ dấu phần hành chính",
    "Đổi dấu phân cách", "Từ cấp lớn đến cấp nhỏ", "Đảo một phần thứ tự", "Lược một số từ chỉ cấp",
    "Dạng biểu mẫu", "Lời nhắn ngắn", "Đảo chữ trong tên", "Sót Telex", "Dính ranh giới trường",
    "Gõ nhanh, mất dấu kèm lỗi chữ", "Sót Telex và đảo thứ tự", "Rút gọn tên địa danh",
    "Nhiều lỗi giống gõ vội", "Các cụm rời, có lỗi và đảo vị trí", "Phủ định địa danh",
    "Phủ định một cách ghi cũ–mới",
)
DIFFICULTY = ("doi_chung",) + ("co_ban",) * 10 + ("vua", "kho", "rat_kho", "vua", "kho", "kho", "rat_kho", "kho", "vua", "rat_kho")


def signature(template):
    return tuple(re.findall(r"\w+", template.casefold()))


def expected_keys(era, case):
    keys = ["D", "W"]
    if era == "cu":
        keys.append("Q")
    keys.append("P")
    if case in (19, 20):
        keys.append("X")
    return keys


def valid_template(template, era, case):
    if not isinstance(template, str) or not template.strip() or len(template) > 260:
        return False
    keys = SLOT.findall(template)
    if Counter(keys) != Counter(expected_keys(era, case)):
        return False
    literal = SLOT.sub("", template)
    if any(c.isdigit() for c in literal) or "{{" in literal or "}}" in literal:
        return False
    old = era == "cu"
    if case == 5:
        return any(c in literal for c in "/-—|")
    if case == 6:
        return keys == (["P", "Q", "W", "D"] if old else ["P", "W", "D"])
    if case == 7:
        return keys == (["W", "D", "Q", "P"] if old else ["W", "D", "P"])
    if case == 10:
        return bool(re.search(r"\w", literal))
    if case == 13:
        return ("{{Q}}{{P}}" if old else "{{W}}{{P}}") in template
    if case == 15:
        return keys == (["W", "D", "P", "Q"] if old else ["W", "D", "P"])
    if case == 18:
        return set(keys[:2]) == {"P", "Q"} if old else keys[0] == "P"
    if case in (19, 20):
        folded = template.casefold()
        if "đừng" not in folded and "không" not in folded:
            return False
        if case == 20:
            return keys[0] == "X" and "cũ" in folded and "mới" in folded
    return True


def local_templates(bank, era, case):
    old = era == "cu"
    keys = expected_keys(era, 0)
    normal = ", ".join("{{" + key + "}}" for key in keys)
    other = " / ".join("{{" + key + "}}" for key in keys)
    if case == 0:
        return [normal]
    if case == 10:
        return ([normal + ". Tới nơi gọi em ra lấy nha.", "Gửi tới " + normal + ", đến nơi nhắn em với.",
                 "Để giúp em ở cổng chỗ " + normal + " nha."] if bank == "A" else
                ["Tới " + normal + " thì bấm chuông giùm anh.", normal + " (giao buổi chiều giúp mình)",
                 "Gửi hàng qua " + normal + ", báo mình lúc tới hẻm nhé."])
    if case == 11:
        return ([normal, "Giao về " + normal + " nha."] if bank == "A" else
                [other, normal + ", tới nơi nhắn mình."])
    if case == 12:
        return (["Chỗ nhận: " + other, "Đ/c " + normal] if bank == "A" else
                ["Gửi tới " + other, normal + " nhé"])
    if case == 13:
        glued = "{{D}}, {{W}}, {{Q}}{{P}}" if old else "{{D}}, {{W}}{{P}}"
        return ([glued, "Đ/c " + glued] if bank == "A" else
                [glued.replace(", ", " / ", 1), glued + " nha"])
    if case == 19:
        return (["Không giao ở {{X}} nha. Giao " + normal + " giùm em.",
                 "Ghi nhầm {{X}} rồi. Đừng giao qua đó, giao " + normal + " nha.",
                 normal + ". Đừng giao qua {{X}} như trên đơn nha."] if bank == "A" else
                ["Chỗ nhận là " + normal + ". Không mang qua {{X}} giúp mình nhé.",
                 "Đừng tới {{X}} theo app. Mình nhận tại " + normal + ".",
                 "Anh ghé " + normal + " giúp em, đừng giao qua {{X}} nghen."])
    if case == 20:
        target, other_era = ("cũ", "mới") if old else ("mới", "cũ")
        return ([f"{{{{X}}}} là dòng địa chỉ {other_era} trên app. Đừng lấy dòng đó. Ghi theo địa chỉ {target}: " + normal + ".",
                 f"{{{{X}}}} là địa chỉ {other_era}. Đừng dùng dòng đó, điền địa chỉ {target} giùm em: " + other + "."] if bank == "A" else
                [f"{{{{X}}}} là cách ghi {other_era} đang hiện. Không dùng địa chỉ đó nha. Gửi theo địa chỉ {target}: " + normal + ".",
                 f"{{{{X}}}} là dòng {other_era} em gửi trước. Đừng chép dòng đó. Chỗ cần lấy là địa chỉ {target}: " + other + "."])
    if case == 6:
        keys = ["P"] + (["Q"] if old else []) + ["W", "D"]
    if case == 7:
        keys = ["W", "D"] + (["Q"] if old else []) + ["P"]
    if case == 15:
        keys = ["W", "D", "P"] + (["Q"] if old else [])
    if case == 18:
        keys = ["P"] + (["Q"] if old else []) + ["D", "W"]
    slots = ["{{" + key + "}}" for key in keys]
    if bank == "A":
        return [separator.join(slots) for separator in (", ", " / ", " - ", " | ", " – ")] + ["Đ/c " + normal]
    return [separator.join(slots) for separator in (" - ", " / ", " | ", " · ", ", ")] + [" / ".join(slots[:-1]) + " - " + slots[-1]]


def compile_banks(raw_dir):
    contents = {bank: {} for bank in "AB"}
    runs = []
    index = defaultdict(list)
    for path in sorted(raw_dir.glob("*/bank.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        runs.append({key: value for key, value in run.items() if key != "khuon"})
        for number, era, templates in run["khuon"]:
            index[(run["bo"], number, era)].extend(templates)
    if {(run["bo"], run["nhom"]) for run in runs} != {(bank, tier) for bank in "AB" for tier in ("co_ban", "kho")}:
        raise ValueError("Cần đủ bốn lượt AGY cho hai bộ")

    totals = Counter()
    seen_across = defaultdict(set)
    seen_context = {"A": set(), "B": set()}
    for bank in "AB":
        other_bank = "B" if bank == "A" else "A"
        for case in range(21):
            contents[bank][f"{case:02d}"] = {}
            for era in ("cu", "moi"):
                accepted = []
                local_seen = set()
                candidates = [(item, "agy") for item in index[bank, case, era]]
                candidates.extend((item, "cuc_bo") for item in local_templates(bank, era, case))
                desired = 1 if case == 0 else 3 if case in GY_CASES else 2
                for template, source in candidates:
                    if len(accepted) >= desired:
                        break
                    if not valid_template(template, era, case):
                        totals["khuon_khong_hop_le"] += source == "agy"
                        continue
                    if template in local_seen or (case != 0 and template in seen_across[other_bank, case, era]):
                        totals["khuon_trung"] += source == "agy"
                        continue
                    template_key = signature(template)
                    if case in CONTEXTUAL and (template_key in seen_context[other_bank] or template_key in seen_context[bank]):
                        totals["khuon_trung"] += source == "agy"
                        continue
                    local_seen.add(template)
                    seen_across[bank, case, era].add(template)
                    if case in CONTEXTUAL:
                        seen_context[bank].add(template_key)
                    accepted.append({"khuon": template, "nguon": source})
                    totals[source] += 1
                if not accepted:
                    raise ValueError(f"Thiếu khuôn hợp lệ {bank} {case} {era}")
                contents[bank][f"{case:02d}"][era] = accepted
    return {"bo": contents, "luot_agy": runs, "thong_ke": dict(totals)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rà và gộp các khuôn AGY của hai bộ dữ liệu")
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = compile_banks(args.raw)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["thong_ke"], ensure_ascii=False))
