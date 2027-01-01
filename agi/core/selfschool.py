# -*- coding: utf-8 -*-
"""САМОШКОЛА: во сне модель ТРЕНИРУЕТСЯ отвечать на вопросы по своим знаниям — каждая проба становится опытом (этап 526; жатва вопросов из услышанного — этап 527).

ДИАГНОЗ ПО КОДУ (сессия 305): единственный диалоговый опыт Башни (единственного обучаемого
ума с глубиной) — «ночная школа» (school.py): <= 200 пар «вопрос -> ответ учителя» ОДИН раз
при старте (main.py), плюс живые реплики. Весь остальной опыт — чужой текст из искателя и
повторение старых блоков во сне (replay_step нового диалогового опыта не рождает). Контур
«предложи -> проверь -> научись» (этапы 521–525) работал только с человеком, поэтому
политика голоса и бандит «везли» пассажира»: модели не на чём было выучиться отвечать,
и доля её голоса в оборотах не росла. Знания программы (факты, услышанное) не становились
опытом модели.

ЛЕКАРСТВО — САМОШКОЛА, крючок шага сна (state._sleep_hook; тот же механизм, что кормит
Поток искатель). Каждый шаг: по очереди берутся вопросы по СВОИМ знаниям (school.questions —
«что такое X?» по каждому определению памяти; список растёт с опытом), модель отвечает
СВОИМ голосом (apprentice.tower_propose — продолжение фразы силами Башни), рукописный
учитель даёт эталон (mind.think_with_source — тот же ответ, что услышит человек; ответ
«не знаю» уроком не считается). Слова пробы совпали с ответом учителя (или его ядром —
текстом до примечания в скобках) — ЗАЧЁТ, пара уже выучена; не совпало или Башня молода —
УРОК: stream.practice (школьная пара + синхронный шаг Башни в окне голоса). Никаких
ключевых слов и команд: что учить, решает учебный прогресс.

ПРИОРИТЕТ ВОПРОСОВ — учебный прогресс: неспрошенные первыми (мера быстро охватывает все
знания), затем слабейшие (меньше доля зачётов); доля KEEP случайных — повтор выученного
не даёт ему угасать. Ответ учителя кэшируется (пересчёт каждые REFRESH шагов и при смене
числа вопросов — память изменилась).

МЕРА: line() — «вопросов N, своим голосом верно M (P%), уроков K» в «статусе»; рост P без
человека — рост модели как водителя диалога.

Кирпичики (вход -> выход -> функция):
- answer (вопрос, состояние) -> ответ учителя / None — эталон с кэшем; None — учителю нечего учить;
- questions (состояние) -> [вопрос] — вопросы по своим знаниям (сброс кэша при смене списка);
- judge (проба модели, ответ учителя) -> True / False / None — дословная сверка слов;
- pick (вопросы, сколько) -> [вопрос] — отбор по учебному прогрессу;
- step (состояние, бюджет секунд) -> число уроков — один шаг самошколы (крючок сна);
- line () -> str — строка «статуса».
Модуль знает мышление (учитель), школьные вопросы и Поток (через state); ни про консоль,
ни про нити, ни про печать он не знает.
"""
from __future__ import annotations

import random
import time
from typing import Dict, List, Optional, Tuple

from . import answerkind, apprentice, mind, roleparse, school, streammind, grounding
from .streamtalk import BAD, GOOD
from ..stream import bindkeys
from ..stream.tokens import USER_ID

PER_STEP = 4        # вопросов за один шаг самошколы
SECONDS = 0.6       # потолок времени одного шага самошколы (урок сверх бюджета не начинается)
KEEP = 0.2          # доля шагов со случайным выбором: повтор выученного
REFRESH = 200       # шагов самошколы между пересчётами ответа учителя на вопрос
REFUTE_MAX = 2000   # потолок числа опровержений за встречу (каждое — шаг Башни; дальше — только уроки)
HARVEST = 4           # разобранных предложений эпизодов за шаг жатвы (потолок)
HARVEST_SECONDS = 0.25   # бюджет жатвы за шаг (учитель отвечает ~5–30 мс на вопрос)
HARVEST_MAX = 6       # слов в предложении, которое жатва разбирает
ASK_TOP = 2           # сколько вопросных слов на пропуск выбирает сама модель (по правдоподобию)
FORMS = ('{} {}?', '{} {}?')   # формы вопроса: вопросное слово + предложение без слова; предложение без слова + вопросное слово
DONE_MAX = 50_000     # сколько разобранных предложений помнит жатва (сверху — начинает заново)
SEED = 20260101
NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError, MemoryError)


class SelfSchool:
    """Самошкола: вопросы по своим знаниям, проба модели своим голосом, зачёт или урок."""

    def __init__(self) -> None:
        self.mastery: Dict[str, List[int]] = {}          # вопрос -> [проб, зачётов]
        self.cache: Dict[str, tuple] = {}                 # вопрос -> (ответ учителя или None, шаг)
        self._count = -1                                  # число вопросов, при котором строился кэш
        self.asked = 0                                    # проб модели (Башня уже говорит)
        self.right = 0                                    # зачётов дословно
        self.lessons = 0                                  # уроков (пар в Поток с шагом Башни)
        self.steps = 0
        self.proven = 0                                   # вопросов, чей ответ модель доказала дословно (запись исхода)
        self.refuted = 0                                  # уверенно неверных проб, записанных «неудачен» (этап 528)
        self.verified: set = set()                       # вопросы с записанным доказательством
        self.pool: List[str] = []                         # вопросы из услышенного (жатва, этап 527)
        self.pool_set: set = set()
        self.done: set = set()                           # разобранные жатвой предложения (номера слов)
        self.harvested = 0                               # разобрано предложений
        self.rng = random.Random(SEED)

    def answer(self, question: str, state) -> Optional[str]:
        """Ответ учителя на вопрос (кэш; пересчёт через REFRESH шагов). None — учитель не знает: урока нет."""
        hit = self.cache.get(question)
        if hit is None or self.steps - hit[1] > REFRESH:
            try:
                text, reason, _confidence = mind.think_with_source(question, state)
            except Exception:  # noqa: BLE001 — авария учителя: вопрос без урока, сон не рвётся
                text, reason = "", "ошибка"
            known = bool(text) and not mind.no_answer(reason) and not answerkind.heard_only(reason)
            hit = (text if known else None, self.steps)
            self.cache[question] = hit
        return hit[0]

    def questions(self, state) -> List[str]:
        """Вопросы самошколы по своим знаниям; число вопросов изменилось (память росла) — кэш ответов сброшен."""
        asked = school.questions(state)
        if len(asked) != self._count:
            self._count = len(asked)
            self.cache.clear()
        return asked + list(self.pool)

    def harvest(self, state, budget: float = HARVEST_SECONDS) -> int:
        """ЖАТВА ВОПРОСОВ ИЗ УСЛЫШАННОГО (этап 527): не разобранные ещё предложения памяти эпизодов
        -> вопросы «предложение без одного значимого слова + вопросное слово» (двумя порядками
        слов; вопросные слова выбирает САМА МОДЕЛЬ — _asks). Вопрос годится, когда ответ учителя —
        само пропущенное слово (его значимые слова той же основы), а не цитата предложения: так
        «что пчёлы делают?» -> «мёд» годится, «где мукуку рюрю?» -> «я слышал: …» — нет. Вопросы
        человека не разбираются. -> сколько вопросов добавлено в пул."""
        began = time.monotonic()
        added, fresh = 0, 0
        for episode in state.stream.episodes.items():
            if fresh >= HARVEST or time.monotonic() - began > budget:
                break
            if episode.ids in self.done:
                continue
            words = [state.stream.vocab.word_of(one) for one in episode.ids]
            if any(word in roleparse.QUESTION_WORDS for word in words) or not 2 <= len(words) <= HARVEST_MAX:
                self.done.add(episode.ids)
                fresh += 1
                continue
            forms = self._forms(state, episode.ids, words)
            if not forms:
                continue              # модель ещё не шагала (нет правдоподобия): предложение ждёт
            self.done.add(episode.ids)
            if len(self.done) > DONE_MAX:
                self.done.clear()
            fresh += 1
            self.harvested += 1
            for question, word in forms:
                if question in self.pool_set:
                    continue
                answer = self.answer(question, state)
                if answer is not None and self.missing(answer, word):
                    self.pool.append(question)
                    self.pool_set.add(question)
                    added += 1
        return added

    def _forms(self, state, ids: Tuple[int, ...], words: List[str]) -> List[Tuple[str, str]]:
        """Формы вопросов предложения: для каждого значимого слова — вопросные слова по выбору модели
        (_asks) в двух порядках (FORMS). -> [(вопрос, пропущенное слово)]; пусто — модель не готова."""
        out: List[Tuple[str, str]] = []
        for index, word in enumerate(words):
            if not bindkeys.is_word(word):
                continue
            rest = " ".join(words[:index] + words[index + 1:])
            for ask in self._asks(state, ids[:index]):
                out += [(form.format(ask, rest), word) for form in FORMS]
        return out

    @staticmethod
    def _asks(state, head: Tuple[int, ...]) -> List[str]:
        """Вопросные слова, уместные на месте пропуска после слов head, — по правдоподобию САМОЙ
        модели (шаг смеси Потока: следующим словом незаконченной фразы), до ASK_TOP. Опыта нет
        (шагов смеси не было) — пусто. Так вопросное слово выбирает опыт, а не список."""
        stream = state.stream
        try:
            scores = stream.step_scores([USER_ID] + list(head))
        except NUMERIC:
            return []
        if not scores:
            return []
        asks = sorted(roleparse.QUESTION_WORDS, key=lambda ask: (-scores.get(stream.vocab.id_of(ask), 0.0), ask))
        return asks[:ASK_TOP]

    @staticmethod
    def missing(answer: str, word: str) -> bool:
        """Ответ учителя — само пропущенное слово: все значимые слова ответа той же основы
        (bindkeys.key), что word («мёд.», «в парке.» — да; цитата предложения — нет)."""
        content = bindkeys.content_of(apprentice.words(answer))
        stem = bindkeys.key(word)
        return bool(content) and all(bindkeys.key(one) == stem for one in content)

    def knows(self, question: str) -> bool:
        """Вопрос самошколы: учитель на него отвечает (эта пара уже сверялась с голосом модели).
        Этап 529: на таком вопросе политика голоса не пробует ответ модели, отличный от ответа
        учителя, без точного доказательства — самошкола уже сверяла и не доказала его."""
        hit = self.cache.get(question)
        return hit is not None and hit[0] is not None

    @staticmethod
    def judge(proposal, teacher: str) -> Optional[bool]:
        """Дословна ли проба модели ответу учителя (слова; регистр и знаки не в счёт).
        True — совпала с ответом или его ядром (текст до примечания в скобках); False — нет;
        None — проба не состоялась (модель молода или авария)."""
        if proposal is None:
            return None
        mine = apprentice.words(streammind.speak(proposal[0]))
        if not mine:
            return None
        core = apprentice.words(teacher.split("(")[0])
        return mine == apprentice.words(teacher) or (bool(core) and mine == core)

    def pick(self, questions: List[str], want: int) -> List[str]:
        """Какие вопросы задать в этом шаге: все, если их мало; иначе доля KEEP — случайные,
        прочее — неспрошенные первыми, затем слабейшие (меньше доля зачётов); равные — вразбивку."""
        if len(questions) <= want:
            return list(questions)
        if self.rng.random() < KEEP:
            return self.rng.sample(questions, want)
        order = list(questions)
        self.rng.shuffle(order)
        def weak(question: str) -> float:
            row = self.mastery.get(question)
            return 0.0 if row is None else 1.0 + row[1] / row[0]
        order.sort(key=weak)
        return order[:want]

    def step(self, state, budget: float = SECONDS) -> int:
        """Один шаг самошколы (крючок сна): до PER_STEP вопросов в бюджет секунд.
        Проба модели -> зачёт (пару не повторяем) или урок (stream.practice). Модель молода
        (нет голоса) — только урок. -> число уроков."""
        self.harvest(state)          # этап 527: сначала жатва вопросов из услышанного (свой бюджет)
        questions = self.questions(state)
        if not questions:
            return 0
        self.steps += 1
        began = time.monotonic()
        taught = 0
        for question in self.pick(questions, PER_STEP):
            teacher = self.answer(question, state)
            if teacher is None:
                continue
            try:
                proposal = apprentice.tower_propose(question, state)
            except NUMERIC:
                proposal = None
            verdict = self.judge(proposal, teacher)
            if verdict is not True:                   # не совпало или модель молода — урок
                state.stream.practice(question, teacher, ground=grounding.facts(question, state))   # этап 550
                taught += 1
                self.lessons += 1
            if verdict is False:
                self._refute(state, question, proposal, teacher)   # этап 528: уверенно неверная проба — «неудачен»
            if verdict is not None:
                self.asked += 1
                row = self.mastery.setdefault(question, [0, 0])
                row[0] += 1
                row[1] += verdict is True
                self.right += verdict is True
                if verdict and question not in self.verified:
                    self._prove(state, question, proposal[0], teacher)
            if time.monotonic() - began > budget:
                break
        return taught

    def _prove(self, state, question: str, tokens, teacher: str) -> None:
        """ДОКАЗАТЕЛЬСТВО (запись исхода в Поток, streamtalk._note): модель ответила на вопрос
        дословно как учитель — пара «вопрос + ответ» судима «удачен» (реакция — подтверждение
        учителя его же ответом). В живом обороте политика голоса (voicepolicy) узнаёт пару судимой
        и допускает голос модели без порога уверенности; рука бандита не трогается (это не оборот
        с человеком). Один раз на вопрос."""
        self.verified.add(question)
        try:
            state.streamtalk._note(question, streammind.speak(tokens), teacher, GOOD, count=False)
            self.proven += 1
        except NUMERIC:
            self.verified.discard(question)

    def _refute(self, state, question: str, proposal, teacher: str) -> None:
        """ОПРОВЕРЖЕНИЕ (этап 528): проба модели УВЕРЕННА своими вероятностями (порог пробы политики,
        apprentice.EXPLORE_FLOOR) и неверна учителю — пара «вопрос + неверный ответ» записывается
        «неудачен» (streamtalk._note, count=False): в живом обороте политика голоса узнает пару судимой
        неудачей и не станет пробовать этот ответ. Неуверенная проба — не угроза (политика её не
        допустит и без записи), записи нет — шаг Башни не тратится."""
        try:
            if self.refuted < REFUTE_MAX and apprentice.sure(proposal[1], apprentice.EXPLORE_FLOOR):
                state.streamtalk._note(question, streammind.speak(proposal[0]), teacher, BAD, count=False)
                self.refuted += 1
        except NUMERIC:
            pass

    def line(self) -> str:
        """Строка «статуса»: вопросы, зачёты своим голосом (и доля), доказательства, уроки, шаги."""
        share = " ({:.0%})".format(self.right / self.asked) if self.asked else ""
        return "вопросов {} (из услышанного {}), своим голосом верно {}{} (доказано {}, опровергнуто {}), уроков {} (шагов {})".format(
            len(self.mastery), len(self.pool), self.right, share, self.proven, self.refuted, self.lessons, self.steps)
