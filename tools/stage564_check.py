# -*- coding: utf-8 -*-
"""Проверки этапа 564 — ЖИЗНЬ УМА БЕЗ ЧЕЛОВЕКА (agi/mind/life.py — владение папкой ума, передача,
дневник, порождение; agi/life.py — процесс жизни; voice.py — консоль забирает папку и передаёт её).

Что доказывает (своя папка данных, без сети):
1. Замки без процессов: второй захват отклонён; удар обновляет поля своего замка; чужой живой
   замок не бьётся, не снимается и не захватывается; мёртвый владелец и старый удар — замок
   снимается сам; живой замок другой консоли не отнимается; дневник читается один раз.
2. Настоящий процесс жизни (python -m agi.life): за отведённые секунды кора делает шаги и
   читает предметы (удар замка растёт); после просьбы об остановке ум записан и читается с тем
   же числом шагов; дневник и строка баннера непустые.
3. Передача: пока жизнь идёт, take_over останавливает её за потолок ожидания и снимает замок,
   консоль захватывает папку; новая жизнь в занятую папку уходит сразу и ничего не записывает.
4. Отрицательные контроля: AGI_LIFE=0 — процесс уходит сразу без замка и дневника, spawn
   возвращает None; без просьбы жизнь продолжает расти (шаги между ударами растут); настоящий
   spawn (отсоединённый процесс) живёт, делает шаги и останавливается просьбой.
Запуск: python3 tools/stage564_check.py (из корня репозитория).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage564_")
os.environ["AGI_PRACTICE"] = "0"

import checklib  # noqa: F402,E402 — окружение мастерской
from agi.mind import life  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FAILED = []
PASSED = []
START_SECONDS = 45.0     # сколько ждать первых шагов коры (рождение Башни, разгон ядра, первая порция опыта)
GROW_SECONDS = 30.0      # сколько ждать роста шагов между ударами
STOP_SECONDS = 40.0      # потолок добровольной остановки и записи ума


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def _env(data: Path, **extra) -> dict:
    """Среда процесса жизни в проверке: своя папка данных, без сети, жизнь разрешена, полная модель."""
    env = dict(os.environ, AGI_DATA=str(data), AGI_NONET="1", PYTHONIOENCODING="utf-8", PYTHONPATH=str(ROOT))
    for name in ("AGI_LIFE", "AGI_STREAM_TINY"):
        env.pop(name, None)
    env["AGI_LIFE"] = extra.pop("AGI_LIFE", "1")   # stdin процесса — не терминал: жизнь разрешена явно
    env.update(extra)
    return env


def _launch(data: Path, **env_extra) -> subprocess.Popen:
    """Запустить процесс жизни ребёнком проверки (не отсоединённым — чтобы уборка была верной);
    stdin — не терминал, поэтому жизнь разрешена явно (AGI_LIFE=1, если не задано иное)."""
    log = open(data / "life.out", "ab")
    proc = subprocess.Popen([sys.executable, "-m", "agi.life"], cwd=str(ROOT), env=_env(data, **env_extra),
                            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    log.close()
    return proc


def _log(where: Path) -> str:
    """Хвост журнала процесса жизни (для строки провала)."""
    try:
        return (where / "life.log").read_text(encoding="utf-8", errors="replace")[-200:] if (where / "life.log").exists() \
            else (where / "life.out").read_text(encoding="utf-8", errors="replace")[-200:]
    except OSError:
        return ""


def _wait(cond, seconds: float) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.2)
    return bool(cond())


def _lock(folder) -> dict:
    return life._read(folder) or {}


def _finish(proc) -> None:
    """Уборка: живой процесс — завершить (его потери — только несохранённые шаги этой проверки)."""
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()


def _write_lock(folder, **fields) -> None:
    (Path(folder) / life.LOCK).write_text(json.dumps(fields), encoding="utf-8")


def check_locks() -> None:
    """Замок, удар и дневник — без всяких процессов."""
    folder = Path(os.environ["AGI_DATA"]) / "locks"
    check("замок: первый захват — наш", life.claim(folder))
    check("замок: второй захват того же процесса отклонён", not life.claim(folder))
    check("удар: поля обновлены в свой замок", life.beat(folder, steps=5) and _lock(folder).get("steps") == 5)
    check("owns: замок этого процесса", life.owns(folder))
    life.release(folder)
    check("release: свой замок снят", not (folder / life.LOCK).exists())
    now = time.time()
    _write_lock(folder, pid=99999999, who=life.LIFE, beat=now)
    check("мёртвый владелец: не «живой», захват снимает замок сам", not life.living(folder) and life.claim(folder))
    life.release(folder)
    _write_lock(folder, pid=os.getpid(), who=life.LIFE, beat=now - 1000)
    check("старый удар: жизнь считается погибшей, замок снимается", not life.living(folder) and life.claim(folder))
    life.release(folder)
    parent = os.getppid()
    if parent > 0:
        _write_lock(folder, pid=parent, who=life.LIFE, beat=now, steps=3)
        check("живая жизнь (другой живой процесс, свежий удар): living — истина", life.living(folder))
        check("чужой замок: не наш — не бьётся", not life.owns(folder) and not life.beat(folder, steps=99)
              and _lock(folder).get("steps") == 3)
        life.release(folder)
        check("чужой замок не снимается release", (folder / life.LOCK).exists())
        check("папка с живым чужим замком не захватывается", not life.claim(folder))
        (folder / life.LOCK).unlink()
    _write_lock(folder, pid=os.getpid(), who=life.CONSOLE, beat=0)
    check("живой замок другой консоли не отнимается", not life.take_over(folder, wait=0.5) and (folder / life.LOCK).exists())
    (folder / life.LOCK).unlink()
    life.ask_stop(folder)
    check("флаг остановки: просьба видна и снимается", life.stop_asked(folder) and (life.clear_stop(folder) or True)
          and not life.stop_asked(folder))
    check("баннер без жизни: пустая строка", life.report(folder) == "")
    life.diary(folder, steps=0, tokens=0)
    check("баннер без шагов и предметов: пустая строка (жизнь ничего не успела)", life.report(folder) == "")
    life.diary(folder, steps=4512, tokens=30114, seconds=3790, saves=3)
    line = life.report(folder)
    check("баннер читает дневник: время, шаги коры, предметы, записи",
          "1 ч 3 мин" in line and "4512 шагов коры" in line and "прочитано 30114 предметов" in line and "записей 3" in line, line)
    check("дневник снят: повторно баннер пуст", life.report(folder) == "" and not (folder / life.DIARY).exists())


def check_process() -> None:
    """Настоящий процесс жизни: шаги коры, запись ума, передача консоли, занятая папка."""
    data = Path(tempfile.mkdtemp(prefix="agi_stage564_life_"))
    folder = data / "ум"
    proc = _launch(data)
    try:
        began = time.monotonic()
        first = _wait(lambda: _lock(folder).get("steps", 0) > 0, START_SECONDS)
        held = _lock(folder)
        check("жизнь: кора делает шаги в отдельном процессе", first,
              "шагов {} за {:.0f} с; журнал: {}".format(held.get("steps"), time.monotonic() - began, _log(data)))
        check("жизнь: замок принадлежит процессу жизни", held.get("pid") == proc.pid and held.get("who") == life.LIFE)
        check("жизнь: опыт прочитан (предметы растут)", held.get("tokens", 0) > 0, "предметов {}".format(held.get("tokens")))
        seen = held.get("steps", 0)
        grew = _wait(lambda: _lock(folder).get("steps", 0) >= seen + 5, GROW_SECONDS)
        check("отрицательный контроль: без просьбы жизнь растёт (шаги между ударами)", grew,
              "было {}, стало {}".format(seen, _lock(folder).get("steps")))
        seen = max(seen, _lock(folder).get("steps", 0))
        began = time.monotonic()
        took = life.take_over(folder, wait=STOP_SECONDS)
        check("передача: консоль забирает папку у живой жизни, замок снят", took and not life.living(folder)
              and not (folder / life.LOCK).exists(), "{:.1f} с".format(time.monotonic() - began))
        check("передача: процесс жизни записал ум и вышел сам", proc.wait(STOP_SECONDS) == 0)
        diary = life._json(folder, life.DIARY) or {}
        check("дневник жизни: шаги, предметы, время и записи",
              diary.get("steps", 0) >= seen and diary.get("tokens", 0) > 0 and diary.get("seconds", 0) > 0
              and diary.get("saves", 0) >= 1, str(diary))
        line = life.report(folder)
        check("баннер следующей встречи читает дневник и снимает его",
              "ум жил один" in line and "шаг" in line and life.report(folder) == "", line)
        mind = Mind(str(folder))
        check("ум записан жизнью и читается с тем же числом шагов коры",
              mind.load() and mind.deep.steps >= seen and mind.tokens > 0,
              "шагов {}, предметов {}".format(mind.deep.steps, mind.tokens))
        check("консоль захватывает освободившуюся папку", life.claim(folder, life.CONSOLE) and not life.living(folder))
        check("дневник снят баннером", not (folder / life.DIARY).exists())
        second = _launch(data)
        try:
            check("жизнь в занятую папку уходит сразу, ничего не записывая",
                  second.wait(15) == 0 and not (folder / life.DIARY).exists()
                  and _lock(folder).get("pid") == os.getpid())
        finally:
            _finish(second)
        life.release(folder)
    finally:
        _finish(proc)
        shutil.rmtree(str(data), ignore_errors=True)


def check_controls() -> None:
    """Выключатели и настоящее порождение (отсоединённый процесс)."""
    data = Path(tempfile.mkdtemp(prefix="agi_stage564_off_"))
    folder = data / "ум"
    proc = _launch(data, AGI_LIFE="0")
    try:
        check("AGI_LIFE=0: процесс жизни уходит сразу, без замка и дневника",
              proc.wait(15) == 0 and not (folder / life.LOCK).exists() and not (folder / life.DIARY).exists())
    finally:
        _finish(proc)
    os.environ["AGI_LIFE"] = "0"
    try:
        check("AGI_LIFE=0: spawn не порождает жизнь", life.spawn(ROOT, folder) is None)
    finally:
        os.environ.pop("AGI_LIFE", None)
    check("spawn без папки — None", life.spawn(ROOT, None) is None)
    saved = {name: os.environ.pop(name, None) for name in ("AGI_DATA", "AGI_NONET", "AGI_LIFE", "AGI_STREAM_TINY")}
    os.environ["AGI_DATA"], os.environ["AGI_NONET"], os.environ["AGI_LIFE"] = str(data), "1", "1"   # stdin проверки не терминал: жизнь разрешена явно
    child = life.spawn(ROOT, folder)
    try:
        check("spawn: процесс жизни порождён (python -m agi.life)", child is not None)
        ok = _wait(lambda: _lock(folder).get("pid") == getattr(child, "pid", -1) and _lock(folder).get("steps", 0) > 0,
                   START_SECONDS)
        check("spawn: жизнь без консоли делает шаги коры", ok, _log(folder))
        life.ask_stop(folder)
        check("spawn: жизнь останавливается просьбой и выходит", _wait(lambda: child.poll() is not None, STOP_SECONDS),
              "код {}".format(child.poll()))
    finally:
        _finish(child)
        shutil.rmtree(str(data), ignore_errors=True)
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def run_all() -> None:
    """Все проверки этапа 564."""
    check_locks()
    check_process()
    check_controls()
    print("stage564: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
