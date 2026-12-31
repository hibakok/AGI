# -*- coding: utf-8 -*-
"""Проверка этапа 507 — ДАМП ВИКИПЕДИИ КАК ИСТОЧНИК ОПЫТА (agi/core/seekdump.py, agi/core/seeker.py).

Быстрая (секунды; без сети). Что доказывает:
0. Оглавление дампа: из синтетического списка — имена частей статей по номерам, без повторов; без частей — пусто.
   Выгрузка: запрос диапазона от нуля, bz2 разжат до целого XML (заглушка ответа).
1. Разбор дампа: из синтетического XML статья выходит чистым текстом с заголовком; перенаправление,
   не-статья, короткий текст и страница без конца отброшены; сущности XML раскрыты до чистильщика.
2. Порции дампа: буфер режется по DUMP_CHARS знаков; пустой буфер — следующая часть; части исчерпаны —
   дамп выключается и добыча идёт в API. Отрицательный контроль: пока в дампе есть статьи, API не тронут.
3. Темп добычи: после локальной порции нить не ждёт паузы сети и заполняет очередь ровно до READY_MAX;
   после сетевой — ждёт (отрицательный контроль: прежнее правило — ни одной порции за то же время).
4. Словарь потока понимает статью дампа; копии порций — data/сеть/NNNN.txt.
5. Словарь на богатом тексте: просмотр забвения — раз на WAITING_CAP новых слов, а не на каждое
   (прежде кодирование 800 тыс. токенов замедлялось в 7 раз); память кандидатов — не выше двух потолков.
Запуск: python3 tools/stage507_check.py (из корня репозитория).
"""
from __future__ import annotations

import bz2
import io
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core import seekdump as D  # noqa: E402
from agi.core import seeker as S  # noqa: E402
from agi.core.seeker import Seeker, plain  # noqa: E402
from agi.stream.config import DEFAULT, TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.subwords import SUB_BASE  # noqa: E402
from agi.stream.tokens import WAITING_CAP, Vocab  # noqa: E402

FAILED = []
T0 = time.time()

ARTICLE = "'''Кит''' — морское [[млекопитающее|животное]]&lt;ref&gt;сноска&lt;/ref&gt;{{подст:ударение}} " + \
    " ".join("слово%d" % i for i in range(30))
XML = ("<mediawiki>"
       '<page><title>Кит</title><ns>0</ns><redirect title="Китообразные"/><revision><text>куда-то</text></revision></page>'
       '<page><title>Шаблон:К</title><ns>10</ns><revision><text>' + ARTICLE + "</text></revision></page>"
       '<page><title>Кит</title><ns>0</ns><revision><text xml:space="preserve">' + ARTICLE + "</text></revision></page>"
       '<page><title>А</title><ns>0</ns><revision><text>слишком коротко</text></revision></page>'
       '<page><title>Обрывок</title><ns>0</ns><revision><text>без конца</text></rev')


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


class _Answer:
    """Заглушка ответа сети: читает кусочки из байтов, как контекстный менеджер urllib."""

    def __init__(self, data: bytes) -> None:
        self._io = io.BytesIO(data)

    def read(self, n: int = -1) -> bytes:
        return self._io.read(n)

    def __enter__(self) -> "_Answer":
        return self

    def __exit__(self, *args) -> bool:
        return False


def check_names() -> None:
    """Оглавление дампа и выгрузка — на заглушках сети."""
    index = ('<a href="ruwiki-latest-pages-articles12.xml-p900000p950000.bz2">x</a>'
             '<a href="ruwiki-latest-pages-articles1.xml-p1p81242.bz2">y</a>'
             '<a href="ruwiki-latest-pages-articles1.xml-p1p81242.bz2">y</a> ruwiki-latest-pages-meta-history.xml.bz2')
    D._NAMES, ranges = [], []
    S.web.get = lambda url, timeout=10.0: index
    ok("части дампа: из оглавления — только части статей, по номерам, без повторов",
       D.part_names(refresh=True) == ["ruwiki-latest-pages-articles1.xml-p1p81242.bz2", "ruwiki-latest-pages-articles12.xml-p900000p950000.bz2"],
       str(D.part_names()))
    S.web.get = lambda url, timeout=10.0: "оглавление без частей"
    ok("части дампа: оглавление без частей — пусто (дамп выключится, источник — API)", D.part_names(refresh=True) == [], "")
    S.web.get = lambda url, timeout=10.0: None          # настоящий web.get при аварии сети отвечает None
    ok("части дампа: сеть молчит — не авария, а пусто (дамп выключится)", D.part_names(refresh=True) == [], "")
    D.urllib.request.urlopen = lambda req, timeout=60: ranges.append(req.get_header("Range")) or _Answer(bz2.compress(XML.encode("utf-8")))
    ok("выгрузка: запрос диапазона от нуля, bz2 разжат, XML цел",
       D.download("часть", mb=1, xml_mb=1) == XML and ranges == ["bytes=0-1000000"], str(ranges))
    D._NAMES = ["часть"]                                # оглавление уже прочитано: остаётся сама выгрузка
    D.urllib.request.urlopen = lambda req, timeout=60: (_ for _ in ()).throw(OSError("нет сети"))
    ok("выгрузка: авария сети — не исключение (load отвечает пустым списком, искатель возьмёт API)", D.load(0, plain) == [], "")


def check_pages() -> None:
    """Разбор дампа на синтетическом XML."""
    got = D.pages(XML, plain)
    ok("разбор дампа: одна статья — перенаправление, не-статья, короткий текст и страница без конца отброшены",
       len(got) == 1, "статей %d" % len(got))
    body = got[0] if got else ""
    ok("разбор дампа: заголовок первой строкой, разметка и сноски счищены, сущности раскрыты",
       body.startswith("Кит\n") and "морское животное" in body and "[[" not in body and "&lt;" not in body
       and "сноска" not in body and "подст" not in body and body.count(" ") > 30, body[:60])
    ok("разбор дампа: без чистильщика разметка остаётся (чистильщик — настоящая работа страниц)",
       "<ref>" in (D.pages(XML, lambda t: t) or [""])[0] and "[[" in (D.pages(XML, lambda t: t) or [""])[0], "")


def check_portions() -> None:
    """Порции дампа, исчерпание, переход в API."""
    with tempfile.TemporaryDirectory() as tmp:
        sk, calls, loads = Seeker(Stream(TINY), Path(tmp), allow_net=True), [], []
        D.load = lambda index, clean: loads.append(index) or (["а" * 60_000, "б" * 60_000, "в" * 60_000] if index == 0 else [])
        S.web.get = lambda url, timeout=10.0: calls.append(url) or None      # заглушка сети: ответа нет
        text, count = sk.fetch()
        ok("порция дампа: режется по DUMP_CHARS знаков (две статьи по 60 тыс. — одна порция), API не тронут",
           count == 2 and len(text) == 2 * 60_000 + 2 and not calls and sk.dump_articles == 2 and not sk.last_net,
           "статей %d, знаков %d, сети %d" % (count, len(text), len(calls)))
        text, count = sk.fetch()
        ok("порция дампа: хвост буфера — своя порция", count == 1 and len(text) == 60_000, "статей %d" % count)
        ok("порция дампа: пустой буфер — выгружена следующая часть; части исчерпаны — дамп выключен, добыча в API",
           sk.fetch() is None and sk.dump_off and loads == [0, 1] and len(calls) == 1 and sk.last_net,
           "выгрузки %s, сети %d" % (loads, len(calls)))
        sk.dump_off, sk.dump = False, ["x" * 250_000 + "\n" + "y" * 10]
        text, count = sk.fetch()
        ok("порция дампа: статья длиннее порции режется (по абзацу, нет его — по DUMP_CHARS), хвост остаётся в буфере",
           count == 1 and len(text) <= S.DUMP_CHARS and sk.dump == [["x" * 250_000 + "\n" + "y" * 10][0][len(text):]],
           "порция %d знаков, в буфере %d" % (len(text), len(sk.dump[0]) if sk.dump else 0))
        sk.dump, sk.dump_off = [], False
        ok("порция дампа: выключенный дамп не переспрашивает сеть дампов при каждом обращении",
           sk.fetch() is None and len(calls) == 2 and sk.dump_off, "")


def check_pace() -> None:
    """Темп нити добычи: локальные порции без паузы, сетевые — с паузой; очередь ограничена."""
    with tempfile.TemporaryDirectory() as tmp:
        sk = Seeker(Stream(TINY), Path(tmp), allow_net=True)
        sk._portion = lambda: ("текст порции", 1, False)                 # локальная порция без сети
        sk.start()
        time.sleep(0.6)
        sk.stop()
        files = sorted(p.name for p in Path(tmp).glob("*.txt"))
        ok("темп: локальные порции не ждут паузы сети — очередь ровно READY_MAX порций (не дальше: память)",
           len(sk.ready) == S.READY_MAX and sk.articles == S.READY_MAX, "в очереди %d из %d" % (len(sk.ready), S.READY_MAX))
        ok("копии порций дампа: файлы NNNN.txt в папке сети (номер = статьи / BATCH)", files == ["0000.txt"], str(files))
        ok("слив в поток: полная очередь отдаёт DRAIN_FULL порции за шаг, неполная — одну",
           sk.drain() == S.DRAIN_FULL and len(sk.ready) == S.READY_MAX - S.DRAIN_FULL and sk.drain() == 1,
           "после двух сливов в очереди %d" % len(sk.ready))
    with tempfile.TemporaryDirectory() as tmp:
        sk = Seeker(Stream(TINY), Path(tmp), allow_net=True)
        sk._portion, sk.last_net = (lambda: ("текст порции", 1, False)), True   # последняя добыча была сетевой
        sk.start()
        time.sleep(0.6)
        sk.stop()
        ok("темп: после сетевой порции нить ждёт PACE_NET (отрицательный контроль — прежнее правило)",
           not sk.ready and sk.articles == 0, "в очереди %d" % len(sk.ready))


def check_vocab() -> None:
    """Словарь на потоке новых слов: просмотры забвения редкие, память ограничена, повышения работают."""
    v = Vocab(DEFAULT)
    calls, orig = [], v._forget_rare
    v._forget_rare = lambda: calls.append(1) or orig()              # счётчик просмотров
    rare = ["а%d" % i for i in range(DEFAULT.vocab_max)]            # активные слова: по одной встрече
    common = ["б%d" % i for i in range(50_000)]                     # кандидаты: по пять встреч
    ids = v.encode(" ".join(rare + [w for w in common for _ in range(5)]))   # каждый кандидат — пять встреч подряд
    ok("словарь: поток новых слов — просмотров забвения не больше, чем встречи / WAITING_CAP + 2 (прежде — на каждое новое слово сверх потолка)",
       len(calls) <= len(common) * 5 // WAITING_CAP + 2, "просмотров %d" % len(calls))
    ok("словарь: память кандидатов между просмотрами — не выше двух потолков", len(v._waiting) <= 2 * WAITING_CAP,
       "ожидающих %d при потолке %d" % (len(v._waiting), WAITING_CAP))
    ok("словарь: слова сверх потолка — подслова (номер от SUB_BASE; этап 509 прежде были корзины BUCKET_BASE)",
       min(ids[len(rare):]) >= SUB_BASE, "минимальный номер %d" % min(ids[len(rare):]))
    v.count(ids)
    ok("словарь: после счёта частые кандидаты получают свои номера (повышения работают)", v.promoted > 0,
       "повышено %d, ожидающих %d" % (v.promoted, len(v._waiting)))


def main() -> int:
    check_names()
    check_vocab()
    check_pages()
    check_portions()
    check_pace()
    check_vocab()
    print("stage507_check: %s (%.1f с)" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED),
                                            time.time() - T0))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all

if __name__ == "__main__":
    sys.exit(main())
