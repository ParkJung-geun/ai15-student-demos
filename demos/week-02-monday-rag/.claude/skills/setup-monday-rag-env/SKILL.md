---
name: setup-monday-rag-env
description: 월요일 RAG 실습 설치, Python 가상환경 설정, 예제 실행, 모듈 가져오기 오류를 해결할 때 사용합니다.
---

# 월요일 RAG 실습 환경 설정

1. `requirements.txt`와 `examples/01_embedding.py`가 있는 `demos/week-02-monday-rag`를 엽니다. 같은 폴더에 `.venv`가 있으면 가상환경 Python의 `--version`으로 3.11인지 확인합니다. Python 3.11 `.venv`는 재사용하고, `.venv`가 없으면 새로 만듭니다.

   | 터미널 | 가상환경 만들기 | 패키지 설치 |
   | --- | --- | --- |
   | Windows PowerShell | `py -3.11 -m venv .venv` | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` |
   | macOS | `python3.11 -m venv .venv` | `./.venv/bin/python -m pip install -r requirements.txt` |

   Python 3.11이 없거나 기존 `.venv` 버전이 다르면 현재 상태를 교육생에게 알려 주세요. 기존 환경은 먼저 확인하고 사용합니다.

2. Windows의 `.\.venv\Scripts\python.exe` 또는 macOS의 `./.venv/bin/python`으로 `examples/03_keyword_search.py`를 실행합니다. `돌려받`의 결과가 `[]`이고 `환불`로 찾은 FAQ가 한 줄 나오면 정상입니다. 가져오기 오류가 나면 같은 Python에서 `-m pip --version`으로 패키지 설치 경로를 확인합니다.
3. 실습 폴더에 `.env`가 없을 때만 `.env.example`을 `.env`로 복사합니다. 01·02·04는 임베딩용 `OPENAI_API_KEY`가 필요합니다. 05은 임베딩용 `OPENAI_API_KEY`와 Claude 답변용 `ANTHROPIC_API_KEY`가 모두 필요합니다. 기존 `.env`가 있으면 교육생이 빠진 항목만 추가하게 안내합니다. 키를 채팅·콘솔에 표시하거나 Git에 올리지 않습니다.
4. 같은 Python으로 `examples/05_first_rag.py`를 실행합니다. 환불 질문에서 검색 1위 원문, Claude에 보내는 입력, 답변을 확인합니다. 목성 질문에는 ‘자료에 없어요.’가 나오는지 확인합니다.

교육생에게 사용한 Python 경로와 버전, 실행한 예제와 결과를 알려 주세요. 예제별 결과는 실습 폴더의 `README.md`를 참고합니다.
