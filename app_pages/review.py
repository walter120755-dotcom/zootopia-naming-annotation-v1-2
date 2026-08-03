import pandas as pd
import streamlit as st

from utils.core import annotations_frame, csv_bytes
from utils.ui import source_card


st.title("审核工作台")
st.caption("Reviewer 检查证据链与规则一致性；Return 退回可修正问题，Escalate 提交研究者裁决。")

uploaded = st.file_uploader("可选：上传 Coder 导出的 CSV", type=["csv"], key="review_upload")
if uploaded:
    annotations = pd.read_csv(uploaded, dtype=str).fillna("")
else:
    annotations = annotations_frame(st.session_state["annotations"])

if annotations.empty:
    st.warning("尚无可审核的标注记录。可先完成初标，或上传 Coder CSV。")
    st.stop()

if "item_id" not in annotations:
    st.error("审核文件缺少 item_id。")
    st.stop()

items = st.session_state["items"].set_index("item_id", drop=False)
index = st.selectbox(
    "选择审核记录",
    range(len(annotations)),
    format_func=lambda idx: f"{idx + 1}/{len(annotations)} · {annotations.iloc[idx]['item_id']} · {annotations.iloc[idx].get('coder_id', 'unknown')}",
)
record = annotations.iloc[index]
item_id = str(record["item_id"])
if item_id in items.index:
    source_card(items.loc[item_id])
else:
    st.warning("当前 items 数据中找不到此 item_id；仍可审核编码结果。")

st.subheader("Coder 输出")
visible = pd.DataFrame({"field": record.index, "value": record.values})
visible = visible[visible["value"].astype(str).str.strip().ne("")]
st.dataframe(visible, hide_index=True)

review_key = f"{record.get('coder_id', 'unknown')}::{item_id}"
existing = st.session_state["reviews"].get(review_key, {})
with st.form(f"review_form__{review_key}"):
    decision = st.segmented_control(
        "审核决定",
        ["Approve", "Return", "Escalate"],
        default=existing.get("review_decision", "Approve"),
        key=f"decision__{review_key}",
    )
    flags = st.multiselect(
        "问题类型",
        ["Evidence mismatch", "Boundary violation", "Missing field", "Internal inconsistency", "Theory/source issue", "Low confidence", "Other"],
        default=existing.get("review_flags", []),
    )
    note = st.text_area("审核意见 / 修改指令", value=existing.get("review_note", ""), height=120)
    adjudicated_value = st.text_area("裁决值（仅 Escalate 后由 Researcher 填写）", value=existing.get("adjudicated_value", ""), height=80)
    submitted = st.form_submit_button("保存审核记录", type="primary", icon=":material/fact_check:")

if submitted:
    st.session_state["reviews"][review_key] = {
        "item_id": item_id,
        "coder_id": record.get("coder_id", "unknown"),
        "reviewer_id": st.session_state["actor_id"],
        "review_decision": decision,
        "review_flags": flags,
        "review_note": note,
        "adjudicated_value": adjudicated_value,
        "codebook_version": st.session_state["schema"]["schema_version"],
    }
    st.success(f"已保存审核决定：{decision}。")

reviews = annotations_frame(st.session_state["reviews"])
if not reviews.empty:
    st.download_button("下载审核记录 CSV", csv_bytes(reviews), "review_records.csv", "text/csv", icon=":material/download:")

with st.expander("Reviewer 的职责边界", icon=":material/policy:"):
    st.markdown("- 抽查原始音画与 ST/TT 证据；检查 naming expression 与 co-text 是否混写。\n- 检查字段间逻辑（type → technique/relation → outcome）而不是按个人偏好改写。\n- 可修正的问题用 Return，理论或证据无法解决的分歧用 Escalate。\n- Reviewer 不应看到另一位 Coder 的答案后再进行所谓‘独立二次编码’。")
