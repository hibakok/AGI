# -*- coding: utf-8 -*-
"""ЖИЗНЬ УМА БЕЗ ЧЕЛОВЕКА: владение папкой ума, передача владения, дневник (этап 564).

Зачем: кора ума (Башня, deep.py) училась только в паузах открытой консоли и делила ядра со
второй Башней старого Потока (agi/core/streammind.background_resume), а после прощания учёба
останавливалась вовсе: живая кора видела за день секунды и минуты опыта — отсюда «модель едва
обучена». Теперь после прощания программа порождает отдельный процесс жизни (agi/life.py,
python -m agi.life): он один владеет папкой data/ум, читает ум с диска, добывает опыт искателем
и учит одну кору на всех ядрах, пока включён ПК. Консоль при следующем запуске забирает
владение и честно рассказывает в баннере, чему ум научился без неё.

Владение — файл-замок life.lock в папке ума: {pid, кто, с, удар, шаги, предметы}. Удар
(сердцебиение) — время последней записи; процесс жизни без удара дольше УДАР_МОЛДА считается
погибшим (запись большого ума может идти минуты, поэтому порог велик); замок консоли судят по
живости её процесса. Просьба об остановке — файл-флаг life.stop: процесс жизни видит его,
записывает ум и снимает замок; если замок перестал быть его — ум НЕ записывает (папку забрали).
Дневник life.json — итоги жизни для баннера следующей встречи.

Кирпичики: enabled() -> разрешена ли жизнь (AGI_LIFE=0 — выключено, AGI_LIFE=1 — включено; иначе
только настоящий диалог: stdin — терминал; сквозные запуски с трубой жизни не порождают);
claim(folder, кто) -> True, если замок наш; owns(folder) -> замок этого процесса; release(folder)
— снять свой замок; beat(folder, **поля) -> True, если удар записан в свой замок; living(folder)
-> жив ли процесс жизни; ask_stop(folder) / stop_asked(folder) / clear_stop(folder) — флаг
остановки; take_over(folder, ждать) -> консоль может пользоваться папкой (жизнь остановлена
просьбой, упрямая — завершена; живой замок другой консоли — False); report(folder) -> строка
баннера о прошлой жизни и снимает дневник ("" — жизни не было); diary(folder, **итоги) —
записать дневник; spawn(root, folder) -> Popen процесса жизни или None (прощание консоли).
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

LOCK = "life.lock"        # замок владения папкой ума
STOP = "life.stop"        # флаг-просьба об остановке процесса жизни
DIARY = "life.json"       # дневник жизни: итоги для баннера следующей встречи
LOG = "life.log"          # журнал процесса жизни (аварии, прощание)
LIFE = "жизнь"
CONSOLE = "консоль"
STALE_SECONDS = 180.0     # удар жизни старше — процесс считается погибшим
TAKE_WAIT = 60.0          # сколько консоль ждёт добровольной остановки жизни
KILL_WAIT = 10.0          # сколько ждать смерти упрямого процесса жизни
LOG_MAX = 200_000         # потолок журнала жизни в байтах: старший обрезается перед новым запуском
DETACHED_PROCESS = 0x00000008          # Windows: процесс без консольного окна — переживает закрытие окна
CREATE_NEW_PROCESS_GROUP = 0x00000200  # Windows: своя группа — Ctrl+C консоли его не задевает


def enabled() -> bool:
    """Разрешена ли жизнь без человека. Среда AGI_LIFE=0 — выключена (проверочный профиль),
    AGI_LIFE=1 — включена вопреки всему (её получает процесс жизни от spawn). Иначе — только
    для настоящего диалога: stdin — терминал (двойной клик, python start.py). Сквозные запуски
    с трубой на входе — проверки мастерской и замеры — жизни не порождают (21 старая проверка
    этапов запускает программу со своим окружением, без флажков профиля)."""
    set = os.environ.get("AGI_LIFE")
    if set in ("0", "1"):
        return set == "1"
    try:
        return bool(sys.stdin and sys.stdin.isatty())
    except (AttributeError, ValueError, OSError):
        return False


def _path(folder, name: str) -> Path:
    return Path(folder) / name


def _drop(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def _write(path: Path, data: str) -> None:
    """Записать файл через временную копию: прерванная запись не портит прежний."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(data, encoding="utf-8")
    os.replace(str(tmp), str(path))


def _read(folder) -> Optional[dict]:
    """Содержимое замка (нет файла или повреждён — None)."""
    try:
        return json.loads(_path(folder, LOCK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _alive(pid: int) -> bool:
    """Жив ли процесс с этим номером (только стандартная библиотека)."""
    if pid <= 0:
        return False
    if sys.platform.startswith("win32"):
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = kernel.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True                    # чужой процесс жив
    return True


def _kill(pid: int) -> None:
    """Завершить зависший процесс жизни (его потери — несохранённые минуты, не ум)."""
    if pid <= 0 or not _alive(pid):
        return
    try:
        if sys.platform.startswith("win32"):
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
            kernel.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
            kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
            handle = kernel.OpenProcess(0x0001, False, pid)   # PROCESS_TERMINATE
            if handle:
                try:
                    kernel.TerminateProcess(handle, 1)
                finally:
                    kernel.CloseHandle(handle)
        else:
            os.kill(pid, signal.SIGTERM)
    except (OSError, ProcessLookupError):
        pass


def _fresh(held: dict) -> bool:
    """Жив ли владелец замка: жизнь — по процессу и удару, консоль — по процессу (она не бьёт)."""
    try:
        pid = int(held.get("pid", 0))
    except (TypeError, ValueError):
        return False
    if held.get("who") == CONSOLE:
        return _alive(pid)
    try:
        beat = float(held.get("beat", 0))
    except (TypeError, ValueError):
        beat = 0.0
    return _alive(pid) and time.time() - beat < STALE_SECONDS


def claim(folder, who: str = LIFE) -> bool:
    """Захватить папку замком этого процесса; False — живой чужой замок (погибший снят сам)."""
    path = _path(folder, LOCK)
    for _ in range(2):
        path.parent.mkdir(parents=True, exist_ok=True)
        now = time.time()
        data = json.dumps({"pid": os.getpid(), "who": who, "since": now, "beat": now}, ensure_ascii=False)
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            held = _read(folder)
            if held is not None and _fresh(held):
                return False
            _drop(path)                  # погибший владелец или повреждённый файл — снять
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(data)
        return True
    return False


def owns(folder) -> bool:
    """Принадлежит ли замок этому процессу."""
    held = _read(folder)
    return held is not None and held.get("pid") == os.getpid()


def release(folder) -> None:
    """Снять свой замок (чужой не трогается)."""
    if owns(folder):
        _drop(_path(folder, LOCK))


def beat(folder, **fields) -> bool:
    """Обновить удар своего замка (и поля: шаги, предметы); False — замок не наш."""
    held = _read(folder)
    if held is None or held.get("pid") != os.getpid():
        return False
    held.update(fields)
    held["beat"] = time.time()
    _write(_path(folder, LOCK), json.dumps(held, ensure_ascii=False))
    return True


def living(folder) -> bool:
    """Жив ли процесс жизни и держит ли папку (процесс жив и удар свежий)."""
    held = _read(folder)
    return held is not None and held.get("who") == LIFE and _fresh(held)


def ask_stop(folder) -> None:
    """Попросить процесс жизни остановиться (записать ум и снять замок)."""
    try:
        _path(folder, STOP).write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass


def stop_asked(folder) -> bool:
    """Есть ли просьба об остановке."""
    return _path(folder, STOP).exists()


def clear_stop(folder) -> None:
    """Снять просьбу об остановке (консоль дождалась — новая жизнь не должна её слышать)."""
    _drop(_path(folder, STOP))


def _wait_dead(pid: int, seconds: float) -> bool:
    end = time.monotonic() + seconds
    while _alive(pid) and time.monotonic() < end:
        time.sleep(0.1)
    return not _alive(pid)


def take_over(folder, wait: float = TAKE_WAIT) -> bool:
    """Консоль забирает папку ума: живая жизнь получает просьбу остановиться и записывает ум;
    не остановилась за wait (зависла) — завершается. Мёртвый замок снимается. False — папку
    держит живая другая копия программы (её не отнимают). -> консоль может пользоваться папкой."""
    path = _path(folder, LOCK)
    held = _read(folder)
    if held is not None and held.get("who") == CONSOLE and _fresh(held):
        return False
    if living(folder):
        ask_stop(folder)
        end = time.monotonic() + wait
        while living(folder) and time.monotonic() < end:
            time.sleep(0.2)
        held = _read(folder)
        if living(folder) and held is not None:
            _kill(int(held.get("pid", 0)))   # упрямая жизнь: её потери — несохранённые минуты
            _wait_dead(int(held.get("pid", 0)), KILL_WAIT)
    _drop(path)
    clear_stop(folder)
    return True


def _json(folder, name: str) -> Optional[dict]:
    try:
        return json.loads(_path(folder, name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def diary(folder, **fields) -> None:
    """Записать дневник жизни (итоги — для баннера следующей встречи)."""
    fields["ended"] = time.time()
    _write(_path(folder, DIARY), json.dumps(fields, ensure_ascii=False))


def _forms(n: int, one: str, few: str, many: str) -> str:
    """Форма слова по числу: 1 шаг, 2 шага, 5 шагов (правило русского языка, не знание)."""
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return few
    return many


def _count(n: int, one: str, few: str, many: str) -> str:
    return "{} {}".format(n, _forms(n, one, few, many))


def _span(seconds: float) -> str:
    """Длительность словами: 2 ч 13 мин / 13 мин / меньше минуты."""
    if seconds < 50:
        return "меньше минуты"
    minutes = int(seconds // 60)
    if minutes < 60:
        return _count(minutes, "минута", "минуты", "минут")
    hours, minutes = divmod(minutes, 60)
    return "{} ч{}".format(hours, " {:d} мин".format(minutes) if minutes else "")


def report(folder) -> str:
    """Строка баннера о прошлой жизни ума; дневник снимается (повторно не повторяется).
    "" — жизни не было или она ничего не успела."""
    data = _json(folder, DIARY)
    if not data or not (data.get("steps") or data.get("tokens")):
        return ""
    _drop(_path(folder, DIARY))
    parts = [_count(int(data.get("steps", 0)), "шаг", "шага", "шагов") + " коры",
             "прочитано " + _count(int(data.get("tokens", 0)), "предмет", "предмета", "предметов")]
    if data.get("lessons"):
        parts.insert(1, _count(int(data["lessons"]), "урок чтения", "урока чтения", "уроков чтения"))
    if data.get("saves"):
        parts.append("записей " + str(data["saves"]))
    return "Пока вас не было ({}), ум жил один и учился: {}.".format(
        _span(float(data.get("seconds", 0))), ", ".join(parts))


def spawn(root, folder) -> Optional["subprocess.Popen"]:
    """Прощание консоли: породить процесс жизни (отсоединённый — переживает закрытие окна;
    его журнал — life.log в папке ума). None — жизнь выключена, папки нет или не создался."""
    if not enabled() or folder is None:
        return None
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    log = path / LOG
    if log.exists() and log.stat().st_size > LOG_MAX:
        _drop(log)
    env = dict(os.environ, AGI_LIFE="1")        # процесс жизни не терминал: разрешение — явное
    env["PYTHONPATH"] = str(root) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    stream = open(log, "ab")
    windows = sys.platform.startswith("win32")
    try:
        return subprocess.Popen(
            [sys.executable, "-m", "agi.life"], cwd=str(root), env=env, stdin=subprocess.DEVNULL,
            stdout=stream, stderr=subprocess.STDOUT, close_fds=True,
            creationflags=(DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP) if windows else 0,
            start_new_session=not windows)
    except OSError:
        return None
    finally:
        stream.close()
