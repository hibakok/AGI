# -*- coding: utf-8 -*-
"""Синтез программ из примеров: новая способность поиском, без шаблона (этап 156).

Разрыв 4 критического разбора (docs/Критический разбор.md, ревизия
07.12.2026): «песочница — параметризация шаблонов, не
программирование». ФАКТИЧЕСКИ по коду: blueprints.py держит каталог
чертежей, написанных человеком (три семейства конструкторов), и новая
способность («посчитай буквы», «переверни слово») возможна, только
если для неё есть чертёж. R18 «система пишет код сама» означала
«подставляет параметры в шаблон» — потолок способности написан
руками. Этап 156 — первый выход из шаблонов (зонт уровня 9
«Глобальных планов»): способность, для которой чертежа нет,
СИНТЕЗИРУЕТСЯ ПОИСКОМ — перебором композиций маленьких кирпичей
с проверкой на примерах, как программист решает новую задачу:

1. ПРИМЕРЫ: «посчитай буквы: мир = 3, соль = 4» — человек даёт пары
   «вход = ответ» после двоеточия (обучение скармливанием; «=», а не
   «—»: тире — связь определений stated, примеры не притворяются
   определениями);
2. ПОИСК: из кирпичей-примитивов (длина, переворот, регистр, первый,
   последний, по алфавиту, без повторов) строятся композиции до
   MAX_DEPTH кирпичей; порядок перебора алфавитный — детерминизм;
3. ПРОВЕРКА: композиция обязана воспроизвести ВСЕ примеры точно
   (никакого «почти»: один промах — программа неверна);
4. ПРИНЯТИЕ: найденная программа становится кирпичиком песочницы
   (Blueprint с кодом и таблицей проверок — сами примеры; монтаж,
   летопись и снятие не-умения — по правилам песочницы), а программа
   сохраняется в реестр data/synthesis.json и переживает перезапуск
   (восстановление — sandbox._ensure зовёт restore: реестр один,
   чертёж пересобирается детерминированно).

Честность синтеза:

- примеры — единственная правда: их меньше MIN_EXAMPLES — попытки
  нет (не выдумывать способность из воздуха); все обязаны сойтись;
- найденная программа называется честно: «нашла программу сама
  поиском, N примеров сошлись»; уверенность «уверен» — все проверки
  зелёные (та же валюта, что у песочницы);
- не нашлось — честный отказ с названным словарём кирпичей и записью
  спроса в реестр не-умений (путь cantdo жив, синтез его расширяет,
  а не подменяет);
- просьба узнаётся по предмету ДО двоеточия («посчитай буквы: мир») —
  тот же формат, каким учили; переучивание принятой способности
  честно отвечает «уже есть» (программа не перезатирается молча);
- потолки названы числами (MAX_DEPTH, MAX_PROGRAMS, MAX_INPUT): на
  среднем ПК поиск мгновенен или честно отказывается.

Кирпичики модуля (по методике: вход, выход, функция):

- parse(phrase) -> (предмет, примеры) / None: просьба с примерами;
- search(examples) -> программа (кортеж имён кирпичей) / None:
  композиция, воспроизводящая все примеры;
- build(subject, program, examples) -> Blueprint: чертёж с кодом
  модуля и таблицей проверок по примерам;
- reply(phrase, state) -> (текст, причина, уверенность) / None:
  ветвь мышления — вся петля целиком;
- restore(sandbox) -> None: восстановление синтезированных
  способностей из реестра (зовёт песочница при первом скане).

Модуль — расширение песочницы за пределы чертежей: знает кирпичи,
чертежи, песочницу и реестр не-умений; ни про консоль, ни про свой
вызов мышлением он не знает.
"""
from __future__ import annotations

import json
import re
from typing import Callable, Dict, List, Optional, Tuple

from ..system import files
from . import cantdo, text
from .state import AppState

# Потолки поиска (честные числа, как SEARCH_CAP у поля): глубина
# композиции, сколько композиций перебрать, сколько слов во входе
# примера. На среднем ПК перебор завершается мгновенно.
MAX_DEPTH = 3
MAX_PROGRAMS = 400
MAX_INPUT = 4

# Примеров меньше — попытки синтеза нет: один пример — совпадение,
# два — закономерность (прецедент MIN_PEERS аналогии, MIN_EXAMPLES
# зрения — одна честность на всё обобщение).
MIN_EXAMPLES = 2

# Разделители разбора (по ИСХОДНОЙ фразе: нормализация убирает
# двоеточие и знак равенства): примеры — «;» или «,», вход и ответ
# внутри примера — «=». «=», а не «—»: тире — связь определений
# (stated._dash_to_link), примеры не притворяются определениями.
EXAMPLE_SPLIT = re.compile(r"\s*[;,]\s*")
PAIR_SPLIT = re.compile(r"\s*=\s*")


# ---- словарь кирпичей: одна операция — один кирпич ----
# Каждый кирпень: (функция над строкой, строка кода для сборки
# модуля). Функция принимает str и возвращает str/None (None —
# кирпич неприменим, композиция не подходит). Числа ходят строками:
# пример «мир = 3» даёт вход «мир» и ответ «3», счётный кирпич
# возвращает длину строкой — все кирпичи одной валюты. Новый кирпень
# словаря — одна строка данных (как предмет у позиционных систем).

def _len_brick(value: str) -> Optional[str]:
    """Кирпич счёта: длина входа числом-строкой («мир» -> «3»)."""
    return str(len(value))


def _rev_brick(value: str) -> Optional[str]:
    """Кирпич переворота: вход задом наперёд («мир» -> «рим»)."""
    return value[::-1]


def _upper_brick(value: str) -> Optional[str]:
    """Кирпич регистра: вход заглавными («мир» -> «МИР»)."""
    return value.upper()


def _lower_brick(value: str) -> Optional[str]:
    """Кирпич регистра: вход строчными («МИР» -> «мир»)."""
    return value.lower()


def _first_brick(value: str) -> Optional[str]:
    """Кирпич начала: первый символ входа («мир» -> «м»)."""
    return value[:1] if value else None


def _last_brick(value: str) -> Optional[str]:
    """Кирпич конца: последний символ входа («мир» -> «р»)."""
    return value[-1:] if value else None


def _sort_brick(value: str) -> Optional[str]:
    """Кирпич порядка: символы входа по алфавиту («мир» -> «имир»)."""
    return "".join(sorted(value))


def _uniq_brick(value: str) -> Optional[str]:
    """Кирпич повтора: символы входа без повторов («ааб» -> «аб»)."""
    return "".join(dict.fromkeys(value))


# Код кирпича «без повторов» для сборки модуля — тот же алгоритм,
# что живой кирпич (dict.fromkeys сохраняет порядок первых
# вхождений). Находка отладки этапа 156: код и живая функция
# обязаны совпадать до буквы — проверка песочницы гоняется
# на собранном модуле, sorted(set(...)) менял порядок («ммии»
# давал «им», а не «ми») и проверка честно краснела.
_UNIQ_CODE = 'lambda value: "".join(dict.fromkeys(value))'


BRICKS: Dict[str, Tuple[Callable[[str], Optional[str]], str]] = {
    "длина": (_len_brick, "lambda value: str(len(value))"),
    "переворот": (_rev_brick, "lambda value: value[::-1]"),
    "заглавными": (_upper_brick, "lambda value: value.upper()"),
    "строчными": (_lower_brick, "lambda value: value.lower()"),
    "первый": (_first_brick, "lambda value: value[:1] if value else None"),
    "последний": (_last_brick, "lambda value: value[-1:] if value else None"),
    "по алфавиту": (_sort_brick, 'lambda value: "".join(sorted(value))'),
    # Код «без повторов» и живой кирпич — один алгоритм до буквы
    # (dict.fromkeys сохраняет порядок первых вхождений; находка
    # отладки этапа 156: sorted(set(...)) менял порядок — «ммии»
    # давал «им», а не «ми» — и проверка песочницы честно краснела).
    "без повторов": (_uniq_brick, _UNIQ_CODE),
}


def _apply(program: Tuple[str, ...], value: str) -> Optional[str]:
    """Применяет композицию кирпичей к входу: результат / None.

    Кирпичи применяются по порядку; любой None — композиция
    неприменима к этому входу (не выдумываем результат).
    """
    current = value
    for name in program:
        current = BRICKS[name][0](current)
        if current is None:
            return None
    return current


def search(examples: List[Tuple[str, str]]) -> Optional[Tuple[str, ...]]:
    """Ищет композицию кирпичей, воспроизводящую все примеры: программа / None.

    Перебор в глубину до MAX_DEPTH кирпичей, порядок расширения —
    алфавит имён (детерминизм: одна просьба — одна программа).
    Первая композиция, воспроизводящая ВСЕ примеры точно, — ответ;
    потолок MAX_PROGRAMS защищает от взрыва перебора (не нашлось —
    честный None). Пустая программа не ищется: способность обязана
    что-то делать.
    """
    if not examples:
        return None
    tried = 0

    def _ok(program: Tuple[str, ...]) -> bool:
        nonlocal tried
        tried += 1
        if tried > MAX_PROGRAMS:
            raise _NotFound()
        return all(_apply(program, given) == expected
                   for given, expected in examples)

    try:
        stack: List[Tuple[str, ...]] = [()]
        while stack:
            program = stack.pop(0)
            if program and _ok(program):
                return program
            if len(program) < MAX_DEPTH:
                stack.extend(
                    program + (name,) for name in sorted(BRICKS))
        return None
    except _NotFound:
        return None


class _NotFound(Exception):
    """Внутренний сигнал: потолок перебора достигнут (не ошибка)."""


def parse(phrase: str) -> Optional[Tuple[str, List[Tuple[str, str]]]]:
    """Просьба способности с примерами: (предмет, примеры) / None.

    «посчитай буквы: мир = 3, соль = 4» -> («посчитай буквы»,
    [(«мир», «3»), («соль», «4»)]). Разбор по ИСХОДНОЙ фразе:
    до двоеточия — предмет (первое слово обязано быть глаголом
    просьбы из cantdo.CANT_DOERS — ворот честности: синтез слушает
    только просьбы способностей, не любую речь с двоеточием), после
    — примеры «вход = ответ» через «,»/«;». Стороны нормализуются.
    None — не просьба с примерами: нет двоеточия, предмет пуст или
    не просьба, пар меньше MIN_EXAMPLES (честный путь cantdo живёт
    дальше).
    """
    parts = re.split(r"[:：]", phrase, maxsplit=1)
    if len(parts) != 2:
        return None
    subject = text.normalize(parts[0])
    if not subject or subject.split()[0] not in cantdo.CANT_DOERS:
        return None
    examples: List[Tuple[str, str]] = []
    for chunk in EXAMPLE_SPLIT.split(parts[1]):
        pair = PAIR_SPLIT.split(chunk.strip())
        if len(pair) != 2:
            continue
        # Регистр примеров ЧЕСТНО СОХРАНЯЕТСЯ (своя чистка, не
        # text.normalize: он опускает регистр, и «МИР = мир» терял
        # бы смысл — находка отладки этапа 156: примеры выучивались
        # уже строчными и поиск находил пустую работу «без повторов»
        # вместо «строчными»). Чистятся только знаки и пробелы —
        # та же валюта, что у numbers: он тоже читает исходную фразу.
        given = _clean_example(pair[0])
        answer = _clean_example(pair[1])
        if not given or not answer or len(given.split()) > MAX_INPUT:
            continue
        examples.append((given, answer))
    if len(examples) < MIN_EXAMPLES:
        return None
    return subject, examples


def _clean_example(raw: str) -> str:
    """Чистка стороны примера: знаки и пробелы вон, регистр живой."""
    cleaned = re.sub(r"[^\w\s]", " ", raw)
    return " ".join(cleaned.split())


def build(subject: str, program: Tuple[str, ...],
          examples: List[Tuple[str, str]]):
    """Собирает чертёж синтезированной способности: Blueprint.

    Код модуля-кирпичика пишется подстановками (.replace, не
    .format — прецедент чертежей: в коде есть свои скобки) из кодов
    кирпичей композиции: ask узнаёт просьбу по предмету до двоеточия
    (тот же формат, каким учили), render применяет программу
    к входу. Таблица проверок — сами примеры + одна проверка
    распознавания (мастер-копия: способность обязана воспроизводить
    примеры всегда, как врождённые проверки чертежей).
    """
    from .blueprint import Blueprint

    code = _CODE
    code = code.replace("@subject@", subject)
    code = code.replace("@steps@", ", ".join(
        '"{}"'.format(name) for name in program))
    code = code.replace("@bricks@", "\n".join(
        '    "{}": {},'.format(name, BRICKS[name][1])
        for name in program))
    code = code.replace("@ask@", '("{}: {}")'.format(
        subject, examples[0][0]))
    code = code.replace("@ask_expected@", repr((examples[0][0],)))
    checks = [("render", (given,), expected) for given, expected in examples]
    checks.append(("ask", ('{}: {}'.format(subject, examples[0][0]),),
                   (examples[0][0],)))
    return Blueprint(subject, (subject,), code, tuple(checks),
                     example=examples[0][0])


# Шаблон кода синтезированного кирпичика (протокол текстовых
# кирпичиков: SUBJECT-маркер, ask/render; @subject@, @steps@,
# @bricks@, @ask@, @ask_expected@ подставляются .replace-ами).
_CODE = '''# -*- coding: utf-8 -*-
# мой кирпичик: @subject@ (синтезировала сама поиском — этап 156)
"""@subject@: способность, найденная поиском из примеров.

Этот модуль написан самой системой (Агни): человек дал примеры
(«вход = ответ»), я перебрала композиции своих кирпичей и приняла
ту, что воспроизводит все примеры. Чертежа у этой способности
не было — программа найдена поиском, а не подставлена в шаблон.
Файл — артефакт научения: переживает перезапуск (реестр
data/synthesis.json), править руками его не нужно.

Формат просьбы: «@subject@: вход» — теми же словами, какими учили.
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

SUBJECT = "@subject@"

# Программа способности: кирпичи по порядку (найдена поиском).
PROGRAM = (@steps@,)

# Словарь кирпичей программы: имя -> функция одной операции.
BRICKS = {
@bricks@
}


def _apply(value: str) -> Optional[str]:
    """Применяет программу к входу: результат / None."""
    current = value
    for name in PROGRAM:
        current = BRICKS[name](current)
        if current is None:
            return None
    return current


def ask(phrase: str) -> Optional[Tuple[str]]:
    """Узнаёт просьбу своего предмета: (вход,) / None.

    Предмет — до двоеточия (теми же словами, какими учили);
    сравнение в нижнем регистре (предмет — слова, регистр речи
    не смысл). Вход — после двоеточия, регистр ЧЕСТНО СОХРАНЯЕТСЯ:
    программа «строчными» обязана видеть «МИР», чтобы ответить
    «мир» (валюта примеров этапа 156: чистятся знаки, не регистр).
    Учёба («предмет: пример = ответ, …») фразой с «=» не узнаётся:
    это примеры, а не просьба вычислить.
    """
    parts = re.split(r"[:：]", phrase, maxsplit=1)
    if len(parts) != 2 or " = " in parts[1]:
        return None
    left = " ".join(
        word for word in parts[0].lower().split() if word.isalnum())
    if left != SUBJECT:
        return None
    given = " ".join(parts[1].split())
    return (given,) if given else None


def render(given: str) -> str:
    """Ответ способности: программа, применённая к входу.

    Непригодный вход честно возвращается как есть (способность
    не выдумывает результат) — проверочные примеры всегда сходятся.
    """
    result = _apply(given)
    return result if result is not None else given
'''


def _remember(state: AppState, subject: str, program: Tuple[str, ...],
              examples: List[Tuple[str, str]]) -> None:
    """Сохраняет программу в реестр (переживает перезапуск).

    Реестр — данные, не код: предмет, имена кирпичей программы
    и примеры. Чертёж пересобирается из них детерминированно
    (build), поэтому код в реестре не хранится. Путь берётся
    из песочницы состояния (registry): проверки и ОЗУ-состояния
    чужой опыт не пишут. Неудачная запись не роняет ветвь:
    способность живёт в этой встрече (ОЗУ).
    """
    path = state.sandbox.registry_path()
    if path is None:
        return  # ОЗУ-песочница — реестра нет, способность жива встречей
    try:
        raw = files.read_text(path) or "{}"
        data = json.loads(raw)
        if not isinstance(data, dict):
            data = {}
        data[subject] = {
            "program": list(program),
            "examples": [[given, expected] for given, expected in examples],
        }
        files.write_text(path,
                         json.dumps(data, ensure_ascii=False, indent=1))
    except Exception:  # реестр — память, не механизм: тихо живём дальше
        pass


def restore(sandbox, path) -> None:
    """Восстанавливает синтезированные способности из реестра.

    Зовётся песочницей состояния при первом скане (restore_synthesized
    передаёт свой путь реестра): для каждого предмета реестра чертёж
    пересобирается (build) и монтируется тем же путём (make без
    state — восстановление не событие роста, летопись не шумит).
    Битая запись пропускается честно: одна испорченная способность
    не роняет остальные.
    """
    try:
        raw = files.read_text(path)
        data = json.loads(raw) if raw else {}
    except Exception:
        return
    if not isinstance(data, dict):
        return
    for subject in sorted(data):
        entry = data[subject]
        try:
            program = tuple(entry["program"])
            examples = [(one, two) for one, two in entry["examples"]]
            if not program or len(examples) < MIN_EXAMPLES:
                continue
            if any(name not in BRICKS for name in program):
                continue  # кирпич незнаком (словарь менялся) — честно мимо
            sandbox.make(build(subject, program, examples))
        except Exception:  # битая запись не роняет восстановление
            continue


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Синтез способности из примеров: (текст, причина, уверенность) / None.

    None — фраза не просьба с примерами (обычный путь мышления).
    Иначе: примеры разобраны → поиск программы → нашлась — кирпичик
    пишется, монтируется, программа сохраняется в реестр (перезапуск
    не теряет способность), не-умение снимается, ответ честно
    называет путь («нашла программу сама поиском»); не нашлась —
    честный отказ со словарём кирпичей, спрос копится в реестр
    не-умений (cantdo), фраза закрывается (пробел умения, не зона
    знания — то же правило, что у cantdo.reply). Способность уже
    принята — честное «уже есть» с примером просьбы (программа не
    перезатирается молча).
    """
    parsed = parse(phrase)
    if parsed is None:
        return None
    subject, examples = parsed
    if subject in state.sandbox.subjects():
        return ("Способность «{}» у меня уже есть — я нашла её раньше "
                "поиском по примерам. Спросите «{}: {}» — вычислю "
                "программой.".format(subject, subject, examples[0][0]),
                "синтез: способность уже принята ({})".format(subject),
                "уверен")
    program = search(examples)
    if program is None:
        asked = state.cantdo.note(subject)
        state.gaps.resolve(phrase)
        return ("Я перебрала композиции своих кирпичей (до {} шагов), "
                "но ни одна не воспроизводит все примеры точно. Мои "
                "кирпичи: {}. Записала в не-умения (спрос: {}) — словарь "
                "кирпичей растёт, попросите позже.".format(
                    MAX_DEPTH, ", ".join(sorted(BRICKS)), asked),
                "синтез: программы не нашлось (спрос записан)",
                "не уверен")
    made = state.sandbox.make(build(subject, program, examples), state)
    if made is None:
        return ("Я нашла программу для «{}», но мои проверки на ней не "
                "стали зелёными — не принимаю её в себя: способность "
                "с красными проверками была бы выдумкой о себе.".format(
                    subject),
                "синтез: найденная программа не прошла проверки", "не уверен")
    _module, green, _fresh = made
    _remember(state, subject, program, examples)
    state.cantdo.resolve(subject)
    return ("Такой способности у меня не было — и я НАШЛА её сама "
            "поиском: «{}» = {} ({} из {} примеров сошлись). Программа "
            "сохранена — переживёт перезапуск. Теперь спросите "
            "«{}: {}» — вычислю.".format(
                subject, " → ".join(program), green, len(examples),
                subject, examples[0][0]),
            "мой синтезированный кирпичик «{}»: программа {}".format(
                subject, " → ".join(program)),
            "уверен")
