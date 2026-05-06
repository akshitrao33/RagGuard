import time, sys
sys.path.insert(0, '/app')

print('1. Testing get_collection...')
t = time.time()
from app.rag.embedder import get_collection
col = get_collection()
print(f'   get_collection: {time.time()-t:.1f}s, count={col.count()}')

print('2. Testing query_chunks...')
t = time.time()
from app.rag.embedder import query_chunks
r = query_chunks('salary bands', n_results=3)
print(f'   query_chunks: {time.time()-t:.1f}s, results={len(r["ids"][0])}')

print('3. Testing full pipeline...')
t = time.time()
from app.rag.pipeline import run_rag_query
from app.schemas.rag import RAGQueryRequest
req = RAGQueryRequest(query='salary bands', user_role='admin', tenant_id='tenant_a', secure_mode=False)
resp = run_rag_query(req)
print(f'   pipeline: {time.time()-t:.1f}s')
print(f'   answer preview: {resp.answer[:100]}')
