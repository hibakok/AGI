#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор случайных диалогов: стресс-тест живого оборота (этап 132, R19).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Иммунная система будущей самомодификации (ступень R19 «Самомодификация
структуры» — первый шаг по «Глобальным планам», уровень 5: страховка
прежде всего): прежде чем система получит право править свой код,
мастерская обязана уметь гонять тысячи случайных реплик через
НАСТОЯЩИЙ цикл диалога (repl.turn — тот же кирпичик, что крутит живой
диалог) — случайный мусор не должен ронять программу, вешать её
или оставлять без ответа. Генератор детерминирован (зерно random.Random):
одинаковое зерно — одинаковый диалог, любое падение воспроизводится
командой с тем же зерном.

Семьи фраз (каждая давит свою ветвь мышления):

- «салат» — случайные слова со случайными связками (пробел, «это»,
  «=», «—», знаки) — общий путь понимания, часть реплик случайно
  становится знанием «из разговора» (память растёт — состояние живёт);
- «команда» — имена настоящих команд со случайными и битыми
  аргументами — реестр и разбор аргументов;
- «крайность» — длинное слово, длинная строка, голые связки, цифры,
  римские числа, один символ, разный регистр — границы разбора;
- «вопрос» — вопросные слова + случайные темы — поиск фактов, зон,
  аналогий (спрашивается и то, чего не учили, — честный запасной
  ответ и слепые зоны);
- «повтор» — прошлая реплика ещё раз — горячая зона и повторные
  подсказки (рост состояния от самой беседы).

Запуск из корня репозитория:
  python tools/fuzz.py            — быстрый прогон (FUZZ_QUICK реплик,
                                     секунды; его же зовёт selfcheck)
  python tools/fuzz.py --full    — полный стресс (FUZZ_FULL реплик,
                                     только CI — дольше пары секунд)
  python tools/fuzz.py --seed 7  — другое зерно (воспроизведение
                                     падения: зерно печатается в отчёте)
Выходной код 0 — всё живо, 1 — есть падение.
"""
from __future__ import annotations

import argparse
import random
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from checklib import ROOT, repl_turn  # noqa: F401 — ROOT для импорта пакета

# Быстрый прогон (selfcheck): секунды. Полный (CI): тысяча реплик —
# потолок честный: закрытие зон сканирует «все зоны × все факты»
# при каждом новом знании (рост квадратичный, найден этим же фаззером
# на этапе 132 — первый кандидат на самоправку ступени R19), поэтому
# полный стресс держится в минутах CI, а не десятках минут.
FUZZ_QUICK = 150
FUZZ_FULL = 1000

# Зерно по умолчанию — номер этапа: прогон воспроизводим без опций.
DEFAULT_SEED = 132

# Щедрый потолок одной реплики (секунды): обычно ответ рождается
# за миллисекунды; потолок ловит зацикливание, не тормознув честно
# медленный CI (запас в сотни раз).
PHRASE_LIMIT = 5.0

# Словарь салата: обычные слова, никак не связанные с проверками —
# включая глаголы просьб («посчитай», «переведи») и имена чисел:
# случайные комбинации иногда рождают настоящие просьбы способностей
# (песочница R18 в ОЗУ-режиме) — стресс покрывает и их.
VOCAB = (
    "море", "гром", "свитер", "чайник", "мороз", "фонарь", "дюна",
    "хвоя", "пробка", "ключ", "заря", "риф", "стапель", "киль",
    "прут", "мох", "янтарь", "гать", "сумрак", "валежник",
    "лимонник", "жимолость", "актинидия", "берилл", "эвклаз",
    "провода", "плитка", "штурвал", "фалинь", "гравицапа",
    "посчитай", "переведи", "зашифруй", "напиши", "считай",
    "мир", "привет", "буква", "гласный", "слово", "число",
)

# Имена команд для семьи «команда» (не полный реестр — честная выборка
# форматов: с аргументами, без, с мусором).
COMMANDS = (
    "помощь", "статус", "дневник", "цели", "цель добавь", "цель готово 1",
    "правила", "синонимы", "уроки", "чему научиться", "что ты умеешь",
    "почему", "поиграй", "как ты играешь", "поиграем вместе",
    "что ты видел", "что ты слышал",
)

# Связки салата: «это» и «=» иногда рождают знание «из разговора»
# (R5), тире и знаки — просто шум для честности разбора.
GLUES = (" ", " это ", " = ", " — ", ", ", "? ", "! ", " и ", "..")

# Вопросные слова семьи «вопрос».
QUESTIONS = ("что", "кто", "где", "почему", "какой", "сколько будет",
             "назови", "расскажи про", "опиши")


def _salad(rng: random.Random, last: List[str]) -> str:
    """Случайные слова со случайными связками — общий путь понимания."""
    words = [rng.choice(VOCAB) for _ in range(rng.randint(1, 7))]
    glue = lambda: rng.choice(GLUES)  # noqa: E731 — кирпичик читаемости
    parts = [words[0]]
    for word in words[1:]:
        parts.append(glue())
        parts.append(word)
    return "".join(parts)


def _command(rng: random.Random, last: List[str]) -> str:
    """Имя команды со случайными аргументами (или без) — реестр команд."""
    name = rng.choice(COMMANDS)
    tail = rng.randint(0, 3)
    if not tail:
        return name
    args = [rng.choice(VOCAB) for _ in range(tail)]
    if rng.random() < 0.3:
        args.append(rng.choice(("=", "это", "—")))
    return name + " " + " ".join(args)


def _edge(rng: random.Random, last: List[str]) -> str:
    """Крайности разбора: длинное, голое, цифровое, однобуквенное."""
    kind = rng.randint(0, 8)
    if kind == 0:
        return rng.choice(VOCAB) * rng.randint(50, 120)  # длинное слово
    if kind == 1:
        return " ".join(rng.choice(VOCAB) for _ in range(40))  # длинная строка
    if kind == 2:
        return rng.choice(("=", "это", "—", "?", "=", "это = это"))
    if kind == 3:
        return str(rng.randint(-10 ** 12, 10 ** 12))  # огромное число
    if kind == 4:
        return rng.choice(("XIV", "MMMDCCCLXXXVIII", "0x1f", "1101", "ff", "17"))
    if kind == 5:
        return rng.choice("абвxyz0")  # один символ
    if kind == 6:
        return rng.choice(VOCAB).upper()  # КАПСОМ
    if kind == 7:
        return rng.choice(VOCAB)[::-1]  # наоборот
    return "сколько будет {} + {}".format(rng.randint(1, 10 ** 9),
                                          rng.randint(1, 10 ** 9))


def _question(rng: random.Random, last: List[str]) -> str:
    """Вопросное слово + случайная тема — поиск фактов, зон, аналогий."""
    return "{} {}".format(rng.choice(QUESTIONS), rng.choice(VOCAB))


def _repeat(rng: random.Random, last: List[str]) -> str:
    """Прошлая реплика ещё раз — повторные вопросы и горячая зона."""
    if not last:
        return rng.choice(VOCAB)
    return last[rng.randint(0, len(last) - 1)]


# Семья → её кирпичик-генератор (одна семья — одна ветвь стресса).
FAMILIES = (
    ("салат", _salad),
    ("команда", _command),
    ("крайность", _edge),
    ("вопрос", _question),
    ("повтор", _repeat),
)


def phrases(rng: random.Random, count: int) -> Iterator[Tuple[str, str]]:
    """Рождает count реплик: (семья, фраза) — детерминированно по зерну."""
    last: List[str] = []
    for _ in range(count):
        family, make = FAMILIES[rng.randrange(len(FAMILIES))]
        phrase = make(rng, last)
        phrase = phrase.strip()
        if not phrase:
            phrase = rng.choice(VOCAB)  # пустых реплик живой цикл не зовёт
        last.append(phrase)
        if len(last) > 16:
            last.pop(0)  # окно повторов, а не вся история
        yield family, phrase


class FuzzResult:
    """Итог прогона: что гоняли, сколько заняло, что упало.

    failures — список (семья, фраза, пояснение): пустой — всё живо.
    slowest / slowest_phrase — самая дорогая реплика (для честного
    отчёта, не для проверки: потолок проверяет PHRASE_LIMIT).
    """

    def __init__(self) -> None:
        self.phrases = 0
        self.seconds = 0.0
        self.slowest = 0.0
        self.slowest_phrase = ""
        self.failures: List[Tuple[str, str, str]] = []
        # Ответы по порядку реплик — для сверки детерминизма
        # (stage132_check: одно зерно — одинаковые ответы).
        self.replies: List[str] = []

    @property
    def ok(self) -> bool:
        """Прошёл ли прогон без падений."""
        return not self.failures


def run(count: int = FUZZ_QUICK, seed: int = DEFAULT_SEED) -> FuzzResult:
    """Гоняет count случайных реплик через живой оборот диалога.

    Один AppState(ram=True) на весь прогон: состояние растёт от самой
    беседы (знание «из разговора», слепые зоны, счётчики, мнения) —
    стресс именно диалога, а не набора одиночных фраз. AGI_DATA
    изолируется во временную папку: фоновый опрос папки опыта не
    трогает данные пользователя (прецедент — selfcheck).
    """
    from checklib import isolated_data_dir
    from agi.core.state import AppState

    result = FuzzResult()
    folder = isolated_data_dir()
    saved = None
    try:
        import os

        saved = os.environ.get("AGI_DATA")
        state = AppState(ram=True)
        rng = random.Random(seed)
        start = time.monotonic()
        for family, phrase in phrases(rng, count):
            moment = time.monotonic()
            try:
                reply = repl_turn(phrase, state)
            except Exception:  # noqa: BLE001 — фаззинг ловит всё
                detail = traceback.format_exc(limit=6).strip()
                result.failures.append((family, phrase, detail))
                break
            spent = time.monotonic() - moment
            if spent > PHRASE_LIMIT:
                result.failures.append((
                    family, phrase,
                    "реплика висела {:.1f} с (потолок {})".format(
                        spent, PHRASE_LIMIT)))
                break
            if not isinstance(reply, str) or not reply.strip():
                result.failures.append((
                    family, phrase,
                    "ответ не строка с текстом: {!r}".format(reply)))
                break
            result.phrases += 1
            result.replies.append(reply)
            if spent > result.slowest:
                result.slowest = spent
                result.slowest_phrase = phrase
        result.seconds = time.monotonic() - start
    finally:
        import os

        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)
    return result


def report(result: FuzzResult, seed: int, count: int) -> None:
    """Печатает честный итог прогона (для CI и standalone-запуска)."""
    print("Фаззинг: {} реплик, зерно {}, время {:.2f} с".format(
        count, seed, result.seconds))
    if result.phrases:
        print("Самая долгая реплика: {:.0f} мс — «{}»".format(
            result.slowest * 1000, result.slowest_phrase[:60]))
    if result.ok:
        print("Итог: {} реплик без падений.".format(result.phrases))
        return
    family, phrase, detail = result.failures[0]
    print("ПАДЕНИЕ на реплике {} (семья «{}»): {!r}".format(
        result.phrases + 1, family, phrase[:120]))
    print(detail)


def main(argv: Optional[List[str]] = None) -> int:
    """Точка входа: быстрый прогон по умолчанию, полный — с --full."""
    parser = argparse.ArgumentParser(
        description="Стресс-тест живого диалога случайными репликами")
    parser.add_argument("--full", action="store_true",
                        help="полный стресс ({} реплик, только CI)".format(FUZZ_FULL))
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED,
                        help="зерно генератора (по умолчанию {})".format(DEFAULT_SEED))
    args = parser.parse_args(argv)
    count = FUZZ_FULL if args.full else FUZZ_QUICK
    result = run(count=count, seed=args.seed)
    report(result, args.seed, count)
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
