# -*- coding: utf-8 -*-
r"""Проверки этапа 343 — «ВЫВОД СЛОВАРЯ БУКВ ИЗ ОПЫТА» (0.334.0).

Этап 343, столп «Самоулучшение структуры» (требование 8 — рост
выводимого из опыта), следующий кандидат остатков (г) планов части 11
после signwords 341: «СЛОВАРЬ БУКВ (letters.py) — данные человека,
следующий шаг — его вывод из опыта по прецеденту signwords 341».
Живая проба ДО кода — tools/probe343_before.py (заморожена той же
сессией, сцены А–З): слова-имена букв («бэ») и одиночные омонимы
вне пары («а») для врождённых ворот 340 — пустой звук, смысл слова
менялся молча от реплики к реплике («сколько бэ» с «б» и «а»
учились по очереди без сверы).

Проверки (живым оборотом mind.think на ОЗУ-памяти, как проба):

1. ВЫВОД ЖИВ: принятая программа с одной буквой выучивает
   слово-имя предмета словом буквы (сцена А); омоним вне пары —
   тем же правилом (сцена Б); переучивание чужой буквой — честный
   отказ с названным словом и его буквой (сцена В); применение
   после отказа — «не умею» (сцена В2).
2. КОНТРОЛИ ПРЕЖНИЕ: одиночная не-омонимная буква (340) — прежний
   отказ (сцена Г); пара замены именами — прежняя молчаливая
   учёба (сцена Д); омоним одиночным словом без урока — прежняя
   учёба (сцена Ж); чужая семья (316) — прежний ответ (сцена З).
3. СВЯЗЬ МЕЖДУ ПРЕДМЕТАМИ: слово, выученное одной просьбой,
   живёт во второй (замена «бэ на пэ» сверяется буквой «б»):
   согласие — учёба, чужая буква — отказ словом.
4. КИРПИЧИКИ: candidates_of (имена и омонимы — кандидаты,
   врождённые валюты и грамматика — нет), derive (три ворота:
   молчание врождённых ворот, один кандидат, одна буква),
   of_subject с выведенными парами, врождённая валюта главнее.
5. СКЛАД LetterWords: пары в ОЗУ и файлом, дубль тишина, смысл
   слова стабилен, битый файл молча пуст; ПЕРЕЗАПУСК — выведенное
   слово переживает рестарт (два состояния, файл data/letterwords).
6. ДЕТЕРМИНИЗМ: одна просьба — один и тот же ответ дважды.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import checklib  # noqa: E402

from agi.core import letters, letterwords, mind  # noqa: E402
from agi.core.state import AppState  # noqa: E402

_BEE = "посчитай сколько бэ в слове: ошибка = 1, барабан = 2"
_BEE_CLASH = "посчитай сколько бэ в слове: коза = 1, забор = 1"


def expect(title: str, ok: bool, detail: str = "") -> None:
    """Одна проверка с честным итогом (как у всех проверок этапов)."""
    checklib.expect(title, ok, detail)


def unit() -> None:
    """Кирпичик за кирпичиком: правило вывода на прямых вызовах."""
    expect("343-кандидаты: имя согласной — кандидат",
           letters.candidates_of("посчитай сколько бэ в слове")
           == ("бэ",),
           str(letters.candidates_of("посчитай сколько бэ в слове")))
    expect("343-кандидаты: омоним вне пары — кандидат",
           letters.candidates_of("посчитай сколько а в слове")
           == ("а",),
           str(letters.candidates_of("посчитай сколько а в слове")))
    expect("343-кандидаты: одиночная буква — врождённая, не кандидат",
           letters.candidates_of("посчитай сколько ж в слове") == (),
           str(letters.candidates_of("посчитай сколько ж в слове")))
    expect("343-кандидаты: пара замены — врождённая, не кандидат",
           letters.candidates_of("замени а на о") == (),
           str(letters.candidates_of("замени а на о")))
    expect("343-кандидаты: два имени — оба (порядок появления)",
           letters.candidates_of("посчитай сколько бэ и эль в слове")
           == ("бэ", "эль"),
           str(letters.candidates_of(
               "посчитай сколько бэ и эль в слове")))
    expect("343-кандидаты: союз-омоним «и» — не кандидат (v1)",
           letters.candidates_of("посчитай сколько и в слове") == (),
           str(letters.candidates_of("посчитай сколько и в слове")))
    expect("343-кандидаты: согласный омоним вне пары — не кандидат",
           letters.candidates_of("посчитай сколько в в слове") == (),
           str(letters.candidates_of("посчитай сколько в в слове")))
    expect("343-вывод: один кандидат, одна буква — пара",
           letters.derive("посчитай сколько бэ в слове",
                          ("сколько букв б",))
           == (("бэ", "б"),),
           str(letters.derive("посчитай сколько бэ в слове",
                              ("сколько букв б",))))
    expect("343-вывод: врождённая валюта говорит — тишина",
           letters.derive("посчитай сколько ж в слове",
                          ("сколько букв ж",)) == (),
           str(letters.derive("посчитай сколько ж в слове",
                              ("сколько букв ж",))))
    expect("343-вывод: пара замены — врождённая, тишина",
           letters.derive("замени бэ на пэ", ("замени б на п",)) == (),
           str(letters.derive("замени бэ на пэ", ("замени б на п",))))
    expect("343-вывод: буквы не одна — тишина",
           letters.derive("посчитай сколько бэ в слове",
                          ("сколько букв б", "замени а на о")) == (),
           "неопределённость не выводится")
    expect("343-вывод: кандидат не один — тишина",
           letters.derive("посчитай сколько бэ и эль в слове",
                          ("сколько букв б",)) == (),
           "неопределённость не выводится")
    expect("343-вывод: букв нет — тишина",
           letters.derive("растяни красиво", ("слова с конца",)) == (),
           "нечего выводить")
    expect("343-имя: выведенная пара ловит предмет",
           letters.of_subject("посчитай сколько бэ в слове",
                              (("бэ", "б"),)) == ("б",),
           str(letters.of_subject("посчитай сколько бэ в слове",
                                  (("бэ", "б"),))))
    expect("343-имя: без выведенных — прежнее молчание",
           letters.of_subject("посчитай сколько бэ в слове") == (),
           "до опыта слово не значит ничего")
    expect("343-имя: врождённая валюта главнее выведенной",
           letters.of_subject("посчитай сколько ж в слове",
                              (("ж", "а"),)) == ("ж",),
           "одиночная буква живёт врождённой валютой")
    expect("343-согласие: выведенное слово и его буква",
           letters.agrees("посчитай сколько бэ в слове",
                          ("сколько букв б",), (("бэ", "б"),)),
           "слово согласно со своей программой")
    expect("343-подмена: выведенное слово, чужая буква",
           not letters.agrees("посчитай сколько бэ в слове",
                              ("сколько букв а",), (("бэ", "б"),)),
           "переучивание чужой буквой — отказ")


def live() -> None:
    """Живой оборот: вывод жив, подмена умерла, контроли прежние."""
    # Сцена А: учёба прежняя — примеры решают; слово выучено буквой.
    state = AppState(ram=True)
    first = mind.think(_BEE, state)
    expect("343-А: учёба прежняя — НАШЛА, слово выучено буквой",
           "НАШЛА её сама поиском" in first
           and "сколько букв б" in first
           and state.letterwords.entries() == (("бэ", "б"),),
           str(state.letterwords.entries()))
    # Сцена Б: омоним вне пары — тем же правилом.
    mind.think("посчитай сколько а в слове: баран = 2, караван = 3",
               state)
    expect("343-Б: омоним вне пары — слово выучено буквой",
           ("а", "а") in state.letterwords.entries()
           and ("бэ", "б") in state.letterwords.entries(),
           str(state.letterwords.entries()))
    # Сцена В: переучивание чужой буквой — честный отказ.
    refused = mind.think(_BEE_CLASH, state)
    expect("343-В: переучивание чужой буквой — честный отказ",
           "бэ" in refused and "буквой «б»" in refused
           and "из ваших примеров" in refused
           and "сняла" not in refused and "НАШЛА" not in refused,
           refused[:100])
    # Сцена В2: применение после отказа — не умею.
    after = mind.think("посчитай сколько бэ в слове: банан", state)
    expect("343-В2: применение после отказа — не умею",
           "не умею" in after and after.strip()[:1] != "1"
           and "2" != after.strip()[:1], after[:100])
    # Самовозобновление: урок со СВОЕЙ буквой учится снова.
    healed = mind.think(_BEE, AppState(ram=True))
    expect("343-В3: урок со своей буквой — учёба жива",
           "НАШЛА её сама поиском" in healed, healed[:100])
    # Сцена Г: одиночная не-омонимная буква — прежний отказ (побитово).
    human = mind.think("посчитай сколько ж в слове: жизнь = 1, "
                       "ожерелье = 2", AppState(ram=True))
    expect("343-Г: одиночная буква — прежний отказ (340)",
           human.startswith("Вы назвали букву «ж»"),
           human[:100])
    # Сцена Д: пара замены именами — прежняя молчаливая учёба.
    pair_state = AppState(ram=True)
    pair = mind.think("замени бэ на пэ: барабан = парапан, "
                      "балет = палет", pair_state)
    expect("343-Д: пара замены именами — прежняя учёба",
           "НАШЛА её сама поиском" in pair
           and "замени б на п" in pair
           and pair_state.letterwords.entries() == (),
           str(pair_state.letterwords.entries()))
    # Сцена Е: слово живёт между предметами — согласие и отказ.
    second = AppState(ram=True)
    mind.think(_BEE, second)
    joined = mind.think("замени бэ на пэ: барабан = парапан, "
                        "балет = палет", second)
    expect("343-Е: второй предмет, своя буква — учится",
           "НАШЛА её сама поиском" in joined
           and "замени б на п" in joined, joined[:100])
    # Сцена Е2: второй предмет — просьба, чья программа НЕ несёт
    # букву выученного слова: «сколько бэ» знает «б» — «замени
    # а на о» под предметом с «бэ» не монтируется вовсе (кандидат
    # один — «бэ», программа букв «б» не несёт). Настоящий
    # межпредметный конфликт: слово «бэ» + примеры счёта ЧУЖОЙ
    # буквы тем же словом (сцена В) — уже отказала выше; здесь
    # сверка ловит подмену у ВТОРОЙ двери (замена): предмет
    # «замени бэ на о» с примерами а->о — программа «замени а
    # на о» буквы «б» не несёт, отказ словом «бэ».
    clashed = mind.think("замени бэ на о: мака = моко, "
                         "рава = рово", second)
    expect("343-Е2: второй предмет, чужая буква — отказ словом",
           "бэ" in clashed and "«б»" in clashed
           and "из ваших примеров" in clashed
           and "НАШЛА" not in clashed, clashed[:100])
    # Сцена Ж: омоним одиночным словом без урока — прежняя учёба.
    silent = mind.think("посчитай сколько о в слове: молоко = 3, "
                        "дорога = 2", AppState(ram=True))
    expect("343-Ж: омоним без урока — прежняя учёба (340)",
           "НАШЛА её сама поиском" in silent
           and "сколько букв о" in silent, silent[:100])
    # Сцена З: чужая семья — прежний ответ (побитово).
    other = mind.think("выдели букву на месте 2: молоко = о, "
                       "дорога = о", AppState(ram=True))
    expect("343-З: чужая семья — прежний ответ (316)",
           "НАШЛА её сама поиском" in other
           and "буква на месте 2" in other, other[:100])


def store() -> None:
    """Склад LetterWords: пары, дубли, стабильность смысла, файл."""
    ram = letterwords.LetterWords()
    expect("343-склад: новая пара — True и в списке",
           ram.learn("бэ", "б") and ram.entries() == (("бэ", "б"),),
           str(ram.entries()))
    expect("343-склад: дубль пары — тишина",
           not ram.learn("бэ", "б") and ram.count() == 1,
           str(ram.count()))
    expect("343-склад: то же слово, другая буква — смысл стабилен",
           not ram.learn("бэ", "а") and ram.entries() == (("бэ", "б"),),
           str(ram.entries()))
    expect("343-склад: пустое слово и длинная буква — мимо",
           not ram.learn("", "б") and not ram.learn("бэ", "бб"),
           "мусор не учится")
    folder = str(Path(__file__).resolve().parent / "data_probe343_disk")
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = folder
        disk = letterwords.LetterWords(
            path=Path(folder) / "letterwords.json")
        disk.learn("эль", "л")
        reread = letterwords.LetterWords(
            path=Path(folder) / "letterwords.json")
        expect("343-склад: файл переживает чтение",
               reread.entries() == (("эль", "л"),),
               str(reread.entries()))
        broken = Path(folder) / "broken.json"
        broken.write_text('{"не список": 1}', encoding="utf-8")
        expect("343-склад: битый файл — молча пуст",
               letterwords.LetterWords(path=broken).entries() == (),
               "битый формат не роняет словарь")
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def restart() -> None:
    """Перезапуск: выведенное слово переживает рестарт файлом."""
    folder = str(Path(__file__).resolve().parent / "data_probe343_rest")
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = folder
        one = AppState()
        mind.think(_BEE, one)
        two = AppState()
        again = mind.think(_BEE_CLASH, two)
        expect("343-перезапуск: слово буквы переживает рестарт",
               "бэ" in again and "буквой «б»" in again
               and "НАШЛА" not in again, again[:100])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def determinism() -> None:
    """Одна просьба — один и тот же ответ дважды."""
    def _refusal() -> str:
        state = AppState(ram=True)
        mind.think(_BEE, state)
        return mind.think(_BEE_CLASH, state)

    one = _refusal()
    two = _refusal()
    expect("343-детерминизм: отказ подмены стабилен", one == two,
           one[:100])


def run_all() -> None:
    """Все проверки этапа 343 (вызывается мастерской selfcheck)."""
    unit()
    live()
    store()
    restart()
    determinism()


if __name__ == "__main__":
    run_all()
    sys.exit(0 if not checklib.FAIL else 1)
