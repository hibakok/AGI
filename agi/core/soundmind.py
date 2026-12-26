# -*- coding: utf-8 -*-
"""Мышление о звуке: события во времени — этап 88, ступень R8 — шаг 4.

Единое восприятие (требование цели 5): вопрос о звуке — вопрос ТОГО
ЖЕ мышления, что «что такое столица» и «что происходит в видео». Этот
модуль — мост между аудиотекой (perception/soundlib.py: громкости,
отрезки, паузы) и ответом: временной поток становится событиями —
«сначала звучит, потом пауза, потом тише» (сценарий ступени R8:
вопросы о событиях звука отвечаются с источником «из звука»).

СРАВНИТЕЛЬНАЯ честность громкости (правило шага): «потом громче»
и «потом тише» — сравнение со вчера звучавшим отрезком (средние
громкости соседних отрезков — честные числа аудиотеки), а «громко»
без сравнения — выдумка: у записи нет абсолютной шкалы «громко»,
есть только громче и тише ЧЕГО-ТО. Поэтому первый отрезок честно
«звучит» (не тише порога тишины — честно измерено) или «тишина»,
а дальше — только сравнительно. Пауза — исключение: тишина
определена порогом шума записи (SILENCE_LEVEL у wav.py), «потом
пауза» — не сравнение, а честное «стало тихо, как в записи молчат».

Вопросы ветви (все — свободная речь, как у видео):

- «что происходит в звуке пение» (и короче — «что в звуке пение»,
  любой маркер вопроса по roleparse): события звука — отрезки
  и паузы со временем («сначала звучит (0–1 с), потом пауза …»);
- «что происходит в звуке» (голое): список услышанных звуков —
  что слышало ухо;
- «что происходит в звуке шелест» (имя не из аудиотеки): честное
  «не слышал» с известными именами.

Правила честности:

- источник назван точно: «(из звука)» в ответе, «из звука» — в «почему»;
  события — измеренные громкости аудиотеки, никаких выдуманных смыслов
  («разговор» или «пение» о содержимом звук не скажет — это скажет
  человек в разговоре, а имя файла — честно названное им);
- время названо числом: отрезок — диапазон секунд с точностью окна
  («0–1 с», «1–2,4 с»: окно 100 мс — одна десятая, не выдумываем
  точнее инструмента); длинный файл честно помечен «услышал первые
  N с»;
- уверенность честна: события — измерения с порогами (отрезок —
  устоявшийся уровень, не истина в последней инстанции), поэтому
  «скорее уверен» — как у видео, не «уверен»;
- фраза без слова «звук» — не дело ветви («что происходит в видео
  явление» — дело видео); «что такое звук» — обычный вопрос о слове:
  нет ни оборота событий, ни имени из аудиотеки — ветвь молчит.

Модуль — ветвь мышления (как cinemind.py): знает soundlib ветви
восприятия через AppState, visionmind (spoken_forms — общий
кирпичик устных имён), text, roleparse и passage.plural; ни про
консоль, ни про хранение. Вызывается мышлением сразу после видео
(mind._single_answer): этаж один — время как опыт.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import roleparse, text
from . import visionmind
from .passage import plural
from .state import AppState

# Корень слова ветви: вопрос о звуке узнаётся по нему («что происходит
# в звуке …»). Корень, а не целое слово: русское слово меняет конец —
# «в звуке», «звука», «звуком»; «видео» у видео не склоняется, а «звук»
# склоняется, поэтому сравниваем начало слова. Фразы без него ветвь
# не трогает — «что на картинке кот3» остаётся делом зрения.
SOUND_STEM = "звук"

# Обороты вопроса о событиях звука: «что происходит в звуке X»
# (голый — список). Распознаются по началу нормализованной фразы,
# как обороты «что происходит в видео» (cinemind.EVENT_PREFIXES).
EVENT_PREFIXES = (
    "что происходит в звуке",
)

# Обороты вопроса об услышанном: «что ты слышал про пение» — звук
# по имени; «что ты слышал» — всё слышанное одним списком. Слуховой
# аналог «что ты видел» (visionmind.SEEN_PREFIXES): единый взгляд
# на опыт — глаза отвечают про увиденное, уши — про услышанное.
# Проверяются ДО корня «звук»: в вопросе «что ты слышал» формы слова
# «звук» нет, а спрашивают именно о звуке.
HEARD_PREFIXES = (
    "что ты слышал про",
    "что ты слышал о",
    "что ты слышал",
)


def _is_sound_word(word: str) -> bool:
    """Правда ли, что слово — форма слова «звук» («в звуке», «звука»).

    Сравнение по корню: русское слово склоняется («в звуке», «звуком»),
    а начало слова устойчиво. Слова вроде «звукоряд» редки, а без
    оборота событий и имени аудиотеки ветвь всё равно молчит —
    ложной тревоги не будет.
    """
    return word.startswith(SOUND_STEM)


def _referenced(words: List[str], state: AppState) -> Optional[str]:
    """Имя звука, названного во фразе: слово или два подряд / None.

    Ищет устные формы имён аудиотеки среди слов фразы (visionmind.
    spoken_forms — общий кирпичик: «пение.wav» и «поток» одинаково
    читаемы в речи). Два звука с одним корнем — берётся первое
    по аудиотеке: честный предел совпадающих имён (как у видео).
    """
    names: Dict[str, str] = {}
    for name in state.soundlib.names():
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


def _moment(seconds: float) -> str:
    """Честное число секунд: 1.0 -> «1», 1.4 -> «1,4».

    Одна десятая — точность самого окна (100 мс): десятая доля
    честна инструменту, сотая — выдумка. Запятая — по-русски.
    """
    line = "{:.1f}".format(round(seconds, 1)).replace(".", ",")
    return line[:-2] if line.endswith(",0") else line


def _span(start: int, stop: int, limit: float) -> str:
    """Диапазон секунд отрезка: «0–1 с» / «1,2–2,4 с».

    Окна переводятся во время по 100 мс (WINDOW_MS у wav.py): отрезок
    от окна start до окна stop не включительно. Последний отрезок
    кончается не «по окнам», а по честно услышанному (limit — сколько
    мс услышано: обрезанное потолком время не выдумывается).
    """
    end = min(stop * 0.1, limit)
    return "{}–{} с".format(_moment(start * 0.1), _moment(end))


def _level(levels: List[float], start: int, stop: int) -> float:
    """Средняя громкость отрезка (окна start … stop−1).

    Среднее окон — честная мера отрезка: одно громкое окно не делает
    отрезок громким (то же правило, что RMS у самого звука: энергия,
    не пик).
    """
    return sum(levels[start:stop]) / float(stop - start)


def _is_pause(pauses: List[int], start: int, stop: int) -> bool:
    """Правда ли, что отрезок — пауза (большинство окон тихие).

    Тихие окна могут попадать и в звучащий отрезок (лёгкий провал
    без смены уровня) — отрезок пауза, только если тихих БОЛЬШЕ
    половины: сравнительная честность не решает большинством шума.
    """
    quiet = sum(1 for one in pauses if start <= one < stop)
    return quiet * 2 > stop - start


def _events(levels: List[float], segments: List[int], pauses: List[int],
            limit: float) -> List[str]:
    """Строки событий звука: «сначала звучит (0–1 с), потом …».

    Первый отрезок — без сравнения («звучит» / «тишина»: честные
    состояния, а не громкости); дальше — сравнительно с прошлым
    отрезком («громче» / «тише»), пауза — честное «стало тихо».
    Один отрезок — «ровно всё время»: уровень устоялся, смены не было.
    """
    if len(segments) == 1:
        stop = len(levels)
        word = "тишина" if _is_pause(pauses, 0, stop) else "звучит ровно"
        return ["{} всё время ({})".format(word, _span(0, stop, limit))]
    lines: List[str] = []
    previous = 0.0
    for position, start in enumerate(segments):
        stop = segments[position + 1] if position + 1 < len(segments) \
            else len(levels)
        span = _span(start, stop, limit)
        head = "сначала" if position == 0 else "потом"
        if _is_pause(pauses, start, stop):
            word = "тишина" if position == 0 else "пауза"
            lines.append("{} {} ({})".format(head, word, span))
        elif position == 0:
            lines.append("сначала звучит ({})".format(span))
        elif _level(levels, start, stop) > previous:
            lines.append("потом громче ({})".format(span))
        else:
            lines.append("потом тише ({})".format(span))
        previous = _level(levels, start, stop)
    return lines


def _numbers(state: AppState, name: str) -> Tuple[str, str]:
    """Числа одного звука для списка: «4 с, 4 отрезка громкости,
    10 пауз» / пустые числа — честное «ничего».

    Длинный файл назван обрезанным («40 с (услышал первые 30 с)») —
    как потолок в отчёте чтения (soundfeed), только здесь он говорит
    ЧЕЙ поток времени показан. Пауз нет — молчит (не шумит нулями).
    """
    _name, total_ms, heard_ms, _windows = state.soundlib.record(name)
    parts = ["{} с".format(total_ms // 1000)]
    if heard_ms < total_ms:
        parts[0] += " (услышал первые {} с)".format(heard_ms // 1000)
    segments = state.soundlib.segments(name)
    parts.append("{} {} громкости".format(
        len(segments),
        plural(len(segments), "отрезок", "отрезка", "отрезков")))
    pauses = state.soundlib.pauses(name)
    if pauses:
        parts.append("{} {}".format(
            len(pauses), plural(len(pauses), "пауза", "паузы", "пауз")))
    return "«{}»".format(name), ", ".join(parts)


def about(state: AppState, word: str) -> Optional[str]:
    """Звук о слове для карты знания: «звук: «море.wav» — 4 с,
    4 отрезка громкости» / None (звука о слове нет).

    Публичный кирпичик ветви (этап 90, R8 — шаг 5б): карта знания
    о слове («что ты знаешь про море», wordsummary) показывает и опыт
    слухом — звук, чьё имя есть названное слово (устные формы имени,
    как у «что ты слышал про гудок»). Честные числа — те же, что
    у списка «что ты слышал» (общий кирпичик _numbers).
    """
    for name in state.soundlib.names():
        if word in visionmind.spoken_forms(name):
            quoted, numbers = _numbers(state, name)
            return "звук: {} — {}".format(quoted, numbers)
    return None


def _sound_reply(state: AppState, name: str) -> Tuple[str, str, str]:
    """Ответ о названном звуке: события во времени с источником.

    События — измеренные громкости аудиотеки: сравнительная честность
    («потом громче/тише» — к прошлому отрезку), время — честные
    десятые секунды, «(из звука)» — в ответе и в «почему». Смысла
    («разговор», «музыка») звук не выдумывает: это скажет человек,
    а имя файла честно названо им самим.

    Этап 224 (слуховой мост + проекция, ревизия 28): вопрос
    о названном звуке — тоже ПРОСЛУШИВАНИЕ (как вопрос
    о названной картинке — взгляд у зрения, visiontalk): признаки
    звука тихо учат мост и проекцию громкостей в смысл
    (embedecho.listen_sound), повторение накапливает различение
    тембра (одного чтения файла мало — та же честная цена
    различения, что у зрения). Мера не тронута, ответ не меняется.

    Этап 225 (ревизия 29): уши теперь и ГОВОРЯТ — узнавание
    слуха (embedecho.recognised: проекция в смысл главнее, мост —
    запасное ухо) дописывается к событиям честной строкой
    «Ухо слышит в этом смысле / Ухо узнаёт это на слух: слово
    (вывод, не факт)» — зеркально классу глазами в ответе
    о названной картинке (visiontalk.named_reply). Ухо молчит
    (мало прослушиваний, тишина) — строка не пишется вовсе,
    ответ прежний до буквы.
    """
    from . import embedecho  # лениво: без цикла импортов
    embedecho.listen_sound(state, name)
    _name, _total, heard_ms, _windows = state.soundlib.record(name)
    quoted, numbers = _numbers(state, name)
    lines = _events(state.soundlib.levels(name),
                    state.soundlib.segments(name),
                    state.soundlib.pauses(name),
                    heard_ms / 1000.0)
    reply = "Звук {} — {} (из звука): {}.".format(
        quoted, numbers, ", ".join(lines))
    reason = ("из звука: отрезки устоявшейся громкости и паузы "
              "(аудиотека)")
    words, mark = embedecho.recognised(state, name)
    if words:
        line = " ".join(words)
        if mark == "услышала в смысле":
            reply += (" Ухо слышит в этом смысле: {} — вывод, "
                      "не факт.".format(line))
        else:
            reply += (" Ухо узнаёт это на слух: {} — вывод, "
                       "не факт.".format(line))
        reason += "; узнавание слуха ({})".format(mark)
    # ЭТАП 447 (класс звука по похожести — ярус 3 экзамена ума):
    # после узнавания — честная строка КЛАССА по признакам (зеркало
    # classify зрения): два класса из фактов («ИМЯ это КЛАСС») +
    # ближайший сосед по soundfeatures. Меньше двух классов или
    # признаков нет — строка не пишется вовсе, ответ прежний до
    # буквы (одинокий класс «узнаёт» что угодно — не мера).
    from . import soundclass  # лениво: без цикла импортов
    alike = soundclass.alike_line(state, name)
    if alike is not None:
        reply += alike[0]
        reason += alike[1]
    return reply, reason, "скорее уверен"


def _list_reply(state: AppState) -> Tuple[str, str, str]:
    """Ответ-список звуков: сколько слышал и что в каждом.

    Пустая аудиотека честно пуста: ни одного звука не слышал — так
    и сказано с приглашением положить WAV в папку опыта (как пустая
    видеотека у видео).
    """
    names = state.soundlib.names()
    if not names:
        return ("Звуков я ещё не слышал — положите WAV в папку опыта "
                "(data/опыт), и я послушаю.",
                "из звука: аудиотека пуста", "скорее уверен")
    parts = [_numbers(state, name) for name in names]
    return ("Я слышал {} {}: {} (из звука).".format(
                len(names),
                plural(len(names), "звук", "звука", "звуков"),
                "; ".join("{} — {}".format(one, numbers)
                          for one, numbers in parts)),
            "из звука: {} {}, отрезки по аудиотеке".format(
                len(names),
                plural(len(names), "звук", "звука", "звуков")),
            "скорее уверен")


def _unknown_reply(name: str, state: AppState) -> Tuple[str, str, str]:
    """Честный ответ о звуке, которого не слышал: известные названы."""
    names = state.soundlib.names()
    if names:
        return ("Звук «{}» я не слышал. Знаю: {}.".format(
                    name, ", ".join("«{}»".format(one) for one in names)),
                "из звука: имени нет в аудиотеке", "не уверен")
    return ("Звук «{}» я не слышал — аудиотека пуста.".format(name),
            "из звука: имени нет в аудиотеке", "не уверен")


def _heard_reply(word: str, name: str,
                 state: AppState) -> Tuple[str, str, str]:
    """Ответ об услышанном по имени: «Про «пение» я слышал: …».

    Слуховой аналог «что ты видел про кот» (visionmind): названное
    слово (word, как сказали) ведёт к звуку (name, имя файла
    аудиотеки), источник «из звука». Смысла «пение — это музыка»
    здесь нет: это обычное знание из разговора (stated), а здесь —
    сам опыт слуха с честными числами.
    """
    quoted, numbers = _numbers(state, name)
    return ("Про «{}» я слышал: {} — {} (из звука).".format(
                word, quoted, numbers),
            "из звука: имя в аудиотеке, отрезки по записи", "скорее уверен")


def _heard_unknown(word: str, state: AppState) -> Tuple[str, str, str]:
    """Честный ответ об услышанном, которого не слышал: известные названы."""
    names = state.soundlib.names()
    if names:
        return ("Про «{}» я ничего не слышал. Знаю: {}.".format(
                    word, ", ".join("«{}»".format(one) for one in names)),
                "из звука: имени нет в аудиотеке", "не уверен")
    return ("Про «{}» я ничего не слышал — аудиотека пуста.".format(word),
            "из звука: аудиотека пуста", "не уверен")


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ мышления о звуке на фразу: (текст, причина, уверенность) / None.

    Порядок ветви: сначала обороты об услышанном («что ты слышал …») —
    формы слова «звук» в них нет, а спрашивают о звуке (единый взгляд
    на опыт: уши отвечают про услышанное). Дальше — фраза без формы
    слова «звук» — сразу None (чужая речь, не трогаем — в том числе
    дела видео и картинок). Голые обороты событий («что происходит
    в звуке») — список или вопрос об имени после оборота; иначе —
    имя из аудиотеки в словах + маркер вопроса (как у видео: имя
    и вопрос — узнавание, «пение это музыка» остаётся выслушиванию
    определений). Ни имени, ни оборота — None: мышление продолжает
    обычный порядок источников.
    """
    normalized = text.normalize(phrase)
    words = normalized.split()
    for prefix in HEARD_PREFIXES:
        if normalized == prefix:
            return _list_reply(state)
        if normalized.startswith(prefix + " "):
            rest = normalized[len(prefix) + 1:].strip()
            name = _referenced(rest.split(), state)
            if name is not None:
                return _heard_reply(rest, name, state)
            return _heard_unknown(rest, state)
    if not any(_is_sound_word(word) for word in words):
        return None
    for prefix in EVENT_PREFIXES:
        if normalized == prefix:
            return _list_reply(state)
        if normalized.startswith(prefix + " "):
            rest = normalized[len(prefix) + 1:].strip()
            name = _referenced(rest.split(), state)
            if name is not None:
                return _sound_reply(state, name)
            return _unknown_reply(rest, state)
    name = _referenced(words, state)
    if name is not None and any(roleparse.is_marker(word)
                                for word in words):
        return _sound_reply(state, name)
    return None
