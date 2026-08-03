import json
from pathlib import Path

import pandas as pd

from utils.core import compare_coders, ensure_item_ids, read_json, schema_errors
from utils.media import media_reference


def test_shipped_schema_is_valid():
    assert schema_errors(read_json()) == []


def test_schema_rejects_duplicate_field_ids():
    schema = read_json()
    schema["fields"].append(dict(schema["fields"][0]))
    assert any("重复" in error for error in schema_errors(schema))


def test_schema_rejects_empty_controlled_options():
    schema = read_json()
    controlled = next(field for field in schema["fields"] if field["field_type"] == "controlled_single")
    controlled["full_value_list"] = []
    assert any("没有有效选项" in error for error in schema_errors(schema))


def test_stable_ids_survive_row_reordering():
    frame = pd.DataFrame([
        {"Scene": "A", "Speaker": "S1", "Target": "T", "ST naming instance": "x"},
        {"Scene": "B", "Speaker": "S2", "Target": "T", "ST naming instance": "y"},
    ])
    first = ensure_item_ids(frame)
    second = ensure_item_ids(frame.iloc[::-1].reset_index(drop=True))
    assert set(first["item_id"]) == set(second["item_id"])


def test_reliability_comparison_and_disagreement_list():
    left = pd.DataFrame({"item_id": ["1", "2"], "field": ["A", "B"]})
    right = pd.DataFrame({"item_id": ["1", "2"], "field": ["A", "C"]})
    summary, disagreements = compare_coders(left, right, ["field"])
    assert summary.loc[0, "percent_agreement"] == 0.5
    assert disagreements.to_dict("records") == [{"item_id": "2", "field": "field", "coder_1": "B", "coder_2": "C"}]


def test_media_reference_prefers_canonical_columns():
    row = pd.Series({"video_url": "https://example.org/clip.mp4", "Video URL": "old.mp4"})
    assert media_reference(row, "video") == "https://example.org/clip.mp4"
    assert media_reference(pd.Series({"praat_image_url": "praat/item-1.png"}), "praat") == "praat/item-1.png"
