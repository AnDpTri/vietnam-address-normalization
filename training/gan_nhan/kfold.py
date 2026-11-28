import argparse
from hashlib import file_digest
import json
from pathlib import Path
from statistics import fmean, median, pstdev
import subprocess
import sys

from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.model import PHOBERT_DECODER

from .data import FOLDS
from .train import DEFAULTS, json_file


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def completed(directory):
    result = directory / "ket_qua.json"
    if result.is_file():
        value = read_json(result)
        for name in (("best.pt",) if value.get("checkpoint_danh_gia_lai") else ("best.pt", "last.pt")):
            if not (directory / name).is_file():
                raise FileNotFoundError(directory / name)
        return value
    return None


def run_training(args, model, directory, mode, epochs):
    has_checkpoint = (directory / "last.pt").is_file() or (directory / "best.pt").is_file()
    cmd = [sys.executable, "-B", "-X", "utf8", "-m", "training.gan_nhan.train", "--model", model,
           "--data", str(args.data), "--out", str(directory), "--device", args.device, "--epochs", str(epochs),
           "--seed", str(args.seed), "--cpu-threads", str(args.cpu_threads), "--log-every", str(args.log_every),
           "--limit-train", str(args.limit_train), "--limit-eval", str(args.limit_eval), *mode]
    for name in ("assets_dir", "pretrained_model", "vncorenlp_dir"):
        value = getattr(args, name)
        if value is not None:
            cmd.extend(["--" + name.replace("_", "-"), str(value)])
    if args.fp16:
        cmd.append("--fp16")
    if args.schedule_epochs is not None:
        cmd.extend(["--schedule-epochs", str(args.schedule_epochs)])
    if has_checkpoint:
        cmd.append("--resume")
    print(f"{model} · {directory.name} · {epochs} epoch", flush=True)
    subprocess.run(cmd, check=True)
    return completed(directory)


def cv_report(model, results):
    f1 = [r["dev"]["toan_bo"]["f1"] for r in results.values()]
    exact = [r["dev"]["toan_bo"]["exact_match"] for r in results.values()]
    report = {"model": model, "so_fold": len(results),
            "f1_trung_binh": fmean(f1), "f1_do_lech_chuan": pstdev(f1),
            "exact_match_trung_binh": fmean(exact),
            "epoch_train_cuoi": int(median(r["epoch_tot_nhat"] for r in results.values())),
            "fold": {name: {"epoch_tot_nhat": r["epoch_tot_nhat"], "sample_counts": r["sample_counts"],
                            "toan_bo": r["dev"]["toan_bo"], "dac_khu": r["dev"]["theo_nhan"]["dac_khu"]}
                     for name, r in results.items()}}
    if model == "phobert":
        report["decoder"] = PHOBERT_DECODER
    return report


def plan_for(args, model):
    epochs, batch, accumulation, lr = DEFAULTS[model]
    data = {}
    for name in FOLDS:
        with (args.data / f"{name}.jsonl.gz").open("rb") as stream:
            data[name] = file_digest(stream, "sha256").hexdigest()
    plan = {"model": model, "folds": list(FOLDS), "data_sha256": data,
            "epochs": args.epochs or epochs, "batch_size": batch, "accumulate": accumulation, "lr": lr,
            "seed": args.seed, "fp16": args.fp16, "device": args.device,
            "limit_train": args.limit_train, "limit_eval": args.limit_eval,
            "pretrained_model": str(args.pretrained_model or ""), "vncorenlp_dir": str(args.vncorenlp_dir or "")}
    if model == "phobert":
        plan["decoder"] = PHOBERT_DECODER
    if args.schedule_epochs is not None:
        plan["schedule_epochs"] = args.schedule_epochs
    return plan


def run_cv(args, model):
    directory = args.out / model
    directory.mkdir(parents=True, exist_ok=True)
    plan_path = directory / "ke_hoach.json"
    plan = plan_for(args, model)
    if plan_path.is_file():
        if read_json(plan_path) != plan:
            raise ValueError(f"Cấu hình đã thay đổi. Chọn thư mục kết quả mới cho {model}")
    else:
        json_file(plan_path, plan)
    results = {}
    for fold in FOLDS:
        fold_dir = directory / fold
        result = completed(fold_dir)
        if result is None and (args.fold is None or args.fold == fold):
            result = run_training(args, model, fold_dir, ["--validation-fold", fold], plan["epochs"])
        if result is not None:
            if model == "phobert" and result.get("decoder") != PHOBERT_DECODER:
                raise ValueError(f"Điểm {fold} chưa dùng bộ giải mã PhoBERT hiện tại")
            results[fold] = result
    if len(results) == len(FOLDS):
        report = cv_report(model, results)
        json_file(directory / "cv.json", report)
        print(json.dumps({key: value for key, value in report.items() if key != "fold"}, ensure_ascii=False), flush=True)
        return report
    return None


def run_final(args):
    directory = args.out / args.model
    cv_path = directory / "cv.json"
    if not cv_path.is_file():
        raise FileNotFoundError(f"Cần hoàn thành đủ ba fold trước {cv_path}")
    cv = read_json(cv_path)
    stored_plan = read_json(directory / "ke_hoach.json")
    if args.schedule_epochs is None:
        args.schedule_epochs = stored_plan.get("schedule_epochs")
    requested_plan = plan_for(args, args.model)
    requested_plan["epochs"] = stored_plan["epochs"]
    if requested_plan != stored_plan:
        raise ValueError("Cấu hình huấn luyện cuối phải dùng cùng dữ liệu và thiết lập như ba fold")
    final_dir = directory / "final"
    result = completed(final_dir)
    if result is None:
        result = run_training(args, args.model, final_dir, ["--final"], cv["epoch_train_cuoi"])
    else:
        with (args.data / "test.jsonl.gz").open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != read_json(final_dir / "config.json")["data_sha256"]["test"]:
                raise ValueError("Kết quả cuối dùng tập test khác")
    print(json.dumps(result["test"]["toan_bo"], ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description="So sánh mô hình bằng 3-fold theo nhóm địa bàn")
    parser.add_argument("--data", type=Path, required=True, help="Thư mục phat_trien chứa ba fold và tập kiểm tra nội bộ")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", choices=("both", *DEFAULTS), default="both")
    parser.add_argument("--stage", choices=("cv", "final"), default="cv")
    parser.add_argument("--fold", choices=FOLDS)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--fp16", action="store_true")
    parser.add_argument("--assets-dir", type=Path)
    parser.add_argument("--pretrained-model", type=Path)
    parser.add_argument("--vncorenlp-dir", type=Path)
    parser.add_argument("--epochs", type=int, help="Thay số epoch mặc định ở giai đoạn CV")
    parser.add_argument("--schedule-epochs", type=int, help="Số epoch dùng để tính lịch learning rate")
    parser.add_argument("--cpu-threads", type=int, default=0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--log-every", type=int, default=100)
    parser.add_argument("--limit-train", type=int, default=0)
    parser.add_argument("--limit-eval", type=int, default=0)
    args = parser.parse_args()
    if args.stage == "final" and (args.model == "both" or args.fold or args.epochs is not None):
        parser.error("Giai đoạn final cần một model đã chốt và tự lấy số epoch từ ba fold")

    if args.stage == "final":
        run_final(args)
        return
    models = tuple(DEFAULTS) if args.model == "both" else (args.model,)
    reports = [run_cv(args, model) for model in models]
    if len(models) == 2 and all(reports):
        reports.sort(key=lambda r: (-r["f1_trung_binh"], -r["exact_match_trung_binh"], r["model"]))
        comparison = [{key: value for key, value in report.items() if key != "fold"} for report in reports]
        json_file(args.out / "so_sanh_cv.json", comparison)
        print(json.dumps(comparison, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
