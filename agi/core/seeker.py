# -*- coding: utf-8 -*-
"""Искатель опыта (этап 487, фронт «Каркас»): система САМА добывает текст.

Зачем: классы смысла и конструкции учатся из повторов — им нужен большой
текст, а диалог даёт тысячи токенов. Каркас без топлива пуст. Человек не
обязан ничего настраивать: программа добывает опыт сама, двумя источниками.

1. СВОЯ ДОКУМЕНТАЦИЯ (офлайн, первый старт). Новорождённая система (опыта
   меньше OWN_FRESH токенов) первым делом читает README и docs/ репозитория
   как книгу: миллион токенов русского текста — и заодно знание о себе.
   Первая порция — при старте (старт остаётся мгновенным), остальные —
   порциями во сне через ту же очередь, что и сеть (этап 488: до этого
   самочтение молча читало пустую папку — root() смотрел выше корня).
2. СЕТЬ (во сне). Пока человек печатает, отдельная нить раз в PACE_NET секунд
   просит у публичного API русской Википедии порцию случайных статей
   (только чтение), чистит викитекст и складывает готовый текст в очередь;
   поток сна забирает очередную порцию в Поток тем же путём, что и файлы
   опыта (Stream.text). Потолки (этап 488): MAX_ARTICLES статей за жизнь
   папки и потолок знаков, РАСТУЩИЙ С ОПЫТОМ (ceiling: не меньше MAX_BYTES и
   GROW × токенов опыта) — рост системы не закрыт; очередь невыученного полна —
   сеть ждёт. Копии прочитанного — скользящее окно KEEP_FILES файлов: старые
   удаляются, диск не растёт. Флаг среды AGI_NONET=1 выключает сеть;
   проверки мастерской (AGI_STREAM_TINY) сети и самочтения не знают вовсе.

Вход — поток опыта, папка данных, корень программы; выход — знаки опыта,
число статей, файлы data/сеть/NNNN.txt (прозрачность: что прочитано).

Кирпичики: plain (викитекст -> чистый текст), own_text (корень -> текст
документации), Seeker.read_own (первый старт -> знаков), Seeker.fetch (одна
порция из сети -> (текст, статей)), Seeker.ceiling (потолок знаков с ростом
опыта), Seeker._store (порция -> файл; старые копии удалены), Seeker.drain
(очередь -> поток), Seeker.start/stop (нить).
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path
from typing import Optional, Tuple

from ..system import web
from ..stream.config import DEFAULT

API = "https://ru.wikipedia.org/w/api.php"
BATCH = 50               # статей за один запрос
PACE_NET = 4.0           # секунд между запросами (вежливость к сервису)
MAX_ARTICLES = 250_000   # потолок статей за жизнь папки данных (≈ 100 млн токенов опыта)
MAX_BYTES = 500_000_000  # потолок знаков из сети — и не меньше GROW × токенов опыта (растёт с системой)
GROW = 8                 # знаков на токен опыта: потолок растёт вместе с опытом (этап 488)
KEEP_FILES = 100        # копий прочитанного в data/сеть (последние 100 файлов ≈ 30 МБ): старые удаляются — диск не растёт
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
    """Корень программы — папка репозитория (agi/core/seeker.py → parents[2]).

    Рана этапа 487: было parents[3] — папка ВЫШЕ корня; самочтение при рождении
    молча читало пустоту (own_text прощал отсутствие файлов). Исправлено этапом 488.
    """
    return Path(__file__).resolve().parents[2]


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
        """Новорождённой системе прочитать документацию репозитория. -> знаков.

        В режиме проверок не читает: малая модель Потока (профиль TINY — по
        бюджету счёта) или флаг AGI_STREAM_TINY. Рана этапа 487: судили только
        по флагу окружения, а модули этапов идут в одном процессе без него.
        """
        if os.environ.get("AGI_STREAM_TINY") or self.stream.config.nodes < DEFAULT.nodes:
            return 0
        if self.stream.tokens > OWN_FRESH:
            return 0
        text = own_text(root)
        head, rest = text[:OWN_CHUNK], text[OWN_CHUNK:]
        self.stream.text(head)                      # первая порция сразу — старт мгновенный, сну есть окно
        with self._lock:                             # остальные (≈ 0,9 млн токенов) — порциями во сне, раньше сети
            self.ready.extend(rest[at:at + OWN_CHUNK] for at in range(0, len(rest), OWN_CHUNK))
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

    def ceiling(self) -> int:
        """Потолок знаков из сети: не меньше MAX_BYTES и GROW × токенов опыта — растёт с системой."""
        return max(MAX_BYTES, GROW * self.stream.tokens)

    def full(self) -> bool:
        """Достаточно ли уже добыто (потолки) и успевает ли поток переваривать."""
        return (self.articles >= MAX_ARTICLES or self.chars >= self.ceiling()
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
                self._store(text)
            except OSError:
                self.error = "не писать файл опыта сети"
                continue
            self.articles += count
            self.chars += len(text)
            with self._lock:
                self.ready.append(text)

    def _store(self, text: str) -> None:
        """Записать порцию в data/сеть/NNNN.txt (номер = статьи / BATCH); копии старше
        KEEP_FILES удалить — скользящее окно: прозрачность без роста диска."""
        self.folder.mkdir(parents=True, exist_ok=True)
        number = self.articles // BATCH
        (self.folder / ("%04d.txt" % number)).write_text(text, encoding="utf-8")
        if number >= KEEP_FILES:
            (self.folder / ("%04d.txt" % (number - KEEP_FILES))).unlink()

    # --- очередь в поток ---------------------------------------------------
    def drain(self) -> int:
        """Сон забирает добытый текст в Поток (вызывается потоком сна — модель свободна):
        ОДНА порция за вызов (этап 488 — прежде вся очередь разом: 0,9 млн токенов
        самочтения держали бы прощание полминуты). -> число порций."""
        with self._lock:
            batch, self.ready = self.ready[:1], self.ready[1:]
        for text in batch:
            self.stream.text(text)
        if batch:
            self.stream.dirty = True
        return len(batch)
