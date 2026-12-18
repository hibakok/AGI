# -*- coding: utf-8 -*-
"""Проверки этапа 305 — «СМЫСЛ ПОВТОРОВ» (столп «Порождение смыслом»;
новый пункт ревизии 102 «Критического разбора», планы части 11).

Разрыв (живая проба ДО кода — tools/probe305_before.py, заморожена
сессией этапа): смысл слова мерился СУММОЙ встреч (seen >=
meaning_meet) — обрезок, повторяемый оборотами («щука плыв» ->
«Услышал свойство: «щука» — плыв», где hear_own возвращает обрезок
в поток), к ДЕВЯТОЙ встрече набирал «смысл» ЦИКЛОМ «щука -> плыв»
индекса продолжений и объявлялся целым живым словом: ворота
достройки embedtail.whole закрывались, порождение «осётр жив» ->
«ёт» умирало (живой замер пробы: сцена Б — whole(«плыв»)=True
с девятого повтора, достройка None). Повтор одного и того же —
не смысл: _follows[«плыв»] = {«щука»: 12} — ОДИН последователь,
сам повтор; живое слово видит РАЗНЫЕ продолжения — _follows[«щука»]
даёт ЧЕТЫРЕ разных.

Закрытие — кирпичик embedwords.meaning (одна мера для всех
потребителей: резолв этапа 209, ворота whole этапа 304, соседи
этапа 188). Дискриминатор найден живым поиском (число продолжений
НЕ отличает обрезок от слова-восприятия — у «плыва» после 12
повторов и у «мороза» из картинок ОДНО продолжение; живость
каждого продолжения роняла живые слова малых корпусов): ОБРЕЗОК
ЕСТЬ ПРЕФИКС более длинного слова словаря («плыв» -> «плывёт»).
Правило — две лестницы: слово-НЕ-префикс живёт прежней мерой
этапа 209 (встреч >= meaning_meet), ПРЕФИКС-КАНДИДАТ обязан
доказать жизнь РАЗНООБРАЗИЕМ (>= MEANING_SPREAD = 2 разных
продолжений; повтор и родня по корню соседями не считаются —
тот же запрет тавтологии, что у движка пар).
Миграции файла нет: правило читает те же данные индекса.

Проверки (модульные на AppState(ram=True) + живой оборот):

- ГЛАВНОЕ — ворота держатся: 12 оборотов-повторов «щука плыв»
  подряд — whole(«плыв») остаётся False, достройка «осётр жив» ->
  «живёт» жива на каждом обороте (до этапа — закрытие с 9-го);
- мера смысла: «щука» (четыре разных продолжения) — смысл True;
  «плыв» после 12 повторов (один последователь) — False;
- эхо не смысл: обрезок-префикс, продолжаемый только собой
  и роднёй, смысла не набирает (движок чистый);
- порог MEANING_SPREAD: два разных продолжения открывают смысл
  префикса, одно — нет;
- НЕ-префикс («мороз» из картинок этапа 181) живёт прежней
  мерой этапа 209 — живой замер упавших проверок;
- резолв честен: новичок без смысла падает к родне с смыслом
  (прежний протокол этапа 209, новая мера);
- производительность: meaning — словарь и стволы, микросекунды.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import embedtail, embedwords  # noqa: E402

# Материал опыта (тот же, что в пробах 303–305 — сравнимость замеров).
TEACH = [
    "мурена это морская рыба",
    "мурена живёт в океане",
    "кит плывёт быстро",
    "щука плывёт тихо",
    "осётр живёт на глубине",
]

# Кругов живого оборота до замеров (замеры 303–304: от 20 кругов
# порождение обрезков живо).
ROUNDS = 20

# Оборотов-повторов в главной проверке (MEANING_MEET модели = 9:
# до этапа ворота закрывались на девятом; проверка гоняет дальше).
REPEATS = 12

# Обученное состояние — ОДНО на все проверки (обучение живым
# оборотом дорого; прецедент stage302/304_check).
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


def check_gates_hold():
    """ГЛАВНОЕ: повторы не закрывают ворота достройки."""
    state = AppState(ram=True)
    for _ in range(ROUNDS):
        for phrase in TEACH:
            repl.turn(phrase, state)
    for index in range(1, REPEATS + 1):
        repl.turn("щука плыв", state)
        if embedtail.whole(state.embed, "плыв"):
            return "повтор {}: обрезок «плыв» объявлён целым — \
ворота закрылись (замер пробы: держатся все {})".format(
                index, REPEATS)
        alive = embedtail.finish("осётр жив", state, ["осётр"])
        if alive != "живёт":
            return "повтор {}: достройка «осётр жив» -> {!r} \
(ждём «живёт»: петля обязана держаться)".format(index, alive)
    return None


def check_meaning_measure():
    """Мера смысла: разные продолжения — смысл, повтор — нет."""
    state = _trained_state()
    for _ in range(REPEATS):
        repl.turn("щука плыв", state)
    if not embedwords.meaning(state.embed, "щука"):
        return "живое слово «щука» смысла не набрало (четыре разных \
продолжения — замер пробы)"
    if embedwords.meaning(state.embed, "плыв"):
        return "обрезок «плыв» набрал смысл повторами (12 повторов, \
один последователь — повтор не смысл)"
    return None


def check_echo_not_meaning():
    """Эхо не смысл: обрезок, продолжаемый только собой, — не слово.

    Движок чистый (без живого оборота): обрезок «плыв» (словарь
    содержит живое «плывёт» — префикс-дискриминатор честен)
    повторяется в парах 20 раз — продолжение всегда само слово
    (эхо-цикл повторов, как в живом обороте пробы: «щука -> плыв»
    и «плыв -> плыв»). ДО этапа seen = 20 >= meaning_meet
    объявлял «смысл»; теперь префикс-кандидат обязан видеть
    РАЗНЫЕ продолжения (родня «плывёт» срезается — морфология),
    эхо соседом не считается.
    """
    state = AppState(ram=True)
    from agi.core import embednext

    state.embed._trainer.remember(state.embed, "плывёт")
    for _ in range(20):
        embednext.note(state.embed, ["плыв"], "плыв")
    embednext.note(state.embed, ["плыв"], "плывёт")
    if embedwords.seen(state.embed, "плыв") < state.embed.meaning_meet:
        return "материал не набран: seen(«плыв») = {}".format(
            embedwords.seen(state.embed, "плыв"))
    if not embedwords._is_prefix(state.embed, "плыв"):
        return "материал не обрезок: «плыв» не префикс живого слова"
    if embedwords.meaning(state.embed, "плыв"):
        return "эхо «плыв -> плыв» названо смыслом (повтор — не \
порядок опыта)"
    return None


def check_spread_meaning():
    """Два разных продолжения — смысл префикса (порог MEANING_SPREAD).

    Обрезок-ПРЕФИКС обязан доказать жизнь разнообразием: «глуб»
    продолжается ДВУМЯ разными словами («глубина», «глубоко») —
    смысл есть; «ых» — одним («ыхалка») — смысла нет: одно
    продолжение говорит «слово звучало», два — «модель знает,
    что за ним».
    """
    state = AppState(ram=True)
    from agi.core import embednext

    state.embed._trainer.remember(state.embed, "глубина")
    state.embed._trainer.remember(state.embed, "глубоко")
    state.embed._trainer.remember(state.embed, "ыхалка")
    for _ in range(state.embed.meaning_meet):
        embednext.note(state.embed, ["глуб"], "глубина")
        embednext.note(state.embed, ["глуб"], "глубоко")
        embednext.note(state.embed, ["ых"], "ыхалка")
    if not embedwords._is_prefix(state.embed, "глуб"):
        return "материал не обрезок: «глуб» не префикс"
    if not embedwords.meaning(state.embed, "глуб"):
        return "«глуб» с двумя разными продолжениями смысла \
не набрал (порог MEANING_SPREAD)"
    if embedwords.meaning(state.embed, "ых"):
        return "«ых» с одним продолжением назван смыслом (нужно \
{} разных)".format(embedwords.MEANING_SPREAD)
    return None


def check_word_not_prefix():
    """Слово-НЕ-префикс живёт прежней мерой: встречи — смысл.

    «мороз» из картинок (этап 181) не префикс НИЧЕГО в словаре —
    чередование серий даёт ему ОДНО продолжение («снег»), и число
    продолжений НЕ отличает его от обрезка. Прежняя мера этапа
    209 (встреч >= meaning_meet) для НЕ-префикса честна: слово
    файла живое, соседи и резолв его видят (живой замер упавших
    проверок 181: первый черновик правила ронял его).
    """
    state = AppState(ram=True)
    from agi.core import embedsense

    for index in range(12):
        embedsense.hear_image(state, "мороз{}.ppm".format(index))
        embedsense.hear_image(state, "снег{}.ppm".format(index))
    if embedwords._is_prefix(state.embed, "мороз"):
        return "«мороз» назван префиксом (не должно быть)"
    if not embedwords.meaning(state.embed, "мороз"):
        return "слово-файл «мороз» без смысла (прежняя мера этапа \
209 для НЕ-префикса обязана жить)"
    near = state.embed.neighbors("мороз", 3)
    if near is None or "снег" not in near:
        return "соседи «мороза» молчат: {}".format(near)
    return None


def check_resolve_honest():
    """Резолв честен с новой мерой: новичок падает к живой родне.

    Протокол этапа 209 (смысл главнее формы): редкая форма
    падает к родне, если у той смысл. Материал: «мурену» — падёжная
    форма живой «мурены» (корень один — «мурен», живой замер
    этапа 209); проверка держит протокол НОВОЙ мерой: у родни
    смысл — форма падает к ней, новичком не остаётся.
    """
    state = _trained_state()
    got = state.embed.resolve("мурену")
    if got != "мурена":
        return "резолв «мурену» -> {!r} (ждём родню «мурена»: \
у неё смысл)".format(got)
    return None


def check_fast_measure():
    """Мера смысла — микросекунды (словарь и стволы, не проход)."""
    state = _trained_state()
    started = time.time()
    for _ in range(1000):
        embedwords.meaning(state.embed, "щука")
        embedwords.meaning(state.embed, "плыв")
    spent_ms = (time.time() - started)
    if spent_ms > 0.5:
        return "2000 замеров смысла стоили {:.1f} мс (слишком \
дорого)".format(spent_ms * 1000)
    return None


CHECKS = [
    ("ворота: повторы не закрывают достройку", check_gates_hold),
    ("мера: разные продолжения — смысл", check_meaning_measure),
    ("эхо: повтор соседом не считается", check_echo_not_meaning),
    ("порог: два разных продолжения префикса", check_spread_meaning),
    ("не-префикс: прежняя мера жива", check_word_not_prefix),
    ("резолв: новичок падает к живой родне", check_resolve_honest),
    ("производительность: микросекунды", check_fast_measure),
]


def run_all():
    """Все проверки этапа 305 одним запуском (регистрация checklib)."""
    from checklib import expect

    for name, check in CHECKS:
        error = check()
        expect("305: " + name, error is None,
               error if error is not None else "живо")


if __name__ == "__main__":
    run_all()
