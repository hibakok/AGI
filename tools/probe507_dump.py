# -*- coding: utf-8 -*-
"""Диагностика этапа 507: живая добыча из дампа Википедии (настоящая сеть) в малую модель Потока.

Зачем: проверка этапа 507 работает на синтетическом XML без сети; здесь — настоящий сервер
дампов, настоящая нить искателя и настоящий поток сна (малая модель): когда пришла первая
порция, сколько статей из дампа, ходил ли искатель в API, что услышал поток. Ничего не
доказывает: числа для решения. Запуск: python3 tools/probe507_dump.py [--watch 80]
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.core.seeker import Seeker  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", type=float, default=80.0)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        st = Stream(TINY)
        sk = Seeker(st, Path(tmp) / "сеть", allow_net=True)
        sk.allow_code = False                       # мерим источник: дамп, затем API
        began, first = time.time(), None
        sk.start()
        while time.time() - began < args.watch:
            time.sleep(1.0)
            sk.drain()                              # как поток сна: одна порция за вызов
            if sk.dump_articles and first is None:
                first = time.time() - began
        sk.stop()
        copies = len(list((Path(tmp) / "сеть").glob("*.txt"))) if (Path(tmp) / "сеть").is_dir() else 0
        print("дамп: частей выгружено %d, статей %d, первая порция через %s с; API: обращений %d, статей %d; "
              "в очереди %d; копий %d; ошибка: %s; поток услышал %d токенов; %.0f с наблюдения" % (
                  sk.dump_part, sk.dump_articles, "—" if first is None else "%.0f" % first, sk.requests, sk.articles,
                  len(sk.ready), copies, sk.error, st.tokens, time.time() - began), flush=True)


if __name__ == "__main__":
    main()
