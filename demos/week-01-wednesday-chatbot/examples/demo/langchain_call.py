"""LangChain으로 Claude를 한 번 불러 보는 데모예요.

실습 폴더(demos/week-01-wednesday-chatbot)에서 실행하세요.
    .\\.venv\\Scripts\\python.exe -m examples.demo.langchain_call
"""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from examples.claude_llm import create_llm
from examples.sdk_chat import ChatError


# 1. 프롬프트: {topic} 자리에 나중에 값을 넣어요.
prompt = ChatPromptTemplate.from_messages([
    ("system", "처음 배우는 사람도 이해할 수 있게 쉬운 한국어로 세 문장 이내로 답하세요."),
    ("human", "{topic}을(를) 한 문장 비유와 함께 설명해 주세요."),
])

# 2. 모델: .env의 ANTHROPIC_API_KEY로 Claude를 부르는 ChatAnthropic이에요.
# 3. 파서: 모델이 보낸 메시지에서 답변 글자만 꺼내요.
parser = StrOutputParser()


def main():
    try:
        llm = create_llm()
    except ChatError as error:
        print(error)
        return

    # | 로 세 부품을 이어 체인을 만들어요. 입력 → 프롬프트 → 모델 → 파서 순서로 흘러가요.
    chain = prompt | llm | parser

    topic = "LangChain"
    print(f"주제: {topic}\n")
    try:
        print(chain.invoke({"topic": topic}))
    except Exception as error:  # 키 오류, 네트워크 오류 등을 짧게 알려 줘요.
        print(f"Claude 응답을 받지 못했어요: {type(error).__name__}")


if __name__ == "__main__":
    main()
