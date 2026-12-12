# -*- coding: utf-8 -*-
"""Слуховой мост: громкости звука — векторы слов (этап 224).

Ревизия 28 «Критического разбора» (12.12.2026, семидесятая сессия,
по коду и живым пробам ДО кода): тот же разрыв, что у зрения до
этапа 201, — в модальности ЗВУКА. Нейро-основа опыта слышала
от звука только СЛОВА ИМЕНИ файла («гром1.wav» -> «гром») —
а ГРОМКОСТИ потока (структура «время × громкость», паузы, смена
отрезков — вектор из 27 чисел, считаемый ветвью слуха при чтении)
в обучаемое пространство не попадали ВООБЩЕ. Две записи «шёпот
с паузами» и «рокот без пауз» не сближались ни на йоту, какими
бы ни были их имена рядом. Слух оставался СЛЕПЫМ КОНТУРОМ рядом
с обучаемым субстратом — как зрение до этапа 201.

Этот модуль — МОСТ (зеркало embedvision.py на признаках звука):
у слова, названного классом звука («гром» из «гром1 это гром»
или из имени файла «гром1.wav»), появляется ВТОРОЙ обучаемый
вектор — В ПРОСТРАНСТВЕ ПРИЗНАКОВ СЛУХА (длина
soundfeatures.SIZE). Учитель — та же ошибка предсказания, что
у всей нейро-основы (протокол word2vec: положительная пара
«признаки -> класс» притягивает, чужие слова отталкиваются;
у моста словарь мал — полный перебор отталкиваний, находка живой
пробы этапа 201), чистым Python без сторонних библиотек.

Дорога к классу (как у зрения — ЗНАНИЕ, не догадка):

- класс звука — значение знания об его устном имени («гром1 это
  гром» — сказанное определение, stated) либо слова самого имени
  («гром1.wav» -> «гром», embedsense.sound_words); класс есть —
  мост учится на паре «признаки -> слово»;
- класс не назван (голое имя без смысла) — мост молчит: учиться
  неотому (то же правило у зрения);
- ответ моста — КОСИНУС вектора слова с признаками: ближайшие
  по «как звучит» слова, ранжирование по убыванию косинуса,
  при равенстве — алфавит (детерминизм).

Честность моста (те же правила, что у зрения и всей основы):

- обучение тихое: мера речи не тронута — материал, не экзамен;
- слово без набранного числа встреч (ECHO_MEET) — честное
  «ушами на это слово ещё не слушали»: одна запись — случай;
- мост хранится в том же файле embed.json (поле "echo"):
  переживает перезапуск, старый файл без поля читается пустым
  (эволюция формата, не слом);
- изоляция: мост не трогает словарь и векторы СМЫСЛА (как мост
  зрения — глаза и уши отдельные измерения опыта);
- Этап 224 — вторая половина (та же точка входа listen_sound):
  тем же прослушиванием кормится и ПРОЕКЦИЯ громкостей
  в пространство смысла (embedsound.py) — слуху, как и зрению
  с этапа 223, даны ДВА этажа: своя геометрия (мост) и прямая
  дорога в смысл (проекция).

Точки входа корма — те же три, что у зрения (одна дверь
listen_sound): чтение файла опыта (soundfeed), вопрос
о названном звуке (soundmind), консолидация при старте
(replay_sounds из main.py).
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from ..perception import soundfeatures
from . import embedtrain


# Длина вектора моста = полный вектор признаков слуха
# (сетка «время × громкость» + две корзины ритма).
FEATURE_LEN = soundfeatures.SIZE

# Отрицательные примеры на одну положительную пару: у словаря
# речи — случайная жеребьёвка, у моста словарь мал — честнее
# и сильнее ПОЛНЫЙ ПЕРЕБОР (находка живой пробы этапа 201:
# случайные негативы не задевали слово-конкурент).
NEGATIVES = 0  # 0 — сигнал полного перебора (все слова моста)

# Скорость обучения моста и затухание — числа моста зрения
# (LR_START/LR_DECAY): один протокол, своя очередь пар.
LR_START = 0.08
LR_DECAY = 0.0005

# Масштаб счёта: косинус живёт в [-1, 1], сигмоиде нужен размах.
SCORE_SCALE = 3.0

# Сколько прослушиваний набирает слово моста, прежде чем честно
# отвечать (две записи — закономерность; тот же дух, что
# VISION_MEET у зрения: одна запись — случай).
ECHO_MEET = 2

# Потолок слов моста (память конечна; прецедент — VISION_CAP).
ECHO_CAP = 1024

# Сколько ближайших по звуку слов показывает мост (тот же потолок,
# что VIEW_LIMIT у зрения).
VIEW_LIMIT = 5


def _sigmoid(value: float) -> float:
    """Сигмоида: число -> вероятность (0..1), без переполнения."""
    if value > 30.0:
        return 1.0
    if value < -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-value))


def _padded(vector: List[float]) -> List[float]:
    """Вектор признаков полной длины (короткий — достроен нулями)."""
    if len(vector) >= FEATURE_LEN:
        return vector[:FEATURE_LEN]
    return list(vector) + [0.0] * (FEATURE_LEN - len(vector))


def _unit(vector: List[float]) -> Optional[List[float]]:
    """Единичный вектор направления / None (пустые признаки — не опыт)."""
    norm = math.sqrt(sum(one * one for one in vector))
    if norm == 0.0:
        return None
    return [one / norm for one in vector]


def _dot(one: List[float], two: List[float]) -> float:
    """Скалярное произведение (маленькие векторы — честный цикл)."""
    return sum(a * b for a, b in zip(one, two))


def sound_class(state, name: str) -> Optional[str]:
    """Класс звука из памяти: значение знания о его устном имени / None.

    Тот же кирпичик, что visionmind.image_class (единый взгляд
    word_fact на устные формы имени), только для аудиотеки:
    класс называется знанием («гром1 = гроза»), не догадкой.
    """
    from . import visionmind, triples
    for form in visionmind.spoken_forms(name):
        value = triples.word_fact(state.memory, form)
        if value is not None:
            return value
    return None


def listen_sound(state, name: str) -> None:
    """Звук прослушан: мост и проекция учатся на его признаках.

    Дорога к классу — знание, не догадка (как у зрения): класс
    живёт в памяти как значение знания об устном имени звука,
    при пустом знании — слова самого имени файла
    (embedsense.sound_words). Признаки берутся из аудиотеки
    уже посчитанными (запись сделана читателем ДО этого
    кирпичика), вектор передаётся явно. Класс назван — пара
    «признаки -> слово» учит мост (своя геометрия слуха) и
    проекцию (прямая дорога в смысл, embedsound); класс
    не назван — оба молчат: учиться неотому.
    """
    from . import embedsense  # лениво: делегат слов имени.
    feats = soundfeatures.of_record(name, state.soundlib)
    if feats is None:
        return
    klass = sound_class(state, name)
    words = [klass] if klass else embedsense.sound_words(name)
    for word in words:
        state.embed.echo.watch(word, feats)
        state.embed.sspace.watch(state.embed, word, feats)


def embedsense_words(state, name: str) -> List[str]:
    """Слова имени звука для моста (делегат embedsense.sound_words)."""
    from . import embedsense
    return embedsense.sound_words(name)


# Порог уверенности запасного уха (этап 225): косинус признаков
# со словом-классом моста. Тот же порядок, что у запасного глаза
# (crossmodal.ALIKE_MIN этапа 204): ниже — ухо честно молчит,
# узнаванием не считается; у главной дороги (проекции в смысл)
# свой дифференциальный косинус (embedsound.SPACE_MIN).
HEARD_MIN = 0.2


def recognised(state, name: str) -> Tuple[List[str], str]:
    """Слова УШЕЙ о звуке: (слова, пометка показа) / ([], "").

    Этап 225 (ревизия 29 разбора — остаток этапа 224, по коду):
    проекция и мост слуха были построены, а НИ ОДИН потребитель
    их не читал — поиск «покажи похожее» и ответы о звуке видели
    от записи только слова ИМЕНИ файла. Этот кирпичик — ОДНА
    точка распознавания на всех потребителей (как listen_sound —
    одна точка корма): громкости говорят ДВУМЯ этажами, зеркалом
    зрения этапов 223/204:

    1. ПРОЕКЦИЯ (embedsound.guess_word) — прямая дорога громкостей
       в пространство смысла, та же, что у неназванных картинок;
       пометка «услышала в смысле»;
    2. МОСТ (echo.view — косинус признаков слуха, порог HEARD_MIN)
       — запасное ухо, пометка «услышала ушами».

    Тишина (пустые признаки) и неуверенные уши — ([], ""): слух
    не выдумывает (то же правило, что у глаза моста, этап 204).
    Слова чистые (text.normalize без служебных) — потребитель
    показывает их человеку своей строкой.
    """
    from . import embedsound, text
    feats = soundfeatures.of_record(name, state.soundlib)
    if feats is None:
        return [], ""
    guessed = embedsound.guess_word(state.embed, feats)
    if guessed is not None:
        return text.normalize(guessed).split(), "услышала в смысле"
    seen = state.embed.echo.view(feats)
    if seen and seen[0][1] >= HEARD_MIN:
        return text.normalize(seen[0][0]).split(), "услышала ушами"
    return [], ""


def replay_sounds(state) -> int:
    """Консолидация моста и проекции при старте: аудиотека
    перечитывается ушами.

    Тот же принцип, что replay_album у зрения (и консолидация
    журнала речи): перезапуск — ещё одно прослушивание всего,
    что слышала. Каждая запись аудиотеки с классом из знания —
    пара «признаки -> слово» для моста и проекции. Возврат —
    сколько звуков накормило. Тихая учёба: мера не считается,
    словарь смысла не трогается.
    """
    fed = 0
    for name in state.soundlib.names():
        feats = soundfeatures.of_record(name, state.soundlib)
        if feats is None:
            continue
        klass = sound_class(state, name)
        words = [klass] if klass else embedsense_words(state, name)
        for word in words:
            state.embed.echo.watch(word, feats)
            state.embed.sspace.watch(state.embed, word, feats)
        fed += 1
    return fed


class EchoBridge:
    """Мост «как звучит слово»: векторы признаков, обучаемые ошибкой.

    Словарь моста — слово -> (вектор признаков, встречи). Живёт
    в объекте нейро-основы (embed.echo), хранится в её файле
    (embedstore, поле "echo"); ОЗУ без пути — так работают
    проверки. Свой детерминированный генератор: мост не расходует
    последовательность речи (изоляция, прецедент — генераторы
    само-моделей этапа 188).
    """

    def __init__(self) -> None:
        """Мост свеж: ни одного слова, генератор засеян."""
        self._vectors: Dict[str, List[float]] = {}
        self._meets: Dict[str, int] = {}
        self._pairs = 0
        self._rng = 1357924680 % 2147483647

    # ---- обучение ----

    def watch(self, word: str, vector: List[float]) -> None:
        """Учится на паре «признаки -> слово»: класс назван.

        Положительная пара притягивает вектор слова к признакам,
        отрицательные (ПОЛНЫЙ ПЕРЕБОР чужих слов моста) —
        отталкиваются; тот же градиентный шаг, что у моста зрения,
        с СВОИМ затуханием (self._pairs). Слово сверх потолка —
        пара пропускается честно (мост перестал учить новое).
        """
        if not word or (len(self._vectors) >= ECHO_CAP
                        and word not in self._vectors):
            return
        feats = _padded(vector)
        norm = math.sqrt(sum(one * one for one in feats))
        if norm == 0.0:
            return  # пустые признаки — не опыт (тишина не слышна)
        if word not in self._vectors:
            self._vectors[word] = self._seed()
            self._meets[word] = 0
        rate = LR_START / (1.0 + LR_DECAY * self._pairs)
        self._pairs += 1
        self._meets[word] = self._meets.get(word, 0) + 1
        # Положительная пара: притянуть вектор слова к признакам.
        self._step(self._vectors[word], feats, norm, 1.0, rate)
        # Отрицательные — полный перебор слов моста (словарь слуха
        # мал; каждый взгляд отталкивает все чужие слова).
        for other in sorted(self._vectors):
            if other != word:
                self._step(self._vectors[other], feats, norm, 0.0, rate)

    def _step(self, row: List[float], feats: List[float],
              norm: float, truth: float, rate: float) -> None:
        """Один градиентный шаг моста: косинус -> сигмоида -> шаг.

        Тот же шаг, что у моста зрения: ошибка — сигмоида счёта
        минус истина; шаг обновляет вектор и ПЕРЕНОРМИРУЕТ его
        на единичную сферу (направление — вся информация звука,
        длина — константа).
        """
        row_norm = math.sqrt(sum(one * one for one in row))
        if row_norm == 0.0:
            row_norm = 1.0
        cos = sum(one * two for one, two in zip(row, feats)) \
            / (row_norm * norm)
        error = _sigmoid(cos * SCORE_SCALE) - truth
        share = rate * error / norm
        for j in range(FEATURE_LEN):
            row[j] -= share * feats[j]
        new_norm = math.sqrt(sum(one * one for one in row))
        if new_norm > 0.0:
            for j in range(FEATURE_LEN):
                row[j] /= new_norm

    def _seed(self) -> List[float]:
        """Малый стартовый вектор (равномерно в [-SCALE, SCALE])."""
        scale = 0.5 / FEATURE_LEN
        return [(self._next_random() / 1073741824.0 - 1.0) * scale
                for _k in range(FEATURE_LEN)]

    def _next_random(self) -> int:
        """Следующее число конгруэнтного генератора моста."""
        self._rng = (self._rng * 1103515245 + 12345) % 2147483648
        return self._rng

    # ---- вопросы мосту ----

    def view(self, vector: List[float]) -> List[Tuple[str, float]]:
        """Какие слова похожи на ЭТИ признаки: [(слово, косинус)].

        Ранжирование по убыванию косинуса, при равенстве — алфавит
        (детерминизм). Слова с меньшим числом встреч ECHO_MEET
        честно не показываются: одна запись — случай, не слух.
        Пусто — пусто: ушам ещё нечего сказать.
        """
        feats = _padded(vector)
        norm = math.sqrt(sum(one * one for one in feats))
        if not self._vectors or norm == 0.0:
            return []
        ranked: List[Tuple[str, float]] = []
        for word in sorted(self._vectors):
            if self._meets.get(word, 0) < ECHO_MEET:
                continue
            row = self._vectors[word]
            row_norm = math.sqrt(sum(one * one for one in row))
            if row_norm == 0.0:
                continue
            dot = sum(one * two for one, two in zip(feats, row))
            ranked.append((word, dot / (norm * row_norm)))
        ranked.sort(key=lambda item: (-item[1], item[0]))
        return ranked[:VIEW_LIMIT]

    def best(self, vector: List[float]) -> Optional[str]:
        """Слово, чей звук ближе всех к этим признакам / None."""
        ranked = self.view(vector)
        return ranked[0][0] if ranked else None

    def meets(self, word: str) -> int:
        """Сколько записей класса слушало слово моста (для честности)."""
        return self._meets.get(word, 0)

    def knows(self, word: str) -> bool:
        """Слово имеет слуховой вектор (слушало класс)."""
        return word in self._vectors

    def words(self) -> List[str]:
        """Слова моста (для «статуса» и проверок)."""
        return sorted(self._vectors)

    # ---- хранение ----

    def pack(self) -> Dict:
        """Данные моста для файла: {слово: {вектор, встречи}}."""
        packed = {}
        for word in sorted(self._vectors):
            packed[word] = {
                "vector": [round(value, 4)
                           for value in self._vectors[word]],
                "meets": self._meets.get(word, 0)}
        return packed

    def restore(self, data) -> None:
        """Читает мост из файла; чужой мусор — пусто (тихо).

        Старый файл без поля "echo" читается пустым мостом:
        эволюция формата, не слом. Потолок ECHO_CAP честен и
        файлу: сверх — лишние отбрасываются (детерминизм).
        """
        self._vectors = {}
        self._meets = {}
        if not isinstance(data, dict):
            return
        for word, value in sorted(data.items()):
            if not isinstance(word, str) or not isinstance(value, dict):
                continue
            vector = value.get("vector")
            meets = value.get("meets")
            if not isinstance(vector, list) or len(vector) != FEATURE_LEN:
                continue
            if not isinstance(meets, int) or isinstance(meets, bool) \
                    or meets < 0:
                meets = 0
            if len(self._vectors) >= ECHO_CAP:
                break
            self._vectors[word] = [float(one) for one in vector]
            self._meets[word] = meets

    def pairs(self) -> int:
        """Сколько пар прожил мост (для честности и статусов)."""
        return self._pairs
