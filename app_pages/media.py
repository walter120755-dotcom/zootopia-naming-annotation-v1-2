import pandas as pd
import streamlit as st

from utils.core import csv_bytes
from utils.media import media_reference, media_status, render_media_evidence, render_media_upload_controls


st.title("音画证据")
st.caption("按 item_id 管理视频和 Praat 截图；标注页会同步显示当前条目的音画材料。")

items = st.session_state["items"]
if items.empty:
    st.warning("请先在“数据”页载入语料。")
    st.stop()

count = len(items)
st.session_state["current_item"] = min(max(int(st.session_state["current_item"]), 0), count - 1)
selected = st.selectbox(
    "选择条目",
    range(count),
    index=st.session_state["current_item"],
    format_func=lambda idx: f"{idx + 1}/{count} · {items.iloc[idx]['item_id']}",
    key="media_item_selector",
)
st.session_state["current_item"] = selected
row = items.iloc[selected]
item_id = str(row["item_id"])

render_media_evidence(row, item_id)

st.subheader("上传与替换")
render_media_upload_controls(item_id)
st.warning(
    "直接上传的文件只保存在当前浏览器会话中，关闭会话或重启应用后会丢失。需要长期共享时，请把文件放在稳定存储中，并在下方保存 URL 或项目内相对路径。",
    icon=":material/cloud_off:",
)

st.subheader("长期地址或项目路径")
with st.form(f"media_reference_form__{item_id}", border=True):
    video_reference = st.text_input(
        "视频 URL / 项目内相对路径",
        value=media_reference(row, "video"),
        placeholder="https://…/clip.mp4 或 media/ZN-0001/video.mp4",
    )
    praat_reference = st.text_input(
        "Praat 截图 URL / 项目内相对路径",
        value=media_reference(row, "praat"),
        placeholder="https://…/praat.png 或 media/ZN-0001/praat.png",
    )
    save_references = st.form_submit_button("保存到当前语料", type="primary", icon=":material/save:")

if save_references:
    if "video_url" not in st.session_state["items"].columns:
        st.session_state["items"]["video_url"] = ""
    if "praat_image_url" not in st.session_state["items"].columns:
        st.session_state["items"]["praat_image_url"] = ""
    row_index = st.session_state["items"].index[selected]
    st.session_state["items"].at[row_index, "video_url"] = video_reference.strip()
    st.session_state["items"].at[row_index, "praat_image_url"] = praat_reference.strip()
    st.success("地址已写入当前语料。请下载更新后的 items CSV，供下次导入或团队共享。")

st.download_button(
    "下载含音画地址的 items CSV",
    csv_bytes(st.session_state["items"]),
    "items_with_media.csv",
    "text/csv",
    icon=":material/download:",
)

st.subheader("全体条目状态")
status_rows = []
for _, item in st.session_state["items"].iterrows():
    current_id = str(item["item_id"])
    status_rows.append(
        {
            "item_id": current_id,
            "视频": media_status(item, current_id, "video"),
            "Praat 截图": media_status(item, current_id, "praat"),
        }
    )
st.dataframe(pd.DataFrame(status_rows), hide_index=True)
