import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from streamlit.testing.v1 import AppTest

from graph import ask, main, run_summary


TEXT_QUESTION = "가상환경은 왜 쓰나요?"
MENU_QUESTION = "저녁 메뉴 추천해 줘. 한식·중식·일식으로 골라 볼래."
CODE_QUESTION = "Python으로 CSV 읽는 코드를 보여줘."
MENU_JSON = (
    '{"items": [{"category": "한식", "name": "비빔밥"}, '
    '{"category": "중식", "name": "볶음밥"}, {"category": "일식", "name": "우동"}]}'
)
CODE_ANSWER = "CSV를 한 줄씩 읽어요.\n\n```python\nimport csv\n```"


def fake_model(*responses):
    pending = iter(responses)
    questions = []

    def invoke(prompt):
        questions.append(prompt.to_messages()[-1].content)
        return AIMessage(content=next(pending))

    return RunnableLambda(invoke), questions


class GraphTests(unittest.TestCase):
    def test_each_question_runs_only_one_answer_node(self):
        cases = [
            (TEXT_QUESTION, ["general", "text", "패키지를 실습별로 설치해요."],
             ["classify", "decide_format", "answer_text"]),
            (MENU_QUESTION, ["general", "json", MENU_JSON],
             ["classify", "decide_format", "answer_json"]),
            (CODE_QUESTION, ["coding", CODE_ANSWER], ["classify", "answer_code"]),
        ]
        for question, responses, steps in cases:
            with self.subTest(question=question):
                model, calls = fake_model(*responses)
                result = ask(question, model=model)
                self.assertEqual(result["steps"], steps)
                self.assertEqual(calls, [question] * len(responses))
                self.assertNotIn("error", result)
                self.assertIn(f"모델 호출 {len(steps)}회", run_summary(result))
                if steps[-1] == "answer_json":
                    self.assertEqual([item["category"] for item in result["items"]], ["한식", "중식", "일식"])
                else:
                    self.assertEqual(result["answer"], responses[-1])

    def test_invalid_route_stops_before_an_answer(self):
        for responses, steps in [
            (["answer_code"], ["classify"]),
            (["general", "yaml"], ["classify", "decide_format"]),
        ]:
            with self.subTest(responses=responses):
                model, calls = fake_model(*responses)
                result = ask(TEXT_QUESTION, model=model)
                self.assertEqual(result["steps"], steps)
                self.assertEqual(len(calls), len(steps))
                self.assertIn("error", result)
                self.assertNotIn("answer", result)
                self.assertNotIn("items", result)

    def test_bad_json_does_not_reach_the_screen(self):
        for response, error in [
            (MENU_JSON[:-1], "JSON 문법"),
            ('{"menus": []}', "items 필드"),
            ('{"items": []}', "하나 이상"),
            ('{"items": [{"category": "한식"}]}', "category와 name"),
            ('{"items": [{"category": "한식", "name": 2}]}', "빈칸이 아닌"),
        ]:
            with self.subTest(response=response):
                model, calls = fake_model("general", "json", response)
                result = ask(MENU_QUESTION, model=model)
                self.assertEqual(result["steps"], ["classify", "decide_format", "answer_json"])
                self.assertEqual(len(calls), 3)
                self.assertIn(error, result["error"])
                self.assertNotIn("items", result)
                self.assertNotIn("answer", result)

    def test_json_wrapped_in_a_code_block(self):
        for response, error in [
            (f"```json\n{MENU_JSON}\n```", None),
            (f"```json\n{MENU_JSON[:-1]}\n```", "JSON 문법"),
        ]:
            with self.subTest(response=response):
                model, calls = fake_model("general", "json", response)
                result = ask(MENU_QUESTION, model=model)
                self.assertEqual(len(calls), 3)
                if error is None:
                    self.assertNotIn("error", result)
                    self.assertEqual([item["name"] for item in result["items"]], ["비빔밥", "볶음밥", "우동"])
                else:
                    self.assertIn(error, result["error"])
                    self.assertNotIn("items", result)

    def test_non_food_categories_use_the_same_fields(self):
        model, calls = fake_model("general", "json", '{"items": [{"category": "소설", "name": "토지"}]}')
        result = ask("갈래별로 골라 볼 수 있게 읽을 책을 추천해 줘.", model=model)
        self.assertEqual(result["items"], [{"category": "소설", "name": "토지"}])
        self.assertEqual(len(calls), 3)

    def test_cli_prints_code_and_path(self):
        model, _ = fake_model("coding", CODE_ANSWER)
        output = io.StringIO()
        with patch("graph.live_model", return_value=model), patch("sys.argv", ["graph.py", CODE_QUESTION]):
            with redirect_stdout(output):
                main()
        self.assertIn("START → classify → answer_code → END · 모델 호출 2회", output.getvalue())
        self.assertIn("```python", output.getvalue())

    def test_app_filters_the_saved_result_without_calling_the_model_again(self):
        model, calls = fake_model("general", "json", MENU_JSON)
        with patch("graph.live_model", return_value=model):
            app_file = Path(__file__).with_name("app.py")
            app = AppTest.from_file(str(app_file), default_timeout=30).run()
            self.assertFalse(app.exception)
            self.assertEqual(calls, [])

            app.text_area[0].set_value(MENU_QUESTION)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertIn("모델 호출 3회", app.caption[0].value)
            self.assertEqual(list(app.table[0].value["이름"]), ["비빔밥", "볶음밥", "우동"])

            app.multiselect[0].set_value(["일식"]).run()
            self.assertFalse(app.exception)
            self.assertEqual(list(app.table[0].value["이름"]), ["우동"])
            self.assertEqual(calls, [MENU_QUESTION] * 3)


if __name__ == "__main__":
    unittest.main()
