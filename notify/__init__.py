"""Avisos personales al chat privado de Telegram.

Uso:
    from notify import notify
    notify("La sesión caducó", key="session")

Nunca lanza excepciones: si falta la configuración o Telegram no responde, lo registra en el log y
devuelve False, para que el programa que la usa siga funcionando.
"""
from __future__ import annotations

import asyncio
import html
import json
import logging
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

__all__ = ["notify", "anotify", "configured"]
__version__ = "0.1.0"

log = logging.getLogger("notify")

CONFIG_FILE = Path(os.environ.get("NOTIFY_CONFIG", Path.home() / ".config" / "notify" / ".env"))
STATE_FILE = Path.home() / ".cache" / "notify" / "cooldown.json"
TIMEOUT = 10            # s como máximo esperando a Telegram
MAX_LEN = 4000          # Telegram admite 4096 caracteres por mensaje

_file_cache: dict[str, str] | None = None
_warned_missing = False


def _read_file() -> dict[str, str]:
    # Lee el archivo de configuración una sola vez (formato KEY=valor, con # para comentarios)
    global _file_cache
    if _file_cache is None:
        _file_cache = {}
        try:
            for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                _file_cache[k.strip()] = v.strip().strip("'\"")
        except OSError:
            pass
    return _file_cache


def _setting(name: str) -> str:
    # Primero las variables de entorno (servidores, Docker); después el archivo del usuario
    return os.environ.get(name) or _read_file().get(name, "")


def configured() -> bool:
    """True si hay token y chat_id."""
    return bool(_setting("NOTIFY_TELEGRAM_TOKEN") and _setting("NOTIFY_TELEGRAM_CHAT_ID"))


def _default_source() -> str:
    # Nombre del programa (carpeta del script) y del equipo, para saber de dónde viene el aviso
    main = sys.modules.get("__main__")
    path = Path(getattr(main, "__file__", "") or sys.argv[0] or "python").resolve()
    name = path.parent.name if path.stem in ("main", "__main__", "bot", "app", "run") else path.stem
    return f"{name} @ {socket.gethostname()}"


def _cooldown_hit(key: str, cooldown: float) -> bool:
    # Devuelve True si ese aviso ya se mandó hace menos de `cooldown` s (guardado en disco: sobrevive a reinicios)
    now = time.time()
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    if now - state.get(key, 0) < cooldown:
        return True
    state = {k: t for k, t in state.items() if now - t < 7 * 86400}   # limpia claves viejas
    state[key] = now
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        pass
    return False


def notify(text: str, *, key: str | None = None, cooldown: float = 600, source: str | None = None,
           silent: bool = False) -> bool:
    """Manda `text` al chat privado de Telegram. Devuelve True si Telegram lo aceptó.

    key: identifica el aviso; si se repite antes de `cooldown` segundos, no se vuelve a mandar.
    source: quién avisa (por defecto, el programa y el equipo; o NOTIFY_SOURCE).
    silent: llega sin sonido.
    """
    global _warned_missing
    try:
        token = _setting("NOTIFY_TELEGRAM_TOKEN")
        chat_id = _setting("NOTIFY_TELEGRAM_CHAT_ID")
        if not (token and chat_id):
            if not _warned_missing:
                log.warning("notify sin configurar: faltan NOTIFY_TELEGRAM_TOKEN / NOTIFY_TELEGRAM_CHAT_ID "
                            "(variables de entorno o %s)", CONFIG_FILE)
                _warned_missing = True
            return False
        if key and _cooldown_hit(key, cooldown):
            log.info("aviso «%s» omitido: ya se mandó hace menos de %g s", key, cooldown)
            return False
        src = source or _setting("NOTIFY_SOURCE") or _default_source()
        body = f"<b>{html.escape(src)}</b>\n{html.escape(str(text))}"
        if len(body) > MAX_LEN:
            body = body[:MAX_LEN] + "…"
        payload = json.dumps({"chat_id": chat_id, "text": body, "parse_mode": "HTML",
                              "disable_notification": silent}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=payload,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            ok = bool(json.loads(resp.read()).get("ok"))
        if not ok:
            log.warning("Telegram no aceptó el aviso")
        return ok
    except urllib.error.HTTPError as e:
        # No se registra la URL: lleva el token
        log.warning("Telegram respondió %s al mandar el aviso", e.code)
    except Exception as e:  # noqa: BLE001 - un aviso nunca debe tumbar el programa
        log.warning("no se pudo mandar el aviso: %s", type(e).__name__)
    return False


async def anotify(text: str, **kwargs) -> bool:
    """Igual que notify(), sin bloquear el bucle de asyncio."""
    return await asyncio.to_thread(notify, text, **kwargs)
