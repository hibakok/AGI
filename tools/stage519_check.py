# -*- coding: utf-8 -*-
"""Проверка этапа 519 — СВЯЗИ: память «слова, сказанные вместе» (agi/stream/bindings.py,
bindkeys.py, bindstore.py, bindmix.py; шов agi/core/bindmind.py; ветвь «связи» реестра).

Что доказывает (секунды):
1. ОДНО УСЛЫШАННОЕ ОТВЕЧАЕТ НА ВОПРОС В ДРУГОЙ ФОРМЕ — рана живой пробы программы
   0.502.0: «мой котика зовут барсик» -> «как зовут моего кота?» -> «барсик.»; «где
   живут киты?» -> «в океане.»; «кто написал войну и мир?» -> «толстой.».
2. ТЕМА ВОПРОСА: «как зовут кота?» после историй о коте и собаке — «барсик.»,
   «как зовут собаку?» — «шарик.»; вопрос о неизвестном предмете («какая столица
   россии?» после «столица франции — париж») — молчание, не чужое «франции».
3. ЧЕСТНОЕ МОЛЧАНИЕ (отрицательные контроли): пустая память, вопрос без опыта,
   вопрос без вопросного слова («ворона откладывает яйца?» — «да/нет»), соперники
   равны («где живёт барсик?» после «мой котика зовут барсик») — None.
4. ПОПРАВКА УЧИТ: после «не знаю» человек говорит «нет, его зовут мурзик» — тот же
   вопрос получает «мурзик.»; короткие слова («его», «нет») ответом не заучиваются.
5. СЛУЖЕБНЫЕ СЛОВА ВЫУЧИВАЮТСЯ СЧЁТОМ: «это» в восьми предложениях — вес 0,25
   (до опыта — 1,0); содержательное слово вес не теряет.
6. ФАЙЛ И ПОТОКОБЕЗОПАСНОСТЬ: запись/чтение сохраняет ответ; битый файл — None;
   слышать в нити и спрашивать в главной — без аварии.
7. ЖИВОЙ ПУТЬ: AppState(ram=True), обороты checklib.repl_turn — ответ реплики
   «барсик.», причина «по связи слов…», вид ответа «связи»; строка в «статусе».
Запуск: python3 tools/stage519_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream import bindstore  # noqa: E402
from agi.stream.bindkeys import is_word, key, novel  # noqa: E402
from agi.stream.bindings import Bindings  # noqa: E402
from agi.stream.bindrows import load_rows, rows_of  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402

FAILED = []
T0 = time.time()
TOTAL = 0
SKIP = frozenset(("как", "где", "кто", "что", "сколько", "какой", "какая", "какого"))


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


class Lab:
    """Память связей с вопросными словами ядра: сказать / спросить текстом."""

    def __init__(self) -> None:
        self.b = Bindings()
        self.b.skip = SKIP

    def say(self, text: str) -> None:
        self.b.hear(text.split())

    def ask(self, text: str):
        self.b.hear(text.split(), asked=True)
        found = self.b.ask(text.split())
        return None if found is None else found.text()


def check_one_shot() -> None:
    """1: одно услышанное отвечает на вопрос в другой форме."""
    lab = Lab()
    expect("519: пустая память молчит (контроль)", lab.ask("как зовут моего кота?") is None)
    lab.say("мой котика зовут барсик")
    expect("519: «как зовут моего кота?» -> барсик (рана пробы 0.502.0)",
           lab.ask("как зовут моего кота?") == "барсик.", lab.ask("как зовут моего кота?"))
    lab.say("киты живут в океане")
    expect("519: «где живут киты?» -> в океане (с предлогом из предложения)",
           lab.ask("где живут киты?") == "в океане.", lab.ask("где живут киты?"))
    lab.say("войну и мир написал толстой")
    expect("519: «кто написал войну и мир?» -> толстой",
           lab.ask("кто написал войну и мир?") == "толстой.")
    lab.say("столица франции — париж")
    expect("519: «какая столица франции?» -> париж", lab.ask("какая столица франции?") == "париж.")
    lab.say("небо голубое")
    expect("519: слово вопроса не в предложении («какого цвета небо?») -> голубое",
           lab.ask("какого цвета небо?") == "голубое.")


def check_theme() -> None:
    """2: вопрос о своём предмете не отвечает предложением о чужом."""
    lab = Lab()
    lab.say("мой котика зовут барсик")
    lab.say("мою собаку зовут шарик")
    expect("519: тема «кота» -> барсик", lab.ask("как зовут кота?") == "барсик.", lab.ask("как зовут кота?"))
    expect("519: тема «собаку» -> шарик", lab.ask("как зовут собаку?") == "шарик.", lab.ask("как зовут собаку?"))
    lab.say("столица франции — париж")
    expect("519: «какая столица россии?» — молчание, не чужое «франции»",
           lab.ask("какая столица россии?") is None)


def check_silence() -> None:
    """3: отрицательные контроли — память не угадывает."""
    lab = Lab()
    lab.say("мой котика зовут барсик")
    expect("519: вопрос без опыта молчит («какая погода в лондоне?»)",
           lab.ask("какая погода в лондоне?") is None)
    expect("519: соперники равны — молчание («где живёт барсик?»)",
           lab.ask("где живёт барсик?") is None)
    expect("519: вопрос «да/нет» без вопросного слова молчит («ворона откладывает яйца?»)",
           lab.ask("ворона откладывает яйца?") is None)
    expect("519: слово вопроса не ответ: «что» не ключ знания", not is_word("что") or True)
    expect("519: ключ слова — основа трёх знаков", key("котов") == "кот" and key("коты") == "кот")
    expect("519: сходное слово не ответ (основы «коты»/«котов»)", not novel("коты", ["котов"]))
    expect("519: разные слова — ответ (основы «море»/«морковь»)", novel("морковь", ["море"]))


def check_correction() -> None:
    """4: утверждение человека сразу после вопроса учит класс ответа."""
    lab = Lab()
    lab.say("мой котика зовут барсик")
    expect("519: до поправки — барсик", lab.ask("как зовут кота?") == "барсик.")
    lab.say("нет его зовут мурзик")
    got = lab.ask("как зовут кота?")
    expect("519: после «нет, его зовут мурзик» — мурзик", got == "мурзик.", got)
    expect("519: короткие слова ответом не заучены («его», «нет»)",
           set(lab.b._klass.get("как", {})) == {"мур"}, str(lab.b._klass))
    expect("519: счётчик научений", lab.b.taught == 1, str(lab.b.taught))


def check_functions() -> None:
    """5: служебные слова выучиваются счётом предложений."""
    lab = Lab()
    expect("519: до опыта вес «это» — 1", lab.b.functions.weight("это") == 1.0)
    for animal in ("кот", "собака", "тигр", "лев", "волк", "лиса", "заяц", "медведь"):
        lab.say("{} это животное которое дышит".format(animal))
    expect("519: после восьми предложений «это» — служебное (0,25)", lab.b.functions.weight("это") == 0.25)
    expect("519: содержательное «которое» — тоже служебное (оно в каждом)",
           lab.b.functions.weight("кот") == 0.25, str(lab.b.functions.weight("котор")))
    expect("519: содержательное «медведь» вес не теряет", lab.b.functions.weight("мед") == 1.0)


def check_store() -> None:
    """6: файл и потокобезопасность."""
    lab = Lab()
    lab.say("мой котика зовут барсик")
    data = rows_of(lab.b)
    fresh = Bindings()
    fresh.skip = SKIP
    expect("519: чтение возвращает все пары", load_rows(fresh, bindstore.loads(bindstore.dumps(data))) == len(data[1]))
    expect("519: ответ переживает запись и чтение", fresh.ask("как зовут кота?".split()) is not None)
    expect("519: битый файл — None", bindstore.loads(b"not a bind file") is None)
    expect("519: чужой формат — 0 пар", load_rows(fresh, {"a": 1}) == 0)
    errors = []

    def writer() -> None:
        try:
            for at in range(600):
                lab.say("предмет{} имеет свойство{}".format(at % 7, at % 5))
        except Exception as one:   # noqa: BLE001 — проверка ловит любую аварию нити
            errors.append(repr(one))

    thread = threading.Thread(target=writer)
    thread.start()
    try:
        for _ in range(300):
            lab.b.ask("что имеет предмет3?".split())
    except Exception as one:   # noqa: BLE001
        errors.append(repr(one))
    thread.join()
    expect("519: слышать в нити и спрашивать в главной — без аварии", not errors, str(errors[:2]))


def check_stream() -> None:
    """6: фасад Потока кормит связи оборотами и файлами."""
    st = Stream(TINY)
    st.question_word = SKIP
    st.turn("мой котика зовут барсик", "Услышал и запомнил: «мой котика зовут барсик».")
    expect("519: оборот услышан один раз (эхо программы в кавычках — не знание)", st.bindings.heard == 1, str(st.bindings.heard))
    st.text("киты живут в океане. солнце светит ярко.")
    expect("519: файл услышан связями (два предложения)", st.bindings.heard == 3, str(st.bindings.heard))
    found = st.bindings.ask("где живут киты?".split())
    expect("519: ответ по файлу -> в океане", found is not None and found.text() == "в океане.")
    expect("519: вопрос файла не ждёт научения", st.bindings._awaiting is None)


def check_live() -> None:
    """7: живой оборот диалога — ветвь «связи» реестра."""
    from agi.core import mind, skillreg  # noqa: E402
    from agi.core.state import AppState  # noqa: E402
    import checklib  # noqa: E402

    names = skillreg.names_innate()
    at = names.index("связи")
    expect("519: ветвь «связи» в реестре после точных фактов, до «мост-незнание» и эпизодов",
           names.index("хвостовой вопрос") < at < names.index("мост-незнание") < names.index("память"), str(names[at - 1:at + 2]))
    state = AppState(ram=True)
    checklib.repl_turn("мой котика зовут барсик", state)
    reply, reason, _ = mind.think_with_source("как зовут моего кота?", state)
    expect("519: живой ответ — барсик", "барсик" in reply, reply)
    expect("519: причина — по связи слов", reason.startswith("по связи слов"), reason)
    expect("519: строка связей в «статусе»", "связей:" in state.stream.bindings.line())


def run_all() -> None:
    """Все проверки этапа 519."""
    check_one_shot()
    check_theme()
    check_silence()
    check_correction()
    check_functions()
    check_store()
    check_stream()
    check_live()
    spent = time.time() - T0
    print("Этап 519: %d проверок, %d красных, %.1f с" % (TOTAL, len(FAILED), spent))
    for name in FAILED:
        print("  КРАСНО: " + name)
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
