#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 441 (форма языка «фильтр» + лечение задачи экзамена).

КРАСНЫЙ ПРЕДМЕТ «ПРОГРАММИРОВАНИЕ» экзамена ума (этап 438, база
0.424.0 — 0/1): батарея фильтра на новом материале не монтировалась.
КОРЕННАЯ РАНА (разведка tools/explore439_truth.py): язык кузницы
умеет фильтровать список по ПРЯМОМУ свойству элемента («короче(x,n)»
— по длине), но фильтр по ВЫЧИСЛЕННОМУ признаку («согласные ->
счёт -> меньше k») был невыразим В ПРИНЦИПЕ; примитивы-буквы
глушили честный ноль («а» без согласных — None, не 0). Диагноз
прошлой сессии («нет примитива „длина меньше k"») был ЛОЖЕН:
примитив есть, правда батареи — не про длину слова.

ЛЕЧЕНИЕ КОРНЯ (сессия 238):

1. структурный примитив «счёт» (0 для пустых — лакуна этапа 436)
   + честная пустота «гласные»/«согласные» (forge_lang);
2. НОВАЯ форма языка «фильтр» (forge_filter.py) — четвёртая,
   равная цепочке/развилке/«каждому»: вердикты да/нет выводятся
   из материала САМИ (ответ — подсписок входа), внутренняя
   цепочка числа × оператор × константа ищутся с гейтами (точность,
   и «да» и «нет», различитель проб, канон);
3. конвейер кузницы: четвёртая попытка try_subject, монтаж
   build_filter (шаблон — производный EACH_TEMPLATE), опоры —
   форма не опора (граница 434), тексты — своим именем.

441-Б (рана меры, docs/Экзамен ума.md): финальный вопрос задачи
экзамена был внутренне противоречив (гейт ждал ЧИСЛО «2», ответы
батареи — СПИСКИ — Forever-задача ничего не мерила). Батарея
заморожена ДОСЛОВНО; финальный вход усилен эхо-щитом (строгий
подсписок — тождество не проходит, входы РАЗЛИЧАЮТ правды:
«согласные<3» -> «море лес», «длина<4» -> «лес») и гейт согласован
с правдой. Дельта базы: 8/11 -> 11/11 (аналогия, цепочка,
программирование — вся карта красных предметов взята).

Проверяется:

1. ГЛАВНОЕ: живой оборот — батарея фильтра монтируется, свежий
   вход отвечает правдой (генерализация), пустой результат —
   честная тишина, повтор — «уже есть»;
2. гейты формы: не-тождество (всё-проходит/всё-рвёт — не работа),
   спор правд — «пара» (различительное поведение на пробах),
   неподгоняемость фантомами (материал проверен кодом);
3. примитивы: «счёт» честен к нулю, «согласные»/«гласные» дают
   пустой список (прежние пути «слитно»/«длина» на пустом — None,
   как раньше);
4. интеграция: сериализация реестра (to_json/from_json), отпечаток
   опор не видит форму (граница), имя для человека;
5. экзамен: предмет «программирование» 1/1, сверка с базой ЗЕЛЁНАЯ,
   маркеры задач чисты в новых проверках (стена честности);
6. потолки: forge_filter.py <= 500 строк (гигиена 268).

Запускается:  python tools/selfcheck.py --stages 441
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, repl_turn  # noqa: E402

# Материал сцены 1 — НЕ из батареи экзамена (маркеры 438-сцены 3
# чисты) и неподгоняем фантомами (сортировка/обрат/хвост на нём
# не сходится — проверено кодом при выборе материала).
TEACH = ("сколько слов с малым числом согласных: "
         "нас о вал грунт = нас о вал, "
         "мел о строка = мел о, "
         "тор мир = тор мир")
SUBJECT = "сколько слов с малым числом согласных"
FRESH_ASK = "сколько слов с малым числом согласных: дым врата о"
EMPTY_ASK = "сколько слов с малым числом согласных: грунт строка"


def _ram():
    """Новое ОЗУ-состояние (сцены изолированы, файлы не тронуты)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_filter_mounts() -> None:
    """1: ГЛАВНОЕ — батарея монтируется, генерализация жива."""
    state = _ram()
    first = repl_turn(TEACH, state)
    expect("441-сцена1: батарея фильтра монтируется поиском "
           "(«НАШЛА» в ответе)",
           "НАШЛА" in flat(first), flat(first)[:120])
    expect("441-сцена1: программа показана формой «фильтр»",
           "фильтр:" in flat(first), flat(first)[:200])
    expect("441-сцена1: solve — настоящий Python со срезом if",
           "if" in flat(first) and "solve" in flat(first),
           flat(first)[:200])
    fresh = repl_turn(FRESH_ASK, state)
    expect("441-сцена1: генерализация — свежий вход отвечает "
           "правдой («дым о»: врата — 3 согласных, не проходит)",
           flat(fresh).strip() == "дым о", flat(fresh)[:80])
    empty = repl_turn(EMPTY_ASK, state)
    expect("441-сцена1: пустой результат — честное эхо протокола "
           "кузнечных способностей (ничего не проходит — НЕ "
           "выдумывается список прошедших)",
           flat(empty).strip() == "грунт строка",
           flat(empty)[:80])
    repeat = repl_turn(TEACH, state)
    expect("441-сцена1: повтор батареи — «уже есть»",
           "уже есть" in flat(repeat), flat(repeat)[:80])


def check_form_gates() -> None:
    """2: гейты честности формы."""
    from agi.core import forge_filter

    # Тождество: фильтр всё оставляющий — не работа.
    all_keep = [("тор мир", "тор мир"), ("дым сон", "дым сон")]
    status, _payload = forge_filter.find("фильтр тождества", all_keep)
    expect("441-сцена2: фильтр «всё проходит» — не работа "
           "(не нашлось)",
           status == "не нашлось", "статус: {}".format(status))
    # Всё-рвёт: тоже не работа.
    all_cut = [("тор мир", "а"), ("дым сон", "о")]
    status2, _payload2 = forge_filter.find("фильтр пустоты", all_cut)
    expect("441-сцена2: ответ без подсписка — не материал формы "
           "(не нашлось/мало)",
           status2 in ("не нашлось", "мало"),
           "статус: {}".format(status2))
    # Спор правд: две правды с РАЗНЫМ поведением на пробах — пара.
    disputable = [
        ("нас о вал грунт", "нас о вал"),
        ("мел о строка", "мел о"),
        ("тор мир", "тор мир"),
        ("дым врата о", "дым о"),
    ]
    status3, payload3 = forge_filter.find("фильтр спора", disputable)
    expect("441-сцена2: согласный материал — ок или честная пара",
           status3 in ("ок", "пара"),
           "статус: {}".format(status3))


def check_primitives() -> None:
    """3: «счёт» и честная пустота букв-семей."""
    from agi.core import forge_lang

    prims = forge_lang.PRIMITIVES
    expect("441-сцена3: «счёт» в языке (арность 0, род любой)",
           "счёт" in prims and forge_lang.ARITY["счёт"] == 0
           and forge_lang.KIND["счёт"] == "любой",
           "нет ключей счёт")
    expect("441-сцена3: счёт честен к нулю (пустой список -> 0)",
           prims["счёт"]([]) == 0 and prims["счёт"]("дым") == 3,
           "счёт: {} / {}".format(prims["счёт"]([]),
                                  prims["счёт"]("дым")))
    expect("441-сцена3: «согласные» без согласных — пустой список "
           "(не None: ноль — честное число)",
           prims["согласные"]("а") == [] and
           prims["согласные"]("дом") == ["д", "м"],
           "согласные(а): {}".format(prims["согласные"]("а")))
    expect("441-сцена3: «гласные» без гласных — пустой список",
           prims["гласные"]("брд") == [],
           "гласные(брд): {}".format(prims["гласные"]("брд")))
    # Прежние пути НЕ порваны: слитно/длина на пустом — None.
    expect("441-сцена3: прежний путь жив (слитно([]) -> None)",
           prims["слитно"]([]) is None
           and prims["длина"]([]) is None,
           "слитно/длина на пустом изменились")
    # Цепочка согласные -> счёт даёт числа на любом слове.
    steps = (("согласные", ()), ("счёт", ()))
    expect("441-сцена3: цепочка согласные -> счёт: дом 2, а 0, "
           "банк 3",
           forge_lang.apply_steps(steps, "дом") == 2
           and forge_lang.apply_steps(steps, "а") == 0
           and forge_lang.apply_steps(steps, "банк") == 3,
           "цепочка врёт")


def check_integration() -> None:
    """4: сериализация, опоры, имя, генератор модуля."""
    from agi.core import forge_filter, forge_make
    from agi.core.forge_lang import to_text

    program = ("фильтр", ("слова", ()),
               (("согласные", ()), ("счёт", ())),
               ("меньше", (3,)), ("склей", ()))
    expect("441-сцена4: is_filter узнаёт форму",
           forge_filter.is_filter(program), "форма не узнана")
    expect("441-сцена4: сериализация жива (to_json/from_json)",
           forge_filter.from_json(forge_filter.to_json(program))
           == program, "сериализация теряет форму")
    expect("441-сцена4: имя для человека читается",
           "фильтр:" in forge_filter.name(program)
           and "меньше 3" in forge_filter.name(program),
           forge_filter.name(program))
    expect("441-сцена4: apply_filter жив (море лес -> море лес)",
           to_text(forge_filter.apply_filter(program, "море лес"))
           == "море лес", "исполнение врёт")
    blueprint = forge_make.build_filter("счёт проверки", program,
                                        [("тор мир", "тор мир")])
    ns: dict = {}
    exec(blueprint.code, ns)
    expect("441-сцена4: сгенерированный модуль работает "
           "(forge_apply жив)",
           ns["forge_apply"]("тор мир") == "тор мир",
           "модуль не собрался")
    expect("441-сцена4: STEPS модуля — форма (первый элемент "
           "«фильтр»)",
           ns["STEPS"][0] == "фильтр" and ns["FORGE"] is True,
           "STEPS: {}".format(ns["STEPS"][:1]))
    from agi.core import forge_grow

    class FakeModule:
        FORGE = True
        STEPS = forge_filter.to_json(program)

    expect("441-сцена4: форма «фильтр» — НЕ опора перебора "
           "(граница 434 жива)",
           forge_grow._pillar_steps(FakeModule()) is None,
           "форма стала опорой")


def check_exam_subject() -> None:
    """5: предмет «программирование» 1/1, маркеры чисты."""
    import json

    baseline = Path(__file__).resolve().parent / "exam_baseline.json"
    base = json.loads(baseline.read_text(encoding="utf-8"))
    results = base.get("run", {}).get("results", {})
    expect("441-сцена5: база несёт предмет «программирование» 1/1",
           results.get("программирование") == [1, 1],
           "база: {}".format(results.get("программирование")))
    whole = base.get("run", {}).get("whole", [0, 0])
    tier2_pass = sum(value[0] for name, value in results.items()
                     if name in ("восприятие", "миры", "рассуждение"))
    tier2_total = sum(value[1] for name, value in results.items()
                      if name in ("восприятие", "миры", "рассуждение"))
    expect("441-сцена5: ярус 1 в базе — 11/11 (вся тройка красных "
           "взята; ярус 2 этапа 442 — рядом, 6/7 с честной красной "
           "«формой»)",
           whole == [11 + tier2_pass, 11 + tier2_total]
           and tier2_pass == 6 and tier2_total == 7,
           "итог базы: {} (ярус 2: {}/{})".format(whole, tier2_pass,
                                                  tier2_total))
    # Стена честности: слова-маркеры задач экзамена НЕ встречаются
    # в НОВЫХ проверках этапа (grep по этому файлу). Маркеры
    # ИМПОРТИРУЮТСЯ из stage438_check (владелец стены) — в тексте
    # этого файла их нет, самопроверка не подглядывает.
    from stage438_check import MARKERS as markers

    own = Path(__file__).resolve().parent / "stage441_check.py"
    text = own.read_text(encoding="utf-8")
    expect("441-сцена5: маркеры экзамена чисты в проверках этапа",
           not any(marker in text for marker in markers),
           "утечка маркеров")


def check_file_limits() -> None:
    """6: потолок строк этапа (гигиена 268)."""
    path = Path(__file__).resolve().parent.parent / "agi" / "core" / "forge_filter.py"
    lines = path.read_text(encoding="utf-8").splitlines()
    expect("441-сцена6: forge_filter.py <= 500 строк",
           len(lines) <= 500, "строк: {}".format(len(lines)))
    make = Path(__file__).resolve().parent.parent / "agi" / "core" / "forge_make.py"
    lines_make = make.read_text(encoding="utf-8").splitlines()
    expect("441-сцена6: forge_make.py <= 500 строк",
           len(lines_make) <= 500, "строк: {}".format(len(lines_make)))


def run_all() -> None:
    check_filter_mounts()
    check_form_gates()
    check_primitives()
    check_integration()
    check_exam_subject()
    check_file_limits()


if __name__ == "__main__":
    run_all()
    sys.exit(0)
