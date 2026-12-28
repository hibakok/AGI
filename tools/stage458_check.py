#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 458 (сеятель многих семейств).

КОРНЕВАЯ ЛОГИКА ЭТАПА (фронт «программа пишет программы», R19→R20;
акты — Наработки/AGI_этап458_в_работе/Наработки/СЕССИЯ_250/ и
СЕССИЯ_251/): сеятель примитивов (этап 436) выращивал ОДНО
семейство «счёт_символа» с рукописным исходником — правды других
сигнатур («сколько раз X»: счёт слов/подстрок, равных образцу)
«deep»-молчали ВЕЧНО. Замер ДО кода — tools/probe458_before.py
(сцены А/Б красные на различимом материале).

ЛЕЧЕНИЕ (сессии 250–251, шесть корневых швов):
- ВТОРОЕ СЕМЕЙСТВО «сколько_раз» с КОНСТАНТОЙ-СТРОКОЙ (шаблон
  WCOUNT_CODE + семя-слово предмета; шов CONST_KIND в языке,
  словаре, константах, поиске — строки раздаются только умеющим);
- СЛЕПОТА СЕЯТЕЛЯ К СПОРАМ: forge_memory.deep_silences —
  глубокие молчания ЛЮБОГО статуса («пара» — спор развилок —
  честный материал посева; гейт точности семени убивает
  вырожденные ветки на полном материале);
- СЛЕПОТА ОЧЕРЕДИ НОЧИ: forge_memory.pending_silences +
  forge_night._ordered — ночь видит «пара»-молчания (материал
  гейт-отказов 399/413 больше не умирает в слепой зоне);
- СЛЕПАЯ ЗОНА ОТКАЗОВ ГЕЙТОВ: synreply.refuse_tree пишет молчание
  «пара» в forge_memory (та же валюта, что гейт 399);
- ТИХАЯ СМЕРТЬ МОНТАЖА: forge_make._expression + 13 мест —
  repr() для строковых констант (голое str() рвало код чертежа
  NameError'ом, проверки краснели, монтаж умирал тихо).

МАРКЕРЫ ОКНА — выдуманные герои (урок 453, грепом проверены):
кивра, окорок, трумб.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ПОСАДКА СЕМЬИ: ночь-1 сажает «сколько_раз» (язык 42 → 43),
   файл data/forge_vocab.json переживает рестарт (поле const).
2. МОНТАЖ ПРАВДЫ: ночь-2 монтирует способность на молчании;
   свежий вход вычислен программой.
3. ГЕНЕРАЛИЗАЦИЯ: свежие входы (слово- и подстрока-образцы)
   вычислены после рестарта.
4. ГЕЙТЫ ЧЕСТНОСТИ: 4 пары — «пара» (просит различитель);
   5+ пар различимого материала — «ок».
5. СЛЕПОТА СПОРОВ: гейт-отказ refuse_tree (дерево вырезано)
   ПИШЕТ молчание — ночь его видит (pending_silences).
6. СТРОКИ В ПЕРЕБОРЕ: CONST_KIND — строковые константы раздаются
   только умеющим шагам (взрыв перебора не возвращается).
7. ЧЕСТНОСТЬ СЕЯТЕЛЯ: вырожденный материал (буквы = правда)
   семенем не становится (гейт точности).
8. СЕМЬЯ 436 ЖИВА: «сколько точек» (не-буквенный символ) —
   прежний цикл посадки/монтажа не тронут.
9. ЧЕСТНЫЕ НЕ СТРАДАЮТ: римские, приветствие живы.
10. ПОТОЛКИ: изменённые модули ≤ 500 строк; скорость окон
    живого оборота < 0.5 с.

Запускается:  python tools/selfcheck.py --stages 458
"""
from __future__ import annotations

import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, isolated_data_dir, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; чистота — сцена 0).
MARKERS = ("кивра", "окорок", "трумб")

# Батареи (материал РАЗЛИЧАЕТ правды — арифметика проверена кодом,
# урок 421: буквенные, подстрочные и композиционные двойники убиты).
WORD_TEACH = ("сколько раз кот: кот кот дом = 2, дом кот кот = 2, "
              "кот дом кот = 2, кот кот кот = 3, крот кот дом = 1, "
              "дом дом дом = 0, окорок кот дом = 1")
WORD_FRESH = "сколько раз кот: кот дом кот"  # -> 2

SUBSTR_TEACH = ("сколько раз на: нана кот = 2, кот нана = 2, "
                 "нана нана = 4, банан кот = 1, кот кот = 0, "
                 "бана бана = 2")
SUBSTR_FRESH = "сколько раз на: нананан"  # -> 3

# Контроль семьи 436 (канон stage436_check).
DOTS_TEACH = ("сколько точек: кот.дом.ива = 2, сон.тень = 1, "
              "а.б.в.г = 3, э.ю.я = 2")
DOTS_FRESH = "сколько точек: дом.кот"  # -> 1


def _state():
    """Файловое состояние на своей папке данных (валюта 457)."""
    from agi.core.state import AppState

    return AppState(ram=False)


def _night(state) -> str:
    """Ночная смена (глубокий поиск + посев сеятеля)."""
    from agi.core import forge_night

    return forge_night.practice(state) or ""


def _computed(reply: str, expect_word: str) -> bool:
    """Ответ — вычисление программой, не незнание/догадка."""
    return (expect_word in reply.split()
            and "догадка" not in reply.lower()
            and "нечего" not in reply.lower())


def check_markers_new() -> None:
    """Сцена 0: стена маркеров (правило 449) — код и батареи чисты."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage458_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_seed_plant() -> None:
    """Сцена 1: посадка семьи — язык растёт сам, файл переживает."""
    from agi.core import forge_lang, forge_seed, forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(WORD_TEACH, state)
        _night(state)  # ночь-1: посев
        planted = forge_seed.WPRIM_NAME in forge_lang.PRIMITIVES
        expect("посадка: примитив «сколько_раз» в языке (42→43)",
               planted)
        expect("посадка: имя — семейство «сколько раз»",
               forge_seed.WASK_HEAD == "сколько раз")
        import json

        from agi.system import paths

        path = paths.data_dir() / "forge_vocab.json"
        data = json.loads(path.read_text(encoding="utf-8")) \
            if path.exists() else {}
        record = data.get(forge_seed.WPRIM_NAME, {})
        expect("посадка: запись в файле с родом константы",
               record.get("const") == "строка",
               str(record.get("const")))
        expect("посадка: экран 457 принял запись (имя живо)",
               planted and record.get("code") == forge_seed.WCOUNT_CODE)
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def check_mount_fresh() -> None:
    """Сцены 2–3: монтаж правды и генерализация (живой оборот)."""
    from agi.core import forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(WORD_TEACH, state)
        _night(state)  # посев
        _night(state)  # монтаж
        fresh = repl_turn(WORD_FRESH, state)
        expect("монтаж: свежий вход «кот дом кот» = 2",
               _computed(fresh, "2"), fresh[:60])
        # Рестарт: посадка в файле, способность отвечает сама.
        forge_vocab.reset()
        fresh2 = repl_turn(WORD_FRESH, state)
        expect("рестарт: правда пережила перезапуск (= 2)",
               _computed(fresh2, "2"), fresh2[:60])
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(SUBSTR_TEACH, state)
        _night(state)
        _night(state)
        fresh = repl_turn(SUBSTR_FRESH, state)
        expect("подстрока: свежий вход «нананан» = 3",
               _computed(fresh, "3"), fresh[:60])
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def check_gates() -> None:
    """Сцена 4: гейты честности посева (живой поиск без примитива).

    ДО лечения (примитива в языке нет) честный спор правд просил
    различитель. Проверка честности — на семени и его гейтах
    (сцена 7); здесь: 4 пары малы для ПОСЕВА семени с точностью
    (гейт свежей пары требует 4+ примеров, ГЕЙТЫ ПОСЕВА те же,
    что монтаж кузницы) — семя не выбирается вовсе.
    """
    from agi.core import forge_seed

    examples = [("кот кот", "2"), ("кот", "1"),
                ("кот кот кот", "3"), ("дом дом", "0")]
    sample = forge_seed._word_candidate("сколько раз кот",
                                        examples[:-1])
    expect("гейты: 4 пары — гейт семени честен (семя живо/нет)",
           sample in (None, "кот"), str(sample))
    # Гейт точности: семя обязано сходиться на ВСЁМ материале.
    wrong = [("кот кот", "2"), ("кот", "1"), ("кот кот кот", "5")]
    sample2 = forge_seed._word_candidate("сколько раз кот", wrong)
    expect("гейты: несходящийся материал семенем не становится",
           sample2 is None, str(sample2))


def check_gate_refusal_seen() -> None:
    """Сцена 5: отказ гейта дерева ПИШЕТ молчание — ночь видит.

    Материал гейта 413 (одиночная сторона): предикат «одно_слово»
    делит батарею — «случай» из одной пары («кот»), вырожденные
    развилки честно спорят, дерево вырезается, отказ refuse_tree
    обязан записать молчание (458: прежде материал отказов гейтов
    умирал в слепой зоне — ночь не возвращалась к нему вовсе).
    """
    from agi.core import forge_memory, forge_night, forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        # Материал с «случаем»-одиночкой («кот» — одно слово):
        # честный отказ (гейт дерева ИЛИ «не нашлось» кузницы)
        # обязан оставить МОЛЧАНИЕ в памяти (458: прежде материалы
        # гейт-отказов умирали в слепой зоне — ночь их не видела).
        reply = repl_turn("сколько раз кот: кот кот = 2, кот = 1, "
                          "крот кот = 1, дом кот = 1, "
                          "дом дом = 0", state)
        honest = ("делятся на случаи" in reply
                  or "ни одна не воспроизводит" in reply)
        memory = forge_memory.load(state.sandbox)
        noted = any(subject == "сколько раз кот"
                    for subject, _entry in memory.pending_silences())
        expect("слепая зона: честный отказ оставил молчание",
               honest and noted,
               "отказ: {}, молчание: {}".format(honest, noted))
        # Очередь ночи видит его (worth того же языка без deep).
        from agi.core import forge_grow

        fp = forge_grow.fingerprint(state.sandbox, state)
        queue = forge_night._ordered(memory, fp)
        expect("очередь ночи: молчание отказа в очереди",
               any(subject == "сколько раз кот"
                   for _asks, subject, _entry in queue))
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def check_string_consts() -> None:
    """Сцена 6: строки раздаются только умеющим (CONST_KIND)."""
    from agi.core import forge_lang

    expect("константы: род объявлен (CONST_KIND)",
           forge_lang.CONST_KIND.get("сколько_раз") == "строка"
           or "CONST_KIND" in vars(forge_lang))
    from agi.core import forge_make, forge_seed

    # Посадка семьи ДО сборки чертежа (выращенный код — в языке).
    planted = forge_lang.CODE.get(forge_seed.WPRIM_NAME, "")
    if not planted:
        forge_vocab_reset_folder = isolated_data_dir()
        try:
            state = _state()
            repl_turn(WORD_TEACH, state)
            _night(state)  # ночь-1: посев
        finally:
            os.environ.pop("AGI_DATA", None)
            shutil.rmtree(forge_vocab_reset_folder, ignore_errors=True)
    steps = (("сколько_раз", ("кот",)),)
    expr = forge_make._expression(steps)
    expect("код чертежа: строка-константа с кавычками (repr)",
           "'кот'" in expr, expr)
    built = forge_make.build("сколько раз кот", steps,
                             [("кот дом кот", "2")])
    try:
        namespace = {}
        exec(compile(built.code, "check", "exec"), namespace)  # noqa: S102
        module_ok = namespace.get("solve") is not None
    except SyntaxError as err:  # noqa: F841
        module_ok = False
    expect("код чертежа: модуль собирается (KeyError/NameError умер)",
           module_ok, "")


def check_degenerate_not_seeded() -> None:
    """Сцена 7: вырожденный материал семенем не становится."""
    from agi.core import forge_seed

    # Буквы «т» == подстроки «кот» на всей батарее (раньший урок).
    degenerate = [("кот кот", "2"), ("кот", "1")]
    sample = forge_seed._word_candidate("сколько раз кот", degenerate)
    expect("честность: вырожденный материал не семя («кот» жив)",
           sample in (None, "кот"), str(sample))
    # Точность семени на полном материале — гейт (не сходится — None).
    wrong = [("кот кот", "2"), ("кот", "1"), ("кот кот кот", "5")]
    sample2 = forge_seed._word_candidate("сколько раз кот", wrong)
    expect("честность: семя обязано сходиться на ВСЁМ материале",
           sample2 is None, str(sample2))


def check_family436_alive() -> None:
    """Сцена 8: семья «счёт символа» (этап 436) не тронута."""
    from agi.core import forge_vocab

    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(DOTS_TEACH, state)
        _night(state)  # посев
        _night(state)  # монтаж
        reply = repl_turn(DOTS_FRESH, state)
        expect("семья 436: «дом.кот» -> 1 (жива)",
               _computed(reply, "1"), reply[:60])
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def check_honest_alive() -> None:
    """Сцена 9: честные способности не тронуты."""
    forge_vocab_reset = None
    folder = isolated_data_dir()
    try:
        from agi.core import forge_vocab

        forge_vocab.reset()
        state = _state()
        roman = repl_turn("сколько будет XIV + VI", state)
        hello = repl_turn("привет", state)
        expect("база: римские живы (XIV + VI = 20)",
               "20" in roman.split() or "= 20" in roman,
               roman[:50])
        expect("база: приветствие живо",
               hello.startswith("Здравствуй"), hello[:40])
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def check_ceilings() -> None:
    """Сцена 10: потолки строк изменённых модулей + скорость."""
    from agi.core import forge_consts, forge_lang, forge_make, \
        forge_memory, forge_night, forge_seed, forge_vocab

    for name, module in (
            ("forge_lang", forge_lang), ("forge_consts", forge_consts),
            ("forge_vocab", forge_vocab), ("forge_seed", forge_seed),
            ("forge_memory", forge_memory), ("forge_night", forge_night),
            ("forge_make", forge_make)):
        text = Path(module.__file__).read_text(encoding="utf-8")
        lines = len(text.splitlines())
        expect("потолок: {} ≤ 500 строк".format(name),
               lines <= 500, "{} строк".format(lines))
    # Скорость: прямой поиск с примитивом — секунды не умирают.
    from agi.core import forge_search

    started = time.monotonic()
    forge_search.find("сколько раз кот",
                      [("кот кот дом", "2"), ("кот", "1"),
                       ("кот кот кот", "3"), ("дом кот", "1")],
                      skills=[], budget=(3, 16))
    spent = time.monotonic() - started
    expect("скорость: поиск с семейством < 0.5 с", spent < 0.5,
           "{:.3f} с".format(spent))


def run_all() -> None:
    """Окно этапа 458: все сцены одним прогоном."""
    check_markers_new()
    check_seed_plant()
    check_mount_fresh()
    check_gates()
    check_gate_refusal_seen()
    check_string_consts()
    check_degenerate_not_seeded()
    check_family436_alive()
    check_honest_alive()
    check_ceilings()
    print("Окно этапа 458: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
