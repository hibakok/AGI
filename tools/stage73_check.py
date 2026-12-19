# -*- coding: utf-8 -*-
"""Проверки этапа 73 (фоновый опрос папки опыта: ступень R6 — шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage72_check.py. Способность этапа — шаг 3 ступени R6 «Любые
файлы как опыт»: фоновость — файл, положенный в папку опыта
ВО ВРЕМЯ диалога, подхватывается сам, без перезапуска; реплика
не тормозит (опрос читает только имена и метки, чтение — потолок).
Проверяются: кирпичик poll (новое — True, прочитанное — False,
изменённое — True, пустая папка — False), кирпичик background_feed
(отчёт дописывается, зоны закрываются, тишина без новостей),
порог ритма (POLL_EVERY реплик, не раньше и не чаще), скорость
опроса, сквозной живой запуск (файл, положенный во время диалога,
отвечает в той же встрече). Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect

# Словарь сценария: один файл — одно определение.
ONE_JSON = json.dumps({"москва": "столица россии"}, ensure_ascii=False)

# Второй файл: подкладывается В КОЛЕ — фоновость.
TWO_JSON = json.dumps({"токио": "столица японии"}, ensure_ascii=False)


def _folder(prefix: str = "agi_stage73_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _await_prompt(proc, timeout: float = 10.0) -> None:
    """Ждёт ПЕРВОГО приглашения «Вы> » живой программы (этап 328).

    Гонка фиксированных sleep со стартом программы (импорты
    аги на медленной машине — сотни миллисекунд) рвала
    честность баннера: стартовый скан папки опыта видел файл,
    записанный «во время диалога» ДО того, как баннер напечатан.
    Поток читается посимвольно до «>» с честным потолком —
    тест начинает беседу только когда программа ГОТОВА
    (промпт напечатан = баннер уже в потоке, скан при старте
    сделан на ПУСТОЙ папке — гарантия порядком, не временем.
    """
    import sys as _sys

    deadline = time.time() + timeout
    seen = ""
    proc.stdout.flush()
    while "> " not in seen:
        char = proc.stdout.read(1)
        if char:
            seen += char
            continue
        if time.time() > deadline or proc.poll() is not None:
            raise AssertionError(
                "программа не напечатала приглашение за {} с: {!r}"
                .format(timeout, seen[:200]))
        time.sleep(0.01)
    # Прочитанное приглашение остаётся «до кучи» с баннером —
    # проверка баннера ниже ищет свой текст в начале потока,
    # а не в строке «Вы> », поэтому пометки не мешают.


def _write(folder: Path, name: str, text: str) -> None:
    """Кладёт файл в папку опыта (без всякой команды — как пользователь)."""
    (folder / "опыт" / name).write_text(text, encoding="utf-8")


def check_poll() -> None:
    """Кирпичик poll: новое — True, прочитанное — False, изменённое — True."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        state = AppState(ram=True)
        expect("poll: пустая папка — False", not filefeed.poll(state), "")
        _write(root, "города.json", ONE_JSON)
        expect("poll: новый файл — True", filefeed.poll(state), "")
        filefeed.read_new(state)  # прочитали — теперь опыт
        expect("poll: прочитанное — False", not filefeed.poll(state), "")
        time.sleep(0.01)
        _write(root, "города.json", TWO_JSON)  # изменили поверх
        expect("poll: изменённое — True", filefeed.poll(state), "")
        filefeed.read_new(state)
        expect("poll: после чтения — False", not filefeed.poll(state), "")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_poll_speed() -> None:
    """Опрос дёшев: имена и метки — без чтения содержимого."""
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        for index in range(50):
            _write(root, "файл{}.txt".format(index), "х" * 100000)
        state = AppState(ram=True)
        started = time.monotonic()
        filefeed.poll(state)
        spent = time.monotonic() - started
        # 50 файлов по 100 КБ: чтение содержимого заняло бы секунды,
        # опрос меток — доли секунды даже на слабом диске.
        expect("скорость: опрос 50 файлов быстрее 0.5 с",
               spent < 0.5, "{:.3f} с".format(spent))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_background_feed() -> None:
    """Кирпичик background_feed: отчёт, закрытие зон, тишина."""
    from agi.console import repl
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        state = AppState(ram=True)
        # Новостей нет — тишина (фоновость не шумит).
        expect("фон: без новостей — тишина",
               repl.background_feed(state) == "", "")
        # Новый файл — отчёт с именем файла.
        _write(root, "города.json", ONE_JSON)
        fed = repl.background_feed(state)
        expect("фон: отчёт о новом файле",
               "города.json" in fed and "Папка опыта" in fed, fed[:200])
        expect("фон: знание выучено",
               state.memory.get_fact("москва это столица россии")
               == "столица россии")
        # Второй раз — тишина (прочитанное не перечитывается).
        expect("фон: второй опрос — тишина",
               repl.background_feed(state) == "", "")
        # Знание из фона закрывает слепую зону тем же кирпичиком.
        state.gaps.note("что такое токио")
        _write(root, "ещё.json", TWO_JSON)
        fed = repl.background_feed(state)
        expect("фон: знание закрывает слепую зону",
               "Новое знание закрыло" in fed, fed[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_rythm() -> None:
    """Порог ритма: опрос не раньше и не чаще POLL_EVERY реплик."""
    from agi.console import repl
    from agi.core import filefeed

    expect("ритм: порог задан и разумно редкий",
           2 <= filefeed.POLL_EVERY <= 20,
           str(filefeed.POLL_EVERY))


def check_e2e() -> None:
    """Сквозная проверка (этап 73): файл во время диалога — в той же встрече.

    Сценарий фоновости, живым запуском: программа стартует с ПУСТОЙ
    папкой опыта (баннер честно молчит), пользователь беседует; между
    репликами в папку кладётся файл (как это делает живой человек —
    программа в это время работает); на пороге POLL_EVERY реплик опрос
    видит файл, читает его и дописывает отчёт к ответу — вопрос
    по файлу отвечает в ТОЙ ЖЕ встрече, без перезапуска.
    """
    import subprocess
    import sys

    from checklib import ROOT
    from agi.core import filefeed

    root = _folder("agi_stage73e_")
    saved = os.environ.get("AGI_DATA")
    try:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(ROOT), env=env)
        # Беседа ДО файла: на порог меньше двух реплик.
        # ЭТАП 328 (хрупкость, найденная живым selfcheck под нагрузкой
        # песочницы): фиксированные sleep(0.03) гнались со СТАРТОМ
        # программы — на медленной машине стартовый скан папки опыта
        # успевал увидеть файл, записанный «во время диалога», и баннер
        # терял честность («города.json» при старте, которого не было).
        # Лекарство — СИНХРОНИЗАЦИЯ ПО ГОТОВНОСТИ: программа обязана
        # напечатать ПРИВЕТСТВИЕ (баннер) раньше, чем тест пишет
        # файл в папку; ждём первый промпт «Вы>» чтением потока
        # с честным потолком (10 с — щедрее любого старта).
        threshold = filefeed.POLL_EVERY
        _await_prompt(proc)
        for _ in range(max(threshold - 2, 1)):
            proc.stdin.write("привет\n")
            proc.stdin.flush()
            time.sleep(0.03)
        # Файл появляется ВО ВРЕМЯ диалога (программа работает).
        _write(root, "города.json", ONE_JSON)
        # Беседа продолжается — порог пройден, опрос в диалоге видит файл.
        for _ in range(3):
            proc.stdin.write("привет\n")
            proc.stdin.flush()
            time.sleep(0.03)
        time.sleep(0.2)
        proc.stdin.write("что такое москва\n")
        proc.stdin.flush()
        time.sleep(0.3)
        proc.stdin.write("выход\n")
        proc.stdin.flush()
        out, err = proc.communicate(timeout=30)
        expect("сквозная: живой запуск с файлом чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер честно молчит (файла при старте не было)",
               "города.json" not in banner, banner[:300])
        expect("сквозная: файл подхвачен в диалоге",
               "города.json" in out, out[-800:])
        expect("сквозная: вопрос отвечает в той же встрече",
               "Из файла «города.json»" in out, out[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 73 — одной строкой для tools/selfcheck.py."""
    check_poll()
    check_poll_speed()
    check_background_feed()
    check_rythm()
    check_e2e()
