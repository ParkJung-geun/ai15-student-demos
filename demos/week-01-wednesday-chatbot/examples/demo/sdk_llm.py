"""LangChain 없이 Anthropic SDK로 Claude를 직접 부르는 LLM이에요.

examples/claude_llm.py(LangChain 방식)와 같은 모델·설정을 써서 두 방식을 비교할 수 있어요.
"""

from anthropic import Anthropic, AnthropicError

from examples.claude_llm import DEFAULT_MODEL, FALLBACK_BETA, FALLBACK_MODELS
from examples.sdk_chat import API_URL, SYSTEM_PROMPT, ChatError, read_api_key


def stream(question, history=None, system=SYSTEM_PROMPT, model=DEFAULT_MODEL, effort="low", max_tokens=16000):
    """답변을 만들어지는 대로 조각조각 돌려줘요. history는 [("user", "질문"), ("assistant", "답"), ...]예요."""
    question = (question or "").strip()
    if not question:
        raise ChatError("질문을 입력하세요.")

    # SDK에는 프롬프트 템플릿이 없어서 메시지 목록을 직접 만들어요.
    messages = [{"role": role, "content": text} for role, text in history or []]
    messages.append({"role": "user", "content": question})
    request = {"model": model, "max_tokens": max_tokens, "system": system, "messages": messages}
    if effort:
        request["output_config"] = {"effort": effort}

    try:
        with Anthropic(api_key=read_api_key(), base_url=API_URL, timeout=60, max_retries=2) as client:
            if model in FALLBACK_MODELS:
                # 안전 분류기가 거절하면 서버가 다른 모델로 다시 답하게 해요.
                response = client.beta.messages.stream(
                    betas=[FALLBACK_BETA], extra_body={"fallbacks": "default"}, **request,
                )
            else:
                response = client.messages.stream(**request)
            with response as events:
                yield from events.text_stream
                final = events.get_final_message()
    except AnthropicError:
        raise ChatError("Claude 응답을 받지 못했어요. API 키와 연결 상태를 확인하세요.") from None

    if final.stop_reason == "refusal":
        raise ChatError("Claude가 이 질문에는 답하지 않았어요. 질문을 바꿔 보세요.")
