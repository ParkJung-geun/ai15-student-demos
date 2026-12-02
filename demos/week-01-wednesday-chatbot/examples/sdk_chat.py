"""콘솔과 Streamlit에서 함께 쓰는 Claude SDK 함수예요."""

import os
from pathlib import Path

from anthropic import Anthropic, AnthropicError
from dotenv import dotenv_values


MODEL = "claude-haiku-4-5"
API_URL = "https://api.anthropic.com"
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
SYSTEM_PROMPT = "처음 배우는 사람도 이해할 수 있게 쉬운 한국어로 짧게 답해 주세요."
FIRST_QUESTION = "가상환경은 왜 만드나요?"


class ChatError(Exception):
    """콘솔과 채팅 화면에 바로 보여 줄 오류예요."""


def read_api_key():
    # 터미널에 키가 없을 때 실습 폴더의 .env를 읽어요.
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        key = (dotenv_values(ENV_FILE).get("ANTHROPIC_API_KEY") or "").strip()
    # 배포 화면에 "ANTHROPIC_API_KEY=키"나 따옴표째 붙여 넣은 경우에도 키만 남겨요.
    key = key.removeprefix("ANTHROPIC_API_KEY=").strip().strip("\"'").strip()
    if not key:
        raise ChatError("Claude API 키가 없어요. 실행 환경이나 실습 폴더의 .env에 ANTHROPIC_API_KEY를 설정해 주세요.")
    _log_key_shape(key)
    return key


_logged_shape = False


def _log_key_shape(key):
    # 키 값은 남기지 않고 형태(종류·길이)만 서버 로그에 한 번 남겨요. 배포 문제를 찾을 때 써요.
    global _logged_shape
    if not _logged_shape:
        kind = key[:10] if key.startswith("sk-ant-") else "not-sk-ant"
        print(f"[api-key-shape] kind={kind} length={len(key)} has_space={any(c.isspace() for c in key)}", flush=True)
        _logged_shape = True


def get_reply(question, history=()):
    messages = [{"role": role, "content": text} for role, text in history]
    messages.append({"role": "user", "content": question})
    try:
        with Anthropic(api_key=read_api_key(), base_url=API_URL, timeout=30, max_retries=0) as client:
            # 이전 문답과 새 질문을 Claude API로 보내는 줄이에요.
            response = client.messages.create(
                model=MODEL, system=SYSTEM_PROMPT, max_tokens=500, messages=messages,
            )
    except AnthropicError:
        raise ChatError("Claude 응답을 받지 못했어요. API 키와 연결 상태를 확인하세요.") from None

    reply = "\n".join(block.text for block in response.content if block.type == "text").strip()
    if not reply:
        raise ChatError("Claude 응답에 답변 글자가 없어요.")
    return reply
