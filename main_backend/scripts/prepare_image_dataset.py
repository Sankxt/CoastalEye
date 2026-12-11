import argparse
import csv
import hashlib
import math
from pathlib import Path

from PIL import Image, UnidentifiedImageError


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as image_file:
        for chunk in iter(lambda: image_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _split_for_group(
    image_hash: str,
    seed: int,
    train_ratio: float,
    validation_ratio: float,
) -> str:
    group_seed = hashlib.sha256(f"{seed}:{image_hash}".encode("utf-8")).digest()
    value = int.from_bytes(group_seed[:8], "big") / 2**64
    if value < train_ratio:
        return "train"
    if value < train_ratio + validation_ratio:
        return "validation"
    return "test"


def prepare_dataset(
    image_root: Path,
    output_csv: Path,
    *,
    seed: int = 42,
    train_ratio: float = 0.7,
    validation_ratio: float = 0.15,
    test_ratio: float = 0.15,
) -> list[dict[str, str]]:
    ratios = (train_ratio, validation_ratio, test_ratio)
    if any(ratio <= 0 or ratio >= 1 for ratio in ratios):
        raise ValueError("Each split ratio must be greater than 0 and less than 1.")
    if not math.isclose(sum(ratios), 1.0, abs_tol=1e-9):
        raise ValueError("Train, validation, and test ratios must sum to 1.")
    if not image_root.is_dir():
        raise ValueError(f"Image directory does not exist: {image_root}")

    image_paths = sorted(
        (
            path
            for path in image_root.rglob("*")
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ),
        key=lambda path: path.relative_to(image_root).as_posix(),
    )
    if not image_paths:
        raise ValueError(f"No supported images found in {image_root}")

    groups: dict[str, list[tuple[Path, str]]] = {}
    labels_by_hash: dict[str, str] = {}
    for path in image_paths:
        relative_path = path.relative_to(image_root)
        if len(relative_path.parts) < 2:
            raise ValueError(
                f"Expected images under a class folder, got: {relative_path}"
            )
        label = relative_path.parts[0]
        try:
            with Image.open(path) as image:
                image.verify()
        except (OSError, UnidentifiedImageError) as error:
            raise ValueError(f"Invalid image {relative_path}: {error}") from error

        image_hash = _hash_file(path)
        previous_label = labels_by_hash.setdefault(image_hash, label)
        if previous_label != label:
            raise ValueError(
                "Identical image content has conflicting class labels: "
                f"{previous_label!r} and {label!r} ({relative_path})"
            )
        groups.setdefault(image_hash, []).append((path, label))

    rows: list[dict[str, str]] = []
    for image_hash, grouped_paths in groups.items():
        split = _split_for_group(
            image_hash,
            seed,
            train_ratio,
            validation_ratio,
        )
        for path, label in grouped_paths:
            rows.append(
                {
                    "relative_path": path.relative_to(image_root).as_posix(),
                    "label": label,
                    "sha256": image_hash,
                    "split": split,
                }
            )
    rows.sort(key=lambda row: row["relative_path"])

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as manifest:
        writer = csv.DictWriter(
            manifest,
            fieldnames=("relative_path", "label", "sha256", "split"),
        )
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Create a deterministic image manifest, keeping exact duplicate "
            "files in the same split."
        )
    )
    parser.add_argument("image_root", type=Path)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--train-ratio", type=float, default=0.7)
    parser.add_argument("--validation-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    args = parser.parse_args()

    rows = prepare_dataset(
        args.image_root,
        args.output_csv,
        seed=args.seed,
        train_ratio=args.train_ratio,
        validation_ratio=args.validation_ratio,
        test_ratio=args.test_ratio,
    )
    print(f"Wrote {len(rows)} image rows to {args.output_csv}")


if __name__ == "__main__":
    main()
