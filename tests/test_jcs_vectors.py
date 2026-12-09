import json
from pathlib import Path

from delegate.strict_json import loads_strict_json


ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "schemas/pebc/v0.1.0/jcs-vectors.json"


def test_jcs_vector_corpus_is_valid_strict_json_and_has_unique_ids():
    document = json.loads(VECTORS.read_text(encoding="utf-8"))
    vectors = document["vectors"]
    assert vectors
    ids = [vector["id"] for vector in vectors]
    assert len(ids) == len(set(ids))
    for vector in vectors:
        assert isinstance(vector["input"], str)
        assert isinstance(vector["expected_canonical"], str)
        loads_strict_json(vector["input"].encode("utf-8"))


def test_order_permutations_have_identical_expected_canonical_bytes():
    document = json.loads(VECTORS.read_text(encoding="utf-8"))
    vectors = {item["id"]: item for item in document["vectors"]}
    left = vectors["PEBC-member-order-permutation-A"]["expected_canonical"]
    right = vectors["PEBC-member-order-permutation-B"]["expected_canonical"]
    assert left.encode("utf-8") == right.encode("utf-8")
