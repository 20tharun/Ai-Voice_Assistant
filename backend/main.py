"""
main.py
-------
FastAPI server that:
1. Receives a text message (transcribed from voice on the frontend)
2. Sends it to Gemini along with the available tool functions
3. Gemini automatically calls whichever Python function(s) it needs
   (the SDK handles running them for us — no manual loop required)
4. Returns the final natural-language reply, which the frontend speaks aloud

Run with:
    uvicorn main:app --reload --port 8000
"""

import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types

from tools import ALL_TOOLS

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY not found. Copy .env.example to .env and add your key."
    )

client = genai.Client(api_key=API_KEY)

app = FastAPI(title="Personal AI Voice Assistant (Gemini)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM_PROMPT = """You are a helpful, friendly personal voice assistant.
Keep replies SHORT and conversational since they will be read aloud by
text-to-speech — avoid long lists, markdown, or code blocks in your replies.
Use the tools available to you whenever they would give a more accurate
or up-to-date answer than your own knowledge (weather, math, time, to-dos, notes).
If a request needs no tool, just answer directly and briefly."""

MODEL = "gemini-3.6-flash"

# One chat session per server run (simple demo setup).
# Gemini's chat object keeps conversation history for us automatically.
chat = client.chats.create(
    model=MODEL,
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=ALL_TOOLS,  # plain python functions — Gemini calls them itself
    ),
)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    tools_used: list[str]


def extract_tools_used(response) -> list[str]:
    """Best-effort extraction of which tool functions Gemini called,
    so the frontend can show a small '🔧 used: get_weather' tag."""
    names = []
    try:
        history = getattr(response, "automatic_function_calling_history", None) or []
        for content in history:
            for part in getattr(content, "parts", []) or []:
                fc = getattr(part, "function_call", None)
                if fc and fc.name:
                    names.append(fc.name)
    except Exception:
        pass
    return names


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    response = chat.send_message(req.message)
    reply_text = (response.text or "").strip()
    tools_used = extract_tools_used(response)
    return ChatResponse(reply=reply_text, tools_used=tools_used)


@app.post("/reset")
def reset():
    """Start a fresh conversation (clears memory)."""
    global chat
    chat = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=ALL_TOOLS,
        ),
    )
    return {"status": "cleared"}


@app.get("/")
def root():
    return {"status": "Personal AI Voice Assistant (Gemini) backend is running"}
