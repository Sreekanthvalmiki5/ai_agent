"""
model_router.py
───────────────
Unified LLM client using OpenAI Chat Completions API for EVERYTHING:
  • Ollama local models  → http://localhost:11434/v1  (OpenAI-compatible)
  • OpenAI GPT models    → https://api.openai.com/v1
  • Anthropic Claude     → https://api.anthropic.com/v1  (OpenAI-compatible endpoint)

One interface, zero special SDKs. Falls back local → frontier automatically.
"""

import json
import os
import asyncio
from enum import Enum
from typing import Any

from openai import AsyncOpenAI, APIConnectionError, APIStatusError


# ── Task types ────────────────────────────────────────────────────────────────

class TaskType(str, Enum):
    LOCATION_FILTER  = "location_filter"   # gemma3:270m        — trivial keyword check
    JOB_SCORE        = "job_score"         # gpt-oss:20b         — needs reasoning
    COMPANY_DISCOVER = "company_discover"  # gpt-oss:20b         — large output, local first
    RESUME_TAILOR    = "resume_tailor"     # frontier first      — quality critical
    COVER_LETTER     = "cover_letter"      # frontier first      — quality critical
    FORM_DECISION    = "form_decision"     # llama3.2            — fast field mapping
    LINKEDIN_PARSE   = "linkedin_parse"   # gpt-oss:20b         — structured HTML → JSON


# ── Model map: task → (local_model, frontier_model, frontier_first) ───────────
#
#   local_model     : Ollama model name (ollama list)
#   frontier_model  : OpenAI or Claude model string
#   frontier_first  : True = always try frontier first (quality-critical tasks)

TASK_MODEL_MAP: dict[TaskType, tuple[str, str, bool]] = {
    TaskType.LOCATION_FILTER:  ("gemma3:270m",  "gpt-4o-mini",        False),
    TaskType.JOB_SCORE:        ("llama3.2:latest",  "gpt-4o-mini",        False),
    TaskType.COMPANY_DISCOVER: ("llama3.2:latest",  "gpt-4o",             False),
    TaskType.RESUME_TAILOR:    ("llama3.2:latest",  "gpt-4o",             True),
    TaskType.COVER_LETTER:     ("llama3.2:latest",  "gpt-4o",             True),
    TaskType.FORM_DECISION:    ("llama3.2:latest",      "gpt-4o-mini",        False),
    TaskType.LINKEDIN_PARSE:   ("llama3.2:latest",  "gpt-4o-mini",        False),
}

# ── Swap frontier provider here without touching anything else ────────────────
#
#   OpenAI  (default):
#       FRONTIER_BASE_URL = "https://api.openai.com/v1"
#       FRONTIER_API_KEY  = os.getenv("OPENAI_API_KEY")
#
#   Anthropic Claude (OpenAI-compatible):
#       FRONTIER_BASE_URL = "https://api.anthropic.com/v1"
#       FRONTIER_API_KEY  = os.getenv("ANTHROPIC_API_KEY")
#       → also set model strings above to "claude-sonnet-4-6" etc.
#
#   Azure OpenAI:
#       FRONTIER_BASE_URL = "https://<resource>.openai.azure.com/openai/deployments/<deploy>"
#       FRONTIER_API_KEY  = os.getenv("AZURE_OPENAI_KEY")

OLLAMA_BASE_URL    = os.getenv("OLLAMA_BASE_URL",    "http://localhost:11434/v1")
FRONTIER_BASE_URL  = os.getenv("FRONTIER_BASE_URL",  "https://api.openai.com/v1")
FRONTIER_API_KEY   = os.getenv("FRONTIER_API_KEY",   os.getenv("OPENAI_API_KEY", ""))


# ── Router ────────────────────────────────────────────────────────────────────

class ModelRouter:
    """
    Single entry point for all LLM calls.

    Usage:
        from agents.model_router import router, TaskType

        result = await router.complete(TaskType.JOB_SCORE, prompt)
        data   = await router.complete_json(TaskType.COMPANY_DISCOVER, prompt)
    """

    def __init__(self):
        # Ollama — OpenAI-compatible, no real key needed
        self._local = AsyncOpenAI(
            base_url=OLLAMA_BASE_URL,
            api_key="ollama",           # Ollama ignores this but AsyncOpenAI requires it
        )

        # Frontier (OpenAI / Claude / Azure — set via env)
        self._frontier = AsyncOpenAI(
            base_url=FRONTIER_BASE_URL,
            api_key=FRONTIER_API_KEY or "no-key",
        )

        self._ollama_available: bool | None = None  # lazy-checked on first call

    # ── availability check ────────────────────────────────────────────────────

    async def _check_ollama(self) -> bool:
        """Ping Ollama once; cache the result for the lifetime of the router."""
        if self._ollama_available is not None:
            return self._ollama_available
        try:
            # Use the models list endpoint — fast, no token cost
            await self._local.models.list()
            self._ollama_available = True
            print("[Router] Ollama is available ✓")
        except Exception as e:
            self._ollama_available = False
            print(f"[Router] Ollama unavailable ({e}) — will use frontier only")
        return self._ollama_available

    # ── raw chat completion ───────────────────────────────────────────────────

    async def _chat(
        self,
        client: AsyncOpenAI,
        model: str,
        prompt: str,
        max_tokens: int,
        system: str = "You are a helpful assistant.",
    ) -> str:
        response = await client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            temperature=0.1,
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": prompt},
            ],
        )
        return response.choices[0].message.content.strip()

    async def _call_local(self, model: str, prompt: str,
                          max_tokens: int, system: str) -> str:
        return await self._chat(self._local, model, prompt, max_tokens, system)

    async def _call_frontier(self, model: str, prompt: str,
                             max_tokens: int, system: str) -> str:
        return await self._chat(self._frontier, model, prompt, max_tokens, system)

    # ── public API ───────────────────────────────────────────────────────────

    async def complete(
        self,
        task: TaskType,
        prompt: str,
        max_tokens: int = 2000,
        expect_json: bool = False,
        system: str = "You are a helpful assistant.",
    ) -> str:
        """
        Route prompt to the right model with automatic fallback.
        Returns the raw text response.
        """
        local_model, frontier_model, frontier_first = TASK_MODEL_MAP[task]
        ollama_up = await self._check_ollama()

        raw = ""

        if frontier_first or not ollama_up:
            # ── Frontier first path (quality-critical or Ollama down) ──────────
            try:
                raw = await self._call_frontier(frontier_model, prompt, max_tokens, system)
                print(f"[Router] {task} → frontier/{frontier_model}")
            except (APIConnectionError, APIStatusError) as e:
                if ollama_up:
                    print(f"[Router] Frontier failed ({e}), falling back to local/{local_model}")
                    raw = await self._call_local(local_model, prompt, max_tokens, system)
                else:
                    raise RuntimeError(
                        f"Both frontier and Ollama unavailable for task {task}"
                    ) from e
        else:
            # ── Local first path (most tasks — cheaper & faster) ──────────────
            try:
                raw = await self._call_local(local_model, prompt, max_tokens, system)
                print(f"[Router] {task} → local/{local_model}")
            except (APIConnectionError, APIStatusError) as e:
                print(f"[Router] Local failed ({e}), falling back to frontier/{frontier_model}")
                raw = await self._call_frontier(frontier_model, prompt, max_tokens, system)

        if expect_json:
            raw = _strip_markdown_fences(raw)

        return raw

    async def complete_json(
        self,
        task: TaskType,
        prompt: str,
        max_tokens: int = 2000,
        system: str = "You are a helpful assistant. Respond ONLY with valid JSON.",
    ) -> Any:
        """
        Like complete() but parses and returns the JSON object/array.
        Handles the preamble/fence noise local models often produce.
        """
        raw = await self.complete(
            task, prompt, max_tokens,
            expect_json=True,
            system=system,
        )

        # First try: straight parse
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # Second try: find the outermost [ ] or { }
        for open_c, close_c in [("[", "]"), ("{", "}")]:
            start = raw.find(open_c)
            end   = raw.rfind(close_c)
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(raw[start : end + 1])
                except json.JSONDecodeError:
                    pass

        raise ValueError(
            f"[Router] Could not parse JSON from {task} output.\n"
            f"Raw (first 400 chars):\n{raw[:400]}"
        )

    async def health(self) -> dict:
        """Quick health check — useful for the /api/health endpoint."""
        ollama_up = await self._check_ollama()
        frontier_up = False
        try:
            await self._frontier.models.list()
            frontier_up = True
        except Exception:
            pass
        return {
            "ollama":   ollama_up,
            "frontier": frontier_up,
            "ollama_base":   OLLAMA_BASE_URL,
            "frontier_base": FRONTIER_BASE_URL,
        }


# ── helpers ───────────────────────────────────────────────────────────────────

def _strip_markdown_fences(text: str) -> str:
    """Remove ```json / ``` wrappers that local models love to add."""
    text = text.strip()
    for fence in ("```json", "```JSON", "```"):
        text = text.replace(fence, "")
    return text.strip()


# ── Singleton — import `router` everywhere ────────────────────────────────────
router = ModelRouter()

# import httpx
# import json
# import anthropic
# import os
# from enum import Enum
# from typing import Any



# from enum import Enum
# from typing import Any
# from openai import AsyncOpenAI


# class TaskType(str, Enum):
#     LOCATION_FILTER   = "location_filter"    # gemma3:270m  — trivial
#     JOB_SCORE         = "job_score"          # gpt-oss:20b  — reasoning
#     COMPANY_DISCOVER  = "company_discover"   # gpt-oss:20b  → Claude fallback
#     RESUME_TAILOR     = "resume_tailor"      # Claude sonnet — quality critical
#     COVER_LETTER      = "cover_letter"       # Claude sonnet — quality critical
#     FORM_DECISION     = "form_decision"      # llama3.2     — fast mapping
#     LINKEDIN_PARSE    = "linkedin_parse"     # gpt-oss:20b  — structured extract

# # Map task → (ollama_model, frontier_model, use_frontier_first)
# TASK_MODEL_MAP: dict[TaskType, tuple[str, str, bool]] = {
#     TaskType.LOCATION_FILTER:  ("gemma3:270m",   "claude-haiku-4-5-20251001", False),
#     TaskType.JOB_SCORE:        ("gpt-oss:20b",   "claude-haiku-4-5-20251001", False),
#     TaskType.COMPANY_DISCOVER: ("gpt-oss:20b",   "claude-sonnet-4-6",         False),
#     TaskType.RESUME_TAILOR:    ("gpt-oss:20b",   "claude-sonnet-4-6",         True),  # frontier first
#     TaskType.COVER_LETTER:     ("gpt-oss:20b",   "claude-sonnet-4-6",         True),
#     TaskType.FORM_DECISION:    ("llama3.2",       "claude-haiku-4-5-20251001", False),
#     TaskType.LINKEDIN_PARSE:   ("gpt-oss:20b",   "claude-haiku-4-5-20251001", False),
# }

# OLLAMA_BASE = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# class ModelRouter:
#     def __init__(self):
#         self._anthropic = anthropic.Anthropic(
#             api_key=os.getenv("ANTHROPIC_API_KEY", "")
#         )
#         self._ollama_available: bool | None = None  # lazy check

#     async def _check_ollama(self) -> bool:
#         if self._ollama_available is not None:
#             return self._ollama_available
#         try:
#             async with httpx.AsyncClient(timeout=3) as c:
#                 r = await c.get(f"{OLLAMA_BASE}/api/tags")
#                 self._ollama_available = r.status_code == 200
#         except Exception:
#             self._ollama_available = False
#         return self._ollama_available

#     async def _call_ollama(self, model: str, prompt: str) -> str:
#         payload = {
#             "model": model,
#             "prompt": prompt,
#             "stream": False,
#             "options": {"temperature": 0.1, "num_predict": 2048}
#         }
#         async with httpx.AsyncClient(timeout=120) as c:
#             r = await c.post(f"{OLLAMA_BASE}/api/generate", json=payload)
#             r.raise_for_status()
#             return r.json()["response"].strip()

#     def _call_frontier(self, model: str, prompt: str, max_tokens: int = 2000) -> str:
#         resp = self._anthropic.messages.create(
#             model=model,
#             max_tokens=max_tokens,
#             messages=[{"role": "user", "content": prompt}]
#         )
#         return resp.content[0].text.strip()

#     async def complete(
#         self,
#         task: TaskType,
#         prompt: str,
#         max_tokens: int = 2000,
#         expect_json: bool = False
#     ) -> str:
#         local_model, frontier_model, use_frontier_first = TASK_MODEL_MAP[task]
#         ollama_up = await self._check_ollama()

#         raw = ""

#         if use_frontier_first or not ollama_up:
#             # Frontier first (high-quality tasks) or Ollama is down
#             try:
#                 raw = self._call_frontier(frontier_model, prompt, max_tokens)
#             except Exception as e:
#                 if ollama_up:
#                     print(f"[Router] Frontier failed ({e}), falling back to {local_model}")
#                     raw = await self._call_ollama(local_model, prompt)
#                 else:
#                     raise
#         else:
#             # Local first
#             try:
#                 raw = await self._call_ollama(local_model, prompt)
#             except Exception as e:
#                 print(f"[Router] Ollama failed ({e}), falling back to {frontier_model}")
#                 raw = self._call_frontier(frontier_model, prompt, max_tokens)

#         if expect_json:
#             raw = _clean_json(raw)

#         return raw

#     async def complete_json(self, task: TaskType, prompt: str, max_tokens: int = 2000) -> Any:
#         raw = await self.complete(task, prompt, max_tokens, expect_json=True)
#         try:
#             return json.loads(raw)
#         except json.JSONDecodeError:
#             # Try to extract JSON from messy output (local models often add preamble)
#             start = raw.find("[") if raw.find("[") != -1 else raw.find("{")
#             end   = raw.rfind("]") if raw.rfind("]") != -1 else raw.rfind("}")
#             if start != -1 and end != -1:
#                 return json.loads(raw[start:end+1])
#             raise ValueError(f"Could not parse JSON from model output:\n{raw[:300]}")


# def _clean_json(raw: str) -> str:
#     """Strip markdown fences local models love to add."""
#     raw = raw.strip()
#     for fence in ["```json", "```JSON", "```"]:
#         raw = raw.replace(fence, "")
#     return raw.strip()


# # Singleton — import this everywhere
# router = ModelRouter()