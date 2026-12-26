# -*- coding: utf-8 -*-
"""Класс звука по похожести: «что в звуке ИМЯ» — класс ближайших
признаков (этап 447, ярус 3 экзамена ума).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe447_before.py): у слуха
не было аналога «что на картинке ИМЯ». Ветвь событий (soundmind)
отвечает ЧТО СЛЫШИТ («1 отрезок громкости, звучит ровно»), мост
слуха (embedecho) учит проекцию громкостей в смысл, но вопрос
«что в звуке gromkost_novyi» после уроков «gromkost_a это гром»,
«tihii_a это шёпот» падал в события: НИ ОДНА ветвь не собирала
классы звуков по признакам. Зрение умело это с этапа 86 (кадры
видео узнаются ближайшей картинкой), слух — никогда: требование 5
цели («единое восприятие») жило для событий и поиска, но не для
КЛАССИФИКАЦИИ ушей.

ЛЕЧЕНИЕ — ЗЕРКАЛО CLASSIFY ЗРЕНИЯ (одна мера, другой субстрат):

1. КЛАССЫ — из фактов памяти: звук «ИМЯ это КЛАСС» тем же разбором,
   что у картинок (visionmind.class_key ищет ключ памяти у ИМЕНИ);
   классы собираются перебором аудиотеки: имя -> класс из факта.
2. МЕРА — существующие признаки soundfeatures (сетка «время ×
   громкость» + пауза/смена; НИ ОДНОГО нового признака), расстояние
   — среднее |a-b| по координатам (валюта shape_distance: среднее,
   не сумма; замер геометрии на материале яруса 3: межкласс 0.30
   против внутрикласс 0.00–0.30 — классы различимы числом).
3. ГЕЙТЫ ЧЕСТНОСТИ (те же три, что у classify зрения):
   - ДВА КЛАССА минимум (одного мало: он «узнает» что угодно);
   - признаки имени есть в аудиотеке (нет — честное молчание, не
     выдумка соседа);
   - уверенность — по близости (сильная/слабая), источник —
     «вывод по похожести, из звука».

Честность ветви (одна валюта с соседями):

- вопрос «что в звуке ИМЯ» (маркер вопроса + имя из аудиотеки) —
  дело ветви ПОСЛЕ событий (soundmind уже ответил, если событие
  спрашивали; ветвь живёт рядом, не вместо: перечисление событий
  и классификация — два разных вопроса об одном опыте);
- ответ называет класс, соседа-свидетеля и честную близость;
- чужое имя (не в аудиотеке) — не дело ветви (молчание, мышление
  ответит своим порядком: «не слышал» — soundmind);
- класс — ВЫВОД, не факт: пометка «вывод по похожести», просьба
  подтвердить (та же валюта, что вывод по классу classguess:
  «Возможно … — тоже …»; звук НЕ пишется в память фактом).

Кирпичики модуля (по методике: вход, выход, функция):

- classes(state) -> {класс: [имена]} — классы звуков из фактов;
- distance(one, two) -> число — среднее |a-b| признаков (одна
  валюта с shape_distance);
- nearest(state, name) -> (близость, класс, сосед) / None —
  ближайший класс по признакам (гейт «два класса минимум»);
- alike_line(state, name) -> (текст, причина) / None — честная
  строка класса для soundmind._sound_reply (монтаж этапа 447).

Модуль — служба ветви слуха (soundmind зовёт alike_line): знает
soundfeatures (признаки), soundlib (аудиотека), memory (факты
классов), text/triples (разбор), лениво visionmind (class_key —
общий кирпичик устных имён); ни про консоль, ни про хранение
он не знает.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import triples
from .state import AppState


def _sound_forms(name: str) -> List[str]:
    """Устная форма имени звука (visionmind.spoken_forms — общий
    кирпичик устных имён: «tolchee.wav» -> «tolchee»)."""
    from . import visionmind

    return visionmind.spoken_forms(name)


def classes(state: AppState) -> Dict[str, List[str]]:
    """Классы звуков из фактов памяти: {класс: [имена звуков]}.

    Каждый звук аудиотеки, у которого память знает «ИМЯ это КЛАСС»,
    входит в класс (один ключ памяти на имя — как class_key у
    картинок). Чужих имён и безклассных звуков в карте нет: мера
    работает только там, где человек уже дал знания.
    """
    from . import visionmind  # лениво: без цикла импортов

    kinds: Dict[str, List[str]] = {}
    for name in state.soundlib.names():
        key = visionmind.class_key(state, name)
        if key is None:
            continue
        sides = triples.parse(key, state.memory.get_fact(key))
        if sides is None:
            continue
        _subject, kind = sides
        kinds.setdefault(kind, []).append(name)
    return kinds


def distance(one: List[float], two: List[float]) -> float:
    """Расстояние признаков звука: среднее |a-b| по координатам.

    Одна валюта с shape_distance зрения (среднее, не сумма):
    длины векторов равны (soundfeatures.SIZE), делить честно.
    """
    return sum(abs(a - b) for a, b in zip(one, two)) / len(one)


def _features(state: AppState, name: str) -> Optional[List[float]]:
    """Признаки звука из аудиотеки живым путём (одна точка чтения)."""
    from ..perception import soundfeatures

    return soundfeatures.of_record(name, state.soundlib)


def nearest(state: AppState, name: str) -> Optional[Tuple[float, str, str]]:
    """Ближайший класс звука: (близость, класс, имя соседа) / None.

    Перебирает звуки всех классов и выбирает ближайшего по признакам
    (мера — distance); класс соседа и есть ответ. Меньше двух
    классов — None (одного мало: он «узнает» что угодно — тот же
    гейт, что у nearest_vector зрения). Признаков у имени нет —
    None (честное молчание, не выдумка соседа).
    """
    kinds = classes(state)
    if len(kinds) < 2:
        return None
    vector = _features(state, name)
    if vector is None:
        return None
    best: Optional[Tuple[float, str, str]] = None
    for kind, members in kinds.items():
        for member in members:
            if member == name:
                continue  # сам себе сосед — не честная мера
            other = _features(state, member)
            if other is None:
                continue
            alike = distance(vector, other)
            if best is None or alike < best[0]:
                best = (alike, kind, member)
    return best


# Порог сильной близости (та же валюта, что STRONG_ALIKE зрения:
# уверенность — по близости; число — из замера пробы 447: внутрикласс
# 0.00–0.30, межкласс 0.30 — середина зазора).
STRONG_ALIKE = 0.15


def alike_line(state: AppState, name: str) -> Optional[Tuple[str, str]]:
    """Честная строка класса по похожести: (текст, причина) / None.

    Кирпичик монтажа в soundmind._sound_reply (этап 447): дописывается
    к ответу о названном звуке ПОСЛЕ событий — зеркально строке
    «Ухо слышит в этом смысле» этапа 225. None — строка не пишется
    вовсе, ответ прежний до буквы (меньше двух классов, нет
    признаков, имя вне аудиотеки): классификация — не обязанность
    каждого вопроса, а честная возможность пары классов.

    Честность строки: класс — ВЫВОД (пометка «вывод, не факт»),
    сосед-свидетель назван, близость — число; близость слабая
    (дальше STRONG_ALIKE) — строка честно называет лишь соседа
    без уверенного класса («Ближе всего к … — но похоже слабо»).
    """
    best = nearest(state, name)
    if best is None:
        return None
    alike, kind, member = best
    member_form = _spoken_form(member)
    if alike <= STRONG_ALIKE:
        line = (" Похож на «{}» — вывод по похожести из звука "
                "(близость {}), вывод, не факт.".format(
                    kind, _alike_number(alike)))
        reason = "; класс звука по похожести признаков: ближе всего «{}»".format(
            member_form)
    else:
        line = (" Ближе всего к «{}» (близость {}) — но похоже "
                "слабо, классом не называю.".format(
                    member_form, _alike_number(alike)))
        reason = ("; похожесть слабая: ближайший «{}» на {}".format(
            member_form, _alike_number(alike)))
    return line, reason


def _spoken_form(name: str) -> str:
    """Устная форма имени звука для строки ответа («tolchee.wav» ->
    «tolchee»): один кирпичик на ветвь (visionmind.spoken_forms)."""
    forms = _sound_forms(name)
    return forms[0] if forms else name


def _alike_number(value: float) -> str:
    """Честное число близости: одна сотая (точность признаков —
    корзины 0…1, две сотых — шум сетки; та же честность, что
    «0,15» у зрения)."""
    return "{:.2f}".format(value).replace(".", ",")
