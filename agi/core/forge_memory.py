# -*- coding: utf-8 -*-
"""Кузница: память поиска (этап 429).

КОРЕННЫЕ РАНЫ (замер ДО кода — tools/probe429_before.py):

- РАНА-1 СКОРОСТЬ: кузница не помнит ПОИСК. Повторная встреча той
  же батареи (язык между встречами не менялся) перебирает все
  композиции заново — второй отказ стоит столько же, сколько
  первый (сцена A/D пробы). Поиск — самая дорогая часть кузницы
  (луч 120 × роды × константы); AMNESIA делает её бесконечно
  дорогой на живом диалоге: каждая реплика — полный перебор.
- РАНА-2 ДАННЫЕ: молчания поиска нигде не копятся — ни файла,
  ни счётчика встреч. Контур «язык растёт сам» (шаг 5 фронта
  «генеральный синтез», прямой материал R20) не имеет данных:
  сколько раз какая батарея молчала и с каким материалом.

ЛЕЧЕНИЕ — ПАМЯТЬ ПОИСКА (тот же прецедент, что cantdo для синтеза):
долговременный реестр data/forge_memory.json «предмет -> запись»:

    {"предмет": {"status": "не нашлось", "asks": 3,
                 "examples": [[вход, ответ], ...]}}

- статусы — те же слова, что возвращает поиск («не нашлось»,
  «пара», «мало», «ок»);
- asks — счётчик живых встреч (спрос), та же валюта, что счётчик
  cantdo;
- examples — материал той встречи (для контура роста языка:
  накопление материала молчаний — единственный честный источник
  данных «какой примитив не хватает»).

ИНВАЛИДАЦИЯ ПО ЧЕСТНОМУ ПРИЗНАКУ (корень раны, не симптом):
память жива, ПОКА ЖИВ ЯЗЫК. Меняется словарь примитивов языка
(длина словаря PRIMITIVES + словарь COMPOSITE-опор) — прежнее
«не нашлось» могло стать неправдой (новый примитив собирает
батарей). Проверка хэшем состава языка:
    fingerprint = (len(PRIMITIVES), len(COMPOSITE))
не «версия языка» руками (язык растёт сам — номер версии человек
не меняет), а фактический размер словаря. Отпечаток хранится
в записи. Изменился — запись слепа, поиск перебирает заново
(честно, могло найтись). Причём отпечаток с ростом словаря
побитово восстанавливается на каждом запуске программы — язык
без опыта ниже отпечатком, запись валидна для того же размера
словаря.

ЧЕСТНОСТЬ (прецеденты живы):
- ОЗУ-состояния (проверки, «статус») — память только в ОЗУ:
  чужой опыт не затрагивается;
- батарея монтировалась — записи нет вовсе (монтаж стирает молчание
  предмета: успех главнее истории поиска);
- повтор «не нашлось» из памяти отвечает ТЕМ ЖЕ отказом (текст
  собирает forge._refusal_text прежним кодом — побитовая
  сверка «до/после» возможна по построению), НО честно добавляет
  счётчик «просила N раз» — язык ответа тот же, число встреч
  названо. Плоская батарея X, N раз слагавшаяся в отказ, честно
  показывает спрос (контур «язык растёт сам» видит его кодом).
- повтор «пара»/«мало» из памяти — просит ту же пару с тем же
  материалом (просьба различителя не меняется от повторения
  встречи: материал тот же, та же просьба пары).

Кирпичики модуля (по методике: вход, выход, функция):

- load(sandbox) -> Store — чтение/создание реестра (битый файл
  честно отбрасывается — прецедент cantdo);
- Store.note(subject, status, examples, fingerprint) — запись
  встречи (счётчик +1, материал, статус);
- Store.asked(subject) -> int — сколько раз предмет просила
  (0 — никогда);
- Store.get(subject, fingerprint) -> запись / None — живая запись
  (None — предмет неизвестен ИЛИ язык вырос: запись слепа);
- Store.clear(subject) — снятие молчания (монтаж случился —
  предмет больше не молчит);
- Store.silences() -> (записи с материалом) — живые молчания для
  контура роста языка (шаг 5 фронта).

Модуль — чистые данные о поиске: ни про фразу, ни про мышление он
не знает; зовётся forge.try_subject (вход поиска) и sandbox.make
(снятие молчания в точке монтажа).
"""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from ..system import files

_Example = Tuple[str, str]

# Потолок памяти: больше живых записей — записи о не-умениях
# (прецедент cantdo MAX_MISSING; материал молчаний — данные роста,
# теряем самые неспрашиваемые).
MAX_MEMORY = 64

# Сколько пар материала хранит одна запись (батарея встречи:
# длиннее — не в память, счётчик и статус главнее).
MAX_EXAMPLES = 6


# ЭТАП 430: отпечаток языка переехал в контур роста — forge_grow.
# fingerprint (живой язык: принятые опоры песочницы + словарь
# примитивов) зовут forge.try_subject, synthesis.reply и syngate
# напрямую из forge_grow; единый источник — там (рана-2 пробы 430:
# прежний len(COMPOSITE) рос только на время поиска — монтаж опоры
# был памяти невидим).


def _memory_path(sandbox) -> Optional[object]:
    """Путь реестра памяти поиска / None (ОЗУ-песочница)."""
    path = sandbox.registry_path()
    return None if path is None else path.parent / "forge_memory.json"


def _read(path) -> dict:
    """Читает реестр словарём (пустой — если нет/битый)."""
    try:
        raw = files.read_text(path)
        data = json.loads(raw) if raw else {}
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _write(path, data: dict) -> None:
    """Пишет реестр целиком (тихая неудача — память, не механизм)."""
    try:
        files.write_text(path,
                         json.dumps(data, ensure_ascii=False, indent=1))
    except Exception:  # реестр — память, не механизм: тихо живём дальше
        pass


class Store:
    """Реестр памяти поиска: предмет -> запись встречи."""

    def __init__(self, data: dict, path):
        self._data = data          # словарь предмет -> запись
        self._path = path          # путь файла / None (ОЗУ)
        self._dirty = False        # менялась — писать при note

    # ---- чтение ----

    def asked(self, subject: str) -> int:
        """Сколько раз предмет просила (0 — никогда)."""
        entry = self._data.get(subject)
        return int(entry.get("asks", 0)) if isinstance(entry, dict) else 0

    def answered(self, subject: str, examples: List[_Example]) -> bool:
        """Материал уже отличен от записанного (пользователь ответил
        на просьбу пары — расширил, уточнил или добавил пары)?

        Честность быстрого пути (рана найдена перегоном окон
        414/419: память слепая к материалу отвечала просьбой пары
        на ОТВЕТЬЛЕННУЮ батарею — пользователь ДАЛ просимую пару,
        спор мог разрешиться). Правило честно: память отвечает
        только на В ТОЧНОСТИ тот же материал; любая разница
        (строго содержит записанное — расширение; новые пары без
        старых — переучивание) — поиск обязан идти заново.
        """
        entry = self._data.get(subject)
        if not isinstance(entry, dict):
            return False
        remembered = set((given, expected)
                         for given, expected in entry.get("examples", []))
        current = set((given, expected) for given, expected in examples)
        return bool(remembered) and remembered != current

    def get(self, subject: str, fingerprint: tuple) -> Optional[dict]:
        """Живая запись предмета / None (неизвестен ИЛИ язык вырос)."""
        entry = self._data.get(subject)
        if not isinstance(entry, dict):
            return None
        if tuple(entry.get("fingerprint", ())) != tuple(fingerprint):
            return None  # язык вырос — запись слепа, поиск заново
        return entry

    def silences(self) -> Tuple[Tuple[str, dict], ...]:
        """Живые молчания с материалом (данные контура роста языка)."""
        out = []
        for subject, entry in self._data.items():
            if isinstance(entry, dict) \
                    and entry.get("status") == "не нашлось" \
                    and entry.get("examples"):
                out.append((subject, entry))
        return tuple(out)

    def deep_silences(self) -> Tuple[Tuple[str, dict], ...]:
        """Глубокие молчания ЛЮБОГО статуса с материалом (458).

        ЭТАП 458 (слепота сеятеля к спорам): на живом материале
        глубокий поиск честно видит СПОР развилок («пара») —
        вырожденные ветки делят батарею на «случаи» и проходят
        гейт одиноких сторон. Для сеятеля это ТОТ ЖЕ материал
        «какого примитива не хватает»: семя обязано пройти свои
        гейты на ВСЁМ материале (вырожденная развилка там умрёт —
        её ответы не воспроизводят счёт образца на всех парах).
        Возвращает записи с deep=True и материалом — статус
        («не нашлось» ИЛИ «пара») не разделяет право языка расти.
        """
        out = []
        for subject, entry in self._data.items():
            if isinstance(entry, dict) \
                    and entry.get("deep") \
                    and entry.get("examples"):
                out.append((subject, entry))
        return tuple(out)

    def pending_silences(self) -> Tuple[Tuple[str, dict], ...]:
        """Молчания, стоящие ночи: любой статус, любой deep (458).

        ЭТАП 458 (слепая зона очереди): спор правд («пара» — гейты
        399/413 просят различительную пару) НЕ был молчанием «не
        нашлось» — и ночь к нему не возвращалась вовсе: материал
        гейт-отказов умирал в слепой зоне, контур «молчание → рост»
        его не видел. Ночь честно перебирает ВСЕ живые молчания:
        «не нашлось» и «пара» (спор может раскрыть и глубокий
        поиск, и посадка нового примитива — вырожденные правды
        спора умирают гейтами монтажа). Возвращает записи с
        материалом; отбор «стоит ли повторная работа» — worth.
        """
        out = []
        for subject, entry in self._data.items():
            if isinstance(entry, dict) \
                    and entry.get("status") in ("не нашлось", "пара") \
                    and entry.get("examples"):
                out.append((subject, entry))
        return tuple(out)

    # ---- запись ----

    def note(self, subject: str, status: str,
             examples: List[_Example], fingerprint: tuple,
             truths: Optional[Tuple[str, ...]] = None) -> None:
        """Запись встречи: счётчик +1, материал, статус, отпечаток.

        Монтаж («ок») записи НЕ пишет (успех стирает молчание — clear).
        Статус «пара» несёт имена правд (текст повторной просьбы пары
        называет их той же валютой — forge_text.pair_text).
        """
        if status == "ок":
            return  # монтаж — не молчание, записи нет
        entry = self._data.get(subject)
        if not isinstance(entry, dict):
            entry = {"asks": 0, "status": status, "examples": [],
                     "fingerprint": list(fingerprint)}
        entry["asks"] = int(entry.get("asks", 0)) + 1
        entry["status"] = status
        # ЭТАП 433: материал мог обновиться ПОСЛЕ ночной отметки
        # (человек дал пару на ночной спор) — «fresh» открывает
        # возврат ночи (worth): глубокий поиск новых примеров
        # ещё не видел. Живая встреча перебирает сама (её потолок —
        # живой), но глубокая правда обновлённого материала —
        # работа ночи.
        remembered_pairs = set(
            tuple(pair) for pair in entry.get("examples", []))
        entry["examples"] = [
            [given, expected] for given, expected in examples[:MAX_EXAMPLES]]
        if entry.get("deep") and remembered_pairs != set(
                tuple(pair) for pair in entry["examples"]):
            entry["fresh"] = True
        entry["fingerprint"] = list(fingerprint)
        if status == "пара" and truths:
            entry["truths"] = list(truths)[:3]
        elif "truths" in entry:
            del entry["truths"]  # статус сменился — имена не живут
        self._data[subject] = entry
        self._dirty = True
        self._trim()
        if self._path is not None:
            _write(self._path, self._data)  # память — сразу: не терять встречу

    def mark_night(self, subject: str, status: str,
                   examples: List[_Example], fingerprint: tuple,
                   truths: Optional[Tuple[str, ...]] = None) -> None:
        """Ночная запись молчания: глубокая попытка не нашла правду.

        ЭТАП 432 (ночная смена): спрос живых встреч (asks) ночная
        работа НЕ растит — счётчик считает реплики человека, а не
        собственные попытки программы (иначе ночная смена сама себе
        поднимала бы цену молчаний). Статус, материал и отпечаток
        честно обновляются: глубокий поиск мог увидеть спор правд
        («пара») — следующая живая встреча узнает об этом из памяти
        просьбой различительной пары, а не молчаливым отказом.
        «deep»: True — глубокий бюджет при этом отпечатке языка уже
        испробован (пока язык не вырос, ночная смена ту же работу
        дважды не повторяет).
        """
        if status == "ок":
            return  # монтаж — не молчание, записи нет
        entry = self._data.get(subject)
        if not isinstance(entry, dict):
            entry = {"asks": 0, "status": status, "examples": [],
                     "fingerprint": list(fingerprint)}
        entry["status"] = status
        entry["examples"] = [
            [given, expected]
            for given, expected in examples[:MAX_EXAMPLES]]
        entry["fingerprint"] = list(fingerprint)
        entry["deep"] = True
        # ЭТАП 433: ночь взялась за обновлённый материал — «fresh»
        # снят (глубокий поиск ЭТИ примеры уже видел; новая встреча
        # с новым материалом поставит метку заново).
        entry.pop("fresh", None)
        if status == "пара" and truths:
            entry["truths"] = list(truths)[:3]
        elif "truths" in entry:
            del entry["truths"]  # статус сменился — имена не живут
        self._data[subject] = entry
        self._dirty = True
        self._trim()
        if self._path is not None:
            _write(self._path, self._data)

    def clear(self, subject: str) -> None:
        """Снятие молчания: монтаж случился (точка make кузницы).

        Успех стирает историю поиска предмета — предмет больше не
        молчит (прецедент: синтез-реестр forget в точке снятия).
        """
        if subject in self._data:
            del self._data[subject]
            self._dirty = True
            if self._path is not None:
                _write(self._path, self._data)

    def _trim(self) -> None:
        """Потолок памяти: сверх MAX_MEMORY — самые неспрашиваемые."""
        while len(self._data) > MAX_MEMORY:
            victim = min(self._data, key=lambda one: (
                self._data[one].get("asks", 0), one))
            del self._data[victim]


def load(sandbox) -> Store:
    """Читает/создаёт реестр памяти поиска для песочницы состояния.

    Кэш на песочнице (атрибут _forge_memory): ОЗУ-состояния живут
    встречей, но одна встреча много реплик — чтение файла на
    каждый вызов try_subject роняло бы память в ОЗУ (каждый load()
    читал пустой файл заново — записи гибли между репликами).
    """
    cached = getattr(sandbox, "_forge_memory", None)
    if cached is not None:
        return cached
    store = Store(_read(_memory_path(sandbox)), _memory_path(sandbox))
    try:
        sandbox._forge_memory = store  # noqa: случайный атрибут песочницы
    except Exception:
        pass  # чужая песочница без атрибутов — работаем без кэша
    return store


# ---- ТЕКСТЫ ПАМЯТИ (этап 429; вынесены из forge гигиеной потолка
# 500: тексты памяти — одному месту с данными памяти) ----

def refusal_text(subject: str, asked: int) -> Tuple[str, str, str]:
    """Быстрый отказ из ПАМЯТИ поиска: без перебора.

    Тот же тон, что прежний отказ синтеза после пустого поиска
    кузницы (шов 426), но число встреч названо честно: «вы просили
    N раз». Молчание предмета — факт опыта, не новость каждой
    встречи.
    """
    return ("Я перебрала композиции своего общего языка (строки, "
            "числа, списки) для «{}» — и не нашла программу, "
            "воспроизводящую все примеры точно. Вы просили это "
            "{} раз — я помню каждую встречу и не перебираю "
            "заново то, что уже честно отвергла. Записала в "
            "не-умения (спрос: {}).".format(subject, asked, asked),
            "кузница: программы не нашлось, память поиска жива "
            "({})".format(subject),
            "не уверен")


def thin_text(subject: str, asked: int) -> Tuple[str, str, str]:
    """Просьба новой пары из ПАМЯТИ: материал той встречи тонок.

    Тот же текст, что живой гейт «мало» (forge_text.thin_text), числом
    встреч честно назван повтор (спрос — та же валюта, что cantdo).
    """
    return ("Ваши примеры сводятся к одной правде — так совпадение "
            "не отличить от смысла. Дайте ещё одну пару «вход = ответ» "
            "в ту же просьбу — с другим входом и другим ответом. "
            "Вы просили это {} раз — я помню и не перебираю заново. "
            "Записала в не-умения (спрос: {}).".format(asked, asked),
            "кузница: материал тонок, правда одна, память поиска "
            "жива ({})".format(subject),
            "не уверен")


def pair_text(subject: str, entry: dict,
              asked: int) -> Tuple[str, str, str]:
    """Просьба пары из ПАМЯТИ поиска: материал той встречи.

    Статус «пара» помнит имена правд (truths); повторная встреча
    просит ту же пару той же валютой — материал не различает правд
    и на повторе. Число встреч названо честно (спрос — та же
    валюта, что cantdo).
    """
    names = entry.get("truths") or []
    count = len(names) if names else 2
    names_text = "; ".join(names)[:160] if names else (
        "правды расходятся на пробах")
    return ("Ваши примеры подходят не одной моей догадке — их {} "
            "({}). Одна из них — совпадение, не смысл. Дайте ещё "
            "одну пару «вход = ответ» в ту же просьбу — где догадки "
            "расходятся. Вы просили это {} раз — я помню материал "
            "той встречи и не перебираю заново. Записала в "
            "не-умения (спрос: {}).".format(
                count, names_text, asked, asked),
            "кузница: правды расходятся на пробах, память поиска "
            "жива ({})".format(subject),
            "не уверен")
