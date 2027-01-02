# -*- coding: utf-8 -*-
"""Искатель опыта (этап 487, фронт «Каркас»): система САМА добывает текст.

Зачем: классы смысла и конструкции учатся из повторов — им нужен большой
текст, а диалог даёт тысячи токенов. Каркас без топлива пуст. Человек не
обязан ничего настраивать: программа добывает опыт сама, тремя источниками.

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
   опыта (Stream.text). Потолки (этап 488; этап 504): статей за жизнь папки —
   НЕ МЕНЬШЕ MAX_ARTICLES, потолок знаков — не меньше MAX_BYTES, и ОБА РАСТУТ
   С ОПЫТОМ (GROW × токенов опыта; article_ceiling, ceiling) — рост системы
   не закрыт. Этап 504: добыча больше не
   ждёт очереди весов (прежде сеть молчала часами, пока медленный взгляд не
   выучит свои 200 тыс. токенов); очередь весов ограничена сама (stream.W_QUEUE_CAP).
   Копии прочитанного — скользящее окно KEEP_FILES файлов: старые
   удаляются, диск не растёт. Флаг среды AGI_NONET=1 выключает сеть;
   проверки мастерской (AGI_STREAM_TINY) сети и самочтения не знают вовсе.

3. КОД (этап 506): файлы СТАНДАРТНОЙ БИБЛИОТЕКИ Python самой программы (папка os.__file__;
   читать, не исполнять): офлайн, всегда на диске, бесплатный опыт программирования.
   Потолок CODE_MAX знаков за жизнь папки; копии — data/сеть/кодNNNN.txt, тем же окном.

4. ДАМП (этап 507): прежде сети — часть дампа той же Википедии с сервера
   дампов (agi/core/seekdump.py): первые 60 МБ сжатой части — ~15 млн токенов
   статей за одну выгрузку, без счётчика запросов; порции — до DUMP_CHARS знаков
   из локального буфера. Сеть недоступна или части исчерпаны — дамп выключается,
   источник — API (пункт 2). Локальные порции (дамп, код) нить не выдерживает
   PACE_NET: пауза — только после обращения к сети и при очереди из READY_MAX
   порций (темп подачи — темп потребления потока сна, а не темп API).

5. ДИЕТА (этап 561, seekdiet.py): какой источник кормит следующим, решает смесь с долями
   (seekdiet.DIET): Википедия; КНИГИ (русская классика в общественном достоянии — случайные
   страницы Викисвитчины, BOOK_API, тем же запросом и чисткой, что Википедия; копии —
   data/сеть/книгаNNNN.txt); ЖИВЫЕ ДИАЛОГИ (seekqa.py — вопросы и лучшие ответы Stack
   Exchange парами «вопрос, ответ»: Поток слышит их школьными парами, ум — по ролям;
   копии — data/сеть/вопросыNNNN.txt); код; документация о себе («себя»: новорождённый
   читает её уже не всю первой, а своей долей). Недоступный источник (офлайн, квота,
   потолок, исчерпан) пропускается; без сети остаются код и документация.

Вход — поток опыта, папка данных, корень программы; выход — знаки опыта,
число статей, файлы data/сеть/NNNN.txt и data/сеть/кодNNNN.txt (прозрачность: что прочитано).

Кирпичики: plain (викитекст -> чистый текст), own_text (корень -> текст
документации), Seeker.read_own (первый старт -> знаков), Seeker.fetch (одна
порция добычи: дамп прежде сети -> (текст, статей)), Seeker._dump_portion (буфер
дампа -> порция; пустой буфер — выгрузка следующей части), Seeker.ceiling (потолок знаков с ростом
опыта), Seeker._store (порция -> файл; старые копии удалены), Seeker.next_code (следующий файл
кода -> текст), Seeker._portion (одна порция по диете: _alive — доступен ли источник,
_take — добыть порцию), Portion (текст порции + род + пары диалога), Seeker.drain
(очередь -> поток; диалоговые порции — школьными парами), Seeker.start/stop (нить).
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path
from typing import Optional, Tuple

from . import seekdump, seekdiet, seekqa
from ..system import web
from ..stream.config import DEFAULT

API = "https://ru.wikipedia.org/w/api.php"
BATCH = 50               # статей за один запрос
PACE_NET = 4.0           # секунд между запросами (вежливость к сервису)
MAX_ARTICLES = 250_000   # нижняя граница потолка статей: сам потолок растёт с опытом (article_ceiling)
ART_CHARS = 2000         # знаков в статье: потолок статей = не меньше MAX_ARTICLES и GROW × токенов опыта / ART_CHARS
MAX_BYTES = 500_000_000  # потолок знаков из сети — и не меньше GROW × токенов опыта (растёт с системой)
GROW = 8                 # знаков на токен опыта: потолок растёт вместе с опытом (этап 488)
KEEP_FILES = 100        # копий прочитанного в data/сеть (последние 100 файлов ≈ 30 МБ): старые удаляются — диск не растёт
CODE_MAX = 40_000_000   # потолок знаков кода за жизнь папки (≈ вся стандартная библиотека)
CODE_FILE_MAX = 400_000 # файлы кода больше — не читаются (сгенерированные таблицы)
CODE_SKIP = ("site-packages", "test", "tests", "idlelib", "lib2to3", "__pycache__", "turtledemo")
                        # пакеты без пользы для речи: чужие библиотеки, тесты, устаревшее, байткод
DUMP_CHARS = 100_000     # знаков в порции дампа — как полная порция сети (шагу сна есть окно)
BOOK_API = "https://ru.wikisource.org/w/api.php"   # Викисвитчина: русская классика в общественном достоянии (этап 561)
BOOK_BATCH = 10          # страниц за запрос к Викисвитчине (страница — стихотворение, глава, рассказ)
BOOK_MIN = 2000          # знаков в странице меньше — не книга (оглавления, заготовки)
BOOK_MAX = 300_000_000   # потолок знаков книг за жизнь папки — и не меньше GROW × токенов опыта
PAGE_MAX = 200_000       # потолок одной страницы (Викисвитчина хранит и своды законов в сотни тысяч знаков)
READY_MAX = 8            # порций в очереди добычи, прежде чем нить ждёт: темп подачи — темп потребления
DRAIN_FULL = 3           # порций за шаг сна при полной очереди (темп подачи догоняет многоядерную Башню)
OWN_FRESH = 5000         # токенов опыта меньше — система новорождённая
OWN_CHUNK = 20000        # знаков документации за порцию
OWN_MAX = 4_000_000      # потолок знаков документации


class Portion(str):
    """Порция добычи: текст (строка — её, как прежде, читают поток, проверки и копии) + род kind
    («сеть», «код», «книга», «вопросы», «себя») и dialogues — пары (вопрос, ответ) живого
    диалога (этап 561), которые ум слышит по ролям."""

    kind = "сеть"
    dialogues: Tuple[Tuple[str, str], ...] = ()

    def __new__(cls, text: str, kind: str = "сеть", dialogues=()) -> "Portion":
        one = super().__new__(cls, text)
        one.kind = kind
        one.dialogues = tuple(dialogues)
        return one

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
        self.allow_code = allow_net   # код стандартной библиотеки — источник только полной программы
        self.code_files: list = []   # ещё не прочитанные файлы кода (пусто — список не составлен)
        self.code_chars = 0         # знаков кода прочитано
        self.code_done = False      # код исчерпан (список кончился или потолок CODE_MAX) — источник диеты молчит
        self.code_stored = 0        # копий кода записано
        self.fetches = 0            # обращений к добыче (счётчик доли кода)
        self.chars = 0             # знаков из сети
        self.own_chars = 0         # знаков своей документации
        self.dump: list = []       # статьи дампа, ждущие порций (локальный буфер)
        self.dump_part = 0         # какая часть дампа выгружается следующей
        self.dump_articles = 0     # статей из дампа
        self.dump_off = False      # дамп выключен (нет сети, части исчерпаны) — источник API
        self.last_net = False      # последняя добыча ходила в сеть: пауза нити — только после неё
        self.requests = 0
        self.error: Optional[str] = None
        self.ready: list = []      # добытый текст, ждущий потока сна
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.diet = seekdiet.Diet()   # этап 561: смесь источников
        self.book_chars = 0         # знаков книг прочитано
        self.allow_books = True     # книги доступны (проверки выключают)
        self.threads = seekqa.Threads()
        self.own_rest: list = []      # документация о себе, ждущая своей доли диеты
        self.book_stored = 0          # копий книг записано
        self.thread_stored = 0        # копий живых диалогов записано
        self.own_stored = 0           # копий документации записано

    # --- первый старт ------------------------------------------------------
    def read_own(self, root: Path, consumers=()) -> int:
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
        for consume in consumers:                    # этап 546: та же порция — всем ученикам, без второй добычи
            consume(head)
        with self._lock:                             # остальные (≈ 0,9 млн токенов) — своей долей диеты (этап 561), не все первой
            self.own_rest = [rest[at:at + OWN_CHUNK] for at in range(0, len(rest), OWN_CHUNK)]
        self.own_chars = len(text)
        self.stream.dirty = bool(text)
        return self.own_chars

    # --- сеть --------------------------------------------------------------
    def start(self, force: bool = False) -> None:
        """Запустить нить добычи (один раз; без сети — молча, если не force: жизнь ума без
        человека, этап 564, запускает нить и офлайн — код и документация локальны, сети не требуют;
        сама нить без сети к сети не ходит)."""
        if (not self.allow_net and not force) or self._thread is not None:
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

    def article_ceiling(self) -> int:
        """Потолок статей за жизнь папки данных: не меньше MAX_ARTICLES и GROW × токенов опыта / ART_CHARS
        — растёт с опытом (этап 504: прежний потолок 250 тыс. статей ≈ 100 млн токенов закрывал
        жизнь программы за несколько недель)."""
        return max(MAX_ARTICLES, GROW * self.stream.tokens // ART_CHARS)

    def full(self) -> bool:
        """Достаточно ли уже добыто: потолки статей (растёт с опытом) и знаков за жизнь папки данных.

        Этап 504: прежде добыча ждала очереди весов (200 тыс. невыученных токенов), а веса
        учат лишь малую долю опыта за шаг сна — сеть молчала часами, и весь ум недополучал
        опыт. Теперь очередь весов ограничена (stream._queue_trim), память потока — бюджетами,
        и подача идёт темпом добычи: медленный взгляд не держит остальных."""
        return self.articles >= self.article_ceiling() or self.chars >= self.ceiling()

    def _dump_portion(self) -> Optional[Tuple[str, int]]:
        """Порция из буфера дампа: до DUMP_CHARS знаков (одна статья — минимум). Пустой буфер — выгрузить
        следующую часть (~40 с в нити добычи); нет сети или части исчерпаны — дамп выключается до конца
        работы и источник — API, как прежде. -> (текст, статей) или None."""
        if self.dump_off:
            return None
        if not self.dump:
            self.dump = seekdump.load(self.dump_part, plain)
            self.dump_part += 1
            if not self.dump:
                self.dump_off = True
                return None
        parts, size = [], 0
        while self.dump and (not parts or size < DUMP_CHARS):
            article = self.dump.pop(0)
            if len(article) > DUMP_CHARS:          # статья длиннее порции: режем по абзацу, хвост — вперёд буфера
                cut = article.rfind("\n", DUMP_CHARS // 2, DUMP_CHARS) + 1 or DUMP_CHARS
                self.dump.insert(0, article[cut:])
                article = article[:cut]
            parts.append(article)
            size += len(article)
        self.dump_articles += len(parts)
        return "\n\n".join(parts), len(parts)

    def fetch(self) -> Optional[Tuple[str, int]]:
        """Одна порция добычи: дамп (локальный буфер) прежде сети; -> (текст статей, сколько статей) или None.
        last_net — обращение к API было (пауза нити — только после него)."""
        local = self._dump_portion()
        if local is not None:
            return local
        return self._fetch_api(API, BATCH)

    def _fetch_api(self, api: str, batch: int, minimum: int = 0) -> Optional[Tuple[str, int]]:
        """Случайные страницы API проекта Викимедиа (Википедия, Викисвитчина) -> (текст «заголовок +
        чистый текст», сколько страниц) или None; короче minimum знаков — пропущены. last_net —
        обращение к сети было (пауза нити — только после него)."""
        self.last_net = True
        url = (api + "?action=query&format=json&formatversion=2&generator=random"
               "&grnnamespace=0&grnlimit=%d&prop=revisions&rvprop=content&rvslots=main" % batch)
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
                text = (str(page.get("title", "")) + "\n" + plain(body))[:PAGE_MAX]
                if len(text) >= minimum:
                    parts.append(text)
        return ("\n\n".join(parts), len(parts)) if parts else None

    def _loop(self) -> None:
        """Тело нити: порция (дамп, код или сеть) — в очередь; пауза PACE_NET — только после обращения
        к сети, после пустой добычи и при полной очереди (READY_MAX): локальные порции не ждут (этап 507 —
        темп подачи равен темпу потребления); потолок сети — ждать (не выход)."""
        while not self._stop.wait(PACE_NET if self.last_net or len(self.ready) >= READY_MAX else 0.0):
            try:
                got = self._portion()
            except Exception as error:  # noqa: BLE001 — сеть и диск не рвут программу
                self.error = "{}: {}".format(type(error).__name__, error)
                self.last_net = True
                continue
            if not got:
                self.last_net = True               # ждать: потолок сети или пустой ответ
                continue
            text, count, code = got
            kind = getattr(text, "kind", "сеть")   # простая строка (заглушки проверок) — как сеть
            try:
                if kind == "код":
                    self.code_stored += 1
                    self._store(text, "код", self.code_stored)
                elif kind == "книга":
                    self.book_stored += 1
                    self._store(text, "книга", self.book_stored)
                elif kind == "вопросы":
                    self.thread_stored += 1
                    self._store(text, "вопросы", self.thread_stored)
                elif kind == "себя":
                    self.own_stored += 1
                    self._store(text, "себя", self.own_stored)
                else:
                    self._store(text)
            except OSError:
                self.error = "не писать файл опыта сети"
                continue
            self.articles += count
            if kind == "сеть":
                self.chars += len(text)
            with self._lock:
                self.ready.append(text)

    def _portion(self) -> Optional[Tuple[str, int, bool]]:
        """Одна порция добычи — по ДИЕТЕ (этап 561): какой источник кормит следующим, решает
        seekdiet.Diet (доли — seekdiet.DIET); недоступный источник (офлайн, квота, потолок,
        исчерпан) пропускается. -> (текст, статей, это код) или None (ждать: доступных нет).
        Прежде было «каждая CODE_EVERY-я порция — код, остальные — сеть» (этап 506)."""
        self.fetches += 1
        self.last_net = False
        for _ in range(len(self.diet.shares) + 1):   # источник может иссякнуть при добыче — круг идёт дальше
            source = self.diet.next(self._alive)
            if source is None:
                return None
            got = self._take(source)
            if got is not None:
                return got
            if self._alive(source):
                return None      # источник молчит, хотя доступен (сеть отказала): ждать, а не перебирать
        return None

    def _alive(self, source: str) -> bool:
        """Доступен ли источник диеты прямо сейчас (без сети и диска)."""
        if source == "сеть":
            return not self.full() and (bool(self.dump) or self.allow_net)
        if source == "код":
            return self.allow_code and not self.code_done
        if source == "книга":
            return (self.allow_net and self.allow_books
                    and self.book_chars < max(BOOK_MAX, GROW * self.stream.tokens))
        if source == "вопросы":
            return self.allow_net and self.threads.alive()
        return bool(self.own_rest)      # «себя»

    def _take(self, source: str) -> Optional[Tuple[str, int, bool]]:
        """Добыть порцию источника -> (Portion, статей, это код) или None (источник молчит)."""
        if source == "код":
            code = self.next_code()
            return (Portion(code, "код"), 0, True) if code else None
        if source == "книга":
            got = self._fetch_api(BOOK_API, BOOK_BATCH, BOOK_MIN)
            if got:
                self.book_chars += len(got[0])
                return Portion(got[0], "книга"), got[1], False
            return None
        if source == "вопросы":
            self.last_net = True
            pairs = self.threads.next()
            return (Portion(seekqa.portion(pairs), "вопросы", pairs), 0, False) if pairs else None
        if source == "себя":
            with self._lock:
                chunk = self.own_rest.pop(0) if self.own_rest else ""
            return (Portion(chunk, "себя"), 0, False) if chunk else None
        got = self.fetch()            # дамп прежде API — внутри fetch; last_net ставит она же
        return (Portion(got[0], "сеть"), got[1], False) if got else None

    # --- код стандартной библиотеки --------------------------------------
    def code_list(self) -> list:
        """Файлы кода стандартной библиотеки Python программы (папка os.__file__) по именам, без
        бесполезных пакетов (CODE_SKIP). -> список путей (нет Python-папки — пусто)."""
        where = getattr(os, "__file__", None)
        folder = Path(where).resolve().parent if where else None
        if folder is None or not folder.is_dir():
            return []
        return sorted(p for p in folder.rglob("*.py")
                      if not any(part in CODE_SKIP for part in p.relative_to(folder).parts))

    def next_code(self) -> Optional[str]:
        """Следующий файл кода -> текст с первой строкой «# имя_файла», или None (список
        исчерпан, потолок CODE_MAX знаков, файл не читается — пропущен)."""
        if self.code_chars >= CODE_MAX:
            self.code_done = True
            return None
        if not self.code_files:
            self.code_files = self.code_list()
        while self.code_files:
            path = self.code_files.pop(0)
            try:
                if path.stat().st_size > CODE_FILE_MAX:
                    continue
                body = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            self.code_chars += len(body)
            self.code_done = not self.code_files   # последний файл списка прочитан — источник диеты молчит
            return "# " + path.name + "\n" + body
        self.code_done = True
        return None

    def _store(self, text: str, prefix: str = "", number: Optional[int] = None) -> None:
        """Записать порцию в data/сеть/NNNN.txt (номер = статьи / BATCH; код — «кодNNNN.txt» со
        своим счётом); копии старше KEEP_FILES удалить — скользящее окно: прозрачность без роста диска."""
        self.folder.mkdir(parents=True, exist_ok=True)
        if number is None:
            number = self.articles // BATCH
        (self.folder / ("%s%04d.txt" % (prefix, number))).write_text(text, encoding="utf-8")
        if number >= KEEP_FILES:
            (self.folder / ("%s%04d.txt" % (prefix, number - KEEP_FILES))).unlink()

    # --- очередь в поток ---------------------------------------------------
    def drain(self, consumers=(), wait=None) -> int:
        """Сон забирает добытый текст в Поток (вызывается потоком сна — модель свободна):
        ОДНА порция за вызов (этап 488 — прежде вся очередь разом: 0,9 млн токенов
        самочтения держали бы прощание полминуту); полная очередь — DRAIN_FULL порции (этап 507:
        темп подачи догоняет многоядерную Башню, не перегружая шаг сна). -> число порций.
        consumers (этап 546) получают те же порции; wait=True оставляет их в очереди."""
        if wait is not None and wait():
            return 0
        with self._lock:
            want = DRAIN_FULL if len(self.ready) >= READY_MAX else 1
            batch, self.ready = self.ready[:want], self.ready[want:]
        for text in batch:
            if getattr(text, "dialogues", ()):    # этап 561: живой диалог — школьными парами (опыт без мер и эпизодов)
                try:
                    for ask, reply in text.dialogues:
                        self.stream.school(ask, reply)
                except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError, MemoryError):
                    pass
            else:
                self.stream.text(text)
            for consume in consumers:
                consume(text)
        if batch:
            self.stream.dirty = True
        return len(batch)
