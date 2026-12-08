import os

from anthropic import Anthropic, DefaultHttpxClient as AnthropicHttpxClient
from dotenv import load_dotenv
from openai import DefaultHttpxClient, OpenAI
from faq import FAQ

load_dotenv()
client = OpenAI(
    base_url="https://api.openai.com/v1",
    http_client=DefaultHttpxClient(trust_env=False, follow_redirects=False),
)
model = "text-embedding-3-small"
threshold = 0.40
questions = [
    "제가 낸 수업료를 돌려받으려면 어떻게 해야 하나요?",
    "목성의 위성은 모두 몇 개인가요?",
]

# FAQ 한 항목을 한 조각으로 보고, 10개를 한 번만 임베딩합니다.
documents = client.embeddings.create(model=model, input=FAQ).data
for question in questions:
    # 같은 모델로 질문을 바꿔 FAQ 벡터와 방향을 비교합니다.
    query = client.embeddings.create(model=model, input=question).data[0].embedding
    # 이 모델은 벡터 길이를 1로 맞춰 돌려줍니다. 아래 내적이 코사인 유사도입니다.
    scores = [sum(a * b for a, b in zip(query, doc.embedding)) for doc in documents]
    best = scores.index(max(scores))
    document = FAQ[best]

    print(f"\n질문만 담은 입력\n{question}")
    print(f"\n검색 1위 ({scores[best]:.3f})\n{document}")
    # 가장 높은 점수도 낮으면 원문을 Claude에 보내기 전에 멈춥니다.
    if scores[best] < threshold:
        print("\n자료에 없어요.")
        continue

    # 검색한 원문을 질문에 붙여 실제로 보낼 입력을 만듭니다.
    instruction = "자료만 보고 한 문장으로 답하세요. 근거가 없으면 '자료에 없어요.'라고 답하세요."
    prompt = f"자료: {document}\n질문: {question}"
    print(f"\nClaude에 보내는 입력\n지시: {instruction}\n{prompt}")

    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        raise SystemExit("실습 폴더의 .env에 ANTHROPIC_API_KEY를 입력해 주세요.")

    # 키는 프록시를 거치지 않고 Anthropic 공식 주소에만 보냅니다.
    with AnthropicHttpxClient(trust_env=False, follow_redirects=False) as http:
        claude = Anthropic(api_key=key, base_url="https://api.anthropic.com", http_client=http)
        response = claude.messages.create(
            model="claude-haiku-4-5",
            max_tokens=256,
            system=instruction,
            messages=[{"role": "user", "content": prompt}],
        )
    answer = "".join(block.text for block in response.content if block.type == "text")
    print(f"\nClaude 답변\n{answer}")
