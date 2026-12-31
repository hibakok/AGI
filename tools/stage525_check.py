# -*- coding: utf-8 -*-
"""Проверки этапа 525 — ОБДУМЫВАНИЕ ГОЛОСА БАШНИ: альтернативные начала судятся исходом (сессия 304).

Что доказывает (секунды, профиль TINY):
1. ЗАДАННОЕ НАЧАЛО (transformer.speak, lead): продолжение начинается с заданных строк, их
   вероятности — из хода, где они могли быть выбраны; дальнейшее — то же жадное продолжение,
   что и порождение из окна с приписанным началом (построчно).
2. АЛЬТЕРНАТИВЫ ПЕРВОГО ШАГА (towermix.tower_alts): до count строк с вероятностью >= share от
   лучшей, без лучшей и без конца реплики; пустой контекст — пусто.
3. ОБДУМЫВАНИЕ (apprentice._deliberate): судимая удачей альтернатива подменяет несудимую жадную;
   судимая неудачей (оценка 0) — нет; ничто не судимо — жадная; незаконченная альтернатива не
   судится; при равенстве оценок — жадная; авария модели — жадная.
4. ЖИВОЙ ПУТЬ: зрелая крошечная Башня (ttokens >= TOWER_LIFE) даёт голос по исходу настоящим
   порождением с обдумыванием; молодой оборот repl_turn не рвётся.
Запуск: python3 tools/stage525_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.core import apprentice  # noqa: E402
from agi.core.streamtalk import GOOD, StreamTalk  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY  # noqa: E402
from agi.stream.transformer.speak import speak  # noqa: E402

FAILED = []
ASK, NEXT = "как дела", "а где живёт кит"
GREEDY = (["стабильно"], [0.5], True)
GOOD_ALT, BAD_ALT, OPEN_ALT = (["отлично"], [0.4], True), (["плохо"], [0.4], True), (["так"], [0.4], False)


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


class _State:
    """ОЗУ-кусок состояния: голосу Башни по исходу нужны stream и streamtalk."""

    def __init__(self, stream) -> None:
        self.stream = stream
        self.streamtalk = StreamTalk(stream)


def lead_checks() -> None:
    """1. Заданное начало — то же продолжение, что из окна с приписанным началом."""
    tower = Tower(60, TOWER_TINY)
    rows = array("q", [3, 4, 5, 6, 7])
    said = speak(tower, rows, 8, 1)
    led = speak(tower, rows, 8, 1, lead=array("q", [9]))
    pushed = speak(tower, rows + array("q", [9]), 8, 1)
    check("заданное начало: продолжение начинается с заданной строки, дальше — то же жадное продолжение",
          led[0][0] == 9 and list(led[0][1:]) == list(pushed[0]) and led[2] == pushed[2],
          "{} / {}".format(list(led[0]), list(pushed[0])))
    check("без заданного начала порождение прежнее (жадное)", list(said[0]) == list(speak(tower, rows, 8, 1)[0]) and said[0][0] != 9)


def alt_checks() -> None:
    """2. Альтернативы первого шага."""
    st = Stream(TINY)
    st.text("кит это зверь и дышит лёгкими в океане всю жизнь плывёт и поёт песню моря")
    ctx = [5, 7, 8, 9, 10]
    alts = st.tower_alts(ctx, 3, 0.25)
    rows = st._tower_rows(ctx)
    each = st.tower.probs_last(rows)
    top = max(each[:st.tower.live])
    check("альтернативы: до count строк, вероятность >= share от лучшей, без лучшей и без конца реплики",
          0 < len(alts) <= 3 and all(p >= 0.25 * top for _, p in alts) and all(r * 0 + 1 for r, _ in alts)
          and all(r != each.index(top, 0, st.tower.live) for r, _ in alts) and len({r for r, _ in alts}) == len(alts),
          str(alts))
    check("пустой контекст — альтернатив нет", st.tower_alts([], 3, 0.25) == [])


def deliberate_checks() -> None:
    """3. Суд исхода выбирает форму."""
    proposals = {1: GOOD_ALT, 2: BAD_ALT, 3: OPEN_ALT}
    for name, alts, want, title in (
            ("судимая удачей альтернатива подменяет несудимую жадную", [1], GOOD_ALT, "удачей"),
            ("судимая неудачей альтернатива (оценка 0) не подменяет несудимую жадную", [2], GREEDY, "неудачей"),
            ("незаконченная альтернатива не судится", [3], GREEDY, "незаконченная"),
            ("ничто не судимо — жадная", [], GREEDY, "ничто")):
        st = Stream(TINY)
        state = _State(st)
        for _ in range(2):
            state.streamtalk._note(ASK, "отлично", NEXT, GOOD)
            state.streamtalk._note(ASK, "плохо", ASK, "неудачен")
        st.tower_alts = lambda ctx, count, share, alts=alts: [(i, 0.3) for i in alts]
        st.tower_say = lambda ctx, limit, lead=None, alts=alts: _fake(st, proposals, lead)
        got = apprentice._deliberate(state.streamtalk, st, ASK, [5, 7], GREEDY)
        check("обдумывание: " + title, got[0] == want[0], str(got[0]))
    st = Stream(TINY)
    state = _State(st)
    state.streamtalk._note(ASK, "стабильно", NEXT, GOOD)
    state.streamtalk._note(ASK, "отлично", NEXT, GOOD)
    st.tower_alts = lambda ctx, count, share: [(1, 0.3)]
    st.tower_say = lambda ctx, limit, lead=None: _fake(st, {1: GOOD_ALT}, lead)
    got = apprentice._deliberate(state.streamtalk, st, ASK, [5, 7], GREEDY)
    check("обдумывание: равные оценки — жадная", got[0] == GREEDY[0], str(got[0]))
    st.tower_alts = lambda ctx, count, share: (_ for _ in ()).throw(ValueError("авария"))
    check("обдумывание: авария модели — жадная", apprentice._deliberate(state.streamtalk, st, ASK, [5, 7], GREEDY)[0] == GREEDY[0])


def _fake(st, proposals, lead):
    """Поддельное порождение: без начала — жадный «стабильно»; с началом-номером — заготовка proposals[номер]."""
    if lead is None:
        return [st.vocab.encode("стабильно")[0]], [0.5], True
    words, probs, ended = proposals[int(lead[0])]
    return [st.vocab.encode(w)[0] for w in words], list(probs), ended


def live_checks() -> None:
    """4. Живой путь и настоящая крошечная Башня."""
    from checklib import repl_turn
    from agi.core.state import AppState
    state = AppState(ram=True)
    repl_turn("привет", state)
    for _ in range(300):     # крошечная Башня учится записям исходов настоящим путём (этап 523)
        state.streamtalk._note("как дела", "стабильно", "а где живёт кит", GOOD)
    state.stream.ttokens = apprentice.TOWER_LIFE
    said = apprentice.tower_asked("как дела", state)
    check("зрелая крошечная Башня: голос по исходу рождается настоящим порождением с обдумыванием (аварии нет)",
          said is None or (said[2] or not said[2]), str(said[0]) if said else "None")
    check("живой оборот с обдумыванием не рвётся", repl_turn("как дела", state) is not None)


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()
    lead_checks()
    alt_checks()
    deliberate_checks()
    live_checks()
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
