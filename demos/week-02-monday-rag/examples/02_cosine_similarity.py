from dotenv import load_dotenv
from openai import DefaultHttpxClient, OpenAI

load_dotenv()
client = OpenAI(
    base_url="https://api.openai.com/v1",
    http_client=DefaultHttpxClient(trust_env=False, follow_redirects=False),
)
sentences = ["환불하고 싶어요.", "돈 돌려받고 싶어요.", "오늘 날씨 좋네요."]

# 세 문장 모두 같은 모델로 바꿔야 숫자 목록을 비교할 수 있습니다.
result = client.embeddings.create(model="text-embedding-3-small", input=sentences)
vectors = [item.embedding for item in result.data]
base = vectors[0]

# 이 모델의 벡터는 길이가 1이라 같은 자리의 숫자를 곱해 더하면 코사인 유사도가 됩니다.
print("기준 문장:", sentences[0])
for sentence, vector in zip(sentences[1:], vectors[1:]):
    score = sum(a * b for a, b in zip(base, vector))
    print(f"{sentence} → {score:.3f}")
