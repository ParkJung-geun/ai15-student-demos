from faq import FAQ, QUESTIONS

question = QUESTIONS[0]
keyword = "돌려받"

# 키워드 검색은 질문에서 고른 글자가 문서에 그대로 들어 있는지 확인합니다.
matches = [document for document in FAQ if keyword in document]
print("질문:", question)
print(f"'{keyword}' 검색 결과:", matches)

# 같은 내용을 가리키는 단어를 골라도 글자가 다르면 결과가 달라집니다.
keyword = "환불"
matches = [document for document in FAQ if keyword in document]
print(f"'{keyword}' 검색 결과:")
for document in matches:
    print(document)
