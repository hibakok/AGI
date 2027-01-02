"""Общая библиотека мастерской: регистрация проверок и запуск программы.

Маленькие кирпичики, которыми пользуются все проверки (tools/selfcheck.py,
tools/e2e.py): счётчики пройденного/упавшего, печать строки [ OK ] / [FAIL],
запуск «python -m agi» с текстом на входе и изолированная папка данных.
Папка tools/ — мастерская ИИ, не часть программы: код из agi/ её не читает.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Корень репозитория — папка над tools/ (нужен для импорта пакета agi).
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PASS = []
FAIL = []


def expect(name: str, condition: bool, detail: str = "") -> None:
    """Регистрирует одну проверку и печатает строку [ OK ] / [FAIL]."""
    mark = "[ OK ]" if condition else "[FAIL]"
    line = mark + " " + name
    if detail:
        line += " — " + detail
    print(line)
    (PASS if condition else FAIL).append(name)


def run_program(stdin_text: str):
    """Запускает «python -m agi», подаёт текст на вход, ждёт окончания.

    Возвращает CompletedProcess (stdout/stderr уже прочитаны). Используют
    сквозные проверки (tools/e2e.py) и проверка интерфейса: программа
    запускается по-настоящему, как это делает пользователь.
    """
    env = dict(os.environ, PYTHONIOENCODING="utf-8", AGI_STREAM_TINY="1", AGI_PRACTICE="0", AGI_LIFE="0")   # сессия 301: сквозные запуски не играют серию миров (−3 с на запуск); этап 564 — не порождают процесс жизни
    return subprocess.run(
        [sys.executable, "-m", "agi"],
        input=stdin_text,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT),
        env=env,
        timeout=30,
    )


def flat(text: str) -> str:
    """Схлопывает переносы строк в пробелы (баннер переносит строки).

    Кирпичик этапа 94: длинные строки баннера (закономерности, ценный
    пробел) переносятся по словам (ui.BANNER_WIDTH), и подстрока
    «берлин это столица» может оказаться разорванной переносом.
    Проверка содержания не должна зависеть от вёрстки: flat(text)
    даёт текст одной строкой с одинарными пробелами — поиск
    подстроки честен при любой ширине экрана.
    """
    return " ".join(text.split())


def mind_reply(state, phrase: str) -> str:
    """Ответ мышления на фразу (уроки + рефлексы), минуя реестр команд."""
    from agi.core import mind

    return mind.think(phrase, state)


def repl_learn(phrase: str, state) -> tuple:
    """Прогоняет фразу через цикл диалога (как живая реплика) — без консоли.

    Общий кирпичик проверок этапов (tools/stage_check.py, tools/
    stage14_check.py, tools/stage16_check.py): счётчики, мышление,
    запись зоны и подсказки самообучения — всё через кирпичики цикла
    диалога repl.note_gap и repl.note_answer (этап 19: причина,
    уверенность и счётчик качества ответа), чтобы путь живой реплики
    был один на всех. Возвращает (ответ, причина, уверенность).
    """
    from agi.console import repl
    from agi.core import (absorbtwin, anaphora, answerkind, embedspeak,
                          forge_feed, mind)

    state.counters.bump("фразы")
    # Этап 258 (столп «Понимание — данные», анафора): тот же протокол
    # живой реплики (repl.turn) — путь один на всех: местоимение-
    # подлежащее разрешается предметом разговора ДО мышления, подлежа-
    # щее замечается в нить, после мышления причина честно называет,
    # как понято местоимение. Без этого фаззинг, золото и проверки
    # этапов видели бы половину оборота местоименной фразы (прецедент
    # — протокол предсказуемости этапа 256).
    resolved = anaphora.resolve(phrase, state)
    if resolved is not None:
        phrase = resolved[0]
    # Этап 273: note видит и РЕШЕНИЕ оборота — «они»-класс предметом
    # разговора не живёт (нить остаётся на том, кто представил класс);
    # тот же протокол, что у живой реплики (repl.turn).
    anaphora.note(phrase, state, resolved)
    # Этап 233 (столп «Ученик мышления»): исход прошлого ответа читается
    # ДО мышления, ответ учитывается ПОСЛЕ — тот же порядок, что у живой
    # реплики (repl.turn), путь один на всех.
    state.outcome.arrive(phrase)
    # Этап 256 (поглощение ветвей, столп «Единое ядро»): прогноз вида
    # ДО мышления и сверка ПОСЛЕ — тот же протокол, что у живой реплики
    # (repl.turn): путь один на всех, предсказуемость копится и здесь
    # (branchmodel.done учит и меру, и склад поглощения — одно место).
    state.embed.own.asked(phrase)
    selfguess = state.embed.own.foresee()
    branchguess = state.embed.branch.foresee()
    # ЭТАП 454 (живой корм кузницы): тот же протокол, что у живой
    # реплики (repl.turn) — путь один на всех: реплика ДО мышления
    # читается как ответ на ждущий вопрос прошлого оборота, попытка
    # кузницы — ПОСЛЕ ответа, провал вопроса-вычисления пишется
    # ждущим вопросом (note_failure ниже).
    fed = forge_feed.pair(phrase, state)
    version = state.memory.version
    reply, reason, confidence = mind.think_with_source(phrase, state)
    if resolved is not None:
        reason += anaphora.reason_note(resolved[1], resolved[2])
    state.outcome.note(phrase, answerkind.kind(reason),
                       embedspeak.carried(reply))
    # Этап 275 (столп «Поглощение порождением», шаг 1 — двойник
    # ветви): та же точка живого оборота, что в repl.turn (путь
    # один на всех) — тихая сверка порождения с ответом ветви
    # ДО учёбы ответа (анти-самоэхо этапа 200). Этап 280: семя
    # прохода — хвост ВИДА из склада двойника (семейство хвостов).
    kind = answerkind.kind(reason)
    absorbtwin.note(state, kind, reply)
    # Этап 289 (шаг 4 столпа «Поглощение без заминок»): голос ветви
    # пишется ДО замены поглощением — тот же порядок, что в живой
    # реплике (repl.turn): источник происхождения знаков — ветвь.
    absorbtwin.note_voice(state, kind, reply)
    # Этап 277 (шаг 3 — ПЕРВОЕ ПОГЛОЩЕНИЕ): та же замена, что
    # в repl.turn (путь один на всех) — готовый вид отвечает
    # порождением ЦЕЛИКОМ, ветвь — фолбэк тупика. Этап 279 —
    # ворота поглощения: работа берётся только ответом, который
    # проход воспроизводит ЦЕЛИКОМ (reply — параметр, как
    # в живой реплике). Этап 280: причина ВЕТВИ хранится до замены —
    # поглощение меняет текст, но не эпистемический статус ответа
    # (запасной ответ остаётся «без ответа», зона жива).
    branch_reason = reason
    taken = absorbtwin.taken(state, kind, reply)
    if taken is not None:
        reply, reason, confidence = taken
    state.embed.own.done(reply, selfguess, kind)
    state.embed.branch.done(reason, branchguess)
    # Этап 278 (хвост переживает перезапуск): тот же кирпичик живого
    # оборота (repl.turn) — хвост настоящего ответа перенимается
    # складом двойника ПОСЛЕ ownmodel.done (путь один на всех).
    # Этап 280: хвост пишется своему виду (семейство хвостов).
    absorbtwin.note_tail(state, kind)
    if mind.no_answer(branch_reason):
        reply = repl.note_gap(phrase, reply, branch_reason, state)
    # ЭТАП 471 (живые двери кузницы): тот же шов, что у живой
    # реплики repl.turn — провал и честного «не умею» (teachable
    # причины «не-умение:») ждёт правку человека кормом; ворота
    # решает сам мост (teachable внутри note_failure).
    forge_feed.note_failure(phrase, branch_reason, state)
    # Этап 69 (ступень R5 — взятие): знание из потока закрывает слепые
    # зоны — тот же кирпичик цикла диалога, что и в живой реплике
    # (внутри — и сверка урока этапа 235: путь живой реплики один).
    reply = repl.close_gained(version, reply, phrase, state)
    # ЭТАП 454: пара записана и достигла минимума примеров — та же
    # петля кузницы самим диалогом (текст петли дописывается к
    # обороту, как у живой реплики repl.turn).
    if fed:
        grown = forge_feed.attempt(state)
        if grown:
            reply = reply + "\n" + grown
    # ЭТАП 463 (самоучитель): самопара ветви самоответа — попытка
    # кузницы той же точкой оборота, что живая правка (путь живой
    # реплики один на всех: repl.turn и проверки зовут одно).
    elif state.forgefeed.selftaught():
        grown = forge_feed.attempt(state)
        if grown:
            reply = reply + "\n" + grown
    # Этап 475 (Поток): тот же шов учёбы оборота, что в живой реплике
    # (repl.turn) — путь один на всех.
    from agi.core import streammind
    from agi.console import ui

    streammind.learn_turn(phrase, ui.plain(reply), state)
    repl.note_answer(reason, confidence, state)
    return reply, reason, confidence


def repl_turn(text: str, state) -> str:
    """Живой оборот диалога одной репликой (этап 132, страховка R19).

    Настоящий путь реплики — agi/console/repl.turn (команда → мышление
    → слепые зоны → закрытия → подсказки → фоновый опрос), не его копия:
    фаззинг (tools/fuzz.py) и золотые диалоги (tools/golden.py) гоняют
    ровно то, что крутит живой диалог (прецедент — note_gap/note_answer:
    путь живой реплики один на всех). «выход» — тоже реплика: отвечает
    строкой «выход», цикла в мастерской нет.
    """
    from agi.console import commands, repl

    reply = repl.turn(text, state)
    if reply is commands.EXIT_REPLY:
        return "выход"
    return reply


def isolated_data_dir() -> str:
    """Временная папка данных, чтобы проверка не трогала данные пользователя.

    Переменная AGI_DATA направляет туда и программу, и её проверки
    (см. agi/system/paths.py). Вызывающий сам убирает папку после работы.
    """
    folder = tempfile.mkdtemp(prefix="agi_selfcheck_")
    os.environ["AGI_DATA"] = folder
    return folder


# ЭТАП 375 (тихая зелёная ложь счётчика; живая проба ДО кода —
# tools/probe375_before.py): checklib обязан быть ОДНИМ экземпляром
# под ОБОИМИ именами — «checklib» (машина ярусов и старые проверки)
# и «tools.checklib» (проверки этапов, вставляющие корень репозитория
# в sys.path и импортирующие пакетно). До этапа жили ДВА экземпляра:
# PASS/FAIL проверок этапов — в своём, итог «N/N пройдено» (tiers)
# читал только свой — 17 модулей этапов (357–374) не роняли ни
# локальный итог, ни CI, и падения висели невидимыми (шесть протухших
# проверок 366/368/371 — с этапов 372–373). Кирпичик — АЛИАС: первый
# импорт под любым именем регистрирует второе имя собой в sys.modules,
# второй импорт находит алиас — экземпляр всегда один; страховка
# отказа — в tiers._counter_whole (машина итога не работает с
# разорванным счётчиком).
import sys as _sys  # локальное имя: не мешать импортам проверок

_sys.modules.setdefault("tools.checklib", _sys.modules[__name__])
_sys.modules.setdefault("checklib", _sys.modules[__name__])
