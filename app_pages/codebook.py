import json

import streamlit as st

from utils.core import field_map, json_bytes, schema_errors
from utils.ui import field_card


st.title("Codebook 查看与治理")
schema = st.session_state["schema"]
errors = schema_errors(schema)
if errors:
    st.error("当前 codebook 无效。")
    st.code("\n".join(errors))
else:
    st.success(f"验证通过：{len(schema['fields'])} 个字段，未发现重复键或空受控值域。")

query = st.text_input("搜索字段、定义或理论来源", placeholder="例如 Culpeper / cue / synchrony")
provenance = st.multiselect("来源性质", list(schema["provenance_classes"]), default=list(schema["provenance_classes"]))
filtered = [
    field for field in schema["fields"]
    if field.get("provenance_class") in provenance
    and query.lower() in " ".join(str(field.get(key, "")) for key in ("id", "display_name", "definition", "theoretical_basis")).lower()
]
st.caption(f"显示 {len(filtered)} / {len(schema['fields'])} 个字段。")
for field in filtered:
    field_card(field)

st.subheader("导入、导出与单字段编辑")
uploaded = st.file_uploader("导入 codebook JSON", type=["json"], key="schema_upload")
if uploaded:
    try:
        candidate = json.load(uploaded)
        candidate_errors = schema_errors(candidate)
        if candidate_errors:
            st.error("导入文件未通过验证。")
            st.code("\n".join(candidate_errors))
        elif st.button("应用到当前会话", type="primary"):
            st.session_state["schema"] = candidate
            st.success("Codebook 已载入当前会话。")
            st.rerun()
    except Exception as exc:
        st.error(f"JSON 读取失败：{exc}")

if st.session_state["role"] == "Researcher":
    ids = [field["id"] for field in schema["fields"]]
    selected = st.selectbox("选择要编辑的字段", ids)
    current = field_map(schema)[selected]
    with st.form(f"edit_schema__{selected}"):
        definition = st.text_area("Definition", value=current["definition"], height=90)
        values = st.text_area("Value list（每行一个）", value="\n".join(current["full_value_list"]), height=130)
        rule = st.text_area("Decision rule", value=current["decision_rule"], height=100)
        example = st.text_area("Positive example", value=current["positive_example"], height=80)
        boundary = st.text_area("Boundary case", value=current["boundary_case"], height=80)
        theory = st.text_area("Theoretical basis", value=current["theoretical_basis"], height=110)
        apply_edit = st.form_submit_button("应用编辑并重新验证", type="primary")
    if apply_edit:
        replacement = {**current, "definition": definition, "full_value_list": [v.strip() for v in values.splitlines() if v.strip()], "decision_rule": rule, "positive_example": example, "boundary_case": boundary, "theoretical_basis": theory}
        candidate = {**schema, "fields": [replacement if field["id"] == selected else field for field in schema["fields"]]}
        candidate_errors = schema_errors(candidate)
        if candidate_errors:
            st.error("编辑未应用，因为验证失败。")
            st.code("\n".join(candidate_errors))
        else:
            st.session_state["schema"] = candidate
            st.success("编辑已应用到当前会话；请下载 JSON 保存。")
            st.rerun()
else:
    st.caption("只有 Researcher 角色显示编辑表单；所有角色都可查看和导出。")

st.download_button("下载当前 codebook JSON", json_bytes(st.session_state["schema"]), "codebook_schema.json", "application/json", icon=":material/download:")

with st.expander("标签来源状态说明", icon=":material/source:"):
    for key, value in schema["provenance_classes"].items():
        st.markdown(f"**{key}** — {value}")
    st.markdown("**特别说明：** Characterization Cue 的上位框架来自 Culpeper（2001），破折号后的操作性子类为本项目适配；Narrative Character Arc 是本项目 narrative thread，不是外部现成分类法。")
