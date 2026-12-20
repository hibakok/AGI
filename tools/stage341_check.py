# -*- coding: utf-8 -*-
r"""Проверки этапа 341 — «ВЫВОД СЛОВАРЯ ЗНАКОВ ИЗ ОПЫТА» (0.332.0).

Этап 341, столп «Самоулучшение структуры» (требование 8 — рост
выводимого из опыта), главный кандидат остатков (г) планов части 11:
«словарь знаков — данные человека, следующий шаг — вывод его из
опыта, как _derived_joiners вывел значения оси». Живая проба ДО
кода — tools/probe341_before.py (заморожена той же сессией, сцены
А–З): незнакомое орудное слово («миражами») знака не называло,
смысл слова менялся молча от реплики к реплике («растяни миражами»
со звёздочкой и запятой учились по очереди без сверки).

Проверки (живым оборотом mind.think на ОЗУ-памяти, как проба):

1. ВЫВОД ЖИВ: принятая программа с одним знаком выучивает орудное
   слово предмета словом знака (сцена А); переучивание чужим
   знаком — честный отказ с названным словом и его знаком
   (сцена Б); применение после отказа — «не умею» (сцена В).
2. КОНТРОЛИ ПРЕЖНИЕ: словарь человека (339) — прежний отказ
   (сцена Г); повторный урок — «уже есть» (сцена Д); не-орудное
   слово — примеры решают, молчаливое переучивание живо (граница
   v1, сцена Ж); омоним единицы «словами» — карта по словам жива,
   вывода нет (сцена З).
3. СВЯЗЬ МЕЖДУ ПРЕДМЕТАМИ: слово, выученное одной просьбой,
   сверяется у ВТОРОЙ (сцены Е: согласие — учится, несогласие —
   отказ): смысл слова живёт в программе, не в одной просьбе.
4. КИРПИЧИКИ: candidates_of (орудные корни; словарь, единица и
   шум — не кандидаты), derive (три ворота: молчание словаря
   человека, один кандидат, один знак), named (кто назвал —
   словарь или опыт), sign_of/agrees с выведенными парами,
   словарь человека главнее.
5. СКЛАД SignWords: пары в ОЗУ и файлом, дубль тишина, смысл
   слова стабилен, битый файл молча пуст; ПЕРЕЗАПУСК — выведенное
   слово переживает рестарт (два состояния, файл data/signwords).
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

from agi.core import mind, signs, signwords  # noqa: E402
from agi.core.state import AppState  # noqa: E402

_STAR = "растяни миражами: дом = д*о*м, лес = л*е*с"
_COMMA = "растяни миражами: дом = д,о,м, лес = л,е,с"


def expect(title: str, ok: bool, detail: str = "") -> None:
    """Одна проверка с честным итогом (как у всех проверок этапов)."""
    checklib.expect(title, ok, detail)


def unit() -> None:
    """Кирпичик за кирпичиком: правило вывода на прямых вызовах."""
    expect("341-кандидаты: орудное слово — корень",
           signs.candidates_of("растяни миражами") == ("мираж",),
           str(signs.candidates_of("растяни миражами")))
    expect("341-кандидаты: словарь человека — не кандидат",
           signs.candidates_of("растяни запятыми тиром") == (),
           str(signs.candidates_of("растяни запятыми тиром")))
    expect("341-кандидаты: единица — не кандидат",
           signs.candidates_of("растяни словами буквами") == (),
           str(signs.candidates_of("растяни словами буквами")))
    expect("341-кандидаты: не-орудное слово — не кандидат",
           signs.candidates_of("растяни красиво") == (),
           str(signs.candidates_of("растяни красиво")))
    expect("341-кандидаты: два корня — оба (порядок появления)",
           signs.candidates_of("растяни миражами вихрами")
           == ("мираж", "вихр"),
           str(signs.candidates_of("растяни миражами вихрами")))
    expect("341-кандидаты: короткий корень — шум, мимо",
           signs.candidates_of("растяни мами") == (),
           str(signs.candidates_of("растяни мами")))
    expect("341-вывод: один кандидат, один знак — пара",
           signs.derive("растяни миражами", ("конвейер символ *",))
           == (("мираж", "*"),),
           str(signs.derive("растяни миражами", ("конвейер символ *",))))
    expect("341-вывод: словарь человека говорит — тишина",
           signs.derive("растяни запятыми", ("конвейер символ *",)) == (),
           str(signs.derive("растяни запятыми", ("конвейер символ *",))))
    expect("341-вывод: знак не один — тишина",
           signs.derive("растяни миражами",
                        ("конвейер символ *", "конвейер символ ,")) == (),
           "неопределённость не выводится")
    expect("341-вывод: кандидат не один — тишина",
           signs.derive("растяни миражами вихрами",
                        ("конвейер символ *",)) == (),
           "неопределённость не выводится")
    expect("341-вывод: знака нет — тишина",
           signs.derive("растяни миражами", ("слова с конца",)) == (),
           "нечего выводить")
    expect("341-имя: кто назвал — словарь человека",
           signs.named("растяни запятыми") == (",", None, False),
           str(signs.named("растяни запятыми")))
    expect("341-имя: кто назвал — выведенное слово",
           signs.named("растяни миражами", (("мираж", "*"),))
           == ("*", "миражами", True),
           str(signs.named("растяни миражами", (("мираж", "*"),))))
    expect("341-словарь: выведенная пара ловит предмет",
           signs.sign_of("растяни миражами", (("мираж", "*"),)) == "*",
           str(signs.sign_of("растяни миражами", (("мираж", "*"),))))
    expect("341-словарь: без выведенных — прежнее молчание",
           signs.sign_of("растяни миражами") is None,
           "до опыта слово не значит ничего")
    expect("341-словарь: человек главнее выведенного",
           signs.sign_of("растяни запятыми", (("запят", "*"),)) == ",",
           "словарь человека спрашивается первым")
    expect("341-согласие: выведенное слово и его знак",
           signs.agrees("растяни миражами", ("конвейер символ *",),
                       (("мираж", "*"),)),
           "слово согласно со своей программой")
    expect("341-подмена: выведенное слово, чужой знак",
           not signs.agrees("растяни миражами", ("конвейер символ ,",),
                            (("мираж", "*"),)),
           "переучивание чужим знаком — отказ")


def live() -> None:
    """Живой оборот: вывод жив, подмена умерла, контроли прежние."""
    # Сцена А: учёба прежняя — примеры решают; слово выучено знаком.
    state = AppState(ram=True)
    first = mind.think(_STAR, state)
    expect("341-А: учёба прежняя — НАШЛА, слово выучено знаком",
           "НАШЛА её сама поиском" in first
           and "конвейер символ *" in first
           and state.signwords.entries() == (("мираж", "*"),),
           str(state.signwords.entries()))
    # Сцена Б: переучивание чужим знаком — честный отказ.
    refused = mind.think(_COMMA, state)
    expect("341-Б: переучивание чужим знаком — честный отказ",
           "миражами" in refused and "звёздочка" in refused
           and "из ваших примеров" in refused
           and "сняла" not in refused and "НАШЛА" not in refused,
           refused[:100])
    # Сцена В: применение после отказа — не умею (подмена не выучена).
    after = mind.think("растяни миражами: дом", state)
    expect("341-В: применение после отказа — не умею",
           "не умею" in after and "д,о,м" not in after,
           after[:100])
    # Самовозобновление: урок со СВОИМ знаком учится снова.
    healed = mind.think(_STAR, state)
    expect("341-В2: урок со своим знаком — выучена заново",
           "НАШЛА её сама поиском" in healed, healed[:100])
    # Сцена Г: словарь человека — прежний отказ (побитово).
    human = mind.think("растяни запятыми: дом = д*о*м, лес = л*е*с",
                       AppState(ram=True))
    expect("341-Г: словарь человека — прежний отказ (339)",
           human.startswith("Вы назвали знак «запятая»"),
           human[:100])
    # Сцена Д: повторный урок — «уже есть».
    again = mind.think(_STAR, state)
    expect("341-Д: повторный урок — уже есть",
           "уже есть" in again, again[:100])
    # Сцена Е: слово живёт между предметами — согласие и отказ.
    second = AppState(ram=True)
    mind.think(_STAR, second)
    joined = mind.think("склей слова миражами: дом кот = дом*кот, "
                        "сад лес = сад*лес", second)
    expect("341-Е: второй предмет, свой знак — учится",
           "НАШЛА её сама поиском" in joined
           and "конвейер слово *" in joined, joined[:100])
    clashed = mind.think("склей слова миражами: дом кот = дом,кот, "
                         "сад лес = сад,лес", second)
    expect("341-Е2: второй предмет, чужой знак — отказ словом",
           "миражами" in clashed and "звёздочка" in clashed
           and "НАШЛА" not in clashed, clashed[:100])
    # Сцена Ж: не-орудное слово — примеры решают, границы v1 живы.
    free = AppState(ram=True)
    one = mind.think("растяни красиво: дом = д*о*м, лес = л*е*с", free)
    two = mind.think("растяни красиво: дом = д,о,м, лес = л,е,с", free)
    expect("341-Ж: не-орудное слово — молчаливое переучивание (v1)",
           "НАШЛА её сама поиском" in one and "сняла" in two
           and free.signwords.entries() == (),
           str(free.signwords.entries()))
    # Сцена З: омоним единицы — карта по словам жива, вывода нет.
    unit_state = AppState(ram=True)
    mapped = mind.think("растяни словами: дом = д*о*м, лес = л*е*с",
                        unit_state)
    expect("341-З: омоним единицы — карта жива, вывода нет",
           "НАШЛА её сама поиском" in mapped
           and "карта слово конвейер символ *" in mapped
           and unit_state.signwords.entries() == (),
           str(unit_state.signwords.entries()))


def store() -> None:
    """Склад SignWords: пары, дубли, стабильность смысла, файл."""
    ram = signwords.SignWords()
    expect("341-склад: новая пара — True и в списке",
           ram.learn("мираж", "*") and ram.entries() == (("мираж", "*"),),
           str(ram.entries()))
    expect("341-склад: дубль пары — тишина",
           not ram.learn("мираж", "*") and ram.count() == 1,
           str(ram.count()))
    expect("341-склад: тот же корень, другой знак — смысл стабилен",
           not ram.learn("мираж", ",") and ram.entries()
           == (("мираж", "*"),),
           str(ram.entries()))
    expect("341-склад: пустой корень и длинный знак — мимо",
           not ram.learn("", "*") and not ram.learn("мираж", "**"),
           "мусор не учится")
    folder = str(Path(__file__).resolve().parent / "data_probe341_disk")
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = folder
        disk = signwords.SignWords(
            path=Path(folder) / "signwords.json")
        disk.learn("вихр", "/")
        reread = signwords.SignWords(
            path=Path(folder) / "signwords.json")
        expect("341-склад: файл переживает чтение",
               reread.entries() == (("вихр", "/"),),
               str(reread.entries()))
        broken = Path(folder) / "broken.json"
        broken.write_text('{"не список": 1}', encoding="utf-8")
        expect("341-склад: битый файл — молча пуст",
               signwords.SignWords(path=broken).entries() == (),
               "битый формат не роняет словарь")
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def restart() -> None:
    """Перезапуск: выведенное слово переживает рестарт файлом."""
    folder = str(Path(__file__).resolve().parent / "data_probe341_rest")
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = folder
        one = AppState()
        mind.think(_STAR, one)
        two = AppState()
        again = mind.think(_COMMA, two)
        expect("341-перезапуск: слово знака переживает рестарт",
               "миражами" in again and "звёздочка" in again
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
        mind.think(_STAR, state)
        return mind.think(_COMMA, state)

    one = _refusal()
    two = _refusal()
    expect("341-детерминизм: отказ подмены стабилен", one == two,
           one[:100])


def run_all() -> None:
    """Все проверки этапа 341 (вызывается мастерской selfcheck)."""
    unit()
    live()
    store()
    restart()
    determinism()


if __name__ == "__main__":
    run_all()
    sys.exit(0 if not checklib.FAIL else 1)
