# -*- coding: utf-8 -*-
"""ЧАСТЬ ДАМПА ВИКИПЕДИИ — опыт без лимита API (этап 507).

Зачем: искатель просил у публичного API по 50 случайных статей раз в 4 секунды
(~1,6 тыс. токенов в секунду), а Башня учит ~4,6 тыс. токенов в секунду на ядро:
на ПК с работниками сна главный двигатель голодает. Сервер дампов
(dumps.wikimedia.org) отдаёт ту же Википедию файлами: первые 60 МБ сжатой части
— ~15 млн токенов статей за одну выгрузку (~40 с), без счётчика запросов.

Кирпичики: part_names (имена частей дампа по номерам), download (первые мегабайты
части -> разжатый XML), pages (XML -> тексты статей чистильщиком искателя),
load (номер части -> статьи). Вход — номер части и чистильщик; выход — список
текстов статей (первая строка — заголовок). Только стандартная библиотека;
ошибка сети — не авария, а пустой список (искатель тогда берёт API).
"""
from __future__ import annotations

import bz2
import re
import socket
import urllib.request
from typing import Callable, List
from xml.sax.saxutils import unescape

from ..system import web
from ..system.web import UA

INDEX = "https://dumps.wikimedia.org/ruwiki/latest/"
PART = re.compile(r"ruwiki-latest-pages-articles(?:\d+)\.xml-p\d+p\d+\.bz2")   # без групп: findall даёт имя целиком
PAGE = re.compile(r"<page>(.*?)</page>", re.S)
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
TEXT = re.compile(r"<text[^>]*>(.*?)</text>", re.S)
DOWNLOAD_MB = 60       # сжатых мегабайт одной выгрузки (запрос диапазона: начало файла)
XML_MB = 250           # разжатых мегабайт разбирать (хватает среднему ПК)
MIN_WORDS = 30         # короче — не статья (заготовки; перенаправления отброшены раньше)

_NAMES: List[str] = []  # список частей, прочитанный один раз за работу


def _number(name: str) -> int:
    """Номер части дампа по имени (…articles12.xml… → 12)."""
    return int(re.search(r"articles(\d+)", name).group(1))


def part_names(refresh: bool = False) -> List[str]:
    """Имена частей дампа статей по номерам (1, 2, …); нет сети — пусто. Список читается один раз."""
    global _NAMES
    if _NAMES and not refresh:
        return _NAMES
    raw = web.get(INDEX, timeout=20.0)
    found = sorted(set(PART.findall(raw or "")), key=_number)
    _NAMES = found
    return found


def download(name: str, mb: int = DOWNLOAD_MB, xml_mb: int = XML_MB) -> str:
    """Начало сжатой части дампа (запрос диапазона) -> разжатый XML до xml_mb МБ.
    Обрыв на границе — норма: страница без конца отбрасывается при разборе."""
    request = urllib.request.Request(INDEX + name, headers={"User-Agent": UA, "Range": "bytes=0-%d" % (mb * 1_000_000)})
    dec, out, size = bz2.BZ2Decompressor(), [], 0
    with urllib.request.urlopen(request, timeout=60) as answer:
        while True:
            chunk = answer.read(1 << 20)
            if not chunk:
                break
            try:
                piece = dec.decompress(chunk)
            except (EOFError, OSError, ValueError):      # конец сжатого потока в середине
                break
            out.append(piece)
            size += len(piece)
            if size >= xml_mb * 1_000_000:
                break
    return b"".join(out).decode("utf-8", "ignore")


def pages(xml: str, clean: Callable[[str], str]) -> List[str]:
    """XML страниц дампа -> тексты статей: перенаправления, не-статьи и тексты короче MIN_WORDS
    слов отброшены; сущности XML раскрыты до чистильщика (тот же, что у API)."""
    out = []
    for page in PAGE.finditer(xml):
        block = page.group(1)
        if "<redirect" in block or "<ns>0</ns>" not in block:
            continue
        text = TEXT.search(block)
        if text is None:
            continue
        title = TITLE.search(block)
        body = clean(unescape(text.group(1)))
        if len(body.split()) >= MIN_WORDS:
            out.append(unescape(title.group(1)) + "\n" + body if title else body)
    return out


def load(index: int, clean: Callable[[str], str]) -> List[str]:
    """Статьи части № index (с нуля); нет сети, ошибка или части исчерпаны — пусто."""
    try:
        names = part_names()
        if index >= len(names):
            return []
        return pages(download(names[index]), clean)
    except (OSError, ValueError, EOFError, socket.timeout, re.error):   # bz2 падает OSError/EOFError/ValueError
        return []


__all__ = ["part_names", "download", "pages", "load", "DOWNLOAD_MB", "XML_MB", "MIN_WORDS"]
