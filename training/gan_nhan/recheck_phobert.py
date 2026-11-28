import argparse
import json
from pathlib import Path

import torch
from transformers import AutoConfig, AutoModel

from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.encoding import TAGS
from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.model import PHOBERT_DECODER, PhoBERTTagger
from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.phobert_input import MODEL_REVISION, POSITIONS, PhoInput, assets

from .data import FOLDS, prepare, read_split
from .train import choose_device, data_fingerprints, evaluate, json_file, save_weights


def run(args):
    device = choose_device(args.device)
    if device.type == "cpu" and args.cpu_threads:
        torch.set_num_threads(args.cpu_threads)
    output = args.out.resolve()
    if (output / "ket_qua.json").is_file():
        raise FileExistsError("Thư mục đã có kết quả chấm lại")
    output.mkdir(parents=True, exist_ok=True)
    hashes = data_fingerprints(args.data, FOLDS)
    model_dir, segmenter_dir = assets(args.assets_dir.resolve(), args.pretrained_model, args.vncorenlp_dir)
    encoder = PhoInput(model_dir, segmenter_dir)
    config = AutoConfig.from_pretrained(model_dir, trust_remote_code=False)
    if len(encoder.tokenizer) != config.vocab_size:
        raise ValueError("Từ điển PhoBERT không khớp bảng embedding")
    rows = read_split(args.data, args.fold, args.limit_eval)
    print(f"Chấm lại {len(rows):,} câu {args.fold} · {device}", flush=True)
    model = None
    same_run = None
    epoch_seen = set()
    history = []
    best_score = (-1, -1)
    for source in args.checkpoints:
        checkpoint = torch.load(source, map_location="cpu", weights_only=True, mmap=True)
        settings = checkpoint["settings"]
        vocab = checkpoint["char_vocab"]
        epoch = checkpoint["epoch"]
        if (settings["model"] != "phobert" or settings["parts"]["dev"] != [args.fold]
                or settings["parts"]["train"] != [fold for fold in FOLDS if fold != args.fold]
                or settings["data_sha256"] != hashes or settings["limit_train"] or settings["limit_eval"]
                or settings["pretrained"]["revision"] != MODEL_REVISION
                or settings["pretrained"]["tokenizer"] != "PhobertTokenizer" or tuple(checkpoint["tags"]) != TAGS):
            raise ValueError(f"Checkpoint không khớp dữ liệu, fold hoặc tokenizer {source.name}")
        if epoch in epoch_seen:
            raise ValueError(f"Trùng checkpoint epoch {epoch}")
        epoch_seen.add(epoch)
        if model is None:
            same_run = (settings, vocab)
            backbone = AutoModel.from_config(config, add_pooling_layer=False, trust_remote_code=False)
            model = PhoBERTTagger(backbone, len(vocab) + 2, POSITIONS).to(device)
            corpus = prepare(rows, vocab, encoder)
        elif (settings, vocab) != same_run:
            raise ValueError("Các checkpoint không thuộc cùng cấu hình huấn luyện")
        model.load_state_dict(checkpoint["state_dict"])
        del checkpoint
        dev = evaluate(model, corpus, args.batch_size, device, trim_whitespace=True)
        metrics = dev["toan_bo"]
        score = metrics["f1"], metrics["exact_match"]
        print(json.dumps({"epoch": epoch, "dev": metrics}, ensure_ascii=False), flush=True)
        history.append({"epoch": epoch, "dev": dev})
        if score > best_score:
            best_score = score
            best = {"model": "phobert", "decoder": PHOBERT_DECODER, "epoch_tot_nhat": epoch,
                    "dev": dev, "sample_counts": settings["sample_counts"] | {"dev": len(rows)},
                    "so_cau_dung_bpe_goc": {"dev": encoder.fallbacks},
                    "checkpoint_danh_gia_lai": True}
            save_weights(output / "best.pt", {"settings": settings | {"decoder": PHOBERT_DECODER},
                         "char_vocab": vocab, "tags": TAGS, "epoch": epoch,
                         "state_dict": model.state_dict(), "score": score, "dev": dev})
    json_file(output / "history.json", history)
    json_file(output / "ket_qua.json", best)


def main():
    parser = argparse.ArgumentParser(description="Chấm lại checkpoint PhoBERT trên fold validation")
    parser.add_argument("--fold", required=True, choices=FOLDS)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--assets-dir", type=Path, required=True)
    parser.add_argument("--pretrained-model", type=Path)
    parser.add_argument("--vncorenlp-dir", type=Path)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--cpu-threads", type=int, default=0)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--limit-eval", type=int, default=0)
    parser.add_argument("checkpoints", type=Path, nargs="+")
    args = parser.parse_args()
    if args.batch_size < 1 or min(args.limit_eval, args.cpu_threads) < 0:
        parser.error("Giới hạn hoặc batch size không hợp lệ")
    run(args)


if __name__ == "__main__":
    main()
