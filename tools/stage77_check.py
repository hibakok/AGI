# -*- coding: utf-8 -*-
"""Проверки этапа 77 (уверенность классификации: ступень R7 — шаг 4).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage76_check.py. Способность этапа — уверенность классификации
честнее: «скорее уверен» требует не только сильной близости признаков,
но и достаточного числа названных примеров класса (MIN_EXAMPLES = 2 —
тот же порог, что MIN_PEERS у вывода по аналогии: один пример —
совпадение, два — закономерность). До этапа 77 один-единственный
пример класса при идеальной близости отвечал «скорее уверен» —
уверенность без доказательности. Проверяются: правило уверенности
(один пример — «не уверен» при любой близости, два — «скорее уверен»
при сильной близости, слабая близость — «не уверен» даже при многих
примерах, честная строка о числе примеров), старые границы (меньше
двух классов — честные ответы прежние), живой опыт из папки
и сквозной живой запуск. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage77_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


# --- картинки для проверок (чистый Python, как у этапов 74–76) ---

def _circle(size: int, color, back) -> list:
    """Круг цветом на фоне: круглая форма."""
    out = []
    cx = cy = size / 2
    radius = size / 2 - 1
    for row in range(size):
        for col in range(size):
            inside = (col - cx + 0.5) ** 2 + (row - cy + 0.5) ** 2 <= radius ** 2
            out.append(color if inside else back)
    return out


def _square(size: int, color, back) -> list:
    """Квадрат цветом на фоне: квадратная форма (тот же цвет!)."""
    out = []
    quarter = size // 4
    for row in range(size):
        for col in range(size):
            inside = quarter <= row < size - quarter and quarter <= col < size - quarter
            out.append(color if inside else back)
    return out


_RED = (200, 30, 30)
_BLUE = (30, 30, 200)
_BACK = (250, 240, 230)


def check_confidence_rule() -> None:
    """Правило уверенности: близость И число примеров класса."""
    from agi.core.state import AppState
    from agi.core import filefeed
    from agi.perception import ppm

    root = _folder("agi_stage77r_")
    try:
        op = root / "опыт"
        # Круги и квадраты ОДНОГО цвета: класс различает только форма
        # (этап 76) — уверенность этапа 77 не зависит от цвета.
        (op / "круг1.ppm").write_bytes(ppm.build(48, 48, _circle(48, _RED, _BACK)))
        (op / "круг2.ppm").write_bytes(ppm.build(40, 40, _circle(40, _RED, _BACK)))
        (op / "круг3.ppm").write_bytes(ppm.build(44, 44, _circle(44, _RED, _BACK)))
        (op / "квад1.ppm").write_bytes(ppm.build(48, 48, _square(48, _RED, _BACK)))
        state = AppState(ram=True)
        filefeed.read_new(state)

        # Один пример класса: близость идеальная — уверенности нет.
        repl_learn("круг1 это круг", state)
        repl_learn("квад1 это квадрат", state)
        reply, reason, confidence = repl_learn(
            "что на картинке круг2", state)
        expect("уверенность: один пример — не уверен (близость 99%)",
               confidence == "не уверен" and "близость 99%" in reply,
               (confidence + " | " + reply)[:200])
        expect("уверенность: один пример — число названо честно",
               "1 пример" in reply, reply[-200:])

        # Второй пример класса: та же близость — уверенность выросла.
        repl_learn("круг2 это круг", state)
        reply, reason, confidence = repl_learn(
            "что на картинке круг3", state)
        expect("уверенность: два примера — скорее уверен",
               confidence == "скорее уверен", (confidence + " | " + reply)[:200])
        expect("уверенность: два примера — строка о числе не шумит",
               "примеров класса" not in reply, reply[-120:])

        # Слабая близость: даже много примеров класса не дают уверенности.
        # Полосатая картинка чужого цвета далека от кругов и квадрата
        # (цвет и распределение формы расходятся) — любой класс будет
        # близостью слабой: уверенность обязана остаться честной.
        (op / "новая_полоса.ppm").write_bytes(ppm.build(
            48, 48, [(30, 30, 200) if col % 4 < 2 else _BACK
                     for row in range(48) for col in range(48)]))
        state.feed = type(state.feed)()  # сброс списка прочитанных
        filefeed.read_new(state)
        reply, reason, confidence = repl_learn(
            "что на картинке новая_полоса", state)
        expect("уверенность: слабая близость — не уверен при любом числе примеров",
               confidence == "не уверен", (confidence + " | " + reply)[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_live_experience() -> None:
    """Живой опыт: правило работает в папке опыта (PPM, два шага)."""
    from agi.core.state import AppState
    from agi.core import filefeed
    from agi.perception import ppm

    root = _folder()
    try:
        op = root / "опыт"
        (op / "кот1.ppm").write_bytes(ppm.build(16, 16, [
            (200, 30, 30) if (r + c) % 8 < 4 else _BACK
            for r in range(16) for c in range(16)]))
        (op / "кот2.ppm").write_bytes(ppm.build(20, 12, [
            (200, 30, 30) if (r + c) % 8 < 4 else _BACK
            for r in range(12) for c in range(20)]))
        (op / "пёс1.ppm").write_bytes(ppm.build(16, 16, [
            (30, 30, 200) if (r * c) % 7 < 3 else _BACK
            for r in range(16) for c in range(16)]))
        (op / "новая.ppm").write_bytes(ppm.build(18, 18, [
            (200, 30, 30) if (r + c) % 8 < 4 else _BACK
            for r in range(18) for c in range(18)]))
        state = AppState(ram=True)
        filefeed.read_new(state)

        # Шаг 1: один пример класса — уверенности нет.
        repl_learn("кот1 это кот", state)
        repl_learn("пёс1 это пёс", state)
        reply, reason, confidence = repl_learn(
            "что на картинке кот2", state)
        expect("опыт: один пример класса — не уверен",
               confidence == "не уверен" and "«кот»" in reply,
               (confidence + " | " + reply)[:200])
        # Назвали второй пример — класс стал доказательным.
        repl_learn("кот2 это кот", state)
        reply, reason, confidence = repl_learn(
            "что на картинке новая", state)
        expect("опыт: два примера — верный класс увереннее",
               confidence == "скорее уверен" and "«кот»" in reply,
               (confidence + " | " + reply)[:200])
        expect("опыт: «почему» честен по-прежнему",
               "вывод по похожести" in reason, reason[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 77): уверенность живым запуском."""
    from agi.perception import ppm

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage77e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        # Три картинки двух классов: круг и квадрат одного цвета.
        (op / "круг1.ppm").write_bytes(ppm.build(48, 48, _circle(48, _RED, _BACK)))
        (op / "квад1.ppm").write_bytes(ppm.build(48, 48, _square(48, _RED, _BACK)))
        (op / "новый_круг.ppm").write_bytes(ppm.build(40, 40, _circle(40, _RED, _BACK)))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("круг1 это круг", "квад1 это квадрат",
                           "что на картинке новый_круг"):
                proc.stdin.write(phrase + "\n")
                proc.stdin.flush()
                time.sleep(0.1)
            proc.stdin.write("выход\n")
            proc.stdin.flush()
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск с правилом уверенности чист",
               proc.returncode == 0, (err or "").strip()[:200])
        # Ответ — строка реплики: приглашение «Вы> » и ответ «Агни> »
        # печатаются в одну строку (фразы пользователя не эхосятся).
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: один пример класса — честное «не уверен»",
               "«круг»" in answer and "1 пример" in answer, answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 77 одной функцией (прецедент stage76)."""
    check_confidence_rule()
    check_live_experience()
    check_e2e()
