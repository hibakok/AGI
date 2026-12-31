# -*- coding: utf-8 -*-
"""Проверка этапа 510 — ГОЛОС БАШНИ (agi/stream/transformer/speak.py, towermix.tower_say,
core/apprentice.tower_propose/tower_voice, apprenticestore.spoke, console/repl): собственное
порождение обучаемой модели — слова и куски подслов — с честным порогом уверенности.

Быстрая (секунды). Что доказывает:
0. Порождение: выученная последовательность порождается до конца с высокой вероятностью
   (контроль: необученная Башня не уверена).
1. Шов: продолжение контекста возвращается номерами Потока и читается словами; слово без
   номера (куски) порождается и склеивается.
2. Предложение и голос: молодая Башня молчит; уверенное законченное предложение — голос
   (причина честная, склад считает); контроли: неуверенное, без конца, вырожденное, пустое —
   молчат; строка «статуса» называет число голосов.
3. Хранение склада: счёт голосов переживает запись и чтение.
Запуск: python3 tools/stage510_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from array import array
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core import apprentice  # noqa: E402
from agi.core.apprenticestore import ApprenticeStore  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import AGENT_ID, END_ID, USER_ID  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY  # noqa: E402
from agi.stream.transformer.speak import speak  # noqa: E402

LAB = TINY._replace(tower=TOWER_TINY._replace(ctx=32))   # лаборатория: окно 32 — оборот целиком в одном окне

FAILED = []
T0 = time.time()
TOTAL = 0


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def trained(ask: str, answer: str, steps: int = 400, fill: bool = False) -> Stream:
    """Поток мастерской, Башня которого выучила один оборот «фраза -> ответ» (fill — словарь полон:
    каждое слово оборота — куски подслов)."""
    st = Stream(LAB)
    if fill:
        for i in range(TINY.vocab_max + 10):
            st.vocab.encode("заполнитель%d" % i)
    turn = [USER_ID] + st.vocab.encode(ask) + [END_ID, AGENT_ID] + st.vocab.encode(answer) + [END_ID]
    windows = st._tower_windows([], turn) or [array("q", st._tower_rows(turn))]   # длинный оборот — окнами
    for _ in range(steps):
        for window in windows:
            st.tower.step(window)
    return st


def check_speak() -> None:
    """Порождение силами одной Башни: выученное — до конца и уверенно; невыученное — не уверено."""
    tw = Tower(20, TOWER_TINY._replace(warmup=1))
    seq = array("q", [7, 8, 9, END_ID] * 4)
    for _ in range(200):
        tw.step(seq)
    rows, probs, ended = speak(tw, array("q", [7]), 6, END_ID)
    expect("выученная последовательность порождается до конца", list(rows) == [8, 9, END_ID] and ended, str(list(rows)))
    expect("вероятности порождённых строк высокие", min(probs) >= 0.55, "минимум %.2f" % min(probs))
    rows, probs, ended = speak(Tower(20, TOWER_TINY), array("q", [7]), 6, END_ID)
    expect("контроль: необученная Башня не уверена (максимум ниже порога)", max(probs) < 0.55, "максимум %.2f" % max(probs))
    rows, probs, ended = speak(tw, array("q", [7]), 2, END_ID)
    expect("потолок длины держится: без конца, столько строк", list(rows) == [8, 9] and not ended)


def check_say() -> None:
    """Шов: слова и куски подслов в номерах Потока, чтение дословно."""
    st = trained("привет как дела", "отлично спасибо")
    ctx = [USER_ID] + st.vocab.encode("привет как дела") + [END_ID, AGENT_ID]
    said = st.tower_say(ctx, apprentice.TOWER_TOKENS)
    ok = said is not None
    expect("голос Башни возвращается (номера, вероятности, конец)", ok)
    if ok:
        ids, probs, ended = said
        expect("ответ собран из слов и читается дословно", ended and st.vocab.decode(ids) == ["отлично", "спасибо"],
               " ".join(st.vocab.decode(ids)))
        expect("вероятности каждого токена ≥ порога", min(probs) >= 0.55, "минимум %.2f" % min(probs))
    st2 = trained("привет", "абырвалг спасибо", steps=1500, fill=True)
    tail = st2._tower_windows([], list(range(5)))
    expect("хвост блока короче контекста — тоже окно целей (этап 510)", len(tail) == 1 and len(tail[0]) == 5)
    long = st2._tower_windows([], list(range(40)))
    expect("блок длиннее контекста: полное окно и хвост, продлённый назад до полного контекста",
           [len(w) for w in long] == [32, 33], str([len(w) for w in long]))
    said = st2.tower_say([USER_ID] + st2.vocab.encode("привет") + [END_ID, AGENT_ID], apprentice.TOWER_TOKENS)
    ok = said is not None
    expect("слово без номера: Башня порождает куски", ok)
    if ok:
        ids, probs, ended = said
        pieces = [i for i in ids if i >= 1 << 29]
        expect("куски склеиваются в слова при чтении", bool(pieces) and ended
               and st2.vocab.decode(ids) == ["абырвалг", "спасибо"], " ".join(st2.vocab.decode(ids)))
    expect("пустой контекст — None", st.tower_say([], 4) is None)


def check_voice() -> None:
    """Предложение ДО учителя и голос: молодой — молчание, уверенное — голос; контроли."""
    st = trained("привет как дела", "отлично спасибо")
    state = SimpleNamespace(stream=st, apprentice=ApprenticeStore())
    expect("молодая Башня не предлагает (жизни меньше TOWER_LIFE)", apprentice.tower_propose("привет как дела", state) is None)
    st.ttokens = apprentice.TOWER_LIFE
    proposal = apprentice.tower_propose("привет как дела", state)
    ok = proposal is not None and proposal[0] == ["отлично", "спасибо"] and proposal[2]
    expect("предложение Башни: слова, вероятности, конец", ok, str(proposal and proposal[0]))
    voice = apprentice.tower_voice(state, proposal)
    expect("уверенное законченное предложение — собственный голос",
           voice is not None and voice[0] == "Отлично спасибо" and voice[1].startswith(apprentice.TOWER_REASON), str(voice))
    expect("склад считает голоса", state.apprentice.spoken == 1)
    expect("контроль: неуверенное предложение молчит", apprentice.tower_voice(state, (["а", "б"], [0.9, 0.3], True)) is None)
    expect("первый токен свободен от порога (выбор формы начала)", apprentice.tower_voice(state, (["а", "б"], [0.2, 0.9], True)) is not None)
    expect("контроль: без конца реплики молчит", apprentice.tower_voice(state, (["а", "б"], [0.9, 0.9], False)) is None)
    expect("контроль: вырожденное (одно слово трижды) молчит", apprentice.tower_voice(state, (["а"] * 3, [0.9] * 3, True)) is None)
    expect("контроль: пустое молчит", apprentice.tower_voice(state, None) is None and apprentice.tower_voice(state, ([], [], True)) is None)
    expect("строка «статуса» называет число голосов", "своим голосом 2 раз" in apprentice.status_line(state))
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "apprentice.json")
        store = ApprenticeStore(path)
        store.spoke()
        expect("счёт голосов переживает запись и чтение", ApprenticeStore(path).spoken == 1)


def run_all() -> None:
    for one in (check_speak, check_say, check_voice):
        print("—", one.__doc__.split(":")[0])
        one()


if __name__ == "__main__":
    run_all()
    print("ЭТАП 510: проверок %d, ошибок %d, %.1f с" % (TOTAL, len(FAILED), time.time() - T0))
    sys.exit(1 if FAILED else 0)
