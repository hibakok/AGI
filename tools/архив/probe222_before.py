# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА (этап 222): кормит ли собственный код нейро-основу?

Вопрос ревизии 26 (принцип «описывается ≠ есть», применённый к столпу
«Единое семантическое пространство»): в программе есть знание
собственного кода (R17: карта кода как данные, codemind/codemap),
но ни один поток этого знания не кормит нейро-основу смысла.
Проба проверяет ФАКТ: слова карты кода («модуль», «кирпичик»,
«факт», «вывод») не появляются в словаре модели от чтения карты.

Ожидание ДО кода: слова кода в словаре модели ОТСУТСТВУЮТ — разрыв
реален. После этапа 222 (embedcode): слова карточек карты кормят
модель тихой учёбой со знаком «код:» — проба станет зелёной.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState
from agi.core import codemap


def probe() -> None:
    state = AppState(ram=True)
    # Прочитать карту кода как данные (тот же путь, что у codemind).
    whole = codemap.map_text(state)
    print("карта кода прочитана: {} знаков".format(len(whole)))
    # Живые слова карты: заголовки модулей и кирпичиков.
    words_before = set(state.embed._vocab)
    print("словарь модели ДО: {} слов".format(len(words_before)))
    probe_words = ("модуль", "кирпичик", "вход", "выход", "функция")
    in_model = [word for word in probe_words if word in words_before]
    print("слова карты в словаре модели ДО этапа: {}".format(
        in_model if in_model else "НЕТ (как и ожидалось — код не кормит)"))
    # Сколько карточек в карте (данные реальны, не выдуманы).
    cards = codemap.sections(whole)
    bricks = sum(len(codemap.brick_rows(lines)) for _name, _path, lines in cards)
    print("модулей в карте: {}, строк-кирпичиков: {}".format(
        len(cards), bricks))


if __name__ == "__main__":
    probe()
