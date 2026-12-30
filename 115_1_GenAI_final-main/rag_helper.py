import math
from pathlib import Path
from openai import OpenAI

DATA_DIR = Path("data")
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
DEFAULT_TOP_K = 3
DEFAULT_MIN_SCORE = 0.2


# ---------- 以下 4 個函式原樣沿用自第 11 週 teacher/app.py ----------

def split_chunks(text, source):
    """完整提供（與第10週App相同分法）：空白行分段，保留來源與在原文中的位置。"""
    chunks = []
    cursor = 0
    for paragraph in text.split("\n\n"):
        part = paragraph.strip()
        if part:
            start = text.find(part, cursor)
            chunks.append({
                "chunk_id": len(chunks),
                "source": source,
                "start": start,
                "end": start + len(part),
                "text": part,
            })
            cursor = start + len(part)
    return chunks


def cosine_similarity(a, b):
    """完整提供：計算方向相似度；零向量回傳0，不能解讀為有語意證據。"""
    if not a or len(a) != len(b):
        raise ValueError("向量不可為空且維度必須相同")
    if not all(type(x) in (int, float) and math.isfinite(x) for x in a + b):
        raise ValueError("向量必須是有限數字")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


def rank_chunks(chunks, vectors, query_vector, top_k=3, min_score=0.0):
    """傳入片段與同順序向量，回傳附score的來源資料；不呼叫API。"""
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("top_k須為正整數")
    if not isinstance(min_score, (int, float)) or not -1 <= min_score <= 1:
        raise ValueError("min_score須介於-1與1")
    if len(chunks) != len(vectors):
        raise ValueError("片段與向量筆數不一致")
    if not chunks:
        return []
    for vector in vectors:
        cosine_similarity(vector, query_vector)
    if not any(query_vector):
        return []

    results = []
    for item, vector in zip(chunks, vectors):
        score = cosine_similarity(vector, query_vector)
        if score >= min_score:
            hit = dict(item)
            hit["score"] = score
            results.append(hit)
    results.sort(key=lambda item: item["score"], reverse=True)
    return results[:top_k]


def embed_texts(client, model, texts):
    """完整提供：1次請求取得每段文字的向量，順序與texts相同。"""
    if not texts:
        return []
    response = client.embeddings.create(model=model, input=texts)
    return [item.embedding for item in response.data]


# ---------- 以下為專案新增：讀檔與 Agent RAG 工具 ----------

def load_chunks(data_dir=DATA_DIR):
    """讀取 data/ 目錄下所有 .txt 衛教文件並切段，來源標成檔名。"""
    chunks = []
    data_path = Path(data_dir)
    if not data_path.exists():
        return chunks
    for file_path in sorted(data_path.glob("*.txt")):
        content = file_path.read_text(encoding="utf-8")
        chunks.extend(split_chunks(content, file_path.name))
    return chunks


def search_local_guide(
    client: OpenAI,
    query: str,
    chunks: list[dict],
    vectors: list[list[float]],
    source_registry: dict,
    model: str = DEFAULT_EMBEDDING_MODEL,
    top_k: int = DEFAULT_TOP_K,
    min_score: float = DEFAULT_MIN_SCORE,
) -> dict:
    """
    Agent 工具：本地衛教 RAG 檢索。
    符合 SPEC 規定：query 1～50 字；前 3 段、門檻 0.2；
    整題共用代號 r1, r2...，同一段再查到時沿用原代號。
    """
    q = (query or "").strip()
    if not (1 <= len(q) <= 50):
        raise ValueError("search_local_guide 的 query 長度必須介於 1～50 字。")
    if not chunks or not vectors:
        return {"results": []}

    query_vector = embed_texts(client, model, [q])[0]
    hits = rank_chunks(chunks, vectors, query_vector, top_k=top_k, min_score=min_score)

    text_to_id = {v["text"]: k for k, v in source_registry.items()}
    results = []
    for hit in hits:
        text = hit["text"]
        if text in text_to_id:
            sid = text_to_id[text]
        else:
            sid = f"r{len(source_registry) + 1}"
            source_registry[sid] = {
                "source_id": sid,
                "source": hit["source"],
                "text": text,
            }
            text_to_id[text] = sid

        results.append({
            "source_id": sid,
            "source": hit["source"],
            "text": text,
            "score": round(hit["score"], 4),
        })

    return {"results": results}