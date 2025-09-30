# run_topk_selection.py
import pandas as pd
import numpy as np
import os
import json
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# 1. 파일 로드
df = pd.read_csv('./data/clustered_with_labels.csv')
df['keywords'] = df['keywords'].fillna('').astype(str)
df['content'] = df['content'].fillna('').astype(str)
df['title'] = df['title'].fillna('').astype(str)

# 2. 텍스트 구성 (제목 + 키워드 기준)
texts = df['title'] + ' ' + df['keywords']

# 3. SBERT 임베딩 로드 및 임베딩 생성
model = SentenceTransformer('../KPF_KeyBERT/kpfSBERT')
embeddings = model.encode(texts.tolist(), convert_to_numpy=True)

# 4. 클러스터 ID 기준 분류
clustered = df.groupby('cluster_id')

# 5. 결과 저장용 리스트
cluster_topk_dict = {}

# 6. 클러스터별로 중심과 cosine 유사도 계산 후 가변 top-k 선택
for cluster_id, group in clustered:
    if cluster_id == -1 or len(group) < 2:
        continue

    indices = group.index.tolist()
    cluster_embeddings = embeddings[indices]

    # 중심 벡터 계산
    center = cluster_embeddings.mean(axis=0, keepdims=True)

    # 중심과의 cosine 유사도 계산
    sims = cosine_similarity(center, cluster_embeddings)[0]

    # 동적 top-k 계산 (e.g., 클러스터 크기 기준으로 30% 이상)
    n_articles = len(indices)
    top_k = max(3, int(n_articles * 0.4))  # 최소 3개 보장
    top_indices = np.argsort(sims)[::-1][:top_k]

    top_articles = []
    for rank, idx in enumerate(top_indices):
        article_idx = indices[idx]
        top_articles.append({
            'rank': rank + 1,
            'id': int(df.loc[article_idx, 'id']),
            'title': df.loc[article_idx, 'title'],
            'content': df.loc[article_idx, 'content'],
            'similarity': float(sims[idx])
        })

    cluster_topk_dict[int(cluster_id)] = top_articles

# 7. JSON 저장
os.makedirs('./outputs', exist_ok=True)
with open('./outputs/cluster_topk_articles.json', 'w', encoding='utf-8') as f:
    json.dump(cluster_topk_dict, f, ensure_ascii=False, indent=2)

print("✅ 클러스터별 Top-K 문서 추출 및 저장 완료: ./outputs/cluster_topk_articles.json")




