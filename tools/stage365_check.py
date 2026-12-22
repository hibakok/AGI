# -*- coding: utf-8 -*-
r"""Проверки этапа 365 — «ПОРОГ УВЕРЕННОСТИ: ЭНЕРГИЯ ПРОМАХОВ
+ ЭХО-ОМОНИМ Ё/Е» (0.355.0).

Этап 365, столп «Самоулучшение структуры», остаток (2) ревизии
159 («проба порога уверенности на счётах, видевших промах —
энергия 358 против модели с негативной учёбой»), живая проба
ДО кода — tools/probe365_before.py (сцены А–Г, два мира живого
оборота: контроль без промахов и циклы «вопрос -> догадка ->
урок» с приговорами).

Суть этапа: (1) ИЗМЕРЕНИЕ заморожено — с живыми промахами
(негативный шаг 359) счёт правды становится ЛИДЕРОМ раньше,
чем голос двери сходится (N=10 циклов против N=15 повторов
контроля), маржа лидера (счёт1 - счёт2) в материале пробы
разделяет миры (неправильный лидер <= 1.33, правильный
>= 2.04) — порог уверенности имеет материал, но его ЧИСЛО
не замораживается (материал один, замер 358 знал другие
масштабы: честная граница). (2) ДЕФЕКТ, найденный пробой
(сцена В): эхо «дёльфин» (ё/е-форма предмета) ЗВУЧАЛО
пользователю — ворота резолва пускали слово стволом (base
сводит ё/е), ворота эха рвали корнем (alike не сводит):
одна честность на оба ворота — эхо теперь сверяет корнем
И стволом (morph.sibling — вторая попытка, прецедент сверки
догадок и резолва); той же валютой выровнено эхо словесной
двери (embedspeak: docstring этапа 209 обещал «корнем И
стволом», код звал только корень — разрыв «документация
против кода» закрыт по коду).

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. ЭХО Ё/Е: связка мира промахов — «лёгкими» без «дёльфина»
   (дефект снят; сцена В пробы ДО правки звучала мусором).
2. МОРФОЛОГИЯ: sibling сводит ё/е и беглую («дёльфин»/
   «дельфин», «тунца»/«тунец»), alike честно не сводит —
   граница, которую звали ворота.
3. ЭНЕРГИЯ ПРОМАХОВ: правда «л» — ЛИДЕР счётов на N=10
   циклов мира промахов (замер пробы, сцена Б/Г), мусор
   «ж» глубоко внизу.
4. МАРЖА: отрыв лидера в мире промахов N=10 больше
   контроля N=10 (негативная учёба двигает различимость).
5. КОНТРОЛЬ ГОЛОСА: до сходимости (N=5/10) дверь честно
   молчит в ОБЕИХ мирах (резолв держит мусор — сцена В).
6. ДЕТОНАЦИИ НЕТ: тот же поток опыта — та же связка
   (порядок мировой, один опыт — одно порождение).
7. КИРПИЧИК: эхо обоих ворот одной валютой — фильтр
   словесной двери отсекает ствольную форму вопроса.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import morph, neurovoice  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Материал миров (как в пробе 365): источник мусора, правда
# новичка, вопросная форма, хвост и символы сверки.
POISON = "акула дышит жабрами"
POISON_TIMES = 15
LESSON = "дельфин дышит лёгкими"
QUESTION = "дельфин дышит чем"
TAIL = "дельфин дышит "
TRUTH = "л"
GARBAGE = "ж"


def _world_a(reps: int) -> AppState:
    """Мир А (контроль): источник мусора ×15 + N повторов урока."""
    state = AppState(ram=True)
    for _ in range(POISON_TIMES):
        repl_turn(POISON, state)
    for _ in range(reps):
        repl_turn(LESSON, state)
    return state


def _world_b(cycles: int) -> AppState:
    """Мир Б (промахи): источник мусора ×15 + N циклов вопрос-урок."""
    state = AppState(ram=True)
    for _ in range(POISON_TIMES):
        repl_turn(POISON, state)
    for _ in range(cycles):
        repl_turn(QUESTION, state)
        repl_turn(LESSON, state)
    return state


def _rank(state: AppState, char: str):
    """(ранг, счёт) символа на хвосте правды / None (незнаком)."""
    model = state.neurogen
    trainer = model._trainer
    if any(one not in model._codes for one in TAIL) \
            or char not in model._codes:
        return None
    window = trainer._input(model, TAIL)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    place = order.index(model._codes[char])
    return place + 1, scores[model._codes[char]]


def _margin(state: AppState):
    """Отрыв лидера (счёт1 - счёт2) на хвосте правды."""
    model = state.neurogen
    trainer = model._trainer
    window = trainer._input(model, TAIL)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    return scores[order[0]] - scores[order[1]]


def echo() -> None:
    """1: эхо ё/е больше не звучит — дефект пробы снят."""
    state = _world_b(15)
    spoken = neurovoice.speak("дельфин дышит", state)
    expect("365-эхо: связка без «дёльфина» (дефект снят)",
           spoken == ["лёгкими"], "speak -> {}".format(spoken))
    expect("365-эхо: ни одного слова-формы предмета",
           all(not morph.sibling(word, "дельфин") for word in (spoken or [])))


def morphology() -> None:
    """2: ствол сводит ё/е и беглую — корень честно нет."""
    expect("365-морфология: sibling «дёльфин»/«дельфин»",
           morph.sibling("дёльфин", "дельфин"))
    expect("365-морфология: alike «дёльфин»/«дельфин» не сводит "
           "(граница, которую звали ворота эха)",
           not morph.alike("дёльфин", "дельфин"))
    expect("365-морфология: sibling «тунца»/«тунец» (беглая)",
           morph.sibling("тунца", "тунец"))
    expect("365-морфология: sibling чужих слов не сводит",
           not morph.sibling("море", "мороз"))


def energy() -> None:
    """3: энергия промахов — правда лидер до сходимости голоса."""
    rank_truth = _rank(_world_b(10), TRUTH)
    expect("365-энергия: правда «л» — лидер на N=10 мира промахов",
           rank_truth is not None and rank_truth[0] == 1,
           "ранг/счёт: {}".format(rank_truth))
    rank_garbage = _rank(_world_b(10), GARBAGE)
    expect("365-энергия: мусор «ж» глубоко внизу (ранг > 10)",
           rank_garbage is None or rank_garbage[0] > 10,
           "ранг/счёт: {}".format(rank_garbage))


def margin() -> None:
    """4: маржа лидера мира промахов растёт быстрее контроля."""
    miss = _margin(_world_b(10))
    control = _margin(_world_a(10))
    expect("365-маржа: отрыв N=10 промахи > контроля",
           miss > control,
           "промахи {:.3f} против контроля {:.3f}".format(miss, control))


def voice() -> None:
    """5: до сходимости дверь честно молчит в обоих мирах."""
    expect("365-голос: мир А N=10 молчит (резолв держит мусор)",
           neurovoice.speak("дельфин дышит", _world_a(10)) is None)
    expect("365-голос: мир Б N=10 молчит (хвост слова не сошёлся)",
           neurovoice.speak("дельфин дышит", _world_b(10)) is None)
    expect("365-голос: мир А N=15 говорит правду",
           neurovoice.speak("дельфин дышит", _world_a(15)) == ["лёгкими"])


def determinism() -> None:
    """6: тот же поток опыта — та же связка."""
    first = neurovoice.speak("дельфин дышит", _world_b(15))
    second = neurovoice.speak("дельфин дышит", _world_b(15))
    expect("365-детерминизм: один опыт — одно порождение",
           first == second, "{} == {}".format(first, second))


def filter_unit() -> None:
    """7: эхо словесной двери — той же валютой (живое поведение).

    Догадка словесной двери на вопрос о предмете не звучит формой
    предмета ПО СТВОЛУ: учим пару «тунец -> рыба», спрашиваем
    «тунца» (беглая гласная: alike не сводит, sibling сводит) —
    фильтр дороже корня обязан держать эхо и этой формы.
    """
    from agi.core import embedspeak
    state = AppState(ram=True)
    for _ in range(3):
        repl_turn("тунец это рыба", state)
    for _ in range(3):
        repl_turn("тунец живёт в море", state)
    guessed = embedspeak.guess("тунца", state)
    expect("365-кирпичик: догадка словесной двери без ствольного эха",
           guessed is None or all(
               not morph.sibling(word, "тунец") and
               not morph.sibling(word, "тунца")
               for word in guessed),
           "guess -> {}".format(guessed))


def run_all() -> None:
    """Все проверки этапа 365 (окно контроля: --stage 365)."""
    echo()
    morphology()
    energy()
    margin()
    voice()
    determinism()
    filter_unit()


if __name__ == "__main__":
    run_all()
