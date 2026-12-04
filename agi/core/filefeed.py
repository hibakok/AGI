# -*- coding: utf-8 -*-
"""Папка опыта: файлы как опыт — ступень R6 (этапы 70+71+72).

Ступень R6 «Любые файлы как опыт» (docs/Лестница AGI.md, этаж 2 «Единое
восприятие»): файл, положенный в папку опыта (data/опыт) БЕЗ всякой
команды, сам становится опытом. Требование цели 4 («любые данные —
опыт»): текст, файлы, фото, видео — всё источник знания. Шаг 1 (этап 70)
— текстовые файлы (.txt): при старте папка опрашивается, новые
и измененные файлы читаются, определения извлекаются тем же разбором,
что и у вставленного абзаца (единый путь извлечения — passage.absorb:
один разбор на речь, текст и файлы), знания пишутся видом «из файла
«имя»» (factkind.FILE). Шаг 2 (этап 71) — табличные файлы (.csv/.tsv):
структура (заголовок + строки) сама становится источником определений
(разбор — ветвь tabfeed, вызывается отсюда; единый порядок вписывания
passage._absorb — тот же). Шаг 2а (этап 72) — структурные файлы (.json):
вложенность «имя — значение» даёт определения (разбор — ветвь jsonfeed,
вызывается отсюда; порядок вписывания — тот же). Вопрос по содержимому
отвечается источником «из файла «города.csv»» — мышление не знает, откуда
пришло знание, но честно называет источник (требование цели 5).

Честность ветви (порядок тот же, что у вставленного текста, этап 67):

- источник назван точно: вид знания несёт имя файла (factkind.
  file_kind), ответ говорит «Из файла «города.txt»», «почему» — «из
  файла «города.txt»», уверенность не выше «скорее уверен» (человек дал
  материал, но сказал его не Агни и даже не вложил в диалог);
- известное не перезаписывается, вывод подтверждается (passage._absorb —
  один порядок на все источники потока);
- спор не молчит: спорное знание называется спором в момент чтения
  (passage.dispute_lines — тот же кирпичик, что у вставленного текста);
- непонятое названо: предложения без определений считаются честным
  числом, файлы непонятых форматов — поимённо с потолком;
- прочитанное не перечитывается: список прочитанных (core/feed.py)
  помнит имя и метки файла (размер, время правки); менялся — читается
  снова, не менялся — баннер честно молчит (новостей нет);
- потолок назван числом: MAX_FILES файлов за встречу (средний ПК не
  ждёт старта), остальные честно обещаны «в следующие встречи».

Шаг 2 (этап 71): табличные файлы (.csv/.tsv) читаются ветвью tabfeed —
заголовок и строки дают определения структурой (словарный и
атрибутивный стили), порядок честности тот же, список прочитанных —
тот же (feed.note внутри tabfeed.read_table). Шаг 2а (этап 72):
структурные файлы (.json) читаются ветвью jsonfeed — вложенность
«имя — значение» даёт определения, порядок честности и список
прочитанных — те же (feed.note внутри jsonfeed.read_json). Шаг
этапа 74 (ступень R7): картинки читает ветвь восприятия
(imagefeed.read_image — реестр форматов у image.DECODERS: .ppm,
.bmp, .png, .jpg/.jpeg) — признаки в альбом, классы называются
в разговоре, список прочитанных — тот же (feed.note внутри
imagefeed.read_image).

Модуль — ветвь мышления (как passage.py): знает files, paths, factkind,
passage, tabfeed, jsonfeed и AppState; ни про консоль (строка для баннера собирается
в main.run), ни про хранение памяти. Вызывается из main.run при старте:
папка опыта — первый источник знания, который не проходит через диалог
вообще (фоновость этажа: старт — не диалог, диалог не тормозит).
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import List, Optional, Tuple

from ..system import files, paths
from . import factkind, imagefeed, jsonfeed, passage, tabfeed
from .state import AppState

# Какой файл шаг 1 понимает: текстовый (.txt, любой регистр). Формат
# узнаётся по имени без чтения содержимого — мгновенно и честно;
# таблицы (шаг 2, этап 71) узнаёт tabfeed (.csv/.tsv), структуры
# (шаг 2а, этап 72) — jsonfeed (.json), картинки (этап 74, ступень
# R7) — ветвь восприятия (imagefeed: суффиксы из image.DECODERS —
# .ppm/.bmp/.png/.jpg).
TEXT_SUFFIX = ".txt"

# Сколько новых файлов читать за одну встречу (потолок этажа: средний
# ПК не ждёт старта). Остальные честно обещаны «в следующие встречи» —
# папка не теряется, а распределяется по встречам.
MAX_FILES = 50

# Сколько непонятых файлов (чужой формат, папка) показывать поимённо:
# остальное — честным числом «…и ещё N» (прецедент — UNCLEAR_SHOWN
# у вставленного текста).
UNKNOWN_SHOWN = 3

# Сколько строк спора показывать в баннере: спор бывает длинным
# (все стороны построчно), баннер — компактным местом; остальное —
# честным числом (полный спор покажет вопрос о субъекте).
DISPUTES_SHOWN = 2


def _stamp(path: Path) -> Optional[Tuple[int, float]]:
    """Метки файла: (размер байт, время правки) / None (не вышло).

    Кирпичик списка прочитанных (core/feed.py): метки читаются
    мгновенно, не трогая содержимого — средний ПК, ограничение этажа.
    """
    try:
        info = path.stat()
        return info.st_size, info.st_mtime
    except OSError:
        return None


def _file_line(name: str, learned: int, confirmed: int, known: int,
               unclear: int) -> str:
    """Строка прочитанного файла для баннера: «— «имя»: выучил N …».

    Ненулевые части названы числом с правильной формой слова (passage.
    plural — один кирпичик формы на все отчёты), нулевые не шумят.
    Пустой файл (всё нули) — честно пустой: читать было нечего.
    """
    parts = ["выучил {} {}".format(
        learned, passage.plural(learned, "новое знание", "новых знания",
                                "новых знаний"))]
    if confirmed:
        parts.append("подтвердил {} {}".format(
            confirmed, passage.plural(confirmed, "вывод", "вывода",
                                       "выводов")))
    if known:
        parts.append("уже знал {}".format(known))
    if unclear:
        parts.append("не понял {} {}".format(
            unclear, passage.plural(unclear, "предложение", "предложения",
                                    "предложений")))
    if len(parts) == 1 and learned == 0:
        return "— «{}»: пустой — читать нечего.".format(name)
    return "— «{}»: {}.".format(name, ", ".join(parts))


def _read_one(path: Path, stamp: Tuple[int, float],
              state: AppState) -> Tuple[str, List[str]]:
    """Читает один файл опыта: (строка отчёта, строки спора).

    Порядок честности — passage (единый путь извлечения): новые тройки
    пишутся видом «из файла «имя»», вывод подтверждается (становится
    фактом), известное не трогается. Спор собирается тем же кирпичиком,
    что у вставленного текста (dispute_lines). Файл помечается
    прочитанным (feed.note) с метками ДО чтения: что читал, то и пометил.
    Не читается (не UTF-8) — честная строка, прочитанным НЕ помечается:
    починят кодировку — прочитается в следующую встречу.
    """
    size, mtime = stamp
    content = files.read_text(path)
    if content is None:
        return ("— «{}»: не смог прочитать — нужен текст в кодировке "
                "UTF-8.".format(path.name)), []
    found = passage.statements(content)
    learned, confirmed, known, unclear = passage.absorb(
        content, state.memory, factkind.file_kind(path.name))
    state.feed.note(path.name, size, mtime)
    line = _file_line(path.name, len(learned), len(confirmed),
                      len(known), len(unclear))
    return line, passage.dispute_lines(state.memory, found)


def read_new(state: AppState) -> str:
    """Читает новые файлы папки опыта: готовый блок для баннера / «».

    Главный кирпичик этапа 70: папка опыта (paths.experience_dir)
    опрашивается при старте — файлы, положенные без всякой команды,
    становятся знанием. Читаются новые и изменившиеся файлы (список
    прочитанных — state.feed): тексты (.txt — definitions извлекаются
    passage.absorb), таблицы (.csv/.tsv — этап 71, R6 — шаг 2:
    заголовок и строки дают определения структурой, tabfeed.read_table;
    разбор описан там), структуры (.json — этап 72) и картинки
    (.ppm/.bmp — этап 74, R7 — шаг 1: imagefeed.read_image, признаки
    в альбом). Возвращает блок строк для баннера: заголовок,
    прочитанные файлы, непонятое, спор. Пустая строка — честная
    тишина: папки нет, пуста или всё уже прочитано — баннер
    не шумит.
    """
    folder = paths.experience_dir()
    if not files.ensure_dir(folder):
        return ""  # папку не создать — опыта нет, честная тишина
    try:
        entries = sorted(folder.iterdir(), key=lambda one: one.name)
    except OSError:
        return ""
    texts: List[Tuple[Path, Tuple[int, float]]] = []
    tables: List[Tuple[Path, Tuple[int, float], str]] = []
    structures: List[Tuple[Path, Tuple[int, float]]] = []
    pictures: List[Tuple[Path, Tuple[int, float]]] = []
    unknown: List[Tuple[str, str]] = []
    for entry in entries:
        stamp = _stamp(entry)
        if stamp is None:
            unknown.append((entry.name, "не смог прочитать"))
        elif entry.is_dir():
            unknown.append((entry.name, "это папка, а не файл"))
        elif entry.suffix.lower() == TEXT_SUFFIX:
            if state.feed.is_new(entry.name, stamp[0], stamp[1]):
                texts.append((entry, stamp))
        elif entry.suffix.lower() in tabfeed.TABLE_SUFFIXES:
            if state.feed.is_new(entry.name, stamp[0], stamp[1]):
                tables.append((entry, stamp,
                               tabfeed.TABLE_SUFFIXES[entry.suffix.lower()]))
        elif entry.suffix.lower() == jsonfeed.JSON_SUFFIX:
            if state.feed.is_new(entry.name, stamp[0], stamp[1]):
                structures.append((entry, stamp))
        elif entry.suffix.lower() in imagefeed.IMAGE_SUFFIXES:
            # Картинки (этап 74, R7 — шаг 1): suffix узнаёт ветвь
            # восприятия (image.DECODERS), смотрит imagefeed.read_image
            # — тот же список прочитанных и потолок, один порядок.
            if state.feed.is_new(entry.name, stamp[0], stamp[1]):
                pictures.append((entry, stamp))
        else:
            unknown.append((entry.name,
                            "пока не понимаю формат — читаю тексты {}, "
                            "таблицы {}, структуры {} и картинки {}".format(
                                TEXT_SUFFIX,
                                "/".join(sorted(tabfeed.TABLE_SUFFIXES)),
                                jsonfeed.JSON_SUFFIX,
                                "/".join(sorted(imagefeed.IMAGE_SUFFIXES)))))
    lines: List[str] = []
    disputes: List[str] = []
    for path, stamp in texts[:MAX_FILES]:
        line, file_disputes = _read_one(path, stamp, state)
        lines.append(line)
        disputes += file_disputes
    # Таблицы (этап 71): общий потолок файлов с текстами — встреча
    # не тяжелеет от одного вида опыта.
    for path, stamp, sep in tables[:MAX_FILES]:
        line, file_disputes = tabfeed.read_table(path, stamp, sep, state)
        lines.append(line)
        disputes += file_disputes
    # Структурные файлы (этап 72, R6 — шаг 2а): JSON — тот же общий
    # потолок, вложенность «имя — значение» даёт определения.
    for path, stamp in structures[:MAX_FILES]:
        line, file_disputes = jsonfeed.read_json(path, stamp, state)
        lines.append(line)
        disputes += file_disputes
    # Картинки (этап 74, R7 — шаг 1): PPM и BMP — тот же общий
    # потолок с текстами и таблицами; признаки — в альбом, знание
    # о классах приходит из разговора (visionmind).
    for path, stamp in pictures[:MAX_FILES]:
        line, file_disputes = imagefeed.read_image(path, stamp, state)
        lines.append(line)
        disputes += file_disputes
    if not lines and not unknown:
        return ""  # новостей нет — тишина
    lines = ["Папка опыта ({}):".format(paths.experience_place())] + lines
    if len(texts) > MAX_FILES:
        rest = len(texts) - MAX_FILES
        lines.append("…и ещё {} {} — прочитаю в следующие встречи.".format(
            rest, passage.plural(rest, "файл", "файла", "файлов")))
    if len(tables) > MAX_FILES:
        rest = len(tables) - MAX_FILES
        lines.append("…и ещё {} {} — прочитаю в следующие встречи.".format(
            rest, passage.plural(rest, "файл", "файла", "файлов")))
    if len(structures) > MAX_FILES:
        rest = len(structures) - MAX_FILES
        lines.append("…и ещё {} {} — прочитаю в следующие встречи.".format(
            rest, passage.plural(rest, "файл", "файла", "файлов")))
    if len(pictures) > MAX_FILES:
        rest = len(pictures) - MAX_FILES
        lines.append("…и ещё {} {} — прочитаю в следующие встречи.".format(
            rest, passage.plural(rest, "файл", "файла", "файлов")))
    if unknown:
        lines += ["— «{}»: {}.".format(name, why)
                  for name, why in unknown[:UNKNOWN_SHOWN]]
        if len(unknown) > UNKNOWN_SHOWN:
            lines.append("…и ещё {} {} не понял.".format(
                len(unknown) - UNKNOWN_SHOWN,
                passage.plural(len(unknown) - UNKNOWN_SHOWN,
                               "файл", "файла", "файлов")))
    if disputes:
        lines += disputes[:DISPUTES_SHOWN]
        if len(disputes) > DISPUTES_SHOWN:
            lines.append("…и ещё {} {} — спросите о предмете спора."
                         .format(len(disputes) - DISPUTES_SHOWN,
                                 passage.plural(len(disputes) - DISPUTES_SHOWN,
                                                "спор", "спора", "споров")))
    return "\n".join(lines)


# Как часто опрашивать папку опыта во время диалога (шаг 3, этап 73:
# фоновость) — в репликах. Слишком частый опрос шумит статистикой
# диска, слишком редкий — файл лежит мёртвым грузом; раз в несколько
# реплик — честный баланс для живого диалога.
POLL_EVERY = 5

# Сколько секунд тратить на фоновый опрос за один раз (потолок этажа:
# реплика не ждёт опыта). Опрос читает только имена и метки (стат)
# — это мгновенно; потолок страховает от больного диска (сетевой
# диск, антивирус): дольше — честное молчание, следующий опрос
# дочитает (список прочитанных feed помнит, что уже опыт).
POLL_SECONDS = 0.05


def count(memory) -> int:
    """Сколько знаний «из файлов» в памяти (для «статуса», этап 70).

    Виды «из файла «имя»» разные у разных имён — счёт идёт по правилу
    вида (factkind.is_file), а не по точной строке.
    """
    return sum(1 for key, _value in memory.items()
               if factkind.is_file(memory.kind(key)))


def _poll_entries() -> Optional[List[Tuple[str, int, float]]]:
    """Метки всех файлов папки опыта (без чтения содержимого) / None.

    Кирпичик фонового опроса (этап 73): только имена и метки — stat
    на каждый файл, содержимое не трогается. Файлы, чьи метки менялись
    (is_new), читаются обычным путём (read_new) — тем же разбором
    и порядком честности, что и при старте: фоновость не отдельный
    механизм, а тот же опрос в другой момент. Папки нет — None
    (нечего опрашивать); потолок времени не вышел — список готов
    (больной диск честно молчит, следующий опрос дочитает).
    """
    folder = paths.experience_dir()
    try:
        entries = sorted(folder.iterdir(), key=lambda one: one.name)
    except OSError:
        return None
    stamps: List[Tuple[str, int, float]] = []
    started = time.monotonic()
    for entry in entries:
        if time.monotonic() - started > POLL_SECONDS:
            return None  # больной диск — честное молчание
        stamp = _stamp(entry)
        if stamp is None or entry.is_dir():
            continue  # нечитаемое и папки — дело полного опроса (read_new)
        stamps.append((entry.name, stamp[0], stamp[1]))
    return stamps


def poll(state: AppState) -> bool:
    """Есть ли в папке опыта новые файлы (фоновый опрос, этап 73)?

    Дёшев: только имена и метки (stat), содержимое не читается.
    True — есть новые или изменившиеся файлы (вызывающий зовёт
    read_new — обычный путь чтения с тем же порядком честности);
    False — новостей нет. Порогу POLL_EVERY реплик отвечает вызывающий
    (repl.run): опрос — кирпичик, ритм — момент цикла диалога.
    """
    stamps = _poll_entries()
    if stamps is None:
        return False
    return any(state.feed.is_new(name, size, mtime)
               for name, size, mtime in stamps)
