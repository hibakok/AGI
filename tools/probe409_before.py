# -*- coding: utf-8 -*-
"""РАЗВЕДКА 409 (проба ДО кода): ПОИСК НАШЁЛ — ГЕЙТ НЕ СПРОШЕН:
ЖИВАЯ ЛОЖЬ КОМПОЗИЦИИ ГЛУБИНЫ ДВА ПОД СЕМЕЙНОЙ ПРАВДОЙ.

Данные, не фантазия. Рана найдена диагностикой молчаний разведок
403/406 (tools/diag409_silences.py, сцена Г): просьба
«посчитай сколько раз буква о встречается в слове: молоко = 3,
пол = 1» монтирует программу «гласные → длина» — композицию
ГЛУБИНЫ ДВА, каждый кирпич которой не проходит батарею сам.
Применение наследует подмену: «мама» -> «2» при правде «0»
(букв «о» в «мама» нет вовсе). Семейная правда «сколько букв о»
находилась бы той же репликой ДО этапа 401 (подгонка звалась
раньше поиска); порядок дверей 401 (поиск главнее подгонки)
поднял вырожденную композицию над правдой, а гейт разнообразия
399/402 меряет ТОЛЬКО уровень 1 (отдельные кирпичи) — слеп
к композициям и молчал.

СЦЕНЫ (каждая — свой замер, ДО изменений кода):

А. ЖИВАЯ ЛОЖЬ: учение батареей («молоко = 3, пол = 1» — её
   проходят И «гласные → длина», И «сколько букв о») — ответ
   программы; применение к «мама» (букв о — 0, гласных — 2)
   обязано звучать «0»: замер факта.
Б. ЗАМЕР ДВЕРЕЙ ПО КОДУ: search(examples) -> «гласные → длина»;
   synfamilies.fit_subject -> «сколько букв о» — ОБЕ проходят
   батарею; syngate.candidates (уровень 1) -> пусто — гейт слеп.
В. КОНТРОЛЬ ПРЕЖНОСТИ: батарея этапа 309 («молоко = 3, дорога
   = 2» — «дорога» различает: гласных 3, букв о 2) — правды
   одна, учение прежним ответом «сколько букв о».
Г. ГЕЙТ 399 ЖИВ: батарея «8 3 = 2, 12 5 = 2» — три смысла
   уровня 1 — гейт просит пару-различитель (слой уровня 1
   не тронут новой дверью).

ЗАПУСК:  python tools/probe409_before.py
Проба пишет текст в stdout, состояние RAM (без записи данных).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def ask(phrase: str, state=None) -> str:
    """Живой оборот RAM-состояния — без записи данных."""
    from agi.core.state import AppState

    return repl_turn(phrase, state or AppState(ram=True))


def scene_lie() -> None:
    """А: живая ложь — применение программы-подмены."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = ask("посчитай сколько раз буква о встречается в слове: "
                 "молоко = 3, пол = 1", state)
    mounted = "НАШЛА" in answer
    print("А-1 учение: монтаж={}".format(mounted))
    print("    {}".format(answer.splitlines()[0][:100]))
    fresh = ask("посчитай сколько раз буква о встречается в слове: "
                "мама", state)
    print("А-2 применение «мама» (правда: 0, гласных: 2): {!r}"
          .format(fresh.strip()))
    same = ask("посчитай сколько раз буква о встречается в слове: "
               "нос", state)
    print("А-3 контроль «нос» (обе правды дают 1): {!r}"
          .format(same.strip()))
    print("А ИТОГ: ложь {}".format(
        "ЖИВА — программа врёт на «мама»" if fresh.strip() == "2"
        and mounted else "не воспроизведена"))


def scene_doors() -> None:
    """Б: замер дверей по коду — обе правды проходят батарею."""
    from agi.core import synfamilies, syngate, synthesis
    from agi.core.state import AppState

    subject = "посчитай сколько раз буква о встречается в слове"
    examples = [("молоко", "3"), ("пол", "1")]
    state = AppState(ram=True)
    vocab = synthesis.vocabulary(state)
    program = synthesis.search(examples, vocab)
    print("Б-1 search: {}".format(program))
    fitted = synfamilies.fit_subject(subject, examples)
    print("Б-2 fit_subject: {}".format(fitted))
    if fitted is not None:
        work = synfamilies.entry(fitted)[0]
        passes = all(work(given) == expected
                     for given, expected in examples)
        print("Б-3 семья проходит батарею: {}".format(passes))
    level1 = syngate.candidates(examples)
    print("Б-4 гейт уровня 1 видит: {} (слеп к глубине 2)"
          .format(level1))
    gate = syngate.reply(subject, examples, state)
    print("Б-5 гейт ответа: {}".format("молчит" if gate is None
                                       else "просит различитель"))
    print("Б ИТОГ: две правды одной батареи {}, гейт молчал {}"
          .format("ЖИВЫ", "ДА" if gate is None else "нет"))


def scene_old309() -> None:
    """В: контроль прежности — различающая батарея 309."""
    answer = ask("посчитай сколько о в слове: молоко = 3, дорога = 2")
    ok = "НАШЛА" in answer and "сколько букв о" in answer
    print("В-1 батарея 309 («дорога» различает): {}".format(
        "прежде — «сколько букв о»" if ok
        else "ИЗМЕНИЛОСЬ: " + answer.splitlines()[0][:80]))


def scene_gate399() -> None:
    """Г: гейт уровня 1 жив — три смысла, просьба различителя."""
    answer = ask("посчитай слова: 8 3 = 2, 12 5 = 2")
    ok = "не одной моей догадке" in answer
    print("Г-1 гейт 399 уровня 1: {}".format(
        "жив — просит различитель" if ok
        else "СЛОМАН: " + answer.splitlines()[0][:80]))


def run() -> None:
    """Сцены разведки (машина ярусов зовёт без выхода)."""
    print("=== РАЗВЕДКА 409 (ДО кода) ===")
    scene_lie()
    scene_doors()
    scene_old309()
    scene_gate399()


if __name__ == "__main__":
    run()
