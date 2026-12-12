#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 224, часть 2: хранение, корм вопросом, пороги.

Гигиена потолка этапа 242 (долг планов: файл этапа 224 вырос до 534
строк — потолок методики 500): часть 1 (признаки, мост и проекция
учатся, изоляция, разведённость корпуса) — tools/stage224_check.py;
эта часть — вторая половина того же этапа 224 (ревизия 28):

- ХРАНЕНИЕ: мост и проекция переживают перезапуск файлом
  embed.json (поля "echo"/"sspace"), старый файл без полей
  читается пустым мостом и свежей проекцией (эволюция формата);
- КОРМ ЖИВОЙ: вопрос о названном звуке («что происходит в звуке
  гром1») — тоже прослушивание (пары накапливаются);
- ЧЕСТНОСТЬ ПОРОГОВ: меньше ECHO_MEET/SPACE_MEET — тишина;
  пустые признаки — тишина; внутренние токены не кандидаты;
  класс без словаря смысла кормит только мост.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, flat
from stage224_check import FRESH, _features, _state_with_folder


def check_storage() -> None:
    """Мост и проекция переживают перезапуск; старый файл — пустым."""
    root, state = _state_with_folder()
    try:
        state.embed.flush()
        data = json.loads((root / "embed.json").read_text(
            encoding="utf-8"))
        expect("224: поля echo/sspace в файле модели",
               isinstance(data.get("echo"), dict)
               and "гром" in data["echo"]
               and isinstance(data.get("sspace"), dict)
               and "matrix" in data["sspace"],
               str(data.get("echo"))[:60])
        from agi.core.state import AppState
        second = AppState()
        # Мост (как мост зрения) не хранит счётчик пар — хранение
        # проверяется встречами слов и живым узнаванием.
        expect("224: мост пережил перезапуск (встречи восстановлены)",
               second.embed.echo.meets("гром") >= state.embed.echo.meets("гром")
               and "гром" in second.embed.echo.words(),
               "гром: {} -> {}".format(state.embed.echo.meets("гром"),
                                       second.embed.echo.meets("гром")))
        expect("224: проекция пережила перезапуск",
               second.embed.sspace.listens()
               == state.embed.sspace.listens(),
               "{} -> {}".format(state.embed.sspace.listens(),
                                 second.embed.sspace.listens()))
        found = second.embed.echo.best(_features(FRESH[0][1]))
        expect("224: узнавание моста живо после перезапуска",
               found == "гром", str(found))
        from agi.core import embedsound
        found2 = embedsound.guess_word(second.embed,
                                       _features(FRESH[0][1]))
        expect("224: узнавание проекцией живо после перезапуска",
               found2 == "гром", str(found2))
        # Старый файл без полей — пустой мост и свежая проекция.
        data.pop("echo")
        data.pop("sspace")
        (root / "embed.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        third = AppState()
        expect("224: старый файл — пустой мост (эволюция, не слом)",
               third.embed.echo.pairs() == 0,
               str(third.embed.echo.pairs()))
        expect("224: старый файл — свежая проекция",
               third.embed.sspace.listens() == 0,
               str(third.embed.sspace.listens()))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_question_feeds() -> None:
    """Вопрос о названном звуке — тоже прослушивание (корм живой)."""
    root, state = _state_with_folder()
    try:
        from agi.core import mind
        before_echo = state.embed.echo.pairs()
        before_sspace = state.embed.sspace.listens()
        reply = mind.think("что происходит в звуке гром1", state)
        expect("224: вопрос о звуке — тоже прослушивание (мост)",
               state.embed.echo.pairs() > before_echo,
               "{} -> {}".format(before_echo, state.embed.echo.pairs()))
        expect("224: вопрос о звуке — тоже прослушивание (проекция)",
               state.embed.sspace.listens() > before_sspace,
               "{} -> {}".format(before_sspace,
                                 state.embed.sspace.listens()))
        expect("224: ответ о звуке прежний (корм не меняет ответ)",
               "гром1" in flat(reply), flat(reply))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def check_thresholds() -> None:
    """Честность порогов: одна пара — случай, пустые признаки — тишина."""
    from agi.core.embed import Embed
    from agi.perception import soundfeatures

    model = Embed()  # ОЗУ-модель без файла
    model.echo.watch("гром", _features(FRESH[0][1]))
    expect("224: одна пара моста — не ответ (ECHO_MEET)",
           model.echo.view(_features(FRESH[0][1])) == [],
           "после одной пары не молчит")
    model.sspace.watch(model, "гром", _features(FRESH[0][1]))
    from agi.core import embedsound
    expect("224: одно прослушивание — не ответ (SPACE_MEET)",
           embedsound.view(model, _features(FRESH[0][1])) == [],
           "после одного прослушивания не молчит")
    expect("224: пустые признаки — тишина (мост)",
           model.echo.view([0.0] * soundfeatures.SIZE) == [],
           "пустой поток слышен")
    # Класс без словаря смысла кормит только мост: проекция честно
    # молчит на слове, которого нет в речи.
    root, state = _state_with_folder()
    try:
        from agi.core import embedecho
        # «тихий вечер» — не было в речи; мост выучит (свой словарь),
        # проекция нечем встретить (нет выходного вектора смысла).
        feats = _features(FRESH[1][1])
        embedecho.listen_sound(state, "тихий вечер")
        # прямой вызов watch со словом вне словаря смысла:
        state.embed.sspace.watch(state.embed, "несказанное", feats)
        view = state.embed.sspace.view(state.embed, feats)
        marks = [word for word, _score in view
                 if word == "несказанное"]
        expect("224: слово без словаря смысла — не кандидат проекции",
               not marks, str(view))
        internal = [word for word, _score in
                    state.embed.sspace.view(state.embed, feats)
                    if ":" in word]
        expect("224: внутренние токены не кандидаты", not internal,
               str(internal))
    finally:
        shutil.rmtree(root, ignore_errors=True)



def check_corpus_ready() -> None:
    """Условие разведённости живо: косинусы класс-слов < 0.5.

    Закон этапа 195 в модальности слуха: кластеризованный корпус
    («гром» и «шёпот» через общее «тихо») даёт косинусы 0.5+,
    и проекция честно не сходится (живая проба этой проверки:
    0.53 на первом корпусе). Разведённый — сходится.
    """
    root, state = _state_with_folder()
    try:
        targets = ["гром", "шёпот", "нарастание", "спад"]
        vectors = {}
        for word in targets:
            found = state.embed.resolve(word)
            if found is not None and found in state.embed._vocab:
                vectors[word] = state.embed._vec_out[
                    state.embed._vocab[found]]
        expect("224: класс-слова живут в словаре смысла",
               len(vectors) == 4, str(sorted(vectors)))
        worst = 0.0
        keys = sorted(vectors)
        for i, one in enumerate(keys):
            for two in keys[i + 1:]:
                first = vectors[one]
                second = vectors[two]
                num = sum(a * b for a, b in zip(first, second))
                da = sum(a * a for a in first) ** 0.5
                db = sum(b * b for b in second) ** 0.5
                worst = max(worst, num / (da * db) if da and db else 0.0)
        expect("224: корпус разведён (худший косинус < 0.5; первый"
               " корпус пробы дал 0.53)", worst < 0.5,
               "{:.2f}".format(worst))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Проверки этапа 224, часть 2 (запускается из selfcheck)."""
    check_storage()
    check_question_feeds()
    check_thresholds()
    check_corpus_ready()


if __name__ == "__main__":
    run_all()
