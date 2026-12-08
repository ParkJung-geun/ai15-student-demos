from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

load_dotenv()  # .env에서 API 키 읽기

# 1) State: 노드끼리 주고받는 값
class State(TypedDict):
    question: str
    answer: str

# 2) 라우터: if 대신 Claude가 질문을 읽고 coding 또는 general 한 단어로 답함
def router(state: State):
    prompt = ChatPromptTemplate.from_template("코드를 묻는 질문이면 coding, 아니면 general. 한 단어만 답해.\n질문: {question}")
    chain = prompt | ChatAnthropic(model="claude-haiku-4-5") | StrOutputParser()
    return chain.invoke({"question": state["question"]}).strip()

# 3) 노드: 갈래마다 다른 모델의 체인으로 답함 (general은 OpenAI, coding은 Claude)
def general(state: State):
    prompt = ChatPromptTemplate.from_template("두 문장으로 짧게 답해 주세요: {question}")
    chain = prompt | ChatOpenAI(model="gpt-4.1-mini") | StrOutputParser()
    return {"answer": "[general 노드 · gpt-4.1-mini]\n" + chain.invoke({"question": state["question"]})}

def coding(state: State):
    prompt = ChatPromptTemplate.from_template("짧은 코드와 한 줄 설명으로 답해 주세요: {question}")
    chain = prompt | ChatAnthropic(model="claude-haiku-4-5") | StrOutputParser()
    return {"answer": "[coding 노드 · claude-haiku-4-5]\n" + chain.invoke({"question": state["question"]})}

# 4) 그래프 연결: START에서 라우터가 고른 노드 하나로 감
builder = StateGraph(State)
builder.add_node("general", general)
builder.add_node("coding", coding)
builder.add_conditional_edges(START, router, {"general": "general", "coding": "coding"})
builder.add_edge("general", END)
builder.add_edge("coding", END)

# 5) 실행: 질문 2개
graph = builder.compile()
for question in ["파이썬으로 CSV 읽는 코드 보여줘", "가상환경은 왜 쓰나요?"]:
    result = graph.invoke({"question": question, "answer": ""})
    print(question, "→", result["answer"])
