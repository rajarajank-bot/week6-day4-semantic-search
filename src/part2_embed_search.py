import os, json, time, pickle
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue

CACHE_PATH = "embeddings_cache.pkl"
COLLECTION = "semantic_docs"

def load_chunks(path="chunks.jsonl"):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def embed_with_cache(chunks, model, batch_size=64, max_retries=3):
    cache = {}
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, "rb") as f:
            cache = pickle.load(f)
    to_embed = [c for c in chunks if c["content_hash"] not in cache]
    cache_hits = len(chunks) - len(to_embed)
    failed_batches = []
    start = time.time()
    for i in tqdm(range(0, len(to_embed), batch_size), desc="Embedding batches"):
        batch = to_embed[i:i + batch_size]
        texts = [c["text"] for c in batch]
        for attempt in range(max_retries):
            try:
                vecs = model.encode(texts, normalize_embeddings=True)
                for c, v in zip(batch, vecs):
                    cache[c["content_hash"]] = v.tolist()
                break
            except Exception as e:
                if attempt == max_retries - 1:
                    failed_batches.append({"batch_start": i, "error": str(e)})
                time.sleep(1)
    with open(CACHE_PATH, "wb") as f:
        pickle.dump(cache, f)
    elapsed = time.time() - start
    if failed_batches:
        with open("failed_batches.log", "w") as f:
            json.dump(failed_batches, f, indent=2)
    return [cache[c["content_hash"]] for c in chunks], elapsed, cache_hits

def main():
    chunks = load_chunks("chunks.jsonl")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    vectors, t1, hits1 = embed_with_cache(chunks, model)
    print(f"\nRun 1: {len(chunks)} chunks embedded in {t1:.2f}s | cache hits: {hits1} | Cost: $0.00 (local model)")
    _, t2, hits2 = embed_with_cache(chunks, model)
    print(f"Run 2 (rerun): {len(chunks)} chunks in {t2:.2f}s | cache hits on rerun: {hits2}")
    client = QdrantClient(path="qdrant_storage")
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(collection_name=COLLECTION, vectors_config=VectorParams(size=384, distance=Distance.COSINE))
    points = [PointStruct(id=c["id"], vector=v, payload=c) for c, v in zip(chunks, vectors)]
    client.upsert(collection_name=COLLECTION, points=points)
    v_count = client.count(collection_name=COLLECTION).count
    print(f"Verified vectors in Qdrant: {v_count} (matches {len(chunks)} chunks: {v_count == len(chunks)})\n")

    def search(query, top_k=3, filters=None, score_threshold=0.20):
        q_vec = model.encode([query], normalize_embeddings=True)[0].tolist()
        q_filter = Filter(must=[FieldCondition(key=k, match=MatchValue(value=val)) for k, val in filters.items()]) if filters else None
        return client.query_points(collection_name=COLLECTION, query=q_vec, query_filter=q_filter, score_threshold=score_threshold, limit=top_k).points

    test_queries = [
        ("How many casual leaves do employees get?", "leave_policy.pdf"),
        ("How many days can I work from home?", "wfh_policy.pdf"),
        ("How often should corporate passwords be reset?", "it_security.pdf"),
        ("Which VPN should I use for internal servers?", "vpn_manual.pdf"),
        ("What is the meal allowance for business travel?", "travel_policy.pdf"),
        ("When are salaries credited each month?", "payroll_guide.pdf"),
        ("When are annual performance appraisals held?", "appraisal_policy.pdf"),
        ("What is the base sum insured for health insurance?", "health_insurance.pdf"),
        ("When is Form 16 issued?", "hr_faq.docx"),
        ("What branch workflow is required for Git PRs?", "project_workflow.docx"),
    ]
    print("=== 10 QUERY RELEVANCE TABLE ===")
    print(f"{'Query':52s} | {'Top Match':22s} | {'Score':6s} | Relevant (Y/N)")
    print("-" * 100)
    for q, expected in test_queries:
        hits = search(q, top_k=3)
        top_src = hits[0].payload["source"] if hits else "None"
        top_score = f"{hits[0].score:.3f}" if hits else "0.000"
        rel = "Y" if any(h.payload["source"] == expected for h in hits) else "N"
        print(f"{q:52s} | {top_src:22s} | {top_score:6s} | {rel}")

    print("\n=== FILTERED SEARCH (doc_type='DOCX') ===")
    for h in search("When are bank account updates due?", top_k=2, filters={"doc_type": "DOCX"}):
        print(f"  {h.payload['source']} (p.{h.payload['page']}) | Score: {h.score:.3f} | {h.payload['text'][:80]}...")

    print("\n=== BONUS CHALLENGE: SIMILARITY THRESHOLD (0.85) ===")
    irrel = search("Best recipe for masala dosa", top_k=3, score_threshold=0.85)
    print(f"Irrelevant query results returned above 0.85 threshold: {len(irrel)}")

if __name__ == "__main__":
    main()
