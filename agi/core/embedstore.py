# -*- coding: utf-8 -*-
"""Хранение нейро-основы опыта: файл data/embed.json (этап 179).

Вынесено из embed.py по потолку строк методики (гигиена этапа 179;
прецедент — storage.py, вынесенный из memory.py): модель живёт
в своём модуле, хранение — в своём, и они не знают внутренностей
друг друга — хранилищу передают данные и ОЖИДАЕМЫЕ параметры
(размерность, потолок словаря), чужой формат честно отбрасывается.

Формат файла: {"dim": D, "vocab": [слова], "in": [[векторы]],
"out": [[векторы]], "follows": {слово: {слово: встречи}},
счётчики (в том числе "sense" — события восприятия, этап 181;
"own" — {hits, tried, total} модель себя, этап 187: слияние
selfpredict в нейро-основу; "branch" — модель ветвей, этап 188;
"events" — модель событий восприятия, этап 189 — слияния последних
двух таблиц, шаг 6в столпа «Обучаемая основа»: табличных
предсказателей опыта больше нет; старый файл без полей читается
нулями — эволюция формата, не слом). Веса при записи квантуются
четырьмя знаками (честная потеря точности названа: файл — сотни
килобайт при полном словаре). Битый JSON, чужая размерность, чужой
формат — пустая модель: потеря файла не роняет программу, худшее —
нейро-основа выучится заново из живой речи (тихие ошибки, прецедент
— все хранилища). Отсутствующие счётчики старого файла читаются
нулями (эволюция формата, не слом).
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

from ..system import files
from ..system.files import PathLike

# Валидаторы индексов при чтении — семья embedread (гигиена этапа 300:
# embedstore упёрся в потолок 500 строк полем «qseams»); прежние
# имена _pairs/_pair_pairs/... жили здесь — переименованы в публичные
# имена своего модуля, договор прежний (чужой мусор — пустота).
from .embedread import (ask_pairs, first_pairs, measure, pair_pairs,  # noqa: F401
                         pairs, vectors)

# Потолок слов удивления, принимаемый из файла (этап 182): тот же
# потолок, что живой оборот модели (embed.EMBED_CURIOUS_CAP); число
# продублировано здесь, чтобы хранилище не лезло в модуль модели
# (изоляция ветвей: хранилище знает ФОРМАТ, модель — ПОВЕДЕНИЕ).
_CURIOUS_CAP = 256


def save(path: PathLike, words: List[str],
         vec_in: List[List[float]],
         vec_out: List[List[float]], follows: Dict[str, Dict[str, int]],
         context: int,
         hits: int, tried: int, total: int, pairs: int,
         sense: int = 0, own: Optional[Dict[str, int]] = None,
         curious: Optional[Dict[str, int]] = None,
         branch: Optional[Dict[str, int]] = None,
         events: Optional[Dict[str, int]] = None,
         ipairs: int = 0,
         vision: Optional[Dict] = None,
         user_words: Optional[List[str]] = None,
         code_pos: int = 0,
         space: Optional[Dict] = None,
         echo: Optional[Dict] = None,
         sspace: Optional[Dict] = None,
         posw: Optional[List[float]] = None,
         nexts: Optional[Dict[str, Dict[str, int]]] = None,
         pnexts: Optional[Dict[str, Dict[str, Dict[str, int]]]] = None,
         tnexts: Optional[Dict[str, Dict[str, Dict[str,
         Dict[str, int]]]]] = None,
            qfirsts: Optional[Dict[str, Dict[str, int]]] = None,
         qkinds: Optional[Dict[str, Dict[str, int]]] = None,
         fforms: Optional[Dict[str, Dict[str, int]]] = None,
         qseams: Optional[Dict[str, Dict[str, Dict[str, int]]]] = None,
         learned: Optional[List[str]] = None
         ) -> None:
    """Пишет модель атомарно (временный файл -> замена цели).

    Квантование четыре знака держит файл компактным; запись редко
    (лень FLUSH_EVERY в embed.py), и её стоимость не входит в живой
    оборот реплики. Неудача тихая: модель живёт дальше в ОЗУ.
    Поле "curious" — слова удивления нейро-основы (этап 182, шаг 4
    столпа «Обучаемая основа»: ошибка предсказания как голос
    любопытства); поля-меры само-моделей — счётчики одной валюты
    {hits, tried, total}: "own" (этап 187), "branch" (этап 188),
    "events" (этап 189); "user_words" — книга происхождения слов
    (этап 202, свой голос порождения: записи живой речи без знака
    и записи тихих потоков со знаками «чуй:»/«умение:»; старый файл
    без поля читается пустой книгой — слова доучатся из потоков,
    эволюция формата, не слом); "space" — проекция признаков
    в пространство смысла (этап 223: матрица, типичная картина
    альбома, число взглядов; старый файл без поля читается пустой
    проекцией); "echo" — слуховой мост (этап 224: векторы слов-
    классов в пространстве признаков слуха) и "sspace" — проекция
    громкостей в смысл (та же матрица, что "space", только для
    звука; старый файл без полей читается пустым мостом и свежей
    проекцией); "posw" — веса позиций скрытого слоя (этап 232:
    порядок слов в субстрате; старый файл без поля читается None —
    проводка оставит равные веса, эволюция формата, не слом);
    "nexts" — индекс преемников (этап 276): {слово: {СЛЕДУЮЩЕЕ:
    встречи}}, только дистанция 0 — цепной порядок порождения;
    старый файл без поля читается пустым индексом (доучится
    живой речью); "pnexts" — индекс ПАРНЫХ преемников (этап 281,
    развязка повторов): {предшественник: {слово: {СЛЕДУЮЩЕЕ:
    встречи}}} — двухсловный ключ порядка; старый файл без поля
    читается пустым индексом (доучится живой речью, эволюция
    формата, не слом); "tnexts" — индекс ВОПРОСНЫХ преемников
    (этап 282, связь с вопросом): {слово вопроса:
    {предшествователь: {слово: {СЛЕДУЮЩЕЕ: встречи}}}} — ключ
    трёхсловный с вопросом, развязывает шаблон ответа между
    предметами; старый файл без поля читается пустым индексом
    (доучится живой речью, эволюция формата, не слом);
    "qfirsts" — индекс ВОПРОСНОГО СЕМЕНИ (этап 285, стык
    девственного вида): {слово вопроса: {первое слово ответа:
    встречи}} — семя первого шага прохода двойника при мёртвом
    стыке вида; старый файл без поля читается пустым индексом
    (доучится живой речью, эволюция формата, не слом);
    "qkinds" — индекс ВОПРОСНОГО ВИДА (этап 287, форма без
    оборота): {слово вопроса: {вид ответа: встречи}} — обучаемый
    маршрут от ключа вопроса к ветви; старый файл без поля
    читается пустым индексом (доучится живой речью, эволюция
    формата, не слом).
    "fforms" — индекс ВОПРОСНОЙ ФОРМЫ (этап 295, форма без
    истории): {слово просьбы: {вид ответа: встречи}} — обучаемый
    маршрут от формы просьбы к ветви («расскажи» -> сводка);
    старый файл без поля читается пустым индексом (доучится
    живой речью, эволюция формата, не слом).
    "qseams" — индекс ВОПРОСНОГО ШВА конца вида (этап 300, шов
    со знаком вопроса): {слово вопроса: {знак конца вида: {первое
    слово ответа: встречи}}} — шов «конец вида -> первое слово»
    развязан вопросом предмета; старый файл без поля читается
    пустым индексом (доучится живой речью, эволюция формата,
    не слом).
    "learned" — знаки выученных фраз (этап 370, рана 179: дубль
    консолидации при старте): список normalize(фраз), чья живая
    учёба уже в векторах и индексах файла; консолидация при старте
    (embed.learn_history) по знаку фразу пропускает — счёт встреч
    не удваивается; старый файл без поля читается пустой книгой
    знаков (первый рестарт честно переучит журнал один раз, дальше
    дублей нет — эволюция формата, не слом). Потолок знаков —
    у модели (LEARNED_CAP, прецедент USER_CAP книги слов).
    Старый файл без полей читается пустым.
    """
    files.write_text(
        path,
        json.dumps({
            "dim": len(vec_in[0]) if vec_in else 0,
            "context": context,
            "vocab": words,
            "in": [[round(value, 4) for value in row] for row in vec_in],
            "out": [[round(value, 4) for value in row] for row in vec_out],
            "follows": {word: dict(row) for word, row in follows.items()},
            "nexts": {word: dict(row)
                      for word, row in (nexts or {}).items()},
            "pnexts": {word: {inner: dict(row)
                              for inner, row in part.items()}
                       for word, part in (pnexts or {}).items()},
            "tnexts": {ask: {prev: {last: dict(bucket)
                                    for last, bucket in inner.items()}
                             for prev, inner in part.items()}
                       for ask, part in (tnexts or {}).items()},
            "qfirsts": {ask: dict(row)
                        for ask, row in (qfirsts or {}).items()},
            "qkinds": {ask: dict(row)
                       for ask, row in (qkinds or {}).items()},
            "fforms": {lead: dict(row)
                       for lead, row in (fforms or {}).items()},
            "qseams": {ask: {end: dict(bucket)
                            for end, bucket in part.items()}
                       for ask, part in (qseams or {}).items()},
            "learned": list(learned) if learned else [],
            "hits": hits, "tried": tried, "total": total, "pairs": pairs,
            "ipairs": ipairs,
            "own": dict(own) if own else {"hits": 0, "tried": 0,
                                          "total": 0},
            "branch": dict(branch) if branch else {"hits": 0, "tried": 0,
                                                   "total": 0},
            "events": dict(events) if events else {"hits": 0, "tried": 0,
                                                    "total": 0},
            "sense": sense,
            "curious": dict(curious) if curious else {},
            "vision": dict(vision) if vision else {},
            "user_words": list(user_words) if user_words else [],
            "code": int(code_pos),
            "space": dict(space) if space else {},
            "echo": dict(echo) if echo else {},
            "sspace": dict(sspace) if sspace else {},
            "posw": [round(value, 4) for value in posw]
            if posw else []},
            ensure_ascii=False, sort_keys=True))


def load(path: PathLike, dim: int,
         vocab_cap: int, context: int = 3) -> Dict:
    """Читает модель: слова, векторы, индекс продолжений, счётчики.

    Ожидаемые параметры передаёт модель (dim, context, vocab_cap).
    Этап 239 «Ёмкость — данные»: файл ДРУГОЙ размерности больше
    не выбрасывается — векторы МИГРИРУЮТ в новую ёмкость пересевом
    (embedsize.widen: копия начала + малый шум в хвосте; опыт
    переживает смену ёмкости). Словарь сверх потолка — по-прежнему
    пустая модель (чужой формат честно отбрасывается, а не чинится
    наугад). Глубина окна читается из поля «context» (старый файл
    без поля — 3, эволюция формата, не слом) и мигрируют веса
    позиций до новой глубины.
    """
    from . import embedsize
    raw = files.read_text(path)
    if raw is None:
        return empty()
    try:
        data = json.loads(raw)
    except ValueError:  # битый JSON
        return empty()
    if not isinstance(data, dict):
        return empty()
    file_dim = data.get("dim")
    if not isinstance(file_dim, int) or isinstance(file_dim, bool) \
            or file_dim <= 0:
        return empty()
    file_context = data.get("context")
    if not isinstance(file_context, int) or isinstance(file_context, bool) \
            or file_context <= 0:
        file_context = 3  # старый файл без поля (эволюция формата)
    words = data.get("vocab")
    if not isinstance(words, list) or len(words) > vocab_cap:
        return empty()
    words = [word for word in words if isinstance(word, str)]
    vec_in = vectors(data.get("in"), len(words), file_dim)
    vec_out = vectors(data.get("out"), len(words), file_dim)
    if vec_in is None or vec_out is None:
        return empty()
    # Этап 239: чужая размерность — МИГРАЦИЯ, не пустая модель.
    migrated = file_dim != dim or file_context != context
    if file_dim != dim:
        vec_in = embedsize.migrate(vec_in, dim)
        vec_out = embedsize.migrate(vec_out, dim)
    follows = pairs(data.get("follows"))
    # Индекс преемников (этап 276): {слово: {СЛЕДУЮЩЕЕ слово:
    # встречи}} — только дистанция 0; старый файл без поля читается
    # пустым (эволюция формата, не слом: преемники доучатся живой
    # речью, продолжения прежние).
    nexts = pairs(data.get("nexts"))
    # Индекс ПАРНЫХ преемников (этап 281, развязка повторов):
    # {предшественник: {слово: {СЛЕДУЮЩЕЕ: встречи}}} — двухсловный
    # ключ порядка; старый файл без поля читается пустым (эволюция
    # формата, не слом: пары доучатся живой речью, одиночные
    # преемники прежние).
    pnexts = pair_pairs(data.get("pnexts"))
    # Индекс ВОПРОСНЫХ преемников (этап 282, связь с вопросом):
    # {слово вопроса: {предшественник: {слово: {СЛЕДУЮЩЕЕ:
    # встречи}}}} — ключ трёхсловный с вопросом; старый файл без
    # поля читается пустым (эволюция формата, не слом: пары доучатся
    # живой речью, парные преемники прежние).
    tnexts = ask_pairs(data.get("tnexts"))
    # Индекс ВОПРОСНОГО СЕМЕНИ (этап 285): старый файл без поля
    # читается пустым индексом — доучится живой речью.
    qfirsts = first_pairs(data.get("qfirsts"))
    # Индекс ВОПРОСНОГО ВИДА (этап 287, форма без оборота):
    # {слово вопроса: {вид ответа: встречи}} — обучаемый маршрут
    # к ветви; старый файл без поля читается пустым (эволюция
    # формата, не слом: маршрут доучится живой речью).
    qkinds = first_pairs(data.get("qkinds"))
    # Индекс ВОПРОСНОЙ ФОРМЫ (этап 295, форма без истории):
    # {слово просьбы: {вид ответа: встречи}} — форма просьбы
    # обобщается между предметами; старый файл без поля читается
    # пустым (эволюция формата, не слом: форма доучится живой
    # речью, прецедент — «qkinds»).
    fforms = first_pairs(data.get("fforms"))
    # Индекс ВОПРОСНОГО ШВА конца вида (этап 300): {слово вопроса:
    # {знак конца вида: {первое слово: встречи}}} — шов «конец вида
    # -> первое слово» развязан вопросом предмета; старый файл без
    # поля читается пустым (эволюция формата, не слом: шов доучится
    # живой речью, склейки прежние).
    qseams = pair_pairs(data.get("qseams"))
    # Знаки выученных фраз (этап 370, рана 179 — дубль консолидации):
    # список строк — normalize(фраз), чья живая учёба уже в файле.
    # Читается embedlearn.restore (кирпичикам знака жить вместе);
    # чужой мусор и старый файл без поля — пустая книга знаков
    # (первый рестарт переучит журнал один раз, дальше дублей нет;
    # эволюция формата, не слом — прецедент «user_words»).
    raw_learned = data.get("learned")
    if not isinstance(raw_learned, list):
        raw_learned = []
    learned = [key for key in raw_learned if isinstance(key, str)]
    counters = {}
    for name in ("hits", "tried", "total", "pairs", "ipairs", "sense"):
        value = data.get(name)
        if isinstance(value, int) and not isinstance(value, bool) \
                and value >= 0:
            counters[name] = value
    # Счётчики модели себя (этап 187): {hits, tried, total} — целые
    # числа; старое поле-число (тихая учёба этапа 179) и чужой мусор
    # читаются нулями (эволюция формата, не слом).
    own = measure(data.get("own"))
    # Счётчики модели ветвей (этап 188) и событий восприятия
    # (этап 189) — та же валюта меры {hits, tried, total}; старый
    # файл без полей читается нулями (эволюция формата, не слом).
    branch = measure(data.get("branch"))
    events = measure(data.get("events"))
    # Слова удивления (этап 182): {слово: промахов} — целые числа,
    # потолок EMBED_CURIOUS_CAP честен и файлу (чужой мусор
    # отбрасывается, как у curiosity таблиц этапа 171).
    curious: Dict[str, int] = {}
    raw_curious = data.get("curious")
    if (isinstance(raw_curious, dict)
            and len(raw_curious) <= _CURIOUS_CAP):
        for word, count in raw_curious.items():
            if (isinstance(word, str) and isinstance(count, int)
                    and not isinstance(count, bool) and count >= 0):
                curious[word] = count
    # Книга происхождения слов (этап 202, свой голос порождения):
    # список строк — живая речь (без знака) и тихие потоки («чуй:…»,
    # «умение:…»). Читается embedvoice.restore — кирпичикам голоса
    # жить вместе; чужой мусор — пустая книга (слова доучатся).
    user_words = data.get("user_words")
    if not isinstance(user_words, list):
        user_words = []
    # Позиция чтения карты кода (этап 222): целое неотрицательное;
    # старый файл без поля — нуль (чтение начнётся с начала).
    raw_pos = data.get("code")
    code_pos = raw_pos if (isinstance(raw_pos, int)
                           and not isinstance(raw_pos, bool)
                           and raw_pos >= 0) else 0
    # Веса позиций скрытого слоя (этап 232): список чисел 0..1
    # (длина — размер контекста модели, проверяет ПРОВОДКА, не
    # хранилище: размер живёт в двигателе, хранилище знает формат).
    # Чужой мусор и старый файл без поля — None (проводка оставит
    # стартовые равные веса, эволюция формата, не слом).
    raw_posw = data.get("posw")
    posw = None
    if isinstance(raw_posw, list) and raw_posw \
            and all(isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and 0.0 <= value <= 1.0 for value in raw_posw) \
            and len(raw_posw) == file_context:
        posw = [float(value) for value in raw_posw]
    # Этап 239: глубина окна МИГРИРУЕТ к ожидаемой — как векторы
    # к dim. Живёт у модели; файл читается с новой глубиной.
    if file_context != context:
        posw = embedsize.context_weights(posw, context) if posw \
            else None
    return {"words": words, "vec_in": vec_in, "vec_out": vec_out,
            "follows": follows, "nexts": nexts, "pnexts": pnexts,
            "tnexts": tnexts, "qfirsts": qfirsts, "qkinds": qkinds,
            "fforms": fforms, "qseams": qseams, "learned": learned,
            "hits": counters.get("hits", 0),
            "tried": counters.get("tried", 0),
            "total": counters.get("total", 0),
            "pairs": counters.get("pairs", 0),
            "ipairs": counters.get("ipairs", 0),
            "own": own,
            "branch": branch,
            "events": events,
            "sense": counters.get("sense", 0),
            "curious": curious,
            "vision": data.get("vision"),
            "user_words": user_words,
            "code": code_pos,
            "space": data.get("space"),
            "echo": data.get("echo"),
            "sspace": data.get("sspace"),
            "posw": posw,
            "context": context,
            "migrated": migrated}


def empty() -> Dict:
    """Пустая модель (битый файл, первого запуска, чужого формата)."""
    return {"words": [], "vec_in": [], "vec_out": [], "follows": {},
            "nexts": {}, "pnexts": {}, "tnexts": {}, "qfirsts": {},
            "qkinds": {}, "fforms": {}, "qseams": {}, "learned": [],
            "hits": 0, "tried": 0, "total": 0, "pairs": 0, "ipairs": 0,
            "own": {"hits": 0, "tried": 0, "total": 0},
            "branch": {"hits": 0, "tried": 0, "total": 0},
            "events": {"hits": 0, "tried": 0, "total": 0},
            "sense": 0, "curious": {}, "vision": None, "user_words": [],
            "code": 0, "space": None, "echo": None, "sspace": None,
            "posw": None, "context": 3, "migrated": False}
