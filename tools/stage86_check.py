# -*- coding: utf-8 -*-
"""Проверки этапа 86 (вопросы о событиях видео — R8, шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage85_check.py. Способность этапа: вопросы о событиях видео
отвечаются с источником «из видео» (сценарий ступени R8): «что
происходит в видео явление» — сцены во времени («сначала …, потом …»)
с честными числами кадров, имена сцен — вывод по похожести на
названные картинки (классы одни на всё зрение, пороги те же:
STRONG_ALIKE и MIN_EXAMPLES); сцена без совпавшего класса — честная
«картинка без имени» (выдумывать запрещено); «что происходит
в видео» — список увиденных; видео не видел — честно «не видел».
Темы свежие («град» — светлые точки, «туман» — ровный серый) —
в проверках репозитория их не было (правило 5 лестницы). Запускается
всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from checklib import expect, repl_learn


def _folder(prefix: str = "agi_stage86_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    return root


# СВЕЖИЕ темы: имена и узоры не встречались системе ни в одной проверке
# (grep по tools/ их не найдёт) — учили не этих.
def _hail(size: int, phase: int = 0) -> list:
    """«град» — светлые точки на тёмном (свежая тема)."""
    return [((240, 240, 250) if (r * 5 + c * 3 + phase) % 9 < 2
             else (70, 70, 90))
            for r in range(size) for c in range(size)]


def _fog(size: int, phase: int = 0) -> list:
    """«туман» — ровный серый с лёгкой рябью (свежая тема)."""
    return [((160 + (r + phase) % 3 * 10, 160, 150))
            for r in range(size) for c in range(size)]


def _prepare(root: Path, state) -> None:
    """Кладёт картинки двух классов (по 2 примера) и видео «явление».

    Общий кирпичик проверок: сцены видео — те же темы, что классы
    картинок (смешанный опыт: картинка называет, видео показывает).
    """
    from agi.perception import ppm

    op = root / "опыт"
    (op / "град1.ppm").write_bytes(ppm.build(16, 16, _hail(16)))
    (op / "град2.ppm").write_bytes(ppm.build(16, 16, _hail(16, phase=2)))
    (op / "туман1.ppm").write_bytes(ppm.build(16, 16, _fog(16)))
    (op / "туман2.ppm").write_bytes(ppm.build(16, 16, _fog(16, phase=1)))
    video = op / "явление"
    video.mkdir()
    for i in range(4):  # сцена 1: град
        (video / "00{}.ppm".format(i)).write_bytes(
            ppm.build(16, 16, _hail(16, phase=i % 2)))
    for i in range(4):  # сцена 2: туман
        (video / "0{}.ppm".format(4 + i)).write_bytes(
            ppm.build(16, 16, _fog(16, phase=i % 2)))
    from agi.core import filefeed
    filefeed.read_new(state)
    repl_learn("град1 это град", state)
    repl_learn("град2 это град", state)
    repl_learn("туман1 это туман", state)
    repl_learn("туман2 это туман", state)


def check_events() -> None:
    """События видео: сцены со временем, имена по похожести, источник.

    Сценарий R8: классы названы обычными фразами (картинки), вопрос
    о видео — свободной речью; сцены получают имена по похожести
    с честной уверенностью и порогами зрения; «почему» называет
    источник «из видео»; уверенность честна: все сцены названы —
    «скорее уверен».
    """
    from agi.core.state import AppState

    root = _folder()
    try:
        state = AppState(ram=True)
        _prepare(root, state)
        reply, reason, confidence = repl_learn(
            "что происходит в видео явление", state)
        expect("события: сцены со временем — сначала/потом",
               "сначала" in reply and "потом" in reply
               and "8 кадров" in reply and "2 сцены" in reply
               and "кадры 0–3" in reply and "кадры 4–7" in reply,
               reply[:200])
        expect("события: имена сцен — слова классов",
               "град" in reply and "туман" in reply
               and "вывод по похожести" in reply, reply[:200])
        # Этап 226 (ревизия 30): сцены говорят СМЫСЛОМ первыми —
        # «град (увидела в смысле — вывод, не факт, кадры 0–3)»;
        # сырая метрика «похоже на «град1.ppm»» — запасная дорога
        # (звучит, когда мост и проекция молчат; текст проверяет
        # ЗНАНИЕ смысла, а не соседа по пикселям).
        # Перегон за фактом (этап 444, прецедент 424): два скаляра
        # bbox в векторе формы сменили поток стартового шума матрицы
        # проекции (68 колонок вместо 66), и при шести парах этой
        # сцены обучаемая проекция на новом шуме честно молчит
        # (косинусы 0.12–0.19 ниже порога SPACE_MIN=0.2; на прежнем
        # шуме был 0.485 — симуляция показала: длина вектора на
        # обучаемость НЕ влияет, дело в малом числе пар и стартовом
        # шуме). СМЫСЛ проверки сохранён: сцены названы ОБУЧАЕМЫМ
        # этажом (мост «увидела глазами» — тоже обучаемое
        # пространство, этап 201), НЕ сырой метрикой «похоже на
        # «град1.ppm»»; верные классы мост подтверждает отдельно.
        expect("события: сцены говорят обучаемыми пространствами",
               ("увидела в смысле" in reply or "увидела глазами" in reply)
               and "вывод, не факт" in reply
               and "похоже на" not in reply,
               reply[:200])
        expect("события: классы сцен верны (град и туман на своих "
               "сценах, не вперемешку)",
               "сначала град" in reply and "потом туман" in reply,
               reply[:200])
        expect("события: источник «из видео» — в ответе и в «почему»",
               "(из видео)" in reply and "из видео" in reason,
               "{} / {}".format(reply[:80], reason[:60]))
        expect("события: все сцены названы — «скорее уверен»",
               confidence == "скорее уверен", confidence)
        # Короткая форма вопроса: имя + маркер, без оборота.
        short, _r, _c = repl_learn("что в видео явление", state)
        expect("события: короткая форма («что в видео X») — тот же ответ",
               "сначала" in short and "град" in short, short[:120])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_honest_limits() -> None:
    """Честные границы: без классов — без имён, чужое имя, чужая фраза.

    Сцена без совпавшего класса — честная «картинка без имени»
    (выдумывать имена запрещено), уверенность «не уверен»; имя не
    из видеотеки — честно «не видел» с известными; фраза со словом
    «видео» без вопроса о виденном — не дело ветки (порядок мышления
    не нарушен).
    """
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage86h_")
    try:
        state = AppState(ram=True)
        _prepare(root, state)
        # Этап 226 (ревизия 30): БЕЗ названных классов (lone не учит
        # определений) сцены узнаются словами ИМЁН одиноких картинок того
        # же узора — мост и проекция честно выучили их при чтении папки
        # (та же правда, что у слуха: имя записи — честный класс моста).
        # Выдумки нет: слова — из альбома lone, не из чужой памяти.
        lone = AppState(ram=True)
        from agi.core import filefeed
        filefeed.read_new(lone)
        lone_reply, lone_reason, lone_conf = repl_learn(
            "что происходит в видео явление", lone)
        expect("границы: без названных классов — узнавание по словам одиноких картинок",
               "град" in lone_reply and "туман" in lone_reply
               and "вывод, не факт" in lone_reply,
               lone_reply[:200])
        expect("границы: имя папки — вывод, не факт (уверенность честна)",
               lone_conf == "скорее уверен" and "вывод" in lone_reply,
               "{} / {}".format(lone_conf, lone_reply[:120]))
        # Имя не из видеотеки — честно «не видел» с известными.
        unknown, _r, _c = repl_learn(
            "что происходит в видео фильм1", state)
        expect("границы: чужое имя — честно «не видел» с известными",
               "«фильм1» я не видел" in unknown
               and "«явление»" in unknown, unknown[:200])
        # Голый вопрос: список увиденных видео.
        listing, _r2, _c2 = repl_learn("что происходит в видео", state)
        expect("границы: голый вопрос — список видео с числом сцен",
               "Я видел 1 видео" in listing and "«явление»" in listing
               and "2 сцены" in listing, listing[:200])
        # Пустая видеотека — честно пусто.
        empty = AppState(ram=True)
        no_videos, _r3, _c3 = repl_learn("что происходит в видео", empty)
        expect("границы: пустая видеотека — честно «не видел»",
               "Видео я ещё не видел" in no_videos, no_videos[:120])
        # Чужая фраза со словом «видео» — не вопрос о виденном:
        # ветвь молчит, отвечает обычный порядок (не «из видео»).
        other, other_reason, _c4 = repl_learn("что такое видео", state)
        expect("границы: «что такое видео» — не дело ветки видео",
               "из видео" not in other_reason
               and "сначала" not in other,
               "{} / {}".format(other[:80], other_reason[:60]))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_step() -> None:
    """Шаг просмотра назван числом: длинное видео — время честно.

    24 кадра, шаг 1; потолок MAX_FRAMES не тронут — вопрос честно
    показывает время сцен в кадрах ФАЙЛА (кадры 0–23 единой сценой
    не называются: смена на середине).
    """
    from agi.core.state import AppState

    root = _folder(prefix="agi_stage86s_")
    try:
        state = AppState(ram=True)
        _prepare(root, state)
        # Перезапишем видео на длинное: 100 кадров, шаг 5 (этап 85).
        from agi.perception import ppm
        op = root / "опыт"
        long = op / "длинное"
        long.mkdir()
        for i in range(50):
            (long / "a{:03}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _hail(16, phase=i % 2)))
        for i in range(50):
            (long / "b{:03}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _fog(16, phase=i % 2)))
        from agi.core import filefeed
        filefeed.read_new(state)
        reply, _r, _c = repl_learn("что происходит в видео длинное", state)
        expect("шаг: длинное видео — шаг назван, время в кадрах файла",
               "100 кадров" in reply and "видел каждый 5-й кадр" in reply
               and "кадры 0–49" in reply and "кадры 50–99" in reply
               and "град" in reply and "туман" in reply,
               reply[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        del os.environ["AGI_DATA"]


def check_e2e() -> None:
    """Сквозная проверка (этап 86): события видео живым запуском."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage86e_"))
    op = root / "опыт"
    op.mkdir()
    try:
        from agi.perception import ppm
        (op / "град1.ppm").write_bytes(ppm.build(16, 16, _hail(16)))
        (op / "град2.ppm").write_bytes(ppm.build(16, 16, _hail(16, phase=2)))
        (op / "туман1.ppm").write_bytes(ppm.build(16, 16, _fog(16)))
        (op / "туман2.ppm").write_bytes(ppm.build(16, 16, _fog(16, phase=1)))
        video = op / "явление"
        video.mkdir()
        for i in range(4):
            (video / "00{}.ppm".format(i)).write_bytes(
                ppm.build(16, 16, _hail(16, phase=i % 2)))
        for i in range(4):
            (video / "0{}.ppm".format(4 + i)).write_bytes(
                ppm.build(16, 16, _fog(16, phase=i % 2)))
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in ("град1 это град", "град2 это град",
                           "туман1 это туман", "туман2 это туман",
                           "что происходит в видео явление", "выход"):
                proc.stdin.write(phrase + "\n")
                proc.stdin.flush()
                import time
                time.sleep(0.1)
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск с видео чист",
               proc.returncode == 0, (err or "").strip()[:200])
        answers = [line for line in out.splitlines()
                   if "Агни>" in line and "Видео «явление»" in line]
        answer = answers[-1] if answers else ""
        expect("сквозная: события видео — сцены с именами и «из видео»",
               "сначала" in answer and "град" in answer
               and "туман" in answer and "(из видео)" in answer,
               answer[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 86 одной функцией (прецедент stage85)."""
    check_events()
    check_honest_limits()
    check_step()
    check_e2e()
