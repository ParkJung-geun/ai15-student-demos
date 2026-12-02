"""같은 질문을 LangChain 방식과 SDK 방식 두 LLM에 보내 답을 나란히 비교하는 Streamlit 앱이에요.

실습 폴더(demos/week-01-wednesday-chatbot)에서 실행하세요.
    .\\.venv\\Scripts\\python.exe -m streamlit run examples\\demo\\streamlit_app.py
"""

import sys
import time
from pathlib import Path

import streamlit as st

# Streamlit은 이 파일이 있는 폴더만 import 경로에 넣어요. 실습 폴더를 더해 examples 모듈을 찾게 해요.
LAB_DIR = Path(__file__).resolve().parents[2]
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from examples import claude_llm  # noqa: E402  LangChain 방식
from examples.demo import sdk_llm  # noqa: E402  SDK 방식
from examples.sdk_chat import SYSTEM_PROMPT, ChatError  # noqa: E402


EFFORTS = {"low": "빠르게", "medium": "보통", "high": "깊게"}
SUGGESTIONS = {
    ":material/school: LangChain이 뭐예요?": "LangChain이 뭔지 비유와 함께 설명해 주세요.",
    ":material/deployed_code: 가상환경은 왜 만들어요?": "가상환경은 왜 만드나요?",
    ":material/auto_awesome: 95년 돼지띠 사주": "1995년생 을해년 돼지띠 사주를 재미로 풀이해 주세요.",
}
# 화면에 나란히 보여 줄 두 LLM이에요. key는 대화 기록에서 각자의 답을 찾을 때 써요.
LLMS = {
    "langchain": {"title": ":material/link: LangChain", "caption": "prompt | ChatAnthropic 체인"},
    "sdk": {"title": ":material/code: Anthropic SDK", "caption": "client.messages.stream 직접 호출"},
}


@st.cache_resource(max_entries=3)
def get_langchain_llm(effort):
    # 설정이 같으면 LangChain 모델 객체를 다시 만들지 않고 재사용해요.
    return claude_llm.create_llm(effort=effort)


def history_for(key):
    # 각 LLM은 자기 답만 이어 받아요. 그래서 두 대화가 따로 흘러가요.
    history = []
    for turn in st.session_state.turns:
        if turn.get(key):
            history += [("user", turn["question"]), ("assistant", turn[key])]
    return history


def answer_stream(key, question, system, effort):
    history = history_for(key)
    if key == "langchain":
        return claude_llm.stream(question, history=history, system=system, llm=get_langchain_llm(effort))
    return sdk_llm.stream(question, history=history, system=system, effort=effort)


def show_answer(key, text, seconds=None):
    with st.container(border=True):
        st.markdown(f"**{LLMS[key]['title']}**")
        st.caption(LLMS[key]["caption"] + (f" · {seconds:.1f}초" if seconds else ""))
        if text:
            st.markdown(text)
        else:
            st.error("답을 받지 못했어요.", icon=":material/error:")


st.set_page_config(page_title="LLM 두 방식 비교", page_icon=":material/compare_arrows:", layout="wide")

if "turns" not in st.session_state:
    st.session_state.turns = []  # [{"question": ..., "langchain": 답, "sdk": 답, "seconds": {...}}, ...]

with st.sidebar:
    st.header(":material/tune: 설정")
    effort = st.segmented_control(
        "생각 깊이", list(EFFORTS), default="low", format_func=EFFORTS.get, key="effort",
    ) or "low"
    system = st.text_area("시스템 프롬프트", SYSTEM_PROMPT, height=120)
    if st.button("새 대화", icon=":material/refresh:", width="stretch"):
        st.session_state.turns = []
        st.rerun()
    st.caption(
        f"질문 하나를 두 방식으로 각각 Claude API({claude_llm.DEFAULT_MODEL})에 보내요. "
        "질문마다 API 비용이 두 번 들어요."
    )

st.title("LLM 두 방식 비교")
st.caption("같은 질문을 LangChain 방식과 Anthropic SDK 방식으로 보내고 답을 나란히 보여 줘요.")

turns = st.session_state.turns
for turn in turns:
    with st.chat_message("user"):
        st.markdown(turn["question"])
    left, right = st.columns(2)
    for column, key in ((left, "langchain"), (right, "sdk")):
        with column:
            show_answer(key, turn.get(key), turn["seconds"].get(key))

question = st.chat_input("질문을 입력하세요", submit_mode="disable")

if not turns and question is None:
    picked = st.pills("이렇게 물어보세요", list(SUGGESTIONS), label_visibility="collapsed")
    if picked:
        question = SUGGESTIONS[picked]

if question and question.strip():
    question = question.strip()
    turn = {"question": question, "seconds": {}}
    with st.chat_message("user"):
        st.markdown(question)
    left, right = st.columns(2)
    # 두 LLM을 왼쪽부터 차례로 불러요. 오른쪽은 왼쪽 답이 끝난 뒤 시작해요.
    for column, key in ((left, "langchain"), (right, "sdk")):
        with column, st.container(border=True):
            st.markdown(f"**{LLMS[key]['title']}**")
            st.caption(LLMS[key]["caption"])
            started = time.perf_counter()
            try:
                turn[key] = st.write_stream(answer_stream(key, question, system, effort))
            except ChatError as error:
                st.error(str(error), icon=":material/error:")
            else:
                turn["seconds"][key] = time.perf_counter() - started
    if turn.get("langchain") or turn.get("sdk"):
        turns.append(turn)
        st.rerun()
