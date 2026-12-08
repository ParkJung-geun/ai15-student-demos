import streamlit as st

from graph import LessonError, ask, run_summary


st.set_page_config(page_title="LangGraph 질문 라우팅")
st.title("LangGraph 질문 라우팅")

with st.form("question_form"):
    question = st.text_area("질문")
    submitted = st.form_submit_button("답변 받기", type="primary")

if submitted:
    st.session_state.pop("result", None)
    st.session_state.pop("categories", None)
    try:
        with st.spinner("질문을 분류하고 답변을 만들고 있어요."):
            st.session_state.result = ask(question)
    except LessonError as error:
        st.error(str(error))

result = st.session_state.get("result")
if result:
    st.caption(run_summary(result))
    if "error" in result:
        st.error(result["error"])
    elif "items" in result:
        items = result["items"]
        categories = list(dict.fromkeys(item["category"] for item in items))
        selected = st.multiselect("분류로 골라 보기", categories, default=categories, key="categories")
        rows = [{"분류": item["category"], "이름": item["name"]} for item in items if item["category"] in selected]
        if rows:
            st.table(rows)
        else:
            st.info("보려는 분류를 골라 주세요.")
        with st.expander("JSON 보기"):
            st.json({"items": items})
    else:
        st.markdown(result["answer"])
