# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА 307 ДО КОДА — «ЁМКОСТЬ СУБСТРАТА» (планы, часть 11,
столп «Порождение смыслом», оставшийся шаг (5) «ЁМКОСТЬ И ДАЛЬНИЙ
ПЕРЕНОС»: подъём ёмкости — данными модели, как у embed этапа 239).

ЗАМЕР РАЗРЫВОВ (по прецеденту пробы насыщения embed — tools/
probe239_saturation.py: ёмкость субстрата обязана быть ДАННЫМИ,
иначе подъём стоит пользователю всей выученной модели):

- сцена А «смена ёмкости выбрасывает опыт»: файл neurogen.json
  несёт ТОЛЬКО веса; архитектура (скрытый слой HIDDEN=40, вложение
  EMB=10, окно CONTEXT=12) — КОНСТАНТЫ КОДА. Живой замер: модель
  выучивает имя, пишется в файл, файл читается моделью с ДРУГОЙ
  архитектурой (HIDDEN больше) — читатель честно сбрасывает ВСЁ
  (веса кривой формы — пустая модель, выучивается заново): подъём
  ёмкости СТОИТ ВСЕГО ОПЫТА (тот же разрыв, что у embed до этапа
  239: «ёмкость была константами кода, и хранилище отвергало файл
  ЦЕЛИКОМ при любом несоответствии»);
- сцена Б «кривая насыщения материала»: сколько кормлений имени
  переворачивает argmax порождения (замер 306: 8 и 20 — «ооооо»,
  40 — «з») — граница МАТЕРИАЛА (пар на слово), не архитектуры:
  точный флип-пойнт и роль потолка пар на реплику (PAIR_CAP=16
  при 6 парах имени не кусается — граница в данных, не в потолке);
- сцена В «дальний перенос парадигмы» (алломорфы «ой/ом» по роду
  основы — замер прототипов 302: нестабильно): модель учит
  мужской род («доволен китом», «доволен осётром» — хвост «ом»)
  и женский («доволен щукой», «довольна муреной» — хвост «ой»)
  серией кормлений; замер: продолжит ли «доволен кит» (основа
  без хвоста) хвостом «ом», а «доволен щук» — хвостом «ой»
  (перенос формы по роду основы из распределения опыта).

Выход: разрывы ЗАФИКСИРОВАНЫ живым замером — материал этапа 307:
ёмкость субстрата — ДАННЫЕ файла (поля архитектуры + миграция
весов при смене, прецедент embedsize.py этапа 239), опыт переживает
подъём ёмкости; кривая насыщения и перенос парадигмы — честные
границы материала для следующих шагов столпа.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.core import embedsense, neurospeak  # noqa: E402
from agi.core import neurogen, neurotrain  # noqa: E402

# Кормления имени до флипа argmax (замер 306: 40 — флип; уточняем
# границу в сцене Б: 24, 32, 40).
MEETS = [24, 32, 40]


def _fresh_folder():
    """Изолированная папка для файла модели (сцена А)."""
    return Path(tempfile.mkdtemp(prefix="agi_probe307_"))


def main():
    print("=== сцена А: смена ёмкости выбрасывает опыт ===")
    folder = _fresh_folder()
    path = folder / "neurogen.json"
    one = neurogen.NeuroGen(path=path)
    for i in range(40):
        one.hear_stream("мороз")
    made = neurospeak.generate("моро", _state_for(one))
    print("модель выучила имя: generate('моро') -> {!r}, пар {}".format(
        made, one.pairs()))
    one.flush()
    # Читаем файл моделью с ДРУГОЙ архитектурой (HIDDEN больше —
    # подъём ёмкости будущей сессии): weights mismatch -> сброс.
    saved_hIDDEN = neurotrain.HIDDEN
    neurotrain.HIDDEN = 64
    try:
        two = neurogen.NeuroGen(path=path)
        print("после смены HIDDEN 40 -> 64: пары {}, символов {}".format(
            two.pairs(), two.chars()))
        made2 = neurospeak.generate("моро", _state_for(two))
        print("generate('моро') -> {!r}".format(made2))
        if two.pairs() == 0 or made2 != "з":
            print("!!! РАЗРЫВ: подъём ёмкости выбросил ВЕСЬ опыт "
                  "(ёмкость — константа кода, файл её не несёт; "
                  "прецедент — embed до этапа 239)")
    finally:
        neurotrain.HIDDEN = saved_hIDDEN

    print()
    print("=== сцена Б: кривая насыщения материала (флип argmax) ===")
    for meets in MEETS:
        state = AppState(ram=True)
        for i in range(meets):
            embedsense.hear_image(state, "мороз{}.ppm".format(i))
        made = neurospeak.generate("моро", state)
        print("кормлений {}: пары {}, generate('моро') -> {!r}".format(
            meets, state.neurogen.pairs(), made))

    print()
    print("=== сцена В: дальний перенос парадигмы (ой/ом) ===")
    state = AppState(ram=True)
    for _ in range(6):
        for phrase in ("доволен китом", "доволен осётром",
                       "доволен щукой", "доволен муреной"):
            state.neurogen.hear(phrase)
    for prompt in ("доволен кит", "доволен щук", "доволен осётр",
                   "доволен мурен"):
        made = neurospeak.generate(prompt, state)
        print("generate({!r}) -> {!r}".format(prompt, made))
    print("(мужской род — хвост «ом», женский — «ой»: перенос формы "
          "по роду основы из распределения опыта — честный замёр "
          "дальнего переноса)")
    import shutil

    shutil.rmtree(folder, ignore_errors=True)


def _state_for(model):
    """Состояние-обёртка для порождения из прямой модели (сцена А)."""

    class Wrap:
        pass

    wrap = Wrap()
    wrap.neurogen = model
    return wrap


if __name__ == "__main__":
    main()
