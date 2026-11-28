import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import subprocess
import time


MODEL = "gemini-3.8-flash-medium"
RULES = {
    1: "Địa chỉ gõ chữ thường. Dùng ít dấu ngăn cách.",
    2: "Dòng trên phiếu, các trường hành chính đã viết hoa.",
    3: "Viết tắt từ chỉ cấp đã có sẵn trong trường. Bố cục gõ địa chỉ ngắn.",
    4: "Phần hành chính đã bỏ dấu. Giữ các ranh giới đọc được.",
    5: "Đổi dấu ngăn cách, dùng ít nhất một dấu / hoặc gạch ngang giữa các nhóm.",
    6: "Đúng thứ tự P Q W D nếu cu, P W D nếu moi. Chỉ viết địa chỉ.",
    7: "Đúng thứ tự W D Q P nếu cu, W D P nếu moi. Các trường có từ chỉ cấp.",
    8: "Địa chỉ ngắn. Các trường đã bỏ một số từ chỉ cấp.",
    9: "Kiểu phiếu giao. Nhãn Phường:/Quận:/TP: đã có sẵn trong các trường. Trình bày như các ô, không lặp tên trường.",
    10: "Một lời nhắn NGẮN giống nhờ giao hàng. Ví dụ ý gọi khi đến, nhắn trước hoặc để hàng ở cổng. Diễn đạt tự nhiên.",
    14: "Viết như gõ vội, các trường dưới xã đi trước, lỗi gõ và thiếu dấu đã có trong các trường.",
    15: "Gõ lẫn Telex. Đúng thứ tự W D P Q nếu cu, W D P nếu moi. Sai chữ đã có trong ô giá trị.",
    16: "Dòng viết tắt rất ngắn. W có thể chỉ còn chữ đầu hoặc một phần tên, không đặt thêm từ chỉ cấp.",
    17: "Gõ nhầm ở nhiều trường. Câu ngắn, có ranh giới nhìn ra được, cho phép đưa W lên đầu. Không dính cả câu lại.",
    18: "Đưa P và Q (nếu cu) lên hai vị trí đầu, chi tiết và W sau. Lỗi đã nằm trong các trường. Có thể ghi kiểu chat dán lại.",
    19: "Có X là một đơn vị cấp xã ghi nhầm. Phải dùng chữ đừng hoặc không để loại X và chỉ rõ địa chỉ giao thật từ các trường còn lại.",
    20: "Có X là địa chỉ theo thời kỳ khác. Đưa X lên đầu, dùng chữ đừng hoặc không để loại X, nói rõ cần lấy địa chỉ cũ nếu cu hoặc mới nếu moi. Tách hai địa chỉ bằng câu ngắn. Tuyệt đối đừng khẳng định X và địa chỉ đích là cùng nhà.",
}


def request_for(bank, tier):
    cases = range(1, 11) if tier == "co_ban" else range(14, 21)
    style = (
        "Kho A thiên về cách người nhận tự gõ, câu ngắn và tự nhiên, nhiều kiểu dấu ngăn cách." if bank == "A" else
        "Kho B thiên về cách gửi lại địa chỉ cho người giao. Dùng bố cục linh hoạt và lời nhắn khác nhau, tránh giọng văn khuôn sáo."
    )
    instructions = "\n".join(f"{num:02d}. {RULES[num]}" for num in cases)
    return f"""Tạo kho khuôn địa chỉ Việt ngắn cho dự án NLP. {style}
Chỉ trả JSON thuần là mảng [số_ca, "cu" hoặc "moi", ["khuôn 1", "khuôn 2", "khuôn 3"]]. Có đúng hai dòng cho mỗi số ca, cu trước moi. Mỗi dòng có đúng ba khuôn thực sự khác kiểu trình bày. Không gọi công cụ, không giải thích, không Markdown.
Trong mỗi khuôn, dùng đúng một lần {{{{D}}}} (chi tiết dưới xã), {{{{W}}}} (xã/phường), {{{{P}}}} (tỉnh/thành). Dòng cu còn có đúng một {{{{Q}}}} (quận/huyện), dòng moi tuyệt đối không có {{{{Q}}}}. Dòng 19 và 20 có thêm đúng một {{{{X}}}}. Giữ nguyên tên các ô này. Không điền địa danh hay con số. Các trường đã có tên cấp và lỗi cần thử. Hãy viết gọn như người gõ thật, không rải lời kể vào các dòng chỉ cần địa chỉ. Chỉ ca 10, 19, 20 bắt buộc dùng lời nhắn.
Phong cách lỗi người dùng cho ca khó có thể giống “Taan Dinh, so 24 hemr 8 HCM quan 1”, “24 hem 8, TD, Q1, HCM”, “T4n D1nh, sio 24 hekmr 8 tq HCMinh, quán 1”. Các ví dụ để hiểu cách gõ, không chép chúng ra.
{instructions}"""


def run(bank, tier, workspace):
    folder = workspace / f"{bank}_{tier}"
    folder.mkdir(parents=True, exist_ok=True)
    request = request_for(bank, tier)
    (folder / "prompt.txt").write_text(request, encoding="utf-8")
    start = time.monotonic()
    proc = subprocess.run([shutil.which("agy"), "--model", MODEL, "--mode", "plan", "--disable-slash-commands",
                           "--output-format", "json", "--print-timeout", "220s", "--print", request],
                          cwd=folder, capture_output=True, encoding="utf-8", errors="replace", timeout=245)
    (folder / "stdout.json").write_text(proc.stdout, encoding="utf-8")
    (folder / "stderr.txt").write_text(proc.stderr, encoding="utf-8")
    proc.check_returncode()
    envelope = json.loads(proc.stdout)
    assert envelope["status"] == "SUCCESS", envelope.get("error")
    response = envelope["response"].strip()
    if response.startswith("```json") and response.endswith("```"):
        response = response.removeprefix("```json").removesuffix("```").strip()
    payload = json.loads(response)
    stats = {"bo": bank, "nhom": tier, "model": MODEL, "giay": round(time.monotonic() - start, 2),
             "usage": envelope["usage"], "khuon": payload}
    (folder / "bank.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    return {key: value for key, value in stats.items() if key != "khuon"} | {"nhom_khuon": len(payload)}


if __name__ == "__main__":
    jobs = [(bank, tier) for bank in "AB" for tier in ("co_ban", "kho")]
    parser = argparse.ArgumentParser(description="Tạo bốn kho khuôn trên AGY")
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--only", action="append", choices=["_".join(job) for job in jobs])
    options = parser.parse_args()
    if options.only:
        jobs = [job for job in jobs if "_".join(job) in options.only]
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(run, *job, options.work_dir.resolve()) for job in jobs]
        for task in as_completed(tasks):
            print(json.dumps(task.result(), ensure_ascii=False), flush=True)
