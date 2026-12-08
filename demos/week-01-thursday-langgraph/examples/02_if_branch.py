from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# 1) State: 노드끼리 주고받는 값
class State(TypedDict):
    question: str
    answer: str

# 2) 라우터: 질문에 "코드"가 있으면 coding, 없으면 general
def router(state: State):
    if "코드" in state["question"]:
        return "coding_node" # 🦁 설명포인트
    return "general_node" # 🦁 설명포인트

# 3) 노드: 갈래마다 정해진 문장으로 답함
def general(state: State):
    return {"answer": "[general 노드] 일반 질문이네요."}

def coding(state: State):
    return {"answer": "[coding 노드] 코드 질문이네요."}

# 4) 그래프 연결: START에서 라우터가 고른 노드 하나로 감
builder = StateGraph(State)

builder.add_node("general", general)
builder.add_node("coding", coding)

builder.add_conditional_edges(START, router, {"general_node": "general", "coding_node": "coding"})

builder.add_edge("general", END)
builder.add_edge("coding", END)

# 5) 실행: 질문 2개
graph = builder.compile()
for question in ["파이썬으로 CSV 읽는 코드 보여줘", "가상환경은 왜 쓰나요?"]:
    result = graph.invoke({"question": question, "answer": ""})
    print(question, "→", result["answer"])
