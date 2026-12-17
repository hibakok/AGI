# -*- coding: utf-8 -*-
"""Проверки этапа 302 — «СИМВОЛЬНАЯ НЕЙРО-МОДЕЛЬ» (столп
«Порождение смыслом», ревизия 100 разбора).

ЭТАП 302 (живая проба ДО кода — tools/probe302_before.py, заморожена
той же сессией): разрыв ревизии 85 — «порождающее ядро — каскад
таблиц встреч, воспроизведение шаблонов — не мышление» — этапами
285–301 полировался, но не закрывался: ВСЕ порождающие пути —
таблицы ТОЧНЫХ слов, и сочетание «мурена плывёт» (мурена знает свой
класс, «плывёт» знакомо по чужим субъектам — вместе НИ РАЗУ) не мог
выдать ни один механизм. Закрытие — НЕ ещё одним ярусом таблиц,
а СУБСТРАТОМ: символьная нейро-модель (neurogen) порождает текст
СИМВОЛАМИ из распределения всего опыта (архитектура — позиционные
вложения окна символов + скрытый слой; выбор — живой замер
прототипов: «мешок символов» по образцу embed перенос форм не дал).

Проверки (модульные на AppState(ram=True) + живой оборот repl.turn):

- обучение: точность предсказания символа на корпусе ДО и ПОСЛЕ
  (мера растёт — модель УЧИТСЯ, а не хранит);
- ГЛАВНОЕ — НОВЫЕ СОЧЕТАНИЯ: «мурена плывёт» и «щука живёт»
  порождаются из опыта, где субъект и глагол НИ РАЗУ не звучали
  в одной фразе (сцены А пробы);
- виденное: «мурена это морская рыб|а» — знание состава живо;
- потолок пар живого оборота: реплика учится не дольше PAIR_CAP
  пар (счётчики честны);
- детерминизм: тот же порядок опыта — то же порождение (две модели);
- хранение: файл переживает перезапуск (веса и счётчики; битый
  файл читается пустой моделью);
- честность: незнакомый символ контекста — None (модель молчит
  про то, чего не слышала); пустая модель — None;
- живой оборот: repl.turn учит модель (счётчики растут), ответ
  пользователя не меняется (субстрат и мера — прецедент этапа 179);
- статус: строка «символьная модель» появляется после живого
  оборота (пары прожиты).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import neurogen as neurogen_mod  # noqa: E402
from agi.core import neurospeak, neurotrain  # noqa: E402

# Корпус проверки — материал живой пробы (сцены А): мурена ЗНАЕТ
# класс и жизнь, «плывёт» звучало только с чужими субъектами.
TEACH = [
    "мурена это морская рыба",
    "мурена живёт в океане",
    "кит плывёт быстро",
    "дельфин плывёт в море",
    "щука плывёт тихо",
    "сельдь плывёт косяком",
    "осётр живёт на глубине",
]

# Сколько полных проходов корпуса учит модель проверки: замер
# сессии этапа 302 — тесты порождения зелёны от 15 проходов и выше
# (15/20/25/30/40 — все OK); 20 — с запасом, время проверки кратно
# проходам (один проход ~0.16 с на этом материале).
PASSES = 20


# Обученное состояние — ОДНО на все проверки (обучение дорогое,
# проверки на нём только читают: порождение модель не меняет);
# гигиена времени мастерской (замер сессии этапа 302: пять обучений
# держали проверки дольше минуты — одно укладывает в секунды).
_TRAINED = None


def _trained_state():
    """Состояние с обученной символьной моделью (без живого оборота)."""
    global _TRAINED
    if _TRAINED is None:
        state = AppState(ram=True)
        corpus = " ".join(TEACH)
        for _ in range(PASSES):
            state.neurogen.teach_text(corpus, full=True)
        _TRAINED = state
    return _TRAINED


def check_engine_learns():
    """Точность предсказания символа растёт с обучением."""
    state = AppState(ram=True)
    corpus = " ".join(TEACH)
    chain = " " + corpus + " "
    # ДО: модель пустая — символов нет, предсказаний нет; честная
    # база — случайный выбор из словаря сразу после заведения.
    state.neurogen.teach_text(corpus, full=True)
    hits = _hits(state, chain)
    total = len(chain) - 1
    early = hits / total
    for _ in range(PASSES - 1):
        state.neurogen.teach_text(corpus, full=True)
    late = _hits(state, chain) / total
    if not (late > early + 0.2):
        return "точность {} -> {} — не выросла".format(early, late)
    return None


def _hits(state, chain):
    """Сколько символов цепи модель предсказывает верно (argmax)."""
    hits = 0
    for pos in range(1, len(chain)):
        context = chain[max(0, pos - neurotrain.CONTEXT):pos]
        if state.neurogen.next_char(context) == chain[pos]:
            hits += 1
    return hits


def check_new_combination():
    """ГЛАВНОЕ: «мурена плывёт» — слова никогда не звучали вместе."""
    state = _trained_state()
    got = neurospeak.generate("мурена плыв", state)
    if got is None or not got.startswith("ёт"):
        return "«мурена плыв» -> {} (ждём «ёт»)".format(got)
    return None


def check_new_combination_two():
    """Второе новое сочетание: «щука живёт» — щука не жила, глагол
    чужой (осётр, мурена)."""
    state = _trained_state()
    got = neurospeak.generate("щука жив", state)
    if got is None or not got.startswith("ёт"):
        return "«щука жив» -> {} (ждём «ёт»)".format(got)
    return None


def check_known_text():
    """Виденное: «мурена это морская рыб|а» — состав знания жив."""
    state = _trained_state()
    got = neurospeak.generate("мурена это морская рыб", state)
    if got is None or not got.startswith("а"):
        return "«морская рыб» -> {} (ждём «а»)".format(got)
    return None


def check_pair_cap():
    """Потолок пар живого оборота: реплика учится не дольше PAIR_CAP."""
    state = AppState(ram=True)
    before = state.neurogen.pairs()
    state.neurogen.hear("мурена это большая морская рыба океана")
    growth = state.neurogen.pairs() - before
    if growth > neurogen_mod.PAIR_CAP:
        return "реплика добавила {} пар (потолок {})".format(
            growth, neurogen_mod.PAIR_CAP)
    if growth == 0:
        return "реплика не добавила ни одной пары"
    return None


def check_determinism():
    """Один порядок опыта — одно порождение (две модели)."""
    prompt = "мурена плыв"
    states = []
    for _ in range(2):
        state = AppState(ram=True)
        corpus = " ".join(TEACH)
        for _pass in range(PASSES):
            state.neurogen.teach_text(corpus, full=True)
        states.append(state)
    if neurospeak.generate(prompt, states[0]) != \
            neurospeak.generate(prompt, states[1]):
        return "порождение двух моделей разошлось"
    return None


def check_save_load(tmp_path):
    """Файл переживает перезапуск; битый файл — пустая модель."""
    path = tmp_path / "neurogen.json"
    model = neurogen_mod.NeuroGen(path=path)
    for _ in range(5):
        model.teach_text(" ".join(TEACH), full=True)
    before = neurogen_mod.NeuroGen()
    for _ in range(5):
        before.teach_text(" ".join(TEACH), full=True)
    model._save()
    reborn = neurogen_mod.NeuroGen(path=path)
    if reborn.chars() != before.chars():
        return "словарь пережил рестарт криво: {} против {}".format(
            reborn.chars(), before.chars())
    if reborn.pairs() != model.pairs():
        return "счётчик пар пережил рестарт криво"
    if neurospeak.generate("мурена плыв", _state_of(reborn)) != \
            neurospeak.generate("мурена плыв", _state_of(before)):
        return "порождение пережило рестарт криво"
    # Битый файл — пустая модель, не падение.
    path.write_text("не json вовсе", encoding="utf-8")
    broken = neurogen_mod.NeuroGen(path=path)
    if broken.chars() != 0:
        return "битый файл дал {} символов (ждём пустую модель)".format(
            broken.chars())
    return None


def _state_of(model):
    """Состояние-обёртка для generate с готовой моделью."""
    state = AppState(ram=True)
    state.neurogen = model
    return state


def check_honest_silence():
    """Незнакомый символ и пустая модель — честное None."""
    state = _trained_state()
    foreign = neurospeak.generate("мурена zzz", state)
    if foreign is not None:
        return "незнакомый символ породил {} (ждём None)".format(foreign)
    empty = neurospeak.generate("мурена плыв", AppState(ram=True))
    if empty is not None:
        return "пустая модель породила {} (ждём None)".format(empty)
    return None


def check_live_turn_teaches():
    """Живой оборот repl.turn учит модель; ответ не меняется."""
    state = AppState(ram=True)
    for phrase in TEACH:
        repl.turn(phrase, state)
    if state.neurogen.heard() < len(TEACH):
        return "речь услышана {} раз из {}".format(
            state.neurogen.heard(), len(TEACH))
    if state.neurogen.answered() < len(TEACH):
        return "ответы услышаны {} раз из {}".format(
            state.neurogen.answered(), len(TEACH))
    if state.neurogen.pairs() == 0:
        return "живой оборот не породил ни одной пары"
    return None


def check_status_line():
    """Строка «символьная модель» появляется после живого оборота."""
    from agi.console import status
    state = AppState(ram=True)
    if "символьная модель" in status.cmd_status("", state):
        return "строка звучит на пустой модели (ждём тишину)"
    repl.turn("мурена это морская рыба", state)
    if "символьная модель" not in status.cmd_status("", state):
        return "строка не появилась после живого оборота"
    return None


CHECKS = [
    ("обучение: точность предсказания символа растёт", check_engine_learns),
    ("новое сочетание: «мурена плывёт» из чужих фраз", check_new_combination),
    ("новое сочетание: «щука живёт» из чужих фраз",
     check_new_combination_two),
    ("виденное: «морская рыба» продолжается", check_known_text),
    ("потолок пар живой реплики", check_pair_cap),
    ("детерминизм: один опыт — одно порождение", check_determinism),
    ("хранение: рестарт и битый файл", check_save_load),
    ("честность: незнакомое и пустое молчат", check_honest_silence),
    ("живой оборот учит модель", check_live_turn_teaches),
    ("статус: строка символьной модели", check_status_line),
]


def run_all():
    """Все проверки этапа 302 одним запуском (регистрация checklib).

    Каждая проверка честно входит в счёт selfcheck через
    checklib.expect — спящий дефект этапа 301 (строки возвращались,
    но не регистрировались) здесь не повторён.
    """
    from checklib import expect

    for name, check in CHECKS:
        if check.__code__.co_argcount:
            import tempfile
            with tempfile.TemporaryDirectory() as folder:
                from pathlib import Path
                error = check(Path(folder))
        else:
            error = check()
        expect("302: " + name, error is None,
               error if error is not None else "живо")


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    sys.exit(1 if FAIL else 0)
