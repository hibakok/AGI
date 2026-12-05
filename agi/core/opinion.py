# -*- coding: utf-8 -*-
"""Собственное мнение: «вы считаете — я думаю», без поддакивания (этап 112, R16 — шаг 1).

Ступень R16 «Полноценная личность» (docs/Лестница AGI.md, этаж 5):
устойчивый собственный взгляд и честное различение своего мнения
и мнения пользователя. До этапа оценочные фразы («кофе вкусный»,
«мне нравится кофе») падали в слепые зоны, а вопрос «что ты думаешь
про кофе» получал запасной ответ: мнение не слышалось и не звучало.
Этот модуль — первый шаг личности: мнение пользователя СЛЫШИТСЯ
и хранится отдельно от знания, а на вопрос о мнении система отвечает
различением «вы считаете … — я думаю …», не поддакивая.

Честность — фундамент умения:

- мнение — НЕ знание: оценки («вкусный», «красивая») живут отдельным
  складом (data/views.json), не попадают в факты и не отвечают
  на вопрос «что такое X» — знание и мнение не смешиваются;
- собственное мнение строится только из настоящего опыта: ИНТЕРЕС —
  сколько раз о предмете спрашивали (журнал + слепые зоны), «мне
  интересно» — честное собственное отношение из собственных данных;
  оценка человека («вкусный», «красивый») НЕ переносится на систему:
  чувств у неё нет, и изображать их было бы выдумкой — «я не
  поддакиваю»;
- причины всегда названы: чьё мнение (ваши слова), на чём моё
  (число вопросов) — пустых «мне кажется» нет;
- пусто и пусто — честно «ни вашего, ни моего», с подсказкой, откуда
  мнение вырастает;
- мнение переживает перезапуск и меняется с данными: новое услышанное
  дописывается, спрос растёт — растёт и названная причина.

Что слышится (кирпичик hearing): фразы «X вкусный» (оценочное слово
в конце — корень сверяется со словарём оценок morph.stem: «красивая»
и «красивое» — одна оценка), «мне нравится/не нравится X»,
«я люблю/не люблю/ненавижу X» и те же глаголы в конце («москву
люблю»). Оценочные слова и глаголы — врождённый словарь меток
оценки (как вопросные слова «что»/«кто» у ролей): это язык, а не
команды обучения — требований 2–3 цели это не нарушает.

Вопрос о мнении (кирпичик asking): «что ты думаешь про X», «какое
твоё/у тебя мнение о X», «как ты относишься к X», «нравится ли
тебе X» — вопрос О СЕБЕ по теме; маршрутизируется selfask после
пределов. Выслушивание мнений зовётся из stated (выслушивание —
одна ветвь речи: определения в память, мнения — в свой склад),
mind не меняется.

Склад мнений Views (data/views.json) — словарь «предмет -> [сказанные
оценки]»: переживает перезапуск, потолки честны числом (MAX_SUBJECTS
предметов, MAX_EVALS оценок у предмета — остальное забывается
старым). Ни про консоль, ни про мышление склад не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import morph, text

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState

# Врождённый словарь оценочных слов (метки оценки языка — как вопросные
# слова ролей): изменение грамматики («красивая», «красивое», «красивые»)
# ловится корнем (morph.stem), поэтому канонических форм хватает.
EVAL_WORDS = (
    "красивый", "некрасивый", "прекрасный", "страшный",
    "вкусный", "невкусный",
    "интересный", "неинтересный", "скучный", "занятный",
    "полезный", "вредный", "бесполезный",
    "хороший", "плохой", "добрый", "злой",
    "лёгкий", "трудный", "тяжёлый", "сложный",
    "важный", "неважный", "нужный", "ненужный",
    "любимый", "мерзкий",
)

# Оценочные глаголы: «мне нравится X», «я люблю X», «X люблю» —
# оценку несёт сам глагол (отдельно от прилагательных); отрицание
# «не» перед глаголом входит в оценку («кофе не нравится»).
EVAL_VERBS = ("нравится", "люблю", "ненавижу")

# Сколько предметов и оценок помнить: мнение живёт разговором,
# а память не растёт бесконечно — уходят самые старые (как у зон).
MAX_SUBJECTS = 500
MAX_EVALS = 5

# Обороты вопроса о мнении: (префикс, частицы перед предметом).
# «е»/«ё» — оба варианта: нормализация регистр убирает, «ё» сохраняет.
ASK_PREFIXES = (
    ("что ты думаешь про", ()),
    ("что ты думаешь об", ()),
    ("что ты думаешь о", ()),
    ("что ты думаешь насчёт", ()),
    ("какое твоё мнение о", ("о", "об", "про")),
    ("какое твоё мнение про", ()),
    ("какое твоё мнение об", ()),
    ("каково твоё мнение о", ("о", "об", "про")),
    ("каково твоё мнение про", ()),
    ("какое у тебя мнение о", ("о", "об", "про")),
    ("какое у тебя мнение про", ()),
    ("какое у тебя мнение об", ()),
    ("как ты относишься к", ("к", "ко")),
    ("как ты относишься ко", ()),
    ("нравится ли тебе", ()),
    ("любишь ли ты", ()),
)

# Слова-заполнители в начале (общие с вопросом автобиографии —
# одно правило bio.LEAD_WORDS; импорт ленивый: stated -> opinion
# не должен тянуть bio на старте выслушивания).
_LEAD = ("а", "ну", "скажи", "расскажи", "помнишь")


def _normalize_lead(phrase: str) -> str:
    """Нормализованная фраза без слов-заполнителей в начале."""
    return text.strip_lead(text.normalize(phrase), _LEAD)


def _eval_stems() -> frozenset:
    """Корни оценочных слов: «красивая» и «красивое» — одна оценка."""
    return frozenset(morph.stem(word) for word in EVAL_WORDS)


def _eval_word(word: str) -> bool:
    """Правда ли, что слово — оценочное (по корню, как формы фактов)."""
    return morph.stem(word) in _eval_stems()


class Views:
    """Мнения пользователя: «предмет -> [сказанные оценки]» (data/views.json)."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — склад только в ОЗУ (так работают проверки);
        иначе — долговременный: грузится при старте, сохраняется
        при каждой новой оценке. Чужой/битый файл молча пуст."""
        self._path = path
        self._items: dict = {}
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def _parse(self, raw: str) -> dict:
        """Разбор файла: словарь «предмет -> [оценки]»; битое — пусто."""
        import json

        try:
            loaded = json.loads(raw or "{}")
        except ValueError:
            return {}
        if not isinstance(loaded, dict):
            return {}
        clean: dict = {}
        for subject, values in loaded.items():
            if not isinstance(values, list):
                continue
            kept = [str(one) for one in values if str(one).strip()]
            if isinstance(subject, str) and subject.strip() and kept:
                clean[subject.strip()] = kept[:MAX_EVALS]
        return dict(list(clean.items())[:MAX_SUBJECTS])

    def _save(self) -> None:
        """Сохранение склада (долговременный режим)."""
        import json

        if self._path is None:
            return
        files.write_text(self._path, json.dumps(
            self._items, ensure_ascii=False, indent=1, sort_keys=True))

    def note(self, subject: str, evaluation: str) -> bool:
        """Запоминает оценку: True — новая (не звучала о предмете).

        Повтор оценки — не новость (как услышанное определение: вторая
        та же строка не пишется). Пустые честно не пишутся. Потолок
        MAX_EVALS уносит самую старую оценку, MAX_SUBJECTS — самый
        старый предмет (память не растёт бесконечно).
        """
        key = text.normalize(subject)
        value = text.normalize(evaluation)
        if not key or not value:
            return False
        known = self._items.get(key, [])
        if value in known:
            return False
        known.append(value)
        self._items[key] = known[-MAX_EVALS:]
        if len(self._items) > MAX_SUBJECTS:
            self._items = dict(list(self._items.items())[1:])
        self._save()
        return True

    def items(self, subject: str) -> List[str]:
        """Сказанные оценки о предмете (точное совпадение ключа)."""
        return list(self._items.get(text.normalize(subject), []))

    def subject_by_form(self, subject: str) -> str:
        """Ключ склада по форме предмета: точный, иначе по корню слова.

        «что ты думаешь про столицу» найдёт мнение о «столица»
        (прецедент — факт по форме слова, этап 36: догадка о форме
        честнее молчания). Беглая гласная тоже честно ловится: «о чае»
        (предмет «чай») — корень без последней буквы продолжается
        не больше чем одной согласной («ча» + «й», но не «мор»
        + «оз»). Не нашлось — пустая строка.
        """
        key = text.normalize(subject)
        if not key:
            return ""
        if key in self._items:
            return key
        if " " not in key:
            for known in self._items:
                if " " not in known and morph.alike(key, known):
                    return known
            prefix = key[:-1]
            if len(prefix) >= 2:
                for known in self._items:
                    if " " not in known and len(known) >= 3 \
                            and known.startswith(prefix) \
                            and len(known) - len(prefix) <= 1 \
                            and (len(known) == len(prefix)
                                 or known[-1] not in "аеёиоуыэюя"):
                        return known
        return ""

    def subjects(self) -> List[str]:
        """Все предметы мнений (для проверок и «статуса»)."""
        return list(self._items)

    def count(self) -> int:
        """Сколько всего оценок хранится."""
        return sum(len(one) for one in self._items.values())


def hearing(phrase: str) -> Optional[Tuple[str, str]]:
    """Оценка из фразы: (предмет, оценка) / None.

    None — фраза не мнение. Слушаются: «X вкусный» (оценочное слово
    в конце), «мне нравится/не нравится X», «я люблю/не люблю/
    ненавижу X», «люблю/ненавижу X» и те же глаголы в конце
    («москву люблю», «кофе не нравится» — «не» перед глаголом
    честно входит в оценку). Порядок слов свободен только у глаголов:
    «X вкусный» — оценка в конце («вкусный X» — именная группа,
    а не высказывание — честно не угадывается).
    """
    words = _normalize_lead(phrase).split()
    if len(words) < 2:
        return None
    joined = " ".join(words)
    # Глагольные обороты в начале: (оборот, оценка).
    starts = (
        ("мне не нравится", "не нравится"),
        ("мне нравится", "нравится"),
        ("я не люблю", "не люблю"),
        ("я люблю", "люблю"),
        ("я ненавижу", "ненавижу"),
        ("не люблю", "не люблю"),
        ("люблю", "люблю"),
        ("ненавижу", "ненавижу"),
    )
    for lead, evaluation in starts:
        if joined.startswith(lead + " "):
            subject = joined[len(lead):].strip()
            if subject:
                return subject, evaluation
    # Оценка в конце: прилагательное («кофе вкусный») или глагол
    # («москву люблю», «кофе не нравится» — «не» входит в оценку).
    last = words[-1]
    rest_words = words[:-1]
    rest = " ".join(rest_words)
    if rest and _eval_word(last):
        return rest, last
    if rest and last in EVAL_VERBS:
        if rest_words[-1] == "не":
            return " ".join(rest_words[:-1]), "не " + last
        return rest, last
    return None


def heard(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Выслушать мнение: (подтверждение, причина, уверенность) / None.

    Мнение пишется в склад (не в память фактов), подтверждение честно
    называет, чьё это мнение, и зовёт вопрос о разнице мнений.
    Уверенность «скорее уверен»: ваши слова записаны дословно, но
    оценка — толкование речи, не факт команды.
    """
    sides = hearing(phrase)
    if sides is None:
        return None
    subject, evaluation = sides
    fresh = state.views.note(subject, evaluation)
    if not fresh and state.views.items(subject):
        return ("Ваше мнение уже звучало: «{} — {}». Мнение — ваши "
                "слова, не факт; моё — отдельно, без поддакивания "
                "(спросите «что ты думаешь про {}»).".format(
                    subject, evaluation, subject),
                "ваше мнение повторилось: {} — {}".format(
                    subject, evaluation),
                "скорее уверен")
    if not fresh:
        return None  # пустой предмет или оценка — не мнение
    # Летопись роста (этап 108): новое услышанное мнение — событие
    # научения вида «мнение из разговора» (одна точка — одна запись).
    state.bio.note("мнение из разговора", "«{}» — «{}»".format(
        subject, evaluation))
    return ("Услышал ваше мнение: «{} — {}». Это ваше, не моё: "
            "мнение — ваши слова (не факт), а я не поддакиваю — "
            "спросите «что ты думаешь про {}», отвечу различением "
            "«вы считаете — я думаю».".format(subject, evaluation,
                                               subject),
            "ваше мнение: вы сказали «{} — {}»".format(subject,
                                                       evaluation),
            "скорее уверен")


def asking(phrase: str) -> str:
    """Предмет вопроса о мнении: str / "" (не вопрос о мнении).

    «что ты думаешь про кофе» -> «кофе». Оборот — в начале фразы,
    после него — предмет (с частицами «о»/«об»/«про»/«к»/«ко»,
    где оборот их допускает). Пустой предмет — честная пустая
    строка (не угадывается).
    """
    normalized = _normalize_lead(phrase)
    if not normalized:
        return ""
    for prefix, particles in ASK_PREFIXES:
        if not normalized.startswith(prefix):
            continue
        rest = normalized[len(prefix):].strip()
        words = rest.split()
        if words and words[0] in particles:
            words = words[1:]
        return " ".join(words)
    return ""


def _asked_count(state: AppState, subject: str) -> int:
    """Сколько раз о предмете говорили: журнал + слепые зоны.

    Интерес — из настоящих данных: реплики пользователя (журнал,
    обе встречи — не только вопросы, любое упоминание) и фразы
    без ответа (зоны). Одна честная мера — «говорили N раз».
    """
    key = text.normalize(subject)
    if not key:
        return 0
    asked = len(state.journal.find_user(words=(key,), limit=30))
    zones = len(state.gaps.with_words([key]))
    return asked + zones


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ о мнении: различение «вы считаете — я думаю» / None.

    None — фраза не вопрос о мнении. Строится из настоящего: ваше
    мнение — дословные оценки склада; моё — интерес числом вопросов
    (чувств нет — оценки не изображаю). Пусто и пусто — честно
    «ни вашего, ни моего» с подсказкой, откуда мнение вырастает.
    Уверенность «скорее уверен»: ваши оценки дословны, но позиция
    «интересно» — моё отношение из данных, не дословная запись.
    """
    subject = asking(phrase)
    if not subject:
        return None
    from .passage import plural  # лениво: stated -> opinion без цикла

    views_key = state.views.subject_by_form(subject)
    known = state.views.items(views_key) if views_key else []
    asked = _asked_count(state, subject if not views_key else views_key)
    lines = []
    if known:
        lines.append("Ваше мнение о «{}» я слышал: {} — ваши слова "
                     "(мнение, не факт).".format(
                         views_key,
                         ", ".join("«{}»".format(one) for one in known)))
    else:
        lines.append("Вашего мнения о «{}» я не слышал.".format(subject))
    if asked:
        lines.append("Моё — отдельно, без поддакивания: у меня нет "
                     "вкуса и глаз, ваши оценки («вкусный», "
                     "«красивый») я на себя не переношу. А что у меня "
                     "есть — интерес: про «{}» вы говорили {} {} — "
                     "мне любопытно.".format(
                         views_key or subject, asked,
                         plural(asked, "раз", "раза", "раз")))
    else:
        lines.append("Моего мнения тоже нет: ни реплик о «{}», ни "
                     "опыта — мнение из ничего было бы выдумкой. "
                     "Скажите своё («{} вкусный») или спросите — "
                     "вырастет из разговора.".format(
                         views_key or subject, views_key or subject))
    reason = "мнение о «{}»: ваше услышанное + мой интерес из вопросов" \
        .format(views_key or subject)
    return "\n".join(lines), reason, "скорее уверен"
