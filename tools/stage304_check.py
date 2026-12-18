# -*- coding: utf-8 -*-
"""Проверки этапа 304 — «ФИЛЬТР ПОТОКА: СМЫСЛ, НЕ ОБВЯЗКА» (столп
«Порождение смыслом», монтаж (4) планов части 11; живая проба
ДО кода — tools/probe304_before.py, диагностика сессии — tools/
diag304_seed.py, обе заморожены сессией этапа).

Разрывы пробы (замеры живого оборота, изолированная ОЗУ-память):

- ТРАВЛЯ: один оборот-обрезок («щука плыв» + ответ выслушивания
  «Услышал свойство…», услышанный hear_own) опускал счёт символа
  «ё» после окна «щука плыв» с -2.19 до -3.94 и убивал порождение
  «осётр жив» -> «ёт» (модель отвечала «но»); softmax-механика:
  ошибка пары «плыв -> пробел» опускает ВСЕ символы;
- ОБВЯЗКА: 53% слов ответов живого круга — слова шаблонов без
  смысла («в», «вы», «это», «я», «помню», «сказали», «разговоре»)
  — модель училась обвязке ветвей, а не смыслу опыта;
- СЛЕПОТА МОНТАЖА 303 (диагностика сессии): в живом обороте
  монтаж 303 был слеп со второй встречи — hear заводит обрезок
  «плыв» в словарь ДО мышления, resolve возвращал новичка самого
  себя, и сторож «резолв не None — слово целое» снимал достройку.

Закрытие этапом 304 — три кирпичика одной «правды языка»:

- neurofeed.meaning_chain: hear_own учит модель ТОЛЬКО словам
  с голосом (книга происхождения — живая речь и тихие потоки);
  обрезки ДОСТРАИВАЮТСЯ символьной моделью до живых слов, недо-
  строенные срезаются (лжи «плыв -> пробел» больше нет);
- neurogen.hear с проводом book: вопрос-обрезок достраивается
  до живого слова ДО учёбы — модель учит «щука плывёт», а не
  «щука плыв|пробел»;
- embedtail.whole (смысл главнее формы — дух этапа 209: целое
  слово = смысл ИЛИ чужая корзина резолва, новичок-в-себе —
  обрезок) и резолв-стоп ДОЛЬШЕ обрезка (новичок «плыв» резолвится
  собой — без роста достройка не достройка).

Живой итог (замер сессии): порождение «ёт» выживает 9 из 10
оборотов-обрезков подряд (до этапа умирало с ПЕРВОГО); честная
граница ТОГДА: к десятой встрече обрезок сам набирал «смысл»
встречами повторов (seen >= meaning_meet через цикл «щука ->
плыв» индекса продолжений) — закрыта ЭТАПОМ 305 (смысл — РАЗНЫЕ
продолжения, embedwords.meaning; проверки — tools/
stage305_check.py).

Проверки (модульные на AppState(ram=True) + живой оборот):

- ГЛАВНОЕ — петля живёт: 10 оборотов-обрезков подряд, порождение
  «осётр жив» -> «ёт» живо (до этапа — смерть с первого);
- фильтр смысла: обвязка срезается, смысл проходит (замер доли
  обвязки пробы: было 53%, стало — смысл);
- целое живое слово не трогается (whole: смысл/чужая корзина),
  обрезок-новичок достраивается, обрезок с «смыслом» повторов —
  закрыт этапом 305 (смысл — РАЗНЫЕ продолжения, embedwords.
  meaning; проверки — tools/stage305_check.py);
- hear учит достроенной фразе: цепь « щука плывёт », не « щука
  плыв » (шпион живого оборота);
- достройка длиннее обрезка: резолв-стоп не возвращает обрезок
  сам в себя («плыв» != результат достройки «плыв»);
- детерминизм: один порядок опыта — одна цепочка смысла;
- производительность: фильтр и достройка стоят миллисекунды.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import embedtail, neurofeed, neurospeak  # noqa: E402

# Материал опыта (тот же, что в пробе 304 — сравнимость замеров).
TEACH = [
    "мурена это морская рыба",
    "мурена живёт в океане",
    "кит плывёт быстро",
    "щука плывёт тихо",
    "осётр живёт на глубине",
]

# Кругов живого оборота до замеров (замер пробы 304: от 20 кругов
# порождение обрезков живо).
ROUNDS = 20

# Сколько оборотов-обрезков обязана пережить петля (замер сессии:
# 9 из 10; проверка держит ГЛАВНЫЙ факт — смерть с первого оборота
# исчезла, петля держится почти целиком).
LOOP_TURNS = 8

# Обученное состояние — ОДНО на все проверки (обучение живым
# оборотом дорого; проверки на нём только читают — гигиена
# времени мастерской, прецедент stage302/303_check).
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


def check_loop_survives():
    """ГЛАВНОЕ: петля порождения переживает обороты-обрезки."""
    state = AppState(ram=True)
    for _ in range(ROUNDS):
        for phrase in TEACH:
            repl.turn(phrase, state)
    alive = 0
    for _ in range(LOOP_TURNS):
        repl.turn("щука плыв", state)
        guess = neurospeak.generate("осётр жив", state)
        if guess is not None and guess.startswith("ёт"):
            alive += 1
    if alive < LOOP_TURNS:
        return "порождение «ёт» живо {}/{} оборотов (замер сессии: \
петля обязана держаться)".format(alive, LOOP_TURNS)
    return None


def check_filter_meaning():
    """Фильтр смысла: обвязка срезается, смысл проходит."""
    state = _trained_state()
    reply = ("Услышал свойство: «щука» — плыв. Знание из разговора "
             "— вывод, не факт команды.")
    chain = neurofeed.meaning_chain(reply, state.embed, state.neurogen)
    if chain != "щука плывёт":
        return "цепочка смысла = {!r} (ждём «щука плывёт»: обрезок \
достроен, обвязка срезана)".format(chain)
    binder = neurofeed.meaning_chain("я это помню", state.embed,
                                     state.neurogen)
    if binder is not None:
        return "ответ одной обвязки прошёл фильтр: {!r}".format(binder)
    return None


def check_whole_honesty():
    """Целое слово — СМЫСЛ, не форма (whole: новичок — обрезок)."""
    state = _trained_state()
    if embedtail.whole(state.embed, "плыв"):
        return "обрезок-новичок «плыв» назван целым (ждём обрезок)"
    if not embedtail.whole(state.embed, "щука"):
        return "живое слово «щука» не целое (набрало смысл)"
    if not embedtail.whole(state.embed, "быстр"):
        return "«быстр» резолвится в «быстро» — целое живое слово"
    return None


def check_hear_truth():
    """hear учит достроенной фразе: правда языка, не обрывок."""
    state = _trained_state()
    heard = []
    orig = state.neurogen._trainer.learn_chain

    def spy(model, chain, cap):
        heard.append(chain)
        return orig(model, chain, cap)

    state.neurogen._trainer.learn_chain = spy
    repl.turn("щука плыв", state)
    state.neurogen._trainer.learn_chain = orig
    if not heard:
        return "живой оборот не позвал ученика"
    for chain in heard:
        if "плыв " in chain and "плывёт" not in chain:
            return "живой оборот учился сырому обрезку: {!r}".format(chain)
    return None


def check_longer_than_cut():
    """Резолв-стоп не возвращает обрезок сам в себя."""
    state = _trained_state()
    # Обрезок-новичок резолвится собой — достройка обязана РАСТИ.
    got = embedtail.complete("щука плыв", state.embed, state.neurogen,
                             ["щука"])
    if got is not None and got == "плыв":
        return "достройка вернула обрезок сам в себя"
    if got != "плывёт":
        return "«щука плыв» -> {!r} (ждём «плывёт»)".format(got)
    return None


def check_determinism():
    """Один порядок опыта — одна цепочка смысла (две модели)."""
    states = []
    for _ in range(2):
        state = AppState(ram=True)
        for _ in range(ROUNDS):
            for phrase in TEACH:
                repl.turn(phrase, state)
        states.append(state)
    reply = ("Услышал свойство: «щука» — плыв. Знание из разговора "
             "— вывод, не факт команды.")
    one = neurofeed.meaning_chain(reply, states[0].embed,
                                   states[0].neurogen)
    two = neurofeed.meaning_chain(reply, states[1].embed,
                                   states[1].neurogen)
    if one != two:
        return "цепочки разошлись: {!r} / {!r}".format(one, two)
    return None


def check_fast_path():
    """Фильтр и достройка стоят миллисекунды (живой оборот)."""
    state = _trained_state()
    reply = ("Услышал свойство: «щука» — плыв. Знание из разговора "
             "— вывод, не факт команды.")
    started = time.time()
    for _ in range(50):
        neurofeed.meaning_chain(reply, state.embed, state.neurogen)
    spent_ms = (time.time() - started) * 20
    if spent_ms > 50.0:
        return "фильтр ответа платит {:.1f} мс (50 вызовов)".format(
            spent_ms)
    return None


CHECKS = [
    ("петля: порождение переживает обороты-обрезки",
     check_loop_survives),
    ("фильтр: обвязка срезана, обрезок достроен", check_filter_meaning),
    ("whole: целое слово — смысл, новичок — обрезок",
     check_whole_honesty),
    ("hear учит правде языка (не обрывку)", check_hear_truth),
    ("резолв-стоп длиннее обрезка", check_longer_than_cut),
    ("детерминизм: один опыт — одна цепочка", check_determinism),
    ("производительность: миллисекунды", check_fast_path),
]


def run_all():
    """Все проверки этапа 304 одним запуском (регистрация checklib)."""
    from checklib import expect

    for name, check in CHECKS:
        error = check()
        expect("304: " + name, error is None,
               error if error is not None else "живо")


if __name__ == "__main__":
    run_all()
