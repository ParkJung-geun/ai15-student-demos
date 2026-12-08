---
name: setup-thursday-langgraph-env
description: Use for Thursday LangGraph lab setup, Python virtual environment setup, running examples, or troubleshooting import errors. 목요일 LangGraph 실습 설치, 가상환경 설정, 예제 실행, 가져오기 오류를 해결할 때 사용합니다.
---

# 목요일 LangGraph 실습 환경 설정

1. `app.py`와 `requirements.txt`가 있는 `demos/week-01-thursday-langgraph`에서 시작합니다. 같은 폴더의 `.venv`가 Python 3.11이면 재사용합니다. `.venv`가 없으면 Python 3.11로 만들고 패키지를 설치합니다.

   | 터미널 | 가상환경 만들기 | 패키지 설치 |
   | --- | --- | --- |
   | Windows PowerShell | `py -3.11 -m venv .venv` | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` |
   | macOS | `python3.11 -m venv .venv` | `./.venv/bin/python -m pip install -r requirements.txt` |

   Python 3.11이 없거나 기존 `.venv`의 버전이 다르면 교육생에게 현재 상태를 알려 주세요. 기존 폴더를 덮어쓰지 않습니다.

2. 설치와 실행에는 항상 Windows의 `.\.venv\Scripts\python.exe` 또는 macOS의 `./.venv/bin/python`을 사용합니다. 가져오기 오류가 나면 `-m pip --version`으로 설치 경로를, `-c "import sys; print(sys.executable); print(sys.version)"`으로 실행 경로와 버전을 확인합니다. 둘 다 실습 폴더의 같은 가상환경을 가리켜야 합니다.
3. [README의 키 없이 설치 확인하기](../../../README.md#키-없이-설치-확인하기) 명령으로 `examples/01_function_nodes.py`, `examples/02_if_branch.py`, `examples/03_count_loop.py`를 실행합니다. 01은 `count`가 1, 02는 `coding`과 `general` 두 경로, 03은 반복 3회와 `count` 3이 나오면 됩니다.
4. 04~09나 `graph.py`, `app.py`를 요청받으면 [README의 API 키 연결하기](../../../README.md#api-키-연결하기)를 안내합니다. `.env`가 없을 때만 `.env.example`을 `.env`로 복사합니다. 교육생이 `ANTHROPIC_API_KEY`와 `OPENAI_API_KEY` 중 필요한 키를 직접 넣도록 안내합니다. 04·06·09와 `graph.py`·`app.py`는 Anthropic 키, 05·08은 OpenAI 키, 07은 두 키가 필요합니다. 실제 키는 채팅·콘솔에 표시하거나 Git에 올리지 않습니다. 09에서 쓰는 `sqlite3`는 Python에 들어 있으므로 따로 설치하지 않습니다.
5. Streamlit 앱은 Windows에서 `.\.venv\Scripts\python.exe -m streamlit run app.py`, macOS에서 `./.venv/bin/python -m streamlit run app.py`로 실행합니다.

교육생에게 사용한 Python 경로와 버전, 실행한 예제의 결과를 알려 주세요. 앱을 띄웠다면 터미널에 표시된 **Local URL**도 알려 주세요.
