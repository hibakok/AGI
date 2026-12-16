# -*- coding: utf-8 -*-
"""Проверки этапа 291 (0.282.0): ВИД ПО КОМАНДЕ + ПЕРЕДАЧА КОМАНДНОГО ПУТИ.

Шаг 6 столпа «Поглощение без заминок» (docs/части/
Глобальные_планы_10.md; живая проба ДО кода — tools/
probe291_before.py, сцены А–В: асимметрия путей, отравленное
семя, чужая готовность маршрута, обрезок вопросного узла).
Все проверки — живым оборотом (repl_turn/repl_learn), чистых
вызовов функций нет: этап меняет ПОВЕДЕНИЕ, а не только
кирпичики.

Живой итог этапа: вид команды ГРАНУЛЯРЕН («команда «кто»»,
«команда «умеешь»» — канонические имена реестра), готовый вид
команды ЗАБИРАЕТ работу (13-я «кто» звучит поглощением ЦЕЛИКОМ
с голосом ветви — запятые, точки, скобка, строки), длинная
команда («что ты умеешь», 3309 слов) больше не отравляет чужие
виды (склад/хвост/голос/знак конца — по команде), маршрут
«что умеешь» ведёт только к РОДНОМУ виду команды умений.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import expect, repl_learn, repl_turn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_granular_kind() -> None:
    """1: вид по команде — кирпичики commandkind."""
    from agi.console import commandkind

    expect("291-вид: «кто» -> «команда «кто»»",
           commandkind.kind("кто") == "команда «кто»",
           commandkind.kind("кто"))
    expect("291-вид: пустое имя — родовой вид «команда»",
           commandkind.kind("") == "команда",
           commandkind.kind(""))
    expect("291-вид: причина команды разбирается в вид",
           commandkind.kind_of_reason("команда «кто» (врождённый оборот)")
           == "команда «кто»",
           str(commandkind.kind_of_reason("команда «кто» (врождённый)")))
    expect("291-вид: причина мышления — не команда (None)",
           commandkind.kind_of_reason("факт из памяти") is None,
           "не None")
    # Каноническое имя: фраза и однословный псевдоним — ОДНА команда
    expect("291-вид: «что ты умеешь» — канон «умеешь»",
           commandkind.command_name("что ты умеешь") == "умеешь",
           str(commandkind.command_name("что ты умеешь")))
    expect("291-вид: псевдоним «умеешь» — тот же канон",
           commandkind.command_name("умеешь") == "умеешь",
           str(commandkind.command_name("умеешь")))
    expect("291-вид: «skills» — тот же канон (псевдонимы не рвут вид)",
           commandkind.command_name("skills") == "умеешь",
           str(commandkind.command_name("skills")))
    expect("291-вид: «кто» — канон «кто»",
           commandkind.command_name("кто") == "кто",
           str(commandkind.command_name("кто")))
    expect("291-вид: не команда — None",
           commandkind.command_name("привет как дела") is None,
           "не None")
    # answerkind узнаёт гранулярный вид из причины
    from agi.core import answerkind

    expect("291-вид: answerkind видит «команда «кто»»",
           answerkind.kind("команда «кто»") == "команда «кто»",
           answerkind.kind("команда «кто»"))
    expect("291-вид: старая причина без имени — родовой вид",
           answerkind.kind("команда время") == "команда",
           answerkind.kind("команда время"))


def check_transfer() -> None:
    """2: СЦЕНА А — готовый вид команды забирает работу."""
    from agi.core import identity

    state = _fresh()
    for _ in range(12):
        repl_turn("кто", state)
    expect("291-передача: вид «команда «кто»» готов за 12 встреч",
           state.twin.ready("команда «кто»"),
           str(state.twin.rows().get("команда «кто»")))
    thirteenth = repl_turn("кто", state)
    branch = identity.about()
    expect("291-передача: 13-я «кто» — ПОГЛОЩЕНИЕ (не текст ветви)",
           thirteenth != branch
           and state.last_reason.startswith("поглощение порождением"),
           state.last_reason[:50])
    # Голос ветви в поглощении: знаки версии и строка живут
    expect("291-передача: поглощённый «кто» несёт голос (запятая)",
           "," in thirteenth and "." in thirteenth,
           thirteenth[:60])
    expect("291-передача: поглощённый «кто» несёт строки ветви",
           len(thirteenth.splitlines()) == len(branch.splitlines()),
           "{} строк из {}".format(len(thirteenth.splitlines()),
                                   len(branch.splitlines())))


def check_no_poisoning() -> None:
    """3: СЦЕНА Б — длинная команда не отравляет чужие виды."""
    state = _fresh()
    for _ in range(8):
        repl_turn("кто", state)
    expect("291-изоляция: вид «кто» готов до длинной команды",
           state.twin.ready("команда «кто»"),
           str(state.twin.rows().get("команда «кто»")))
    repl_turn("что ты умеешь", state)
    row_who = state.twin.rows().get("команда «кто»") or {}
    expect("291-изоляция: склад «кто» не тронут чужой длинной",
           row_who.get("totals", 0) == 8, str(row_who))
    expect("291-изоляция: вид «кто» жив после длинной команды",
           state.twin.ready("команда «кто»"), str(row_who))
    tail = state.twin.tail("команда «кто»")
    expect("291-изоляция: семя «кто» — хвост СВОЕЙ команды",
           any(word.startswith("отв:конец:команда «кто»")
               for word in tail), str(tail[-2:]))
    # Длинная команда — свой вид, честные промахи
    row_skills = state.twin.rows().get("команда «умеешь»") or {}
    expect("291-изоляция: длинная команда живёт СВОИМ видом",
           row_skills.get("totals", 0) == 1
           and row_skills.get("seqs", 0) == 0, str(row_skills))
    # Проход от семени «кто» по-прежнему завершается знаком конца
    from agi.core import absorbtwin, twinwalk

    state.embed.own.asked("кто")
    walked, complete = twinwalk.walk_state(
        state.embed, absorbtwin._seed(state, "команда «кто»"),
        state.embed.own.ask_words())
    expect("291-изоляция: проход от семени «кто» завершён",
           complete and len(walked) >= 40,
           "({} слов, {})".format(len(walked), complete))


def check_route_native() -> None:
    """4: СЦЕНА В — маршрут ведёт к РОДНОМУ виду команды."""
    from agi.core import routekind

    state = _fresh()
    for _ in range(12):
        repl_turn("кто", state)
    # Спрос «умеешь» пишет ключ, но вид «команда «умеешь»» НЕ готов:
    # маршрут обязан молчать — готовность «кто» ЧУЖАЯ для этого ключа
    repl_turn("умеешь", state)
    expect("291-маршрут: чужая готовность («кто») маршрут НЕ открывает",
           routekind.routed_kind("что умеешь", state) is None,
           str(routekind.routed_kind("что умеешь", state)))
    reply = repl_turn("что умеешь", state)
    expect("291-маршрут: «что умеешь» — запасной (не обрезок)",
           reply.startswith("Мне пока нечего ответить"),
           reply[:50])
    # Короткая детерминированная команда умений НЕ существует (длинный
    # список за потолком) — маршрут честно молчит; проверим границу
    # другим готовым видом: «кто» готов, спрос «кто ты умеешь»? Нет —
    # маршрут слушает только слова СПОРОСА о способностях (умеешь/
    # можешь), «кто» — не спрос о способностях: маршрут не ходит
    # к виду «кто» вовсе (защита жива)
    expect("291-маршрут: «кто ты» — не спрос о способностях",
           routekind.routed_kind("кто ты", state) is None,
           "не None")


def check_skills_own_kind() -> None:
    """5: длинная команда — свой вид, честные промахи, обрезок не звучит."""
    state = _fresh()
    for _ in range(8):
        reply = repl_turn("что ты умеешь", state)
    row = state.twin.rows().get("команда «умеешь»") or {}
    expect("291-умения: вид «команда «умеешь»» копит встречи",
           row.get("totals", 0) >= 8, str(row))
    expect("291-умения: длинный ответ — честные промахи (не готов)",
           row.get("seqs", 0) == 0
           and not state.twin.ready("команда «умеешь»"), str(row))
    from agi.core import identity

    branch = identity.skills_text()
    expect("291-умения: список умений отвечает ветвью ЦЕЛИКОМ",
           len(reply.splitlines()) == len(branch.splitlines()),
           "{} строк".format(len(reply.splitlines())))


def check_time_voice() -> None:
    """6: короткая детерминированная команда поглощается с голосом.

    «время» — НЕдетерминированный ответ (секунды меняются: сверка
    по корням честно проваливается) — проверка идёт командой
    «правила» (детерминированный короткий ответ, живой замер
    этапа: 12/13 за 13 встреч, порог математического минимума).
    """
    state = _fresh()
    for _ in range(13):
        repl_turn("правила", state)
    expect("291-правила: вид «команда «правила»» готов",
           state.twin.ready("команда «правила»"),
           str(state.twin.rows().get("команда «правила»")))
    reply = repl_turn("правила", state)
    expect("291-правила: 14-я встреча — поглощение",
           state.last_reason.startswith("поглощение порождением"),
           state.last_reason[:50])
    expect("291-правила: поглощение несёт голос (двоеточие и точка)",
           ":" in reply and reply.rstrip().endswith("."),
           repr(reply))
    # «время» — честная граница: секунды меняются, сверка по корням
    # проваливается, работа остаётся за ветвью (не выдумка)
    state2 = _fresh()
    for _ in range(6):
        repl_turn("время", state2)
    reply2 = repl_turn("время", state2)
    expect("291-время: недетерминированный ответ — за ветвью",
           state2.last_reason.startswith("команда"),
           state2.last_reason[:40])


def check_thinking_alive() -> None:
    """7: контроль — поглощение мышления и приветствие живы."""
    state = _fresh()
    for _ in range(7):
        repl_turn("привет", state)
    reply = repl_turn("привет", state)
    expect("291-контроль: 8-е приветствие — поглощение СО ЗНАКАМИ",
           reply == "здравствуй! агни. чем могу помочь?",
           repr(reply))
    state2 = _fresh()
    repl_learn("мурена — хищная рыба", state2)
    repl_learn("мурена живёт в тёплых морях", state2)
    taken = False
    for _ in range(8):
        reply, reason, _ = repl_learn("что ты знаешь о мурене", state2)
        if "погло" in reason:
            taken = True
            break
    expect("291-контроль: сводка поглощается как прежде",
           taken, "не поглощена за 8 встреч")


def run_all() -> None:
    """Все проверки этапа одной функцией (регистрация в stages.py)."""
    check_granular_kind()
    check_transfer()
    check_no_poisoning()
    check_route_native()
    check_skills_own_kind()
    check_time_voice()
    check_thinking_alive()


if __name__ == "__main__":
    run_all()
