import streamlit as st

from utils.core import annotations_frame, csv_bytes, fields_by_level, fields_for_mode
from utils.media import render_media_evidence, render_media_upload_controls
from utils.ui import SOURCE_COLUMNS, field_widget, first_value, source_card


st.title("逐条标注")
items = st.session_state["items"]
if items.empty:
    st.warning("请先在“数据”页载入语料。")
    st.stop()

role, mode, actor = st.session_state["role"], st.session_state["mode"], st.session_state["actor_id"]
if role == "Reviewer":
    st.info("Reviewer 请转到“审核”页；此页用于 Coder 初标和 Researcher 复核性编码。")

count = len(items)
st.session_state["current_item"] = min(max(int(st.session_state["current_item"]), 0), count - 1)
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom"):
    if st.button("上一条", disabled=st.session_state["current_item"] == 0, icon=":material/arrow_back:"):
        st.session_state["current_item"] -= 1
        st.rerun()
    selected = st.selectbox(
        "选择条目",
        range(count),
        index=st.session_state["current_item"],
        format_func=lambda idx: f"{idx + 1}/{count} · {items.iloc[idx]['item_id']}",
        key="coding_item_selector",
    )
    st.session_state["current_item"] = selected
    if st.button("下一条", disabled=st.session_state["current_item"] == count - 1, icon=":material/arrow_forward:"):
        st.session_state["current_item"] += 1
        st.rerun()

row = items.iloc[st.session_state["current_item"]]
item_id = str(row["item_id"])
source_card(row)
st.subheader("音画证据")
render_media_evidence(row, item_id)
with st.expander("上传或替换当前条目的音画证据", icon=":material/upload:"):
    render_media_upload_controls(item_id)
    st.caption("直接上传只在本次浏览器会话内有效；长期共享请到“音画证据”页保存 URL 或项目路径。")
annotation_key = f"{actor}::{item_id}"
source_defaults = {
    "scene_label": first_value(row, SOURCE_COLUMNS["场景"]),
    "speaker": first_value(row, SOURCE_COLUMNS["说话者"]),
    "target": first_value(row, SOURCE_COLUMNS["指称对象"]),
    "st_host_utterance": first_value(row, SOURCE_COLUMNS["ST host utterance / context"]),
    "tt_host_utterance": first_value(row, SOURCE_COLUMNS["TT host utterance"]),
    "st_naming_expression": first_value(row, SOURCE_COLUMNS["ST naming expression"]),
    "tt_naming_expression": first_value(row, SOURCE_COLUMNS["TT naming expression"]),
}
source_defaults = {key: ("" if value == "—" else value) for key, value in source_defaults.items()}
existing = {**source_defaults, **st.session_state["annotations"].get(annotation_key, {})}
fields = fields_for_mode(st.session_state["schema"], mode, role)

st.subheader("编码表")
st.caption("将鼠标停在字段右侧帮助图标，可查看字段定义、应填写的内容和示例。星号表示 Full corpus 必填。")
with st.form(f"coding_form__{actor}__{item_id}"):
    values = {}
    for level, level_fields in fields_by_level(fields).items():
        expanded = level.startswith(("L1", "L2"))
        with st.expander(level, expanded=expanded, icon=":material/layers:"):
            columns = st.columns(2)
            for index, field in enumerate(level_fields):
                with columns[index % 2]:
                    values[field["id"]] = field_widget(field, existing, f"ann__{actor}__{item_id}")
    saved = st.form_submit_button("保存本条标注", type="primary", icon=":material/save:")

if saved:
    st.session_state["annotations"][annotation_key] = {
        "item_id": item_id,
        "coder_id": actor,
        "codebook_version": st.session_state["schema"]["schema_version"],
        **values,
    }
    st.success(f"已在本次会话中保存 {item_id}。请定期下载 CSV。")

all_annotations = annotations_frame(st.session_state["annotations"])
mine = all_annotations[all_annotations["coder_id"].astype(str) == actor] if not all_annotations.empty else all_annotations
if not mine.empty:
    st.download_button("下载我的标注 CSV", csv_bytes(mine), f"{actor}_annotations.csv", "text/csv", icon=":material/download:")
