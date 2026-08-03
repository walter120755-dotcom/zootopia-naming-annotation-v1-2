from __future__ import annotations

from typing import Any

import streamlit as st

from utils.core import parse_multi


SOURCE_COLUMNS = {
    "场景": ["Scene", "Scene Label", "Scene / speaker-target"],
    "说话者": ["Speaker"],
    "指称对象": ["Target"],
    "ST naming expression": ["ST Naming Expression", "ST naming instance", "ST naming practice"],
    "TT naming expression": ["TT Naming Expression", "TT rendering", "TT Rendering"],
    "ST host utterance / context": ["ST Host Utterance", "Local context / source line"],
    "TT host utterance": ["TT Host Utterance"],
}


def first_value(row, names: list[str]) -> str:
    for name in names:
        value = str(row.get(name, "")).strip()
        if value:
            return value
    return "—"


def source_card(row) -> None:
    st.subheader("当前命名事件")
    with st.container(border=True):
        with st.container(horizontal=True, horizontal_alignment="distribute"):
            st.badge(f"ID: {row.get('item_id', '—')}", color="blue")
            st.caption(f"场景：{first_value(row, SOURCE_COLUMNS['场景'])}")
            st.caption(f"说话者 → 对象：{first_value(row, SOURCE_COLUMNS['说话者'])} → {first_value(row, SOURCE_COLUMNS['指称对象'])}")
        cols = st.columns(2)
        with cols[0].container(border=True, height="stretch"):
            st.caption("ST naming expression")
            st.write(first_value(row, SOURCE_COLUMNS["ST naming expression"]))
            st.caption("ST host utterance / context")
            st.write(first_value(row, SOURCE_COLUMNS["ST host utterance / context"]))
        with cols[1].container(border=True, height="stretch"):
            st.caption("TT naming expression")
            st.write(first_value(row, SOURCE_COLUMNS["TT naming expression"]))
            st.caption("TT host utterance")
            st.write(first_value(row, SOURCE_COLUMNS["TT host utterance"]))


def field_help(field: dict[str, Any]) -> str:
    standard = st.session_state.get("annotation_standard", {})
    standard_fields = {
        item["id"]: item
        for level in standard.get("levels", [])
        for item in level.get("fields", [])
    }
    entry = standard_fields.get(field["id"], {})
    definition = entry.get("definition_zh") or field.get("definition", "")
    fill = entry.get("fill_zh") or "填写与定义相符的值。"
    example = entry.get("example") or field.get("positive_example", "") or "无"
    return f"定义：{definition}\n\n填写：{fill}\n\n示例：{example}"


def field_widget(field: dict[str, Any], existing: dict[str, Any], key_prefix: str):
    field_id = field["id"]
    key = f"{key_prefix}__{field_id}"
    label = field["display_name"] + (" *" if field.get("required_for_full_corpus") else "")
    field_type = field["field_type"]
    current = existing.get(field_id, []) if field_type == "controlled_multi" else existing.get(field_id, "")
    options = field.get("full_value_list", [])
    if field_type == "controlled_single":
        choices = [""] + options
        index = choices.index(current) if current in choices else 0
        return st.selectbox(label, choices, index=index, help=field_help(field), key=key)
    if field_type == "controlled_multi":
        default = [value for value in parse_multi(current) if value in options]
        return st.multiselect(label, options, default=default, help=field_help(field), key=key)
    if field_type in {"long_text"}:
        return st.text_area(label, value=str(current), height=100, help=field_help(field), key=key)
    return st.text_input(label, value=str(current), help=field_help(field), key=key)


def field_card(field: dict[str, Any]) -> None:
    provenance = field.get("provenance_class", "unknown")
    color = {"source-derived": "green", "adapted": "blue", "data-driven": "orange", "project-governance": "gray"}.get(provenance, "gray")
    with st.container(border=True):
        with st.container(horizontal=True):
            st.subheader(field["display_name"])
            st.badge(provenance, color=color)
            st.badge(field["analytical_level"].split(maxsplit=1)[0], color="gray")
        st.write(field["definition"])
        if field.get("full_value_list"):
            st.markdown("**值域：** " + " · ".join(field["full_value_list"]))
        with st.expander("判定规则、示例与理论来源", icon=":material/menu_book:"):
            st.markdown(f"**判定规则：** {field['decision_rule']}")
            st.markdown(f"**正例：** {field['positive_example']}")
            st.markdown(f"**边界案例：** {field['boundary_case']}")
            st.markdown(f"**理论依据：** {field['theoretical_basis']}")
