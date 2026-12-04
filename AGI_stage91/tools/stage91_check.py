# -*- coding: utf-8 -*-
"""Проверки этапа 91 (экзамен свежей темы — взятие ступени R8).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage84_check.py (экзамен свежей темы — взятие R7). Способность
этапа: экзамен по правилу 5 лестницы («сценарий каждой новой ступени
проходит в теме, которой систему не учили» — правило формально
вступает в силу с R12, но тренируется заранее): сценарий ступени R8
ЦЕЛИКОМ на темах, которых не было ни в одной проверке репозитория, —
свежие имена («заря», «мороз», «риф»), свежие узоры (диагональные
тёплые полосы ~0.37 от холодной шахматной клетки; гребёнка), ВСЕ
форматы ветви вперемешку (PPM, чересстрочный PNG, BMP, JPEG 4:2:0).
Сценарий ступени: видео в папке опыта → вопросы о событиях видео
отвечаются с источником «из видео» (сцены названы по свежим классам
картинок); смешанный опыт (текст + фото + видео + звук об одном)
собирается в одну карту знания о предмете («что ты знаешь про риф»:
факт из разговора, картинки класса, видео и звук одним ответом,
раздел «Опыт восприятия»). Классы названы обычными фразами — без
команд; «что ты видел про X» — опыт глазами. Экзамен пройден живым
запуском — ступень R8 взята (версия 0.86.0). Запускается всё вместе:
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


def _folder(prefix: str = "agi_stage91_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


# СВЕЖИЕ темы экзамена: имена и узоры не встречались системе ни в одной
# проверке (grep по tools/ их не найдёт) — учили не этих. Между темами
# близость ~0.37/0.28 (порог сцены 0.3 взят с запасом), внутри темы
# фазы <= 0.16 — сцена меняется только на смене темы.
def _zarya(width: int, height: int, phase: int = 0) -> list:
    """«заря» — диагональные тёплые полосы (свежая тема)."""
    return [((240, 200, 90) if (r + c + phase) % 8 < 4 else (40, 40, 50))
            for r in range(height) for c in range(width)]


def _moroz(width: int, height: int, phase: int = 0) -> list:
    """«мороз» — крупная холодная шахматная клетка (свежая тема)."""
    return [((90, 90, 160) if ((c // 4 + r // 4 + phase) % 2 == 0)
             else (200, 200, 220))
            for r in range(height) for c in range(width)]


def _reef(size: int, phase: int = 0) -> list:
    """«риф» — гребёнка: чередование синего и бирюзового (свежая тема)."""
    return [((40, 60, 170) if (c + phase) % 5 < 3 else (80, 200, 190))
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
    """Кладёт смешанный опыт о «риф»: фото, видео, звук."""
    from agi.perception import ppm

    op = root / "опыт"
    (op / "риф1.ppm").write_bytes(ppm.build(16, 16, _reef(16)))
    (op / "риф2.ppm").write_bytes(ppm.build(16, 16, _reef(16, phase=2)))
    video = op / "риф"
    video.mkdir()
    for i in range(4):
        (video / "00{}.ppm".format(i)).write_bytes(
            ppm.build(16, 16, _reef(16, phase=i % 2)))
    for i in range(4):
        (video / "0{}.ppm".format(4 + i)).write_bytes(
            ppm.build(16, 16, _reef(16, phase=(i % 2) + 4)))
    (op / "риф.wav").write_bytes(_build([
        (0.9, 1000), (0.0, 1000), (0.4, 1000), (0.9, 1000)]))


def check_exam() -> None:
    """Экзамен: сценарий R8 целиком на свежих темах, форматы вперемешку.

    Сценарий ступени (docs/Лестница AGI.md): видео в папке опыта
    (свежие кадры двух тем) → «что происходит в видео X» — сцены
    со временем и именами по свежим классам («заря», «мороз» — названы
    обычными фразами, без команд), источник «из видео»; смешанный
    опыт об одном предмете (текст + фото + видео + звук о «риф»)
    собирается в одну карту знания «что ты знаешь про риф».
    """
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import bmp, jpegmake, png, ppm

    root = _folder()
    try:
        op = root / "опыт"
        # Два класса по два примера — четыре разных формата (как у
        # экзамена R7): близость честна между форматами.
        (op / "заря1.ppm").write_bytes(ppm.build(16, 16, _zarya(16, 16)))
        (op / "заря2.png").write_bytes(
            png.build(14, 18, _zarya(14, 18, phase=2), interlace=True))
        (op / "мороз1.bmp").write_bytes(bmp.build(18, 14, _moroz(18, 14)))
        (op / "мороз2.jpg").write_bytes(
            jpegmake.build(16, 16, _moroz(16, 16), color=True,
                           sampling="4:2:0"))
        # Видео из свежих сцен: 4 кадра «заря» + 4 кадра «мороз».
        video = op / "полёт"
        video.mkdir()
        for i in range(4):
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _zarya(16, 16, phase=i % 2)))
        for i in range(4):
            (video / "0{}.ppm".format(4 + i)).write_bytes(
                ppm.build(16, 16, _moroz(16, 16, phase=i % 2)))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("экзамен: видео посмотрено и картинки прочитаны",
               state.album.count() == 4 and state.videolib.count() == 1
               and "«полёт» (видео)" in report
               and "8 кадров" in report and "2 сцены" in report,
               report[:200])
        # Классы названы обычными фразами — без команд (путь потока).
        repl_learn("заря1 это заря", state)
        repl_learn("заря2 это заря", state)
        repl_learn("мороз1 это мороз", state)
        repl_learn("мороз2 это мороз", state)
        # Вопросы о событиях видео: сцены названы свежими классами.
        reply, reason, confidence = repl_learn(
            "что происходит в видео полёт", state)
        expect("экзамен: сцены названы свежими классами",
               "«заря»" in reply and "«мороз»" in reply
               and "вывод по похожести" in reply
               and "(из видео)" in reply, reply[:250])
        expect("экзамен: события со временем (сначала/потом, кадры)",
               "сначала" in reply and "потом" in reply
               and "кадры 0–3" in reply and "кадры 4–7" in reply,
               reply[:250])
        expect("экзамен: все сцены названы — «скорее уверен»",
               confidence == "скорее уверен", confidence)
        expect("экзамен: «почему» честен — источник «из видео»",
               "из видео" in reason, reason[:120])
        # Опыт глазами о свежем классе (регрессия «что ты видел»).
        seen, _r, _c = repl_learn("что ты видел про заря", state)
        expect("экзамен: «что ты видел про заря» — 2 картинки",
               "Про «заря» я видел 2 картинки" in seen
               and "заря1.ppm" in seen and "заря2.png" in seen,
               seen[:200])
        # Смешанный опыт об одном: «риф» — фото + видео + звук + факт.
        _experience(root)
        filefeed.read_new(state)
        repl_learn("риф1 это риф", state)
        repl_learn("риф2 это риф", state)
        repl_learn("риф это подводная скала", state)
        reply2, reason2, confidence2 = repl_learn(
            "что ты знаешь про риф", state)
        expect("экзамен: карта знания о предмете — весь опыт одним "
               "ответом",
               "Всё, что я знаю про «риф»:" in reply2
               and "«риф» — это — «подводная скала»" in reply2
               and "Опыт восприятия:" in reply2
               and "картинки: «риф1.ppm», «риф2.ppm» (2) "
               "(из изображений)" in reply2
               and "видео: «риф» (" in reply2 and "(из видео)" in reply2
               and "звук: «риф.wav» — 4 с, 4 отрезка громкости"
               in reply2, reply2[:400])
        expect("экзамен: карта — уверенность честна (факт есть — "
               "«уверен»)",
               confidence2 == "уверен", confidence2)
        expect("экзамен: «почему» карты называет все источники",
               "сводка о слове «риф»" in reason2
               and "факты + опыт восприятия" in reason2, reason2[:120])
        # Чужое слово — прежнее честное «не знаю» (регрессия).
        unknown, _ru, unknown_conf = repl_learn(
            "что ты знаешь про плесень", state)
        expect("экзамен: чужое слово — честное «не знаю»",
               "Про «плесень» я пока ничего не знаю." in unknown,
               unknown[:200])
        expect("экзамен: чужое слово — «не уверен»",
               unknown_conf == "не уверен", unknown_conf)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 91): экзамен живым запуском (Popen)."""
    from agi.perception import bmp, jpegmake, png, ppm

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage91e_"))
    op = root / "опыт"
    op.mkdir()
    try:
        # Два свежих класса по два примера (два формата) + видео.
        (op / "заря1.ppm").write_bytes(ppm.build(16, 16, _zarya(16, 16)))
        (op / "заря2.png").write_bytes(
            png.build(14, 18, _zarya(14, 18, phase=2), interlace=True))
        (op / "мороз1.bmp").write_bytes(bmp.build(18, 14, _moroz(18, 14)))
        (op / "мороз2.jpg").write_bytes(
            jpegmake.build(16, 16, _moroz(16, 16), color=True,
                           sampling="4:2:0"))
        video = op / "полёт"
        video.mkdir()
        for i in range(4):
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _zarya(16, 16, phase=i % 2)))
        for i in range(4):
            (video / "0{}.ppm".format(4 + i)).write_bytes(
                ppm.build(16, 16, _moroz(16, 16, phase=i % 2)))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("заря1 это заря", "заря2 это заря",
                           "мороз1 это мороз", "мороз2 это мороз",
                           "что происходит в видео полёт",
                           "что ты видел", "выход"):
                proc.stdin.write(phrase + "\n")
                proc.stdin.flush()
                time.sleep(0.1)
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск экзамена чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер смотрит свежие темы",
               "заря1.ppm" in banner and "«полёт» (видео)" in banner
               and "посмотрел" in banner, banner[:300])
        replies = [line for line in out.splitlines()
                   if "Агни>" in line and "Видео" in line]
        answer = replies[-1] if replies else ""
        expect("сквозная: сцены видео названы свежими классами",
               "«заря»" in answer and "«мороз»" in answer
               and "(из видео)" in answer, answer[:400])
        seen = [line for line in out.splitlines()
                if "Агни>" in line and "видел" in line]
        expect("сквозная: «что ты видел» — картинки и видео",
               any("заря" in line and "изображений" in line
                   for line in seen),
               (seen[-1] if seen else "")[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 91 одной функцией (прецедент stage90)."""
    check_exam()
    check_e2e()
