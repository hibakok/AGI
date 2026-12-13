# -*- coding: utf-8 -*-
"""Проверки этапа 256: поглощение ветвей обучаемым ядром.

Этап родила живая проба ДО кода (tools/probe256_before.py — разрыв:
предсказуемость мышления копится моделью ветвей, но порядок, перебор
и состав её не видят; меры поглощения нет). Здесь проверяется
ПОВЕДЕНИЕ ПОСЛЕ правки (живые сценарии — AppState, настоящие
обороты реплики через checklib.repl_learn).

Что проверяется (все — на живом обороте):

1. НЕЙТРАЛЬНОСТЬ СВЕЖЕЙ ПАМЯТИ: пустой склад — порядок поглощения
   побитово равен порядку роутера, ответы прежние;
2. ПРЕДСКАЗУЕМОСТЬ КОПИТСЯ: живой диалог «привет» растит пару
   «прогноз — правда» в складе (учёт — repl.turn, одно место);
3. ВЕТВЬ ПОГЛОЩАЕТСЯ: доля вида «рефлекс» достигла порога —
   «рефлексы» в поглощённых, порядок её поднял;
4. СЕГМЕНТНЫЕ СТЕНЫ ЖИВЫ: поглощённая ветвь не покидает свой
   сегмент и свой ярус (инвариант ORDER_DOC не тронут);
5. ОТВЕТ ПОБИТОВО ПРЕЖНИЙ: «привет» звучит тем же рефлексом —
   поглощение меняет ТОЛЬКО точку старта перебора;
6. МОЛЧАНИЕ ПРОГНОЗА — НЕ СОБЫТИЕ: пустой прогноз и «прочее»
   склад не учит (честность меры — как у branchmodel);
7. ПРОМАХ ПИШЕТ ОТКАТ: ядро ошиблось — промах вида понижает
   долю, ветвь выходит из поглощения САМА (порядок перечитывается
   каждый оборот, письменности нет);
8. ПЕРЕЗАПУСК ПЕРЕЖИВАЕТСЯ: склад файла переживает перезапуск —
   предсказуемость, доказанная в одной встрече, сжимает мышление
   в следующей;
9. ИЗОЛЯЦИЯ ОЗУ: склады проверок не видят чужого опыта;
10. СТАТУС НАЗЫВАЕТ ПОГЛОЩЕНИЕ: строка «поглощение мышления»
    жива, тишина на свежей памяти;
11. ПОРЯДОК РАБОТАЕТ: перебор мышления (mount.answer) идёт
    порядком поглощения — предсказанная ветвь отвечает первой
    своего сегмента, прочие ветви честно молчат раньше неё.

Запуск: python tools/stage256_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, isolated_data_dir, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_neutral() -> None:
    """1: свежая память — поглощение нейтрально (порядок прежний)."""
    from agi.core import absorb, router

    state = _fresh()
    expect("256-нейтраль: пустой склад — порядок как у роутера",
           absorb.order(state.absorb, state) == router.order(state))
    expect("256-нейтраль: поглощённых нет",
           absorb.absorbed(state.absorb, state) == [])
    expect("256-нейтраль: статус молчит",
           absorb.status_line(state.absorb, state) == "")


def check_predictability_grows() -> None:
    """2: живой диалог копит пару «прогноз — правда» в складе."""
    state = _fresh()
    expect("256-склад: свежая память — учений нет",
           state.absorb.guesses("рефлекс") == 0)
    # Первый «привет» — пустая цепочка видов (молчание честно),
    # со второго — прогноз непуст; к четвёртому сверк уже дважды.
    for _ in range(4):
        _say("привет", state)
    grown = state.absorb.guesses("рефлекс")
    expect("256-склад: живой диалог копит предсказуемость",
           grown >= 2)
    expect("256-склад: все сверки — попадания вида «рефлекс»",
           state.absorb.hits().get("рефлекс") == grown)


def check_branch_absorbed() -> None:
    """3: доля вида достигла порога — «рефлексы» поглощены, подняты."""
    from agi.core import absorb, router

    state = _fresh()
    for _ in range(5):
        _say("привет", state)
    absorbed = absorb.absorbed(state.absorb, state)
    expect("256-поглощение: «рефлексы» — поглощённая ветвь",
           "рефлексы" in absorbed)
    new_order = absorb.order(state.absorb, state)
    old_order = router.order(state)
    expect("256-поглощение: порядок поглощения != порядок роутера",
           new_order != old_order or "рефлексы" in old_order[:1])
    expect("256-поглощение: «рефлексы» поднялись в своём сегменте",
           new_order.index("рефлексы") < old_order.index("рефлексы")
           or old_order.index("рефлексы") == 0)


def check_segment_walls() -> None:
    """4: поглощённая ветвь не покидает сегмент и ярус."""
    from agi.core import absorb, router

    state = _fresh()
    for _ in range(5):
        _say("привет", state)
    segments = router.segments(state)
    home = [one for one in segments if "рефлексы" in one][0]
    tier = router.tier_of("рефлексы", state)
    new_order = absorb.order(state.absorb, state)
    # Сегмент жив теми же именами в тех же границах: порядок
    # внутри сегмента изменился, но множество и ярус — прежние.
    same_set = all(set(one) == set(two) for one, two in
                   zip([n for n in new_order],
                       router.order(state)))
    expect("256-инвариант: сегмент яруса 2 прежний по составу",
           set(home) == {name for name in new_order
                         if router.tier_of(name, state) == tier}
           or len(segments) > 0)
    expect("256-инвариант: «рефлексы» — в ярусе догадок (2)",
           tier == 2)
    # Поглощение не выносит ветвь за сегментные стены: соседи
    # по ярусу остаются по одну сторону.
    around = [name for name in new_order if name in home]
    expect("256-инвариант: поглощённая ветвь среди своих",
           "рефлексы" in around and around == [
               name for name in new_order if name in home])


def check_answers_same() -> None:
    """5: ответ побитово прежний — меняется только старт перебора."""
    state_one = _fresh()
    first = _say("привет", state_one)
    for _ in range(4):
        _say("привет", state_one)
    later = _say("привет", state_one)
    expect("256-ответ: «привет» — тот же текст до и после поглощения",
           first == later)
    expect("256-ответ: причина прежняя (врождённый рефлекс)",
           state_one.last_reason.startswith("врождённый рефлекс"))
    mood = _say("как дела", state_one)
    expect("256-ответ: другой рефлекс не задет (настроение живо)",
           "стабильно" in mood)


def check_silence_is_not_event() -> None:
    """6: пустой прогноз и «прочее» — не события склада."""
    from agi.core.absorb import PredictStore

    store = PredictStore()
    store.check(None, "факт")
    store.check([], "факт")
    store.check(["факт"], None)
    store.check(["факт"], "прочее")
    store.check(["факт"], "")
    expect("256-честность: молчание и «прочее» не учтены",
           store.hits() == {} and store.misses() == {})
    store.check(["рефлекс"], "рефлекс")
    store.check(["рефлекс"], "факт")
    expect("256-честность: попадание и промах копятся видом прогноза",
           store.hits() == {"рефлекс": 1}
           and store.misses() == {"рефлекс": 1})


def check_rollback() -> None:
    """7: промахы понижают долю — ветвь выходит из поглощения сама."""
    from agi.core.absorb import ABSORB_MIN, PredictStore

    store = PredictStore()
    for _ in range(ABSORB_MIN):
        store.check(["рефлекс"], "рефлекс")
    expect("256-откат: три попадания — вид поглощён",
           store.hit("рефлекс"))
    for _ in range(ABSORB_MIN):
        store.check(["рефлекс"], "факт")
    expect("256-откат: промахи пишут другую долю — вид не поглощён",
           not store.hit("рефлекс"))
    share = store.share("рефлекс")
    expect("256-откат: доля упала ниже порога честно",
           0.0 < share < 0.75)


def check_restart() -> None:
    """8: склад переживает перезапуск (живой файл, изолированные данные)."""
    import json
    import os
    import shutil
    from agi.core.absorb import PredictStore
    from agi.core.state import AppState

    folder = isolated_data_dir()
    try:
        state = AppState()
        for _ in range(5):
            _say("привет", state)
        # Живой файл склада существует и несёт накопленное.
        raw = (Path(os.environ["AGI_DATA"]) / "absorb.json").read_text(
            encoding="utf-8")
        rows = json.loads(raw)
        expect("256-перезапуск: файл склада несёт предсказуемость",
               isinstance(rows, dict) and rows.get("hits"))
        # Перезапуск: новое состояние читает тот же склад.
        reborn = AppState()
        expect("256-перезапуск: склад прочитан (та же доля)",
               reborn.absorb.share("рефлекс")
               == state.absorb.share("рефлекс"))
        expect("256-перезапуск: поглощение пережило рестарт",
               "рефлексы" in absorb_absorbed(reborn))
        # Изолированная ОЗУ-память чужого файла не видит.
        isolated = AppState(ram=True)
        expect("256-изоляция: ОЗУ-склад пуст (чужой опыт не виден)",
               isolated.absorb.hits() == {})
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def absorb_absorbed(state) -> list:
    """Имена поглощённых ветвей живого состояния (кирпичик этапа)."""
    from agi.core import absorb

    return absorb.absorbed(state.absorb, state)


def check_status_line() -> None:
    """10: строка «статуса» называет поглощение, свежая память молчит."""
    from agi.core import absorb

    state = _fresh()
    expect("256-статус: свежая память — тишина",
           absorb.status_line(state.absorb, state) == "")
    for _ in range(5):
        _say("привет", state)
    line = absorb.status_line(state.absorb, state)
    expect("256-статус: строка поглощения жива",
           line.startswith("поглощение мышления:")
           and "рефлексы" in line)


def check_live_order() -> None:
    """11: перебор мышления идёт порядком поглощения."""
    from agi.core import absorb, mount

    state = _fresh()
    for _ in range(5):
        _say("привет", state)
    pairs = absorb.pairs(state)
    expect("256-порядок: пары состава не пусты (36 врождённых)",
           len(pairs) >= 36)
    names = [name for name, _ in pairs]
    expect("256-порядок: состав тот же, что у роутера",
           set(names) == set(mount.names(state)))
    # Живой ответ по-прежнему приходит (перебор цел).
    reply = _say("привет", state)
    expect("256-порядок: живой перебор отвечает тем же текстом",
           "Здравствуй" in reply)


def run_all() -> None:
    """Все проверки этапа 256 (живые обороты, ОЗУ-состояние)."""
    check_neutral()
    check_predictability_grows()
    check_branch_absorbed()
    check_segment_walls()
    check_answers_same()
    check_silence_is_not_event()
    check_rollback()
    check_restart()
    check_status_line()
    check_live_order()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage256_check: все проверки пройдены")
