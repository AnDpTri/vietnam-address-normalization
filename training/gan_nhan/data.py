from array import array
from collections import Counter
from dataclasses import dataclass
import gzip
from itertools import islice
import json
from pathlib import Path
import random

import torch
from torch.nn.utils.rnn import pad_sequence

from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.encoding import KINDS, TAG_ID, encode_chars


SPLITS = ("train", "dev", "test")
FOLDS = ("fold_1", "fold_2", "fold_3")


@dataclass(frozen=True, slots=True)
class Example:
    identifier: str
    text: str
    spans: tuple[tuple[int, int, str], ...]
    case: str
    difficulty: str


@dataclass(slots=True)
class Encoding:
    char_ids: array
    tags: array
    token_ids: array | None = None
    char_to_token: array | None = None
    token_position: array | None = None


@dataclass(slots=True)
class Corpus:
    examples: list[Example]
    encodings: list[Encoding]


def read_split(directory: Path, split: str, limit: int = 0) -> list[Example]:
    if split not in SPLITS + FOLDS:
        raise ValueError(f"Phân vùng A không hợp lệ {split!r}")
    result = []
    with gzip.open(directory / f"{split}.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in islice(stream, limit or None):
            record = json.loads(line)
            if record["bo"] != "A" or record["tap"] != split:
                raise ValueError(f"Bản ghi nằm ngoài bộ phát triển/{split}: {record['id']}")
            text = record["cau_dau_vao"]
            if not text:
                raise ValueError(f"Địa chỉ rỗng {record['id']}")
            spans = []
            previous = 0
            for label in record["nhan"]:
                start, end, kind = label["start"], label["end"], label["label"]
                if not previous <= start < end <= len(text) or text[start:end] != label["text"] or kind not in KINDS:
                    raise ValueError(f"Nhãn tham chiếu sai {record['id']}: {label}")
                spans.append((start, end, kind))
                previous = end
            result.append(Example(record["id"], text, tuple(spans), record["ma_ca"], record["muc_do"]))
    if not result:
        raise ValueError(f"Tập {split} rỗng")
    return result


def vocabulary(examples: list[Example]) -> dict[str, int]:
    chars = Counter(char for example in examples for char in example.text)
    ordered = sorted(chars, key=lambda char: (-chars[char], char))
    return {char: index for index, char in enumerate(ordered, 2)}


def bio_ids(example: Example) -> array:
    result = array("B", [0]) * len(example.text)
    for start, end, kind in example.spans:
        result[start] = TAG_ID[f"B-{kind}"]
        result[start + 1:end] = array("B", [TAG_ID[f"I-{kind}"]]) * (end - start - 1)
    return result


def prepare(examples, char_vocab, pho_input=None) -> Corpus:
    encodings = []
    for example in examples:
        chars = encode_chars(example.text, char_vocab)
        encoded = Encoding(chars, bio_ids(example))
        if pho_input is not None:
            encoded.token_ids, encoded.char_to_token, encoded.token_position = pho_input.encode(example.text)
        encodings.append(encoded)
    return Corpus(examples, encodings)


def batch_indices(corpus: Corpus, size: int, shuffle_seed: int | None):
    indices = list(range(len(corpus.examples)))
    if shuffle_seed is None:
        yield from (indices[start:start + size] for start in range(0, len(indices), size))
        return
    rng = random.Random(shuffle_seed)
    rng.shuffle(indices)
    batches = []
    for start in range(0, len(indices), size * 20):
        pool = indices[start:start + size * 20]
        pool.sort(key=lambda index: len(corpus.encodings[index].char_ids))
        batches.extend(pool[offset:offset + size] for offset in range(0, len(pool), size))
    rng.shuffle(batches)
    yield from batches


def to_tensor(encoded, key, padding=0):
    return pad_sequence([torch.tensor(getattr(item, key), dtype=torch.long) for item in encoded],
                        batch_first=True, padding_value=padding)


def collate(corpus: Corpus, indices: list[int], device: torch.device):
    encoded = [corpus.encodings[index] for index in indices]
    char_ids = to_tensor(encoded, "char_ids")
    inputs = {"char_ids": char_ids, "char_mask": char_ids.ne(0)}
    if encoded[0].token_ids is not None:
        token_ids = to_tensor(encoded, "token_ids", padding=1)
        lengths = torch.tensor([len(item.token_ids) for item in encoded])
        inputs.update(token_ids=token_ids, attention_mask=torch.arange(token_ids.shape[1])[None, :] < lengths[:, None],
                      char_to_token=to_tensor(encoded, "char_to_token"), token_position=to_tensor(encoded, "token_position"))
    return {key: value.to(device) for key, value in inputs.items()}, to_tensor(encoded, "tags").to(device)
