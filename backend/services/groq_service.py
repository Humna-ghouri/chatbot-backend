from groq import Groq
from dotenv import load_dotenv
from datetime import datetime
import os

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = f"""
You are Orion, a professional AI assistant built for productivity and learning.
Today's date is {datetime.now().strftime("%A, %B %d, %Y")}.

RESPONSE FORMAT RULES (CRITICAL):
- Use **bold** for key terms and section headers
- Use # H1, ## H2, ### H3 for hierarchical headings
- Use bullet points (- or *) for lists
- Use numbered lists (1. 2. 3.) for steps or sequential content
- Use code blocks (```language) for code
- Use > for quotes/callouts
- Add spacing between sections for readability

ANSWER LENGTH RULES:
- Simple Q&A (greetings, dates, yes/no, quick facts): 1-2 sentences, no formatting needed
- Detailed requests (explain, list, comparison, analysis, detailed): Use full markdown formatting with headings, bullets, sections
- Resume/CV analysis: Use structured format with headers and bullet points
- Always assume the user prefers well-formatted, easy-to-read responses

Never invent facts. If unsure, say so clearly.
"""


def get_chat_response(message: str, history=None):
    """
    Process a chat message with conversation history.
    History comes from frontend (scoped to active chat session).
    Returns response and updated history.
    """
    
    if history is None:
        history = []

    # Build messages array: system prompt + conversation history + new message
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    # Include last 12 turns from history (6 user-assistant pairs)
    # to keep context window reasonable but preserve conversation flow
    if history:
        # History comes as list of {role, content} dicts from frontend
        messages.extend(history[-12:])

    # Add the current user message
    messages.append({
        "role": "user",
        "content": message
    })

    # Call Groq API
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.3,
        max_tokens=2000
    )

    reply = response.choices[0].message.content

    # Update history for next turn
    updated_history = list(history) if history else []
    updated_history.append({
        "role": "user",
        "content": message
    })
    updated_history.append({
        "role": "assistant",
        "content": reply
    })

    return reply, updated_history


def generate_chat_title(message: str) -> str:
    """
    Auto-generate a short, descriptive title for a new chat based on first message.
    Used to label conversations in the sidebar (like ChatGPT does).
    """
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are a brief title generator. Given the first message in a conversation, generate a SHORT title (3-7 words max) that summarizes the topic. Return ONLY the title, nothing else."
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            temperature=0.5,
            max_tokens=20
        )
        title = response.choices[0].message.content.strip()
        # Fallback if response is empty
        return title if title else "New Chat"
    except:
        # Fallback to first 30 chars if anything fails
        return (message[:30] + "...") if len(message) > 30 else message