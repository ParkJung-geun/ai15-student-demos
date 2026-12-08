import sqlite3
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_anthropic import ChatAnthropic

load_dotenv()  # .env에서 API 키 읽기

# 0) 수업 FAQ를 메모리 DB(SQLite)에 넣기
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE faq (keyword TEXT, content TEXT)")
db.execute("INSERT INTO faq VALUES ('API 키', 'API 키는 데모 폴더의 .env 파일에 넣고 GitHub에는 올리지 않습니다.')")
db.execute("INSERT INTO faq VALUES ('가상환경', '가상환경은 데모 폴더의 .venv에 만들고 .venv 안의 python으로 실행합니다.')")
db.execute("INSERT INTO faq VALUES ('다음 주', '다음 주에는 RAG를 배웁니다.')")

# 1) State: 노드끼리 주고받는 값
class State(TypedDict):
    question: str
    found: str
    answer: str

# 2) search: 질문에 키워드가 들어 있는 FAQ를 DB에서 찾기
# 다음 주 RAG에서는 이 DB 검색이 벡터 검색으로 바뀝니다.
def search(state: State):
    row = db.execute("SELECT content FROM faq WHERE ? LIKE '%' || keyword || '%'", (state["question"],)).fetchone()
    if row:
        return {"found": row[0]}
    return {"found": ""}

# 3) 라우터: 찾았으면 answer_with_db, 못 찾았으면 answer_llm
def router(state: State):
    if state["found"]:
        return "answer_with_db"
    return "answer_llm"

# 4) 노드: 찾은 내용을 프롬프트에 넣어 답하기(미니 RAG) / 그냥 LLM이 답하기
def answer_with_db(state: State):
    prompt = ChatPromptTemplate.from_template("아래 자료만 보고 한 문장으로 답해 주세요.\n자료: {found}\n질문: {question}")
    chain = prompt | ChatAnthropic(model="claude-haiku-4-5") | StrOutputParser()
    return {"answer": "[DB에서 찾음] " + chain.invoke({"found": state["found"], "question": state["question"]})}

def answer_llm(state: State):
    prompt = ChatPromptTemplate.from_template("한 문장으로 짧게 답해 주세요: {question}")
    chain = prompt | ChatAnthropic(model="claude-haiku-4-5") | StrOutputParser()
    return {"answer": "[DB에 없음, LLM이 답함] " + chain.invoke({"question": state["question"]})}

# 5) 그래프 연결: START → search → (answer_with_db 또는 answer_llm) → END
builder = StateGraph(State)
builder.add_node("search", search)
builder.add_node("answer_with_db", answer_with_db)
builder.add_node("answer_llm", answer_llm)

builder.add_edge(START, "search")
builder.add_conditional_edges("search", router, {"answer_with_db": "answer_with_db", "answer_llm": "answer_llm"})
builder.add_edge("answer_with_db", END)
builder.add_edge("answer_llm", END)

# 6) 실행: DB에 있는 질문 1개, 없는 질문 1개
graph = builder.compile()
for question in ["API 키는 어디에 넣나요?", "파이썬 리스트는 뭔가요?"]:
    result = graph.invoke({"question": question, "found": "", "answer": ""})
    print(question, "→", result["answer"])
