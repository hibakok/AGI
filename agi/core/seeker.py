# -*- coding: utf-8 -*-
"""Искатель опыта (этап 487, фронт «Каркас»): система САМА добывает текст.

Зачем: классы смысла и конструкции учатся из повторов — им нужен большой
текст, а диалог даёт тысячи токенов. Каркас без топлива пуст. Человек не
обязан ничего настраивать: программа добывает опыт сама, двумя источниками.

1. СВОЯ ДОКУМЕНТАЦИЯ (офлайн, первый старт). Новорождённая система (опыта
   меньше OWN_FRESH токенов) первым делом читает README и docs/ репозитория
   как книгу: миллион токенов русского текста — и заодно знание о себе.
2. СЕТЬ (во сне). Пока человек печатает, отдельная нить раз в PACE_NET секунд
   просит у публичного API русской Википедии порцию случайных статей
   (только чтение), чистит викитекст и складывает готовый текст в очередь;
   поток сна забирает очередную порцию в Поток тем же путём, что и файлы
   опыта (Stream.text). Потолки: MAX_ARTICLES статей и MAX_BYTES знаков за
   жизнь папки данных; очередь невыученного полна — сеть ждёт. Флаг среды
   AGI_NONET=1 выключает сеть; проверки мастерской (AGI_STREAM_TINY) сети
   и самочтения не знают вовсе.

Вход — поток опыта, папка данных, корень программы; выход — знаки опыта,
число статей, файлы data/сеть/NNNN.txt (прозрачность: что прочитано).

Кирпичики: plain (викитекст -> чистый текст), own_text (корень -> текст
документации), Seeker.read_own (первый старт -> знаков), Seeker.fetch (одна
порция из сети -> (текст, статей)), Seeker.drain (очередь -> поток),
Seeker.start/stop (нить).
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path
from typing import Optional, Tuple

from ..system import web

API = "https://ru.wikipedia.org/w/api.php"
BATCH = 50               # статей за один запрос
PACE_NET = 4.0           # секунд между запросами (вежливость к сервису)
MAX_ARTICLES = 5000      # потолок статей за жизнь папки данных
MAX_BYTES = 30_000_000   # потолок знаков из сети
OWN_FRESH = 5000         # токенов опыта меньше — система новорождённая
OWN_CHUNK = 20000        # знаков документации за порцию
OWN_MAX = 4_000_000      # потолок знаков документации
QUEUE_FULL = 200_000     # столько невыученных токенов в очереди — сеть ждёт

_FILE = re.compile(r"\[\[(?:File|Image|Файл|Изображение):[^\]]*\]\]", re.I)
_TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
_REF = re.compile(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", re.S)
_TAG = re.compile(r"<[^>]+>")
_LINK = re.compile(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]")
_EXT = re.compile(r"\[(?:https?|ftp)://[^\s\]]+(?:\s+([^\]]*))?\]")
_HEAD = re.compile(r"^(={2,})\s*(.*?)\s*\1\s*$", re.M)
_EMPH = re.compile(r"'{2,}")
_MARKS = re.compile(r"^[\s:;*#|!]+", re.M)


def plain(wiki: str) -> str:
    """Викитекст -> чистый текст: без шаблонов, ссылок-скобок, тегов, разметки списков."""
    text = _FILE.sub(" ", wiki)
    for _ in range(4):                      # вложенные шаблоны счищаются изнутри
        if "{{" not in text:
            break
        text = _TEMPLATE.sub(" ", text)
    text = _REF.sub(" ", text)
    text = _TAG.sub(" ", text)
    text = _LINK.sub(lambda m: m.group(1).strip(), text)
    text = _EXT.sub(lambda m: (m.group(1) or "").strip(), text)
    text = _HEAD.sub(lambda m: ". " + m.group(2) + ". ", text)
    text = _EMPH.sub("", text)
    text = _MARKS.sub("", text)
    text = text.replace("||", " ").replace("|", " ")
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def root() -> Path:
    """Корень программы — папка пакета agi (документация репозитория живёт здесь)."""
    return Path(__file__).resolve().parents[3]


def own_text(root: Path) -> str:
    """Документация репозитория одним текстом: README, потом docs/ по порядку имён."""
    files = [root / "README.md"]
    docs = root / "docs"
    if docs.is_dir():
        files += sorted(p for p in docs.rglob("*.md") if "Наработки" not in p.parts)
    parts = []
    size = 0
    for path in files:
        try:
            body = path.read_text(encoding="utf-8")
        except OSError:
            continue
        parts.append(body)
        size += len(body)
        if size >= OWN_MAX:
            break
    return "\n\n".join(parts)[:OWN_MAX]


class Seeker:
    """Искатель опыта: самочтение при рождении, сеть во сне, очередь в поток."""

    def __init__(self, stream, folder: Path, allow_net: bool) -> None:
        self.stream = stream
        self.folder = folder
        self.allow_net = allow_net
        self.articles = 0          # статей из сети за жизнь папки
        self.chars = 0             # знаков из сети
        self.own_chars = 0         # знаков своей документации
        self.requests = 0
        self.error: Optional[str] = None
        self.ready: list = []      # добытый текст, ждущий потока сна
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # --- первый старт ------------------------------------------------------
    def read_own(self, root: Path) -> int:
        """Новорождённой системе прочитать документацию репозитория. -> знаков."""
        if os.environ.get("AGI_STREAM_TINY") or self.stream.tokens > OWN_FRESH:
            return 0
        text = own_text(root)
        for at in range(0, len(text), OWN_CHUNK):
            self.stream.text(text[at:at + OWN_CHUNK])
        self.own_chars = len(text)
        self.stream.dirty = bool(text)
        return self.own_chars

    # --- сеть --------------------------------------------------------------
    def start(self) -> None:
        """Запустить нить добычи (один раз; без сети — молча)."""
        if not self.allow_net or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name="искатель-опыта", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Завершить нить (программа прощается)."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(2.0)

    def full(self) -> bool:
        """Достаточно ли уже добыто (потолки) и успевает ли поток переваривать."""
        return (self.articles >= MAX_ARTICLES or self.chars >= MAX_BYTES
                or len(self.stream.wqueue) > QUEUE_FULL)

    def fetch(self) -> Optional[Tuple[str, int]]:
        """Одна порция из сети: -> (текст статей, сколько статей) или None."""
        url = (API + "?action=query&format=json&formatversion=2&generator=random"
               "&grnnamespace=0&grnlimit=%d&prop=revisions&rvprop=content&rvslots=main" % BATCH)
        raw = web.get(url)
        self.requests += 1
        if not raw:
            return None
        try:
            pages = json.loads(raw)["query"]["pages"]
        except (ValueError, KeyError, TypeError):
            return None
        parts = []
        for page in pages:
            try:
                body = page["revisions"][0]["slots"]["main"]["content"]
            except (KeyError, IndexError, TypeError):
                continue
            if isinstance(body, str):
                parts.append(str(page.get("title", "")) + "\n" + plain(body))
        return ("\n\n".join(parts), len(parts)) if parts else None

    def _loop(self) -> None:
        """Тело нити: пауза — порция — в очередь; потолок — ждать (не выходить)."""
        while not self._stop.wait(PACE_NET):
            if self.full():
                continue
            try:
                got = self.fetch()
            except Exception as error:  # noqa: BLE001 — сеть не рвёт программу
                self.error = "{}: {}".format(type(error).__name__, error)
                continue
            if not got:
                continue
            text, count = got
            try:
                self.folder.mkdir(parents=True, exist_ok=True)
                (self.folder / "%04d.txt" % (self.articles // BATCH)).write_text(text, encoding="utf-8")
            except OSError:
                self.error = "не писать файл опыта сети"
                continue
            self.articles += count
            self.chars += len(text)
            with self._lock:
                self.ready.append(text)

    # --- очередь в поток ---------------------------------------------------
    def drain(self) -> int:
        """Сон забирает добытый текст в Поток (вызывается потоком сна — модель свободна)."""
        with self._lock:
            batch, self.ready = self.ready, []
        for text in batch:
            self.stream.text(text)
        if batch:
            self.stream.dirty = True
        return len(batch)
