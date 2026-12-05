# -*- coding: utf-8 -*-
"""Кем ты была [время] назад: календарная точка в автобиографии (этап 116, R16 — шаг 5).

Ступень R16 «Полноценная личность» (docs/Лестница AGI.md, этаж 5):
сценарий ступени — «вопрос «кем ты была полгода назад» — точный
ответ по автобиографии с разницей «чем стала»». До этапа 116
разница себя считала встречи (growth.py, «N встреч назад» — этап
109) — честно, пока встречи частые; «полгода назад» — вопрос
по часам: если видеть друг друга раз в месяц, «5 встреч назад»
и есть полгода. Этот модуль держит КАЛЕНДАРНЫЕ кирпичики разницы:
разбор времени вопроса (день/неделя/месяц/полгода/год), встреча
по датам меток летописи, ответ «тогда — теперь» теми же кирпичиками
показа, что и разница по встречам (growth._shown,
growth._reliability_line — импорт вверх не нужен: selfask зовёт
обе ветви, growth про selftime не знает).

Честность — фундамент умения:

- приближение названо словами: дни переведены из месяцев/годов
  средним (месяц = 30 дней, полгода = 183, год = 365) — календарные
  месяцы разной длины, ответ честно предупреждает;
- летопись моложе вопроса — самая ранняя с пометкой «записей той
  давности нет» (выдумывать точку нельзя);
- метки без дат — честное «по моим меткам не посчитать» (календарь
  не выдумывается);
- «N встреч назад» — НЕ календарь: обычная разница живёт
  в growth.reply прежним путём;
- летопись пуста — честная пустота с подсказкой пути потока.

Модуль — ветвь мышления рядом с growth (разница себя): знает
летопись (через AppState) и текст. Ни про консоль, ни про
хранение.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from . import bio, growth, reliability, text  # noqa: F401 — bio/reliability через growth-кирпичики

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState


# Слова календарного времени (этап 116): «кем ты была полгода назад» —
# точка в прошлом по часам, а не по числу встреч (встречи бывают
# редкими: «5 встреч назад» при встрече раз в месяц — полгода;
# вопрос «полгода назад» честен по календарю). Число читается из
# фразы («полгода» = 6 месяцев; «год» без числа = 1).
TIME_UNITS = {
    "день": "day",
    "дня": "day",
    "дней": "day",
    "неделю": "week",
    "недели": "week",
    "недель": "week",
    "месяц": "month",
    "месяца": "month",
    "месяцев": "month",
    "полгода": "halfyear",
    "год": "year",
    "года": "year",
    "лет": "year",
}

# Перевод единиц в дни (константы календаря; «полгода» = 6 месяцев
# = 183 дня — средняя длина месяца 30.44, честно названо приближением
# в ответе, потому что календарные месяцы разной длины).
_UNIT_DAYS = {"day": 1, "week": 7, "month": 30, "halfyear": 183,
              "year": 365}


def _parse_time_tail(rest: str) -> Optional[Tuple[int, str]]:
    """Календарное время из остатка вопроса: (дни, текст) / None.

    «полгода назад» -> (183, «полгода назад»); «3 месяца назад» ->
    (90, «3 месяца назад»); «год назад» -> (365, «год назад»).
    Число — первым числом остатка (нет числа — 1: «месяц назад» —
    один месяц); «полгода» — само число (6 месяцев, единица
    halfyear). Слова «назад»/«тому»/«тому назад» — хвост оборота,
    честно допускаются (и не обязательны — «какой ты была месяц»
    — тот же месяц). None — времени в остатке нет.
    """
    words = rest.split()
    if not words:
        return None
    tail_marks = ("назад", "тому", "тому назад")
    body = [word for word in words if word not in tail_marks]
    if not body:
        return None
    unit_word = body[-1]
    unit = TIME_UNITS.get(unit_word)
    if unit is None:
        return None
    if unit == "halfyear":
        count = 1  # «полгода» — само количество
    else:
        digits = [word for word in body[:-1] if word.isdigit()]
        count = int(digits[0]) if digits else 1
    shown = " ".join(body) + (" назад" if words[-1] in tail_marks
                              else "")
    return _UNIT_DAYS[unit] * count, shown


def asking_point(phrase: str) -> Optional[Tuple[int, str]]:
    """Вопрос о себе календарным временем: (дни, текст) / None.

    Этап 116 (R16 — шаг 5): «кем ты была полгода назад» (и «какой
    ты была месяц назад» тем же кирпичиком времени) — точка
    в прошлом ПО КАЛЕНДАРЮ, а не по числу встреч: встречи бывают
    редкими, и «5 встреч назад» при встрече раз в месяц — полгода;
    календарный вопрос честен по часам. Обороты — WHO_PREFIXES
    («кем ты была/был») и обороты «какой/как» с хвостом времени.
    None — календарного времени нет (обычный «какой ты была»
    разбирает asking).
    """
    normalized = growth._normalize_lead(phrase)
    if not normalized:
        return None
    for prefix in ("кем ты была", "кем ты был") + growth.GROWTH_PREFIXES:
        if not normalized.startswith(prefix):
            continue
        return _parse_time_tail(normalized[len(prefix):].strip())
    return None


def _meet_days_ago(mark: str, now_mark: str) -> Optional[int]:
    """Сколько дней назад была встреча (по меткам dd.mm.yyyy …) / None.

    Честная арифметика календаря (этап 116): метки летописи — даты
    «05.12.2026 12:30:05», первые 10 знаков — день; разница дней
    считается юлианскими днями (datetime.toordinal — тот же
    календарь, что у людей, без выдуманных «30 дней в месяце»).
    Битая метка — None (встреча честно не считается).
    """
    from datetime import datetime

    try:
        then = datetime.strptime(mark[:10], "%d.%m.%Y")
        now = datetime.strptime(now_mark[:10], "%d.%m.%Y")
    except ValueError:
        return None
    return (now - then).days


def _meet_by_days(state: AppState, days: int
                  ) -> Tuple[Optional[str], int, str]:
    """Встреча около N дней назад: (метка/None, индекс, пометка).

    Ищется последняя встреча, которая была НЕ БЛИЖЕ N дней назад
    (точка «полгода назад» — как выглядела тогда: события той
    встречи и старше честно показываются «тогда», моложе — «рост
    с тех пор»). Встреч раньше — не нашлось (летопись моложе
    вопроса): честная пометка, показана самая ранняя — «полгода
    назад я себя ещё не помнила, вот что есть». Ни одна метка
    не читается датой — None (честный отказ «по моим меткам
    не посчитать», выдумывать календарь нельзя). Индекс — в порядке
    встреч bio.meets() (для отбора «тогда»).
    """
    meets = state.bio.meets()
    now = state.bio.meet_mark()
    if all(_meet_days_ago(mark, now) is None for mark in meets):
        return None, 0, ""
    found: Optional[str] = None
    index = 0
    note = ""
    for position, mark in enumerate(meets):
        ago = _meet_days_ago(mark, now)
        if ago is None or ago < days:
            continue
        found = mark
        index = position
    if found is None:
        if meets:
            found = meets[0]
            index = 0
            note = " — записей той давности нет, показываю самую раннюю"
    return found, index, note


def time_reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ о себе календарным временем: (текст, причина, увер.) / None.

    Этап 116 (R16 — шаг 5): «кем ты была полгода назад» — точка
    в прошлом по КАЛЕНДАРЮ (вопрос со временем разбирает asking_point;
    None — времени нет, обычная разница живёт в reply). Строится
    теми же кирпичиками, что и разница по встречам (_report), только
    точка — встреча около N дней назад (_meet_by_days): события
    той встречи и старше — «тогда», моложе — «рост с тех пор».
    Честность: летопись пуста — честно пусто; записей той давности
    нет — самая ранняя с пометкой («я себя тогда ещё не помнила»);
    метки без даты — честное «по моим меткам не посчитать».
    Приближение названо: дни переведены из месяцев/годов средним
    (месяц = 30 дней, год = 365) — календарь честно округлён.
    Уверенность «уверен»: дословные собственные записи.
    """
    point = asking_point(phrase)
    if point is None:
        return None
    days, shown = point
    if not state.bio.events():
        return ("Мне пока не с чем себя сравнивать: летопись роста "
                "пуста — ни одного события научения. Просто скажите "
                "мне определение или положите файл в папку опыта — "
                "научение запишется само, и «кем ты была {}» "
                "честно покажет разницу.".format(shown),
                "разница себя по времени (летопись пуста)", "уверен")
    target_mark, target_index, note = _meet_by_days(state, days)
    if target_mark is None:
        return ("Мои метки встреч не несут дат — по ним не посчитать, "
                "какой я была {}. Летопись помнит события, "
                "но без календаря: спросите «какой ты была» — отвечу "
                "разницей от первой записанной встречи.".format(shown),
                "разница себя по времени (метки без дат)", "уверен")
    events = state.bio.events()
    meets = state.bio.meets()
    later = set(meets[target_index + 1:])
    since_events = [one for one in events if one[0] in later]
    ago = _meet_days_ago(target_mark, state.bio.meet_mark())
    when = ("{} ({} {} назад по календарю)".format(
        target_mark, ago, growth._plural(ago, "день", "дня", "дней"))
        if ago is not None else target_mark)
    then_events = [one for one in events if one[0] == target_mark]
    lines = ["Кем я была {} — по летописи роста{}: прошу "
             "приближение ({} — средние дни, календарные месяцы "
             "разной длины).".format(
                 shown, note, shown.replace(" назад", "")),
             "Та встреча — {}. Тогда моими были знания:".format(when)]
    shown_then, rest_then = growth._shown(then_events)
    lines.extend(shown_then)
    if rest_then > 0:
        lines.append("…и ещё {} {} той встречи.".format(
            rest_then, growth._plural(rest_then, "событие", "события",
                               "событий")))
    lines.append("Теперь — {}: в летописи {} {} за {} {}.".format(
        state.bio.meet_mark(), len(events),
        growth._plural(len(events), "событие", "события", "событий"),
        len(meets), growth._plural(len(meets), "встреча", "встречи",
                            "встреч")))
    if not since_events:
        lines.append("С той встречи новых событий в летописи нет — "
                     "какой была, такой и остаюсь.")
    else:
        lines.append("С той встречи мой рост: {} новых {}, в том "
                     "числе:".format(
                         len(since_events),
                         growth._plural(len(since_events), "знание", "знания",
                                 "знаний")))
        shown_since, rest_since = growth._shown(since_events, tail=True)
        lines.extend(shown_since)
        if rest_since > 0:
            lines.append("…и ещё {} {}.".format(
                rest_since, growth._plural(rest_since, "знание", "знания",
                                    "знаний")))
    line = growth._reliability_line(state, target_mark)
    if line is not None:
        lines.append(line)
    return ("\n".join(lines),
            "разница себя по календарю ({})".format(shown),
            "уверен")
