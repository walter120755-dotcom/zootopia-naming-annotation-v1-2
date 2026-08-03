import json

import streamlit as st

from utils.core import csv_bytes, preferred_sheet, read_table, workbook_sheets


st.title("导入与检查语料")
st.caption("文件只进入当前浏览器会话；应用不会把数据永久写入服务器。")

uploaded = st.file_uploader("上传 CSV / XLSX / XLS", type=["csv", "xlsx", "xls"], key="items_upload")
if uploaded:
    data = uploaded.getvalue()
    sheets = workbook_sheets(data, uploaded.name)
    sheet = None
    if sheets:
        preferred = preferred_sheet(sheets)
        sheet = st.selectbox("选择工作表", sheets, index=sheets.index(preferred))
        st.caption(f"已优先建议：{preferred}")
    if st.button("载入当前文件", type="primary", icon=":material/upload:"):
        try:
            st.session_state["items"] = read_table(data, uploaded.name, sheet)
            st.session_state["current_item"] = 0
            st.success(f"已载入 {len(st.session_state['items'])} 条记录。")
        except Exception as exc:
            st.error(f"载入失败：{exc}")

items = st.session_state["items"]
st.subheader("当前数据预览")
st.dataframe(items.head(100), hide_index=True)
with st.container(horizontal=True):
    st.download_button("下载当前 items CSV", csv_bytes(items), "items_current.csv", "text/csv", icon=":material/download:")
    st.caption(f"共 {len(items)} 行、{len(items.columns)} 列；item_id 已稳定化并检查重复。")

with st.expander("列名适配说明", icon=":material/info:"):
    st.write("页面会识别本项目现有表格中的 `No.`、`Scene`、`Speaker`、`Target`、`ST naming instance`、`Local context / source line` 与 `TT rendering`。其他列保持原样，不会静默删除。")
