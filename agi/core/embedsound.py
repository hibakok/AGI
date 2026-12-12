# -*- coding: utf-8 -*-
"""Проекция громкостей в пространство смысла: звук — контекст модели (этап 224).

Ревизия 28 «Критического разбора» (12.12.2026, семидесятая сессия,
по коду и живым пробам ДО кода): продолжение столпа «Единое
семантическое пространство» в модальности СЛУХА. До этапа у
программы ДВА несвязанных обучаемых пространства и для звука —
то же, что для зрения до этапа 223: смысл слова — вектор из DIM
чисел (embed.py, учится контекстом речи), слух — только слова
имён файлов (embedsense). Связаны они ТОЛЬКО строкой имени:
«гром» из разговора и «гром» из «гром.wav» — одинаковые буквы,
но ни одна геометрия не переходит в другую. Проекция этапа 223
дала зрению прямую дорогу в смысл; слух остался без неё.

Проекция — обучаемая матрица W (признаки звука -> скрытый слой
смысла), переводящая громкости в ТО ЖЕ предсказание, каким живёт
речь (протокол embedspace этапа 223: центрирование признаков,
баланс негативов, дифференциальный КОСИНУС — все три находки
пробы 204/223 перенесены целиком, они принадлежат протоколу,
а не модальности). Прослушивание звука класса «гром» — пара
обучения «звук-контекст -> слово»: спроецированный вектор
p = W·F предсказывает выходной вектор слова «гром».

Правила честности (те же, что у проекции зрения, этап 223):

- обучение тихое: мера речи не тронута; векторы СМЫСЛА не
  двигаются — шаг пишет ТОЛЬКО матрицу (изоляция);
- слово-класс обязано жить в словаре смысла (есть выходной
  вектор, который можно предсказать);
- меньше SPACE_MEET прослушиваний — честное молчание;
- счёт ниже SPACE_MIN — ухо молчит: слабое предсказание не
  выдаётся за узнавание;
- внутренние токены само-моделей не служат ни целями,
  ни кандидатами (публичная поверхность смысла);
- свой детерминированный генератор отрицательных примеров;
- хранится в файле embed.json (поле "sspace"), переживает
  перезапуск; старый файл без поля читается свежей проекцией
  (эволюция формата, не слом).

Дороги обучения — те же три, что у моста (одна точка входа
embedecho.listen_sound): чтение файла опыта, вопрос
о названном звуке, консолидация аудиотеки при старте.

Кирпичики (по методике: вход, выход, функция):

- watch(model, word, feats) — прослушивание: пара «признаки ->
  слово» тихой учёбой (шаг пишет только матрицу);
- view(model, feats, limit) -> [(слово, счёт)] — слова,
  предсказываемые из громкостей, с честным порогом;
- guess_word(model, feats) -> слово / None — сильнейшее
  предсказание (делегат view);
- listens() -> int — сколько прослушиваний пережила проекция;
- pack() / restore(data) — хранение (матрица, типичная картина,
  число прослушиваний, виденные классы).
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from ..perception import soundfeatures
from . import embedtrain, embedwords


# Длина вектора признаков — та же формула, что у моста
# (сетка «время × громкость» + ритм): запись аудиотеки одна,
# оба обучаемых пространства смотрят на неё.
FEATURE_LEN = soundfeatures.SIZE

# Размерность пространства смысла — та же, что у всей основы.
DIM = embedtrain.DIM  # этап 239: старт, живой размер — у модели

# Скорость обучения и затухание — числа проекции зрения, Скорость
# выше (0.15 против 0.06 у зрения): признаки слуха разрежены (у
# 66-мерных плотных признаков зрения сигналов на признак больше —
# та же LR на 27-мерном разреженном векторе сходится втрое медленнее,
# находка живой пробы этапа: 4/4 только к 56-му прослушиванию;
# с 0.15 — к 24-му, как у зрения при его первом корпусе).
LR_START = 0.15
LR_DECAY = 0.0005

# Отрицательных примеров на одно прослушивание — число двигателя.
NEGATIVES = embedtrain.NEGATIVES

# Сколько прослушиваний набирает проекция, прежде чем отвечать.
SPACE_MEET = 2

# Порог КОСИНУСНОГО узнавания (находка пробы 223: косинус
# масштаба не имеет, абсолютный счёт нечестен к размеру корпуса).
SPACE_MIN = 0.2

# Сколько слов смысла показывает одно прослушивание.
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


def guess_word(model, feats: List[float]) -> Optional[str]:
    """Слово, чьё предсказание из этих громкостей сильнейшее / None."""
    return model.sspace.guess_word(model, feats)


def view(model, feats: List[float],
         limit: int = VIEW_LIMIT) -> List[Tuple[str, float]]:
    """Слова, предсказываемые из этих громкостей, с их счётом."""
    return model.sspace.view(model, feats, limit)


class SoundProjection:
    """Обучаемая проекция «громкости -> скрытый слой смысла» (матрица W).

    Живёт в объекте нейро-основы (embed.sspace), хранится в её
    файле (embedstore, поле "sspace"); ОЗУ без пути — так работают
    проверки. Свой детерминированный генератор (изоляция).
    """

    def __init__(self) -> None:
        """Проекция свежа: засеянная матрица, ноль прослушиваний."""
        self._rng = 8642097531 % 2147483647
        self._matrix: List[List[float]] = self._seed_matrix()
        # Типичная картина аудиотеки — бегущее среднее признаков
        # (находка пробы 204, центрирование).
        self._mean: List[float] = [0.0] * FEATURE_LEN
        self._pairs = 0
        # Классы, которые ухо СЛЫШАЛО целями (находка пробы 223:
        # без списка ранжируется весь словарь и шум побеждает).
        self._classes: Dict[str, int] = {}

    # ---- обучение ----

    def watch(self, model, word: str, feats: List[float]) -> None:
        """Прослушивание звука класса: проекция предсказывает слово.

        Пара обучения — «звук-контекст -> слово», протокол пары
        речи с тремя находками проб 204/223 (центрирование входа,
        баланс негативов, шаг пишет только матрицу). Слово без
        вектора смысла (не живёт в словаре) — пара пропускается
        честно: мост научится, проекции нечем встретить такое
        слово. Векторы смысла НЕ двигаются.
        """
        feats_hat = _unit(self._centered(feats))
        if feats_hat is None or word not in model._vocab:
            return
        index = model._vocab[word]
        target = model._vec_out[index]
        if not any(one for one in target):
            return  # нулевой вектор смысла — не цель
        rate = LR_START / (1.0 + LR_DECAY * self._pairs)
        self._pairs += 1
        self._classes[word] = self._classes.get(word, 0) + 1
        hidden = self._project(feats_hat)
        self._pull(hidden, target, 1.0, rate, feats_hat)
        # Отрицательные примеры: случайные публичные слова словаря,
        # СВОИМ генератором, с балансом шага (rate / NEGATIVES).
        for _other in range(NEGATIVES):
            other = self._random_index(model)
            if other is None or other == index:
                continue
            row = model._vec_out[other]
            if not any(one for one in row):
                continue
            self._pull(hidden, row, 0.0, rate / NEGATIVES, feats_hat)
        # Типичная картина обновляется ПОСЛЕ шага (как у зрения).
        padded = _padded(feats)
        for k in range(FEATURE_LEN):
            self._mean[k] += (padded[k] - self._mean[k]) / self._pairs

    def _centered(self, feats: List[float]) -> List[float]:
        """Признаки за вычетом типичной картины аудиотеки."""
        return [one - self._mean[k]
                for k, one in enumerate(_padded(feats))]

    def _pull(self, hidden: List[float], target: List[float],
              truth: float, rate: float, feats_hat: List[float]) -> None:
        """Один шаг ошибки: спроецированный вектор предсказывает цель.

        Тот же шаг, что у проекции зрения: ошибка — сигмоида счёта
        минус истина; движению p на дельту соответствует шаг матрицы
        (внешнее произведение цели ⊗ F_hat). Векторы смысла
        не трогаются — вся ошибка достаётся матрице.
        """
        score = _dot(hidden, target)
        error = _sigmoid(score) - truth
        if error == 0.0:
            return
        delta = -rate * error
        for j in range(DIM):
            row = self._matrix[j]
            share = delta * target[j]
            for k in range(FEATURE_LEN):
                row[k] += share * feats_hat[k]

    # ---- вопросы проекции ----

    def view(self, model, feats: List[float],
             limit: int = VIEW_LIMIT) -> List[Tuple[str, float]]:
        """Слова, предсказываемые из этих громкостей: [(слово, счёт)].

        Дифференциальный КОСИНУС (находки проб 204 и 223): счёт
        слова — косинус p с его выходным вектором МИНУС средний
        выходной вектор словаря; абсолютный счёт зависит от нормы,
        косинус масштаба не имеет. Честные пределы: меньше
        SPACE_MEET — тишина; внутренние токены не служат;
        косинус ниже SPACE_MIN — ухо молчит; кандидаты — только
        классы, слышанные целями (self._classes).
        """
        if self._pairs < SPACE_MEET:
            return []
        feats_hat = _unit(self._centered(feats))
        if feats_hat is None:
            return []
        hidden = self._project(feats_hat)
        mean = self._mean_out(model)
        hidden_norm = math.sqrt(sum(one * one for one in hidden))
        ranked: List[Tuple[float, str]] = []
        for word in self._classes:
            index = model._vocab.get(word)
            if index is None or embedwords.is_internal(word):
                continue
            diff = [one - mean[j]
                    for j, one in enumerate(model._vec_out[index])]
            diff_norm = math.sqrt(sum(one * one for one in diff))
            if hidden_norm == 0.0 or diff_norm == 0.0:
                continue
            score = sum(a * b for a, b in zip(hidden, diff))
            score = score / (hidden_norm * diff_norm)
            if score >= SPACE_MIN:
                ranked.append((score, word))
        ranked.sort(key=lambda item: (-item[0], item[1]))
        return [(word, score) for score, word in ranked[:limit]]

    def _mean_out(self, model) -> List[float]:
        """Средний выходной вектор публичных слов словаря смысла."""
        rows = [row for index, row in enumerate(model._vec_out)
                if not embedwords.is_internal(model._words[index])]
        if not rows:
            return [0.0] * DIM
        return [sum(row[j] for row in rows) / len(rows)
                for j in range(DIM)]

    def guess_word(self, model, feats: List[float]) -> Optional[str]:
        """Слово, чьё предсказание из этих громкостей сильнейшее / None."""
        ranked = self.view(model, feats, 1)
        return ranked[0][0] if ranked else None

    def listens(self) -> int:
        """Сколько прослушиваний пережила проекция (для честности)."""
        return self._pairs

    # ---- хранение ----


    def widen_to(self, dim: int) -> None:
        """Этап 239: пересевает матрицу к новой ёмкости модели.

        При смене dim модели проекция растёт/режется вместе с ней
        (embedsize.grow_matrix: старые строки точно, новые — малый
        шум). Равная размерность — ничего не делает (побитово).
        """
        if dim <= 0 or dim == len(self._matrix):
            return
        from . import embedsize
        self._matrix = embedsize.grow_matrix(self._matrix, dim)

    def pack(self) -> Dict:
        """Данные проекции для файла: матрица, типичная картина
        (квантование 4 знака), число прослушиваний и слышанные
        классы (ухо отвечает только ими)."""
        return {"matrix": [[round(value, 4) for value in row]
                           for row in self._matrix],
                "mean": [round(value, 4) for value in self._mean],
                "pairs": self._pairs,
                "classes": dict(self._classes)}

    def restore(self, data) -> None:
        """Читает проекцию из файла; чужой мусор — свежая (тихо).

        Старый файл без поля "sspace" читается свежей проекцией:
        эволюция формата, не слом.
        """
        self._rng = 8642097531 % 2147483647
        self._matrix = self._seed_matrix()
        self._mean = [0.0] * FEATURE_LEN
        self._pairs = 0
        self._classes = {}
        if not isinstance(data, dict):
            return
        matrix = data.get("matrix")
        if not isinstance(matrix, list) or len(matrix) != DIM:
            return
        rows: List[List[float]] = []
        for row in matrix:
            if not isinstance(row, list) or len(row) != FEATURE_LEN:
                return
            if not all(isinstance(one, (int, float))
                       and not isinstance(one, bool) for one in row):
                return
            rows.append([float(one) for one in row])
        self._matrix = rows
        mean = data.get("mean")
        if isinstance(mean, list) and len(mean) == FEATURE_LEN \
                and all(isinstance(one, (int, float))
                        and not isinstance(one, bool) for one in mean):
            self._mean = [float(one) for one in mean]
        pairs = data.get("pairs")
        if isinstance(pairs, int) and not isinstance(pairs, bool) \
                and pairs >= 0:
            self._pairs = pairs
        classes = data.get("classes")
        if isinstance(classes, dict):
            for word, count in classes.items():
                if (isinstance(word, str) and isinstance(count, int)
                        and not isinstance(count, bool) and count >= 0
                        and not embedwords.is_internal(word)):
                    self._classes[word] = count

    # ---- генератор ----

    def _project(self, feats_hat: List[float]) -> List[float]:
        """Скрытый слой звука: p = W·F (матрица на признаки)."""
        return [sum(self._matrix[j][k] * feats_hat[k]
                    for k in range(FEATURE_LEN))
                for j in range(DIM)]

    def _random_index(self, model) -> Optional[int]:
        """Номер случайного публичного слова словаря смысла (свой
        генератор)."""
        words = [index for index, word in enumerate(model._words)
                 if not embedwords.is_internal(word)]
        if not words:
            return None
        return words[self._next_random() % len(words)]

    def _seed_matrix(self) -> List[List[float]]:
        """Малая стартовая матрица (равномерно в [-SCALE, SCALE])."""
        scale = 0.5 / FEATURE_LEN
        return [[(self._next_random() / 1073741824.0 - 1.0) * scale
                 for _k in range(FEATURE_LEN)]
                for _j in range(DIM)]

    def _next_random(self) -> int:
        """Следующее число конгруэнтного генератора проекции."""
        self._rng = (self._rng * 1103515245 + 12345) % 2147483648
        return self._rng
