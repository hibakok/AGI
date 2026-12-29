# -*- coding: utf-8 -*-
"""Сеть без сторонних библиотек: один осторожный запрос текста.

Единственный выход программы в сеть. Только чтение, только публичные
страницы; офлайн, отказ или таймаут — не авария, а «нет» (None).

Кирпичики: get (адрес -> текст страницы в utf-8 или None).
"""
from __future__ import annotations

import socket
import urllib.request
from typing import Optional

UA = "Agni-AGI/0.472 (research; pure Python; https://github.com/hibakok/AGI)"
MAX_BYTES = 8_000_000    # потолок одного ответа: больше — обрезано


def get(url: str, timeout: float = 10.0) -> Optional[str]:
    """GET адреса -> текст (utf-8); любая ошибка сети — None."""
    try:
        request = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.read(MAX_BYTES).decode("utf-8", errors="replace")
    except (OSError, ValueError, socket.timeout):   # URLError — наследник OSError
        return None
