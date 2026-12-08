from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

load_dotenv()  # .env에서 API 키 읽기

# 1) State: 노드끼리 주고받는 값
class State(TypedDict):
    question: str
    answer: str
    feedback: str
    passed: bool
    count: int

# 2) generate: 답을 만들고 count + 1 (개선사항이 있으면 반영)
def generate(state: State):
    prompt = ChatPromptTemplate.from_template("질문: {question}\n개선사항: {feedback}\n개선사항이 비어 있으면 코드 없이 한 문장으로, 있으면 개선사항을 반영해 답해 주세요.")
    chain = prompt | ChatOpenAI(model="gpt-4.1-mini") | StrOutputParser()
    answer = chain.invoke({"question": state["question"], "feedback": state["feedback"]})
    print(f"--- {state['count'] + 1}번째 답 ---\n{answer}")
    return {"answer": answer, "count": state["count"] + 1}

# 3) evaluate: 정확하고 예시 코드가 있으면 PASS만, 부족하면 개선사항
def evaluate(state: State):
    prompt = ChatPromptTemplate.from_template("질문: {question}\n답: {answer}\n답이 정확하고 파이썬 예시 코드가 있으면 PASS만 출력하고, 부족하면 개선사항을 한 줄로 적어 주세요.")
    chain = prompt | ChatOpenAI(model="gpt-4.1-mini") | StrOutputParser()
    feedback = chain.invoke({"question": state["question"], "answer": state["answer"]}).strip()
    print("검사 결과:", feedback)
    return {"feedback": feedback, "passed": feedback == "PASS"}

# 4) 라우터: 통과했거나 3번 만들었으면 finish, 아니면 retry
def router(state: State):
    if state["passed"] or state["count"] >= 3:
        return "finish"
    return "retry"

# 5) 그래프 연결: generate → evaluate → (끝 또는 generate로 되돌아감)
builder = StateGraph(State)
builder.add_node("generate", generate)
builder.add_node("evaluate", evaluate)

builder.add_edge(START, "generate")
builder.add_edge("generate", "evaluate")
builder.add_conditional_edges("evaluate", router, {"finish": END, "retry": "generate"})



# 6) 실행
graph = builder.compile()
result = graph.invoke({"question": "파이썬 리스트와 튜플은 뭐가 다른가요?", "answer": "", "feedback": "", "passed": False, "count": 0})
print("최종:", result["count"], "번 만들고", "통과" if result["passed"] else "3번에서 멈춤")
