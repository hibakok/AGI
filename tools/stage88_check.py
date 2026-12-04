# -*- coding: utf-8 -*-
"""Проверки этапа 88 (вопросы о событиях звука — R8, шаг 4).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage87_check.py. Способность этапа: вопросы о событиях звука
отвечаются с источником «из звука» (сценарий ступени R8): «что
происходит в звуке пение» — отрезки громкости и паузы со временем
(«сначала звучит (0–1 с), потом пауза …») и СРАВНИТЕЛЬНОЙ честностью
(«потом громче»/«потом тише» — к прошлому отрезку; «громко» без
сравнения — выдумка, её в ответе нет); «что происходит в звуке» —
список услышанных; звук не слышал — честно «не слышал»; «что такое
звук» — не дело ветви (обычный вопрос о слове). Тема свежая («пение»
— в проверках репозитория не встречалась, правило 5 лестницы).
Запускается всё вместе: python tools/selfcheck.py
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


def _folder(prefix: str = "agi_stage88_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _build(chunks) -> bytes:
    """Собирает WAV из [(уровень 0…1, мс), …] — PCM 16 бит, с рябью.

    Рябь (±10% по псевдослучайному счётчику) — как живой звук: RMS
    окна честно меньше пика, пауза не обязана быть нулевой (тот же
    строитель, что у этапа 87).
    """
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


def _prepare(root: Path, state) -> None:
    """Кладёт звук «пение» в папку опыта и слушает его.

    Громко 1 с -> тишина 1 с -> громко 1 с -> тише 1 с: все четыре
    слова событий — «звучит», «пауза», «громче», «тише» — честны
    в одном звуке (сравнительная честность проверяется целиком).
    """
    from agi.core import filefeed

    op = root / "опыт"
    (op / "пение.wav").write_bytes(_build([
        (0.9, 1000), (0.0, 1000), (0.9, 1000), (0.4, 1000)]))
    filefeed.read_new(state)


def check_events() -> None:
    """События звука: отрезки и паузы со временем, источник, честность.

    Сценарий R8: вопрос о звуке — свободной речью; события — измеренные
    громкости аудиотеки («сначала звучит», «потом пауза», «потом
    громче», «потом тише» — сравнительно с прошлым отрезком);
    «почему» называет источник «из звука»; «громко» без сравнения
    в ответе нет (выдумка запрещена).
    """
    from agi.core.state import AppState

    root = _folder()
    try:
        state = AppState(ram=True)
        _prepare(root, state)
        reply, reason, confidence = repl_learn(
            "что происходит в звуке пение", state)
        expect("события: все четыре слова событий со временем",
               "сначала звучит (0–1 с)" in reply
               and "потом пауза (1–2 с)" in reply
               and "потом громче (2–3 с)" in reply
               and "потом тише (3–4 с)" in reply, reply[:250])
        expect("события: числа звука в голове ответа",
               "4 с" in reply and "4 отрезка громкости" in reply
               and "10 пауз" in reply, reply[:200])
        expect("события: громкость — только сравнительно, "
               "«громко» без сравнения — выдумка",
               "громко" not in reply.split(), reply[:120])
        expect("события: источник «из звука» — в ответе и в «почему»",
               "(из звука)" in reply and "из звука" in reason
               and "аудиотек" in reason,
               "{} / {}".format(reply[:80], reason[:60]))
        expect("события: уверенность «скорее уверен»",
               confidence == "скорее уверен", confidence)
        # Короткая форма вопроса: имя + маркер, без оборота (как у видео).
        short, _r, _c = repl_learn("что в звуке пение", state)
        expect("события: короткая форма («что в звуке X») — тот же ответ",
               "сначала звучит" in short and "потом тише" in short
               and "(из звука)" in short, short[:150])
        # Полная устная форма имени — с суффиксом файла.
        full, _r2, _c2 = repl_learn(
            "что происходит в звуке пение wav", state)
        expect("события: имя с суффиксом («пение wav») — тот же ответ",
               "сначала звучит" in full and "(из звука)" in full,
               full[:150])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_honest_limits() -> None:
    """Честные границы: чужое имя, список, пусто, чужая речь, ровность.

    Имя не из аудиотеки — честно «не слышал» с известными; голый
    вопрос — список услышанных; пустая аудиотека — честно пусто;
    «что такое звук» — обычный вопрос о слове, не дело ветви (порядок
    мышления не нарушен); один отрезок — «ровно всё время» / «тишина
    всё время» (ровность и тишина честны и без сравнения громкости).
    """
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage88h_")
    try:
        state = AppState(ram=True)
        _prepare(root, state)
        # Имя не из аудиотеки — честно «не слышал» с известными.
        unknown, _r, unknown_conf = repl_learn(
            "что происходит в звуке шелест", state)
        expect("границы: чужое имя — честно «не слышал» с известными",
               "Звук «шелест» я не слышал" in unknown
               and "«пение.wav»" in unknown, unknown[:200])
        expect("границы: чужое имя — «не уверен»",
               unknown_conf == "не уверен", unknown_conf)
        # Голый вопрос — список услышанных звуков.
        listing, _r2, _c2 = repl_learn("что происходит в звуке", state)
        expect("границы: голый вопрос — список звуков с числами",
               "Я слышал 1 звук" in listing and "«пение.wav»" in listing
               and "4 отрезка громкости" in listing and "10 пауз" in listing
               and "(из звука)" in listing, listing[:200])
        # Пустая аудиотека — честно пусто.
        empty = AppState(ram=True)
        nothing, _r3, _c3 = repl_learn("что происходит в звуке", empty)
        expect("границы: пустая аудиотека — честно «не слышал»",
               "Звуков я ещё не слышал" in nothing, nothing[:150])
        # Чужая фраза со словом «звук» — не вопрос о слышанном:
        # ветвь молчит, отвечает обычный порядок (не «из звука»).
        other, other_reason, _c4 = repl_learn("что такое звук", state)
        expect("границы: «что такое звук» — не дело ветви звука",
               "из звука" not in other_reason
               and "сначала" not in other,
               "{} / {}".format(other[:80], other_reason[:60]))
        # Один отрезок: уровень устоялся — «ровно всё время».
        from agi.core import filefeed
        op = root / "опыт"
        (op / "ровно.wav").write_bytes(_build([(0.5, 2000)]))
        state2 = AppState(ram=True)
        filefeed.read_new(state2)
        steady, _r5, _c5 = repl_learn("что происходит в звуке ровно", state2)
        expect("границы: один отрезок — «звучит ровно всё время»",
               "звучит ровно всё время (0–2 с)" in steady
               and "1 отрезок громкости" in steady, steady[:200])
        # Один отрезок тишины — честная «тишина всё время».
        (op / "тихо.wav").write_bytes(_build([(0.0, 1500)]))
        state3 = AppState(ram=True)
        filefeed.read_new(state3)
        silence, _r6, _c6 = repl_learn("что происходит в звуке тихо", state3)
        expect("границы: сплошная тишина — «тишина всё время»",
               "тишина всё время (0–1,5 с)" in silence
               and "15 пауз" in silence, silence[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_time() -> None:
    """Длинный звук: обрезка названа числом, время честно по услышанному.

    32 с > SOUND_SECONDS 30: голова ответа честно помечает «услышал
    первые 30 с», события идут по услышанному времени (последний
    отрезок кончается на 30 с, а не на 32 с — потолок не выдумывает
    времени).
    """
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage88t_")
    try:
        op = root / "опыт"
        (op / "волна.wav").write_bytes(_build([
            (0.9, 16000), (0.4, 16000)]))
        state = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(state)
        reply, _r, _c = repl_learn("что происходит в звуке волна", state)
        expect("время: обрезка названа числом в голове ответа",
               "32 с (услышал первые 30 с)" in reply, reply[:150])
        expect("время: события — по услышанному (до 30 с, не 32 с)",
               "сначала звучит (0–16 с)" in reply
               and "потом тише (16–30 с)" in reply
               and "32 с)" not in reply.split("тише")[0], reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 88): события звука живым запуском."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage88e_"))
    op = root / "опыт"
    op.mkdir()
    try:
        (op / "пение.wav").write_bytes(_build([
            (0.9, 1000), (0.0, 1000), (0.9, 1000), (0.4, 1000)]))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("что происходит в звуке пение", "выход"):
                proc.stdin.write(phrase + "\n")
                proc.stdin.flush()
                time.sleep(0.1)
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск со звуком чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = [line for line in out.splitlines() if "(звук)" in line]
        expect("сквозная: баннер послушал звук до диалога",
               any("«пение.wav»" in line and "4 отрезка громкости" in line
                   for line in banner), banner[-1][:150] if banner else "")
        answers = [line for line in out.splitlines()
                   if "Агни>" in line and "Звук «пение.wav»" in line]
        answer = answers[-1] if answers else ""
        expect("сквозная: события звука — время, сравнения, «из звука»",
               "сначала звучит" in answer and "потом пауза" in answer
               and "потом тише" in answer and "(из звука)" in answer,
               answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 88 одной функцией (прецедент stage87)."""
    check_events()
    check_honest_limits()
    check_time()
    check_e2e()
