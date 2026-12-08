# 2주차 화요일 · PDF로 만드는 RAG 정리

> 2026년 12월 8일 수업 정리 노트  
> 실습 질문: **"튀김하고 남은 식용유는 어디에 버려요?"**  
> 자료: 분리배출 기준표 PDF (`recycling.pdf`, 기후에너지환경부훈령 제18호 별표 1)  
> 코드: [`demos/week-02-tuesday-pdf-rag`](../demos/week-02-tuesday-pdf-rag)  
> 함께 보기: [AI 모델 종류 정리](ai-model-types.md) (임베딩·리랭커·LLM·멀티모달) · [강사님 썸머리 노트](week-02-tuesday-instructor-summary.md)

---

## 0. 한눈에 보기

오늘 배운 전체 흐름이에요. **저장(01~02)** 은 한 번만 하고, **검색·답변(03~07)** 은 질문할 때마다 해요.

```mermaid
flowchart LR
    subgraph 저장["📦 저장 단계 · 한 번만"]
        PDF["recycling.pdf"] --> C["01 청크 나누기<br/>표의 행 단위"]
        C --> E1["E5 임베딩<br/>숫자 384개"]
        E1 --> DB[("02 SQLite 벡터 DB<br/>청크 43개")]
    end

    subgraph 질문["🔎 검색·답변 단계 · 질문마다"]
        Q["질문"] --> E2["E5 임베딩"]
        E2 --> S["03 코사인 거리로 검색<br/>TOP_K · MAX_DISTANCE"]
        S --> CK{"05 답변 점검<br/>근거 있음? 장소 있음?"}
        CK -- 통과 --> A["답변 + 출처 쪽"]
        CK -- 실패 --> H["답변 보류"]
    end

    DB --> S
```

| 번호 | 파일 | 한 줄 요약 | 누가 |
|---|---|---|---|
| 01 | `01_chunk.py` | PDF 8쪽 폐식용유 청크와 임베딩 384개 출력 | 직접 실습 |
| 02 | `02_store.py` | 청크 43개를 `basics-vectors.sqlite3`에 저장 | 직접 실습 |
| 03 | `03_search.py` | 질문과 가까운 청크를 거리순으로 검색 | 직접 실습 |
| 05 | `05_check.py` | 초안에 근거와 장소가 다 있는지 점검 (Self-RAG 흉내) | 강사 시연 |
| 06 | `06_langgraph.py` | 검색 → 초안 → 점검 → 답변/보류를 LangGraph로 분기 | 선택 |
| 07 | `07_langgraph_sqlite.py` | 06의 흐름을 02의 SQLite DB와 03의 검색 함수로 연결 | 선택 |
| 08 | `08_metadata.py` | 청크에 권한을 붙여 볼 수 있는 것만 검색 | 강사 시연 |
| 07+08 | (설계 예시) | 07 그래프에 08 권한 필터를 넣어 볼 수 있는 근거로만 답변 | 슬라이드 19 |
| - | `search_pdf.py` | BM25 + 벡터 검색을 RRF로 합치고 BGE로 리랭크 | 강사 시연 |

---

## 1. 임베딩 · 문장을 숫자로

문서와 질문을 **같은 모델(E5)** 로 숫자 배열(벡터)로 바꾸면, 뜻이 비슷한 글은 숫자도 비슷해져요. 그래서 숫자끼리 가까운 글을 찾으면 뜻이 가까운 글을 찾는 셈이에요.

```mermaid
flowchart LR
    T1["passage: 식용유 · 폐식용유<br/>이물질이 섞이지 않게 모아<br/>… 전용수거함 등에 배출"] --> M["E5 모델<br/>multilingual-e5-small"]
    T2["query: 튀김하고 남은<br/>식용유는 어디에 버려요?"] --> M
    M --> V1["[0.0837, -0.0142, … ]<br/>384개"]
    M --> V2["[ … ]<br/>384개"]
    V1 -.가까움.- V2
```

- 문서에는 `passage:`, 질문에는 `query:`를 앞에 붙여서 넣어요. E5 모델의 사용 규칙이에요.
- 모델은 Node.js(`infer.cjs`)에서 ONNX로 실행돼요. 그래서 Node.js가 필요해요.

---

## 2. 청크 · 어디에서 자를까

검색은 문서 전체가 아니라 **청크(조각)** 단위로 해요. 자르는 방법은 세 가지예요.

```mermaid
flowchart TB
    D["긴 문서"] --> F["고정 길이<br/>일정한 글자 수로 자르기<br/>앞 청크 끝을 겹칠 수 있음 · overlap"]
    D --> S["문서 구조<br/>문단·표의 행에서 자르기<br/>✅ 오늘 실습: 품목별 표 행"]
    D --> M["의미 단위<br/>주제가 바뀌는 곳에서 자르기<br/>예: 식용유 → 건전지"]
```

- 오늘 PDF는 표라서 **표의 한 행 = 청크 하나**로 잘랐어요.
- 청크 ID `8:8`은 **8쪽의 8번째 행**이라는 뜻이에요.

---

## 3. 벡터 DB에 저장 (02)

```mermaid
erDiagram
    chunks {
        TEXT id PK "8:8 (쪽:행)"
        TEXT text "원문"
        TEXT pages "8"
        BLOB vector "384차원 임베딩"
    }
```

원문과 쪽 번호를 벡터와 **같이** 저장해야, 검색 결과에서 원문과 출처를 바로 보여 줄 수 있어요.

---

## 4. 검색 · 질문과 가까운 벡터 찾기 (03)

```mermaid
sequenceDiagram
    actor U as 사용자
    participant P as 03_search.py
    participant E as E5 모델
    participant DB as SQLite (sqlite-vec)

    U->>P: 튀김하고 남은 식용유는 어디에 버려요?
    P->>E: query: 질문
    E-->>P: 질문 벡터 384개
    P->>DB: 코사인 거리순으로 TOP_K개 (PAGE 조건)
    DB-->>P: 후보 3개 + 거리
    P->>P: 거리 ≤ MAX_DISTANCE(0.150)만 통과
    P-->>U: 1위 8:8 · 8쪽 · 거리 0.140 ✅
```

### 코사인 거리

```mermaid
flowchart LR
    A["두 벡터 사이 각도 작음"] --> B["코사인 유사도 큼"] --> C["코사인 거리 작음<br/>= 뜻이 가까움"]
```

- **코사인 거리 = 1 − 코사인 유사도**
- 거리 0.150 이하 = 유사도 0.850 이상

### 검색 결과를 조절하는 손잡이 3개

| 설정 | 뜻 | 바꿔 보기 |
|---|---|---|
| `TOP_K` | 최대 후보 수 | 3 → 5로 늘리면 후보가 더 많아져요 |
| `MAX_DISTANCE` | 통과시킬 거리 상한 | 0.150 → 0.100으로 낮추면 더 엄격해져서 0개가 될 수도 있어요 |
| `PAGE` | 메타데이터 필터 | `PAGE = 8`이면 8쪽 청크 안에서만 찾아요 |

실제 결과 (후보 3개 → 통과 1개):

| 순위 | 청크 | 쪽 | 거리 | 통과 |
|---|---|---|---|---|
| 1 | 8:8 식용유·폐식용유 | 8 | 0.140 | ✅ |
| 2 | 3:2 합성수지 용기 | 3 | 0.158 | ❌ |
| 3 | 2:1 유리병 | 2 | 0.164 | ❌ |

---

## 5. 메타데이터 · 권한 필터 (08)

같은 DB라도 **사용자 권한**에 따라 볼 수 있는 청크를 다르게 해요. 검색 전에 `WHERE access_level <= 내 권한`으로 걸러요.

```mermaid
flowchart LR
    subgraph DB["벡터 DB"]
        A["8:8 · 8쪽<br/>권한 0"]
        B["3:2 · 3쪽<br/>권한 1"]
    end
    U0["👤 공개 사용자<br/>권한 0"] --> A
    U1["🧑‍🏫 강사<br/>권한 1"] --> A
    U1 --> B
```

---

## 6. 하이브리드 검색 (search_pdf.py · 시연)

키워드 검색과 벡터 검색은 잘 찾는 게 서로 달라서 둘을 합쳐요.

```mermaid
flowchart TB
    Q["질문"] --> K["BM25 키워드 검색<br/>겹치는 글자 조각 · 2글자씩"]
    Q --> V["벡터 검색<br/>뜻이 가까운 표현"]
    K --> R["RRF로 순위 합치기<br/>점수 += 1 / (60 + 순위)"]
    V --> R
    R --> C["상위 8개 후보"]
    C --> B["BGE 리랭커<br/>질문 + 원문을 함께 보고 재채점"]
    B --> F["최종 순위"]
```

- **RRF**: 점수 단위가 다른 두 검색을, 점수 대신 **순위**로 합치는 방법이에요.
- **리랭크**: 임베딩 검색은 질문과 청크를 따로 숫자로 바꾸지만, BGE 리랭커는 둘을 **함께** 읽고 관련성을 매겨서 더 정확해요. 대신 느려서 후보 8개에만 써요.

---

## 7. 근거 위치 실험 · Lost in the Middle

> Liu 외, *Lost in the Middle*, TACL 2024

질문과 자료는 그대로 두고 **정답 문서의 위치만** 앞·중간·뒤로 옮겼더니, 일부 모델은 **중간**에 놓인 근거를 잘 쓰지 못했어요.

```mermaid
flowchart LR
    F["정답 문서가 맨 앞<br/>✅ 잘 씀"] --- M["정답 문서가 중간<br/>⚠️ 정확도가 떨어짐"] --- L["정답 문서가 맨 뒤<br/>🙂 비교적 잘 씀"]
```

> 가로축은 정답 문서의 위치, 세로축은 정확도인 논문 그림에서 **U자 모양**이 나와요. 실제 수치는 논문 그림 1·5를 보세요.

**교훈:** 검색 결과를 많이 넣는다고 좋은 게 아니에요. 정말 관련 있는 것만 골라서(`TOP_K`, `MAX_DISTANCE`, 리랭크) **앞쪽에** 두는 게 중요해요.

---

## 8. 나이브 RAG vs Self-RAG

### 나이브 RAG가 놓치는 것

```mermaid
flowchart LR
    Q["질문"] --> S["검색 1위"] --> A["그대로 답변"]
    S -.-> W1["⚠️ 1위에 답할 근거가<br/>없을 수 있음"]
    A -.-> W2["⚠️ 원문엔 맞지만<br/>질문 조건을 빠뜨릴 수 있음"]
```

### Self-RAG · 답하기 전에 스스로 점검 (05)

> Asai 외, *Self-RAG* 원 논문

논문의 Self-RAG는 **검색이 필요한가 → 찾은 문서가 관련 있나 → 답이 근거로 뒷받침되나 → 답이 쓸모 있나**, 이 네 가지를 판단해요. 05번 실습은 이 중 두 가지를 **글자 비교**로 흉내 내요.

```mermaid
flowchart TB
    D["초안: 이물질이 섞이지 않게 모아"] --> E{"has_evidence<br/>초안이 근거 문장 안에 있나?"}
    E -- 예 --> L{"has_location<br/>'전용수거함'이 들어 있나?"}
    E -- 아니오 --> H["답변 보류"]
    L -- 예 --> OK["초안 출력"]
    L -- 아니오 --> H
```

- 기본 초안은 **근거는 있지만 장소가 빠져서** `답변 보류`가 나와요.
- 초안을 `전용수거함에 배출합니다.`로 바꾸면 두 조건을 다 통과해서 답변이 출력돼요.

---

## 9. LangGraph로 RAG 흐름 연결 (06 · 07)

### 그래프 구조

```mermaid
flowchart TB
    START(["START"]) --> search["search<br/>DB에서 가장 가까운 청크 1개<br/>거리 > 0.150이면 빈 값"]
    search --> draft["draft<br/>찾은 원문으로 초안 작성"]
    draft --> check{"check · 분기 함수<br/>답이 비었거나<br/>'아파트'가 들어 있나?"}
    check -- done --> END(["END"])
    check -- hold --> hold["hold<br/>'자료에 없어요.'"]
    hold --> END
```

### State · 노드들이 같이 쓰는 메모장

```mermaid
classDiagram
    class State {
        question: str  사용자 질문
        source: str  search가 찾은 원문
        pages: str  원문의 PDF 쪽
        answer: str  최종 답
    }
```

- `TypedDict, total=False` → 처음엔 `question`만 넣고, 나머지는 노드가 채워요.
- 노드는 **바꿀 키만** 딕셔너리로 반환해요. LangGraph가 기존 State에 합쳐 줘요.
- `check`는 노드가 아니라 **분기 함수**예요. State를 바꾸지 않고 `"done"` / `"hold"`만 돌려줘요.

### 실제 실행에서 State가 바뀌는 과정 (07)

**질문 1 · "튀김하고 남은 식용유는 어디에 버려요?"**

```mermaid
sequenceDiagram
    participant S as State
    participant search
    participant draft
    participant check

    Note over S: question = 튀김하고 남은 식용유는…
    search->>S: source = 이물질이 섞이지 않게 모아 … 전용수거함 등에 배출<br/>pages = 8
    draft->>S: answer = (source와 같은 문장)
    check-->>check: 답 있음 · 아파트 없음 → done
    Note over S: 출력: 답변 + 출처 recycling.pdf 8쪽
```

**질문 2 · "우리 아파트 식용유 수거함은 몇 동 앞에 있어요?"**

```mermaid
sequenceDiagram
    participant S as State
    participant search
    participant draft
    participant check
    participant hold

    Note over S: question = 우리 아파트 식용유 수거함은…
    search->>S: source = "" (거리 0.150 넘음)
    draft->>S: answer = ""
    check-->>check: 답이 비었음 → hold
    hold->>S: answer = 자료에 없어요.<br/>pages = ""
    Note over S: 출력: 자료에 없어요.
```

> 💡 PDF에 없는 정보는 **지어내지 않고 보류**하는 게 RAG의 핵심 안전장치예요.

---

## 10. 볼 수 있는 근거로만 답변하기 (07 + 08 · 설계 예시)

> 수업 슬라이드 19장. 07번(LangGraph 검색)과 08번(권한 필터)을 **연결한 설계 예시**예요. 따로 실행하는 예제 파일은 없어요.

핵심은 **검색하기 전에 먼저 권한으로 거르는 것**이에요. 08번의 `WHERE access_level <= ?`를 07번의 `search` 노드 안에 넣으면, 사용자가 볼 수 없는 청크는 처음부터 후보에도 들어가지 않아요.

```mermaid
flowchart TB
    START(["START<br/>question + 사용자 권한"]) --> search["search<br/>① WHERE access_level <= 내 권한<br/>② 남은 청크 중 거리순 1개<br/>③ 거리 > 0.150이면 빈 값"]
    search --> draft["draft<br/>찾은 원문으로 초안"]
    draft --> check{"check<br/>근거가 있나?"}
    check -- done --> END(["END<br/>답변 + 출처"])
    check -- hold --> hold["hold<br/>답변 보류"]
    hold --> END
```

### 같은 질문, 다른 사용자

강사 전용 청크(권한 1)에만 있는 내용을 물었을 때:

```mermaid
flowchart LR
    subgraph DB["벡터 DB"]
        A["8:8 · 권한 0<br/>공개 청크"]
        B["3:2 · 권한 1<br/>강사 전용 청크"]
    end

    U0["👤 공개 사용자 · 권한 0"] -->|"검색 범위"| A
    U1["🧑‍🏫 강사 · 권한 1"] -->|"검색 범위"| A
    U1 -->|"검색 범위"| B

    A -.->|"질문과 관련 없음"| R0["근거 없음 → 답변 보류"]
    B -.->|"근거 찾음"| R1["답변 + 출처"]
```

| 사용자 | 검색 대상 | 결과 |
|---|---|---|
| 공개 사용자 (권한 0) | 권한 0 청크만 | 강사 전용 내용은 **애초에 검색되지 않음** → 답변 보류 |
| 강사 (권한 1) | 권한 0 + 1 청크 | 강사 전용 청크에서 근거를 찾아 답변 |

### 왜 "검색 전에" 걸러야 할까? (정리하며 덧붙인 설명)

```mermaid
flowchart LR
    subgraph 나쁜예["❌ 검색 후 거르기"]
        direction TB
        X1["전체 청크에서 Top-K"] --> X2["그중 권한 없는 것 제거"] --> X3["후보가 0개가 되거나<br/>LLM 입력에 섞여 새어 나갈 위험"]
    end
    subgraph 좋은예["✅ 검색 전에 거르기 · 슬라이드 19"]
        direction TB
        Y1["WHERE access_level <= 내 권한"] --> Y2["볼 수 있는 청크에서만 Top-K"] --> Y3["볼 수 없는 내용은<br/>답변에 섞일 수 없음"]
    end
```

> 💡 RAG에서 권한은 **답변을 만든 뒤가 아니라 검색 단계에서** 지켜야 해요. 한 번 LLM에 들어간 근거는 답변에 섞여 나올 수 있기 때문이에요.

---

## 11. 실행 방법 메모

```powershell
# demos/week-02-tuesday-pdf-rag/examples 폴더에서
python .\01_chunk.py
python .\02_store.py
python .\03_search.py
python .\05_check.py
python .\07_langgraph_sqlite.py
python .\08_metadata.py
```

- 01번은 내부에서 `node`를 부르기 때문에 **Node.js**가 설치되어 있어야 해요.
- 02번은 저장 개수만 출력해요. 저장된 청크는 `python .\my_02_chunks.py`로 볼 수 있어요.
- 06·07번은 `pip install langgraph==1.2.25`가 필요해요.

## 핵심 용어

| 용어 | 뜻 |
|---|---|
| RAG | 검색(Retrieval)한 근거를 붙여서 답을 만드는(Generation) 방식 |
| 청크 | 검색 단위로 잘라 낸 문서 조각 |
| 임베딩 | 글을 뜻이 담긴 숫자 배열로 바꾼 것 (E5는 384차원) |
| 벡터 DB | 임베딩을 저장하고 거리로 검색하는 DB (오늘은 SQLite + sqlite-vec) |
| 코사인 거리 | 1 − 코사인 유사도. 작을수록 가까움 |
| Top-K | 가져올 최대 후보 수 |
| Threshold | 통과 기준 거리 (`MAX_DISTANCE`) |
| 메타데이터 필터 | 쪽·권한 같은 부가 정보로 검색 범위를 좁히는 것 |
| BM25 | 겹치는 단어(글자 조각)로 점수를 매기는 키워드 검색 |
| RRF | 여러 검색의 순위를 합치는 방법 |
| 리랭커 | 질문과 후보를 함께 읽고 다시 순위를 매기는 모델 (BGE) |
| Self-RAG | 답하기 전에 근거·관련성 등을 스스로 점검하는 RAG |
| LangGraph | 노드와 분기로 AI 작업 흐름을 그래프로 만드는 라이브러리 |
