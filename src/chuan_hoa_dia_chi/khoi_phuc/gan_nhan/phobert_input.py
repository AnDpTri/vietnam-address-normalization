from array import array
import os
from pathlib import Path
import re
import shutil
import unicodedata
from urllib.request import urlopen

MODEL_ID = "vinai/phobert-base"
MODEL_REVISION = "01daacda68afe13d83023d16ec647239e344a1e6"
PHOBERT_FILES = ("config.json", "pytorch_model.bin", "vocab.txt", "bpe.codes")
VNCORE_REVISION = "62bbc58fe5d113c898eae112656be97dcf50b3a0"
VNCORE_FILES = ("VnCoreNLP-1.2.jar", "models/wordsegmenter/vi-vocab", "models/wordsegmenter/wordsegmenter.rdr")
MAX_TOKENS = 256
POSITIONS = 32


def obtain_files(directory, base_url, filenames):
    for name in filenames:
        path = directory / name
        if path.is_file() and path.stat().st_size:
            continue
        if base_url is None:
            raise FileNotFoundError(f"Thiếu tệp mô hình {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".part")
        url = f"{base_url}/{name}"
        if base_url.startswith("https://huggingface.co/"):
            url += "?download=true"
        print(f"Tải {name}…", flush=True)
        with urlopen(url, timeout=90) as source, temporary.open("wb") as target:
            shutil.copyfileobj(source, target, length=1024 * 1024)
        temporary.replace(path)
    return directory


def assets(root, model_path=None, segmenter_path=None, *, include_weights=True):
    hf = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}"
    rdr = f"https://raw.githubusercontent.com/vncorenlp/VnCoreNLP/{VNCORE_REVISION}"
    files = PHOBERT_FILES if include_weights else ("config.json", "vocab.txt", "bpe.codes")
    model = obtain_files(model_path.resolve() if model_path else root / "phobert-base",
                         None if model_path else hf, files)
    segmenter = obtain_files(segmenter_path.resolve() if segmenter_path else root / "vncorenlp",
                             None if segmenter_path else rdr, VNCORE_FILES)
    return model, segmenter


def comparison_key(char):
    return "".join(part for part in unicodedata.normalize("NFD", char.casefold())
                   if not unicodedata.combining(part))


def align_segmented(raw, segmented):
    raw_positions = [index for index, char in enumerate(raw) if not char.isspace() and char != "_"]
    positions = [index for index, char in enumerate(segmented) if not char.isspace() and char != "_"]
    if len(raw_positions) != len(positions):
        return None
    result = [None] * len(segmented)
    for word_index, raw_index in zip(positions, raw_positions):
        if comparison_key(segmented[word_index]) != comparison_key(raw[raw_index]):
            return None
        result[word_index] = raw_index
    return result


class PhoInput:
    def __init__(self, model_path, segmenter_path):
        from py_vncorenlp import VnCoreNLP
        from transformers import PhobertTokenizer

        self.tokenizer = PhobertTokenizer(str(model_path / "vocab.txt"), str(model_path / "bpe.codes"))
        if self.tokenizer.convert_tokens_to_ids(["<s>", "<pad>", "</s>", "<unk>"]) != [0, 1, 2, 3]:
            raise ValueError("Tokenizer không khớp PhoBERT")
        work_dir = Path.cwd()
        try:
            self.segmenter = VnCoreNLP(annotators=["wseg"], save_dir=segmenter_path.as_posix())
        finally:
            os.chdir(work_dir)
        self.fallbacks = 0

    def tokenize_with_offsets(self, text):
        tokenizer = self.tokenizer
        ids = array("I", [tokenizer.bos_token_id])
        offsets = [(0, 0)]
        for word in re.finditer(r"\S+", text):
            pieces = tokenizer.bpe(word.group()).split(" ")
            start = word.start()
            for piece in pieces[:-1]:
                end = start + len(piece.removesuffix("@@"))
                offsets.append((start, end))
                start = end
            offsets.append((start, word.end()))
            ids.extend(tokenizer.convert_tokens_to_ids(pieces))
        ids.append(tokenizer.eos_token_id)
        offsets.append((0, 0))
        return ids, offsets

    def encode(self, raw):
        segmented = " ".join(self.segmenter.word_segment(raw))
        original_positions = align_segmented(raw, segmented)
        if original_positions is None:
            # RDRSegmenter có thể thay đổi dấu câu ở văn bản bẩn. Giữ nguyên mọi vị trí bằng tokenizer BPE.
            self.fallbacks += 1
            segmented = raw
            original_positions = list(range(len(raw)))
        token_ids, token_offsets = self.tokenize_with_offsets(segmented)
        if len(token_ids) > MAX_TOKENS:
            raise ValueError(f"PhoBERT nhận tối đa {MAX_TOKENS} token, câu này có {len(token_ids)}")
        mapped = array("H", [0]) * len(raw)
        offsets = array("B", [0]) * len(raw)
        for token_index, (start, end) in enumerate(token_offsets):
            if start == end:
                continue
            for index in range(start, end):
                raw_index = original_positions[index]
                if raw_index is not None:
                    mapped[raw_index] = token_index
                    offsets[raw_index] = min(POSITIONS - 1, index - start)
        # Khoảng trắng giữ vị trí gốc và dùng đặc trưng từ token gần nhất bên trái.
        previous = 0
        for index in range(len(mapped)):
            if mapped[index]:
                previous = mapped[index]
            else:
                mapped[index] = previous
        return token_ids, mapped, offsets
