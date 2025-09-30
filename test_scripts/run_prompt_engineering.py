import openai
import os
import json
from datetime import datetime
# ✅ 경로 추가
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# ✅ 키워드 추출 및 카테고리 분류 추가
from KPF_BERT_CLS.cls_module import cls_predict
from KPF_KeyBERT.keyword_module import keyword_ext

# API 키 직접 설정
openai_api_key = 'your key'

openai.api_key = openai_api_key

# 1. 시스템 메시지 (역할 정의)
system_msg = {
    "role": "system",
    "content": """
당신은 복수의 뉴스 기사를 읽고 요약 콘텐츠를 생성하는 AI 저널리스트입니다.
다음과 같은 5단계 요약 결과물을 생성하십시오:

1. **제목 생성(1줄)**:
핵심 내용을 대표하는 간결하고 명확한 뉴스 제목을 1줄로 작성하세요.

2. 🏷️ **핵심 키워드 (3~5개)**:
기사를 대표하는 핵심 키워드를 3~5개 제시하세요. 쉼표(,)로 구분된 리스트 형태로 출력하세요.

3. 📌 **핵심 요약 (3줄)**:
가장 중요한 사실 3가지를 한 문장씩 명료하게 정리하세요.

4. 🧠 **요약 기사 (전체 통합)**:
다수의 기사를 바탕으로 맥락을 통합하고 하나의 일관된 뉴스 기사 형태로 작성하십시오.
중복되는 표현은 제거하고, 핵심 내용 위주로 압축하세요.

5. 📝 **해설 및 배경 설명**:
뉴스 주제에 대한 독자의 이해를 돕기 위해 관련 배경 지식이나 사건 전개 흐름을 간단히 설명해 주세요.

작성 형식은 다음을 따르십시오:
---
[제목]
(제목 1줄)

[키워드]
키워드1, 키워드2, 키워드3

[핵심 요약]
- 요약1
- 요약2
- 요약3

[통합 기사]
(통합된 보도체 요약 기사)

[배경 설명]
(필요한 해설 추가)

모든 작성은 객관적이고 일관된 뉴스 톤으로 유지하십시오.
객관적인 보도체를 유지하고, 중복 내용은 압축하세요.
"""
}


'''# 2. 예시 (few-shot 예시 선택 시)
few_shot_examples = [
    {
        "role": "user",
        "content": "기사 목록: [제목 A, 제목 B] \n\n본문: ...",
    },
    {
        "role": "assistant",
        "content": "요약 결과: A 사건은 B 사건과 관련해 주요 인물 C의 발표로 이어졌다...",
    }
]'''

# 3. 실제 입력 (Top-K 기사)
# 클러스터 ID 지정 (예: 3번 클러스터)
cluster_id = 1

# Top-K JSON 파일 로드
with open('./outputs/cluster_topk_articles.json', 'r', encoding='utf-8') as f:
    cluster_data = json.load(f)

# 해당 클러스터의 기사 목록 불러오기
articles = cluster_data[str(cluster_id)]  # JSON의 key는 문자열로 저장되어 있음

# 기사 제목 리스트 생성
titles = [f"- {article['title']}" for article in articles]

# 기사 본문 텍스트 구성
contents = [f"[{i+1}번 기사]\n{article['content']}" for i, article in enumerate(articles)]

# 사용자 프롬프트 구성
user_input = {
    "role": "user",
    "content": f"""
📄 기사 목록:
{chr(10).join(titles)}

📰 기사 본문:
{chr(10).join(contents)}

📌 지침:
- 위 기사들을 기반으로 **중복 없이**, **논리적인 흐름**을 갖춘 **객관적인 요약 기사**를 작성해주세요.
- 먼저 **제목** 생성 , **기사의 핵심 키워드 3개~5개**, **핵심 요약 3줄**을 작성한 후, 전체 기사 본문을 작성해주세요. 그 후 **해설 및 배경 설명** 까지 작성해주세요.
- 정치적 중립성과 뉴스 보도의 형식을 유지하세요.
"""
}

# 4. API 호출
response = openai.ChatCompletion.create(
    model="gpt-4o-mini",  # "gpt-4o" 또는 "gpt-3.5-turbo" / "gpt-4" 등
    messages=[system_msg, user_input],
    temperature=0.5,
    top_p=1.0,               # 확률 누적 기반 제어 (보통 1.0 고정)
    frequency_penalty=0.2,   # 반복 억제 옵션
    presence_penalty=0.0,    # 새로운 주제 다양성 (뉴스는 보통 0.0 권장)
    max_tokens=2048,         # 출력 길이 제한
    n=1,                     # 응답 개수
    stop=None                # 종료 조건 (보통 None)
)

# ✅ 결과 찾기
summary_text = response['choices'][0]['message']['content']

# ✨ 제목 자동 추출
generated_title = ""
if "[제목]" in summary_text:
    try:
        generated_title = summary_text.split("[제목]")[1].split("[키워드]")[0].strip()
    except:
        generated_title = "(제목 파싱 실패)"

# ✨ 키워드 자동 추출
generated_keywords = []
if "[키워드]" in summary_text:
    try:
        raw_keywords = summary_text.split("[키워드]")[1].split("[핵심 요약]")[0].strip()
        generated_keywords = [kw.strip() for kw in raw_keywords.split(",") if kw.strip()]
    except:
        generated_keywords = []

# ✨ 핵심 요약 / 통합 기사 / 배경 설명 파싱
summary_highlight = ""
summary_article = ""
summary_background = ""

try:
    summary_highlight = summary_text.split("[핵심 요약]")[1].split("[통합 기사]")[0].strip()
    summary_article = summary_text.split("[통합 기사]")[1].split("[배경 설명]")[0].strip()
    summary_background = summary_text.split("[배경 설명]")[1].strip()
except:
    print("⚠️ summary 파싱 실패 - 수동 확인 필요")


# ✅ JSON 파일로 저장
output = {
    "generated_title": generated_title,
    "generated_keywords": generated_keywords,
    "cluster_id": cluster_id,
    "summary": {
        "highlight": summary_highlight,
        "article": summary_article,
        "background": summary_background
    },
    "titles": [article['title'] for article in articles],
    "ids": [article['id'] for article in articles],
    "timestamp": datetime.now().isoformat()
}

os.makedirs('./outputs/generated_summaries', exist_ok=True)
with open(f'./outputs/generated_summaries/cluster_{cluster_id}_summary.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n✅ 클러스터 {cluster_id} 요약 완료 및 저장됨: ./outputs/generated_summaries/cluster_{cluster_id}_summary.json")

usage_info = response['usage']
print(f"🧾 토큰 사용량 - prompt: {usage_info['prompt_tokens']}, "
      f"completion: {usage_info['completion_tokens']}, total: {usage_info['total_tokens']}")

# 5. 결과 출력
print(response.choices[0].message.content)
