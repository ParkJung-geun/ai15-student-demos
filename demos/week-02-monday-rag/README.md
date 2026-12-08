# 2주차 월요일 · NotebookLM에서 첫 RAG까지

지난주에는 LangChain으로 프롬프트 → 모델 → 출력을 잇는 파이프라인을 만들고, LangGraph에서 노드를 이어 작업을 분기하거나 반복했습니다. 오늘은 그 흐름에 **우리 자료에서 질문에 맞는 내용을 찾는 단계**를 붙입니다.

> 제가 낸 수업료를 돌려받으려면 어떻게 해야 하나요?

가상 수업 공지를 보지 못한 LLM은 모른다고 답하거나 신청 메뉴와 기한을 그럴듯하게 꾸며 답할 수 있습니다. 모델이 사실처럼 꾸며 낸 답을 **할루시네이션**이라고 부릅니다.

## 수업 순서

```mermaid
flowchart LR
    B["LLM의 한계"] --> C["NotebookLM 인용"]
    C --> D["RAG 정의"] --> E["임베딩·유사도·청크"]
    E --> F["벡터 DB와 검색"] --> G["FAQ 10개 PoC"] --> H["입력 전후 비교"]
```

## NotebookLM에서 인용 확인하기

NotebookLM은 Google 도움말에서 Gemini Notebook이라는 이름도 씁니다.

1. [NotebookLM](https://notebook.google.com/)에서 새 노트북을 엽니다.
2. **소스 추가**에서 [실습용 FAQ 10개](faq-notebooklm.txt)를 텍스트 파일로 올리거나 내용을 복사해 붙여넣습니다.
3. “제가 낸 수업료를 돌려받으려면 어떻게 해야 하나요?”를 입력한 뒤 답변에 달린 인용을 클릭합니다.
4. 원문에서 **수업 포털의 환불 신청 메뉴**와 **첫 수업 전날 오후 6시**를 찾아 답변과 대조합니다. 짧은 자료는 인용을 열면 문서 전체가 표시될 수 있습니다.

[Google · 소스 추가](https://support.google.com/gemininotebook/answer/16215270?hl=ko) · [Google · 채팅과 인용](https://support.google.com/gemininotebook/answer/16179559?hl=ko)

## 관련 자료를 찾아 답하는 RAG

RAG는 질문에 맞는 자료를 찾고, 그 자료를 프롬프트에 붙여 모델이 근거를 읽고 답하게 하는 방법입니다. 프롬프트는 모델에 보내는 입력입니다.

## 임베딩과 코사인 유사도

**임베딩**은 글을 숫자 목록인 **벡터**로 표현하는 방법입니다. 글을 벡터로 바꾸는 일을 벡터화라고 합니다. 질문과 자료를 같은 모델로 벡터화하면 뜻이 얼마나 비슷한지 숫자로 비교할 수 있습니다. **코사인 유사도**는 두 벡터의 방향을 비교하는 점수입니다. 방향이 비슷할수록 1에 가까워집니다.

## 문서를 청크로 나누기

긴 문서는 문단, 제목, 주제처럼 뜻이 이어지는 곳을 기준으로 나눕니다. 글자 수나 토큰 수처럼 길이를 정해 자르기도 합니다. 이렇게 나눈 조각을 **청크**라고 부릅니다. 너무 짧으면 문맥을 잃고, 너무 길면 질문과 관계없는 내용까지 따라옵니다. 공용 FAQ 10개는 항목마다 이미 청크 하나라 따로 자르지 않습니다.

### chunk_size와 chunk_overlap

- `chunk_size`는 한 청크에 담는 텍스트 크기입니다.
- `chunk_overlap`은 이웃 청크가 공유하는 텍스트 크기입니다.

[`00_chunk_overlap.py`](examples/00_chunk_overlap.py)는 `ABCDEFGHIJKL`을 문자 단위로 자릅니다. 도구에 따라 토큰 수를 쓰기도 합니다. `(5, 2)`를 기준으로 겹치는 크기만 `0`으로 바꿔 보고, 다시 기준으로 돌아와 청크 크기만 `7`로 바꿔 보세요.

| (chunk_size, chunk_overlap) | 시작:끝과 잘린 글 |
|---|---|
| (5, 2) | `0:5 ABCDE` / `3:8 DEFGH` / `6:11 GHIJK` / `9:12 JKL` |
| (5, 0) | `0:5 ABCDE` / `5:10 FGHIJ` / `10:12 KL` |
| (7, 2) | `0:7 ABCDEFG` / `5:12 FGHIJKL` |

`0:5`는 0번 문자부터 5번 직전까지입니다. `(5, 2)`에서 첫 두 조각은 **DE**를 공유합니다. 끝 위치는 문자열 길이를 넘지 않게 하고, 마지막 문자까지 읽으면 멈춥니다.

Python에서 `python examples/00_chunk_overlap.py`를 실행해 출력을 확인하세요. API 키와 추가 패키지는 필요 없습니다.

앞 청크 끝의 일부를 다음 청크 첫머리에 겹쳐 넣으면, 조각 하나만 찾아도 앞 문장의 맥락을 알 수 있습니다.

| 청크 1 | 청크 2 |
|---|---|
| 결제 내역은 포털에서 봅니다.<br>**환불은 포털에서 신청합니다.** | **환불은 포털에서 신청합니다.**<br>기한은 첫 수업 전날 오후 6시입니다. |

## 임베딩 모델과 벡터 DB

임베딩 모델은 글을 숫자 목록으로 바꿉니다. 벡터 DB는 문서와 벡터를 저장하고 질문 벡터와 가까운 후보를 찾습니다. `pgvector`는 PostgreSQL에 벡터 검색을 더하는 확장입니다. 이번 PoC에서는 FAQ 10개를 리스트에 두고 직접 비교합니다. [pgvector 공식 문서](https://github.com/pgvector/pgvector#querying)

## 키워드 검색과 시맨틱 검색

같은 환불 질문과 FAQ 10개를 사용합니다. 키워드 검색에서 `돌려받`은 결과가 비고 `환불`은 한 줄이 나옵니다. 시맨틱 검색은 질문과 청크의 뜻을 비교해 점수 순으로 보여 줍니다.

## FAQ 10개 PoC

코드 실습은 **01 → 02 → 03 → 04 → 05** 순서로 실행합니다. [설치](#python-311로-설치하기) · [API 키](#api-키-연결하기) · [실행 명령](#예제-실행하기)

| 파일 | 화면에서 확인할 것 |
|---|---|
| [01_embedding.py](examples/01_embedding.py) | 문장 하나를 바꾼 숫자 1,536개 중 앞의 다섯 개 |
| [02_cosine_similarity.py](examples/02_cosine_similarity.py) | ‘환불하고 싶어요’와 비교해 ‘돈 돌려받고 싶어요’가 ‘오늘 날씨 좋네요’보다 높은 점수 |
| [03_keyword_search.py](examples/03_keyword_search.py) | `돌려받`은 `[]`, `환불`은 FAQ 한 줄 |
| [04_semantic_search.py](examples/04_semantic_search.py) | 같은 환불 질문의 검색 1위 원문과 점수 |
| [05_first_rag.py](examples/05_first_rag.py) | 질문만 담은 입력, 검색 1위 원문, Claude에 보낸 입력, 답변 |

05는 FAQ 10개를 한 번 임베딩하고, 다음 질문에서는 질문 벡터만 새로 만듭니다. 1위 점수가 0.40 이상이면 원문 한 조각과 질문을 Claude Haiku 4.5에 보냅니다. 0.40 미만이면 Claude를 부르기 전에 “자료에 없어요.”라고 응답합니다. 점수가 충분해도 찾은 글에서 답을 확인할 수 없다면 같은 문구로 답하도록 요청합니다. 0.40은 이번 실습 기준입니다.

콘솔에서 질문만 담은 입력, 찾아낸 원문과 질문을 담은 입력, Claude 답변을 차례로 보세요. 답변의 메뉴와 기한을 FAQ 원문과 대조합니다. 목성 질문은 검색 1위가 나와도 점수가 낮으면 답을 보류합니다.

## Python 3.11로 설치하기

저장소 루트에서 `cd demos/week-02-monday-rag`로 이동합니다. 실습 폴더에 Python 3.11 가상환경 `.venv`를 만들고 패키지를 설치합니다. 같은 폴더에 Python 3.11 `.venv`가 있다면 설치 명령부터 실행하세요.

| 터미널 | 가상환경 만들기 | 패키지 설치 |
| --- | --- | --- |
| Windows PowerShell | `py -3.11 -m venv .venv` | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` |
| macOS | `python3.11 -m venv .venv` | `./.venv/bin/python -m pip install -r requirements.txt` |

Claude Code에서는 저장소 루트와 실습 폴더에서 `/setup-monday-rag-env`로 설치 도움을 받을 수 있습니다. [설치 스킬](.claude/skills/setup-monday-rag-env/SKILL.md)

### 키 없이 설치 확인하기

Windows에서는 `.\.venv\Scripts\python.exe examples/03_keyword_search.py`, macOS에서는 `./.venv/bin/python examples/03_keyword_search.py`를 실행합니다. `돌려받`으로 검색하면 `[]`가 나오고, `환불`로 검색하면 FAQ 한 줄이 나옵니다.

### API 키 연결하기

| 예제 | 필요한 API 키 |
| --- | --- |
| 03 | 키 없이 실행 |
| 01·02·04 | `OPENAI_API_KEY` · `text-embedding-3-small`로 문장과 문서를 벡터로 바꿈 |
| 05 | `OPENAI_API_KEY` · 임베딩 / `ANTHROPIC_API_KEY` · Claude Haiku 4.5로 답변 생성 |

실습 폴더에 `.env`가 없을 때만 아래 명령으로 만듭니다. `.env`를 열고 실행할 예제에 필요한 항목의 `=` 뒤에 자신의 키를 입력하세요. 이미 `.env`가 있으면 기존 값을 보관하고 빠진 항목만 추가하세요. 실제 키는 채팅이나 GitHub에 올리지 마세요. [OpenAI 임베딩 문서](https://developers.openai.com/api/docs/guides/embeddings) · [Claude Haiku 4.5 모델 문서](https://platform.claude.com/docs/en/models/haiku-4-5/overview)

```powershell
# Windows PowerShell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

```bash
# macOS
test -f .env || cp .env.example .env
```

### 예제 실행하기

설치 확인에 쓴 명령에서 `examples/03_keyword_search.py`를 아래 파일 경로로 바꿔 실행합니다. 각 파일은 따로 실행할 수 있습니다.

```text
examples/01_embedding.py
examples/02_cosine_similarity.py
examples/03_keyword_search.py
examples/04_semantic_search.py
examples/05_first_rag.py
```

04의 기본 질문은 첫 화면과 같은 환불 질문입니다. 05 맨 위의 `questions`에는 환불 질문과 목성 질문이 들어 있습니다. 같은 파일에서 검색, 입력 만들기, Claude 호출을 차례로 따라가 보세요.

## 마무리 · Retrieval-Augmented Generation

Retrieval은 관련 자료 찾기, Augmented는 찾은 청크를 입력에 더하기, Generation은 모델이 자료를 읽고 답하기입니다.

| 질문만 담은 입력 | 찾은 청크와 질문을 함께 담은 입력 |
|---|---|
| 제가 낸 수업료를 돌려받으려면 어떻게 해야 하나요? | 자료 · 환불 신청은 첫 수업 전날 오후 6시까지 수업 포털의 환불 신청 메뉴에서 받습니다.<br>질문 · 제가 낸 수업료를 돌려받으려면 어떻게 해야 하나요? |

두 입력에는 같은 모델을 씁니다. 모델의 학습 결과와 자체 성능은 그대로입니다. 질문과 맞는 원문에 필요한 정보가 있으면 답변이 나아질 수 있습니다. 검색한 자료가 질문과 멀거나 내용이 틀리면 정답을 기대하기 어렵습니다.
