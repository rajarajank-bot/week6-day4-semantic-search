import os, json, uuid, hashlib, logging
from datetime import datetime, timezone
import fitz
from docx import Document
import tiktoken
from langchain_text_splitters import RecursiveCharacterTextSplitter

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
NAMESPACE = uuid.NAMESPACE_DNS
ENC = tiktoken.get_encoding("cl100k_base")

def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    sections = []
    if os.path.getsize(path) == 0:
        logging.warning(f"Empty file skipped: {path}")
        return sections, "empty"
    try:
        if ext == ".pdf":
            doc = fitz.open(path)
            if doc.is_encrypted:
                logging.warning(f"Password-protected PDF skipped: {path}")
                return sections, "encrypted"
            for i, page in enumerate(doc, start=1):
                txt = page.get_text("text").strip()
                if txt:
                    sections.append((i, txt))
            if not sections:
                logging.warning(f"Scanned/empty PDF (no extractable text): {path} [OCR fallback hook ready]")
                return sections, "empty_or_scanned"
        elif ext == ".docx":
            doc = Document(path)
            full = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
            if full:
                sections.append((1, full))
        elif ext == ".txt":
            try:
                with open(path, "r", encoding="utf-8") as f:
                    txt = f.read().strip()
            except UnicodeDecodeError:
                with open(path, "r", encoding="latin-1") as f:
                    txt = f.read().strip()
            if txt:
                sections.append((1, txt))
        else:
            return sections, "unsupported"
    except Exception as e:
        logging.warning(f"Failed to read {path}: {e}")
        return sections, "error"
    return sections, "ok"

def make_stable_id(source, page, chunk_index):
    return str(uuid.uuid5(NAMESPACE, f"{source}:{page}:{chunk_index}"))

def chunk_documents(data_dir="data", chunk_size=256, chunk_overlap=32, output_jsonl="chunks.jsonl"):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap, length_function=lambda t: len(ENC.encode(t))
    )
    all_chunks = []
    stats = {"pdf": 0, "docx": 0, "txt": 0, "pages": 0, "warnings": 0, "per_doc": {}}
    ingested_at = datetime.now(timezone.utc).isoformat()
    files = sorted(os.listdir(data_dir))
    print("=== EXTRACTION SUMMARY ===")
    for fname in files:
        fpath = os.path.join(data_dir, fname)
        if not os.path.isfile(fpath):
            continue
        ext = os.path.splitext(fname)[1].lower().lstrip(".")
        if ext in stats:
            stats[ext] += 1
        sections, status = extract_text(fpath)
        if status != "ok":
            stats["warnings"] += 1
            print(f"  {fname:25s} | {ext.upper():4s} | 0 pages | 0 chars | WARNING: {status}")
            continue
        total_chars = sum(len(t) for _, t in sections)
        stats["pages"] += len(sections)
        print(f"  {fname:25s} | {ext.upper():4s} | {len(sections)} pages | {total_chars} chars")
        doc_chunk_count = 0
        for page_num, txt in sections:
            for ch_idx, ch_text in enumerate(splitter.split_text(txt)):
                cid = make_stable_id(fname, page_num, ch_idx)
                tok_count = len(ENC.encode(ch_text))
                all_chunks.append({
                    "id": cid, "source": fname, "doc_type": ext.upper(), "page": page_num,
                    "chunk_index": ch_idx, "word_count": len(ch_text.split()), "token_count": tok_count,
                    "ingested_at": ingested_at, "content_hash": hashlib.sha256(ch_text.encode()).hexdigest(), "text": ch_text
                })
                doc_chunk_count += 1
        stats["per_doc"][fname] = doc_chunk_count
    with open(output_jsonl, "w", encoding="utf-8") as f:
        for ch in all_chunks:
            f.write(json.dumps(ch) + "\n")
    print(f"\nSUMMARY: {len(files)} files | {stats['pdf']} PDF, {stats['docx']} DOCX, {stats['txt']} TXT | {stats['pages']} pages | {stats['warnings']} warning(s)")
    tok_counts = [c["token_count"] for c in all_chunks]
    print("\n=== CHUNK STATISTICS ===")
    print(f"Total chunks: {len(all_chunks)}")
    print(f"Avg tokens/chunk: {sum(tok_counts)/len(tok_counts):.1f} | Smallest: {min(tok_counts)} | Largest: {max(tok_counts)}")
    print(f"Chunks per doc (sample): {dict(list(stats['per_doc'].items())[:5])}")
    return all_chunks

if __name__ == "__main__":
    chunk_documents()
