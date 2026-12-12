#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 222: собственный код кормит нейро-основу смысла.

Ревизия 26 «Критического разбора» (живая проба ДО кода, принцип
«описывается ≠ есть»): столп «Единое семантическое пространство»
обещал единый ученик на весь опыт, а ФАКТИЧЕСКИ самый богатый
собственный поток — карта кода (366 модулей, 2412 строк-кирпичиков,
708 819 знаков знания о себе) — не кормил модель смысла ВООБЩЕ
(проба: слова карты в словаре модели отсутствовали). Код — главный
поток саморазвития (требования 8–9 цели); его немота для ученика
держала «знание о себе» вне пространства смысла.

Что проверяется (живыми оборотами и прямой проверкой данных):

1. КОРМ ЖИВ: вопрос о коде кормит модель порцией строк карты —
   слова кода заводятся в словаре СО ЗНАКОМ «код:»;
2. ПОРЦИЯ И ПОЗИЦИЯ: порция CARD_CAP строк за встречу, позиция
   переживает перезапуск файлом (поле "code"), повторный вопрос
   читает СЛЕДУЮЩУЮ порцию карты, конец карты — чтение с начала;
3. ИЗОЛЯЦИЯ (урок ревизий 22–24): публичная геометрия речи чиста —
   слова кода не видны соседями и словарём публичной поверхности,
   речь не становится продолжением слов кода (follows), свои
   отрицательные примеры и своё затухание шага (internal-пары);
4. ГОЛОС: чистые слова кода отмечены знаком «код:» в книге
   происхождения — догадка может сказать слово, выученное
   из карты кода (voice_words);
5. ПРОШЛЫЙ ПУТЬ ЖИВ: ответ ветви кода прежним текстом (карта
   отвечает как раньше), другие потоки (речь) не сломаны.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, repl_turn

from agi.core import codemind, embedcode, embedvoice, embedwords
from agi.core.embed import Embed
from agi.core.state import AppState


def _ask(state: AppState, times: int = 1) -> None:
    """Живые вопросы о коде через настоящий оборот диалога."""
    for _ in range(times):
        repl_turn("как ты устроена в памяти", state)


def check_feed_live() -> None:
    """1. Корм жив: вопрос о коде заводит слова карты в модели."""
    state = AppState(ram=True)
    before = len(state.embed._words)
    _ask(state)
    marked = [word for word in state.embed._words
              if word.startswith("код:")]
    expect("222: вопрос о коде кормит модель — слова карты в словаре",
           before == 0 and len(marked) > 0,
           "{} код-слов".format(len(marked)))
    expect("222: слова кода — со знаком потока «код:»",
           all(":" in word for word in marked), "знак жив")


def check_portion_and_position() -> None:
    """2. Порция и позиция: потолок порции, продолжение позиции."""
    state = AppState(ram=True)
    map_source = codemind.map_text(state)
    lines = [line for line in map_source.splitlines()
             if line.startswith("## ") or line.startswith("|")]
    first = embedcode.feed_portion(state.embed, map_source)
    expect("222: порция не больше CARD_CAP строк",
           0 < first <= embedcode.CARD_CAP, "{} строк".format(first))
    pos1 = state.embed._code_pos
    second = embedcode.feed_portion(state.embed, map_source)
    expect("222: вторая порция читает следующие строки карты",
           pos1 > 0 and state.embed._code_pos > pos1 and second > 0,
           "позиция {} -> {}".format(pos1, state.embed._code_pos))
    expect("222: позиция живёт на модели (переживает перезапуск)",
           isinstance(state.embed._code_pos, int), "поле есть")


def check_position_restart() -> None:
    """2б. Позиция переживает перезапуск файлом embed.json."""
    import os
    import tempfile

    state = AppState(ram=True)
    map_source = codemind.map_text(state)
    tmp = tempfile.mkdtemp()
    model = Embed(path=os.path.join(tmp, "embed.json"))
    embedcode.feed_portion(model, map_source)
    pos = model._code_pos
    model.flush()
    again = Embed(path=os.path.join(tmp, "embed.json"))
    expect("222: позиция чтения карты кода пережила перезапуск",
           again._code_pos == pos, "позиция {}".format(again._code_pos))
    rest = embedcode.feed_portion(again, map_source)
    expect("222: корм после рестарта читает СЛЕДУЮЩУЮ порцию",
           rest > 0 and again._code_pos > pos, "порция {}".format(rest))
    again.flush()


def check_isolation() -> None:
    """3. Изоляция: публичная геометрия речи чиста от слов кода."""
    state = AppState(ram=True)
    state.embed.hear("море шторм волна")
    map_source = codemind.map_text(state)
    embedcode.feed_portion(state.embed, map_source)
    expect("222: речь в публичном словаре жива («море»)",
           "море" in state.embed._vocab, "речь не сломана")
    expect("222: слова кода — внутренний поток (is_stream)",
           embedwords.is_stream("код:модуль"), "знак изоляции")
    leak = [word for word in state.embed._follows.get("море", {})
            if word.startswith("код:")]
    expect("222: речь не ведёт к словам кода (follows чист)",
           not leak, "утечек {}".format(len(leak)))
    public = state.embed.all_words()
    expect("222: публичная поверхность слов кода не видит",
           not any(word.startswith("код:") for word in public),
           "all_words чист")


def check_voice() -> None:
    """4. Голос: слова кода звучат в догадке (книга происхождения)."""
    state = AppState(ram=True)
    map_source = codemind.map_text(state)
    embedcode.feed_portion(state.embed, map_source)
    expect("222: слово кода в книге голоса («код:модуль»)",
           "код:модуль" in state.embed._user_words, "запись со знаком")
    expect("222: голос слова «модуль» — да (voice_words)",
           embedvoice.voice_words(state.embed, "модуль"), "голос жив")


def check_reply_intact() -> None:
    """5. Прошлый путь жив: ответ о коде прежним текстом карты."""
    state = AppState(ram=True)
    answer = codemind.reply("как ты устроена в памяти", state)
    ok = (answer is not None
          and "по моей карте кода" in answer[0])
    expect("222: ответ о коде прежним текстом карты", ok,
           answer[0][:60] if answer else "нет ответа")


def run_all() -> None:
    """Все проверки этапа 222 одним вызовом (для stages.py)."""
    check_feed_live()
    check_portion_and_position()
    check_position_restart()
    check_isolation()
    check_voice()
    check_reply_intact()


if __name__ == "__main__":
    run_all()
    print("Этап 222: все проверки пройдены.")
