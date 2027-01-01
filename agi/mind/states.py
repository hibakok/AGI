# -*- coding: utf-8 -*-
"""Состояние мира как ОДИН предмет потока ума (этап 541).

Мир говорит текстом, ум слышит его предметами (acting.state_items). Для
просчёта вперёд всё состояние нужно одним предметом: тогда партия «состояние,
ход, состояние, ход, …, исход» ложится в счёт порядка 3 — после «состояние +
ход» стоит следующее состояние, и ум выучивает переходы мира точно.

Имя предмета-состояния — приставка «s:» и имена предметов состояния по порядку
через «+»; по имени состояние восстанавливается строкой (так просчёт читает
доску воображённого состояния). Никаких знаний о мире: только раскладка опыта.

Кирпичики: state_items(state) -> [(предмет, род)]; state_item(state) ->
(предмет, род) всего состояния; state_text(предмет) -> строка состояния;
is_state(предмет) -> истина для предмета-состояния; code(lex, предмет) ->
сборный код состояния (похожие состояния — похожие коды); alike(a, b) -> похожесть.
"""
from __future__ import annotations

from typing import List, Tuple

from . import bits, text

STATE = "s:"
SEP = "+"
TURN = bits.D // 16     # сдвиг кода части по её номеру: части на разных местах не смешиваются


def state_items(state_text: str) -> List[Tuple[str, str]]:
    """Предметы состояния: бегущие одиночные знаки (буква, цифра, точка) — один предмет."""
    out, run = [], []
    for item, _ in text.tokens(state_text):
        if len(text.plain(item)) == 1:
            run.append(text.plain(item))
            continue
        if run:
            out.append(("w:" + "".join(run), "w"))
            run = []
        out.append((item, "w"))
    if run:
        out.append(("w:" + "".join(run), "w"))
    return out


def state_item(state_text: str) -> Tuple[str, str]:
    """Всё состояние — один предмет: имя из имён его предметов по порядку."""
    return (STATE + SEP.join(text.plain(item) for item, _ in state_items(state_text)), "s")


def state_text(item: str) -> str:
    """Строка состояния обратно из имени предмета-состояния."""
    return " ".join(item[len(STATE):].split(SEP)) if is_state(item) else item


def is_state(item: str) -> bool:
    """Предмет — состояние мира (а не слово, ход или исход)."""
    return item.startswith(STATE)


def code(lex, item: str) -> int:
    """Код состояния — сборка (XOR) сдвинутых кодов его частей: состояния с общими
    частями на тех же местах имеют похожие коды, без общих — почти нет."""
    whole = 0
    for number, (part, _) in enumerate(state_items(state_text(item))):
        whole ^= bits.rotate(lex.code(part), number * TURN, bits.D)
    return whole


def alike(a: int, b: int) -> float:
    """Похожесть двух сборок: доля общих активных разрядов меньшей из них."""
    shared = bits.popcount(a & b)
    smaller = min(bits.popcount(a), bits.popcount(b))
    return shared / smaller if smaller else 0.0
