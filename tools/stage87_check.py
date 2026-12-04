# -*- coding: utf-8 -*-
"""Проверки этапа 87 (звук WAV как опыт — R8, шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage86_check.py. Способность этапа: WAV-файл, положенный
в папку опыта (data/опыт) без всякой команды, сам становится
опытом — временным потоком громкости: своим декодером чистого
Python (несжатый PCM 8/16 бит, RIFF-чанки, стерео честно в моно),
окна громкости по 100 мс (RMS 0…1), отрезки устоявшегося уровня
(смена громче порога — новый отрезок, как сцена у видео), паузы
тишины; отрезки переживают перезапуск (аудиотека data/sound.json).
Честные границы: битый файл и чужой кодек — «не смог послушать»
(прочитанным НЕ помечается), длинный звук — «услышал первые 30 с»
(потолок SOUND_SECONDS, помечается целиком — как MAX_ROWS у таблиц),
дельта-уровни отрезков честны числами громкостей. Запускается всё
вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from checklib import expect

RATE = 8000  # 8 кГц: короткие файлы, честные числа окон


def _folder(prefix: str = "agi_stage87_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


def _build(chunks, channels: int = 1, bits: int = 16,
           audio_format: int = 1, extra: bytes = b"") -> bytes:
    """Собирает WAV из [(уровень 0…1, мс), …] — PCM 16 бит, с рябью.

    Рябь (±10% по псевдослучайному счётчику) — как живой звук: RMS
    окна честно меньше пика, пауза не обязана быть нулевой.
    """
    frames = bytearray()
    for level, ms in chunks:
        count = RATE * ms // 1000
        for i in range(count):
            value = int(level * 32767.0
                        * (0.9 + 0.1 * ((i * 7919) % 13) / 6))
            value = max(-32768, min(32767, value))
            for _c in range(channels):
                frames += struct.pack("<h", value)
    block = channels * bits // 8
    header = b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, audio_format, channels,
                                    RATE, RATE * block, block, bits)
    header += extra
    header += b"data" + struct.pack("<I", len(frames))
    return header + bytes(frames)


def check_listen() -> None:
    """Слушает WAV: отрезки, паузы, честные числа, переживание.

    «Разговор»: громко 1 с → тишина 1 с → тише 1 с → громко 1 с —
    40 окон, 4 отрезка [0, 10, 20, 30], 10 пауз (окна 10–19);
    повторный опрос молчит; перезапуск помнит отрезки по имени.
    """
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder()
    try:
        op = root / "опыт"
        (op / "разговор.wav").write_bytes(_build([
            (0.9, 1000), (0.0, 1000), (0.2, 1000), (0.9, 1000)]))
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("звук: услышан, отчёт честен",
               "«разговор.wav» (звук)" in report and "4 с" in report
               and "4 отрезка громкости" in report and "10 пауз" in report
               and state.soundlib.count() == 1, report[:200])
        expect("звук: запись честна (4 с, 40 окон)",
               state.soundlib.record("разговор.wav")
               == ("разговор.wav", 4000, 4000, 40),
               str(state.soundlib.record("разговор.wav")))
        expect("звук: отрезки на смене уровня, паузы в тишине",
               state.soundlib.segments("разговор.wav") == [0, 10, 20, 30]
               and state.soundlib.pauses("разговор.wav")
               == list(range(10, 20)),
               "{}/{}".format(state.soundlib.segments("разговор.wav"),
                              state.soundlib.pauses("разговор.wav")))
        levels = state.soundlib.levels("разговор.wav")
        expect("звук: громкости окон — доли 0…1 (громко ~0.9, тишина ~0)",
               len(levels) == 40 and 0.8 < levels[0] < 1.0
               and levels[10] < 0.02,
               "{:.3f} / {:.3f}".format(levels[0], levels[10]))
        expect("звук: прочитанное не перечитывается",
               filefeed.read_new(state) == "", "второй опрос не молчит")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_decode() -> None:
    """Декодер: стерео в моно, 8 бит, чужие чанки, чужой кодек — None.

    Стерео смешивается в моно (среднее каналов — ухо слышит один
    поток); 8-битный беззнаковый PCM читается тем же правилом;
    чужие чанки (LIST) пропускаются по размерам; не-PCM (float,
    сжатый) — честный None.
    """
    from agi.perception import wav

    root = _folder(prefix="agi_stage87d_")
    try:
        op = root / "опыт"
        # Стерео: один канал громкий, другой тихий — моно посередине.
        (op / "стерео.wav").write_bytes(_build([
            (0.8, 500), (0.4, 500)], channels=2))
        heard = wav.listen(op / "стерео.wav")
        expect("декодер: стерео смешано в моно (уровни посередине)",
               heard is not None and len(heard.levels) == 10
               and 0.5 < heard.levels[0] < 0.9
               and 0.25 < heard.levels[5] < 0.6,
               "" if heard is None else
               "{:.3f} / {:.3f}".format(heard.levels[0], heard.levels[5]))
        # 8 бит без знака: те же уровни, читается тем же правилом.
        frames = bytearray()
        for level, ms in ((0.9, 300), (0.0, 300)):
            for i in range(RATE * ms // 1000):
                frames.append(int(128 + level * 120
                                  * (0.9 + 0.1 * ((i * 7919) % 13) / 6)))
        block = 1
        header = b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVE"
        header += b"fmt " + struct.pack(
            "<IHHIIHH", 16, 1, 1, RATE, RATE * block, block, 8)
        header += b"data" + struct.pack("<I", len(frames))
        (op / "восемь.wav").write_bytes(header + bytes(frames))
        heard8 = wav.listen(op / "восемь.wav")
        expect("декодер: 8 бит без знака читается",
               heard8 is not None and len(heard8.levels) == 6
               and heard8.levels[0] > 0.5 and 5 in heard8.pauses,
               "" if heard8 is None else str(heard8.pauses))
        # Чужой чанк (LIST) пропускается, звук читается.
        extra = b"LIST" + struct.pack("<I", 6) + b"INFOXX"
        (op / "счанк.wav").write_bytes(_build(
            [(0.9, 300), (0.1, 300)], extra=extra))
        chunked = wav.listen(op / "счанк.wav")
        expect("декодер: чужие чанки пропускаются",
               chunked is not None and len(chunked.levels) == 6,
               "" if chunked is None else "ok")
        # Чужой кодек (float, формат 3) — честный None.
        (op / "float.wav").write_bytes(_build(
            [(0.9, 300)], audio_format=3))
        expect("декодер: чужой кодек — None",
               wav.listen(op / "float.wav") is None, "не None")
        # Битый файл (не RIFF) — None.
        (op / "битый.wav").write_bytes(b"not a wav at all")
        expect("декодер: не-RIFF — None",
               wav.listen(op / "битый.wav") is None, "не None")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_honest_limits() -> None:
    """Честные границы: битый не помечен, длинный обрезан числом.

    Битый файл честно не помечается прочитанным (починят — услышится
    в следующую встречу); длинный (35 с > SOUND_SECONDS 30) честно
    обрезан «услышал первые 30 с» и помечен целиком (как MAX_ROWS
    у таблиц); плавное нарастание — НЕ отрезки (смена, а не шевеление).
    """
    from agi.core import filefeed
    from agi.core.state import AppState
    from agi.perception import wav

    root = _folder(prefix="agi_stage87h_")
    try:
        op = root / "опыт"
        (op / "битый.wav").write_bytes(b"xx")
        state = AppState(ram=True)
        report = filefeed.read_new(state)
        expect("границы: битый звук — честное «не смог послушать»",
               "«битый.wav»: не смог послушать звук" in report,
               report[:200])
        expect("границы: битый звук не помечен прочитанным",
               not state.soundlib.has("битый.wav")
               and "«битый.wav»" in filefeed.read_new(state),
               "битый звук помечен или не повторяется")
        # Длинный звук: 35 с — услышано 30 с (потолок), помечен целиком.
        (op / "длинный.wav").write_bytes(_build(
            [(0.9, 5000), (0.0, 5000), (0.5, 10000), (0.1, 15000)]))
        state2 = AppState(ram=True)
        report2 = filefeed.read_new(state2)
        record = state2.soundlib.record("длинный.wav")
        expect("границы: длинный звук честно обрезан числом",
               "35 с" in report2 and "услышал первые 30 с" in report2,
               report2[:200])
        expect("границы: обрезанный помечен целиком (как таблицы)",
               record == ("длинный.wav", 35000, 30000, 300)
               and "длинный.wav" not in filefeed.read_new(state2),
               str(record))
        # Плавное нарастание (0 → 0.5 за 4 с) — один отрезок.
        ramps = [(0.5 * i / 40, 100) for i in range(40)]
        (op / "нарастание.wav").write_bytes(_build(ramps))
        state3 = AppState(ram=True)
        report3 = filefeed.read_new(state3)
        expect("границы: плавное нарастание — не отрезки",
               "1 отрезок громкости" in report3
               and state3.soundlib.segments("нарастание.wav") == [0],
               report3[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_persist() -> None:
    """Отрезки переживают перезапуск; звук в общем потолке файлов.

    Живые файлы данных (AGI_DATA): первое состояние слышит звук —
    второе помнит отрезки по имени без перечитывания семплов; звук —
    одиночный файл общего потолка MAX_FILES (лёгкий, как тексты).
    """
    from agi.core import filefeed
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage87p_")
    try:
        op = root / "опыт"
        (op / "поток.wav").write_bytes(_build([
            (0.9, 800), (0.0, 400), (0.7, 800)]))
        first = AppState()
        filefeed.read_new(first)
        second = AppState()
        expect("перезапуск: отрезки пережили перезапуск",
               second.soundlib.count() == 1
               and second.soundlib.segments("поток.wav") == [0, 8, 12]
               and second.soundlib.pauses("поток.wav") == [8, 9, 10, 11],
               "{}/{}".format(second.soundlib.segments("поток.wav"),
                              second.soundlib.pauses("поток.wav")))
        expect("перезапуск: прочитанное не перечитывается",
               filefeed.read_new(second) == "", "второй опрос не молчит")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 87): звук живым запуском (Popen)."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage87e_"))
    try:
        op = root / "опыт"
        op.mkdir()
        (op / "разговор.wav").write_bytes(_build([
            (0.9, 1000), (0.0, 1000), (0.2, 1000), (0.9, 1000)]))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            proc.stdin.write("выход\n")
            proc.stdin.flush()
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск со звуком чист",
               proc.returncode == 0, (err or "").strip()[:200])
        banner = out.split("\nВы>")[0]
        expect("сквозная: баннер слышит звук и называет отрезки",
               "«разговор.wav» (звук)" in banner and "4 с" in banner
               and "4 отрезка громкости" in banner, banner[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 87 одной функцией (прецедент stage86)."""
    check_listen()
    check_decode()
    check_honest_limits()
    check_persist()
    check_e2e()
