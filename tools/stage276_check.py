# -*- coding: utf-8 -*-
"""Проверки этапа 276: порядок порождения — индекс преемников субстрата.

Этап родила живая проба ДО кода (tools/probe276_before.py, сто
шестнадцатая сессия, ДВА акта): АКТ 1 — проход двойника этапа 275
(объединение продолжений всех слов окна) давал РОТАЦИЮ словаря
(0 дословных из 8 живых приветствий; трасса: первый шаг брал слово
САМОГО окна и заходил в выученный цикл не с того места). АКТ 2 —
корень в самом субстрате: (а) встречи продолжений НЕ различают
дистанцию («следующее слово» и «через слово» весят равно), (б) очки
скрытого слоя раннего обучения ОСЦИЛЛИРУЮТ (цепной кандидат без
преемников — 1 из 8), (в) веса позиций _posw обучаются только
публичными парами — в чистом диалоге приветствий плоские.

Закрыто этапом 276 (0.267.0), шаг 2 столпа «Поглощение порождением»
(уровень 10): НОВЫЙ индекс ПРЕЕМНИКОВ субстрата — agi/core/
embednext.py (цель пары приписывается только слову ПРЯМО перед ней,
дистанция 0; запись индексов пар вынесена туда же из embedtrain
гигиеной потолка) + цепной проход absorbtwin.walk (каскад сетей:
преемники -> продолжения последнего слова -> объединение окна
рангом foresee; ранжирование — три этажа direct_words: встречи,
скрытый слой, алфавит; тавтология повтора подряд срезана).
Живой итог: дословные растут с ТРЕТЬЕЙ встречи (6 из 8; первая —
пустой хвост, вторая — пара «хвост -> первое слово» ещё не выучена:
анти-самоэхо жив). Зеркало, не руль: ответы побитово прежние.

Что проверяется:

1. ИНДЕКС ПРЕЕМНИКОВ: учёт дистанции 0 — единственная цель
   приписывается слову прямо перед ней; продолжения окна прежние
   (все дистанции).
2. ЦЕПНОЕ ВОСПРОИЗВЕДЕНИЕ: живой оборот — дословные с третьей
   встречи, 6 из 8 (кривая растёт честно, не скачком).
3. ВСТРЕЧИ ГЛАВНЕЕ ОЧЕК: у преемника с большим числом встреч порядок
   выигрывает (осцилляция очков раннего обучения больше не решает).
4. КАСКАД ОТКАТОВ: тупик (нет преемников) — продолжения последнего
   слова; тупик глубже — объединение окна (проход не умирает).
5. ТАВТОЛОГИЯ: слово прямо перед целью не повторяется (движок пару
   «слово -> оно же» не учит — и порождение её не говорит).
6. ПОТОЛОК ЦИКЛА: циклическая цепь — потолок шагов держит.
7. ХРАНЕНИЕ: индекс преемников переживает перезапуск файлом;
   старый файл без поля читается пустым (эволюция формата, не слом).
8. ЗЕРКАЛО: ответы живого оборота побитово прежние (приветствие
   звучит тем же текстом).
9. ДЕТЕРМИНИЗМ: два одинаковых живых оборота — одинаковые склады.
10. СТАТУС: строка двойника перестала молчать (есть дословные).

Запуск: python tools/stage276_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_nexts_distance_zero() -> None:
    """1: индекс преемников — только дистанция 0, продолжения все."""
    state = _fresh()
    mark = "отв:"
    model = state.embed
    # Цепь а -> б -> в: у «а» преемник ТОЛЬКО «б» (дистанция 0),
    # продолжения — и «б», и «в» (б в окне пары цели «в»).
    model.teach([mark + "а"], [mark + "б", mark + "в"])
    nxt = model._nexts.get(mark + "а", {})
    follows = model._follows.get(mark + "а", {})
    expect("276-преемники: дистанция 0 — только следующее слово",
           nxt == {mark + "б": 1},
           "nexts={}, follows={}".format(nxt, follows))
    expect("276-продолжения: все дистанции — прежний индекс",
           mark + "в" in follows and mark + "б" in follows,
           str(follows))


def check_live_verbatim_grows() -> None:
    """2: живой оборот — дословные с третьей встречи (6 из 8)."""
    from agi.core import reflexes

    state = _fresh()
    target = state.embed.content(
        reflexes._greeting("").split("\n")[0])
    rows = []
    for _ in range(8):
        repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс")
        rows.append((row or {}).get("seqs", 0))
    expect("276-живой оборот: дословные растут с третьей встречи "
           "(анти-самоэхо: первые две — пустой хвост и невыученная "
           "пара «хвост -> первое слово»)",
           rows == [0, 0, 1, 2, 3, 4, 5, 6],
           str(rows) + " цель=" + str(target))


def check_meetings_beat_scores() -> None:
    """3: встречи преемника главнее очков скрытого слоя."""
    from agi.core import absorbtwin

    state = _fresh()
    mark = "отв:"
    model = state.embed
    # «дом» ведёт в «море» втрое чаще, чем в «небо» (и «море» —
    # в «берег»): порядок решают ВСТРЕЧИ, а не очки раннего
    # обучения (осцилляция этапа 276, замер 3 пробы — очки менялись
    # местами между встречами, встречи не меняются никогда).
    for _ in range(3):
        model.teach([mark + "дом"], [mark + "море"])
    model.teach([mark + "дом"], [mark + "небо"])
    model.teach([mark + "море"], [mark + "берег"])
    walked = absorbtwin.walk(model, [mark + "дом"])
    expect("276-встречи: частый преемник выигрывает порядок",
           walked == ["море", "берег"], str(walked))


def check_cascade_fallback() -> None:
    """4: каскад откатов — старая модель без преемников жива."""
    from agi.core import absorbtwin

    state = _fresh()
    mark = "отв:"
    model = state.embed
    model.teach([mark + "п"], [mark + "а"])
    model.teach([mark + "а"], [mark + "б"])
    # Старая модель: файл до этапа 276 не нёс поля «nexts» —
    # эволюция формата. Откат к продолжениям последнего слова
    # (все дистанции) держит проход живым, пока преемники
    # не выучатся заново из живой речи.
    model._nexts = {}
    walked = absorbtwin.walk(model, [mark + "п", mark + "а"])
    expect("276-каскад: без преемников — откат к продолжениям",
           walked == ["б"], str(walked))


def check_tautology_cut() -> None:
    """5: слово прямо перед целью порождение не повторяет."""
    from agi.core import absorbtwin

    state = _fresh()
    mark = "отв:"
    model = state.embed
    model.teach([mark + "п"], [mark + "ку"])
    # Мусор в индексе (битый файл, чужие данные): пара «слово ->
    # оно же» движком не учится вовсе — и порождение её не говорит:
    # срез тавтологии держит инвариант даже на испорченных данных.
    model._nexts = {}
    model._follows.setdefault(mark + "ку", {})[mark + "ку"] = 1
    walked = absorbtwin.walk(model, [mark + "п", mark + "ку"])
    expect("276-тавтология: повтор подряд срезан (даже в мусоре)",
           walked == [], str(walked))


def check_cycle_cap() -> None:
    """6: циклическая цепь — потолок шагов держит."""
    from agi.core import absorbtwin

    state = _fresh()
    mark = "отв:"
    model = state.embed
    for _ in range(3):
        model.teach([mark + "х"], [mark + "у"])
        model.teach([mark + "у"], [mark + "х"])
    walked = absorbtwin.walk(model, [mark + "х"])
    expect("276-цикл: потолок шагов — не зацикливается",
           len(walked) <= absorbtwin.TWIN_STEPS, str(walked))


def check_nexts_survive_restart() -> None:
    """7: индекс преемников переживает перезапуск файлом."""
    import tempfile
    from agi.core.embed import Embed

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "embed.json"
        first = Embed(path=path)
        first.teach(["отв:море"], ["отв:волна"])
        first.flush()
        second = Embed(path=path)
        expect("276-хранение: преемники переживают перезапуск",
               second._nexts.get("отв:море") == {"отв:волна": 1},
               str(second._nexts))


def check_old_file_without_nexts() -> None:
    """7б: старый файл без поля «nexts» — пустой индекс, не слом."""
    import json
    import tempfile
    from agi.core.embed import Embed

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "embed.json"
        path.write_text(json.dumps({
            "dim": 16, "context": 3, "vocab": ["отв:море"],
            "in": [[0.1] * 16], "out": [[0.1] * 16],
            "follows": {"отв:море": {"отв:волна": 1}},
            "hits": 0, "tried": 0, "total": 0, "pairs": 1}),
            encoding="utf-8")
        model = Embed(path=path)
        expect("276-эволюция: старый файл без «nexts» читается пустым",
               model._nexts == {} and model.words() == 1,
               str(model._nexts))


def check_mirror_not_wheel() -> None:
    """8: зеркало, не руль — ответы живого оборота прежние."""
    state = _fresh()
    answer = _say("привет", state)
    expect("276-зеркало: приветствие звучит прежним текстом",
           "Здравствуй! Я — Агни" in answer, answer[:70])


def check_determinism() -> None:
    """9: два одинаковых живых оборота — одинаковые склады."""
    one = _fresh()
    two = _fresh()
    for _ in range(6):
        repl_learn("привет", one)
        repl_learn("привет", two)
    expect("276-детерминизм: одинаковый опыт — одинаковая мера",
           one.twin.rows() == two.twin.rows(),
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def check_status_talks() -> None:
    """10: строка двойника перестала молчать — есть дословные."""
    from agi.core import absorbtwin

    state = _fresh()
    for _ in range(4):
        repl_learn("привет", state)
    line = absorbtwin.status_line(state.twin)
    # Этап 286 (покорневая сверка): валюта двойника — корни
    # (контракт обновлён намеренно — прецедент 263→264).
    expect("276-статус: воспроизведения названы в строке поглощения",
           "рефлекс" in line and "покорнев" in line, "'{}'".format(line))


def run_all() -> None:
    """Все проверки этапа 276 (вызывается selfcheck через stages)."""
    check_nexts_distance_zero()
    check_live_verbatim_grows()
    check_meetings_beat_scores()
    check_cascade_fallback()
    check_tautology_cut()
    check_cycle_cap()
    check_nexts_survive_restart()
    check_old_file_without_nexts()
    check_mirror_not_wheel()
    check_determinism()
    check_status_talks()


if __name__ == "__main__":
    run_all()
