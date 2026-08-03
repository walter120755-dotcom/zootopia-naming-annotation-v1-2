from __future__ import annotations

import hashlib
import io
import json
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "codebook_schema.json"
SAMPLE_PATH = ROOT / "data" / "sample_items.csv"
STANDARD_PATH = ROOT / "data" / "annotation_standard_zh.json"


def read_json(path: Path = SCHEMA_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_annotation_standard(path: Path = STANDARD_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def schema_errors(schema: Any) -> list[str]:
    if not isinstance(schema, dict):
        return ["Codebook 顶层必须是 JSON object。"]
    errors: list[str] = []
    fields = schema.get("fields")
    if not isinstance(fields, list) or not fields:
        return ["fields 必须是非空 list。"]
    required = schema.get("field_contract", {}).get("required_properties", [])
    pattern = re.compile(schema.get("field_contract", {}).get("id_pattern", r"^[a-z][a-z0-9_]*$"))
    seen: set[str] = set()
    for index, field in enumerate(fields, start=1):
        if not isinstance(field, dict):
            errors.append(f"第 {index} 个字段不是 object。")
            continue
        field_id = str(field.get("id", "")).strip()
        if not field_id:
            errors.append(f"第 {index} 个字段缺少 id。")
        elif field_id in seen:
            errors.append(f"字段 id 重复：{field_id}。")
        elif not pattern.fullmatch(field_id):
            errors.append(f"字段 id 不符合命名规则：{field_id}。")
        seen.add(field_id)
        missing = [key for key in required if key not in field]
        if missing:
            errors.append(f"{field_id or index} 缺少：{', '.join(missing)}。")
        field_type = field.get("field_type")
        values = field.get("full_value_list", [])
        if field_type in {"controlled_single", "controlled_multi"}:
            if not isinstance(values, list) or not [v for v in values if str(v).strip()]:
                errors.append(f"{field_id} 是受控字段，但没有有效选项。")
            elif len({str(v).strip() for v in values}) != len(values):
                errors.append(f"{field_id} 的选项存在重复值。")
        if field.get("provenance_class") not in schema.get("provenance_classes", {}):
            errors.append(f"{field_id} 的 provenance_class 无效或缺失。")
        if not str(field.get("theoretical_basis", "")).strip():
            errors.append(f"{field_id} 缺少 theoretical_basis。")
    return errors


def field_map(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {field["id"]: field for field in schema["fields"]}


def level_code(field: dict[str, Any]) -> str:
    return str(field.get("analytical_level", "L9")).split(maxsplit=1)[0]


def fields_for_mode(schema: dict[str, Any], mode: str, role: str) -> list[dict[str, Any]]:
    flag = "required_for_close_analysis" if mode == "Close analysis" else "required_for_full_corpus"
    fields = [field for field in schema["fields"] if field.get(flag, False)]
    if role == "Coder":
        fields = [
            field for field in fields
            if field.get("entry_role") not in {"researcher_interpretive", "validation_metadata"}
            and field["id"] not in {"item_id", "coder_id", "codebook_version"}
        ]
    elif role == "Reviewer":
        fields = [field for field in fields if level_code(field) == "L7"]
    return fields


def fields_by_level(fields: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for field in fields:
        grouped.setdefault(field["analytical_level"], []).append(field)
    return grouped


def stable_item_id(row: pd.Series, ordinal: int = 0) -> str:
    for candidate in ("item_id", "Item ID", "No.", "No", "ID"):
        value = str(row.get(candidate, "")).strip()
        if value:
            return value
    parts = [
        str(row.get(key, "")).strip()
        for key in ("Scene", "Speaker", "Target", "ST naming instance", "ST Naming Expression", "TT rendering")
    ]
    digest = hashlib.sha256("\u241f".join(parts).encode("utf-8")).hexdigest()[:12]
    return f"ZN-{digest}"


def ensure_item_ids(df: pd.DataFrame) -> pd.DataFrame:
    clean = df.fillna("").astype(str).copy()
    ids = [stable_item_id(row, idx) for idx, (_, row) in enumerate(clean.iterrows())]
    if len(set(ids)) != len(ids):
        counts: dict[str, int] = {}
        unique_ids = []
        for value in ids:
            counts[value] = counts.get(value, 0) + 1
            unique_ids.append(value if counts[value] == 1 else f"{value}-{counts[value]}")
        ids = unique_ids
    clean.insert(0, "item_id", ids) if "item_id" not in clean else clean.__setitem__("item_id", ids)
    return clean


def read_sample_items() -> pd.DataFrame:
    return ensure_item_ids(pd.read_csv(SAMPLE_PATH, dtype=str).fillna(""))


def workbook_sheets(data: bytes, filename: str) -> list[str]:
    if filename.lower().endswith((".xlsx", ".xls")):
        return pd.ExcelFile(io.BytesIO(data)).sheet_names
    return []


def preferred_sheet(sheets: list[str]) -> str:
    for candidate in ("Detailed_Annotation", "FiveCol_Annotation"):
        if candidate in sheets:
            return candidate
    meaningful = [s for s in sheets if s.lower() not in {"readme", "summary", "tag_guide"}]
    return meaningful[0] if meaningful else sheets[0]


def read_table(data: bytes, filename: str, sheet_name: str | None = None) -> pd.DataFrame:
    stream = io.BytesIO(data)
    if filename.lower().endswith(".csv"):
        return ensure_item_ids(pd.read_csv(stream, dtype=str).fillna(""))
    if filename.lower().endswith((".xlsx", ".xls")):
        return ensure_item_ids(pd.read_excel(stream, sheet_name=sheet_name, dtype=str).fillna(""))
    raise ValueError("仅支持 CSV、XLSX 或 XLS。")


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8")


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def annotations_frame(annotations: dict[str, dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for annotation in annotations.values():
        rows.append({key: " | ".join(value) if isinstance(value, list) else value for key, value in annotation.items()})
    return pd.DataFrame(rows)


def parse_multi(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if value is None or not str(value).strip():
        return []
    return [item.strip() for item in re.split(r"\s*[|;]\s*", str(value)) if item.strip()]


def percent_agreement(a: pd.Series, b: pd.Series) -> float:
    valid = ~(a.isna() | b.isna())
    return math.nan if valid.sum() == 0 else float((a[valid].astype(str) == b[valid].astype(str)).mean())


def cohen_kappa(a: pd.Series, b: pd.Series) -> float:
    valid = ~(a.isna() | b.isna())
    left, right = a[valid].astype(str), b[valid].astype(str)
    if left.empty:
        return math.nan
    observed = float((left == right).mean())
    labels = set(left) | set(right)
    expected = sum(float(left.eq(label).mean() * right.eq(label).mean()) for label in labels)
    return math.nan if abs(1 - expected) < 1e-12 else (observed - expected) / (1 - expected)


def compare_coders(left: pd.DataFrame, right: pd.DataFrame, fields: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    id_col = next((name for name in ("item_id", "Item ID", "No.", "No", "ID") if name in left and name in right), None)
    if id_col is None:
        raise ValueError("两份文件需要相同的 item_id（或 No.）列。")
    merged = left.merge(right, on=id_col, suffixes=("_coder1", "_coder2"), how="inner")
    summary, disagreements = [], []
    for field in fields:
        a_col, b_col = f"{field}_coder1", f"{field}_coder2"
        if a_col not in merged or b_col not in merged:
            continue
        summary.append({
            "field": field,
            "n_compared": int((~(merged[a_col].isna() | merged[b_col].isna())).sum()),
            "percent_agreement": percent_agreement(merged[a_col], merged[b_col]),
            "cohen_kappa": cohen_kappa(merged[a_col], merged[b_col]),
        })
        mismatch = merged[a_col].astype(str) != merged[b_col].astype(str)
        for _, row in merged.loc[mismatch, [id_col, a_col, b_col]].iterrows():
            disagreements.append({"item_id": row[id_col], "field": field, "coder_1": row[a_col], "coder_2": row[b_col]})
    return pd.DataFrame(summary), pd.DataFrame(disagreements)
