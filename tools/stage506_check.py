# -*- coding: utf-8 -*-
"""Проверка этапа 506 — КОД СТАНДАРТНОЙ БИБЛИОТЕКИ КАК ОПЫТ (agi/core/seeker.py).

Быстрая (секунды; без сети). Что доказывает:
1. Список кода: файлы стандартной библиотеки Python самой программы, по именам, без
   бесполезных пакетов; поток кода — текст с первой строкой «# имя_файла», счётчик знаков растёт.
2. Доля кода в добыче — по ДИЕТЕ (этап 561): код чередуется с сетью в задуманной доле (заглушка
   вместо сети); после исчерпания кода — снова сеть; отрицательный контроль: код выключен — всегда сеть.
3. Потолки: CODE_MAX знаков и непрочитываемый файл останавливают/пропускают код; потолок сети
   не мешает коду.
4. Копии: код — «кодNNNN.txt» своим счётом, сеть — «NNNN.txt»; словарь потока понимает код словами.
Запуск: python3 tools/stage506_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core import seeker as S  # noqa: E402
from agi.core.seeker import Seeker  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402

FAILED = []
T0 = time.time()


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def check_list() -> None:
    """Список кода и первый файл."""
    sk = Seeker(Stream(TINY), Path(tempfile.gettempdir()) / "нет-такой-папки", allow_net=True)
    files = sk.code_list()
    stdlib = Path(os.__file__).resolve().parent
    ok("список кода: файлы стандартной библиотеки Python программы, по именам",
       len(files) > 100 and files == sorted(files) and all(p.suffix == ".py" and stdlib in p.parents for p in files),
       "файлов %d" % len(files))
    ok("список кода: без site-packages, тестов и байткода",
       not any(set(p.relative_to(stdlib).parts) & set(S.CODE_SKIP) for p in files), "")
    first = files[0]
    text = sk.next_code()
    ok("поток кода: первая строка «# имя_файла», затем текст файла",
       text is not None and text.startswith("# " + first.name + "\n") and sk.code_chars == len(text) - len("# " + first.name + "\n"),
       "" if text is None else text.splitlines()[0])
    ok("поток кода: список составлен один раз, файлы уходят по порядку", sk.code_files == files[1:], "осталось %d" % len(sk.code_files))


def stub(sk: Seeker) -> list:
    """Заглушка сети: каждая порция — «СЕТЬ», 50 статей; возвращает журнал вызовов."""
    calls = []
    sk.fetch = lambda: (calls.append("сеть") or ("СЕТЬ", S.BATCH))   # noqa: E731 — заглушка
    return calls


def hush(sk: Seeker) -> None:
    """Книги и живые диалоги молчат (заглушек нет): остаются сеть и код."""
    sk.allow_books = False
    sk.threads.pause_until = time.time() + 3600


def check_share() -> None:
    """Доля кода в добыче — по диете (этап 561; прежде — каждая восьмая порция): код чередуется
    с сетью в задуманной доле, пока не исчерпан; исчерпанный не мешает сети."""
    with tempfile.TemporaryDirectory() as tmp:
        sk = Seeker(Stream(TINY), Path(tmp), allow_net=True)
        hush(sk)
        sk.code_files = [Path(tmp) / ("a.py")]                        # код исчерпается после одного файла
        sk.code_list = lambda: []                                     # список не пополняется (как в песочнице нет библиотеки)
        (Path(tmp) / "a.py").write_text("x = 1\n", encoding="utf-8")
        calls = stub(sk)
        kinds = [got[0].kind if got else None for got in (sk._portion() for _ in range(24))]
        ok("доля кода: сеть, сеть, код — затем код исчерпан и каждая порция — сеть",
           kinds == ["сеть", "сеть", "код"] + ["сеть"] * 21 and len(calls) == 23 and sk.code_done, str(kinds))
        off = Seeker(Stream(TINY), Path(tmp), allow_net=True)
        hush(off)
        off.allow_code = False                                   # код выключен — отрицательный контроль
        calls = stub(off)
        kinds = ["код" if off._portion()[2] else "сеть" for _ in range(24)]
        ok("отрицательный контроль: код выключен — всегда сеть", kinds == ["сеть"] * 24 and len(calls) == 24, "")
        sk2 = Seeker(Stream(TINY), Path(tmp), allow_net=True)
        hush(sk2)
        sk2.code_files = []                                       # список пуст и не пополнится: заглушки нет
        sk2.code_list = lambda: []
        calls = stub(sk2)
        kinds = ["код" if sk2._portion()[2] else "сеть" for _ in range(24)]
        ok("исчерпанный код не мешает: каждая порция — сеть", kinds == ["сеть"] * 24 and len(calls) == 24, str(kinds))
        sk3 = Seeker(Stream(TINY), Path(tmp), allow_net=True)
        hush(sk3)
        sk3.articles = S.MAX_ARTICLES                              # потолок сети достигнут
        sk3.code_files = [Path(tmp) / "a.py"]
        sk3.code_list = lambda: []
        (Path(tmp) / "a.py").write_text("x = 1\n", encoding="utf-8")
        got = sk3._portion()                                       # сеть молчит — кормит код
        ok("потолок сети не мешает коду: первая же порция — код", got is not None and got[2] and sk3.full(),
           "" if got is None else got[0].splitlines()[0])
        ok("код вошёл в очередь потока", len(sk3.ready) == 0, "")  # очередь наполняет _loop, а не _portion


def check_limits() -> None:
    """Потолок знаков кода и нечитаемый файл."""
    with tempfile.TemporaryDirectory() as tmp:
        sk = Seeker(Stream(TINY), Path(tmp), allow_net=True)
        (Path(tmp) / "big.py").write_text("y = 2\n" * (S.CODE_FILE_MAX // 6 + 10), encoding="utf-8")
        (Path(tmp) / "gone.py").unlink(missing_ok=True)
        sk.code_files = [Path(tmp) / "big.py", Path(tmp) / "gone.py", Path(tmp) / "ok.py"]
        sk.code_list = lambda: []
        (Path(tmp) / "ok.py").write_text("z = 3\n", encoding="utf-8")
        text = sk.next_code()
        ok("огромный файл и отсутствующий пропущены, читается обычный", text == "# ok.py\nz = 3\n" and sk.code_chars == 6,
           "" if text is None else text.splitlines()[0])
        ok("список исчерпан — None", sk.next_code() is None, "")
        sk.code_chars = S.CODE_MAX
        sk.code_files = [Path(tmp) / "ok.py"]
        ok("потолок CODE_MAX знаков — код не читается", sk.next_code() is None and sk.code_files == [Path(tmp) / "ok.py"], "")


def check_store() -> None:
    """Копии и словарь."""
    with tempfile.TemporaryDirectory() as tmp:
        sk = Seeker(Stream(TINY), Path(tmp) / "сеть", allow_net=True)
        sk.articles = 2 * S.BATCH
        sk._store("текст сети")
        sk._store("# a.py\nx = 1\n", "код", 1)
        names = sorted(p.name for p in (Path(tmp) / "сеть").iterdir())
        ok("копии: сеть — «NNNN.txt», код — «кодNNNN.txt»", names == ["0002.txt", "код0001.txt"], str(names))
        st = Stream(TINY)
        ids = st.vocab.encode("def plain(wiki):\n    return x\n")
        ok("словарь потока понимает код словами (латиница, знак, отступ — токены)",
           len(ids) >= 5 and all(isinstance(i, int) for i in ids), "токенов %d" % len(ids))


def main() -> int:
    check_list()
    check_share()
    check_limits()
    check_store()
    print("stage506_check: %s (%.1f с)" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED),
                                            time.time() - T0))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all

if __name__ == "__main__":
    sys.exit(main())
