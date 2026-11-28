from dataclasses import dataclass
import gzip
import json

import torch

from chuan_hoa_dia_chi.catalog import LEVELS as MODELS, group_children, group_path, load_routes
from chuan_hoa_dia_chi.khoi_phuc.cham_hanh_chinh.encoding import encode_texts, normalize


FOLDS = ("fold_1", "fold_2", "fold_3")


@dataclass(frozen=True)
class Catalog:
    names: list
    children: list
    parent_id: dict
    target_id: dict


def load_catalogs(data):
    groups = group_children(load_routes(data))

    catalogs = {}
    for era, levels in MODELS.items():
        for level in levels:
            model = era, level
            parents = sorted(parent for e, l, parent in groups if (e, l) == model)
            names, children, targets = [], [], {}
            for parent in parents:
                candidates = groups[era, level, parent]
                children.append(list(range(len(names), len(names) + len(candidates))))
                for position, unit in enumerate(candidates):
                    names.append(normalize(unit.full))
                    targets[parent, unit.code] = position
            catalogs[model] = Catalog(names, children, {parent: i for i, parent in enumerate(parents)}, targets)
    return catalogs


@dataclass(frozen=True)
class Sample:
    text: str
    parent: int
    target: int
    case: int

    @property
    def key(self):
        return self.parent, self.text


def read_fold(dataset, era, level, fold, catalog, limit):
    path = dataset / group_path(era, level) / f"{fold}.jsonl.gz"
    samples = []
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if (row["moc"], row["cap_hanh_chinh"], row["tap"]) != (era, level, fold):
                raise ValueError(f"Sai cây, cấp hoặc fold trong {path}: {row['id']}")
            parent = row["ma_cha"]
            samples.append(Sample(normalize(row["text"]), catalog.parent_id[parent],
                                  catalog.target_id[parent, row["ma"]], int(row["ma_ca"])))
            if limit and len(samples) >= limit:
                break
    if not samples:
        raise ValueError(f"Tập rỗng: {path}")
    return samples


@dataclass(frozen=True)
class EncodedFold:
    queries: torch.Tensor
    parents: torch.Tensor
    targets: torch.Tensor


def encode_fold(samples, alphabet, device):
    return EncodedFold(
        encode_texts([sample.text for sample in samples], alphabet).to(device),
        torch.tensor([sample.parent for sample in samples], device=device),
        torch.tensor([sample.target for sample in samples], device=device),
    )
