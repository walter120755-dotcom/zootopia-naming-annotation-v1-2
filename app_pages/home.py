import streamlit as st

from utils.core import annotations_frame


st.title("《疯狂动物城》命名实践标注平台")
st.caption("English–Mandarin dubbing · character-directed naming · multimodal characterization")

items = st.session_state["items"]
annotations = annotations_frame(st.session_state["annotations"])
actor = st.session_state["actor_id"]
mine = annotations[annotations.get("coder_id", "").astype(str) == actor] if not annotations.empty and "coder_id" in annotations else annotations.iloc[0:0]

cols = st.columns(3)
cols[0].metric("语料条目", len(items))
cols[1].metric("当前标注人员已保存", len(mine))
cols[2].metric("待审核记录", sum(1 for value in st.session_state["reviews"].values() if value.get("review_decision") in {"", "Pending"}))

standard = st.session_state["annotation_standard"]
st.header("标注标准")
st.caption(
    f"版本 {standard['version']} · Codebook {standard['codebook_version']} · "
    "字段帮助与本页标准使用同一份结构化数据。"
)

with st.expander("适用范围、标注单位与角色", expanded=True, icon=":material/info:"):
    st.markdown(
        """
**适用范围**

用于 Full corpus、Close analysis、Reviewer QA、双人一致性和 Researcher adjudication。

**最小标注单位**

一个 naming event：在可定位的 AV event window 内，某一 speaker 使用一个可界定的 naming expression 指向某一 target，并可与对应 TT 片段进行独立描述和跨版本比较。一行只保存一个可以独立分类或比较的事件。

**共同工作顺序**

1. 先核对 scene、speaker、target、host utterance 和 naming expression 边界。
2. 分别完成 ST 与 TT 的描述和功能解释，不从译法直接推断人物效果。
3. 完成 ST-TT comparative relations；只有 close analysis 才依据已核验音视频填写 L3。
4. 记录 confidence、review flag 和证据不足之处；Researcher 最后完成 L6 synthesis。

**角色与任务**

- **Coder**：依据可见、可听和可回查的证据独立完成事件级标注；不查看另一位 Coder 的答案。
- **Reviewer**：检查 evidence → field definition → code 的链条，重点处理低信心、复核标记和 coder disagreement；输出 Approve、Return 或 Escalate，不直接覆盖原值。
- **Researcher**：维护 codebook、裁决规则无法解决的争议、确认 Narrative Character Arc，并完成 L6 outcome。

**证据优先级**

最终上映成片优先于 official screenplay；两者共同构成事件、对白、音画和纵向 thread 的一手证据。剧情网站或 fan resources 只能用于导航，不能推翻一手文本。
"""
    )

for level in standard["levels"]:
    with st.expander(
        f"{level['id']} · {level['title_zh']}（{len(level['fields'])} 个字段）",
        icon=":material/menu_book:",
    ):
        for field in level["fields"]:
            requirement = []
            if field["required_full"]:
                requirement.append("Full corpus")
            if field["required_close"]:
                requirement.append("Close analysis")
            required_text = "、".join(requirement) if requirement else "按角色/流程填写"
            st.markdown(f"#### {field['display_name']}  `{field['id']}`")
            st.markdown(f"**定义：** {field['definition_zh']}")
            st.markdown(f"**填写内容：** {field['fill_zh']}")
            if field["options"]:
                st.markdown("**可选值：** " + " · ".join(field["options"]))
            st.markdown(f"**示例：** {field['example'] or '无'}")
            if field["theory_zh"]:
                st.markdown(f"**理论依据：** {field['theory_zh']}")
            st.caption(f"字段类型：{field['field_type']} · 责任：{field['entry_role']} · 适用：{required_text}")

if st.session_state["role"] == "Reviewer":
    st.info("你当前是 Reviewer：重点检查证据链、边界案例、低信心与 coder disagreement，不重做整份初标。", icon=":material/fact_check:")
elif st.session_state["role"] == "Researcher":
    st.info("你当前是 Researcher：可维护 codebook，并负责 L6 synthesis 与疑难案例裁决。", icon=":material/science:")
else:
    st.info("你当前是 Coder：按可见证据独立标注；不能确定时选 Other / Unclear 并勾选复核标记。", icon=":material/edit_note:")
