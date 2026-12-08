from dotenv import load_dotenv
from openai import DefaultHttpxClient, OpenAI

# API 키를 코드에 적지 않고 .env에서 읽습니다.
load_dotenv()
client = OpenAI(
    base_url="https://api.openai.com/v1",
    http_client=DefaultHttpxClient(trust_env=False, follow_redirects=False),
)
sentence = "환불하고 싶어요."

# 문장을 숫자 목록으로 바꾸면 문장끼리 의미를 비교할 수 있습니다.
result = client.embeddings.create(model="text-embedding-3-small", input=sentence)
vector = result.data[0].embedding

print("문장:", sentence)
print("숫자 개수:", len(vector))
# 전체를 출력하면 너무 길어서 앞의 숫자 5개만 살펴봅니다.
print("앞의 숫자 5개:", vector[:5])
