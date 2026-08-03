"""
PDF Q&A service.

NOTE: the previous version pulled in sentence-transformers + faiss just to
pick "relevant chunks" via embeddings. That's 1-2GB of extra deps, which is
exactly the kind of thing that OOMs a free Render instance and makes PDFs
silently fail to load. Groq's chat models have large (128k token) context
windows, so for normal-sized PDFs (resumes, cover letters, reports) we can
just send the extracted text directly — simpler, lighter, and it also fixes
answers that were previously wrong because the embedding retrieval missed
the right chunk.
"""

import os
import fitz  # PyMuPDF
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "openai/gpt-oss-120b"

# Keep well under the model's context window (chars, not tokens, so this is
# a conservative cap — roughly 30-40k tokens worth of text).
MAX_CHARS = 60_000


def extract_text(pdf_path: str) -> str:
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text.strip()
    except Exception as e:
        return f"__ERROR__:{e}"


def ask_pdf(pdf_path: str, question: str) -> str:
    try:
        text = extract_text(pdf_path)

        if text.startswith("__ERROR__:"):
            return f"Could not read this PDF: {text.split(':', 1)[1]}"

        if not text:
            return "This PDF has no extractable text (it may be a scanned image). Try uploading a text-based PDF."

        if len(text) > MAX_CHARS:
            text = text[:MAX_CHARS] + "\n\n[...document truncated for length...]"

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a document assistant. Answer the user's question using ONLY "
                        "the provided document content. If the answer isn't in the document, "
                        "say so clearly instead of guessing."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Document content:\n\n{text}\n\nQuestion: {question}",
                },
            ],
            temperature=0.3,
            max_tokens=1500,
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"PDF processing error: {str(e)}"