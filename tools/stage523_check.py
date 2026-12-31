# -*- coding: utf-8 -*-
"""Проверки этапа 523 — ИСХОД УЧИТ МОДЕЛЬ: живой шаг по записям исхода и голос Башни по исходу (сессия 304).

Что доказывает (секунды, профиль TINY):
1. ИСХОД — СИНХРОННЫЙ ШАГ: закрытый оборот (streamtalk._note) шагает Башню главной нитью ОДНИМ
   заходом ДО входа записей в историю (контекст окна — прежняя история, не сами записи);
   счётчик шагов растёт на число окон; запись слышится счётом как прежде (оценка пары читается).
2. ОБУЧЕНИЕ: крошечная Башня, шагающая записями исходов (удачный ответ «стабильно», неудачный
   «плохо» на одной фразе), после сотен шагов при условии «оборот удачен … ответ» ставит
   удачному ответу вероятность выше неудачного, а при условии «оборот неудачен» — наоборот
   (отрицательный контроль: до обучения разница не упорядочена).
3. ГОЛОС БАШНИ ПО ИСХОДУ (apprentice.tower_asked): молодая Башня молчит; зрелая порождает по
   контексту условия (тот же адрес, что у счёта: streamtalk._ask); кандидат проходит политику
   лишь с доказательствами: судимая удачной пара говорит (причина называет «по исходу»), судимая
   неудачной — уступает учителю.
4. ЖИВОЙ ПУТЬ (checklib.repl_turn): повторная реплика закрывает оборот — шаги: оборот, исход,
   оборот; аварийный шаг модели не рвёт запись исхода в счёт.
Запуск: python3 tools/stage523_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.core import apprentice, voicepolicy  # noqa: E402
from agi.core.streamtalk import BAD, GOOD, StreamTalk  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import END_ID, EVENT_ID  # noqa: E402

FAILED = []
ASK, GOOD_REPLY, BAD_REPLY = "как дела", "стабильно", "плохо"


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


class _State:
    """ОЗУ-кусок состояния: политике нужен только streamtalk и stream (голос Башни по исходу)."""

    def __init__(self, stream) -> None:
        self.stream = stream
        self.streamtalk = StreamTalk(stream)


def note_checks() -> None:
    """1. Запись исхода шагает Башню до входа в историю; счёт читает пару как прежде."""
    st = Stream(TINY)
    talk = StreamTalk(st)
    seen = []
    real = st._tower_live
    lead = None

    def spy(ids):
        nonlocal lead
        lead = len(st.history)
        seen.append((list(ids), len(st.history)))
        return real(ids)

    st._tower_live = spy
    steps = st.tower.t
    talk._note(ASK, GOOD_REPLY, "новая реплика", GOOD)
    ids, _ = seen[0] if seen else ([], 0)
    want = len(st._tower_windows(st.history[:lead], ids)) if seen else 0
    check("исход оборота шагает Башню одним заходом (три записи — один вызов) ДО входа в историю",
          len(seen) == 1 and ids[:1] == [EVENT_ID] and st.tower.t == steps + want and want >= 1
          and lead < len(st.history),
          "вызовов {}, шагов {} → {}, окон {}, истории было {}".format(len(seen), steps, st.tower.t, want, lead))
    check("записи исхода слышались счётом: оценка пары читается", talk.value(ASK, GOOD_REPLY) is not None)
    broken = Stream(TINY)
    btalk = StreamTalk(broken)
    broken.tower.step = lambda seq: (_ for _ in ()).throw(ValueError("авария"))
    steps = broken.tower.t
    btalk._note(ASK, GOOD_REPLY, "новая реплика", GOOD)
    check("авария шага модели не рвёт запись исхода: счёт читает пару, шагов не прибавилось",
          broken.tower.t == steps and btalk.value(ASK, GOOD_REPLY) is not None)


def learn_checks() -> None:
    """2. Крошечная Башня учится на записях исходов различать удачный и неудачный ответ."""
    st = Stream(TINY)
    state = _State(st)
    ctx = state.streamtalk._ask(ASK)
    module = sys.modules["agi.core.streamtalk"]
    inverse_ctx = [EVENT_ID] + st.vocab.encode("{} {} {} {}".format(module.HEAD, BAD, module.PHRASE, ASK)
                                             + " " + module.digest(module._norm(ASK), "n") + " " + module.ANSWER)
    good, bad = st.vocab.encode(GOOD_REPLY)[:1], st.vocab.encode(BAD_REPLY)[:1]

    def gap(asked) -> float:
        first = st._tower_view(asked, good)[good[0]]
        second = st._tower_view(asked, bad)[bad[0]]
        return first - second

    before = gap(ctx)
    for _ in range(1080):     # ~2160 шагов крошечной Башни: условия разделяются уверенно (замер сессии 304)
        state.streamtalk._note(ASK, GOOD_REPLY, "новая реплика", GOOD)
        state.streamtalk._note(ASK, BAD_REPLY, ASK, BAD)
    after = gap(ctx)
    inverse = gap(inverse_ctx)
    check("после учёбы записями исходов удачный ответ при условии «удачен» вероятнее неудачного",
          after > 0.3 and after > before, "разница вероятностей: до {:.3f} → после {:.3f}".format(before, after))
    check("при условии «неудачен» неудачный ответ вероятнее удачного (обратный порядок)",
          inverse < -0.3, "разница {:.3f}".format(inverse))


def voice_checks() -> None:
    """3. Голос Башни по исходу: молодая Башня молчит, зрелая порождает по условию; политика судит по доказательствам."""
    st = Stream(TINY)
    state = _State(st)
    check("молодая Башня по исходу молчит", apprentice.tower_asked(ASK, state) is None)
    st.ttokens = apprentice.TOWER_LIFE
    seen = []

    def spy(ctx, limit, lead=None):
        seen.append(list(ctx))
        return [st.vocab.encode(GOOD_REPLY)[0]], [0.9], True

    st.tower_say = spy
    st.tower_alts = lambda ctx, count, share: []      # обдумывание (этап 525) — своя проверка
    proposal = apprentice.tower_asked(ASK, state)
    check("зрелая Башня порождает по контексту условия «оборот удачен» (адрес счёта)",
          proposal is not None and seen and seen[0] == state.streamtalk._ask(ASK)
          and proposal[0][0] == GOOD_REPLY, str(seen[:1]))
    for _ in range(3):
        state.streamtalk._note(ASK, GOOD_REPLY, "новая реплика", GOOD)
        state.streamtalk._note(ASK, BAD_REPLY, ASK, BAD)
    good = (["стабильно"], [0.9], True)
    voice = voicepolicy.speak(ASK, state, None, None, "не знаю", asked=good)
    check("политика: судимая удачной пара от голоса Башни по исходу говорит; причина называет «по исходу»",
          voice is not None and "по исходу" in voice[1] and state.streamtalk.arm == voicepolicy.ARM_TOWER,
          voice[1] if voice else "None")
    voice = voicepolicy.speak(ASK, state, None, None, "не знаю", asked=(["плохо"], [0.9], True))
    check("политика: судимая неудачей пара от голоса Башни по исходу уступает учителю", voice is None)
    check("выбор: голос по правилу превосходства раньше политики (политика не спросилась без правила)",
          voicepolicy.choose(ASK, state, None, None, "не знаю", asked=good) is not None)


def live_checks() -> None:
    """4. Живой путь: повтор закрывает оборот — шаги «оборот, исход, оборот»."""
    from checklib import repl_turn
    from agi.core.state import AppState
    state = AppState(ram=True)
    steps = state.stream.tower.t
    repl_turn("привет", state)
    middle = state.stream.tower.t
    repl_turn("привет", state)
    check("живой путь: повторная реплика закрывает оборот исходом — шаги: оборот, исход, оборот",
          middle > steps and state.stream.tower.t > middle + 1 and state.streamtalk.bad == 1,
          "шагов {} → {} → {}".format(steps, middle, state.stream.tower.t))


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()
    note_checks()
    learn_checks()
    voice_checks()
    live_checks()
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
