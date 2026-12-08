"""질문을 분류하고 알맞은 답변을 만드는 LangGraph 실습."""

import argparse
import json
import os
from pathlib import Path
from typing import TypedDict

from anthropic import AnthropicError
from dotenv import dotenv_values
from langchain_anthropic import ChatAnthropic
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context


class Item(TypedDict):
    category: str
    name: str


class State(TypedDict, total=False):
    question: str
    topic: str
    format: str
    steps: list[str]
    answer: str
    items: list[Item]
    error: str


class LessonError(Exception):
    """터미널과 화면에 보여 줄 오류."""


def live_model():
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        env = dotenv_values(Path(__file__).with_name(".env"))
        key = (env.get("ANTHROPIC_API_KEY") or "").strip()
    if not key:
        raise LessonError("Claude API 키가 없어요. 이 폴더의 .env에 ANTHROPIC_API_KEY를 설정해 주세요.")

    return ChatAnthropic(
        model="claude-haiku-4-5", api_key=key, base_url="https://api.anthropic.com",
        temperature=0, max_tokens=800, max_retries=0, timeout=30,
    )


def question_prompt(instructions):
    return ChatPromptTemplate.from_messages([("system", instructions), ("human", "{question}")])


def check_json_syntax(message: AIMessage):
    # JsonOutputParser가 잘린 JSON을 보정하기 전에 원문을 검사해요. 바깥 코드 블록은 벗겨요.
    text = message.text.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```")
    try:
        json.loads(text)
    except ValueError:
        raise LessonError("모델 응답에 JSON 문법 오류가 있어요.") from None


def read_items(data):
    if not isinstance(data, dict) or set(data) != {"items"}:
        raise LessonError("JSON에는 items 필드 하나가 필요해요.")

    items = data["items"]
    if not isinstance(items, list) or not items:
        raise LessonError("items는 항목이 하나 이상 있는 목록이어야 해요.")

    for item in items:
        if not isinstance(item, dict) or set(item) != {"category", "name"}:
            raise LessonError("각 항목에는 category와 name이 필요해요.")
        if any(not isinstance(value, str) or not value.strip() for value in item.values()):
            raise LessonError("category와 name에는 빈칸이 아닌 글자를 넣어야 해요.")
    return items


def build_graph(model):
    def classify(state):
        prompt = question_prompt(
            "사용자 질문을 general 또는 coding 중 하나로 분류하세요. 값 하나만 출력하세요. "
            "실행할 코드, 명령, 코드 수정이나 구현 예시를 요청하면 coding입니다. "
            "'Python으로 CSV 읽는 코드를 보여줘.'는 coding입니다. "
            "프로그래밍 개념을 글로 묻는 질문도 general입니다. "
            "'가상환경은 왜 쓰나요?'는 general입니다. 두 요청이 섞이면 coding을 선택하세요."
        )
        topic = (prompt | model | StrOutputParser()).invoke(state).strip()
        if topic not in ("general", "coding"):
            raise LessonError("질문을 일반 또는 코딩으로 분류하지 못했어요. 질문을 다시 보내 주세요.")
        return {"topic": topic}

    def decide_format(state):
        prompt = question_prompt(
            "일반 질문의 답변 형식을 text 또는 json 중 하나로 고르세요. 값 하나만 출력하세요. "
            "화면에서 목록을 분류별로 골라 볼 의도가 있고 각 항목을 category와 name으로 "
            "표현할 수 있으면 json입니다. 사용자가 JSON을 요청한 경우에도 이 두 필드로 "
            "자연스럽게 담을 수 있는 분류별 목록이면 json입니다. "
            "'저녁 메뉴 추천해 줘. 한식·중식·일식으로 골라 볼래.'는 json입니다. "
            "글 설명, 단순 질문, 다른 필드가 필요한 JSON 요청은 text입니다. "
            "'JSON은 왜 쓰나요?'는 text입니다."
        )
        answer_format = (prompt | model | StrOutputParser()).invoke(state).strip()
        if answer_format not in ("text", "json"):
            raise LessonError("답변 형식을 고르지 못했어요. 질문을 다시 보내 주세요.")
        return {"format": answer_format}

    def answer_text(state):
        prompt = question_prompt(
            "처음 배우는 사람도 이해할 수 있게 쉬운 말로 짧게 답하세요. "
            "다른 필드로 JSON을 요청하면 질문에 글로 답하고, 이 실습에서 지원하는 "
            "JSON은 category와 name으로 분류하는 목록이라고 알려 주세요."
        )
        return {"answer": (prompt | model | StrOutputParser()).invoke(state)}

    def answer_json(state):
        prompt = question_prompt(
            'JSON 객체 하나만 출력하세요. 형식은 {{"items": [{{"category": "한식", "name": "비빔밥"}}]}}입니다. '
            "사용자가 요청한 각 분류에 항목을 하나 이상 넣으세요. category는 분류 이름, name은 항목 이름입니다. "
            "음식이 아닌 목록에는 질문에 맞는 분류와 항목 이름을 쓰세요. 코드 블록이나 설명은 쓰지 마세요."
        )
        # 모델 응답은 한 번만 받아요. 원문 확인과 파싱에는 모델을 호출하지 않아요.
        chain = prompt | model | RunnablePassthrough(check_json_syntax) | JsonOutputParser()
        return {"items": read_items(chain.invoke(state))}

    def answer_code(state):
        prompt = question_prompt(
            "질문에 맞는 코드를 제시하세요. 무엇을 하는 코드인지 쉬운 말로 짧게 설명한 뒤 "
            "언어 이름을 붙인 Markdown 코드 블록(예: ```python)으로 코드를 보여 주세요."
        )
        return {"answer": (prompt | model | StrOutputParser()).invoke(state)}

    graph = StateGraph(State)

    def add_llm_node(name, node):
        def run(state):
            update = {"steps": [*state.get("steps", []), name]}
            try:
                update.update(node(state))
            except LessonError as error:
                update["error"] = str(error)
            except OutputParserException:
                update["error"] = "모델 응답에 JSON 문법 오류가 있어요."
            except AnthropicError:
                update["error"] = "Claude 응답을 받지 못했어요. API 키와 연결 상태를 확인하세요."
            return update

        graph.add_node(name, run)

    add_llm_node("classify", classify)
    add_llm_node("decide_format", decide_format)
    add_llm_node("answer_text", answer_text)
    add_llm_node("answer_json", answer_json)
    add_llm_node("answer_code", answer_code)

    # 두 분기에서 선택된 연결 하나만 따라가요. 분류에 실패하면 종료해요.
    graph.add_edge(START, "classify")
    
    def router(state):
        if "error" in state:
            return "stop"
        else:
            return state["topic"]

    graph.add_conditional_edges(
        "classify",
        router,
        {
            "general": "decide_format",
            "coding": "answer_code",
            "stop": END
        }
    )
    
    # 아래 코드를 풀어 쓰면 위와 같다 🦁🦁
    graph.add_conditional_edges(
        "classify", lambda state: "stop" if "error" in state else state["topic"],
        {"general": "decide_format", "coding": "answer_code", "stop": END},
    )
    graph.add_conditional_edges(
        "decide_format", lambda state: "stop" if "error" in state else state["format"],
        {"text": "answer_text", "json": "answer_json", "stop": END},
    )
    graph.add_edge("answer_text", END)
    graph.add_edge("answer_json", END)
    graph.add_edge("answer_code", END)
    return graph.compile()


def ask(question: str, *, model=None):
    question = question.strip()
    if not question:
        raise LessonError("질문을 입력해 주세요.")

    if model is None:
        model = live_model()
    with tracing_context(enabled=False):
        return build_graph(model).invoke({"question": question})


def run_summary(result: State):
    steps = result["steps"]
    path = " → ".join(["START", *steps, "END"])
    return f"{path} · 모델 호출 {len(steps)}회"


def main():
    parser = argparse.ArgumentParser(description="질문 하나로 LangGraph 경로를 확인해요.")
    parser.add_argument("question", help="따옴표로 묶어서 입력하세요.")
    args = parser.parse_args()
    try:
        result = ask(args.question)
    except LessonError as error:
        parser.exit(1, f"{error}\n")

    print(run_summary(result))
    if "error" in result:
        parser.exit(1, f"{result['error']}\n")
    if "items" in result:
        print(json.dumps({"items": result["items"]}, ensure_ascii=False, indent=2))
    else:
        print(result["answer"])


if __name__ == "__main__":
    main()
