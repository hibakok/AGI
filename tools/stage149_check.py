# -*- coding: utf-8 -*-
"""Проверки этапа 149 (петля R20 — шаг 6: инвертированный индекс корней).

Второй оборот петли по указателю живого роста: после выноса корней
из цикла (topic_stems, этап 148) в подборе модулей и кирпичиков
карты кода остался полный проход — каждый вопрос о коде перебирал
все карточки и все строки (220 карточек × 1618 кирпичиков, десятки
тысяч сравнений same_root на вопрос). Правка: codeindex.py —
инвертированный индекс корней (точная основа / первые 4 знака /
согласный скелет — НАДМНОЖЕСТВО кандидатов всех трёх ветвей
same_root), каждый кандидат проверяется тем же same_root дословно;
живой список карточек — code_cards (кэш на карту), чужой список —
прежний полный проход (card_index: свой список — индекс, чужой —
None, без поведения).

Критическая честность индекса: наивный словарь «корень → карточки»
сломал бы нечёткие ветви same_root («мыслишь» перестал бы находить
«мышление», «числа» — «число»), поэтому корзины дают надмножество,
а решение принимает тот же same_root — эквивалентность не
предполагается, а проверяется дословно.

Что проверяется (быстро, без долгих прогонов — потолок сессии):

1. ЭКВИВАЛЕНТНОСТЬ на настоящей карте: индекс == полный проход ==
   наивный эталон прежней логики (дословно, списками) на десятках
   тем, включая пустую, чужую, многословную и хитрые корни
   (равенство, общее начало с гласным хвостом, скелет, короткие);
2. СИНТЕТИКА: маленькая карта со свежими словами + двести случайных
   тем зерном — индекс == полный проход и там; прежний 3-формат
   карточек (чужой список) идёт полным проходом как раньше;
3. ВЫЗОВЫ: same_root зовётся на ПОРЯДКИ реже полного прохода
   (счётчик вызовов — детерминированное доказательство, урок
   честного замера этапа 148: числа честнее секунд);
4. ВРЕМЯ — только страховка от регресса (щедрый потолок ×1.2);
5. ЖИВАЯ ПРОГРАММА: вопросы о коде отвечают прежним ответом,
   повтор — дословно; карта без индекса не выдумывает.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import random
import time

from checklib import expect, repl_turn, run_program


def _scan_modules(topic_words, cards, root, same_root, min_stem,
                  normalize):
    """Наивный эталон прежней логики: полный проход, корень в цикле.

    Дословно логика этапов 146–148 (до индекса): три звена цепи
    (этап 146 — кэш разбора, этап 148 — корни раз на вопрос, этап
    149 — индекс) обязаны давать один список.
    """
    stems = [one for one in (root(word) for word in topic_words)
             if len(one) >= min_stem]
    found = []
    for card in cards:
        if len(card) == 4:
            name, clean_title, header_roots = card[0], card[1], card[2]
        else:
            name, title = card[0], card[1]
            clean_title = title.split("(")[0].strip()
            stem_source = normalize(
                name.replace("/", " ").replace(".", " ")
                + " " + clean_title)
            header_roots = [root(one) for one in stem_source.split()]
        if any(same_root(stem, one) for stem in stems
               for one in header_roots):
            found.append(name if not clean_title
                         else "{} — {}".format(name, clean_title))
    return found


def _scan_bricks(topic_words, cards, root, same_root, min_stem, shown):
    """Наивный эталон прежней логики подбора кирпичиков (до индекса)."""
    stems = [one for one in (root(word) for word in topic_words)
             if len(one) >= min_stem]
    lines = []
    for card in cards:
        for element, function, row_stems in card[3]:
            if any(same_root(stem, one) for stem in stems
                   for one in row_stems):
                lines.append("{} — {}".format(element, function))
            if len(lines) >= shown:
                break
        if len(lines) >= shown:
            break
    return lines


def _real_cards():
    """Карточки настоящей карты: индексный список и тот же руками.

    Пара (свой список code_cards — живой путь индекса; список,
    собранный руками, — чужой, полный проход): одни данные, два
    пути. Карта обязана быть настоящей (не огрызком).
    """
    from agi.core import codemap
    from agi.core.state import AppState

    state = AppState(ram=True)
    source = codemap.map_text(state)
    fast = codemap.code_cards(source)
    scan = [card for card in codemap.cached_cards(source, wanted=False)
            if ".py" in card[0] or ".bat" in card[0]]
    return source, fast, scan


def check_equivalence() -> None:
    """Эквивалентность: индекс == проход == наивный эталон, дословно."""
    from agi.core import codemap, morph, text

    source, fast, scan = _real_cards()
    ok = len(fast) > 100 and fast == scan  # карта настоящая, данные одни
    topics = [
        ["мнения"], ["факты"], ["памяти"], ["мыслишь", "думает"],
        ["звуки"], ["картинки"], ["числа"], ["игра"], ["файлы"],
        ["структура"], ["модуль", "мышления"], ["кит"], ["а"],
        [], ["чем", "ты", "слышишь", "мнения"],
        ["видишь", "картинки", "и", "читаешь", "файлы"],
        ["учишься", "новому", "и", "запоминаешь", "факты"],
        ["прибор", "для", "определения", "направления", "ветра"],
        # хитрые корни: равенство основ, гласный хвост-окончание,
        # скелет с чередованием, короткие (короче MIN_STEM) и
        # гласные слова (пустой скелет — ветвь скелета молчит).
        ["факт"], ["факты"], ["числа", "число"], ["ищ"],
        "аудио".split(), ["память", "памятник"], ["огонек", "огонька"],
        ["вспоминает", "вспомни"], ["свет", "зрение"],
    ]
    for words in topics:
        fast_m = codemap.match_modules(words, fast)
        scan_m = codemap.match_modules(words, scan)
        naive_m = _scan_modules(words, scan, codemap.root,
                                codemap.same_root, morph.MIN_STEM,
                                text.normalize)
        fast_b = codemap.match_bricks(words, fast)
        scan_b = codemap.match_bricks(words, scan)
        naive_b = _scan_bricks(words, scan, codemap.root,
                               codemap.same_root, morph.MIN_STEM,
                               codemap.SHOWN_BRICKS)
        if not (fast_m == scan_m == naive_m
                and fast_b == scan_b == naive_b):
            ok = False
            break
    expect("индекс корней: эквивалентность дословна", ok,
           "{} тем, {} карточек, {} кирпичиков".format(
               len(topics), len(fast),
               sum(len(card[3]) for card in fast)))


def check_synthetic() -> None:
    """Синтетика: свежая карта и случайные темы; чужой 3-формат.

    Свежие слова («плескавры», «глонасы»…) — темы, которых в живой
    карте нет: универсальность, не заученность (правило свежей
    темы). Двести случайных тем зерном гоняют обе ветви same_root
    (равенство, общее начало, скелет) — индекс обязан совпасть
    с проходом на каждой.
    """
    from agi.core import codemap

    synthetic_map = (
        "# Карта кода (синтетика проверки)\n\n"
        "## agi/core/alpha.py — плескавры (синтетика)\n\n"
        "| Элемент | Вход | Выход | Функция |\n"
        "|---|---|---|---|\n"
        "| `one()` | слово | str | вспоминает плескавров |\n"
        "| `two()` | текст | число | вспоминает огоньки |\n\n"
        "## agi/core/beta.py — глонасы и мыслиты\n\n"
        "| Элемент | Вход | Выход | Функция |\n"
        "|---|---|---|---|\n"
        "| `three()` | фраза | ответ | находит числа и числы |\n"
        "| `four()` | звук | сцена | слушает аудио и эхо |\n\n"
        "## docs/notes.md — не код (фильтр)\n\n"
        "| Элемент | Вход | Выход | Функция |\n"
        "|---|---|---|---|\n"
        "| `five()` | — | — | чужая карточка мимо фильтра |\n"
    )
    fast = codemap.code_cards(synthetic_map)
    scan = [card for card in codemap.cached_cards(synthetic_map,
                                                  wanted=False)
            if ".py" in card[0] or ".bat" in card[0]]
    ok = len(fast) == 2  # docs/notes.md отфильтрован, как прежде
    words = ["плескавры", "глонасы", "мыслиты", "огоньки", "числа",
             "числы", "аудио", "эхо", "вспоминает", "находит",
             "слушает", "кит", "а", ""]
    generator = random.Random(149)
    topics = [[one for one in words if generator.random() < 0.4]
              for _ in range(200)]
    for topic in topics:
        if (codemap.match_modules(topic, fast)
                != codemap.match_modules(topic, scan)
                or codemap.match_bricks(topic, fast)
                != codemap.match_bricks(topic, scan)):
            ok = False
            break
    # Чужой список прежнего 3-формата (sections) — полный проход
    # с корнями на месте: карточки без кэша разбираются как раньше.
    old_cards = codemap.sections(synthetic_map)
    ok = ok and codemap.match_modules(["плескавры"], old_cards) == [
        "agi/core/alpha.py — плескавры"]
    expect("индекс корней: синтетика и случайные темы", ok,
           "{} случайных тем, {} карточки кода".format(len(topics),
                                                       len(fast)))


def check_calls() -> None:
    """Вызовы same_root: индекс зовёт на порядки реже (счётчик)."""
    from agi.core import codemap

    _source, fast, scan = _real_cards()
    topics = [["мнения", "факты", "памяти"],
              ["видишь", "картинки", "и", "читаешь", "файлы"],
              ["учишься", "новому", "и", "запоминаешь", "факты"],
              ["структура", "кода", "и", "носители", "умений"]]

    def calls(cards):
        counted = [0]
        real = codemap.same_root

        def stub(one, two):
            counted[0] += 1
            return real(one, two)

        codemap.same_root = stub
        try:
            for words in topics:
                codemap.match_modules(words, cards)
                codemap.match_bricks(words, cards)
        finally:
            codemap.same_root = real  # кирпичик возвращён, что бы ни было
        return counted[0]

    fast_calls = calls(fast)
    scan_calls = calls(scan)
    # результаты равны (дословно) при несравнимо меньшем числе вызовов
    equal = all(
        codemap.match_modules(words, fast)
        == codemap.match_modules(words, scan)
        and codemap.match_bricks(words, fast)
        == codemap.match_bricks(words, scan)
        for words in topics)
    ok = equal and scan_calls > fast_calls * 10
    expect("индекс корней: сравнений на порядки меньше", ok,
           "индекс {} против прохода {} (в {:.0f} раз меньше)".format(
               fast_calls, scan_calls,
               scan_calls / max(fast_calls, 1)))


def check_speed() -> None:
    """Время — страховка от регресса, не источник победных чисел."""
    from agi.core import codemap

    _source, fast, scan = _real_cards()
    topics = [["мнения", "факты", "памяти"],
              ["видишь", "картинки", "и", "читаешь", "файлы"],
              ["учишься", "новому", "и", "запоминаешь", "факты"]]

    def timed(cards):
        start = time.monotonic()
        for _ in range(10):
            for words in topics:
                codemap.match_modules(words, cards)
                codemap.match_bricks(words, cards)
        return time.monotonic() - start

    timed(fast)  # прогрев: карта и морфология уже в кэше — честно
    fast_time = timed(fast)
    scan_time = timed(scan)
    ok = fast_time <= scan_time * 1.2
    expect("индекс корней: замер честен, не медленнее", ok,
           "индекс {:.1f} мс против прохода {:.1f} мс на {} тем".format(
               fast_time * 1000, scan_time * 1000, len(topics)))


def check_live_program() -> None:
    """Живая программа: вопросы о коде прежним ответом, повтор тот же."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    questions = ("чем ты слышишь мнения", "как ты ищешь факты",
                 "какой у тебя модуль памяти",
                 "что изменится если убрать модуль memory")
    first = [repl_turn(question, state) for question in questions]
    ok = all("носитель в моём коде" in one or "модул" in one
             or "Прогноз" in one for one in first)
    second = [repl_turn(question, state) for question in questions]
    ok = ok and first == second  # индекс не меняет поведение
    done = run_program("чем ты слышишь мнения\n"
                       "как быстро ты самоулучшаешься\n"
                       "выход\n")
    ok = ok and done.returncode == 0
    ok = ok and "носитель в моём коде" in done.stdout
    ok = ok and "петля указала сама" in done.stdout  # указатель жив
    expect("индекс корней: живая программа прежним ответом", ok, "")


def run_all() -> None:
    """Открывает проверки этапа 149 одной функцией (прецедент — этапы)."""
    check_equivalence()
    check_synthetic()
    check_calls()
    check_speed()
    check_live_program()
