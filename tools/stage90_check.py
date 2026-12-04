# -*- coding: utf-8 -*-
"""Проверки этапа 90 (одна карта знания о предмете — R8, шаг 5б).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage89_check.py. Способность этапа (сценарий ступени R8):
смешанный опыт об одном предмете собирается в одну карту знания —
«что ты знаешь про море» показывает факт из разговора, картинки
класса «море», видео «море» и звук «море.wav» одним ответом
(раздел «Опыт восприятия»); опыт без фактов — карта не пуста
(«скорее уверен»); чужое слово — прежнее честное «не знаю».
Тема свежая («море» — в проверках репозитория не встречалась,
правило 5 лестницы). Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_learn

RATE = 8000  # 8 кГц: короткие файлы, честные числа окон


def _folder(prefix: str = "agi_stage90_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _sea(size: int, phase: int = 0) -> list:
    """«море» — сине-зелёная рябь со светлыми бликами (свежая тема)."""
    return [((30, 90 + (r * 7 + c * 5 + phase) % 11, 200)
              if (r * 5 + c * 3 + phase) % 8 < 3
              else (25, 60, 180))
            for r in range(size) for c in range(size)]


def _build(chunks) -> bytes:
    """Собирает WAV из [(уровень 0…1, мс), …] — PCM 16 бит, с рябью."""
    frames = bytearray()
    for level, ms in chunks:
        for i in range(RATE * ms // 1000):
            value = int(level * 32767.0
                        * (0.9 + 0.1 * ((i * 7919) % 13) / 6))
            frames += struct.pack("<h", max(-32768, min(32767, value)))
    header = b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE,
                                    RATE * 2, 2, 16)
    header += b"data" + struct.pack("<I", len(frames))
    return header + bytes(frames)


def _experience(root: Path) -> None:
    """Кладёт смешанный опыт о «море»: фото, видео, звук."""
    from agi.perception import ppm

    op = root / "опыт"
    (op / "море1.ppm").write_bytes(ppm.build(16, 16, _sea(16)))
    (op / "море2.ppm").write_bytes(ppm.build(16, 16, _sea(16, phase=2)))
    video = op / "море"
    video.mkdir()
    for i in range(4):
        (video / "00{}.ppm".format(i)).write_bytes(
            ppm.build(16, 16, _sea(16, phase=i % 2)))
    for i in range(4):
        (video / "0{}.ppm".format(4 + i)).write_bytes(
            ppm.build(16, 16, _sea(16, phase=(i % 2) + 4)))
    (op / "море.wav").write_bytes(_build([
        (0.9, 1000), (0.0, 1000), (0.4, 1000), (0.9, 1000)]))


def check_map() -> None:
    """Одна карта знания: факт + картинки + видео + звук одним ответом.

    Сценарий R8 (смешанный опыт): текст («море это вода»), фото класса
    («море1 это море»), видео и звук с именем «море» — «что ты знаешь
    про море» собирает всё в одну карту; источники названы у каждой
    строки и в «почему»; уверенность честна по сильнейшему знанию.
    """
    from agi.core.state import AppState

    root = _folder()
    try:
        _experience(root)
        state = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(state)
        repl_learn("море1 это море", state)
        repl_learn("море2 это море", state)
        repl_learn("море это вода", state)
        reply, reason, confidence = repl_learn(
            "что ты знаешь про море", state)
        expect("карта: факт и опыт в одном ответе",
               "Всё, что я знаю про «море»:" in reply
               and "Факты:" in reply and "«море» — это — «вода»" in reply
               and "Опыт восприятия:" in reply, reply[:250])
        expect("карта: картинки класса в разделе опыта",
               "картинки: «море1.ppm», «море2.ppm» (2) (из изображений)"
               in reply, reply[:300])
        expect("карта: видео с именем-словом в разделе опыта",
               "видео: «море» (" in reply and "сцен" in reply
               and "(из видео)" in reply, reply[:300])
        expect("карта: звук с именем-словом в разделе опыта",
               "звук: «море.wav» — 4 с, 4 отрезка громкости, 10 пауз "
               "(из звука)" in reply, reply[:300])
        expect("карта: «почему» называет источники карты",
               "сводка о слове «море» (факты + опыт восприятия)"
               in reason, reason[:120])
        expect("карта: факт есть — уверенность «уверен»",
               confidence == "уверен", confidence)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_experience_only() -> None:
    """Опыт без фактов: карта не пуста, уверенность «скорее уверен».

    Чужой опыт («течение» — только видео): карта показывает раздел
    опыта и не врёт «ничего не знаю»; вовсе чужое слово — прежнее
    честное «не знаю» с подсказкой (регрессия пустой карты).
    """
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage90e_")
    try:
        from agi.perception import ppm
        op = root / "опыт"
        video = op / "течение"
        video.mkdir()
        for i in range(4):
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _sea(16, phase=i % 2)))
        state = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(state)
        reply, reason, confidence = repl_learn(
            "что ты знаешь про течение", state)
        expect("только опыт: карта не пуста — раздел опыта есть",
               "Всё, что я знаю про «течение»:" in reply
               and "Опыт восприятия:" in reply
               and "видео: «течение» (" in reply, reply[:250])
        expect("только опыт: уверенность «скорее уверен»",
               confidence == "скорее уверен", confidence)
        expect("только опыт: «почему» называет опыт источником",
               "опыт восприятия" in reason, reason[:120])
        # Чужое слово — прежнее честное «не знаю» (регрессия).
        unknown, _r, unknown_conf = repl_learn(
            "что ты знаешь про шелест", state)
        expect("чужое слово: прежнее честное «не знаю»",
               "Про «шелест» я пока ничего не знаю." in unknown
               and "Опыт" not in unknown, unknown[:200])
        expect("чужое слово: «не уверен»",
               unknown_conf == "не уверен", unknown_conf)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 90): одна карта живым запуском."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage90m_"))
    op = root / "опыт"
    op.mkdir()
    try:
        _experience(root)
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("море1 это море", "море2 это море",
                           "море это вода",
                           "что ты знаешь про море", "выход"):
                proc.stdin.write(phrase + "\n")
                proc.stdin.flush()
                time.sleep(0.1)
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск с опытом чист",
               proc.returncode == 0, (err or "").strip()[:200])
        # Карта многострочна — собираем ответ Агни после вопроса о карте.
        lines = out.splitlines()
        start = next((i for i, line in enumerate(lines)
                      if "Всё, что я знаю про «море»" in line), None)
        expect("сквозная: карта начата в живом ответе",
               start is not None,
               "" if start is None else lines[start][:120])
        if start is not None:
            whole = " ".join(lines[start:start + 8])
            expect("сквозная: факт и весь опыт в одной карте",
                   "«море» — это — «вода»" in whole
                   and "картинки: «море1.ppm»" in whole
                   and "видео: «море» (" in whole
                   and "звук: «море.wav»" in whole, whole[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 90 одной функцией (прецедент stage89)."""
    check_map()
    check_experience_only()
    check_e2e()
