# -*- coding: utf-8 -*-
"""Связь-цели: цель из разрыва структуры знания (этап 175, шаг 5
столпа единого пространства смысла — «поле в целях»).

До этапа собственные цели Агни рождались из двух источников: СПРОС
(пробел со спросом ≥ GOAL_DEMAND, owngoals.set_from_map, этап 98)
и ИНТЕРЕС (слово, чьей речью предсказатель дважды удивился, этап
171). Оба смотрят на СЛОВА — спрос пользователя и удивление речи.
Разрыв СТРУКТУРЫ самого знания целью не бывал никогда: система,
у которой «кот это зверь» и «пёс это зверь», в одном факте от того,
чтобы её вывод соединил понятия («зверь это пёс» — и цепной вывод
этапа 161 замкнёт кот → зверь → пёс), не замечает этого и не хочет
этого. А цель из структуры — прямой кирпень требования 6 цели
(саморазвитие без человека: человек не обязан направлять) и плана
уровня 10 («Шаг 5 — поле в целях: цель ставится не только из
спроса, но и из разрыва связей — „не хватает связать X и Y“»).

Связь-цель — третий источник собственных целей:

1. ПОИСК РАЗРЫВА (best_pair): факты памяти дают индекс «слово-мост
   -> субъекты, чьи объекты его несут»; пара субъектов с общим
   словом-мостом, между которыми НЕТ связи (прямого факта в обе
   стороны и пути цепного вывода в обе стороны), — разрыв. Сила —
   число общих слов-мостов; главнее пара «в одном факте от
   соединения» (одна из двух связей моста уже целый факт —
   gapthink.missing: «кот это зверь» есть, не хватает «зверь
   это пёс»);
2. ПОСТАНОВКА (set_from_structure): разрыв становится ЦЕЛЬЮ —
   обязательством до закрытия, как у целей-слов (прецедент owngoals:
   открытая цель не меняется, одна за раз). Приоритет честен:
   спрос главнее, интерес главнее — связь-цель живёт в полной
   тишине спроса и любопытства (третий голос, самый тихий);
3. БАННЕР (line): цель зовёт узнать ТОЧНУЮ недостающую связь
   («не хватает связи «зверь это пёс» — просто скажите её, и мой
   вывод соединит понятия») — тот же мост, что отвечает ветвь
   «каких фактов не хватает» (gapthink, этап 168): один кирпичик
   моста на вопрос человека и на собственную цель;
4. ЗАКРЫТИЕ (close_connected): событие, а не молчание — как только
   понятия связаны (прямой факт или путь вывода в любую сторону),
   цель закрывается благодарностью в реплике («Моя цель выполнена:
   связать «кот» и «пёс» — спасибо!») тем же местом цикла, что
   закрывает цели-слова (repl.close_gained и гигиена при старте —
   одно правило закрытия на все источники знания).

Правила честности (одна валюта с owngoals):

- цель ставится только из настоящих данных: пара с общим словом-
  мостом из ФАКТОВ (не из встречаемости поля — знание точнее
  встречаемости, цель должна быть достижимой), связи между сторонами
  нет (прямой факт и путь — в обе стороны);
- причина цели честно названа в баннере: «вижу между ними N общих
  слов-мостов — стало интересно связать самой» — без спроса
  пользователя, изнутри структуры знания;
- совет цели точен и пересчитывается на каждом показе: недостающие
  связи названы человеческими фразами (gapthink.missing), уже
  существующие ЦЕЛИКОМ связи не советуются (проверка фактом);
- одна связь-цель за раз и потолок MAX_GOALS (обязательство,
  не показ); открытая цель не меняется на «более сильную»;
- потолки поиска названы числами: BRIDGE_CAP слов-мостов,
  SIDE_CAP субъектов на мост, PATH_TRIES проверок пути — на памяти
  из сотен фактов разрыв ищется мгновенно, а честное «быстро
  не нашлось — не нашлось» вместо вечного перебора пар;
- петля меряется журналом петель (loopmeter.goal_opened/
  goals_closed, этап 139): возраст «нашла разрыв → знание замкнуло»
  честно переживает перезапуски — связь-цель и есть оборот петли
  «разрыв структуры → цель → знание»;
- битый файл молча отбрасывается: потеря целей не роняет программу
  — худшее, что случится, цель будет поставлена заново из той же
  структуры знания.

Файл data/linkgoals.json — {"x|y": сила}: ключ — нормализованные
стороны через «|» (нормализация убирает знаки — «|» в словах
бывать не может), значение — сила разрыва (число общих слов-мостов
в момент постановки). Формат сознательно плоский, как прежний формат
owngoals ({слово: спрос}): чем проще запись, тем труднее её сломать.

Кирпичики модуля (по методике: вход, выход, функция):

- best_pair(state) -> (X, Y, сила) / None: самый ценный разрыв —
  пара понятий с общим словом-мостом и без связи между ними;
- _has_link(memory, x, y) -> bool: правда ли, что «x это y» —
  целый факт (объект совпал целиком, не словом);
- _connected(memory, x, y) -> bool: связаны ли понятия (прямой
  факт или путь вывода в любую сторону);
- set_from_structure(state) -> (X, Y) / None: разрыв становится
  целью (в тишине спроса и интереса);
- close_connected(memory) -> [(X, Y)]: закрывает цели, чьи понятия
  связались, — событие для реплики;
- line(state) -> str: строка баннера с точным советом, какой связи
  не хватает;
- pair()/words()/count()/has() -> взгляд на открытые цели.

Импорты text/triples/chainthink/gapthink — внутри методов (лениво):
state.py создаёт LinkGoals, gapthink знает AppState — прямой импорт
замкнул бы кольцо (прецедент — owngoals: «from . import text»
внутри set_goal). Модуль маленький и самостоятельный: знает систему
файлов и память фактов; ни про консоль, ни про хранение путей.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # relationlisten — только аннотации (ветвь не тянет склад)
    from . import relationlisten

# Разделитель сторон в ключе цели: нормализация убирает знаки, «|»
# в словах памяти не бывает — ключ однозначно делится на стороны.
SEPARATOR = "|"

# Потолок открытых связь-целей: по устройству их одна за раз
# (точность важнее охвата), потолок защищает память от чужого файла
# (прецедент MAX_GOALS у owngoals).
MAX_GOALS = 10

# Потолки поиска разрыва (честные границы, названные числами):
# BRIDGE_CAP — сколько слов-мостов рассматривать (по алфавиту,
# детерминизм), SIDE_CAP — сколько субъектов на каждом мосту
# (пары внутри первых, устойчиво от запуска к запуску), PATH_TRIES —
# сколько лучших пар проверить на связь (проверка пути — самая
# дорогая часть; дальше потолка честное «не нашлось быстро —
# не нашлось», прецедент VISIT_CAP цепного вывода).
BRIDGE_CAP = 40
SIDE_CAP = 8
PATH_TRIES = 8


def _key(x: str, y: str) -> str:
    """Ключ цели: нормализованные стороны через «|» (порядок алфавит)."""
    from . import text

    one, other = sorted((text.normalize(x), text.normalize(y)))
    return one + SEPARATOR + other


def _sides(key: str) -> Optional[Tuple[str, str]]:
    """Ключ -> (X, Y) / None: стороны по «|» (чужой ключ — None)."""
    if SEPARATOR not in key:
        return None
    one, _, other = key.partition(SEPARATOR)
    if not one or not other or SEPARATOR in other:
        return None
    return one, other


def _has_link(memory, x: str, y: str) -> bool:
    """Правда ли, что «x это y» — целый факт (объект совпал ЦЕЛИКОМ).

    Кирпичик честности совета: мост называет слово объекта («зверь»
    из «кот это зверь лесной»), а фактом является только ЦЕЛАЯ связь
    («кот это зверь»), не слово в ней. Существует ли целая связь —
    решает совпадение нормализованного объекта, тем же правилом,
    что вершины графа цепного вывода.
    """
    from . import text, triples

    for _key_fact, _value, obj in triples.about(memory, x):
        if text.normalize(obj) == text.normalize(y):
            return True
    return False


def _connected(memory, x: str, y: str,
               relations: Optional["relationlisten.Relations"] = None
               ) -> bool:
    """Связаны ли понятия: прямой факт или путь вывода (в любую сторону).

    Одна проверка на постановку и закрытие: цель «связать X и Y»
    закрыта, когда понятия связаны — прямым фактом (сказали «X это
    Y») или путём цепного вывода (этап 161) в любую из сторон; между
    свободными направлениями система не выбирает — связь есть связь.
    Этап 194: relations (склад выученных связей) делает путь зрячим
    и на рёбрах-глаголах; None — граф только из троек «это» (старые
    вызовы видят прежний граф).
    """
    if _has_link(memory, x, y) or _has_link(memory, y, x):
        return True
    from . import chainthink

    return (chainthink.path(memory, x, y, relations) is not None
            or chainthink.path(memory, y, x, relations) is not None)


def best_pair(state) -> Optional[Tuple[str, str, int]]:
    """Самый ценный разрыв структуры: (X, Y, сила) / None.

    Разрыв — пара субъектов фактов с общим словом-мостом (слово
    встречается в объектах обеих сторон), между которыми НЕТ связи
    (_connected в обе стороны ложен). Сила пары — число общих
    слов-мостов; главнее пара «в одном факте от соединения» (одна
    из связей моста — уже целый факт: научить ОДНУ связь, и вывод
    соединит). Порядок устойчив: сила близости, число мостов,
    алфавит (детерминизм: одна структура — одна цель). Потолки
    BRIDGE_CAP/SIDE_CAP/PATH_TRIES держат поиск мгновенным на
    памяти из сотен фактов; за границей — честный None.
    """
    from . import text, triples

    memory = state.memory
    # Индекс мостовых слов: слово -> субъекты, чьи объекты его
    # несут; и индекс целых связей: (субъект, целый объект) — им
    # решается «в одном факте от соединения». Один проход по тройкам.
    by_word: Dict[str, set] = {}
    full: set = set()
    for x, y, _value, _kind in triples.items(memory):
        clean = text.normalize(y)
        full.add((x, clean))
        for word in clean.split():
            if word:
                by_word.setdefault(word, set()).add(x)
    # Пары-кандидаты: общий объект-мост у обеих сторон. Потолок
    # BRIDGE_CAP тратится на САМЫЕ БОГАТЫЕ мосты (по числу субъектов,
    # потом алфавит): слово с одним субъектом пары не даёт и потолка
    # не тратит — алфавитный срез рано или поздно вытеснил бы
    # настоящие мосты шумом одиночных слов (находка нагрузочного
    # прогона этапа: 60 слов-одиночек съедали весь срез).
    pairs: Dict[Tuple[str, str], set] = {}
    rich = sorted(
        ((len(subs), word) for word, subs in by_word.items()
         if len(subs) >= 2),
        key=lambda item: (-item[0], item[1]))
    for _count, bridge in rich[:BRIDGE_CAP]:
        subjects = sorted(by_word[bridge])[:SIDE_CAP]
        for index, one in enumerate(subjects):
            for other in subjects[index + 1:]:
                if one != other:
                    pairs.setdefault((one, other), set()).add(bridge)
    if not pairs:
        return None
    ranked = []
    for (x, y), bridges in pairs.items():
        near = any((x, bridge) in full or (bridge, y) in full
                   for bridge in bridges)
        # Близкая пара (один факт до соединения) главнее дальней;
        # дальше — сила (число мостов), потом алфавит.
        ranked.append(((0 if near else 1, -len(bridges), x, y), (x, y)))
    ranked.sort(key=lambda item: item[0])
    checked = 0
    for _score, (x, y) in ranked:
        if checked >= PATH_TRIES:
            return None  # честный потолок: быстро не нашлось — не нашлось
        checked += 1
        if _connected(memory, x, y, state.relations):
            continue  # уже связаны — не разрыв
        strength = len(pairs[(x, y)])
        return x, y, strength
    return None


class LinkGoals:
    """Связь-цели Агни: разрыв структуры знания — обязательство до замыкания."""

    def __init__(self, path: Optional[PathLike] = None, meter=None):
        """path=None — цели только в ОЗУ (проверки); иначе — долговременные.

        meter — журнал петель самоулучшения (этап 139): начало и
        замыкание петли «разрыв структуры → знание» пишутся в него;
        None — цели живут без меры (проверки маленьких состояний).
        """
        self._path = path
        self._meter = meter
        self._items: Dict[str, int] = {}
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    # ---- постановка ----

    def set_from_structure(self, state) -> Optional[Tuple[str, str]]:
        """Разрыв структуры становится целью: (X, Y) / None.

        Приоритет честен: спрос главнее, интерес главнее — связь-цель
        живёт в полной тишине спроса и любопытства (открытая цель
        любого вида — обязательство, не показ: третьего голоса
        при живых первых двух не бывает). Открытая связь-цель не
        меняется на «более сильную» (та же валюта, что у owngoals);
        разрыва нет — None без постановки.
        """
        if state.owngoals.count() or self._items:
            return None
        found = best_pair(state)
        if found is None:
            return None
        x, y, strength = found
        self._items[_key(x, y)] = strength
        self._save()
        # Петля меряется журналом петель (прецедент owngoals): возраст
        # «нашла разрыв → знание замкнуло» честно переживает
        # перезапуски — связность знания и есть оборот петли.
        if self._meter is not None:
            self._meter.goal_opened(_key(x, y))
        return x, y

    # ---- взгляд ----

    def words(self) -> List[Tuple[str, str]]:
        """Открытые связь-цели: [(X, Y)] по силе (сильные раньше),
        потом алфавит — устойчиво от запуска к запуску."""
        pairs = []
        for key, strength in self._items.items():
            sides = _sides(key)
            if sides is not None:
                pairs.append((sides, strength))
        pairs.sort(key=lambda item: (-item[1], item[0][0], item[0][1]))
        return [one for one, _strength in pairs]

    def pair(self) -> Optional[Tuple[str, str]]:
        """Главная открытая связь-цель: (X, Y) / None."""
        found = self.words()
        return found[0] if found else None

    def has(self, x: str, y: str) -> bool:
        """Правда ли, что пара — открытая связь-цель."""
        return _key(x, y) in self._items

    def count(self) -> int:
        """Сколько открытых связь-целей."""
        return len(self._items)

    # ---- закрытие ----

    def close_connected(self, memory,
                        relations: Optional["relationlisten.Relations"] = None
                        ) -> List[Tuple[str, str]]:
        """Закрывает цели, чьи понятия связались: [(X, Y)].

        Одно правило закрытия на все источники знания (прецедент —
        owngoals.close_learned): прямой факт или путь вывода в любую
        сторону закрывают цель; закрытое удаляется и возвращается
        списком пар для честного события в реплике. Мусорный ключ
        (чужой файл) тихо убирается — это не закрытие, а гигиена.
        """
        closed: List[Tuple[str, str]] = []
        changed = False
        for key in list(self._items):
            sides = _sides(key)
            if sides is None:
                del self._items[key]  # чужой ключ — тихая гигиена
                changed = True
                continue
            x, y = sides
            if _connected(memory, x, y, relations):
                closed.append((x, y))
                del self._items[key]
                changed = True
        if changed:
            self._save()
            if closed and self._meter is not None:
                self._meter.goals_closed(
                    [_key(x, y) for x, y in closed])
        return closed

    # ---- баннер ----

    def line(self, state) -> str:
        """Строка баннера об открытой связь-цели: точный совет.

        Причина цели честно названа («вижу между ними N общих
        слов-мостов — стало интересно связать самой» — без спроса
        пользователя, изнутри структуры знания). Совет пересчитывается
        на каждом показе по живому знанию: лучший мост (gapthink.
        bridges — тот же кирпичик, что отвечает вопросу «каких
        фактов не хватает»), из двух его связей советуются только
        НЕсуществующие целиком (gapthink.missing + _has_link); одна
        недостающая — «скажите её», две — «скажите обе». Моста
        больше нет — честное «не вижу» с зовом рассказать факт.
        Понятия уже связаны (знание выросло с прошлой проверки) —
        пустая строка: цель закроется событием, совет не нужен.
        """
        from . import gapthink

        found = self.pair()
        if found is None:
            return ""
        x, y = found
        strength = self._items[_key(x, y)]
        if _connected(state.memory, x, y, state.relations):
            return ""  # связано — закроется событием, совет не нужен
        head = ("Моя цель — связать «{}» и «{}» (вижу между ними {} {} "
                "— стало интересно связать самой).".format(
                    x, y, strength, _bridges_word(strength)))
        bridges = gapthink.bridges(state, x, y)
        if not bridges:
            return head + (" Моста пока не вижу — расскажите факт про "
                           "любое из них, и я стану искать мост снова.")
        bridge, _source = bridges[0]
        first, second = gapthink.missing(x, bridge, y)
        todo = []
        if not _has_link(state.memory, x, bridge):
            todo.append(first)
        if not _has_link(state.memory, bridge, y):
            todo.append(second)
        if not todo:
            return ""  # обе связи моста — целые факты: связано, совет не нужен
        if len(todo) == 1:
            advice = ("Вижу мост «{}»: не хватает связи «{}» — просто "
                      "скажите её, и мой вывод соединит понятия.".format(
                          bridge, todo[0]))
        else:
            advice = ("Вижу мост «{}»: не хватает связей «{}» и «{}» — "
                      "скажите обе, и мой вывод соединит понятия.".format(
                          bridge, todo[0], todo[1]))
        return head + " " + advice

    # ---- хранение ----

    def _save(self) -> None:
        """Сохраняет цели в файл, если они долговременные.

        Неудачное сохранение не роняет цели: они остаются в ОЗУ
        (тихие ошибки, прецедент — все хранилища).
        """
        if self._path is not None:
            files.write_text(
                self._path,
                json.dumps(self._items, ensure_ascii=False,
                          sort_keys=True))

    @staticmethod
    def _parse(raw: Optional[str]) -> Dict[str, int]:
        """Текст файла -> цели: {«x|y»: сила ≥ 1}.

        Чужой формат (списки, не-числа, ключ без «|», битый JSON)
        молча отбрасывается — потеря целей не роняет программу:
        худшее, что случится, цель будет поставлена заново из той
        же структуры знания при следующем старте.
        """
        if raw is None:
            return {}
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return {}
        if not isinstance(data, dict) or len(data) > MAX_GOALS:
            return {}
        items: Dict[str, int] = {}
        for key, strength in data.items():
            if (isinstance(key, str) and _sides(key) is not None
                    and isinstance(strength, int)
                    and not isinstance(strength, bool)
                    and strength >= 1):
                items[key] = strength
        return items


def _bridges_word(count: int) -> str:
    """Число + «общее слово-мост» в верной форме (честный русский).

    Та же забота о форме, что у owngoals.line («раз»/«раза»): баннер
    читает человек — «1 общее слово-мост», «2 общих слова-моста»,
    «5 общих слов-мостов».
    """
    if count % 10 == 1 and count % 100 != 11:
        return "общее слово-мост"
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return "общих слова-моста"
    return "общих слов-мостов"
