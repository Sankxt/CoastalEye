import csv
import io

import pytest
from PIL import Image

from scripts.prepare_image_dataset import prepare_dataset


def image_bytes(color: tuple[int, int, int]) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (4, 4), color).save(output, format="JPEG")
    return output.getvalue()


def test_identical_images_stay_in_the_same_deterministic_split(tmp_path):
    root = tmp_path / "images"
    first = root / "flood" / "first.jpg"
    duplicate = root / "flood" / "duplicate.jpg"
    distinct = root / "flood" / "distinct.jpg"
    first.parent.mkdir(parents=True)
    first.write_bytes(image_bytes((10, 20, 30)))
    duplicate.write_bytes(first.read_bytes())
    distinct.write_bytes(image_bytes((40, 50, 60)))

    manifest_path = tmp_path / "manifest.csv"
    first_run = prepare_dataset(root, manifest_path, seed=7)
    second_run = prepare_dataset(root, manifest_path, seed=7)
    rows_by_path = {row["relative_path"]: row for row in first_run}

    assert first_run == second_run
    assert rows_by_path["flood/first.jpg"]["sha256"] == rows_by_path["flood/duplicate.jpg"]["sha256"]
    assert rows_by_path["flood/first.jpg"]["split"] == rows_by_path["flood/duplicate.jpg"]["split"]
    with manifest_path.open(newline="", encoding="utf-8") as manifest:
        assert len(list(csv.DictReader(manifest))) == 3


def test_identical_content_with_conflicting_labels_is_rejected(tmp_path):
    root = tmp_path / "images"
    first = root / "flood" / "flood.jpg"
    mislabeled = root / "waves" / "waves.jpg"
    first.parent.mkdir(parents=True)
    mislabeled.parent.mkdir(parents=True)
    first.write_bytes(image_bytes((10, 20, 30)))
    mislabeled.write_bytes(first.read_bytes())

    with pytest.raises(ValueError, match="conflicting class labels"):
        prepare_dataset(root, tmp_path / "manifest.csv")
