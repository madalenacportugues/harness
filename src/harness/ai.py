"""Comunicação com o agente de IA (IAedu)."""

import json
import os
import urllib.request
import uuid


def ask_ai(system_prompt: str, user_prompt: str) -> str:
    """Envia um pedido ao agente IAedu e devolve a resposta textual."""
    api_key = os.environ.get("EDU_API_KEY", "").strip()
    base_url = os.environ.get("EDU_API_URL", "").strip()
    channel = os.environ.get("EDU_API_CHANNEL", "").strip()
    if not (api_key and base_url and channel):
        raise RuntimeError("Variáveis EDU_API_URL, EDU_API_KEY e EDU_API_CHANNEL não definidas.")

    boundary = f"----Boundary{uuid.uuid4().hex}"
    campos = {
        "channel_id": channel,
        "thread_id": str(uuid.uuid4()),
        "user_info": "{}",
        "message": f"{system_prompt}\n\n{user_prompt}",
    }
    body = (
        "".join(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'
            for k, v in campos.items()
        )
        + f"--{boundary}--\r\n"
    )

    req = urllib.request.Request(
        base_url,
        data=body.encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        partes = []
        for linha in resp.read().decode("utf-8").splitlines():
            if not linha.strip():
                continue
            evento = json.loads(linha)
            if evento.get("type") == "token":
                partes.append(str(evento.get("content", "")))
        return "".join(partes)
