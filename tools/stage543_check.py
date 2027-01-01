# -*- coding: utf-8 -*-
"""Проверки этапа 543 — ГОЛОГРАММА: связка сдвигом, оценка утверждений, вопрос без «?».

Что доказывает (несколько секунд, только ОЗУ):
1. Связка ПЕРЕСТАНОВКОЙ извлекает значение по роли из голограммы в 50 связей (отрицательный
   контроль — связка XOR из bits.py при 5 связях: после развязки все значения неразличимы).
2. Фраза-голограмма: слово читается по позиции во фразе из 20 слов; похожесть различает
   состав и порядок слов.
3. Оценка утверждения по опыту: да (слышано) / вероятно (аналогия по связи «ворона это птица»
   и по общим соседям) / скорее нет (рамка известна, слово чужое) / не знаю (рамки нет);
   отрицательный контроль — ум без фактов отвечает «не знаю» на всё.
4. Слова пробела выучиваются («кто», «чем») и узнают вопрос без «?»; содержательные слова
   пробелом не становятся.
5. Живой путь: голос ума в обороте (voice.first) для вопроса со «?» и без него; отказ
   учителя больше не становится уроком; текст, отвечавший многим вопросам, не «помнится
   ответом»; память оценок переживает запись и чтение.
Запуск: python3 tools/stage543_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import bits, hshift, voice  # noqa: E402
from agi.mind.hphrase import Phrases  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402

FAILED = []
FACTS = ["киты дышат лёгкими", "дельфины дышат лёгкими", "ворона это птица", "птицы откладывают яйца",
         "куры откладывают яйца", "стол это мебель"]


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def taught() -> Mind:
    """Ум, слышавший шесть фактов (и вопросы к ним — в живом порядке)."""
    mind = Mind()
    for fact in FACTS:
        mind.hear(fact)
    return mind


def binding() -> None:
    """1. Связка сдвигом против XOR: извлечение значения по роли."""
    lex = Lexicon()
    for i in range(1000):
        lex.id("w:x%d" % i)
    codes = [lex.code("w:x%d" % i) for i in range(1000)]
    rnd = random.Random(3)
    roles = [hshift.named("r%d" % r) for r in range(1000)]      # у каждой связи своя роль (в phrases роль = позиция)
    hits = 0
    for _ in range(30):
        holo, truth = 0, []
        for _ in range(50):
            role, value = rnd.choice(roles), rnd.randrange(1000)
            holo |= hshift.bind(bits.thin(codes[value], hshift.VALUE_BITS), role)
            truth.append((role, value))
        role, value = rnd.choice(truth)
        hits += bits.cleanup(hshift.unbind(holo, role), codes)[0] == value
    check("связка сдвигом: значение по роли из 50 связей", hits / 30 >= 0.9, "{:.0%}".format(hits / 30))
    xor_hits = 0
    role_codes = {shift: bits.sparse(shift, bits.K, bits.D) for shift in roles}   # код роли для XOR-связки — по тому же сдвигу
    for _ in range(30):
        holo, truth = 0, []
        for _ in range(5):
            role, value = rnd.choice(roles), rnd.randrange(1000)
            holo |= role_codes[role] ^ codes[value]                   # XOR-связка роль-значение (прежний принцип ума, bits.bind)
            truth.append((role, value))
        role, value = rnd.choice(truth)
        xor_hits += bits.cleanup(holo ^ role_codes[role], codes)[0] == value
    check("контроль: XOR-связка при 5 связях не различает значения (устаревший принцип)", xor_hits / 30 < 0.5, "{:.0%}".format(xor_hits / 30))


def phrases() -> None:
    """2. Фраза-голограмма: чтение по позиции и похожесть."""
    lex = Lexicon()
    for i in range(500):
        lex.id("w:p%d" % i)
    phrases = Phrases(lex)
    rnd = random.Random(4)
    seq = [rnd.randrange(500) for _ in range(20)]
    holo = phrases.encode(seq)
    pool = list(range(500))
    read = sum(phrases.word_at(holo, i, pool)[0] == seq[i] for i in range(20))
    check("фраза из 20 слов читается по позициям", read == 20, "{} из 20".format(read))
    base, same, other, shifted = (phrases.encode(s) for s in ([1, 2, 3], [1, 2, 4], [5, 6, 7], [2, 3, 1]))
    check("похожесть фраз различает состав слов", phrases.like(base, same) > 0.6 > phrases.like(base, other) >= 0,
          "{:.3f} против {:.3f}".format(phrases.like(base, same), phrases.like(base, other)))
    check("похожесть фраз различает порядок слов", phrases.like(base, shifted) < 0.05, "{:.3f}".format(phrases.like(base, shifted)))


def verdicts() -> None:
    """3. Оценка утверждения по опыту и отрицательный контроль."""
    mind = taught()
    for question in ("кто дышит лёгкими?", "чем дышат киты?"):
        mind.hear(question)
    expected = {"киты дышат лёгкими?": "да", "ворона откладывает яйца?": "вероятно", "стол откладывает яйца?": "скорее нет",
                "киты откладывают яйца?": "скорее нет", "ворона это мебель?": "скорее нет", "москва это париж?": "не знаю",
                "ворона летает?": "не знаю"}
    for question, want in expected.items():
        got = mind.judge_text(question)[0]
        check("оценка «{}» — {}".format(question, want), got == want, got)
    proof = mind.judge_text("ворона откладывает яйца?")[2]
    check("аналогия называет свидетельство", proof == "птицы откладывают яйца", proof)
    mind.hear("птицы дышат лёгкими")
    got = mind.judge_text("ворона дышит лёгкими?")[0]
    check("цепочка: ворона ~ птица (связь), птица бывала в рамке — «вероятно»", got == "вероятно", got)
    mind.hear("стол или киты")
    mind.hear("ложка или туман")
    mind.hear("озеро или кирпич")
    got = mind.judge_text("стол дышит лёгкими?")
    check("контроль: связь словом «или» (три неподтверждённые фразы) свойство не переносит", got[0] == "скорее нет", got[0])
    mind.hear("ворона летает")
    mind.hear("птицы летают")
    got = mind.judge_text("ворона откладывает яйца?")
    check("подтверждённая связь («ворона летает», «птицы летают») поднимает вес слова «это»", got[0] == "вероятно" and got[1] > 0.55, "{:.2f}".format(got[1]))
    fresh = Mind()
    silent = all(fresh.judge_text(q)[0] == "не знаю" for q in expected)
    check("контроль: ум без фактов на все вопросы — «не знаю»", silent)


def gap_words() -> None:
    """4. Слова пробела и вопрос без знака."""
    mind = taught()
    check("до вопросов утверждение из знакомых слов — не вопрос", not mind.question_like("киты дышат лёгкими"))
    mind.hear("чем дышат киты?")
    mind.hear("кто дышит лёгкими?")
    lex = mind.lex
    check("«чем» и «кто» — слова пробела после одного вопроса", mind.holo.gap(lex.id("w:чем")) and mind.holo.gap(lex.id("w:кто")))
    for question in ("ворона откладывает яйца?", "ворона дышит лёгкими?", "ворона это мебель?"):
        mind.hear(question)
    calm = not mind.holo.gap(lex.id("w:ворона")) and not mind.holo.gap(lex.id("w:откладывает"))
    check("контроль: «ворона» и «откладывает» (форма слышанного) пробелом не стали", calm)
    check("вопрос без «?» узнаётся по слову пробела", mind.question_like("чем дышат киты"))
    check("контроль: утверждение без слова пробела — не вопрос", not mind.question_like("киты дышат лёгкими"))


class _State:
    """Минимальное состояние оборота для моста voice."""

    def __init__(self, mind: Mind) -> None:
        self.mind = mind
        self.mind_last = ""
        self.mind_teacher = None


def live_path() -> None:
    """5. Живой оборот, отказ учителя, защита памяти, запись и чтение."""
    mind = taught()
    state = _State(mind)
    for question in ("ворона откладывает яйца?", "чем дышат киты?"):
        voice.hear(question, state)
    shown = voice.first("ворона откладывает яйца?", "Не знаю.", "без ответа", state)
    check("голос ума в обороте: оценка раньше учителя", shown.startswith("вероятно") and "мой ответ из опыта" in shown, shown[:60])
    check("отказ учителя уроком не будет", state.mind_teacher == "")
    shown = voice.first("чем дышат киты", "Услышал.", "кирпичик: пробел", state)
    check("вопрос без «?» в обороте — ум отвечает сам", shown.startswith("лёгкими") and "мой ответ из опыта" in shown, shown[:60])
    voice.hear("как дела?", state)
    for _ in range(4):
        voice.lesson("Мне пока нечего ответить на это.", state)
        voice.hear("как дела?", state)
    answer = mind.answer("как дела?")
    check("текст, отвечавший многим вопросам, не вспоминается как ответ", not answer[0].lower().startswith("мне пока нечего"), answer[0][:40])
    check("контроль: ответ на один вопрос помнится", taught().answer("ворона это птица?")[1] >= 0.5)
    folder = tempfile.mkdtemp(prefix="agi543_")
    mind.folder = folder
    mind.save()
    again = Mind(folder)
    check("ум читается с диска", again.load())
    got = again.judge_text("ворона откладывает яйца?")[0]
    check("оценка переживает запись и чтение (голограммы восстановлены из эпизодов)", got == "вероятно", got)
    check("слова пробела переживают чтение", again.question_like("чем дышат киты"))


def speed() -> None:
    """Скорость слуха с новым органом (санитарная мера)."""
    mind = Mind()
    start = time.perf_counter()
    for i in range(30):
        mind.hear("птица %d живёт в лесу и поёт песни утром" % i)
    per = (time.perf_counter() - start) / 30 * 1000
    check("фраза из 9 слов слышится быстрее 50 мс", per < 50, "{:.1f} мс".format(per))


def run_all() -> None:
    """Все проверки этапа 543."""
    binding()
    phrases()
    verdicts()
    gap_words()
    live_path()
    speed()
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
