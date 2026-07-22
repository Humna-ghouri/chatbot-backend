import os
import fitz  # PyMuPDF
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def extract_text(pdf_path: str):

    try:
        doc = fitz.open(pdf_path)
        text = ""

        for page in doc:
            text += page.get_text()

        return text.strip()

    except Exception as e:
        return f"Error reading PDF: {str(e)}"


# ----------------------------
# AI RESUME ANALYSIS
# ----------------------------
def analyze_resume(text: str):

    try:
        if not text:
            return {"error": "Empty resume text"}

        prompt = f"""
You are a senior HR recruiter and ATS (Applicant Tracking System).

Analyze the resume and respond in STRICT format:

1. Overall Score (0–100) with reason
2. Key Skills (bullet points)
3. Experience Summary (2–3 lines)
4. Job Roles Fit (list)
5. Missing Skills (important for industry)
6. Weak Areas
7. Improvement Roadmap (short steps)

Be structured, clear, and professional. Avoid long paragraphs.

Resume:
{text}
"""

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return {
            "analysis": response.choices[0].message.content
        }

    except Exception as e:
        return {
            "error": str(e)
        }