# -*- coding: utf-8 -*-
"""HTML → чистый текст: тело вопроса или ответа как речь (этап 561).

Зачем: публичный API вопросов и ответов (seekqa.py) отдаёт тела HTML-ом — с тегами,
сущностями (&lt; &amp; &quot;), блоками кода. Уму нужна речь: слова в порядке, код — строками.

Кирпичики:
- plain(разметка) -> str — без скриптов и стилей; блочные теги — концы строк; прочие теги
  прочь; сущности раскрыты; блок кода (<pre>) сохраняет переносы и отступы;
- cut(текст, предел) -> str — не длиннее предела; обрезка по границе предложения, иначе слова.
"""
from __future__ import annotations

import html as _html
import re

_SKIP = re.compile(r"<(script|style)\b.*?</\1\s*>", re.S | re.I)
_PRE = re.compile(r"<pre\b[^>]*>(.*?)</pre\s*>", re.S | re.I)
_BREAK = re.compile(r"<br\s*/?>", re.I)
_BLOCK = re.compile(r"</?(?:p|div|li|ul|ol|tr|table|blockquote|h[1-6]|dd|dt|section|article)\b[^>]*>", re.I)
_TAG = re.compile(r"<[^>]+>")
_BLANK = re.compile(r"\n\s*\n\s*\n+")
_SENTENCE = re.compile(r"[.!?…][\"»)]?(?=\s|$)")


def _flow(markup: str) -> str:
    """Проза с разметкой -> строки: блочные теги и <br> — концы строк, теги прочь, сущности раскрыты."""
    text = _BREAK.sub("\n", markup)
    text = _BLOCK.sub("\n", text)
    text = _html.unescape(_TAG.sub("", text))
    return "\n".join(" ".join(line.split()) for line in text.splitlines() if line.split())


def _code(inner: str) -> str:
    """Блок кода (внутренность <pre>) -> строки с сохранением отступов, без пустых по краям."""
    text = _html.unescape(_TAG.sub("", _BREAK.sub("\n", inner)))
    lines = [line.rstrip() for line in text.expandtabs(4).splitlines()]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def plain(markup: str) -> str:
    """HTML -> текст: блоки кода сохраняют переносы и отступы, проза — строками абзацев;
    пустых строк подряд не больше одной."""
    clean = _SKIP.sub(" ", markup)
    parts, at = [], 0
    for found in _PRE.finditer(clean):
        if found.start() > at:
            parts.append(_flow(clean[at:found.start()]))
        parts.append(_code(found.group(1)))
        at = found.end()
    if at < len(clean):
        parts.append(_flow(clean[at:]))
    text = "\n\n".join(part for part in (one.strip() for one in parts) if part)
    return _BLANK.sub("\n\n", text).strip()


def cut(text: str, limit: int) -> str:
    """Не длиннее limit знаков: по границе предложения (если она не слишком рано), иначе по слову."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    ends = [found.end() for found in _SENTENCE.finditer(head)]
    if ends and ends[-1] >= limit // 2:
        return head[:ends[-1]]
    at = head.rfind(" ")
    return head[:at] if at >= limit // 2 else head
