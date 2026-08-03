from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
VIDEO_COLUMNS = ("video_url", "Video URL", "video_path", "Video Path", "video")
PRAAT_COLUMNS = (
    "praat_image_url",
    "Praat Image URL",
    "praat_image_path",
    "Praat Image Path",
    "praat_screenshot",
)
VIDEO_TYPES = ["mp4", "mov", "m4v", "webm"]
IMAGE_TYPES = ["png", "jpg", "jpeg", "webp"]


def _safe_key(item_id: str) -> str:
    return hashlib.sha256(item_id.encode("utf-8")).hexdigest()[:12]


def _row_value(row: Any, columns: tuple[str, ...]) -> str:
    for column in columns:
        value = str(row.get(column, "")).strip()
        if value and value.lower() != "nan" and value != "—":
            return value
    return ""


def media_reference(row: Any, kind: str) -> str:
    return _row_value(row, VIDEO_COLUMNS if kind == "video" else PRAAT_COLUMNS)


def session_asset(item_id: str, kind: str) -> dict[str, Any] | None:
    return st.session_state.get("media_assets", {}).get(item_id, {}).get(kind)


def media_status(row: Any, item_id: str, kind: str) -> str:
    if session_asset(item_id, kind):
        return "本次会话已上传"
    if media_reference(row, kind):
        return "语料地址/路径"
    return "缺失"


def _display_source(reference: str) -> str | Path | None:
    if not reference:
        return None
    if reference.startswith(("http://", "https://", "/app/static/")):
        return reference
    path = Path(reference)
    if not path.is_absolute():
        path = ROOT / path
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT.resolve()):
        return None
    return resolved if resolved.exists() else None


def render_media_evidence(row: Any, item_id: str) -> None:
    video_asset = session_asset(item_id, "video")
    praat_asset = session_asset(item_id, "praat")
    video_reference = media_reference(row, "video")
    praat_reference = media_reference(row, "praat")

    columns = st.columns(2, gap="large")
    with columns[0].container(border=True, height="stretch"):
        st.subheader("对应视频")
        if video_asset:
            st.video(video_asset["data"], format=video_asset["mime"], width="stretch")
            st.caption(f"本次会话上传：{video_asset['name']}")
        elif source := _display_source(video_reference):
            st.video(source, width="stretch")
            st.caption(f"来自语料地址/路径：{video_reference}")
        elif video_reference:
            st.warning(f"无法读取视频地址或路径：{video_reference}")
        else:
            st.info("当前条目尚未关联视频。")

    with columns[1].container(border=True, height="stretch"):
        st.subheader("Praat 截图")
        if praat_asset:
            st.image(praat_asset["data"], caption=f"本次会话上传：{praat_asset['name']}", width="stretch")
        elif source := _display_source(praat_reference):
            st.image(source, caption=f"来自语料地址/路径：{praat_reference}", width="stretch")
        elif praat_reference:
            st.warning(f"无法读取截图地址或路径：{praat_reference}")
        else:
            st.info("当前条目尚未关联 Praat 截图。")


def _save_upload(item_id: str, kind: str, uploaded: Any) -> None:
    st.session_state.setdefault("media_assets", {})
    st.session_state["media_assets"].setdefault(item_id, {})[kind] = {
        "name": uploaded.name,
        "mime": uploaded.type or ("video/mp4" if kind == "video" else "image/png"),
        "data": uploaded.getvalue(),
    }
    nonce_key = f"{item_id}::{kind}"
    st.session_state["media_upload_nonce"][nonce_key] = st.session_state["media_upload_nonce"].get(nonce_key, 0) + 1


def _remove_upload(item_id: str, kind: str) -> None:
    item_assets = st.session_state.get("media_assets", {}).get(item_id, {})
    item_assets.pop(kind, None)
    if not item_assets:
        st.session_state.get("media_assets", {}).pop(item_id, None)


def render_media_upload_controls(item_id: str) -> None:
    safe_id = _safe_key(item_id)
    columns = st.columns(2, gap="large")
    specs = (
        (columns[0], "video", "上传或替换视频", VIDEO_TYPES, "建议使用 H.264 编码的 MP4；单个文件不超过 200 MB。"),
        (columns[1], "praat", "上传或替换 Praat 截图", IMAGE_TYPES, "建议使用 PNG，以保留频谱、基频和时间标记细节。"),
    )
    for container, kind, label, file_types, help_text in specs:
        nonce_key = f"{item_id}::{kind}"
        nonce = st.session_state["media_upload_nonce"].get(nonce_key, 0)
        with container.container(border=True, height="stretch"):
            uploaded = st.file_uploader(
                label,
                type=file_types,
                key=f"media_upload__{kind}__{safe_id}__{nonce}",
                help=help_text,
                max_upload_size=200,
            )
            with st.container(horizontal=True):
                if st.button(
                    "保存到本次会话",
                    key=f"media_save__{kind}__{safe_id}__{nonce}",
                    type="primary",
                    icon=":material/upload:",
                    disabled=uploaded is None,
                ):
                    _save_upload(item_id, kind, uploaded)
                    st.toast("音画证据已保存到本次会话。", icon=":material/check_circle:")
                    st.rerun()
                if st.button(
                    "移除本次上传",
                    key=f"media_remove__{kind}__{safe_id}__{nonce}",
                    icon=":material/delete:",
                    disabled=session_asset(item_id, kind) is None,
                ):
                    _remove_upload(item_id, kind)
                    st.rerun()
