import json
import os
import unittest
from unittest.mock import patch

import httpx2
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from examples.claude_llm import ask, create_llm, stream
from examples.sdk_chat import ChatError


def fake_llm(*replies):
    return GenericFakeChatModel(messages=iter([AIMessage(content=text) for text in replies]))


class ClaudeLlmTest(unittest.TestCase):
    def test_ask_returns_reply_text(self):
        self.assertEqual(ask("가상환경이 뭐예요?", llm=fake_llm("  폴더별 Python 환경이에요.  ")), "폴더별 Python 환경이에요.")

    def test_stream_yields_pieces_of_reply(self):
        pieces = list(stream("질문", llm=fake_llm("나눠서 오는 답")))
        self.assertGreater(len(pieces), 1)
        self.assertEqual("".join(pieces), "나눠서 오는 답")

    def test_blank_question_is_rejected_before_sending(self):
        with self.assertRaises(ChatError):
            ask("   ", llm=fake_llm("쓰이지 않는 답"))

    def test_request_payload_includes_history_effort_and_fallback(self):
        response = {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": "두 번째 답"}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 10},
        }
        with (
            patch.dict(os.environ, {"ANTHROPIC_API_KEY": "fixture-key"}, clear=True),
            patch("examples.sdk_chat.dotenv_values", return_value={}),
            patch.object(httpx2.Client, "send", autospec=True) as send,
        ):
            send.side_effect = lambda _, request, **kwargs: httpx2.Response(200, json=response, request=request)
            reply = ask("다음 질문", [("user", "첫 질문"), ("assistant", "첫 답")], system="짧게 답해요.", llm=create_llm())

        request = send.call_args.args[1]
        payload = json.loads(request.content)
        self.assertEqual(reply, "두 번째 답")
        self.assertEqual(payload["model"], "claude-opus-5-5")
        self.assertEqual(payload["system"], "짧게 답해요.")
        self.assertEqual(payload["output_config"], {"effort": "low"})
        self.assertEqual(payload["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", request.headers.get("anthropic-beta", ""))
        self.assertNotIn("thinking", payload)
        self.assertEqual(payload["messages"], [
            {"role": "user", "content": "첫 질문"},
            {"role": "assistant", "content": "첫 답"},
            {"role": "user", "content": "다음 질문"},
        ])

    def test_older_model_without_effort_sends_no_extra_fields(self):
        with (
            patch.dict(os.environ, {"ANTHROPIC_API_KEY": "fixture-key"}, clear=True),
            patch("examples.sdk_chat.dotenv_values", return_value={}),
        ):
            llm = create_llm(model="claude-haiku-4-5", effort=None)
        self.assertEqual(llm.model, "claude-haiku-4-5")
        self.assertFalse(llm.betas)


if __name__ == "__main__":
    unittest.main()
