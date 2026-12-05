# -*- coding: utf-8 -*-
"""Летопись роста: события научения — автобиография «чему я научился» (этап 108, R15 — шаг 1).

Ступень R15 «Целостность: непрерывная модель себя» (docs/Лестница
AGI.md, этаж 5 «Личность»): система знает, какой была и чем стала.
До этапа 108 у Агни была динамика самооценки (история встреч — доля
надёжности, core/meets.py) и память разговора (журнал), но не было
истории НАУЧЕНИЯ: что именно и когда впервые стало знанием и из какого
источника. Журнал этому не помощник: он обрезается до последних строк
и хранит реплики, а не события роста. Этот модуль — летопись: каждое
событие научения пишется одной записью и переживает перезапуск,
а вопрос «чему ты научился [за последние N встреч]» отвечает по ней
точным списком — автобиография без потолка выжимки.

Формат файла data/bio.json — список записей (новые в конец):

    ["05.12.2026 12:30:05", "из разговора", "москва — это — столица россии"]

Первая строка — метка встречи (дата и время с секундами, info.
now_string): фиксируется один раз при старте программы, все события
одного запуска несут одну метку — встреча и есть единица автобиографии
(«за последние N встреч» считает встречи, а не строки; секунды
различают быстрые перезапуски). Вторая строка — вид научения («из
разговора», «из текста», «из файлов опыта», «мой вывод», «концепция
игры», «ваш факт»), третья — предмет: что именно стало знанием.

Записи делают сами точки научения (одно место — одна строка вызова
bio.note): выслушивание (stated), вставленный текст (passage), файлы
опыта (filefeed — одна запись на встречу с честными числами),
собственный вывод (analogy через mind и review), концепция игры
(gamemind) и команда «запомни» (cmd_memory). Повторное услышанное
не новость: событие пишется только в ветке НОВОГО знания (порядок
честности памяти — известное не перезаписывается).

Правила честности:

- летопись пуста — честное «пока пуста» с подсказкой пути потока
  (сказанное определение запишется само, без команды);
- потолок MAX_EVENTS: летопись не растёт бесконечно — уходят самые
  старые события (как строки журнала), показ честно называет остаток;
- показ с потолком SHOWN_EVENTS, остальное — честное число;
- встреч просили больше, чем есть («за последние 5» при трёх) —
  честная пометка, показано что есть;
- уверенность «уверен»: ответ цитирует собственные записи, не вывод.

Вопрос узнаётся оборотами LEARNED_PREFIXES («чему ты научился»,
«чему научилась», «что ты выучил» …) — это вопрос О СЕБЕ, как «что
ты умеешь», а не команда: без ключевых слов обучения (требование
цели). Число встреч — цифрой в остатке («за последние 2 встречи»),
«за последнюю встречу» — одна встреча. Без числа — вся летопись
кратко: сколько событий за сколько встреч и последние из них.

Модуль — ветвь мышления (как unknownmap): летопись (Bio) — данные
ядра, разбор вопроса и тексты ответа — здесь. Ни про консоль, ни про
хранение разбор не знает (данные приходят через AppState, как у всех
ветвей).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from ..system import info
from ..system.files import PathLike
from . import storage, text

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState

# Сколько событий держать в летописи: рост важен целиком, но память
# не растёт бесконечно — уходят самые старые (как строки журнала).
MAX_EVENTS = 2000

# Сколько событий показывать в ответе: длинные списки утомляют,
# остальное честно признаётся числом.
SHOWN_EVENTS = 10

# Слова-заполнители в начале вопроса о росте: «а чему ты научился»,
# «ну скажи, чему ты научился» — тот же вопрос (общий кирпичик
# text.strip_lead; запятая уже убрана нормализацией).
LEAD_WORDS = ("а", "ну", "помнишь", "скажи", "расскажи")

# Обороты вопроса о своём научении: «чему ты научился [за последние
# N встреч]» -> автобиография. Обороты длинные и точные — случайная
# фраза летописью не становится; «чему научиться» (карта зон) —
# другое слово, не пересекается. «е»/«ё» — оба варианта: нормализация
# регистр убирает, а «ё» сохраняет.
LEARNED_PREFIXES = (
    "чему ты научился",
    "чему ты научилась",
    "чему научился",
    "чему научилась",
    "что ты выучил",
    "что ты выучила",
)

# Части речи числа встреч, по которым узнаётся «одна встреча» без
# цифры: «за последнюю встречу», «за прошлую встречу».
_ONE_MARKS = ("последн", "прошл", "текущ")


class Bio:
    """Летопись роста: записи «метка встречи, вид научения, предмет»."""

    def __init__(self, path: Optional[PathLike] = None,
                 meet: Optional[str] = None):
        """path=None — летопись только в ОЗУ (так работают проверки);
        иначе — долговременная: грузится при старте, сохраняется при
        каждой записи. meet — метка текущей встречи (для проверок);
        None — ставится сейчас (info.now_string: одна метка на запуск).
        """
        self._path = path
        self._meet = meet if meet else info.now_string()
        self._items: List[List[str]] = []
        if self._path is not None:
            self._items = self._parse(storage.load_records(self._path))

    def note(self, kind: str, subject: str) -> bool:
        """Записывает событие научения: True — записано.

        Пустой предмет или вид честно не записывается (False). Запись
        несёт метку ТЕКУЩЕЙ встречи (одна на запуск): события встречи
        остаются рядом и в файле. Потолок MAX_EVENTS уносит самые
        старые события — летопись свежего роста всегда лёгкая.
        """
        kind_clean = " ".join(kind.split())
        subject_clean = " ".join(subject.split())
        if not kind_clean or not subject_clean:
            return False
        self._items.append([self._meet, kind_clean, subject_clean])
        del self._items[:-MAX_EVENTS]
        self._save()
        return True

    def events(self) -> List[Tuple[str, str, str]]:
        """Все события летописи: (метка встречи, вид, предмет), старые внизу."""
        return [(one[0], one[1], one[2]) for one in self._items]

    def meets(self) -> List[str]:
        """Метки встреч по порядку появления (старые внизу, без повторов).

        Встреча — единица автобиографии: «за последние N встреч» —
        это события последних N меток. Порядок встречаемости в списке
        устойчив (файл растёт в конец) — отдельная сортировка не нужна.
        """
        order: List[str] = []
        for meet, _kind, _subject in self._items:
            if meet not in order:
                order.append(meet)
        return order

    def of_meets(self, count: int) -> List[Tuple[str, str, str]]:
        """События последних count встреч (по порядку, старые внизу).

        count меньше единицы или встреч меньше — честно что есть:
        все события (короткая летопись не прячется). Встреч много —
        берутся последние count меток, события внутри — как записаны.
        """
        if count < 1:
            return self.events()
        window = set(self.meets()[-count:])
        return [one for one in self._items if one[0] in window]

    def _save(self) -> None:
        """Сохраняет летопись в файл, если она долговременная.

        Неудачное сохранение не роняет программу: события остаются
        в ОЗУ (тот же честный отказ, что у истории встреч).
        """
        if self._path is not None:
            storage.save_records(self._path, self._items)

    @staticmethod
    def _parse(records: List[list]) -> List[List[str]]:
        """Записи из файла -> события: только [строка, строка, строка].

        Чужой формат (числа, короткие записи, не-строки) молча
        отбрасывается — битый файл не роняет программу, худшее, что
        случится, летопись начнётся с сегодняшнего дня.
        """
        items: List[List[str]] = []
        for record in records:
            if len(record) < 3:
                continue
            meet, kind, subject = record[0], record[1], record[2]
            if not all(isinstance(one, str) and one.strip()
                       for one in (meet, kind, subject)):
                continue
            items.append([meet, kind, subject])
        return items


def _normalize_lead(phrase: str) -> str:
    """Нормализованная фраза без слов-заполнителей в начале.

    Кирпичик-связка (как у recap): «А чему ты научился?» и «чему ты
    научился» — одна нормализованная фраза.
    """
    return text.strip_lead(text.normalize(phrase), LEAD_WORDS)


def _number_in(rest: str) -> Optional[int]:
    """Число встреч из остатка вопроса: «за последние 2 встречи» -> 2.

    Цифра — первым числом-словом остатка; слов-чисел («две») летопись
    пока не понимает — формат подсказан в самом ответе. None — числа
    в остатке нет (весь остаток — «за последние встречи», «вообще»).
    """
    for word in rest.split():
        if word.isdigit():
            return int(word)
    return None


def asking(phrase: str) -> Optional[int]:
    """Вопрос о своём научении: число встреч / 0 (вся летопись) / None.

    None — фраза не вопрос о росте (мышление идёт дальше по порядку).
    0 — вопрос без числа: краткая летопись целиком. N — «за последние
    N встреч». «за последнюю/прошлую встречу» без цифры — одна встреча
    (живая речь реже называет цифру, чем говорит «за последнюю»).
    """
    normalized = _normalize_lead(phrase)
    if not normalized:
        return None
    for prefix in LEARNED_PREFIXES:
        if normalized == prefix:
            return 0
        if normalized.startswith(prefix + " "):
            rest = normalized[len(prefix) + 1:]
            number = _number_in(rest)
            if number is not None:
                return number
            if "встреч" in rest and any(mark in rest for mark in _ONE_MARKS):
                return 1
            return 0
    return None


def triple_subject(x: str, y: str) -> str:
    """Предмет события для тройки: «москва — это — столица россии».

    Кирпичик этапа 108: одна строка тройки на все точки записи (вид
    научения назван отдельным полем события, поэтому без пометки вида
    triples.line — она дублировала бы себя; чистая тройка — triples.
    from_pair даёт стороны, LINK — связь).
    """
    from . import triples

    first, _link, second = triples.from_pair(
        triples.triple_key(x, y), y)
    return "«{}» — {} — «{}»".format(first, triples.LINK, second)


def _meets_word(count: int, accusative: bool = False) -> str:
    """«Встреча» в нужной форме после числа (именительный или винительный).

    Кирпичик русской грамматики (та же арифметика, что у _answers_word
    в console/history.py: смотрим остаток всего числа, а не последнюю
    цифру — «11 встреч» и «21 встреча» требуют разной логики).
    accusative=True — винительный падеж после «за»: «за 1 встречу»,
    «за 2 встречи», «за 5 встреч» (именительный: «1 встреча»).
    """
    if count % 100 in (11, 12, 13, 14):
        return "встреч"
    if count % 10 == 1:
        return "встречу" if accusative else "встреча"
    if 2 <= count % 10 <= 4:
        return "встречи"
    return "встреч"


def _events_word(count: int) -> str:
    """«Событие» в нужной форме после числа: 1 событие, 2 события, 5 событий."""
    if count % 100 in (11, 12, 13, 14):
        return "событий"
    if count % 10 == 1:
        return "событие"
    if 2 <= count % 10 <= 4:
        return "события"
    return "событий"


def _short_report(state: AppState) -> Tuple[str, str, str]:
    """Краткая летопись целиком: (ответ, причина, уверенность).

    Вопрос без числа («чему ты научился»): сколько событий за сколько
    встреч и последние SHOWN_EVENTS из них — каждая строка с меткой
    своей встречи. Остаток за потолком честно числом.
    """
    events = state.bio.events()
    meets = state.bio.meets()
    lines = ["Моя летопись роста: {} {} за {} {}.".format(
        len(events), _events_word(len(events)),
        len(meets), _meets_word(len(meets)))]
    lines.append("Последние события:")
    for meet, kind, subject in events[-SHOWN_EVENTS:]:
        lines.append("— {}: {} — {}.".format(meet, kind, subject))
    rest = len(events) - SHOWN_EVENTS
    if rest > 0:
        lines.append("…и ещё {} {} — «чему ты научился за последние "
                     "N встреч» покажет глубже.".format(rest,
                                                        _events_word(rest)))
    reason = "летопись роста ({} событий)".format(len(events))
    return "\n".join(lines), reason, "уверен"


def _meets_report(state: AppState, count: int) -> Tuple[str, str, str]:
    """Летопись последних count встреч: (ответ, причина, уверенность).

    События группируются по встречам, от свежей к старой (как читают
    историю): метка встречи — заголовок, события — списком. Встреч
    меньше, чем просили — честная пометка в заголовке. Показ с
    потолком SHOWN_EVENTS, остаток — честное число.
    """
    events = state.bio.events()
    meets = state.bio.meets()
    window = meets[-count:] if count <= len(meets) else meets
    chosen = [one for one in events if one[0] in set(window)]
    note = "" if count <= len(meets) else \
        " — встреч в летописи всего {}".format(len(meets))
    lines = ["Чему я научился за последние {} {}{} (по летописи роста):"
             .format(count, _meets_word(count, accusative=True), note)]
    shown = 0
    for meet in reversed(window):
        if shown >= SHOWN_EVENTS:
            break
        lines.append("{}:".format(meet))
        for one_meet, kind, subject in (one for one in chosen
                                        if one[0] == meet):
            if shown >= SHOWN_EVENTS:
                break
            lines.append("— {}: {}.".format(kind, subject))
            shown += 1
    rest = len(chosen) - shown
    if rest > 0:
        lines.append("…и ещё {} {} в этих встречах.".format(
            rest, _events_word(rest)))
    reason = "летопись роста (за последние {} {})".format(
        count, _meets_word(count))
    return "\n".join(lines), reason, "уверен"


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ автобиографии: (текст, причина, уверенность) / None.

    None — фраза не вопрос о научении (мышление идёт дальше по
    порядку). Иначе — честный ответ по летописи: пустая летопись
    честно пуста (с подсказкой пути потока), без числа — кратко вся,
    с числом — события последних N встреч. Уверенность «уверен»:
    дословные собственные записи, не вывод.
    """
    count = asking(phrase)
    if count is None:
        return None
    if not state.bio.events():
        return ("Моя летопись роста пока пуста — я ещё не записал ни "
                "одного события научения. Просто скажите мне "
                "определение («москва это столица россии») или положите "
                "файл в папку опыта — научение запишется в летопись "
                "само, без всякой команды.",
                "летопись роста (пуста)", "уверен")
    if count == 0:
        return _short_report(state)
    return _meets_report(state, count)
