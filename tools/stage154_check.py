# -*- coding: utf-8 -*-
"""Проверки этапа 154 («что ты видел про X» по смыслу).

Перевод ветви «увиденного» на поле (продолжение столпа «Единое
семантическое пространство» после кросс-модального поиска этапа 153):
до этапа «что ты видел про животное» без точного класса «животное»
честно отвечало «не видел» — даже когда опыт уже связал классы «кот»
и «собака» со словом «животное». Теперь классы-ассоциаты показываются
с честной пометкой «вывод, не факт»: молчать при живом смысле
нечестно, и способность ветви растёт с опытом.

Правки этапа: agi/core/crossmodal.py — seen_by_meaning (классы-
ассоциаты слова по полю, потолки MEANING_CLASSES/MEANING_SCAN,
пометка «вывод, не факт», причина «изображения по смыслу» — зона
живёт до точного класса); agi/core/visionmind.py — class_word_match
стал публичным (одно правило узнавания класса на всё зрение и смысл),
_seen_reply зовёт смысл только когда точного совпадения нет (ленивый
импорт — прецедент cinemind); agi/core/answerkind.py — вид ответа
«изображения по смыслу» и no_answer (зона живёт); identity — 0.147.0.

Что проверяется:

1. КИРПИЧИК: без классов и без ассоциатов — None (ветвь отвечает
   прежним честным «не видел»); классы-ассоциаты узнаются тем же
   class_word_match, потолок показа назван числом, порядок
   детерминирован;
2. ЖИВОЙ ОБОРОТ: «что ты видел про животное» — классы-ассоциаты
   (кот, собака) с числом встреч и пометкой «вывод, не факт»;
   точный класс («про кот») отвечает прежним точным ответом;
3. ЧЕСТНОСТЬ: без связей в опыте — прежний ответ до буквы; зона
   живёт после смыслового ответа и закрывается научением точного
   класса («тюлень1 это животное» — ответ становится точным);
4. ЖИВАЯ ПРОГРАММА: двойной клик — смысловой ответ в живом диалоге,
   версия 0.147.0.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program


def _folder() -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage154_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _solid(size: int, red: int, green: int, blue: int) -> list:
    """Однотонная картинка size×size — класс без шума."""
    return [(red, green, blue)] * (size * size)


def _experience(root: Path) -> None:
    """Папка опыта: два кота, собака и тюлень (для научения класса)."""
    from agi.perception import ppm

    for name, color in (("кот1.ppm", (200, 30, 30)),
                        ("кот2.ppm", (190, 40, 40)),
                        ("собака1.ppm", (30, 30, 200)),
                        ("тюлень1.ppm", (30, 200, 120))):
        (root / "опыт" / name).write_bytes(
            ppm.build(16, 16, _solid(16, *color)))


def _named(state) -> None:
    """Классы названы, смыслы связаны: кот и собака — животные."""
    for line in ("кот1 это кот", "кот2 это кот", "собака1 это собака",
                 "кот это животное", "собака это животное"):
        repl_turn(line, state)


def check_brick() -> None:
    """Кирпичик: без классов и ассоциатов — None; порядок честен."""
    from agi.core import crossmodal, visionmind
    from agi.core.state import AppState
    from agi.core import filefeed

    root = _folder()
    try:
        _experience(root)
        state = AppState(ram=True)
        filefeed.read_new(state)
        # Классов нет — смыслу нечего называть: None.
        ok = crossmodal.seen_by_meaning(state, "животное", {}) is None
        _named(state)
        known = visionmind.classes(state)
        # Ассоциатов-классов нет (слово чужое) — None.
        ok = ok and crossmodal.seen_by_meaning(
            state, "зуквуф", known) is None
        # Классы-ассоциаты: кот и собака со своими весами, детерминизм.
        first = crossmodal.seen_by_meaning(state, "животное", known)
        second = crossmodal.seen_by_meaning(state, "животное", known)
        ok = ok and first is not None and first == second
        if first is not None:
            reply, reason, confidence = first
            ok = ok and "кот — 2 картинки" in reply
            ok = ok and "собака — 1 картинку" in reply
            ok = ok and "«кот» (1 встреча рядом)" in reply
            ok = ok and "вывод, не факт" in reply
            ok = ok and reason.startswith("изображения по смыслу")
            ok = ok and confidence == "не уверен"
        # Потолок показа назван числом: не больше MEANING_CLASSES.
        ok = ok and crossmodal.MEANING_CLASSES == 3
        expect("смысл увиденного: кирпичик классов-ассоциатов", ok,
               "без классов и без ассоциатов — None; найдено честно")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_live_meaning() -> None:
    """Живой оборот: смысл отвечает, точный класс — прежним ответом."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _experience(root)
        state = AppState(ram=True)
        filefeed.read_new(state)
        _named(state)
        # Смысл: классов-ассоциатов нет у точного слова — берутся
        # ассоциаты поля: «животное» видит котов и собак по смыслу.
        answer = repl_turn("что ты видел про животное", state)
        ok = "по смыслу близко видел" in answer
        ok = ok and "кот — 2 картинки" in answer
        ok = ok and "собака — 1 картинку" in answer
        ok = ok and "вывод, не факт" in answer
        ok = ok and state.last_reason.startswith("изображения по смыслу")
        ok = ok and state.last_confidence == "не уверен"
        # Точный класс главнее смысла: прежний точный ответ до буквы.
        exact = repl_turn("что ты видел про кот", state)
        ok = ok and exact.startswith("Про «кот» я видел 2 картинки")
        ok = ok and state.last_reason.startswith("из изображений")
        expect("смысл увиденного: живой оборот диалога", ok,
               "ассоциаты показаны, точный класс — прежним ответом")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_honesty() -> None:
    """Честность: без связей прежний ответ; зона живёт и закрывается."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        _experience(root)
        state = AppState(ram=True)
        filefeed.read_new(state)
        # Без связей в опыте — прежний честный ответ до буквы.
        root2 = _folder()
        _experience(root2)
        state2 = AppState(ram=True)
        filefeed.read_new(state2)
        for line in ("кот1 это кот", "кот2 это кот",
                     "собака1 это собака"):
            repl_turn(line, state2)
        unknown = repl_turn("что ты видел про животное", state2)
        ok = unknown.startswith(
            "Картинок с классом «животное» я не видел. Знаю классы:")
        ok = ok and state2.last_reason.startswith("изображения:")
        # Зона живёт после смыслового ответа (no_answer).
        _named(state)
        repl_turn("что ты видел про животное", state)
        ok = ok and any("что ты видел про животное" in phrase
                        for phrase, _count in state.gaps.items())
        # Научение точного класса закрывает зону: ответ становится
        # точным — смысл больше не нужен.
        repl_turn("тюлень1 это животное", state)
        exact = repl_turn("что ты видел про животное", state)
        ok = ok and exact.startswith("Про «животное» я видел 1 картинку")
        ok = ok and state.last_reason.startswith("из изображений")
        ok = ok and not any("что ты видел про животное" in phrase
                            for phrase, _count in state.gaps.items())
        expect("смысл увиденного: честность и зона", ok,
               "без связей прежний ответ; зона живёт и закрывается")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: смысл увиденного отвечает двойным кликом."""
    from agi.core import identity

    data = isolated_data_dir()
    try:
        from agi.perception import ppm

        experience = Path(data) / "опыт"
        experience.mkdir()
        for name, color in (("кот1.ppm", (200, 30, 30)),
                            ("собака1.ppm", (30, 30, 200))):
            (experience / name).write_bytes(
                ppm.build(16, 16, _solid(16, *color)))
        run = run_program(
            "кот1 это кот\n"
            "собака1 это собака\n"
            "кот это животное\n"
            "собака это животное\n"
            "что ты видел про животное\n"
            "выход\n")
        out = run.stdout
        ok = "по смыслу близко видел" in out
        ok = ok and "кот — 1 картинку" in out
        ok = ok and "собака — 1 картинку" in out
        ok = ok and identity.VERSION in out
        expect("смысл увиденного: живая программа двойным кликом", ok,
               "классы-ассоциаты в живом диалоге, версия {}".format(
                   identity.VERSION))
    finally:
        import shutil

        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 154 одним вызовом (для selfcheck)."""
    check_brick()
    check_live_meaning()
    check_honesty()
    check_live_program()
