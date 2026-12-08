from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_anthropic import ChatAnthropic

load_dotenv()  # .env에서 API 키 읽기

# 1) State: 노드끼리 주고받는 값
class State(TypedDict):
    question: str
    answer: str
    count: int

# 2) 노드: node_a 몸통만 LangChain 체인(prompt | model | parser)으로 바꿈
def node_a(state: State):
    prompt = ChatPromptTemplate.from_template("한 문장으로 짧게 답해 주세요: {question}")
    chain = prompt | ChatAnthropic(model="claude-haiku-4-5") | StrOutputParser()
    return {"answer": chain.invoke({"question": state["question"]})}

def node_b(state: State):
    return {"count": state["count"] + 1}

# 3) 그래프 연결: START → node_a → node_b → END
builder = StateGraph(State)
builder.add_node("node_a", node_a)
builder.add_node("node_b", node_b)
builder.add_edge(START, "node_a")
builder.add_edge("node_a", "node_b")
builder.add_edge("node_b", END)

# 4) 실행
graph = builder.compile()
result = graph.invoke({"question": "안녕하세요", "answer": "", "count": 0})
print(result)
