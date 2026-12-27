# -*- coding: utf-8 -*-
"""Живой корм кузницы: правка в диалоге — материал способности (этап 454).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe454_before.py, сцена А
КРАСНАЯ, живым оборотом repl.turn): кузница — единственный орган,
где ПРОГРАММА пишет программы (требование 8), — питается только
ритуальной батареей «предмет: вход = ответ» в одной фразе. Живой
опыт мимо неё не проходит ВООБЩЕ: пользователь спросил вычислительное
(«сколько … в слове …»), получил честное «не знаю», сказал
ответ («три») — и правка УМЕРЛА: провалы идут в слепые зоны и спрос,
ответы — только в факты (и только если вопрос имел фактовую форму
этапа 237). Повторил с другим словом — снова умерла. Компетенция
не рождается: орган роста не питается опытом, и обучение главного
механизма требует от человека знания формата начинки — прямое
нарушение требований 2 и 3 цели (обучение скармливанием данных,
без специальных способов и знаний начинки).

ЛЕЧЕНИЕ — МОСТ «ЖИВОЙ ДИАЛОГ -> КОРМ КУЗНИЦЫ» (ноль новых механизмов
роста: те же гейты, тот же монтаж, та же ночная смена на неудаче):

1. ЖДУЩИЙ ВОПРОС: фраза погибла без ответа, причина честно признаёт
   незнание верного ответа (admitted_unknown), и фраза имеет форму
   вопроса-вычисления (голова применения synapply.ASK_WORDS +
   материал) — вопрос запоминается ждущим (ОЗУ одного оборота:
   ответ человека приходит СЛЕДУЮЩЕЙ репликой или не приходит вовсе).
2. ПАРА: следующая реплика прошла воротами ответа (answer_of) —
   она становится парой (материал -> ответ) под предметом-головой
   вопроса (голова вопроса + материал => пара «материал -> ответ»;
   число-слово — цифрой, кирпичик forge_consts, один источник).
   Пары копятся по предметам, переживают перезапуск (data/
   forge_feed.json).
3. ПОПЫТКА: у предмета накопился минимум примеров forge.parse —
   та же петля forge.try_subject: поиск на общем языке, ЧЕТЫРЕ
   гейта честности (точность, свежая пара, «тождество — не работа»,
   различитель на автопробах), монтаж ветвью опыта, молчание —
   та же запись forge_memory (ночная смена вернётся глубоким
   поиском сама, БЕЗ человека). Смонтированная способность отвечает
   СЛЕДУЮЩИЙ вопрос естественной речью через дверь применения
   synapply (тема по корням, материал — хвост): пользователь ничего
   не знал о форматах — просто спросил, был честно не понят,
   поправил — и система выросла сама.

ЧЕСТНОСТЬ (гейты моста — та же валюта, что у всех ветвей):

- захват ТОЛЬКО честного незнания: выводы и аналогии не трогаем
  (их правки живут своим контуром «неправда», этап 50);
- НЕ ВЫДУМКА: невыучиваемый материал монтируется гейтами кузницы
  не будет — сцена Б пробы 454 зелёная ДО и ПОСЛЕ кода: молчание
  честно, вопрос так и не отвечает (замер);
- ДЕДУПЛИКАЦИЯ ПО МАТЕРИАЛУ: второй ответ на тот же вход
  ПЕРЕЗАПИСЫВАЕТ пару (последняя правка человека главнее);
- ПОТОЛКИ: предметов не больше MAX_SUBJECTS (слабейший — с
  наименьшим числом пар — уходит, как самые неспрашиваемые зоны),
  пар у предмета не больше MAX_PAIRS (первые пары — основа
  программы, новые материалы после потолка честно не пишутся);
- монтаж и «уже есть» стирают предмет из корма (говорящий предмет
  молчания не несёт — та же валюта, что forge_memory.clear);
- повторные попытки идут быстрому пути памяти поиска (тот же
  материал — отказ из файла; новый материал или выросший язык —
  честный новый поиск);
- текст попытки (монтаж/просьба различительной пары) ДОПИСЫВАЕТСЯ
  к обороту ответа человека: он видит, ЧТО выросло и из чего.

Кирпичики модуля (по методике: вход, выход, функция):

- admitted_unknown(reason) -> bool — причина честно признаёт
  незнание верного ответа (запасной + нейро-догадки);
- split_question(phrase) -> (предмет, материал) / None — голова
  вопроса (без последнего слова) и материал (последнее слово),
  ворота: голова применения, длина, материал не служебное слово;
- answer_of(phrase) -> str / None — реплика как ответ-кандидат:
  ворота ответа, число-слово — цифрой;
- note_failure(phrase, reason, state) -> None — записать ждущий
  вопрос (цикл диалога зовёт ПОСЛЕ мышления);
- pair(phrase, state) -> bool — спарить ответ (цикл зовёт ДО
  мышления; True — пара записана, предмет готов к попытке);
- attempt(state) -> str / None — попытка кузницы по готовым
  предметам (цикл зовёт ПОСЛЕ ответа; текст дописать к обороту,
  None — честное молчание, ночь вернётся);
- ForgeFeed — склад пар data/forge_feed.json (path=None — ОЗУ,
  так работают проверки).

Модуль — мост над кузницей: знает её петлю (forge.try_subject) и
склад; ни про консоль, ни про показ он не знает ничего.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from . import text as textutil

if TYPE_CHECKING:  # только для аннотаций (цикл импортов с state)
    from .state import AppState

# Потолки склада (та же валюта, что MAX_MISSING у не-умений:
# честные числа, названные в докстринге).
MAX_SUBJECTS = 40   # предметов корма (слабейший уходит)
MAX_PAIRS = 8       # пар у одного предмета (первые — основа)

# Слова-суждения и социальные — НЕ материал программы: «да»/«нет»
# отвечают суждением, «неправда»/«верно» — правка мнения (свой
# контур, этап 50), приветствие и благодарность — не ответ на
# вопрос-вычисление (головы «сколько/какие/покажи/напиши» таких
# ответов не имеют вовсе).
NOT_MATERIAL = frozenset((
    "да", "нет", "спасибо", "пожалуйста", "привет", "пока",
    "хорошо", "ладно", "неправда", "верно", "правильно", "это"))

_Pair = Tuple[str, str]  # (материал, ответ) — та же валюта, что forge


def admitted_unknown(reason: str) -> bool:
    """Причина честно признаёт незнание верного ответа?

    Захват корма идёт только с чистым незнанием: запасной ответ
    («ничего не подошло…») и нейро-догадки («нейро-генерация»,
    «нейро-основа» — их текст сам говорит «верного ответа я не
    знаю»). Выводы и аналогии не трогаем: их правки живут своим
    контуром «неправда» (этап 50), а не ответом на вопрос. Одно
    место правила — вызывающие не сравнивают строки сами
    (прецедент answerkind.is_fallback).
    """
    return (reason.startswith("ничего не подошло")
            or reason.startswith("нейро-генерация")
            or reason.startswith("нейро-основа"))


def split_question(phrase: str) -> Optional[Tuple[str, str]]:
    """Вопрос-вычисление -> (предмет, материал) / None.

    Голова применения — список synapply.ASK_WORDS (один источник
    на дверь применения и корм: ноль новых ключевых слов), материал
    — последнее слово фразы, предмет — всё до него (потолок предмета
    тот же, что у forge.parse: 6 слов). Ворота честности: фраза не
    короче трёх слов (голова + материал), материал — не служебное
    слово (вопросное или контейнер: «сколько букв в слове» без
    аргумента парой не станет), в вопросе ровно одна голова
    применения («сколько… покажи» — два вопроса, не один).
    """
    from .synapply import ASK_WORDS, CONTAINERS

    norm = textutil.normalize(phrase)
    if not norm:
        return None
    words = norm.split()
    if len(words) < 3 or words[0] not in ASK_WORDS:
        return None
    if sum(1 for word in words if word in ASK_WORDS) > 1:
        return None
    material = words[-1]
    if material in ASK_WORDS or material in CONTAINERS:
        return None
    head_words = words[:-1]
    if not 1 <= len(head_words) <= 6:
        return None
    return " ".join(head_words), material


def answer_of(phrase: str) -> Optional[str]:
    """Реплика человека — ответ-кандидат? Материал программы / None.

    Ворота ответа: не длиннее двух слов (материал программ кузницы —
    строка, число, короткий список), не вопрос («?» — спрос, не
    ответ), не определение («=», «—» — их пишет факт-контур), не
    слово-суждение (NOT_MATERIAL), не своя голова применения
    («сколько…» — новый вопрос, не ответ на прежний). Число-слово
    переводится цифрой (кузница отвечает цифрой — «три» -> «3»;
    кирпичик forge_consts._word_number, один источник на всю
    кузницу). Неизвестное слово остаётся собой: гейты кузницы
    честно решат, выразимо ли оно программой.
    """
    from .forge_consts import _word_number
    from .synapply import ASK_WORDS

    norm = textutil.normalize(phrase)
    if not norm:
        return None
    words = norm.split()
    if len(words) > 2:
        return None
    if "?" in phrase or "=" in phrase or "—" in phrase:
        return None
    for word in words:
        if word in NOT_MATERIAL or word in ASK_WORDS:
            return None
    converted = []
    for word in words:
        number = _word_number(word)
        converted.append(str(number) if number is not None else word)
    return " ".join(converted)


class ForgeFeed:
    """Склад живого корма: предмет -> [[материал, ответ], …].

    path=None — корм только в ОЗУ (так работают проверки); иначе —
    долгосрочный: грузится при старте, сохраняется при каждой записи
    (та же валюта, что слепые зоны и не-умения). Битый файл читается
    пустым складом: потеря корма не роняет программу — худшее, что
    случится, пары накопятся заново. Ждущий вопрос живёт в ОЗУ
    одного оборота: ответ человека приходит следующей репликой или
    не приходит вовсе — вопросов-зомби файл не копит.
    """

    def __init__(self, path: Optional[Path] = None):
        self._path = path
        self._pairs: Dict[str, List[List[str]]] = {}
        self._waiting: Optional[Tuple[str, str]] = None  # (предмет, материал)
        if self._path is not None:
            self._pairs = self._load()

    # ---- склад ----

    def _load(self) -> Dict[str, List[List[str]]]:
        """Читает data/forge_feed.json; битый файл — пустой склад."""
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict):
            return {}
        clean: Dict[str, List[List[str]]] = {}
        for subject, pairs in data.items():
            if not isinstance(subject, str) or not isinstance(pairs, list):
                continue
            kept = [list(pair) for pair in pairs
                    if isinstance(pair, list) and len(pair) == 2
                    and isinstance(pair[0], str) and isinstance(pair[1], str)]
            if kept:
                clean[subject] = kept
        return clean

    def _save(self) -> None:
        """Пишет склад (долгосрочный режим); ОЗУ — ничего не делает."""
        if self._path is None:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(
                json.dumps(self._pairs, ensure_ascii=False, indent=1),
                encoding="utf-8")
        except OSError:
            pass  # потеря корма не роняет программу — накопится заново

    def _trim(self) -> None:
        """Потолок предметов: слабейший (меньше пар) уходит."""
        while len(self._pairs) > MAX_SUBJECTS:
            weakest = min(self._pairs, key=lambda s: len(self._pairs[s]))
            del self._pairs[weakest]

    def note_pair(self, subject: str, material: str, answer: str) -> None:
        """Записывает/перезаписывает пару (последняя правка главнее)."""
        pairs = self._pairs.setdefault(subject, [])
        for pair in pairs:
            if pair[0] == material:
                pair[1] = answer  # второй ответ на тот же вход — правка
                self._save()
                return
        if len(pairs) >= MAX_PAIRS:
            return  # потолок назван: новые материалы не пишутся
        pairs.append([material, answer])
        self._trim()
        self._save()

    def pairs_of(self, subject: str) -> List[_Pair]:
        """Пары предмета (копия; порядок записи — хронология)."""
        return [(m, a) for m, a in self._pairs.get(subject, [])]

    def ready_subjects(self, minimum: int) -> List[str]:
        """Предметы с минимумом пар (материал для попытки кузницы)."""
        return [subject for subject, pairs in self._pairs.items()
                if len(pairs) >= minimum]

    def clear(self, subject: str) -> None:
        """Говорящий предмет молчания не несёт (монтаж / «уже есть»)."""
        if subject in self._pairs:
            del self._pairs[subject]
            self._save()

    # ---- ждущий вопрос ----

    def wait_for(self, subject: str, material: str) -> None:
        """Запоминает ждущий вопрос (ОЗУ одного оборота)."""
        self._waiting = (subject, material)

    def take_waiting(self) -> Optional[Tuple[str, str]]:
        """Забирает ждущий вопрос (один вопрос — один шанс спариться)."""
        waiting = self._waiting
        self._waiting = None
        return waiting


# ---- мост (зовёт цикл диалога) ----

def note_failure(phrase: str, reason: str, state: "AppState") -> None:
    """Фраза погибла без ответа — запомнить её ждущим вопросом.

    Зовётся циклом диалога ПОСЛЕ мышления с причиной ВЕТВИ: захват
    только честного незнания (admitted_unknown) и только формы
    вопроса-вычисления (split_question). Не наш случай — тихо:
    прежние дороги (зоны, спрос не-умений) работают как были.
    """
    if not admitted_unknown(reason):
        return
    split = split_question(phrase)
    if split is None:
        return
    subject, material = split
    state.forgefeed.wait_for(subject, material)


def pair(phrase: str, state: "AppState") -> bool:
    """Реплика ДО мышления: ответ на ждущий вопрос? Пара записана?

    Ворота ответа (answer_of): короткая реплика без вопросных и
    определительных знаков, не слово-суждение. НЕ ответ (длинная
    фраза, свой вопрос, определение) — ждущий вопрос честно умирает:
    одна реплика — один шанс спариться. Возвращает True, когда пара
    записана и предмет достиг минимума примеров forge.parse.
    """
    waiting = state.forgefeed.take_waiting()
    if waiting is None:
        return False
    subject, material = waiting
    answer = answer_of(phrase)
    if answer is None:
        return False  # не ответ — шанс потрачен, вопрос не ждёт дважды
    state.forgefeed.note_pair(subject, material, answer)
    from .forge import MIN_EXAMPLES

    return len(state.forgefeed.pairs_of(subject)) >= MIN_EXAMPLES


def attempt(state: "AppState") -> Optional[str]:
    """Попытка кузницы по готовым предметам корма.

    Зовётся циклом диалога ПОСЛЕ ответа (показ не ждёт поиска).
    Каждый предмет с минимумом примеров идёт в ТУ ЖЕ петлю
    forge.try_subject (гейты, монтаж, реестр, летопись); текст
    петли (монтаж, «уже есть» или честная просьба различительной
    пары) дописывается к обороту. None — кузница молчит (поиск не
    нашёл): молчание уже записано его же петлёй (forge_memory),
    ночная смена вернётся сама. КОРМ ЧИСТИТСЯ ТОЛЬКО КОГДА ПРЕДМЕТ
    СТАЛ ГОВОРЯЩИМ (смонтирован в песочнице): просьба различительной
    пары — это ПРОДОЛЖЕНИЕ корма, а не его конец (следующий ответ
    человека добавит различившую пару, спор правд разрешится сам);
    пары честно живут до монтажа (потолком MAX_PAIRS назван).
    """
    from . import forge

    lines: List[str] = []
    for subject in state.forgefeed.ready_subjects(forge.MIN_EXAMPLES):
        examples = state.forgefeed.pairs_of(subject)
        result = forge.try_subject(subject, examples, state)
        if result is not None:
            if subject in state.sandbox.subjects():
                state.forgefeed.clear(subject)  # говорящий — корм чист
            lines.append(result[0])
    return "\n".join(lines) if lines else None
