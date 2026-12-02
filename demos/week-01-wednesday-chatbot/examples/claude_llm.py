"""LangChain으로 Claude API를 부르는 공용 LLM 모듈이에요.

콘솔에서 바로 써 볼 수 있어요.
    .\\.venv\\Scripts\\python.exe -m examples.claude_llm
"""

from anthropic import AnthropicError
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langsmith import tracing_context

from .sdk_chat import API_URL, FIRST_QUESTION, SYSTEM_PROMPT, ChatError, read_api_key


DEFAULT_MODEL = "claude-opus-5-5"
# 안전 분류기가 답을 거절하면 서버가 다른 모델로 다시 답하게 해요. 이 모델들만 지원해요.
FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-fable-5-1", "claude-opus-5"}
FALLBACK_BETA = "server-side-fallback-2026-07-01"

prompt = ChatPromptTemplate.from_messages([
    ("system", "{system}"),
    MessagesPlaceholder("history"),
    ("human", "{question}"),
])


def create_llm(model=DEFAULT_MODEL, effort="low", max_tokens=16000, timeout=60):
    """키를 읽고 LangChain ChatAnthropic 모델을 만들어요.

    effort는 "low"·"medium"·"high"·"xhigh"·"max" 중 하나예요. 높을수록 오래 생각하고 비용이 늘어요.
    effort를 지원하지 않는 예전 모델(claude-haiku-4-5 등)을 쓸 때는 effort=None을 넘기세요.
    """
    from langchain_anthropic import ChatAnthropic

    use_fallback = model in FALLBACK_MODELS
    llm = ChatAnthropic(
        model=model,
        api_key=read_api_key(),
        base_url=API_URL,
        max_tokens=max_tokens,
        timeout=timeout,
        max_retries=2,
        betas=[FALLBACK_BETA] if use_fallback else None,
    )
    extra = {}
    if effort:
        extra["output_config"] = {"effort": effort}
    if use_fallback:
        extra["fallbacks"] = "default"
    return llm.bind(**extra) if extra else llm


def _inputs(question, history, system):
    question = (question or "").strip()
    if not question:
        raise ChatError("질문을 입력하세요.")
    # history는 [("user", "질문"), ("assistant", "답"), ...] 형태예요.
    return {"system": system, "history": list(history or []), "question": question}


def ask(question, history=None, system=SYSTEM_PROMPT, llm=None):
    """질문 하나를 보내고 답변 글자만 돌려줘요."""
    inputs = _inputs(question, history, system)
    chain = prompt | (llm or create_llm())
    with tracing_context(enabled=False):
        try:
            message = chain.invoke(inputs)
        except AnthropicError:
            raise ChatError("Claude 응답을 받지 못했어요. API 키와 연결 상태를 확인하세요.") from None

    if message.response_metadata.get("stop_reason") == "refusal":
        raise ChatError("Claude가 이 질문에는 답하지 않았어요. 질문을 바꿔 보세요.")
    reply = message.text.strip()
    if not reply:
        raise ChatError("Claude 응답에 답변 글자가 없어요.")
    return reply


def stream(question, history=None, system=SYSTEM_PROMPT, llm=None):
    """답변을 만들어지는 대로 조각조각 돌려줘요. Streamlit의 st.write_stream에 바로 넘길 수 있어요."""
    inputs = _inputs(question, history, system)
    chain = prompt | (llm or create_llm())
    with tracing_context(enabled=False):
        try:
            for chunk in chain.stream(inputs):
                if chunk.text:
                    yield chunk.text
        except AnthropicError:
            raise ChatError("Claude 응답을 받지 못했어요. API 키와 연결 상태를 확인하세요.") from None


if __name__ == "__main__":
    print(FIRST_QUESTION)
    print()
    try:
        for piece in stream(FIRST_QUESTION):
            print(piece, end="", flush=True)
        print()
    except ChatError as error:
        print(error)
