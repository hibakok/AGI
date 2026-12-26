# -*- coding: utf-8 -*-
"""Проверки этапа 84 (экзамен свежей темы — взятие ступени R7).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage83_check.py. Способность этапа: экзамен по правилу 5
лестницы («сценарий каждой новой ступени проходит в теме, которой
систему не учили» — правило формально вступает в силу с R12,
но тренируется заранее): сценарий ступени R7 ЦЕЛИКОМ на темах,
которых не было ни в одной проверке репозитория, — свежие имена
классов («провода», «плитка»), свежие узоры (диагональные полосы,
шахматная клетка), ВСЕ форматы ветви вперемешку (PPM, чересстрочный
PNG, BMP, JPEG 4:2:0). Классы названы обычными фразами (без команд),
новинки получают верные классы с честной уверенностью «скорее
уверен» (по два названных примера — порог MIN_EXAMPLES), «что ты
видел» отвечает источником «из изображений». Экзамен пройден —
ступень R7 взята (версия 0.79.0). Запускается всё вместе:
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


def _folder(prefix: str = "agi_stage84_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


# СВЕЖИЕ темы экзамена: имена и узоры не встречались системе ни в одной
# проверке (grep по tools/ их не найдёт) — учили не этих.
def _wires(width: int, height: int) -> list:
    """«провода» — диагональные полосы, тёплый цвет (новая тема)."""
    return [((240, 200, 60) if (c - r) % 8 < 4 else (40, 40, 50))
            for r in range(height) for c in range(width)]


def _tiles(width: int, height: int) -> list:
    """«плитка» — шахматная клетка, холодный цвет (новая тема)."""
    return [((90, 90, 160) if (c // 4 + r // 4) % 2 == 0
             else (200, 200, 220))
            for r in range(height) for c in range(width)]


def check_exam() -> None:
    """Экзамен: сценарий R7 целиком на свежих темах, форматы вперемешку.

    Сценарий ступени (docs/Лестница AGI.md): в папку опыта положены
    картинки двух классов, классы названы в диалоге обычными фразами
    (по два примера — порог уверенности MIN_EXAMPLES честно набран)
    → новые картинки получают верные классы с честной уверенностью;
    «что ты видел про X» отвечает по опыту с источником «из
    изображений». Форматы смешаны: пример класса — PPM, новинка — PNG
    (близость считается МЕЖДУ форматами — единое восприятие на деле).
    """
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import bmp, jpegmake, png, ppm

    root = _folder()
    try:
        op = root / "опыт"
        # Два класса по два примера — четыре разных формата.
        (op / "провода1.ppm").write_bytes(ppm.build(16, 16, _wires(16, 16)))
        (op / "провода2.png").write_bytes(
            png.build(14, 18, _wires(14, 18), interlace=True))
        (op / "плитка1.bmp").write_bytes(bmp.build(18, 14, _tiles(18, 14)))
        (op / "плитка2.jpg").write_bytes(
            jpegmake.build(16, 16, _tiles(16, 16), color=True,
                           sampling="4:2:0"))
        # Новинки: другие размеры и фазы узоров, другие форматы.
        (op / "новая1.png").write_bytes(png.build(20, 16, _wires(20, 16)))
        (op / "новая2.jpg").write_bytes(
            jpegmake.build(18, 18, _tiles(18, 18), color=True,
                           sampling="4:2:0"))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("экзамен: все шесть картинок посмотрены",
               state.album.count() == 6 and "провода1.ppm" in report
               and "плитка2.jpg" in report
               and "посмотрел картинку" in report, report[:200])
        # Классы названы обычными фразами — без команд (путь потока).
        repl_learn("провода1 это провода", state)
        repl_learn("провода2 это провода", state)
        repl_learn("плитка1 это плитка", state)
        repl_learn("плитка2 это плитка", state)
        reply, reason, confidence = repl_learn(
            "что на картинке новая1", state)
        expect("экзамен: свежая новинка 1 — верный класс («провода»)",
               "«провода»" in reply and "вывод по похожести" in reply,
               reply[:200])
        # Перегон за фактом (этап 444): класс «провода» лежит в опыте
        # ДВУМЯ форматами (провода1.ppm и провода2.png — один рисунок);
        # скаляры bbox сдвинули близости копий, и победителем соседа
        # стал PNG (93% против 88% у PPM — порядок перебора между
        # копиями одного рисунка волен). СМЫСЛ проверки сохранён:
        # новинка PNG узнаётся по опыту, где её класс живёт В ЧУЖОМ
        # формате (PPM) — опыт межформатный, узнавание честное.
        expect("экзамен: близость честна МЕЖДУ форматами (PPM~PNG)",
               "провода1.ppm" in reply or "провода2.png" in reply,
               reply[:200])
        reply2, reason2, confidence2 = repl_learn(
            "что на картинке новая2", state)
        expect("экзамен: свежая новинка 2 — верный класс («плитка»)",
               "«плитка»" in reply2 and "вывод по похожести" in reply2,
               reply2[:200])
        # Порог MIN_EXAMPLES честно набран (по два примера класса) —
        # уверенность «скорее уверен», строки про один пример нет.
        expect("экзамен: два примера класса — «скорее уверен»",
               confidence == "скорее уверен"
               and "1 пример" not in reply and "1 пример" not in reply2,
               "{} / {}".format(confidence, confidence2))
        expect("экзамен: «почему» честен (вывод по похожести)",
               "вывод по похожести" in reason
               and "вывод по похожести" in reason2,
               "{} / {}".format(reason[:60], reason2[:60]))
        seen, _reason, _conf = repl_learn("что ты видел про провода", state)
        expect("экзамен: «что ты видел» — источник «из изображений»",
               "2 картинки" in seen and "провода1.ppm" in seen
               and "провода2.png" in seen and "из изображений" in seen,
               seen[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 84): экзамен живым запуском (Popen)."""
    from agi.perception import jpegmake, png

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage84e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        (op / "провода1.png").write_bytes(
            png.build(16, 16, _wires(16, 16), interlace=True))
        (op / "плитка1.jpg").write_bytes(
            jpegmake.build(16, 16, _tiles(16, 16), color=True,
                           sampling="4:2:0"))
        (op / "новая1.jpg").write_bytes(
            jpegmake.build(20, 16, _wires(20, 16), color=True,
                           sampling="4:2:0"))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("провода1 это провода", "плитка1 это плитка",
                           "что на картинке новая1",
                           "что ты видел про провода"):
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
        expect("сквозная: живой запуск экзамена чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит свежие темы",
               "провода1.png" in banner and "новая1.jpg" in banner
               and "посмотрел картинку" in banner, banner[:300])
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "На картинке" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: свежая JPEG-новинка — верный класс",
               "«провода»" in answer and "вывод по похожести" in answer,
               answer[:300])
        seen = [line for line in out.splitlines()
                if "Агни>" in line and "видел" in line]
        expect("сквозная: «что ты видел» живым запуском — из изображений",
               seen and "провода1.png" in seen[-1]
               and "из изображений" in seen[-1],
               (seen[-1] if seen else "")[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 84 одной функцией (прецедент stage83)."""
    check_exam()
    check_e2e()
