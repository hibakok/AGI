# -*- coding: utf-8 -*-
"""Знание собственного кода: вопросы о структуре (этап 118, R17 — шаг 1).

Ступень R17 «Знание собственного кода» (docs/Лестница AGI.md, этаж 6
«Собственный код» — столп миссии, требование 8 цели: самоулучшение
структуры). Первый шаг: собственное устройство становится ЗНАНИЕМ
системы. До этапа карта кода (docs/CODE_MAP.md — карточки «модуль —
кирпичик — вход/выход/функция») была документацией для человека;
система о собственной структуре отвечала только пределами (этап 111:
«вот до куда могу») и умениями («что ты умеешь» — строки каталога).
Теперь вопросы «какой у тебя модуль памяти», «как ты устроена»,
«из чего ты состоишь» отвечаются ПО КАРТЕ КОДА — с источником
«мой код» и дословными строками карты, не пересказом наизусть.

Гигиена лимита строк (этап 119): файл вырос за 500 — по методике
«файл растёт — делим» семья разошлась по ролям: разбор карты
и подбор по корням — agi/core/codemap.py (общие кирпичики), вопросы
о носителях умений («чем ты слышишь мнения», R17 — шаг 2) —
agi/core/carriers.py, здесь — только вопросы О СТРУКТУРЕ. Кирпичики
переэкспортируются под прежними именами (прецедент — mind.py
переэкспортирует Reflex/REFLEXES/_matches из reflexes.py): проверки
этапа 118 и «почему» работают без правок.

Правила честности (как у всех ветвей):

- в ответе — дословные строки карты («мой код»), не пересказ:
  уверенность «уверен» — цитата собственных данных;
- карты нет/не читается — честное «карты кода у меня нет» без
  выдумки (файл docs/CODE_MAP.md положен в репозитории, но чтение
  может не удасться — файлы иногда недоступны);
- вопрос не о коде — None (мышление идёт дальше по порядку);
- слово вопроса не нашлось в карте — честное «в карте кода нет
  модуля про это», с примером, как спросить.

Вопрос узнаётся оборотами CODE_PREFIXES («как ты устроена …»,
«какой у тебя модуль …», «из чего ты состоишь» …). Это вопрос
О СЕБЕ, как «что ты не умеешь» (пределы): маршрут selfask, после
пределов и до мнения — сначала «я» целиком, потом взгляд по теме.
Хвост оборота — тема вопроса («памяти», «в поиске фактов»): ищется
в модулях и кирпичиках карты по корню. Обороты длинные
и однозначные: голое «как ты …» здесь НЕ оборот — иначе перехватит
живые вопросы других ветвей («как ты играешь» — ветвь миров,
«как ты думаешь» — мнение); вопрос «как ты ищешь факты» живёт
в соседнем carriers (белый список глаголов умений, этап 119).

Модуль — ветвь мышления (как limits): ни про консоль, ни про
хранение не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from . import carriers, codelinks, text
from .codemap import (REST_WORDS, SHOWN_BRICKS, SKELETON_EDITS,
                      VERB_TAILS, VOWELS, MIN_ROOT_PREFIX, brick_rows,
                      cached_cards, code_cards, map_empty, map_missing,
                      map_text, match_bricks, match_modules, root,
                      same_root, sections)
# Переэкспорт под прежними именами (этап 118 — проверки мастера
# работают без правок; прецедент — mind.py из reflexes.py).
from .codemap import brick_rows as _brick_rows
from .codemap import map_text as _map_text
from .codemap import match_bricks as _match_bricks
from .codemap import match_modules as _match_modules
from .codemap import root as _root
from .codemap import same_root as _same_root
from .codemap import sections as _sections

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState

# Обороты вопроса о собственном коде. «е»/«ё» — оба варианта
# (нормализация регистр убирает, «ё» сохраняет). Обороты длинные
# и однозначные: голое «как ты …» НЕ оборот — иначе перехватит
# живые вопросы других ветвей («как ты играешь» — ветвь миров,
# «как ты думаешь» — мнение); «как дела» — рефлекс (идёт раньше).
CODE_PREFIXES = (
    "как ты устроена",
    "как ты устроен",
    "как работает твой ",
    "как устроена твоя ",
    "как устроен твой ",
    "какой у тебя модуль ",
    "какой модуль у тебя ",
    "какие у тебя модули",
    "какие модули у тебя",
    "из чего ты состоишь",
    "из чего состоит твоя программа",
    "какая у тебя структура",
    "какая у тебя архитектура",
)


def _normalize_lead(phrase: str) -> str:
    """Нормализованная фраза без слов-заполнителей в начале.

    Кирпичик-связка (как у limits): «а как ты думаешь» и «как ты
    думаешь» — одна нормализованная фраза; заполнители — общие
    с вопросом автобиографии (одно правило в bio.LEAD_WORDS).
    """
    from . import bio

    return text.strip_lead(text.normalize(phrase), bio.LEAD_WORDS)


def topic(phrase: str) -> str:
    """Тема вопроса о коде: хвост после оборота / "".

    «какой у тебя модуль памяти» -> «памяти», «как ты устроен
    в поиске фактов» -> «в поиске фактов». Пустая тема при узнанном
    обороте — сама тема («какие у тебя модули» — вся карта кратко).
    Чужая фраза — "" (не вопрос о коде).
    """
    normalized = _normalize_lead(phrase)
    if not normalized:
        return ""
    for prefix in CODE_PREFIXES:
        if not normalized.startswith(prefix):
            continue
        rest = normalized[len(prefix):].strip()
        words = [one for one in rest.split()
                 if one not in REST_WORDS]
        return " ".join(words)
    return ""


def asking(phrase: str) -> bool:
    """Правда ли, что фраза — вопрос о собственном коде."""
    normalized = _normalize_lead(phrase)
    if not normalized:
        return False
    return any(normalized.startswith(prefix) for prefix in CODE_PREFIXES)


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ о собственном коде: (текст, причина, уверенность) / None.

    None — фраза не вопрос о коде (мышление идёт дальше по порядку).
    Сначала проверяется вопрос о носителе умения (carriers.tool_reply:
    «чем ты слышишь мнения», «как ты ищешь факты» — этап 119, тот же
    маршрут selfask, один порядок на всю семью), затем прогноз
    удаления модуля (codelinks.remove_reply: «что изменится, если
    убрать модуль X» — этап 120, честный прогноз по настоящим
    связям кода). Иначе — дословные строки карты кода с источником
    «мой код»: сколько модулей и кирпичиков в карте, найденные
    модули темы и кирпичики темы. Уверенность «уверен»: ответ
    цитирует собственную карту, не выдумывает.
    """
    tool = carriers.tool_reply(phrase, state)
    if tool is not None:
        return tool
    forecast = codelinks.remove_reply(phrase, state)
    if forecast is not None:
        return forecast
    if not asking(phrase):
        return None
    words = topic(phrase).split()
    map_source = map_text(state)
    if not map_source:
        return map_missing()
    # Этап 222 (ревизия 26 разбора): собственный код — опыт смысла.
    # Вопрос о коде разбудил карту (ленивое чтение) — тот же момент
    # тихо кормит нейро-основу словами карты (порция embedcode.
    # feed_portion: строки карточек со знаком «код:», книга голоса
    # — чистые слова, изоляция вырожденного корпуса жива). Корм
    # — материал, не экзамен: мера речи не считается. ОЗУ-состояния
    # проверок кормят так же честно, файла модели не трогая.
    from . import embedcode  # отложенный: цикл карт — embedcode

    embedcode.feed_portion(state.embed, map_source)
    # Этап 146 (петля R20 — «ускорение находок», пятый оборот):
    # разбор карты — с кэшем (cached_cards): карта не менялась между
    # вопросами — карточки и корни готовы, вопрос не парсит карту
    # заново. Этап 149 (второй оборот по указателю): список карточек
    # кода — code_cards (кэш на карту), подбор — по инвертированному
    # индексу корней (codemap.card_index), без полного прохода.
    cards = code_cards(map_source)
    if not cards:
        return map_empty()
    bricks_total = sum(len(card[3]) for card in cards)
    lines = ["Моя структура — по моей карте кода (источник «мой код», "
             "{} модулей, {} кирпичиков):".format(len(cards),
                                                  bricks_total)]
    if words:
        modules = match_modules(words, cards)
        bricks = match_bricks(words, cards)
        if modules:
            shown = modules[:SHOWN_BRICKS]
            more = len(modules) - len(shown)
            lines.append("Модули про «{}»: {}{}.".format(
                " ".join(words), "; ".join(shown),
                " (и ещё {})".format(more) if more > 0 else ""))
        if bricks:
            lines.append("Кирпичики, которые этим занимаются:")
            lines.extend("— {}".format(one) for one in bricks)
        if not modules and not bricks:
            return ("В моей карте кода нет модуля про «{}» — не "
                    "выдумываю. Спросите иначе: «какой у тебя модуль "
                    "памяти», «как ты ищешь факты».".format(
                        " ".join(words)),
                    "темы нет в карте кода", "уверен")
    else:
        lines.append("Модули: {}.".format(
            ", ".join(name for name, _t, _roots, _b in cards[:SHOWN_BRICKS])))
        if len(cards) > SHOWN_BRICKS:
            lines.append("… и ещё {} модулей — спросите «какой у тебя "
                         "модуль <тема>».".format(len(cards) - SHOWN_BRICKS))
    lines.append("Источник — мой код: карта docs/CODE_MAP.md, "
                 "обновляется тем же шагом, что и код.")
    return ("\n".join(lines), "карта кода (мой код)", "уверен")
