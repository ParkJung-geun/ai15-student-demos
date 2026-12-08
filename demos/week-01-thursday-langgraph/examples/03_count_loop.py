from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# 1) State: 노드끼리 주고받는 값
class State(TypedDict):
    question: str
    answer: str
    count: int

# 2) 노드: 평범한 함수 (몇 번째 실행인지 출력)
def node_a(state: State):
    print("node_a 실행 횟수:", state["count"] + 1)
    return {"answer": state["question"] + " 처리 완료"}

def node_b(state: State):
    return {"count": state["count"] + 1}

# 3) 라우터: count가 3 이상이면 finish, 아니면 retry
def router(state: State):
    if state["count"] >= 3:
        return "finish" # 🦁 설명포인트 : State의 현재상태에 따라 결과가 다르게 나옴
    return "retry" # 🦁 설명포인트

# 4) 그래프 연결: node_b 다음에 끝내거나 node_a로 되돌아감
builder = StateGraph(State)

builder.add_node("node_a", node_a)
builder.add_node("node_b", node_b)

builder.add_edge(START, "node_a")
builder.add_edge("node_a", "node_b")
builder.add_conditional_edges("node_b", router, {"finish": END, "retry": "node_a"})

# 5) 실행
graph = builder.compile()
result = graph.invoke({"question": "안녕하세요", "answer": "", "count": 0})
print(result)
