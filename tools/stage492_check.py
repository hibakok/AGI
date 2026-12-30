# -*- coding: utf-8 -*-
"""Проверки этапа 492 — взгляд СВЯЗКИ: память связей с одного показа.

Кирпичики в ОЗУ (секунды): память связей — позиционные строки только у
слов ответа, у слов фразы — «дальняя» строка; слово, бывшее ключом так же
часто, как самое частое, молчит; связка с одного показа сильнее шаблона;
порядок внутри ответа (столица → россии); таяние неподкреплённой связи;
память переживает запись и чтение; честный замер школы: до урока — ни
одного дословного, после — дословно не меньше 11 из 12, ответы уверенные
(каждое слово ≥ 0,55), доля и вентиль выучены, переживают перезапуск;
тишина: без пар взгляд молчит, живые обороты растят связи, но не учат долю.

Запуск: selfcheck --stages 492.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect  # noqa: E402

os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.core import apprentice, school  # noqa: E402
from agi.stream.associations import Associations  # noqa: E402
from agi.stream.stream import Stream, turns_of  # noqa: E402
from agi.stream.tokens import AGENT_ID, USER_ID  # noqa: E402
from agi.stream.config import TINY  # noqa: E402

X, Y, Z = 101, 102, 103          # предметы (слова фразы)
T = 10                          # шаблонное слово ответа
A, B, C = 11, 12, 13            # определения


def _phrased(memory: Associations) -> None:
    """Три пары «предмет → шаблон + свои слова»: каждый предмет слышал свои слова ОДИН раз."""
    memory.learn([X, T, A], far_from=1)         # X → шаблон, A
    memory.learn([Y, T, C, B], far_from=1)      # Y → шаблон, C, B (в ответе за C идёт B)
    memory.learn([Z, T, 14], far_from=1)        # Z → шаблон, 14


def check_memory() -> None:
    """Память связей: строки по ролям, голос редкости, связка с одного показа, порядок, таяние."""
    memory = Associations()
    _phrased(memory)
    expect("связи: у слова фразы только дальняя строка, у слов ответа — позиционные",
           (X, 0) in memory.links and (X, 1) not in memory.links and (T, 1) in memory.links and (C, 1) in memory.links,
           str(sorted(memory.links)))
    expect("связи: слово, бывшее ключом так же часто, как самое частое, молчит",
           memory.voice(T) == 0.0 and 0 < memory.voice(X) < 1.0)
    spread = memory.spread([USER_ID, X, AGENT_ID])
    base = spread[0] if spread else {}
    expect("связи: предмет с одного показа тянет своё слово", spread is not None and base.get(A, 0.0) > 0.5, str(base))   # голос X 2/3, доля 1
    expect("связи: шаблонное слово (бывает после всех) — голос в разы тише своего",
           base.get(T, 0.0) < 0.2 * base.get(A, 1.0), str(base))
    other = memory.spread([USER_ID, Y, AGENT_ID])
    expect("связи: другой предмет тянет свои слова, а не чужое",
           other is not None and other[0].get(C, 0.0) > 0.2 and other[0].get(B, 0.0) > 0.2 and not other[0].get(A, 0.0), str(other))
    order = memory.spread([USER_ID, Y, AGENT_ID, T, C])
    expect("связи: порядок внутри ответа — после своего слова C идёт B (позиционная строка C → B)",
           order is not None and order[0].get(B, 0.0) > 0.8, str(order))
    far = memory.spread([USER_ID, Y, AGENT_ID])
    expect("связи: до C слова B и C равноправны (дальняя строка знает набор, не порядок)",
           far is None or abs(far[0].get(B, 0.0) - far[0].get(C, 0.0)) < 1e-9, str(far))
    for _ in range(12):   # предмет переучен: старое слово должно растаять
        memory.learn([X, T, 14], far_from=1)
    relearned = memory.spread([USER_ID, X, AGENT_ID])
    expect("связи: неподкреплённая связь тает, новая побеждает",
           relearned is not None and relearned[0].get(14, 0.0) > relearned[0].get(A, 0.0), str(relearned))
    again = Associations.from_json(memory.to_json())
    reread = again.spread([USER_ID, X, AGENT_ID])
    expect("связи: запись и чтение возвращают то же распределение",
           reread is not None and relearned is not None and set(reread[0]) == set(relearned[0])
           and all(abs(reread[0][one] - relearned[0][one]) < 1e-9 for one in reread[0])
           and len(again) == len(memory) and again.voice(X) == memory.voice(X))
    small = Associations(budget=5)
    for _ in range(6):
        small.learn([X, T, A], far_from=1)
        small.learn([Y, T, A], far_from=1)
    expect("связи: выше бюджета режутся тающие (число связей не растёт бесконтрольно)", len(small) <= 12, str(len(small)))
    expect("связи: уникальный ключ без шаблона — тоже связка", memory.spread([USER_ID, Z, AGENT_ID])[0].get(14, 0.0) > 0.0)


def check_quiet() -> None:
    """Без пар взгляд молчит; живые обороты растят связи, но не учат долю."""
    stream = Stream(TINY)
    expect("тишина: без опыта взгляд связки молчит", stream._assoc_spread(stream.context("привет")) is None)
    stream.turn("привет", "привет, я агни")
    expect("тишина: живой оборот растёт связи, доля не учится",
           len(stream.assoc) > 0 and stream.ashare == 0.0, "{} {}".format(len(stream.assoc), stream.ashare))
    expect("тишина: строка «статус» называет связки", "связки {}".format(len(stream.assoc)) in stream.status_line())


def check_measure() -> None:
    """Честный замер школы: до урока — ноль, после — дословно ≥ 11 из 12, уверенно, переживает перезапуск."""
    from stage491_check import _exact, _taught
    state = _taught()
    asked = school.questions(state)
    before = sum(_exact(state, one) for one in asked)
    expect("школа: до урока ни одного дословного", before == 0, str(before))
    school.lesson(state)
    after = sum(_exact(state, one) for one in asked)
    sure = 0
    for one in asked:
        proposal = apprentice.propose(one, state)
        sure += int(proposal is not None and apprentice._sure(proposal[1]))
    expect("школа: после урока дословно не меньше 11 из 12 (до этапа 492 — 2 из 12)", after >= 11, str(after))
    expect("школа: ответы ученика уверенные — каждое слово ≥ 0,55 (ведёт сам)", sure >= 10, str(sure))
    stream = state.stream
    expect("школа: доля связки выучена и вентиль «после — «» открыт",
           stream.ashare > 0.3 and stream.assocgate.get(tuple(stream.vocab.encode("— «")[0:2]), 0.0) > 0.8,
           "{:.2f}".format(stream.ashare))
    with tempfile.TemporaryDirectory() as folder:
        stream.folder = Path(folder)
        stream.save()
        again = Stream(stream.config, Path(folder))
        echo = type("S", (), {"stream": again})()   # ученику нужен только Поток состояния
        expect("школа: связи, доля и вентиль переживают перезапуск, ответ тот же",
               len(again.assoc) == len(stream.assoc) and again.ashare == stream.ashare and again.assocgate == stream.assocgate
               and apprentice.words(" ".join(apprentice.propose(asked[2], echo)[0]))
               == apprentice.words(" ".join(apprentice.propose(asked[2], state)[0])))


def run_all() -> None:
    """Все проверки этапа 492."""
    for check in (check_memory, check_quiet, check_measure):
        check()


if __name__ == "__main__":
    run_all()
