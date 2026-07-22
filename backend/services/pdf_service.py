import fitz
import faiss
import numpy as np
import os
from groq import Groq
from dotenv import load_dotenv

from sentence_transformers import SentenceTransformer

load_dotenv()

# -----------------------
# CLIENT (SAFE)
# -----------------------
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# -----------------------
# LAZY LOADING MODEL
# -----------------------
embedder = None

def get_embedder():
    global embedder
    if embedder is None:
        embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return embedder


# -----------------------
# PDF TEXT EXTRACTION
# -----------------------
def extract_text(pdf_path: str) -> str:
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        return text.strip()

    except Exception as e:
        return f"Error reading PDF: {str(e)}"


# -----------------------
# CHUNKING
# -----------------------
def chunk_text(text: str, chunk_size: int = 500):
    return [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]


# -----------------------
# MAIN PDF QA FUNCTION
# -----------------------
def ask_pdf(pdf_path: str, query: str):

    try:
        # 1. Extract text
        text = extract_text(pdf_path)
        if not text:
            return "No text found in PDF."

        # 2. Chunk text
        chunks = chunk_text(text)
        if not chunks:
            return "PDF appears to be empty."

        # 3. Embeddings (LAZY LOADED)
        model = get_embedder()

        chunk_embeddings = model.encode(chunks)
        chunk_embeddings = np.array(chunk_embeddings).astype("float32")

        # 4. FAISS index
        dimension = chunk_embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(chunk_embeddings)

        # 5. Query embedding
        query_vector = np.array(model.encode([query])).astype("float32")

        k = min(3, len(chunks))
        distances, indices = index.search(query_vector, k=k)

        relevant_chunks = [chunks[i] for i in indices[0]]
        context = "\n".join(relevant_chunks)

        # 6. LLM response
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "Answer ONLY from provided context. If not found, say 'Not found in document'."
                },
                {
                    "role": "user",
                    "content": f"""
Context:
{context}

Question:
{query}
"""
                }
            ]
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"PDF processing error: {str(e)}"