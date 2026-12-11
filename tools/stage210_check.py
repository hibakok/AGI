# -*- coding: utf-8 -*-
"""Проверки этапа 210 (спор разрешается естественной речью).

Ревизия 19 (шестьдесят вторая сессия, 11.12.2026 — по коду и живым
пробам): спор фактов умел РОЖДАТЬСЯ (этап 61) и ПОКАЗЫВАТЬСЯ
(dispute_reply), но не умел РАЗРЕШАТЬСЯ речью. Живая арка: «кит это
рыба», «кит это млекопитающее» — спор назван («Какой из них верен?»),
человек отвечает естественно: «неправда что кит это рыба», «кит это
не рыба». Прежние ФАКТИЧЕСКИЕ ответы программы: «неправда что кит
это рыба» — «это не мой вывод, откатывать нечего» (команда отката
съедала фразу до мышления), «кит это не рыба» — НОВЫЙ факт «кит» =
  «не рыба» (спор РОС до трёх сторон), «нет кит это рыба» — мусорный
субъект «нет кит». Единственный выход был «забудь» с точным ключом
памяти — против цели «конец командного обучения».

Что проверяется:

1. РАЗБОР: три дороги отрицания разбираются («неправда что кит это
   рыба», «кит это не рыба», «неправда кит это рыба»); вопросы
   и определения отрицаниями не становятся;
2. РАЗРЕШЕНИЕ (живой оборот): спор закрыт речью — сторона убрана,
   оставшая отвечает знанием, счётчик «споры решены» растёт;
3. ЧУЖИЕ дела не тронуты: «неправда» пустая — прежний откат СВОИХ
   выводов; спор КОМАНДНЫХ фактов речью не решается (ветвь молчит,
   правда команды решается командой); отрицание без спора честно
   зовёт путь нового определения;
4. ОГОВОРИВШИЙСЯ: названная сторона не в споре — программа
   перечисляет спорящие стороны (не молчит и не выдумывает);
5. СПОР С ВЫВОДОМ: сторона-вывод снимается речью (путь отката
   выводов остаётся, но спор Text/Talk/вывод разрешим разговором);
6. ВОЗВРАТ: спор после разрешения рождается снова честно
   («кит это рыба» — обычное выслушивание, не запрет);
7. ЖИВАЯ ПРОГРАММА: настоящий запуск — спор рождан, разрешён
   речью, вопрос отвечает знанием.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from checklib import expect, flat, isolated_data_dir, run_program

from agi.core import disputesolve
from agi.core.state import AppState


def _disputed(state) -> str:
    """Создаёт спор о ките двумя живыми определениями."""
    from agi.console import repl

    repl.turn("кит это рыба", state)
    repl.turn("кит это млекопитающее", state)
    return repl.turn("что такое кит", state)


def check_denial() -> None:
    """Разбор отрицания: три дороги речи, вопросы и определения — нет."""
    expect("разбор: «неправда что кит это рыба»",
           disputesolve.denial("неправда что кит это рыба") == ("кит", "рыба"),
           "стороны не найдены")
    expect("разбор: «кит это не рыба» (частица при значении)",
           disputesolve.denial("кит это не рыба") == ("кит", "рыба"),
           "стороны не найдены")
    expect("разбор: «неправда кит это рыба» (без связки)",
           disputesolve.denial("неправда кит это рыба") == ("кит", "рыба"),
           "стороны не найдены")
    expect("разбор: определение — не отрицание",
           disputesolve.denial("кит это рыба") is None,
           "определение спутано с отрицанием")
    expect("разбор: вопрос — не отрицание",
           disputesolve.denial("что такое кит") is None,
           "вопрос спутан с отрицанием")
    expect("разбор: мусор без тройки — None",
           disputesolve.denial("неправда") is None,
           "пустое отрицание спутано со стороной")


def check_resolution() -> None:
    """Спор закрыт речью: сторона убрана, оставшая отвечает знанием."""
    from agi.console import repl

    state = AppState(ram=True)
    dispute = _disputed(state)
    expect("спор жив перед разрешением",
           "Мои факты спорят" in dispute, dispute)
    resolved = repl.turn("неправда что кит это рыба", state)
    expect("разрешение: спор закрыт речью",
           "Спор закрыт" in resolved and "не «рыба»" in resolved.lower()
           or "НЕ «рыба»" in resolved, resolved)
    after = repl.turn("что такое кит", state)
    expect("разрешение: вопрос отвечает знанием (спора нет)",
           "Мои факты спорят" not in after
           and "млекопитающее" in after, after)
    expect("разрешение: счётчик «споры решены» вырос",
           state.counters.value("споры решены") >= 1,
           str(state.counters.value("споры решены")))
    # Дорога частицы: «кит это не рыба» — тот же исход.
    state2 = AppState(ram=True)
    _disputed(state2)
    resolved2 = repl.turn("кит это не рыба", state2)
    expect("разрешение: частица «не» при значении закрывает спор",
           "Спор закрыт" in resolved2, resolved2)
    after2 = repl.turn("что такое кит", state2)
    expect("разрешение: частица — вопрос отвечает знанием",
           "Мои факты спорят" not in after2
           and "млекопитающее" in after2, after2)


def check_boundaries() -> None:
    """Границы честности: командные споры и чужие дела не трогаются."""
    from agi.console import commands, repl

    state = AppState(ram=True)
    # Пустая «неправда» — прежний откат СВОИХ выводов (команда жива):
    answer = commands.try_handle("неправда", state)
    expect("граница: пустая «неправда» — прежняя команда отката",
           answer is not None and "мой вывод" in answer, str(answer))
    # Спор КОМАНДНЫХ фактов речью не решается: ветвь молчит,
    # правда команды — командой.
    from agi.core import factkind, triples

    triples.set_triple(state.memory, "париж", "франция", factkind.FACT)
    triples.set_triple(state.memory, "париж", "город", factkind.FACT)
    solved = disputesolve.reply("париж это не город", state)
    expect("граница: спор командных фактов речью не решается",
           solved is None, str(solved))
    # Отрицание без спора — честная подсказка пути определения:
    state2 = AppState(ram=True)
    triples.set_triple(state2.memory, "море", "синее", factkind.TEXT)
    alone = disputesolve.reply("море это не синее", state2)
    expect("граница: отрицание без спора зовёт новое определение",
           alone is not None and "Спора" in alone[0], str(alone))
    # Оговорившийся: стороны нет в споре — перечисление, не молчание:
    state3 = AppState(ram=True)
    _disputed(state3)
    missed = repl.turn("неправда что кит это дерево", state3)
    expect("оговорка: чужой стороне — перечисление спора",
           "Спорю я вот чем" in missed, missed)
    # Возврат: спор рождается снова честно (не запрет):
    state4 = AppState(ram=True)
    _disputed(state4)
    repl.turn("кит это не рыба", state4)
    returned = repl.turn("кит это рыба", state4)
    expect("возврат: определение после разрешения — обычное знание",
           "Услышал и запомнил" in returned or "Вы сказали" in returned,
           returned)


def check_inference_side() -> None:
    """Спор со стороной-выводом: речью снимается и разговорная, и вывод."""
    from agi.console import repl

    state = AppState(ram=True)
    # Вывод: список с лондоном + три города-соседа (этап 49).
    for one in ("москва это город", "париж это город", "берлин это город"):
        repl.turn(one, state)
    repl.turn("города это москва париж берлин лондон", state)
    repl.turn("что такое лондон", state)  # вывод вписан
    dispute = repl.turn("лондон это деревня", state)  # спор: вывод + разговор
    expect("спор с выводом жив", "Мои факты спорят" in dispute, dispute)
    solved = repl.turn("лондон это не деревня", state)
    expect("спор с выводом: разговорная сторона снята речью",
           "Спор закрыт" in solved, solved)
    after = repl.turn("что такое лондон", state)
    expect("спор с выводом: вывод остался знанием",
           "Я вывел это сам" in after and "деревня" not in after, after)
    # Снятие ВЫВОДА речью (роль отката, но через спор):
    state2 = AppState(ram=True)
    for one in ("москва это город", "париж это город", "берлин это город"):
        repl.turn(one, state2)
    repl.turn("города это москва париж берлин лондон", state2)
    repl.turn("что такое лондон", state2)   # вывод вписан
    repl.turn("лондон это деревня", state2)  # спор
    solved2 = repl.turn("лондон это не город", state2)  # снимаем ВЫВОД
    expect("спор с выводом: сторона-вывод снимается речью",
           "Спор закрыт" in solved2, solved2)
    after2 = repl.turn("что такое лондон", state2)
    expect("спор с выводом: вывода больше нет в ответе",
           "Я вывел это сам" not in after2, after2)


def check_live_program() -> None:
    """Живая программа: спор рождан, разрешён речью, знание отвечает."""
    folder = Path(isolated_data_dir())
    try:
        first = run_program(
            "кит это рыба\n"
            "кит это млекопитающее\n"
            "неправда что кит это рыба\n"
            "что такое кит\n"
            "выход\n")
        flat_out = flat(first.stdout)
        expect("живая: спор разрешён речью",
               "Спор закрыт" in flat_out, flat_out[-400:])
        expect("живая: вопрос после разрешения отвечает знанием",
               flat_out.count("Мои факты спорят") == 1
               and "млекопитающее" in flat_out, flat_out[-400:])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        os.environ.pop("AGI_DATA", None)


def check_order_before_dispute() -> None:
    """Этап 211: отрицание ДО спора и в пустой памяти — без мусора.

    Живая находка ревизии 20: прежняя проверка этапа 210 создавала
    спор ПЕРЕД отрицанием — и дыра «отрицание пришло раньше спора»
    не ловилась вовсе. Пробы здесь (каждая — до правки падением,
    проверено по коду): «неправда что кит это рыба» при пустой
    памяти писала МУСОР «неправда что кит» = «рыба» (выслушивание
    не знает слов отрицания — «неправда что кит» законный субъект),
    «нет кит это рыба» — мусор «нет кит» = «рыба» (заполнитель
    не в FILLERS). После правки: ветвь отвечает на любое отрицание
    с разобранной тройкой — мусор не пишется ни при каком порядке.
    """
    from agi.console import repl

    # 1. Отрицание в ПУСТОЙ памяти: «так я не говорила», без записи.
    state = AppState(ram=True)
    answer = repl.turn("неправда что кит это рыба", state)
    expect("порядок: отрицание в пустой памяти — без мусора",
           "не говорила" in answer
           and not [k for k, _ in state.memory.items()],
           answer)
    # 2. «нет»-дорога в пустой памяти — тот же исход, без «нет кит».
    state2 = AppState(ram=True)
    answer2 = repl.turn("нет кит это рыба", state2)
    expect("порядок: «нет»-отрицание в пустой памяти — без мусора",
           "не говорила" in answer2
           and not [k for k, _ in state2.memory.items()],
           answer2)
    # 3. Отрицание ДО спора (знание одно): честная подсказка правки,
    # не удаление и не мусорная запись.
    state3 = AppState(ram=True)
    repl.turn("кит это рыба", state3)
    answer3 = repl.turn("неправда что кит это рыба", state3)
    expect("порядок: отрицание при одном знании — подсказка правки",
           "Спора" in answer3 and "новым определением" in answer3,
           answer3)
    expect("порядок: знание при отрицании не удалено",
           state3.memory.get_fact("кит это рыба") is not None,
           str(state3.memory.items()))
    # 4. «нет»-дорога ДО спора: спор не родился — подсказка правки.
    state4 = AppState(ram=True)
    repl.turn("кит это рыба", state4)
    answer4 = repl.turn("нет кит это рыба", state4)
    expect("порядок: «нет»-отрицание при одном знании — подсказка",
           "Спора" in answer4 and "новым определением" in answer4,
           answer4)
    # 5. Заполнители-поправки («но», «просто») — определения, не мусор:
    # «но кит это рыба» = определение «кит это рыба», субъекта «но кит»
    # в памяти нет.
    state5 = AppState(ram=True)
    answer5 = repl.turn("но кит это рыба", state5)
    expect("порядок: «но»-голова — определение, не мусор",
           "Услышал и запомнил: «кит»" in answer5
           and state5.memory.get_fact("кит это рыба") is not None
           and state5.memory.get_fact("но кит это рыба") is None,
           answer5)
    # 6. Живой порядок из пробы ревизии: спор, «нет»-ответ, спор закрыт.
    state6 = AppState(ram=True)
    repl.turn("кит это рыба", state6)
    repl.turn("кит это млекопитающее", state6)
    answer6 = repl.turn("нет кит это рыба", state6)
    expect("порядок: «нет» закрывает живой спор",
           "Спор закрыт" in answer6, answer6)
    after6 = repl.turn("что такое кит", state6)
    expect("порядок: после «нет»-разрешения — знание без спора",
           "Мои факты спорят" not in after6
           and "млекопитающее" in after6, after6)


def run_all() -> None:
    """Прогоняет проверки этапа 210 + 211 (спор разрешается речью)."""
    check_denial()
    check_resolution()
    check_boundaries()
    check_inference_side()
    check_live_program()
    check_order_before_dispute()
