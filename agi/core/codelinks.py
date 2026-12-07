# -*- coding: utf-8 -*-
"""Связи собственного кода: кто кого импортирует (этап 120, R17 — шаг 3).

Сценарий ступени R17 «Знание собственного кода» (docs/Лестница AGI.md):
«что изменится, если убрать модуль X» — честный прогноз ПО СВЯЗЯМ.
Связи берутся из настоящего кода, не из догадки: скан читает строки
импорта («import …», «from . import …», «from .имя import …») всех
файлов программы и собирает, кто кого импортирует. Код — текст
(основа R17): извлечение знаний из него работает и для структуры,
и для связей.

Честность прогноза — суть: удаление НЕ исполняется (себя без модуля
система не запускает — выдумывать последствия нечестно), поэтому
ответ называет только то, что видит: импортеров модуля (без него
их ветви не соберутся — это видно из импортов) и роли из карты
кода (codemap). Уверенность «скорее уверен», причина честно называет
прогноз. Импортеров нет — честная строка об этом (ветвь стоит
особняком), а не выдуманное «ничего не случится».

Вопрос узнаётся оборотами REMOVE_PREFIXES («что изменится, если
убрать …», «что будет без …», «что сломается без …»; нормализация
убирает запятые); хвост — тема модуля (слово «модуль» служебное)
ищется в карте тем же подбором по корням (codemap.match_modules):
«мнений» находит opinion.py, «памяти» — memory.py. Тема в карте
не нашлась — честный отказ без выдумки. Маршрут — selfask →
codemind (вопрос о собственном коде) → сюда (перед вопросом
о структуре); карты нет — честный отказ, общий на семью.

Скан ленивый, один раз на встречу (state.code_links): чтение
всех файлов программы — миллисекунды, старт не тяжелее. Файлы
программы — пакет agi плюс корневые точки входа (start.py);
мастерская tools/ — не часть программы, в скан не входит.
Модуль ни про консоль, ни про хранение не знает (пути — только
свой собственный адрес в пакете).
"""
from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from . import text
from .codemap import (REST_WORDS, SHOWN_BRICKS, code_cards, map_empty,
                      map_missing, map_text, match_modules)

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState

# Обороты вопроса о последствиях удаления модуля. Нормализация
# убирает знаки препинания — обороты без запятых. «е»/«ё» — оба
# варианта (нормализация регистр убирает, «ё» сохраняет).
REMOVE_PREFIXES = (
    "что изменится если убрать",
    "что будет если убрать",
    "что случится если убрать",
    "что сломается если убрать",
    "что изменится без",
    "что будет без",
    "что сломается без",
)

# Служебное слово хвоста — не часть имени модуля («убрать МОДУЛЬ
# мнений» спрашивает про «мнений»).
MODULE_WORDS = ("модуль", "модуля", "модулю", "модулем")

# Слова строки импорта, которые именами не являются.
KEY_WORDS = frozenset({"import", "from", "as"})


def _names(line: str) -> List[str]:
    """Имена из строки импорта: слова из латиницы, цифр и «_».

    «from .codemap import REST_WORDS, SHOWN_BRICKS» -> ["codemap",
    "REST_WORDS", "SHOWN_BRICKS"] (точки и запятые не части имён).
    Ключевые слова не отсюда — фильтрует скан (KEY_WORDS).
    """
    cleaned = re.sub(r"[^0-9A-Za-z_ ]", " ", line)
    return [one for one in cleaned.split() if one not in KEY_WORDS]


def _package_root() -> str:
    """Корень пакета agi (этот файл — agi/core/codelinks.py)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _entry_files() -> Tuple[str, ...]:
    """Корневые точки входа программы: .py рядом с пакетом (start.py).

    Программа — пакет agi плюс точка входа; соседние папки
    (мастерская tools/, документация docs/) — не программа,
    их файлы в скан не входят.
    """
    parent = os.path.dirname(_package_root())
    try:
        listed = os.listdir(parent)
    except OSError:
        return ()
    return tuple(os.path.join(parent, one) for one in sorted(listed)
                 if one.endswith(".py"))


def scan(root: str, extra: Tuple[str, ...] = ()) -> Dict[str, List[str]]:
    """Импортеры имён: {имя: [файлы относительно корня репозитория]}.

    Читаются все .py пакета (root) и перечисленные файлы (extra —
    точки входа). Строка импорта — та, что начинается «import »
    или «from »: имена из неё (модули и ввозимые имена) получают
    файл в импортеры. Один файл в список одного имени попадает
    один раз. Не читается файл — честно пропущен (без выдумки);
    порядок файлов сортирован — скан детерминирован.
    """
    files = []
    for folder, _sub, names in os.walk(root):
        for name in sorted(names):
            if name.endswith(".py"):
                files.append(os.path.join(folder, name))
    files.extend(one for one in extra if one.endswith(".py"))
    base = os.path.dirname(os.path.normpath(root))
    links: Dict[str, List[str]] = {}
    for path in sorted(files):
        try:
            with open(path, encoding="utf-8") as handle:
                source = handle.read()
        except OSError:
            continue
        relative = os.path.relpath(path, base).replace(os.sep, "/")
        imported = set()
        for line in source.splitlines():
            stripped = line.strip()
            if not (stripped.startswith("import ")
                    or stripped.startswith("from ")):
                continue
            imported.update(_names(stripped))
        for name in imported:
            links.setdefault(name, []).append(relative)
    return links


def _links(state: AppState) -> Dict[str, List[str]]:
    """Импортеры настоящего кода (лениво, один раз на встречу).

    Первый вопрос о последствиях запускает скан; повторные берут
    готовое из состояния встречи (state.code_links — как карта
    кода state.code_map_text).
    """
    if getattr(state, "code_links", None) is None:
        state.code_links = scan(_package_root(), _entry_files())
    return state.code_links


def _normalize_lead(phrase: str) -> str:
    """Нормализованная фраза без слов-заполнителей в начале.

    Кирпичик-связка (как у growth и codemind): «а что будет без
    памяти» и «что будет без памяти» — одна нормализованная фраза;
    заполнители — общие с вопросом автобиографии (bio.LEAD_WORDS).
    """
    from . import bio

    return text.strip_lead(text.normalize(phrase), bio.LEAD_WORDS)


def remove_topic(phrase: str) -> str:
    """Тема вопроса о последствиях удаления: хвост / "".

    «что изменится, если убрать модуль мнений» -> «мнений»,
    «что будет без памяти» -> «памяти». Служебное слово «модуль»
    и заполнители (REST_WORDS) сняты; чужая фраза — "" (не вопрос
    о последствиях).
    """
    normalized = _normalize_lead(phrase)
    if not normalized:
        return ""
    for prefix in REMOVE_PREFIXES:
        if not normalized.startswith(prefix):
            continue
        rest = normalized[len(prefix):].strip()
        words = [one for one in rest.split()
                 if one not in REST_WORDS]
        if words and words[0] in MODULE_WORDS:
            words = words[1:]
        return " ".join(words)
    return ""


def remove_reply(phrase: str,
                 state: AppState) -> Optional[Tuple[str, str, str]]:
    """Прогноз удаления модуля: (текст, причина, уверенность) / None.

    None — фраза не вопрос о последствиях (мышление идёт дальше
    по порядку). Иначе — честный прогноз по связям: модуль
    из карты (подбор по корням), его импортеры из настоящего
    кода (скан), роли импортеров из карты. Удаление не исполняется:
    ответ честно помечен «прогноз, не проверка», уверенность
    «скорее уверен». Темы в карте нет — честный отказ.
    """
    theme = remove_topic(phrase)
    if not theme:
        return None
    map_source = map_text(state)
    if not map_source:
        return map_missing()
    # Этап 146 (петля R20 — «ускорение находок»): разбор карты —
    # с кэшем (cached_cards), как у codemind и carriers.
    # Этап 149 (второй оборот по указателю): список карточек кода —
    # code_cards (кэш на карту), подбор — по инвертированному
    # индексу корней (codemap.card_index), без полного прохода.
    cards = code_cards(map_source)
    if not cards:
        return map_empty()
    found = match_modules(theme.split(), cards)
    if not found:
        return ("Убрать «{}» я не могу предсказать: в моей карте кода "
                "нет модуля про это — не выдумываю. Спросите иначе: "
                "«что изменится, если убрать модуль памяти».".format(
                    theme),
                "темы нет в карте кода", "уверен")
    titles = {card[0]: card[1] for card in cards}
    links = _links(state)
    lines = ["Прогноз по связям моего кода (мой код):"]
    for one in found[:SHOWN_BRICKS]:
        file_name = one.split(" — ", 1)[0]
        stem = os.path.splitext(os.path.basename(file_name))[0]
        importers = links.get(stem, [])
        lines.append("Убрать {}:".format(one))
        if importers:
            lines.append("— импортируют его (без него не соберутся):")
            shown = importers[:SHOWN_BRICKS]
            more = len(importers) - len(shown)
            for one_importer in shown:
                title = titles.get(one_importer, "")
                lines.append("—— {}{}".format(
                    one_importer,
                    " — {}".format(title) if title else ""))
            if more > 0:
                lines.append("—— … и ещё {} файл{}.".format(
                    more, "" if more == 1 else "а"))
        else:
            lines.append("— импортеров нет: по моим связям ветвь "
                         "стоит особняком (что изменится в ответах — "
                         "не вижу, не выдумываю)")
    if len(found) > SHOWN_BRICKS:
        lines.append("… и ещё {} модул{} по теме.".format(
            len(found) - SHOWN_BRICKS,
            "ь" if len(found) - SHOWN_BRICKS == 1 else "ей"))
    lines.append("Прогноз, не проверка: я смотрю свои связи и карту, "
                 "но себя без модуля не запускаю — говорю только "
                 "о том, что вижу.")
    return ("\n".join(lines), "прогноз по связям кода (мой код)",
            "скорее уверен")
