"""Provider-independent LLM adapter layer. Adapters: Emergent (OpenAI/Anthropic/Gemini) and local Ollama."""
import os
import re
import json
import httpx
from emergentintegrations.llm.chat import LlmChat, UserMessage
from core import db, now_iso, new_id

PROVIDERS = {
    "emergent-openai": {"label": "OpenAI (Emergent key)", "vendor": "openai", "models": ["gpt-6-luna", "gpt-5.4", "gpt-5.4-mini"]},
    "emergent-anthropic": {"label": "Anthropic (Emergent key)", "vendor": "anthropic", "models": ["claude-sonnet-5-5", "claude-haiku-5-5"]},
    "emergent-gemini": {"label": "Gemini (Emergent key)", "vendor": "gemini", "models": ["gemini-3-flash-preview", "gemini-3.1-pro-preview"]},
    "ollama": {"label": "Ollama (self-hosted)", "vendor": "ollama", "models": []},
}
DEFAULT_SETTINGS = {"id": "system", "provider": "emergent-openai", "model": "gpt-6-luna",
                    "ollama_url": "", "ollama_model": "llama3.1", "token_budget": 2000000}


class LLMError(Exception):
    pass


async def get_settings():
    s = await db.settings.find_one({"id": "system"}, {"_id": 0})
    return {**DEFAULT_SETTINGS, **(s or {})}


async def usage_total():
    agg = await db.usage.aggregate([{"$group": {"_id": None, "t": {"$sum": "$total_tokens"}}}]).to_list(1)
    return agg[0]["t"] if agg else 0


async def budget_ok():
    s = await get_settings()
    return not s["token_budget"] or await usage_total() < s["token_budget"]


async def complete(system, prompt, actor, purpose):
    s = await get_settings()
    if not await budget_ok():
        raise LLMError("PIGGYBANK: token budget exhausted")
    if s["provider"] == "ollama":
        if not s.get("ollama_url"):
            raise LLMError("Ollama URL not configured in Settings")
        model = s["ollama_model"]
        try:
            async with httpx.AsyncClient(timeout=180) as c:
                r = await c.post(f"{s['ollama_url'].rstrip('/')}/api/chat", json={
                    "model": model, "stream": False,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
                r.raise_for_status()
                text = r.json()["message"]["content"]
        except Exception as e:
            raise LLMError(f"Ollama error: {e}")
    else:
        key = os.environ.get("EMERGENT_LLM_KEY")
        if not key:
            raise LLMError("EMERGENT_LLM_KEY is not configured")
        model = s["model"]
        chat = LlmChat(api_key=key, session_id=new_id(), system_message=system).with_model(PROVIDERS[s["provider"]]["vendor"], model)
        try:
            text = await chat.send_message(UserMessage(text=prompt))
        except Exception as e:
            raise LLMError(f"Provider error: {e}")
    tin, tout = (len(system) + len(prompt)) // 4, len(text) // 4
    await db.usage.insert_one({"id": new_id(), "ts": now_iso(), "actor": actor, "purpose": purpose, "provider": s["provider"],
                               "model": model, "input_tokens": tin, "output_tokens": tout, "total_tokens": tin + tout, "estimated": True})
    return text


def extract_json(text):
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    return json.loads(raw)
