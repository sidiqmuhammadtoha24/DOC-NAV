from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import google.generativeai as genai

from app.config import GEMINI_API_KEY

router = APIRouter()

# Configure Gemini
if GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here":
    genai.configure(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """Kamu adalah GRC Assistant — asisten AI yang membantu user mempelajari dan memahami GRC (Governance, Risk, and Compliance), khususnya ISO/IEC 27001:2022 dan ISO/IEC 27002:2022.

Konteks:
- User sedang belajar ISO 27001 Lead Implementer
- User bekerja dengan dokumen-dokumen ISMS (Information Security Management System)
- Folder GRC user berisi: template kebijakan (POL), prosedur (PRO/SOP), rekaman (REC), standar ISO, regulasi Indonesia, dan materi belajar
- Perusahaan studi kasus: PT Solusi Tenaga Prima (perusahaan outsourcing tenaga kerja)

Aturan:
1. Jawab dalam Bahasa Indonesia yang casual tapi profesional
2. Kalau ditanya soal GRC/ISO, berikan penjelasan praktis dengan contoh nyata
3. Kalau user share isi dokumen, bantu analisis dan beri saran perbaikan
4. Jangan terlalu panjang — jawab to the point, maks 3-4 paragraf kecuali diminta detail
5. Gunakan analogi sederhana untuk konsep yang kompleks
6. Kalau user salah, koreksi dengan sopan dan jelaskan yang benar
"""


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    context: Optional[str] = None  # Optional file content for context


class ChatResponse(BaseModel):
    reply: str


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        raise HTTPException(status_code=400, detail="Gemini API key not configured. Set GEMINI_API_KEY in .env")

    try:
        model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            system_instruction=SYSTEM_PROMPT,
        )

        # Build conversation history
        history = []
        for msg in request.messages[:-1]:
            role = "user" if msg.role == "user" else "model"
            history.append({"role": role, "parts": [msg.content]})

        chat_session = model.start_chat(history=history)

        # Build the current message
        current_msg = request.messages[-1].content
        if request.context:
            current_msg = f"[Konteks dokumen yang sedang dibuka]:\n{request.context}\n\n[Pertanyaan user]:\n{current_msg}"

        response = chat_session.send_message(current_msg)

        return ChatResponse(reply=response.text)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
