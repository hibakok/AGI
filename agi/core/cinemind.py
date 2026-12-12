# -*- coding: utf-8 -*-
"""Мышление о видео: события во времени — этап 86, ступень R8 — шаг 2.

Единое восприятие (требование цели 5): вопрос о видео — вопрос ТОГО
ЖЕ мышления, что «что такое столица» и «что на картинке кот3». Этот
модуль — мост между видеотекой (perception/videolib.py: сцены
и признаки кадров) и знанием (memory): временной поток становится
ОТВЕТОМ — «сначала X, потом Y» (сценарий ступени R8: вопросы
о событиях видео отвечаются с источником «из видео»).

Как сцены получают имена (обучение — только скармливанием данных,
требование 2; как классы картинок в visionmind): человек называет
КАРТИНКИ этих вещей в разговоре («град1 это град») — кадр-представитель
сцены сравнивается с названными картинками по тем же признакам
и тем же порогам (visionmind.classes + visionmind.nearest_vector —
классы одни на всё зрение). Видео само имён не выдумывает: классов
нет или похожесть слаба — честное «как это назвать, не знаю»
с приглашением назвать.

Вопросы ветви (все — свободная речь):

- «что происходит в видео явление» (и короче — «что в видео
  явление», любой маркер вопроса по roleparse): события видео —
  сцены во времени с честными числами кадров и именами по похожести;
- «что происходит в видео» (голое): список увиденных видео с числом
  сцен — куда смотрели глаза во времени;
- «что происходит в видео фильм1» (имя не из видеотеки): честное
  «не видел» с известными именами.

Правила честности:

- источник назван точно: «(из видео)» в ответе, «из видео» —
  в «почему»; сцены — виденное (видеотека), имена сцен — «вывод
  по похожести» (тот же порог STRONG_ALIKE и MIN_EXAMPLES, что
  у картинок: одна честность на всё обобщение);
- уверенность честна: все сцены названы — «скорее уверен», есть
  неназванная — «не уверен»;
- фраза без слова «видео» или без маркера вопроса — не вопрос
  о видео: ветвь молчит («явление красивое» — речь, «что такое
  видео» — обычный вопрос о слове, не о виденном);
- время названо числом: сцена — диапазон кадров («кадры 0–3»),
  смотрел с шагом — сказано («видел каждый 5-й кадр»).

Модуль — ветвь мышления (как visionmind.py): знает videolib ветви
восприятия через AppState, visionmind (классы картинок — общие),
text, roleparse и passage.plural; ни про консоль, ни про хранение.
Вызывается мышлением сразу после зрения (mind._single_answer):
картинки назвали — их классы готовы, видео спрашивает по ним.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import roleparse, text
from . import visionmind
from .passage import plural
from .state import AppState

# Слово ветви: вопрос о видео узнаётся по нему («что происходит
# в видео …»). Фразы без него ветвь не трогает — «что на картинке
# кот3» остаётся делом зрения.
VIDEO_WORD = "видео"

# Обороты вопроса о событиях видео: «что происходит в видео X»
# (голый — список). Распознаются по началу нормализованной фразы,
# как обороты «что ты видел» (visionmind.SEEN_PREFIXES).
EVENT_PREFIXES = (
    "что происходит в видео",
    "что происходит в моём видео",
)


def _referenced(words: List[str], state: AppState) -> Optional[str]:
    """Имя видео, названного во фразе: слово или два подряд / None.

    Ищет устные формы имён видеотеки среди слов фразы (visionmind.
    spoken_forms — общий кирпичик: «поток» и «ливень штора» одинаково
    читаемы в речи). Два видео с одним корнем — берётся первое
    по видеотеке: честный предел совпадающих имён.
    """
    names: Dict[str, str] = {}
    for name in state.videolib.names():
        for form in visionmind.spoken_forms(name):
            names.setdefault(form, name)
    for index, word in enumerate(words):
        if word in names:
            return names[word]
        if index + 1 < len(words):
            pair = word + " " + words[index + 1]
            if pair in names:
                return names[pair]
    return None


def _scene_line(start: int, stop: Optional[int], step: int,
                total: int) -> str:
    """Диапазон кадров сцены: «кадры 0–3» — честные числа времени.

    Сцена начинается с кадра start×step (номер просмотренного кадра
    в номера кадров файла) и кончается перед началом следующей
    (stop — начало следующей сцены в просмотренных, None — конец
    видео: последняя сцена идёт до последнего кадра).
    """
    first = start * step
    last = (total - 1) if stop is None else (stop * step - 1)
    return "кадры {}–{}".format(first, last)


def _named_scene(kind: str, member: str, alike: float,
                 span: str) -> str:
    """Названная сцена: ««град» (похоже на «град1.ppm», близость 90%,
    кадры 0–3)».

    Имя — класс ближайшей названной картинки; «вывод по похожести»
    сказан в ответе целиком (после всех сцен), здесь — имя, сосед
    и честное время сцены одной скобкой.
    """
    return "«{}» (похоже на «{}», близость {}%, {})".format(
        kind, member, round((1.0 - alike) * 100), span)


def _scene_replies(state: AppState, name: str,
                   classes: Dict[str, List[str]]
                   ) -> Tuple[List[str], int]:
    """Строки сцен видео и число названных: («сначала …», «потом …»).

    Этап 226 (ревизия 30): вопрос о названном видео — тоже СМОТРЕНИЕ
    (как вопрос о картинке — взгляд, о звуке — прослушивание):
    кадры-представители сцен тихо учат мост и проекцию (listen_video),
    затем сцены спрашивают ОБУЧАЕМЫЕ пространства ПЕРВЫМИ
    (embedvideo.recognised — проекция в смысл главнее, мост —
    запасной глаз): узнали — сцена названа СМЫСЛОМ с честным временем
    сцены («град (увидела в смысле — вывод, не факт, кадры 0–3)»);
    не узнали — прежняя сырая метрика по названным картинкам
    (visionmind.nearest_vector: сильная похожесть И достаточно
    примеров класса — пороги зрения) остаётся запасной дорогой;
    молчат все — честная «картинка без имени» — выдумывать
    запрещено (порядок — как у слуха с этапа 225: проекция, мост,
    дискреты).
    """
    from . import embedvideo
    scenes = state.videolib.scenes(name)
    vectors = state.videolib.vectors(name)
    record = state.videolib.record(name)
    _name, total, watched, step, _skipped = record
    lines: List[str] = []
    named = 0
    # Этап 226 (ревизия 30): вопрос о названном видео — тоже СМОТРЕНИЕ
    # (как вопрос о картинке — взгляд, о звуке — прослушивание):
    # кадры-представители сцен тихо учат мост и проекцию тем же
    # кирпичиком listen_video; повторение вопроса накапливает
    # различение сцен (одного чтения файла мало — та же честная
    # цена различения, что у зрения и слуха). Мера не считается,
    # ответ не меняется от корма.
    embedvideo.listen_video(state, name)
    heard_scenes = embedvideo.recognised(state, name)
    for position, start in enumerate(scenes):
        stop = scenes[position + 1] if position + 1 < len(scenes) else None
        part = "сначала" if position == 0 else "потом"
        span = _scene_line(start, stop, step, total)
        # Этап 226: обучаемые пространства говорят первыми (как
        # у слуха с этапа 225: проекция главнее, мост запасной).
        if position < len(heard_scenes):
            words, mark = heard_scenes[position]
            if words:
                named += 1
                lines.append("{} {} ({} — вывод, не факт, {})".format(
                    part, " ".join(words), mark, span))
                continue
        found = visionmind.nearest_vector(state, vectors[start], classes)
        if found is not None:
            alike, kind, member = found
            examples = len(classes[kind])
            if (alike <= visionmind.STRONG_ALIKE
                    and examples >= visionmind.MIN_EXAMPLES):
                named += 1
                lines.append("{} {}".format(
                    part, _named_scene(kind, member, alike, span)))
                continue
        lines.append("{} картинка без имени ({})".format(part, span))
    return lines, named


def _video_reply(state: AppState, name: str) -> Tuple[str, str, str]:
    """Ответ о названном видео: события во времени с источником.

    Все сцены названы — «скорее уверен»; есть безымянная — «не уверен»
    (имя сцены — вывод по похожести, выдумывать его нельзя). Строки
    сцен склеиваются по запятой; безымянные сцены честно названы
    картинками без имени с приглашением назвать.
    """
    _name, total, watched, step, skipped = state.videolib.record(name)
    classes = visionmind.classes(state)
    parts, named = _scene_replies(state, name, classes)
    step_line = ""
    if step > 1:
        step_line = " (видел каждый {}-й кадр)".format(step)
    head = "Видео «{}» — {} {}, {} {}{} (из видео):".format(
        name, total, plural(total, "кадр", "кадра", "кадров"),
        len(parts), plural(len(parts), "сцена", "сцены", "сцен"), step_line)
    if named == len(parts):
        return ("{} {}. Это вывод по похожести — если не так, "
                "просто скажите мне верные имена.".format(head, ", ".join(parts)),
                "из видео: сцены по смене картинки (видеотека), имена "
                "сцен — вывод по похожести картинок",
                "скорее уверен")
    tail = (" Как назвать безымянное, я не знаю — назовите картинки "
            "этих вещей (например «имя это град»), и я узнаю их "
            "в видео.")
    return (head + " " + "; ".join(parts) + "." + tail,
            "из видео: сцены по смене картинки (видеотека), имена "
            "части сцен не знаю",
            "не уверен")


def _list_reply(state: AppState) -> Tuple[str, str, str]:
    """Ответ-список видео: сколько видел и сколько сцен в каждом.

    Пустая видеотека честно пуста: ни одного видео не видел — так
    и сказано с приглашением положить папку кадров в папку опыта.
    """
    names = state.videolib.names()
    if not names:
        return ("Видео я ещё не видел — положите папку с кадрами-"
                "картинками в папку опыта (data/опыт), и я посмотрю.",
                "из видео: видеотека пуста", "скорее уверен")
    parts = []
    for name in names:
        record = state.videolib.record(name)
        scenes = state.videolib.scenes(name)
        parts.append("«{}» — {} {}, {} {}".format(
            name, record[1], plural(record[1], "кадр", "кадра", "кадров"),
            len(scenes), plural(len(scenes), "сцена", "сцены", "сцен")))
    return ("Я видел {} {}: {} (из видео).".format(
                len(names), plural(len(names), "видео", "видео", "видео"),
                "; ".join(parts)),
            "из видео: {} {}, сцены по видеотеке".format(
                len(names), plural(len(names), "видео", "видео", "видео")),
            "скорее уверен")


def _one_line(state: AppState, name: str) -> str:
    """Одно видео одной строкой: ««течение» (8 кадров, 2 сцены)».

    Кирпичик формата видео (этап 90, R8 — шаг 5б): им собираются
    и seen_part («что ты видел»), и about (карта знания о слове) —
    честные числа видеотеки в одном месте.
    """
    record = state.videolib.record(name)
    scenes = state.videolib.scenes(name)
    return "«{}» ({} {}, {} {})".format(
        name, record[1], plural(record[1], "кадр", "кадра", "кадров"),
        len(scenes), plural(len(scenes), "сцена", "сцены", "сцен"))


def seen_part(state: AppState) -> Optional[str]:
    """Видео одним куском для ответа «что ты видел»: «1 видео:
    «явление» (8 кадров, 2 сцены)» / None (видео не видел).

    Публичный кирпичик ветви (этап 89, R8 — шаг 5а): видео — тоже
    увиденное, и «что ты видел» (visionmind) называет его рядом
    с картинками — единый взгляд на опыт глаз без дублирования
    форматирования. Внутри — те же честные числа видеотеки, что
    в списке «что происходит в видео».
    """
    names = state.videolib.names()
    if not names:
        return None
    return "{} {}: {}".format(
        len(names), plural(len(names), "видео", "видео", "видео"),
        ", ".join(_one_line(state, name) for name in names))


def about(state: AppState, word: str) -> Optional[str]:
    """Видео о слове для карты знания: «видео: «море» (8 кадров,
    2 сцены)» / None (видео о слове нет).

    Публичный кирпичик ветви (этап 90, R8 — шаг 5б): карта знания
    о слове («что ты знаешь про море», wordsummary) показывает
    и опыт восприятия — видео, чьё имя есть названное слово (устные
    формы имени, как у вопросов о видео). Многословное слово именем
    не бывает (имена файлов — одно-два слова без пробелов) —
    честный предел, выдумывать совпадение нельзя.
    """
    for name in state.videolib.names():
        if word in visionmind.spoken_forms(name):
            return "видео: {}".format(_one_line(state, name))
    return None


def _unknown_reply(name: str, state: AppState) -> Tuple[str, str, str]:
    """Честный ответ о видео, которого не видел: известные названы."""
    names = state.videolib.names()
    if names:
        return ("Видео «{}» я не видел. Знаю: {}.".format(
                    name, ", ".join("«{}»".format(one) for one in names)),
                "из видео: имени нет в видеотеке", "не уверен")
    return ("Видео «{}» я не видел — видеотека пуста.".format(name),
            "из видео: имени нет в видеотеке", "не уверен")


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ мышления о видео на фразу: (текст, причина, уверенность) / None.

    Порядок ветви: фраза без слова «видео» — сразу None (чужая речь,
    не трогаем). Голые обороты событий («что происходит в видео») —
    список или вопрос об имени после оборота; иначе — имя из видеотеки
    в словах + маркер вопроса (как у зрения: имя и вопрос — узнавание,
    «явление это град» остаётся выслушиванию определений). Ни имени,
    ни оборота — None: мышление продолжает обычный порядок источников.
    """
    normalized = text.normalize(phrase)
    words = normalized.split()
    if VIDEO_WORD not in words:
        return None
    for prefix in EVENT_PREFIXES:
        if normalized == prefix:
            return _list_reply(state)
        if normalized.startswith(prefix + " "):
            rest = normalized[len(prefix) + 1:].strip()
            name = _referenced(rest.split(), state)
            if name is not None:
                return _video_reply(state, name)
            return _unknown_reply(rest, state)
    name = _referenced(words, state)
    if name is not None and any(roleparse.is_marker(word)
                                for word in words):
        return _video_reply(state, name)
    return None
