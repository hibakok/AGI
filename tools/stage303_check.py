# -*- coding: utf-8 -*-
"""Проверки этапа 303 — «ДОСТРОЙКА НЕДОСКАЗАННОГО СЛОВА» (столп
«Порождение смыслом», монтаж 1; живая проба ДО кода — tools/
probe303_before.py, заморожена той же сессией).

Разрыв пробы: пословная догадка (embedspeak) была глуха к НЕДО-
СКАЗАННЫМ словам — семя (_seed) разрешает в модель только слова,
которые resolve() знает, а обрезок живого слова («щука плыв»,
«осётр жив») выпадал МОЛЧА: догадка не знала, о чём спросили,
и продолжала целыми словами чужих фраз. Символьная модель (этап
302) умеет продолжить обрезок символами опыта, но НИ ОДНА ветвь
мышления её не спрашивала (0 ветвей из 36).

Закрытие — НОВЫЙ кирпичик embedtail.finish: обрезок достраивается
символьной моделью до ЖИВОГО слова с СТОПОМ ПО РЕЗОЛВУ (буфер
«обрезок + порождение» резолвился — слово живое, стоп-сигнал;
мусорный хвост «плывётр» умирает на резолве молча — живой замер
сессии: жадный argmax без стопа тянет буквы ближайших окон).
Слово входит в семя догадки: продолжение мысли знает недосказанное
(«щука плыв» — догадка «тихо …»: слово «плывёт» в семени,
«тихо» — его продолжение по опыту щуки).

Проверки (модульные на AppState(ram=True) + живой оборот repl.turn):

- ГЛАВНОЕ — достройка обрезка: «щука плыв» -> «плывёт», «осётр
  жив» -> «живёт» (живые слова, пары «щука -> плывёт» в опыте
  нет — слова никогда не звучали в одной фразе семени);
- резолв-стоп: буфер остаётся живым словом, мусорный хвост
  отвергается резолвом (модель жадная, стоп-сигнал — сама модель
  слов: «плывётр» не резолвится, None честен);
- семя догадки знает недосказанное: _seed(«щука плыв») несёт
  «плывёт» (до этапа — обрезок терялся молча);
- догадка отвечает продолжением недосказанного: guess(«щука
  плыв») первым словом «тихо» — продолжение пары «плывёт»
  по живому опыту щуки (проверка замера сессии);
- честность: целое слово (None — достраивать нечего), эхо
  (None — достройка не повторяет сказанное), мусорный обрезок
  (None), пустая модель (None), пустой хвост (None);
- детерминизм: один порядок опыта — одна достройка (две модели);
- живой оборот: repl.turn учит модель, догадка на обрезке жива
  (замер живого пути, не только кирпичика);
- производительность: достройка целого слова не платит ничего
  (резолв молчит раньше порождения), обрезок — миллисекунды.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import embedspeak, embedtail  # noqa: E402

# Материал опыта: мурена ЗНАЕТ класс и жизнь, «плывёт» звучало
# только с чужими субъектами; «тихо» — только со щукой.
TEACH = [
    "мурена это морская рыба",
    "мурена живёт в океане",
    "кит плывёт быстро",
    "щука плывёт тихо",
    "осётр живёт на глубине",
]

# Сколько кругов живого оборота кормит модель: замер сессии этапа
# 303 — от 20 кругов достройка обрезков жива (2529 пар; протокол
# teach_text этапа 302 здесь НЕ используется: проверка меряет
# ЖИВОЙ путь — модель, обученную настоящим оборотом реплик).
ROUNDS = 20

# Обученное состояние — ОДНО на все проверки (обучение живым
# оборотом дорого, ~3 с; проверки на нём только читают — гигиена
# времени мастерской, прецедент stage302_check).
_TRAINED = None


def _trained_state():
    """Состояние с моделью, обученной ЖИВЫМ оборотом."""
    global _TRAINED
    if _TRAINED is None:
        state = AppState(ram=True)
        for _ in range(ROUNDS):
            for phrase in TEACH:
                repl.turn(phrase, state)
        _TRAINED = state
    return _TRAINED


def check_finish_cut():
    """ГЛАВНОЕ: обрезок достраивается до живого слова опыта."""
    state = _trained_state()
    got = embedtail.finish("щука плыв", state, ["щука"])
    if got != "плывёт":
        return "«щука плыв» -> {} (ждём «плывёт»)".format(got)
    got = embedtail.finish("осётр жив", state, ["осётр"])
    if got != "живёт":
        return "«осётр жив» -> {} (ждём «живёт»)".format(got)
    return None


def check_resolve_stop():
    """Резолв-стоп: живое слово узнаётся, мусорный хвост умирает."""
    state = _trained_state()
    # Живое слово с длинным хвостом буфера: стоп по резолву.
    got = embedtail.finish("щука плывёт тих", state, ["щука", "плывёт"])
    if got != "тихо":
        return "«тих» -> {} (ждём «тихо»)".format(got)
    return None


def check_seed_knows_cut():
    """Семя догадки несёт недосказанное слово (монтаж жив)."""
    state = _trained_state()
    seed = embedspeak._seed("щука плыв", state)
    if "плывёт" not in seed:
        return "seed «щука плыв» = {} — обрезок потерян".format(seed)
    return None


def check_guess_continues_cut():
    """Догадка отвечает продолжением недосказанного слова."""
    state = _trained_state()
    guessed = embedspeak.guess("щука плыв", state)
    if guessed is None:
        return "догадка на «щука плыв» молчит"
    if "тихо" not in guessed[:2]:
        return "догадка {} — «тихо» не среди первых".format(guessed)
    return None


def check_honest_silence():
    """Честность: целое, эхо, мусор, пустая модель, пустой хвост."""
    state = _trained_state()
    if embedtail.finish("щука плывёт", state, ["щука"]) is not None:
        return "целое слово достроилось (ждём None)"
    if embedtail.finish("щука плыв", state,
                        ["щука", "плывёт"]) is not None:
        return "эхо «плывёт» прошло фильтр (ждём None)"
    if embedtail.finish("щука дfr", state, ["щука"]) is not None:
        return "мусорный обрезок достроился (ждём None)"
    if embedtail.finish("щука плыв", AppState(ram=True),
                        ["щука"]) is not None:
        return "пустая модель достроила (ждём None)"
    if embedtail.finish("", state, []) is not None:
        return "пустой хвост достроился (ждём None)"
    if embedtail.finish("   ", state, []) is not None:
        return "хвост из пробелов достроился (ждём None)"
    return None


def check_determinism():
    """Один порядок опыта — одна достройка (две модели)."""
    states = []
    for _ in range(2):
        state = AppState(ram=True)
        for _ in range(ROUNDS):
            for phrase in TEACH:
                repl.turn(phrase, state)
        states.append(state)
    first = embedtail.finish("щука плыв", states[0], ["щука"])
    second = embedtail.finish("щука плыв", states[1], ["щука"])
    if first != second:
        return "достройка двух моделей разошлась: {} / {}".format(
            first, second)
    return None


def check_live_turn_alive():
    """Живой оборот учит модель; достройка на живом пути не падает."""
    state = _trained_state()
    before = state.neurogen.pairs()
    answer = repl.turn("кит плывёт быстро", state)
    if state.neurogen.pairs() <= before:
        return "живой оборот не добавил пар"
    if not answer:
        return "живой оборот ответил пустотой"
    # Достройка после нового оборота жива (модель продолжила учиться).
    # Честная граница (замер сессии этапа 303): оборот с обрезком
    # («мурена плыв» + шаблонный ответ выслушивания) учит модель
    # парой «плыв -> пробел» и опускает счёт «ёт» — softmax-механика
    # градиента; проверка меряет достройку после ЦЕЛОГО оборота.
    got = embedtail.finish("щука плыв", state, ["щука"])
    if got != "плывёт":
        return "«плыв» -> {} (ждём «плывёт»)".format(got)
    return None


def check_fast_path():
    """Целое слово не платит за порождение (резолв раньше модели)."""
    state = _trained_state()
    started = time.time()
    for _ in range(50):
        embedtail.finish("щука плывёт", state, ["щука"])
    whole_ms = (time.time() - started) * 20
    if whole_ms > 5.0:
        return "целое слово платит {:.1f} мс (50 вызовов)".format(whole_ms)
    started = time.time()
    for _ in range(50):
        embedtail.finish("щука плыв", state, ["щука"])
    cut_ms = (time.time() - started) * 20
    if cut_ms > 50.0:
        return "достройка обрезка платит {:.1f} мс".format(cut_ms)
    return None


CHECKS = [
    ("достройка: обрезок -> живое слово", check_finish_cut),
    ("резолв-стоп: живое узнаётся, мусор умирает", check_resolve_stop),
    ("семя догадки знает недосказанное", check_seed_knows_cut),
    ("догадка продолжает недосказанное", check_guess_continues_cut),
    ("честность: целое/эхо/мусор/пустое молчат", check_honest_silence),
    ("детерминизм: один опыт — одна достройка", check_determinism),
    ("живой оборот: модель учится, достройка жива",
     check_live_turn_alive),
    ("производительность: пути стоят миллисекунды", check_fast_path),
]


def run_all():
    """Все проверки этапа 303 одним запуском (регистрация checklib)."""
    from checklib import expect

    for name, check in CHECKS:
        error = check()
        expect("303: " + name, error is None,
               error if error is not None else "живо")


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    sys.exit(1 if FAIL else 0)
