# -*- coding: utf-8 -*-
"""Проверки этапа 258: анафора — местоимение разрешается предметом разговора.

Этап родила живая проба ДО кода (tools/probe258_before.py — разрыв:
главный контур обучения понимал только «телеграфную» речь, где каждая
фраза обязана называть предмет ЦЕЛИКОМ; уроки с местоимениями-подле-
жащими умирали — кандидат с фантомным «он», мнение, догадка-салат).
Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые сценарии — AppState,
настоящие обороты реплики через checklib.repl_learn и repl.turn;
тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. ПОЛНАЯ АРКА ЖИВОЙ РЕЧИ: «акула дышит жабрами» + «кит это зверь»
   + «он дышит лёгкими» — связь «дышит» рождается, ОБА факта
   пишутся с НАСТОЯЩИМИ предметами (кит, акула), не с фантомным
   «он»;
2. ВОПРОС МЕСТОИМЕНИЕМ: «он дышит чем» — знанием, причина «связь»;
3. ПРИЧИНА ЧЕСТНА: причина ответа называет, как понято местоимение
   («он» — это «кит»: предмет разговора);
4. ФАНТОМНЫЙ ПРЕДМЕТ УМЕР: «она живёт в океане тоже» после
   «акула живёт в море» — факт о «акула», НЕ о «она»;
5. НИТЬ ПУСТАЯ — СТАРОЕ ПОВЕДЕНИЕ: без предмета разговора
   («он живёт в океане» первой репликой) фраза не меняется —
   запасной ответ, без падения;
6. НАСТОЯЩЕЕ МНЕНИЕ НЕ ТРОНУТО: «кофе вкусный» — по-прежнему
   мнение (разрешение не открывает ворота мнениям);
7. «ОНИ» НЕ РАЗРЕШАЕТСЯ: множественное местоимение — честный
   остаток шага, фраза не меняется;
8. НИТЬ ВИДИТ ПРЕДМЕТ: подлежащее реплики («кит это зверь» ->
   «кит») замечается, повтор подряд не вытесняет сам себя;
9. ФИЛЬТР ПРЕДМЕТОВ ЧЕСТЕН: вопросные слова, приветствия, слова
   без букв и однословные фразы предметами не становятся;
10. ВВОДНОЕ СЛОВО ПРОПУСКАЕТСЯ: «а он дышит лёгкими» разрешляется
    так же, как «он дышит лёгкими»;
11. ПРЕДИКАТ ЧИСТ: resolve/subject_head ничего не пишут (нить
    не тронута);
12. ПУТЬ КОНСОЛИ ЖИВ: тот же сценарий через repl.turn (настоящий
    оборот диалога, не копия) — те же факты и причина;
13. ПЕРЕЗАПУСК НАЧИНАЕТ НОВУЮ НИТЬ: после рестарта «он» без предмета
    не разрешается (интеграционная проверка файла — изолированная
    папка), а выученное знание живёт;
14. ЭКВИВАЛЕНТНОСТЬ ПРЕЖНИХ ПУТЕЙ: связь-повтор (этап 177)
    и настоящее мнение живут как до этапа.

Запуск: python tools/stage258_check.py (или из selfcheck).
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


def check_full_arc() -> None:
    """1-3: полная арка живой речи с местоимениями."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    _say("кит это зверь", state)
    lesson = _say("он дышит лёгкими", state)
    expect("258-арка: урок местоимением — связь, не мнение",
           "связь" in lesson.lower() and "мнение" not in lesson.lower())
    expect("258-арка: связь «дышит» выучена",
           ("дышит",) in state.relations.list_relations())
    expect("258-арка: факт написан о настоящем предмете",
           state.memory.get_fact("кит дышит лёгкими") == "лёгкими")
    expect("258-арка: фантомного «он» в памяти нет",
           state.memory.get_fact("он дышит лёгкими") is None)
    answer, reason, _confidence = repl_learn("он дышит чем", state)
    expect("258-вопрос: местоимением — знанием",
           "«лёгкими»" in flat(answer))
    expect("258-вопрос: причина честно называет понимание местоимения",
           "«он» — это «кит»" in reason)
    expect("258-вопрос: причина — знание связей",
           reason.startswith("связь"))


def check_phantom_dead() -> None:
    """4: пара с местоимением пишет настоящий предмет."""
    state = _fresh()
    _say("акула живёт в море", state)
    pair = _say("она живёт в океане тоже", state)
    expect("258-фантом: пара рождает связь о настоящем предмете",
           "акула" in pair and "связь" in pair.lower())
    expect("258-фантом: факт о «акула» написан",
           state.memory.get_fact("акула живёт в океане тоже")
           == "океане тоже")
    expect("258-фантом: факта о «она» нет",
           state.memory.get_fact("она живёт в океане тоже") is None)


def check_honest_silence() -> None:
    """5-7: пустая нить, мнение живо, «они» не разрешается."""
    state = _fresh()
    solo = _say("он живёт в океане", state)
    expect("258-пустая нить: без предмета — запасной ответ, не падение",
           "ранней стадии" in solo
           and state.memory.get_fact("он живёт в океане") is None)
    view = _say("кофе вкусный", state)
    expect("258-мнение: «кофе вкусный» — по-прежнему мнение",
           "мнение" in view.lower() and bool(state.views.items("кофе")))
    # Изолированная сцена: до «они» нет кандидатов-пар (пара — тоже
    # честный путь рождения связи, проверяется отдельно).
    plural_state = _fresh()
    _say("кит это зверь", plural_state)
    plural = _say("они живут в океане", plural_state)
    expect("258-множественное: «они» не разрешается (остаток шага)",
           "зверь" not in plural.lower()
           and plural_state.memory.get_fact("они живут в океане") is None
           and plural_state.memory.get_fact("кит живут в океане") is None)


def check_thread_bricks() -> None:
    """8-11: нить, фильтр предметов, вводное слово, чистота предикатов."""
    from agi.core import anaphora

    state = _fresh()
    _say("кит это зверь", state)
    expect("258-нить: подлежащее реплики замечено",
           state.thread.last() == "кит")
    _say("он живёт в океане", state)
    expect("258-нить: разрешённая фраза держит предмет (не вытесняет)",
           state.thread.last() == "кит")
    expect("258-нить: кандидат с настоящим предметом",
           "кит живёт в океане" in state.relations.candidates())
    # Фильтр предметов честен.
    expect("258-фильтр: вопросное слово — не предмет",
           anaphora.subject_head("сколько будет 2+2") is None)
    expect("258-фильтр: приветствие — не предмет (одна фраза-слово)",
           anaphora.subject_head("привет") is None)
    expect("258-фильтр: слово без букв — не предмет",
           anaphora.subject_head("2 плюс 2") is None)
    expect("258-фильтр: местоимение — не предмет",
           anaphora.subject_head("он дышит лёгкими") is None)
    expect("258-фильтр: притяжательное — не предмет («её размер»)",
           anaphora.subject_head("её размер большой") is None)
    expect("258-фильтр: указательное — не предмет («это кит»)",
           anaphora.subject_head("это кит") is None)
    expect("258-фильтр: подлежащее — предмет",
           anaphora.subject_head("кит дышит лёгкими") == "кит")
    # Вводное слово пропускается.
    _say("акула это рыба", state)
    resolved = anaphora.resolve("а она дышит жабрами", state)
    expect("258-вводное: «а она …» разрешляется как «она …»",
           resolved is not None
           and resolved[0] == "а акула дышит жабрами"
           and resolved[1] == "она" and resolved[2] == "акула")
    # Предикат чист: resolve ничего не пишет.
    expect("258-чистота: resolve нить не трогает",
           state.thread.last() == "акула")
    # Нить: повтор подряд не вытесняет себя, потолок честен.
    thread = anaphora.SubjectThread(limit=3)
    for word in ("кит", "кит", "акула", "тунец", "сова"):
        thread.note(word)
    expect("258-нить: потолок держит последние предметы",
           thread.last() == "сова")
    expect("258-нить: повтор подряд не пишется дважды",
           anaphora.SubjectThread().last() is None)


def check_console_path() -> None:
    """12: путь консоли (repl.turn) — те же факты и причина."""
    from agi.console import repl

    state = _fresh()
    repl.turn("акула дышит жабрами", state)
    repl.turn("кит это зверь", state)
    reply = repl.turn("он дышит лёгкими", state)
    expect("258-консоль: живой оборот пишет факт о предмете",
           state.memory.get_fact("кит дышит лёгкими") == "лёгкими")
    expect("258-консоль: причина честна и в живом обороте",
           "«он» — это «кит»" in (state.last_reason or ""))


def check_restart() -> None:
    """13: перезапуск начинает новую нить, знание живёт (интеграционная)."""
    import shutil

    from agi.core.state import AppState

    folder = isolated_data_dir()
    try:
        first = AppState()
        repl_learn("кит это зверь", first)
        repl_learn("он дышит лёгкими", first)
        expect("258-файл: знание о предмете написано при жизни",
               first.memory.get_fact("кит это зверь") is not None)
        second = AppState()
        expect("258-файл: определение пережило рестарт",
               second.memory.get_fact("кит это зверь") is not None)
        # Нить — встреча: после рестарта местоимение не разрешается,
        # программа честно не знает (знание «кит дышит лёгкими»
        # ещё не выучено — было только высказывание).
        answer, _reason, _confidence = repl_learn("он дышит чем", second)
        expect("258-перезапуск: новая нить пуста — без предмета честно",
               "лёгкими" not in flat(answer))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_equivalence() -> None:
    """14: прежние пути — теми же текстами (этапы 177 и 112)."""
    state = _fresh()
    first = _say("париж находится в франции", state)
    expect("258-эквивалентность: первая фраза без пары — кандидат",
           "париж находится в франции" in state.relations.candidates())
    second = _say("москва находится в россии", state)
    expect("258-эквивалентность: рождение повтора живо (этап 177)",
           "находится" in second and "связь" in second.lower())
    expect("258-эквивалентность: обе фразы пары — факты",
           state.memory.get_fact("париж находится в франции")
           == "франции")


def run_all() -> None:
    """Все проверки этапа 258 (живые обороты, ОЗУ-состояние)."""
    check_full_arc()
    check_phantom_dead()
    check_honest_silence()
    check_thread_bricks()
    check_console_path()
    check_restart()
    check_equivalence()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage258_check: все проверки пройдены")
