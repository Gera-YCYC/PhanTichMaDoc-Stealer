"""Regressions in syntax labels, split ownership, and held-out training isolation."""
import copy

import pytest

from training import call_ranking as study
from training.build_web_dataset import check_sources, split_assignments


@pytest.mark.parametrize("lang,source,expected", [
    ("python", b"def stamp(): pass\ndef draw(obj):\n    return (obj\n      .stamp())\n# stamp\n", [4]),
    ("csharp", b"class A {\n void Stamp() {}\n void Draw(A item){\n item?.Stamp();\n item.Stamp();\n }\n}", [4,5]),
    ("csharp", b"class A {\n void Stamp<T>() {}\n void Draw(){ Stamp<int>(); }\n}", [3]),
    ("python", b"def stamp(): pass\ns='stamp()'\nother_stamp()\n", []),
])
def test_only_the_exact_callee_line_is_positive(lang, source, expected):
    group, = [g for g in study.extract(source, lang) if g["query"].lower()=="stamp"]
    assert [r[0] for r in group["rows"] if r[1]] == expected


def test_new_reviews_cannot_change_a_split_or_share_output_between_partitions():
    rows = [{"sample_sha256":"a"*64, "split":"test","output_sha256":"1"*64}]
    assert split_assignments(rows, {"b"*64:"validation"}) == {"a"*64:"test","b"*64:"validation"}
    with pytest.raises(ValueError):
        split_assignments(rows, {"a"*64:"train"})
    with pytest.raises(ValueError):
        check_sources(rows + [{"sample_sha256":"b"*64,"split":"train","output_sha256":"1"*64}])


def test_changing_all_new_test_labels_cannot_update_weights_or_training_loss():
    frozen = study.read(study.DATA)
    edited = copy.deepcopy(frozen)
    for spec in study.read(study.PLAN)["sources"]:
        if spec["split"] != "test":
            continue
        for group in edited["groups"][spec["id"]]:
            for row in group["rows"]:
                row[1] = 1 - row[1]
    observed = study.experiment(edited)
    original = study.experiment(frozen)
    assert observed["candidate"] == original["candidate"]
    assert observed["train_loss"] == original["train_loss"]
    assert observed["clean_test"] != original["clean_test"]
