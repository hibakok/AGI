# -*- coding: utf-8 -*-
"""Проверки этапа 89 (единый взгляд на опыт — R8, шаг 5а).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage88_check.py. Способность этапа (сценарий R8, шаг 5):
«что ты видел» называет и видео рядом с картинками (видео — тоже
увиденное; пустой альбом при непустой видеотеке честно называет
видео), «что ты слышал» — слуховой взгляд на опыт: про звук по
имени и всё услышанное списком. Порядок мышления: фраза с формой
слова «звук» или оборотом «что ты слышал …» — явное намерение
слуха, оно раньше угадывания картинки по имени. Темы свежие
(«мох», «иней», «течение», «гудок» — в проверках репозитория
не встречались, правило 5 лестницы). Запускается всё вместе:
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


def _folder(prefix: str = "agi_stage89_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


# СВЕЖИЕ темы: имена и узоры не встречались системе ни в одной проверке.
def _moss(size: int, phase: int = 0) -> list:
    """«мох» — тёмно-зелёный со светлыми точками (свежая тема)."""
    return [((30, 90 + (r * 7 + c * 5 + phase) % 11, 40)
              if (r * 5 + c * 3 + phase) % 8 < 3
              else (25, 60, 30))
            for r in range(size) for c in range(size)]


def _frost(size: int, phase: int = 0) -> list:
    """«иней» — ровный бледно-голубой с лёгкой рябью (свежая тема)."""
    return [((190 + (r + phase) % 3 * 8, 210, 225))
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


def _pictures(root: Path) -> None:
    """Кладёт картинки двух классов по два примера (мох и иней)."""
    from agi.perception import ppm

    op = root / "опыт"
    (op / "мох1.ppm").write_bytes(ppm.build(16, 16, _moss(16)))
    (op / "мох2.ppm").write_bytes(ppm.build(16, 16, _moss(16, phase=2)))
    (op / "иней1.ppm").write_bytes(ppm.build(16, 16, _frost(16)))
    (op / "иней2.ppm").write_bytes(ppm.build(16, 16, _frost(16, phase=1)))


def _video(root: Path) -> None:
    """Кладёт видео «течение»: 4 кадра мха, 4 кадра инея (2 сцены)."""
    from agi.perception import ppm

    video = root / "опыт" / "течение"
    video.mkdir()
    for i in range(4):
        (video / "00{}.ppm".format(i)).write_bytes(
            ppm.build(16, 16, _moss(16, phase=i % 2)))
    for i in range(4):
        (video / "0{}.ppm".format(4 + i)).write_bytes(
            ppm.build(16, 16, _frost(16, phase=i % 2)))


def _sound(root: Path) -> None:
    """Кладёт звук «гудок»: громко, тишина, громко, тише (4 отрезка)."""
    (root / "опыт" / "гудок.wav").write_bytes(_build([
        (0.9, 1000), (0.0, 1000), (0.9, 1000), (0.4, 1000)]))


def check_seen_videos() -> None:
    """«Что ты видел» называет и видео; про-путь не примешивает видео.

    Картинки + видео: «что ты видел» — картинки классами И видео
    с честными числами, источник «из изображений и видео»; только видео
    (альбом пуст) — честно «картинок не видел, но видео…»; «что ты
    видел про X» — по-прежнему картинки класса: у видео нет классов,
    в про-путь видео не примешивается (честный предел шага).
    """
    from agi.core.state import AppState

    root = _folder()
    try:
        _pictures(root)
        _video(root)
        state = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(state)
        repl_learn("мох1 это мох", state)
        repl_learn("мох2 это мох", state)
        repl_learn("иней1 это иней", state)
        repl_learn("иней2 это иней", state)
        reply, reason, _c = repl_learn("что ты видел", state)
        expect("видел: картинки И видео одним взглядом",
               "Я видел 4 картинки" in reply
               and "мох — 2" in reply and "иней — 2" in reply
               and "и 1 видео: «течение» (8 кадров, 2 сцены)" in reply
               and "(из изображений и видео)" in reply, reply[:250])
        expect("видел: «почему» называет оба источника",
               "из изображений и видео" in reason, reason[:100])
        # Только видео (альбом пуст): честно названо видео.
        from agi.perception import ppm
        video_only = _folder(prefix="agi_stage89v_")
        try:
            _video(video_only)
            alone = AppState(ram=True)
            from agi.core import filefeed as feed2
            feed2.read_new(alone)
            only, only_reason, _c2 = repl_learn("что ты видел", alone)
            expect("видел: альбом пуст, но видео названо честно",
                   "Картинок я ещё не видел, но видел 1 видео: "
                   "«течение» (8 кадров, 2 сцены)" in only
                   and "(из видео)" in only, only[:250])
            expect("видел: только видео — источник «из видео»",
                   "из видео" in only_reason, only_reason[:100])
        finally:
            shutil.rmtree(video_only, ignore_errors=True)
            os.environ["AGI_DATA"] = str(root)
        # «Про X» — по-прежнему только картинки класса: видео
        # в про-путь не примешивается (у видео нет классов — честно).
        plain, _r3, _c3 = repl_learn("что ты видел про мох", state)
        expect("видел: «про мох» — картинки класса, видео не примешано",
               "Про «мох» я видел 2 картинки" in plain
               and "«мох1.ppm»" in plain and "видео" not in plain,
               plain[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_seen_plain() -> None:
    """Картинки без видео: прежние ответы не сломаны (регрессия)."""
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage89p_")
    try:
        _pictures(root)
        state = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(state)
        repl_learn("мох1 это мох", state)
        repl_learn("мох2 это мох", state)
        repl_learn("иней1 это иней", state)
        repl_learn("иней2 это иней", state)
        # Пустое зрение: прежнее приглашение (видео нет).
        empty = AppState(ram=True)
        nothing, _r, _c = repl_learn("что ты видел", empty)
        expect("видел: пусто везде — прежнее приглашение",
               "Картинок я ещё не видел — положите их в папку опыта"
               in nothing, nothing[:150])
        # Картинки без видео: источник прежний «из изображений», без «и …».
        reply, _r2, _c2 = repl_learn("что ты видел", state)
        expect("видел: без видео — прежний источник и хвост",
               "(из изображений)" in reply and "; и" not in reply
               and "видео" not in reply, reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_heard() -> None:
    """«Что ты слышал»: список, про звук по имени, честные границы.

    Слуховой взгляд на опыт: «что ты слышал» — всё услышанное
    списком с честными числами; «что ты слышал про гудок» — звук
    по имени; «что ты слышал про шелест» — честно «ничего не слышал»
    с известными; пустая аудиотека — честно пусто. Порядок мышления:
    явное намерение слуха главнее угадывания по имени картинки.
    """
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage89h_")
    try:
        _pictures(root)
        _sound(root)
        state = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(state)
        repl_learn("мох1 это мох", state)
        repl_learn("мох2 это мох", state)
        # Список услышанного.
        listing, _r, _c = repl_learn("что ты слышал", state)
        expect("слышал: список с честными числами и источником",
               "Я слышал 1 звук: «гудок.wav» — 4 с, "
               "4 отрезка громкости, 10 пауз" in listing
               and "(из звука)" in listing, listing[:250])
        # Про звук по имени.
        about, about_reason, about_conf = repl_learn(
            "что ты слышал про гудок", state)
        expect("слышал: про звук по имени — данные и источник",
               "Про «гудок» я слышал: «гудок.wav» — 4 с, "
               "4 отрезка громкости, 10 пауз" in about
               and "(из звука)" in about and "из звука" in about_reason,
               about[:250])
        expect("слышал: про звук по имени — «скорее уверен»",
               about_conf == "скорее уверен", about_conf)
        # Чужое имя — честно «ничего не слышал» с известными.
        unknown, _r2, unknown_conf = repl_learn(
            "что ты слышал про шелест", state)
        expect("слышал: чужое имя — честно с известными",
               "Про «шелест» я ничего не слышал" in unknown
               and "«гудок.wav»" in unknown and "мох" not in unknown,
               unknown[:200])
        expect("слышал: чужое имя — «не уверен»",
               unknown_conf == "не уверен", unknown_conf)
        # Пустая аудиотека — честно пусто.
        empty = AppState(ram=True)
        nothing, _r3, _c3 = repl_learn("что ты слышал", empty)
        expect("слышал: пустая аудиотека — честно пусто",
               "Звуков я ещё не слышал — положите WAV" in nothing,
               nothing[:150])
        # Порядок мышления: вопрос о картинке не сломан звуком раньше.
        picture, _r4, _c4 = repl_learn("что на картинке мох1", state)
        expect("слышал: вопрос о картинке — по-прежнему зрение",
               "На картинке «мох1.ppm»" in picture and "«мох»" in picture,
               picture[:200])
        # Явное намерение слуха главнее совпадения имени с картинкой.
        clash, _r5, _c5 = repl_learn("что ты слышал про мох", state)
        expect("слышал: «про мох» — слух честно не слышал "
               "(имя картинки не подменяет слух)",
               "Про «мох» я ничего не слышал" in clash
               and "«гудок.wav»" in clash, clash[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 89): оба взгляда живым запуском."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage89e_"))
    op = root / "опыт"
    op.mkdir()
    try:
        _pictures(root)
        _video(root)
        _sound(root)
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("мох1 это мох", "мох2 это мох",
                           "что ты видел", "что ты слышал", "выход"):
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
        seen = [line for line in out.splitlines()
                if "Агни>" in line and "Я видел" in line]
        expect("сквозная: «что ты видел» называет и видео",
               any("и 1 видео: «течение»" in line for line in seen),
               seen[-1][:250] if seen else "")
        heard = [line for line in out.splitlines()
                 if "Агни>" in line and "Я слышал" in line]
        expect("сквозная: «что ты слышал» — список звуков",
               any("«гудок.wav»" in line and "(из звука)" in line
                   for line in heard),
               heard[-1][:250] if heard else "")
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 89 одной функцией (прецедент stage88)."""
    check_seen_videos()
    check_seen_plain()
    check_heard()
    check_e2e()
