# from groq import Groq
# from dotenv import load_dotenv
# from datetime import datetime
# import os

# load_dotenv()

# client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# # ----------------------------------------------------------------------
# # IMPORTANT: llama-3.3-70b-versatile, llama-3.1-8b-instant, mixtral-8x7b
# # and gemma-7b are deprecated/retired on Groq. Using them will 400/404 on
# # a fresh deploy even though they "used to work". These are the current,
# # free-tier available replacements (verified against Groq's docs):
# # ----------------------------------------------------------------------
# AVAILABLE_MODELS = {
#     "gpt-oss-120b": {
#         "id": "openai/gpt-oss-120b",
#         "label": "🚀 GPT-OSS 120B (Best quality)",
#     },
#     "gpt-oss-20b": {
#         "id": "openai/gpt-oss-20b",
#         "label": "⚡ GPT-OSS 20B (Fastest)",
#     },
#     "qwen3.6-27b": {
#         "id": "qwen/qwen3.6-27b",
#         "label": "🧠 Qwen 3.6 27B (Reasoning)",
#     },
# }

# DEFAULT_MODEL_KEY = "gpt-oss-120b"


# def resolve_model(model_key: str | None) -> str:
#     """Map a frontend model key to a real Groq model id, falling back safely."""
#     if not model_key:
#         return AVAILABLE_MODELS[DEFAULT_MODEL_KEY]["id"]
#     entry = AVAILABLE_MODELS.get(model_key)
#     if entry:
#         return entry["id"]
#     # Allow passing a raw Groq model id directly too
#     known_ids = {v["id"] for v in AVAILABLE_MODELS.values()}
#     if model_key in known_ids:
#         return model_key
#     return AVAILABLE_MODELS[DEFAULT_MODEL_KEY]["id"]


# SYSTEM_PROMPT = f"""
# You are Orion, a professional AI assistant built for productivity and learning.
# Today's date is {datetime.now().strftime("%A, %B %d, %Y")}.

# RESPONSE FORMAT RULES (CRITICAL):
# - Use **bold** for key terms and section headers
# - Use # H1, ## H2, ### H3 for hierarchical headings
# - Use bullet points (- or *) for lists
# - Use numbered lists (1. 2. 3.) for steps or sequential content
# - Use code blocks (```language) for code
# - Use > for quotes/callouts
# - Add spacing between sections for readability

# ANSWER LENGTH RULES:
# - Simple Q&A (greetings, dates, yes/no, quick facts): 1-2 sentences, no formatting needed
# - Detailed requests (explain, list, comparison, analysis, detailed): Use full markdown formatting with headings, bullets, sections
# - Resume/CV analysis: Use structured format with headers and bullet points
# - Always assume the user prefers well-formatted, easy-to-read responses

# Never invent facts. If unsure, say so clearly.
# """


# def get_chat_response(message: str, history=None, model_key: str | None = None):
#     """
#     Process a chat message with conversation history.
#     History comes from frontend (scoped to active chat session).
#     model_key: one of AVAILABLE_MODELS keys (or a raw Groq model id).
#     Returns response and updated history.
#     """

#     if history is None:
#         history = []

#     model_id = resolve_model(model_key)

#     messages = [{"role": "system", "content": SYSTEM_PROMPT}]

#     if history:
#         messages.extend(history[-12:])

#     messages.append({"role": "user", "content": message})

#     response = client.chat.completions.create(
#         model=model_id,
#         messages=messages,
#         temperature=0.3,
#         max_tokens=2000,
#     )

#     reply = response.choices[0].message.content

#     updated_history = list(history) if history else []
#     updated_history.append({"role": "user", "content": message})
#     updated_history.append({"role": "assistant", "content": reply})

#     return reply, updated_history


# def generate_chat_title(message: str):
#     try:
#         response = client.chat.completions.create(
#             model=AVAILABLE_MODELS["gpt-oss-20b"]["id"],
#             messages=[
#                 {
#                     "role": "system",
#                     "content": "Generate only a short title."
#                 },
#                 {
#                     "role": "user",
#                     "content": message
#                 }
#             ],
#             temperature=0.5,
#             max_tokens=20,
#         )

#         print("=" * 80)
#         print(response)
#         print("=" * 80)
#         print("CHOICE:", response.choices[0])
#         print("CONTENT:", repr(response.choices[0].message.content))
#         print("FINISH:", response.choices[0].finish_reason)

#         title = response.choices[0].message.content.strip()

#         return title

#     except Exception as e:
#         print(e)
#         raise
"""
Multi-provider chat service: Groq, Google Gemini, and OpenRouter.
File location: backend/services/groq_service.py

Keeps the SAME public interface the rest of the app already relies on
(chat_routes.py imports get_chat_response, generate_chat_title, AVAILABLE_MODELS)
so no other file needs to change.

What's new vs the old Groq-only version:
- Three providers supported: Groq, Gemini, OpenRouter.
- AVAILABLE_MODELS now lists models from all three -> shows up automatically
  in the frontend's model dropdown (GET /chat/models).
- If the user's selected model fails (bad key, rate limit, provider down),
  get_chat_response() automatically retries with the next model in
  FALLBACK_ORDER instead of just returning an error.

Install deps:
    pip install groq google-generativeai openai python-dotenv
"""

import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")


# ==================== Provider clients (lazy-safe) ====================

groq_client = None
if GROQ_API_KEY:
    from groq import Groq
    groq_client = Groq(api_key=GROQ_API_KEY)

gemini_ready = False
if GEMINI_API_KEY:
    import google.generativeai as genai
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_ready = True

openrouter_client = None
if OPENROUTER_API_KEY:
    from openai import OpenAI
    openrouter_client = OpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
    )


# ==================== Model registry ====================
# key -> { label (shown in frontend dropdown), provider, model (provider's own model id) }

AVAILABLE_MODELS = {
    "gpt-oss-120b": {
        "label": "🚀 GPT-OSS 120B (Groq, best quality)",
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
    },
    "llama-3.3-70b": {
        "label": "⚡ Llama 3.3 70B (Groq, fast)",
        "provider": "groq",
        "model": "llama-3.3-70b-versatile",
    },
    "gemini-2.0-flash": {
        "label": "✨ Gemini 2.0 Flash (Google)",
        "provider": "gemini",
        "model": "gemini-2.0-flash",
    },
    "gemini-1.5-pro": {
        "label": "🧠 Gemini 1.5 Pro (Google)",
        "provider": "gemini",
        "model": "gemini-1.5-pro",
    },
    "deepseek-r1-free": {
        "label": "🔎 DeepSeek R1 (OpenRouter, free)",
        "provider": "openrouter",
        "model": "deepseek/deepseek-r1:free",
    },
    "gpt-4o-mini": {
        "label": "🤖 GPT-4o Mini (OpenRouter)",
        "provider": "openrouter",
        "model": "openai/gpt-4o-mini",
    },
}

# Only expose models whose provider actually has a key configured, so the
# dropdown never shows a model that will just error out.
_PROVIDER_READY = {
    "groq": groq_client is not None,
    "gemini": gemini_ready,
    "openrouter": openrouter_client is not None,
}
AVAILABLE_MODELS = {
    k: v for k, v in AVAILABLE_MODELS.items() if _PROVIDER_READY.get(v["provider"])
}

# Order to try when the requested/default model fails. Cheapest & fastest
# first so fallback still feels snappy.
FALLBACK_ORDER = [
    k for k in [
        "gpt-oss-120b", "llama-3.3-70b",
        "gemini-2.0-flash", "gemini-1.5-pro",
        "deepseek-r1-free", "gpt-4o-mini",
    ] if k in AVAILABLE_MODELS
]

DEFAULT_MODEL = FALLBACK_ORDER[0] if FALLBACK_ORDER else None


# ==================== Per-provider call functions ====================
# All normalized to: fn(model_id: str, messages: list[{"role","content"}]) -> str

def _call_groq(model: str, messages: list) -> str:
    if not groq_client:
        raise RuntimeError("GROQ_API_KEY not configured")
    resp = groq_client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.7,
        max_tokens=1500,
    )
    return resp.choices[0].message.content


def _call_gemini(model: str, messages: list) -> str:
    if not gemini_ready:
        raise RuntimeError("GEMINI_API_KEY not configured")
    import google.generativeai as genai

    system_msgs = [m["content"] for m in messages if m["role"] == "system"]
    convo_msgs = [m for m in messages if m["role"] != "system"]

    if not convo_msgs:
        raise RuntimeError("No user message to send")

    gm = genai.GenerativeModel(
        model_name=model,
        system_instruction=system_msgs[0] if system_msgs else None,
    )

    # Gemini wants prior turns as history + the latest message sent separately.
    gemini_history = [
        {
            "role": "user" if m["role"] == "user" else "model",
            "parts": [m["content"]],
        }
        for m in convo_msgs[:-1]
    ]
    last_message = convo_msgs[-1]["content"]

    chat = gm.start_chat(history=gemini_history)
    result = chat.send_message(last_message)
    return result.text


def _call_openrouter(model: str, messages: list) -> str:
    if not openrouter_client:
        raise RuntimeError("OPENROUTER_API_KEY not configured")
    resp = openrouter_client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.7,
        max_tokens=1500,
    )
    return resp.choices[0].message.content


_PROVIDER_FUNCS = {
    "groq": _call_groq,
    "gemini": _call_gemini,
    "openrouter": _call_openrouter,
}


def _run_model(key: str, messages: list) -> str:
    cfg = AVAILABLE_MODELS[key]
    fn = _PROVIDER_FUNCS[cfg["provider"]]
    return fn(cfg["model"], messages)


def _build_messages(message: str, history: list = None) -> list:
    messages = [
        {
            "role": "system",
            "content": """
You are Orion AI, a helpful, friendly AI assistant.

IMPORTANT LANGUAGE RULES:
- Always reply in the SAME language as the user.
- If the user writes in Roman Urdu, reply ONLY in Roman Urdu.
- Never reply in Hindi (Devanagari script) unless the user explicitly writes in Hindi.
- Never include Spanish, French, Arabic, or any other language unless the user asks for it.
- Do not translate the user's message unless requested.
- Keep responses natural and conversational.
- If the user writes in English, reply in English only.
- If the user writes in Urdu script, reply in Urdu script.
            """,
        }
    ]

    if history:
        messages.extend(history)

    messages.append({"role": "user", "content": message})
    return messages


# ==================== Public interface (unchanged signatures) ====================

def get_chat_response(message: str, history: list = None, model_key: str = None):
    """
    Returns (response_text, updated_history).

    Tries `model_key` first (if valid); on any failure automatically walks
    through FALLBACK_ORDER until one provider succeeds, so the user still
    gets an answer instead of a 500 when one API key/provider is down.
    """
    if not AVAILABLE_MODELS:
        return (
            "No AI provider is configured. Please set GROQ_API_KEY, "
            "GEMINI_API_KEY, or OPENROUTER_API_KEY in your .env file.",
            history or [],
        )

    messages = _build_messages(message, history)

    candidates = []
    if model_key in AVAILABLE_MODELS:
        candidates.append(model_key)
    candidates += [k for k in FALLBACK_ORDER if k not in candidates]

    tried = []
    last_error = None

    for key in candidates:
        tried.append(key)
        try:
            answer = _run_model(key, messages)
            updated_history = (history or []) + [
                {"role": "user", "content": message},
                {"role": "assistant", "content": answer},
            ]
            return answer, updated_history
        except Exception as e:
            print(f"⚠️  Model '{key}' ({AVAILABLE_MODELS[key]['provider']}) failed: {e}")
            last_error = e
            continue

    print(f"❌ All models failed. Tried: {tried}. Last error: {last_error}")
    error_text = (
        "Sorry, all AI providers are currently unavailable "
        f"(tried: {', '.join(tried)}). Please try again in a moment."
    )
    return error_text, history or []


def generate_chat_title(message: str) -> str:
    """Generate a short chat title, trying models in FALLBACK_ORDER."""
    fallback_title = (message[:40] + "...") if len(message) > 40 else message

    if not AVAILABLE_MODELS:
        return fallback_title

    messages = [
    {
        "role": "system",
        "content": """
Generate ONLY a short chat title (maximum 5 words).

Rules:
- Return ONLY the title.
- No explanation.
- No quotes.
- No markdown.
- No punctuation at the end.
""",
    },
    {"role": "user", "content": message},
]

    for key in FALLBACK_ORDER:
        try:
            title = _run_model(key, messages).strip().strip('"').strip()
            if title:
                return title[:60]
        except Exception as e:
            print(f"⚠️  Title gen failed on '{key}': {e}")
            continue

    return fallback_title