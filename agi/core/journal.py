"""Журнал сессии: что спрашивали и что отвечала программа.

Кирпичик «самонаблюдения» (этап 4 docs/ROADMAP.md). Каждая реплика
диалога (вопрос пользователя и ответ программы) дописывается в конец
файла data/journal.log по одной строке на сессию:

    [12:30:05] П: привет
    [12:30:05] А: Здравствуй! Я — Агни. Чем могу помочь?

«П» — пользователь, «А» — ответ программы. Файл текстовый: его можно
открыть блокнотом и прочитать без всяких программ. При каждом старте
программа пишет строку-разделитель с датой, чтобы сессии было видно.

Журнал самоограничен: если строк больше MAX_LINES, старые отбрасываются,
файл не растёт бесконечно и не занимает место на диске обычного ПК.

Этап 17 (память разговора) сделал журнал настоящей памятью: кирпичик
find_user ищет в нём вопросы пользователя — «о чём мы говорили»
(core/recap.py) пересказывает разговор по журналу, включая прошлые
встречи (они до последнего разделителя сессий). Этап 18 добавил
вторую сторону диалога: find_agent ищет ответы программы — «что ты
ответил» (core/recap.py) пересказывает уже собственные ответы Агни.
Оба поиска — один общий кирпичик _find (какая сторона — определяет
метка строки «П: » или «А: »), ни одной строчки логики не дублируется.

В ОЗУ хранится только статистика (сколько вопросов, сколько ответов),
сами строки пишутся в файл сразу и по одному: память программы от
долгого диалога не растёт.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from ..system import files, info
from ..system.files import PathLike
from . import text

# Не хранить в файле больше этого числа строк (примерно 1000 обменов
# «вопрос-ответ»): журнал остаётся лёгким на любом домашнем диске.
MAX_LINES = 2000

# Метки сторон диалога в файле журнала.
_USER_MARK = "П"
_AGENT_MARK = "А"

# Метка строки-разделителя сессий (пишет start_session; строка имеет
# вид «[время] === сессия дата время ===»). По ней find_user узнаёт,
# где закончились прошлые встречи.
_SESSION_MARK = "=== сессия"

# Сколько последних строк держать в ОЗУ (для «дневника» без файла).
# Память от долгого диалога не растёт: старые строки вытесняются.
RECENT_LIMIT = 10


class Journal:
    """Журнал сессии: пишет реплики диалога в текстовый файл."""

    def __init__(self, path: Optional[PathLike] = None, max_lines: int = MAX_LINES):
        """path=None — реплики только копятся в ОЗУ (так работают проверки);
        иначе — каждая реплика сразу дописывается в файл журнала.
        max_lines — предел числа строк в файле (для проверок можно меньше).
        """
        self._path = path
        self._max_lines = max(1, max_lines)
        self._user_lines = 0   # сколько реплик пользователя записано
        self._agent_lines = 0  # сколько ответов программы записано
        self._recent = []      # последние строки (кольцевой буфер в ОЗУ)

    def start_session(self) -> None:
        """Пишет строку-разделитель: ниже — новая сессия (с датой)."""
        self.write_note("=== сессия " + info.now_string() + " ===")

    def write_user(self, text: str) -> None:
        """Записывает реплику пользователя (одна строка «[время] П: текст»)."""
        self.write_note(text, mark=_USER_MARK)

    def write_agent(self, text: str) -> None:
        """Записывает ответ программы (одна строка «[время] А: текст»)."""
        self.write_note(text, mark=_AGENT_MARK)

    def write_note(self, text: str, mark: str = "") -> None:
        """Кирпичик записи: дописывает одну строку в конец файла.

        Многострочный текст склеивается в одну строку (разделитель « | »),
        чтобы одна реплика занимала одну строку журнала. Неудачная запись
        не роняет программу — журнал просто пропускает реплику.
        """
        one_line = " | ".join(part.strip() for part in text.splitlines() if part.strip())
        if not one_line:
            return
        if mark:
            line = "[{}] {}: {}".format(info.clock_string(), mark, one_line)
        else:
            line = "[{}] {}".format(info.clock_string(), one_line)
        if mark == _USER_MARK:
            self._user_lines += 1
        elif mark == _AGENT_MARK:
            self._agent_lines += 1
        self._recent.append(line)
        del self._recent[:-RECENT_LIMIT]
        if self._path is None:
            return
        if self._append_line(line + "\n"):
            self._trim_if_needed()

    def stats(self) -> Tuple[int, int]:
        """Сколько реплик пользователя и ответов программы записано."""
        return self._user_lines, self._agent_lines

    def last_entries(self, limit: int = 10) -> List[str]:
        """Последние limit строк журнала (для команды «дневник»).

        С файлом — читает его с конца, не грузя целиком в память (там же
        строки прошлых сессий). Без файла — из кольцевого буфера в ОЗУ.
        Файла нет или читать нельзя — пустой список. Возвращает строки
        без переводов строк, самые свежие — в конце.
        """
        if limit <= 0:
            return []
        if self._path is None:
            return self._recent[-limit:]
        return _tail(self._path, limit)

    def count(self) -> int:
        """Сколько всего строк в файле журнала (0 — файла нет)."""
        if self._path is None:
            return 0
        return len(_tail(self._path, self._max_lines))

    def find_user(self, words: Iterable[str] = (), limit: int = 10,
                  exclude: str = "") -> List[Tuple[str, bool]]:
        """Вопросы пользователя из журнала: [(фраза, из прошлой ли встречи)].

        Кирпичик этапа 17 docs/ROADMAP.md (память разговора): журнал —
        данные самонаблюдения (этап 4), и теперь они читаются обратно —
        Агни помнит, о чём с ним говорили. Поиск — общий кирпичик _find
        (сторона «П: »); слова, потолок и exclude — как у него.
        """
        return _find(self._lines(), _user_phrase, words, limit, exclude)

    def find_agent(self, words: Iterable[str] = (), limit: int = 10
                   ) -> List[Tuple[str, bool]]:
        """Ответы программы из журнала: [(текст, из прошлой ли встречи)].

        Кирпичик этапа 18 docs/ROADMAP.md (память разговора 2): та же
        честная память, что у find_user, только сторона «А: » — так
        «что ты ответил» (core/recap.py) пересказывает собственные
        ответы Агни, включая прошлые встречи (они помечены). exclude
        не нужен: вопрос пользователя никогда не совпадает с ответом
        программы. Цитаты бывают длинными — укорачивает пересказ
        (core/recap.py), поиск остаётся общим и честным.
        """
        return _find(self._lines(), _agent_phrase, words, limit, "")

    def lines(self) -> List[str]:
        """Окно строк журнала (файл или буфер ОЗУ) — для читателей опыта."""
        return self._lines()

    def _lines(self) -> List[str]:
        """Окно строк журнала: файл (с конца до max_lines) или буфер ОЗУ.

        Один общий кирпичик для поиска (find_user, find_agent) и чтения
        (count): где именно живут строки — решается в одном месте.
        """
        if self._path is None:
            return self._recent
        return _tail(self._path, self._max_lines)

    def _append_line(self, line: str) -> bool:
        """Дописывает строку в конец файла. True — удалось, False — нет.

        Родительская папка создаётся при необходимости. Ошибка записи
        (нет прав, диск недоступен) глотается: программа продолжает работу.
        """
        if self._path is None:
            return False
        try:
            path = Path(self._path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line)
            return True
        except OSError:
            return False

    def _trim_if_needed(self) -> None:
        """Если строк больше max_lines — оставляет последние max_lines.

        Переписывает файл целиком через атомарную запись (system/files),
        старые строки отбрасываются. Неудача не роняет программу: журнал
        просто временно останется длиннее нормы.
        """
        if self._path is None:
            return
        lines = _tail(self._path, self._max_lines + 1)
        if len(lines) <= self._max_lines:
            return
        text = "\n".join(lines[-self._max_lines:]) + "\n"
        files.write_text(self._path, text)


def _user_phrase(line: str) -> Optional[str]:
    """Текст реплики пользователя из строки журнала / None.

    Строка пользователя выглядит «[ЧЧ:ММ:СС] П: текст» — берётся всё
    после метки «П: ». Ответы программы («А: ») и строки-разделители
    возвращают None: пересказу разговора (этап 17) интересны вопросы
    пользователя, а не собственные ответы программы.
    """
    return _side_phrase(line, _USER_MARK)


def _agent_phrase(line: str) -> Optional[str]:
    """Текст ответа программы из строки журнала / None.

    Кирпичик этапа 18 (память разговора 2): строка ответа выглядит
    «[ЧЧ:ММ:СС] А: текст» — берётся всё после метки «А: ». Реплики
    пользователя («П: ») и строки-разделители возвращают None.
    """
    return _side_phrase(line, _AGENT_MARK)


def _side_phrase(line: str, mark: str) -> Optional[str]:
    """Текст реплики одной стороны диалога из строки журнала / None.

    Общий кирпичик для _user_phrase и _agent_phrase: строка стороны
    выглядит «[ЧЧ:ММ:СС] <метка>: текст» — берётся всё после метки;
    чужие стороны и строки-разделители возвращают None.
    """
    marker = "] " + mark + ": "
    if marker not in line:
        return None
    return line.split(marker, 1)[1]


def _find(lines: List[str], phrase_of, words: Iterable[str], limit: int,
          exclude: str) -> List[Tuple[str, bool]]:
    """Общий поиск реплик в строках журнала (этап 18: одна логика на обе стороны).

    Идёт от свежих строк к старым, не дальше limit фраз. phrase_of —
    кирпичик стороны (_user_phrase / _agent_phrase): чужие строки
    пропускаются. words — слова, которые должны быть в реплике все
    сразу (пусто — любые). exclude — нормализованная фраза текущего
    вопроса: сам вопрос себя не показывает. past=True — реплика старше
    последнего разделителя сессий (прошлая встреча). Список строк уже
    прочитан (Journal._lines): поиск ничего не стоит памяти.
    """
    if limit <= 0:
        return []
    wanted = {word for word in text.normalize(" ".join(words)).split() if word}
    found: List[Tuple[str, bool]] = []
    past = False
    for line in reversed(lines):
        if _SESSION_MARK in line:
            past = True
            continue
        phrase = phrase_of(line)
        if phrase is None:
            continue
        key = text.normalize(phrase)
        if not key or key == exclude:
            continue
        if not wanted <= set(key.split()):
            continue
        found.append((phrase, past))
        if len(found) >= limit:
            break
    return found


def _tail(path: PathLike, limit: int) -> List[str]:
    """Последние limit строк текстового файла, без перевода строк.

    Читает файл поблочно с конца (по 64 КБ), пока не наберёт нужное
    число строк: даже огромный журнал читается быстро и без лишней
    памяти. Файла нет или читать нельзя — пустой список.
    """
    try:
        size = Path(path).stat().st_size
    except OSError:
        return []
    lines: List[str] = []
    block = 65536  # 64 КБ за один шаг чтения
    with open(path, "rb") as handle:
        # Читаем с конца, пока не набрали строк или не дошли до начала.
        while size > 0 and len(lines) <= limit:
            step = min(block, size)
            size -= step
            handle.seek(size)
            chunk = handle.read(step)
            piece = chunk.decode("utf-8", errors="replace")
            # Первая строка куска может быть обрезана слева — она станет
            # целой, когда прочитаем предыдущий блок (или это начало файла).
            lines = piece.splitlines() + lines
    # Если последняя строка файла без перевода строки — она уже целая.
    lines = [line for line in lines if line]
    return lines[-limit:]
