import argparse
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


BUNDLES = {
    "colab-tagging": ("nlp-dia-chi-phat-trien-3fold.zip", "gan_nhan"),
    "colab-admin-scoring": ("nlp-cham-hanh-chinh-cv-v2.zip", "cham_hanh_chinh"),
    "kaggle-tagging": ("kaggle-gan-nhan-phat-trien.zip", "gan_nhan"),
}


def bundle_entries(root, profile, module):
    source = root / "src"
    for folder in (source, root / "training" / module):
        for path in sorted(folder.rglob("*.py")):
            yield path, path.relative_to(root).as_posix()
    package = root / "training" / "__init__.py"
    yield package, package.relative_to(root).as_posix()

    data = root / "data"
    recovery = data / "du_lieu_khoi_phuc"
    if module == "gan_nhan":
        requirements = root / "notebooks" / "kaggle" / "requirements-phobert.txt"
        yield requirements, requirements.name
        input_dir = recovery / ("kfold" if profile == "colab-tagging" else "bo_du_lieu") / "phat_trien"
        splits = ("fold_1", "fold_2", "fold_3", "test") if profile == "colab-tagging" else ("train", "dev", "test")
        for split in splits:
            filename = f"{split}.jsonl.gz"
            yield input_dir / filename, f"data/phat_trien/{filename}"
    else:
        paths = list((data / "goc" / "danh_muc_hanh_chinh").glob("*.json"))
        paths.extend((recovery / "cham_hanh_chinh").rglob("fold_*.jsonl.gz"))
        if len(paths) != 17:
            raise ValueError("Cần hai danh mục và 15 tệp dữ liệu fold cho bộ chấm")
        for path in sorted(paths):
            yield path, path.relative_to(root).as_posix()


def create(root, output, profile):
    name, module = BUNDLES[profile]
    output.mkdir(parents=True, exist_ok=True)
    path = output / name
    checksum = path.with_suffix(".sha256")
    if path.exists() or checksum.exists():
        raise FileExistsError(f"Gói hoặc tệp SHA-256 đã có: {path}")
    with TemporaryDirectory(prefix=".dong-goi-", dir=output) as scratch:
        draft = Path(scratch) / name
        with ZipFile(draft, "w", compression=ZIP_DEFLATED, compresslevel=3) as archive:
            for source, target in bundle_entries(root, profile, module):
                archive.write(source, target)
        with draft.open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        marker = draft.with_suffix(".sha256")
        marker.write_text(digest + "\n", encoding="ascii")
        draft.rename(path)
        marker.rename(checksum)
    print(path)
    print(checksum)


def main():
    parser = argparse.ArgumentParser(description="Đóng mã và dữ liệu cho notebook huấn luyện")
    parser.add_argument("profile", choices=BUNDLES)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    create(Path(__file__).resolve().parents[1], args.out, args.profile)


if __name__ == "__main__":
    main()
