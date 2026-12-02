"""Vercel에 배포하는 실습 페이지를 연결해요."""

import streamlit as st

from examples.sdk_chat import ChatError, read_api_key


page = st.navigation([
    st.Page("examples/demo/streamlit_app.py", title="LLM 두 방식 비교", url_path="compare", default=True),
    st.Page("app.py", title="가상환경 챗봇", url_path="chatbot"),
    st.Page("app2.py", title="오늘 뭐 먹지?", url_path="food"),
])

try:
    read_api_key()
except ChatError:
    st.info(
        "이 배포에는 Claude API 키가 설정되어 있지 않아요. "
        "직접 실행할 때는 실습 폴더의 `.env`에 `ANTHROPIC_API_KEY`를 넣어 주세요."
    )

page.run()
