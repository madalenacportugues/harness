"""Comunicação com o agente de IA (API edu, formato chat/completions)."""

import json
import os
import urllib.request
from typing import Any


def ask_ai(system_prompt: str, user_prompt: str) -> str:
    """Envia um pedido ao modelo da API edu e devolve a resposta textual."""
    api_key = os.environ.get("EDU_API_KEY", "").strip()
    base_url = os.environ.get("EDU_API_URL", "").strip().rstrip("/")
    model = os.environ.get("EDU_API_MODEL", "").strip()
    if not (api_key and base_url and model):
        raise RuntimeError(
            "Variáveis EDU_API_URL, EDU_API_KEY e EDU_API_MODEL não definidas. "
            "Exporta-as antes de usar IA (Passo 0.4)."
        )

    payload: dict[str, Any] = {
        "model": model,
        "max_tokens": 2048,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    escolhas = data.get("choices", [])
    if not escolhas:
        return ""
    return str(escolhas[0].get("message", {}).get("content", ""))
