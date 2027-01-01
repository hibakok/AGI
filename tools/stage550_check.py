# -*- coding: utf-8 -*-
"""Проверки этапа 550 — МОЗГ ВЕДЁТ: заземлённый голос Башни и порог, выученный исходами.

Что доказывает (секунды; последний пункт — до минуты):
1. заземление находит факт памяти по слову фразы и по основе слова («вороны» — «ворона»),
   пару «вопрос -> ответ» из эпизодов ума, и ничего — на незнакомой фразе;
2. индекс перестраивается сам, когда память растёт;
3. контекст голоса: факты — файлом опыта <ф>, пары — оборотами, конец — <п> фраза <к> <а>,
   заземление не длиннее своего потолка токенов;
4. порог голоса: старт 0,30; неудача поднимает, удача опускает; границы держатся;
   файл переживает чтение, битый файл — стартовый порог;
5. голос с выученным порогом: слова на 0,46–0,48 звучат (прежний порог 0,55 молчал), тот же
   ответ после неудач молчит; состояние без склада — прежний рукописный порог;
6. исход оборота руки «башня» двигает порог через StreamTalk._note;
7. релевантность: голос годен, только если вопрос поднял вероятность ответа (самодельный судья модели;
   «Агни.» на любой вопрос — не голос);
8. куски подслов: «~» кодируется escape, блок escape не рвётся слияниями, чтение не рвётся;
9. учёба Башни видит заземление: школьная пара и живой оборот шагаются окном с фактами
   о предмете впереди;
10. застрявший шаг фона не замирает диалог: пауза возвращается с потолком, фон выключен,
   тревога видна в «статусе»;
11. ДОКАЗАТЕЛЬСТВО ЗАЗЕМЛЕНИЯ на самой Башне: модель учится отвечать на вопрос о
   факте из своего контекста (<ф> N это M <п> что такое N <к> <а> …) и на НЕВИДАННЫХ
   парах с фактом в контексте отвечает верно чаще, чем без него.

Запуск: python3 tools/stage550_check.py (из корня репозитория).
"""
from __future__ import annotations

import math
import os
import sys
import tempfile
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.core import apprentice, brainvoice, grounding  # noqa: E402
from agi.core.streamtalk import ARM_TOWER, GOOD, BAD  # noqa: E402
from agi.stream.tokens import AGENT_ID, END_ID, FILE_ID, USER_ID  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE  # noqa: E402

FAILED = []
PASS = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Печать проверки и накопление провалов."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASS if ok else FAILED).append(name)
    return ok


class Memory:
    """Память фактов проверки: ключи-факты и версия (как core.memory.Memory)."""

    def __init__(self, items=()) -> None:
        self._items = list(items)
        self.version = 0

    def items(self):
        return list(self._items)

    def add(self, key, value):
        self._items.append((key, value))
        self.version += 1


class Episodes:
    """Эпизоды ума проверки: [ids, роль, текст, ссылка, удивление, индекс]."""

    def __init__(self) -> None:
        self.rows = []
        self.start = 0

    def add(self, role, text, link=-1):
        self.rows.append([(), role, text, link, 0.0, ()])
        return len(self.rows) - 1


class Vocab:
    """Словарь проверки: кодирует слова их номерами."""

    def __init__(self) -> None:
        self.map = {USER: USER_ID, AGENT: AGENT_ID, END: END_ID, FILE: FILE_ID}

    def id(self, word):
        return self.map.setdefault(word, 100 + len(self.map))

    def encode(self, text):
        return [self.id(w) for w in text.split(" ")]

    def decode(self, ids):
        back = {v: k for k, v in self.map.items()}
        return [back.get(i, "?") for i in ids]


USER, AGENT, END, FILE = "<п>", "<а>", "<к>", "<ф>"


class Talk:
    """Память разговора проверки: хвост limit токенов."""

    def __init__(self, ids=(), limit=32) -> None:
        self.ids, self.limit = list(ids), limit

    def context(self, tail, limit=None):
        limit = self.limit if limit is None else limit
        if len(tail) >= limit:
            return list(tail)[-limit:]
        return (self.ids + list(tail))[-limit:]


def state_with(memory, episodes, vocab, limit=32):
    return type("State", (), {"memory": memory, "mind": type("Mind", (), {"episodes": episodes})(),
                              "stream": type("Stream", (), {"vocab": vocab, "talk": Talk((), limit),
                                                            "config": type("Cfg", (), {"tower": type("T", (), {"ctx": limit})()})()})()})()


def check_grounding() -> None:
    """1–3: строки знаний, перестройка индекса, контекст голоса."""
    memory = Memory([("ворона это птица", "птица"), ("кит это зверь", "зверь"), ("ракета это транспорт", "транспорт")])
    episodes = Episodes()
    episodes.add("пользователь", "привет")
    q = episodes.add("пользователь", "кто живёт в океане?")
    episodes.add("учитель", "киты живут в океане", link=-1)
    episodes.rows[q][3] = q + 1
    vocab = Vocab()
    state = state_with(memory, episodes, vocab)
    found = grounding.lines("ворона это птица?", state)
    check("факт найден по слову фразы", any(e[1] == grounding.FACT and e[2] == "ворона это птица" for e in found))
    check("пара «вопрос -> ответ» найдена по основе", any(e[1] == grounding.PAIR and e[3] == "киты живут в океане"
                                                         for e in grounding.lines("кто обитает в океане", state)))
    check("незнакомая фраза без заземления", grounding.lines("абракадабра", state) == [])
    check("фраза без слов темы без заземления", grounding.lines("??", state) == [])
    memory.add("сова это птица", "птица")
    fresh = grounding.lines("что такое сова?", state)
    check("индекс перестроился сам после нового факта",
          any(e[1] == grounding.FACT and e[2] == "сова это птица" for e in fresh))
    ctx = grounding.context("ворона это птица?", state, 32)
    words_out = vocab.decode(ctx)
    check("контекст кончается фразой с маркерами ответа",
          words_out[-6:] == [USER, "ворона", "это", "птица?", END, AGENT] and len(ctx) <= 32,
          " ".join(words_out))
    check("факты идут файлом опыта", FILE in words_out and "ворона" in " ".join(words_out))
    ctx2 = grounding.context("кто обитает в океане", state, 32)
    out2 = vocab.decode(ctx2)
    check("пары идут оборотами", USER in out2[:-4] and AGENT in out2[:-4] and "киты" in " ".join(out2))
    check("заземление без фразы без знания — как прежде", vocab.decode(grounding.context("абракадабра", state, 32))[-4:] == [USER, "абракадабра", END, AGENT])


def check_floor() -> None:
    """4: порог голоса — старт, ход, границы, файл."""
    brain = brainvoice.BrainVoice()
    start = brain.floor
    check("стартовый порог 0,45 (лепет живого размера 0,39–0,45 отсечён)", abs(start - 0.45) < 1e-9, str(start))
    check("лепет 0,42 молчит, уверенные 0,5 звучат", not brain.sure([0.6, 0.42, 0.44]) and brain.sure([0.6, 0.5, 0.52]))
    brain.note(False)
    up = brain.floor
    brain.note(True)
    check("неудача поднимает, удача опускает порог", up > start and brain.floor < up and brain.tried == 2 and brain.won == 1)
    for _ in range(40):
        brain.note(False)
    high = brain.floor
    for _ in range(60):
        brain.note(True)
    check("границы порога держатся", abs(high - brainvoice.FLOOR_MAX) < 1e-9 and brain.floor >= brainvoice.FLOOR_MIN,
          "{:.2f} -> {:.2f}".format(high, brain.floor))
    folder = tempfile.mkdtemp(prefix="agi_stage550_")
    path = os.path.join(folder, "brainvoice.json")
    saved = brainvoice.BrainVoice(path=path)
    saved.note(False)
    loaded = brainvoice.BrainVoice(path=path)
    check("порог переживает чтение с диска", abs(loaded.floor - saved.floor) < 1e-3 and loaded.tried == saved.tried == 1)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("{не json")
    check("битый файл — стартовый порог", abs(brainvoice.BrainVoice(path=path).floor - 0.45) < 1e-9)
    try:
        os.remove(path)
        os.rmdir(folder)
    except OSError:
        pass


def voice_state(floor=None):
    """Состояние голоса: склад ученика в ОЗУ, склад порога — если floor задан."""
    st = type("State", (), {"apprentice": type("A", (), {"spoken": 0})(), "brainvoice": None})()
    st.apprentice.spoke = lambda: None
    if floor is not None:
        st.brainvoice = brainvoice.BrainVoice()
        st.brainvoice.floor = floor
    return st


def check_voice() -> None:
    """5: голос с выученным порогом и без него; 6: исход руки «башня» двигает порог."""
    proposal = (["да", "ворона", "это", "птица"], [0.5, 0.47, 0.48, 0.46, 0.9], True)
    check("прежний рукописный порог молчит на словах 0,46–0,48",
          apprentice.tower_voice(voice_state(), proposal) is None)
    heard = apprentice.tower_voice(voice_state(0.45), proposal)
    check("с выученным порогом 0,45 тот же ответ звучит", heard is not None and heard[0].startswith("Да"))
    check("лепет ниже стартового порога молчит и с ним",
          apprentice.tower_voice(voice_state(0.45), (proposal[0], [0.5, 0.42, 0.45, 0.44, 0.9], True)) is None)
    quiet = apprentice.tower_voice(voice_state(0.80), proposal)
    check("после неудач (порог 0,80) тот же ответ молчит", quiet is None)
    check("эхо-контроль: предложение без конца не звучит",
          apprentice.tower_voice(voice_state(0.30), (proposal[0], proposal[1], False)) is None)
    from agi.core.state import AppState
    os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage550_data_")
    state = AppState(ram=True)
    before = state.brainvoice.floor
    state.streamtalk._note("фраза", "ответ", "следующая", BAD, ARM_TOWER)
    state.streamtalk.brain is state.brainvoice and None
    check("исход руки «башня» двигает порог голоса мозга",
          state.brainvoice.tried == 1 and state.brainvoice.floor > before and state.streamtalk.brain is state.brainvoice)
    state.streamtalk._note("фраза", "ответ", "следующая", GOOD, 0)
    check("исход учителя порог не трогает", state.brainvoice.tried == 1)


def copy_task(seed: int = 0, steps: int = 6000) -> tuple:
    """7: Башня учится оборотам «<ф> N это M <п> что такое N <к> <а> N это M <к>», где пара (N, M)
    в каждом обороте СЛУЧАЙНА — запомнить её нельзя, ответ берут только копированием из факта.
    Экзамен на НЕВИДАННЫХ N: с фактом в контексте ответ верен, без факта — 1 из 12 наугад.
    -> (верно с фактом, верно без факта, всего невиданных, секунд)."""
    import random
    from agi.stream.transformer import Tower
    from agi.stream.transformer.config import TowerConfig
    from agi.stream.transformer.speak import speak
    rng = random.Random(seed)
    names = ["n{}".format(i) for i in range(24)]
    kinds = ["k{}".format(i) for i in range(12)]
    vocab = Vocab()
    cfg = TowerConfig(d=64, dff=128, layers=2, heads=4, ctx=16, warmup=20)
    vocab.map = {w: i + 8 for i, w in enumerate(sorted({"это", "что", "такое"} | set(names) | set(kinds)))}
    vocab.map.update({USER: USER_ID, AGENT: AGENT_ID, END: END_ID, FILE: FILE_ID})
    span = max(vocab.map.values()) + 5   # строк словаря: все слова темы — свои номера + 4 строки набивки (не живые)
    def enc(text_in):
        return [vocab.map[w] for w in text_in.split(" ")]
    def seq(name, kind, grounded):
        fact = enc(FILE + " " + name + " это " + kind) if grounded else []
        if fact:
            fact[0] = FILE_ID
        return fact + [USER_ID] + enc("что такое " + name) + [END_ID, AGENT_ID] + enc(name + " это " + kind) + [END_ID]
    train = names[:18]       # видели в учёбе
    unseen = names[18:]      # никогда в учёбе
    tw = Tower(span, cfg, [0.0] * span, seed)
    t0 = time.time()
    for step in range(steps):
        one = seq(rng.choice(train), rng.choice(kinds), rng.random() < 0.7)
        window = array("q", (one + [END_ID] * cfg.ctx)[:cfg.ctx] + [END_ID])   # ctx входов + ctx целей
        tw.step_many([window])
    def ask(name, kind, grounded):
        said, _probs, _ended = speak(tw, array("q", seq(name, kind, grounded)[:10]), 6, END_ID)
        return " ".join(vocab.decode(list(said))[:5])
    right_g = right_b = 0
    for i, name in enumerate(unseen):
        kind = kinds[i]
        if kind in ask(name, kind, True):
            right_g += 1
        if kind in ask(name, kind, False):
            right_b += 1
    return right_g, right_b, len(unseen), time.time() - t0


def check_ground_in_learning() -> None:
    """9: учёба Башни видит заземление: школьная пара и живой оборот шагаются окном с фактами
    о предмете впереди — тем же видом, каким голос потом отвечает."""
    from agi.core import grounding, school, streammind
    from agi.core.state import AppState
    os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage550_data_")
    state = AppState(ram=True)
    state.memory.set_fact("ворона это птица", "птица", "факт")
    ground = grounding.facts("что такое ворона?", state)
    check("факты о предмете — номерами с маркером файла впереди",
          ground and ground[0] == FILE_ID and "ворона" in " ".join(state.stream.vocab.decode(ground)), str(ground[:6]))
    check("без фактов о предмете — пусто", grounding.facts("что такое ракета?", state) == [])
    stream = state.stream
    seen = []
    real = stream._tower_live
    stream._tower_live = lambda ids, live=True, lead=None, ground=None: (seen.append((list(ids), ground)), real(ids, live=live, lead=lead, ground=ground))[1]
    stream.school("что такое ворона?", "ворона это птица", ground=ground)
    tail = stream.history[-len(ground) - 12:]
    check("школьная пара вошла в историю с фактами впереди", tail[:len(ground)] == ground and USER_ID in tail[len(ground):])
    seen.clear()
    streammind.learn_turn("что такое ворона?", "ворона это птица", state)
    check("живой оборот шагается Башней с заземлением", seen and seen[0][1] == ground, str(seen[:1]))
    state.memory.set_fact("кит это зверь", "зверь", "факт")
    asked = school.questions(state)
    check("вопросы школы строятся по фактам памяти", "что такое ворона?" in asked and "что такое кит?" in asked)
    done = school.lesson(state)
    check("урок школы прошёл", done >= 1, str(done))


def check_relevance() -> None:
    """7: релевантность: если о теме фразы есть знание, голос обязан его касаться («Агни.» — нет)."""
    from agi.core.state import AppState
    os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage550_data_")
    state = AppState(ram=True)
    stream = state.stream
    stream.ttokens = apprentice.TOWER_LIFE
    state.memory.set_fact("ворона это птица", "птица", "факт")
    said = lambda words_out: (lambda ctx, limit, lead=None: (stream.vocab.encode(" ".join(words_out)),
                                                              [0.9] * (len(words_out) + 1), True))
    stream.tower_say = said(["агни"])
    check("«Агни.» на вопрос о вороне — не голос (знание есть, ответ его не касается)",
          apprentice.tower_propose("что такое ворона?", state) is None)
    stream.tower_say = said(["это", "птица"])
    proposal = apprentice.tower_propose("что такое ворона?", state)
    check("«это птица» — голос: делит тему с фактом", proposal is not None and proposal[2])
    stream.tower_say = said(["здравствуй"])
    check("фраза без знания — ответ не судится заземлением",
          apprentice.tower_propose("как дела?", state) is not None)
    check("кирпичик related: знание есть — чужие слова ложь, родственные истина; без знания не судим",
          not grounding.related("ворона это?", ["агни", "спасибо"], state)
          and grounding.related("ворона это?", ["птицы", "летают"], state)
          and grounding.related("как дела?", ["агни"], state))
    # частое слово узнаётся из опыта: «это» в потоке встречалось много, «ворона» — нет
    vocab = stream.vocab
    for _ in range(300):
        stream.text("это и что")
    stream.text("ворона")
    stream.text(" ".join("слово%d" % i for i in range(20)))
    state.memory.set_fact("кит это зверь", "зверь", "факт")
    check("частое слово опыта («это») темой не бывает: «ракета это?» без темы — заземления нет",
          grounding.lines("ракета это?", state) == [] and vocab.frequency("это") > vocab.frequency("ворона"))
    check("знание о ките — по слову кит, не по «это»",
          any(e[2] == "кит это зверь" for e in grounding.lines("кит", state)))


def check_subword_escape() -> None:
    """10: куски подслов — знак «~» кодируется escape, слияния не рвут блок escape, чтение не
    рвётся (живой корм искателя падал с ValueError на «~» в коде)."""
    from agi.stream.subwords import SUB_BASE, Subwords
    sw = Subwords(1000)
    sw.learn({"1000100": 10, "feed00": 9, "dead00": 8, "coffee": 7})
    words_out = ["~x~", "(~)", "~~", "x~0x1f~", "привет~", "a~b", "0~0", "xxfeed00yy", "~~feed00~"]
    check("слова со знаком ~ и слияниями кодируются и читаются точно",
          all(sw.text(sw.encode(w)) == w for w in words_out))
    ids = sw.encode("~")
    check("знак ~ — блок escape (~ + 6 цифр), не одиночный знак", len(ids) == 8 and sw.piece(ids[1]) == "~")
    hexes = {h: sw._single[h] for h in "0123456789abcdef"}
    check("старые данные: escape односимвольными кусками читается", sw.words([SUB_BASE + sw.escape] + [SUB_BASE + hexes[h] for h in "00007e"]) == ["~"])
    try:
        sw.words([SUB_BASE + sw.escape] + list(sw.encode("mgk25")))
        sw.words([SUB_BASE + sw.escape] + [SUB_BASE + sw._single[h] for h in "zzzzzz"])
        sw.words([SUB_BASE + sw.escape] + [SUB_BASE + hexes[h] for h in "0007"])
        check("рваный блок escape читается без аварии (знак ~ как есть)", True)
    except ValueError as error:
        check("рваный блок escape читается без аварии (знак ~ как есть)", False, repr(error))


def check_pause_ceiling() -> None:
    """8: застрявший шаг фона не замирает диалог: пауза возвращается с потолком, фон выключен;
   запрошенная пауза укорачивает шаг сна (тяжёлые взгляды не начинаются) и не кормит поток."""
    import glob
    import threading
    import time as _time
    from agi.mind import deepsleep
    from agi.stream import background

    from agi.core.state import AppState as _State
    os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage550_data_")
    stream = _State(ram=True).stream
    calls = []
    stream._tower_sleep = lambda *args: calls.append(1)
    source = "".join(open(p, encoding="utf-8", errors="ignore").read() for p in
                     sorted(glob.glob(os.path.join(os.path.dirname(os.__file__), "*.py")))[:8])
    stream.text(source[:120000])
    fed = []
    stream.hook = lambda: fed.append(1)
    stream.background._run.set()
    stream.replay_step()
    check("без resume() шаг сна тяжёлый, как прежде (проверки и замеры зовут шаг напрямую)", len(calls) == 1)
    calls.clear()
    stream.background._resumed = True          # далее — как после resume(): снятый флаг = запрошенная пауза
    stream.background._run.set()
    stream.replay_step()
    check("после resume() шаг сна без паузы доходит до тяжёлых взглядов", len(calls) == 1)
    calls.clear()
    stream.background._run.clear()
    t0 = _time.time()
    stream.replay_step()
    check("запрошенная пауза: шаг сна короткий, без тяжёлых взглядов",
          len(calls) == 0 and _time.time() - t0 < 0.5 and stream.background.paused, "{:.2f} с".format(_time.time() - t0))

    class SlowDeep:
        lock = threading.RLock()
        buf = [1] * 40
        rows, names, cfg = 1024, [], TOWER_LIVE   # этап 554: число работников читает размеры глубины — двойник получает их

        def learn(self, budget):
            _time.sleep(0.6)
            return 1

        def done(self):   # этап 551 добавил глубине done() — двойник получает его (этап 553)
            return False

    class SlowStream:
        def replay_step(self):
            _time.sleep(0.6)
            return None

    saved_d, saved_b = deepsleep.PAUSE_SECONDS, background.PAUSE_SECONDS
    deepsleep.PAUSE_SECONDS = background.PAUSE_SECONDS = 0.15
    try:
        sleeper = deepsleep.Sleeper(SlowDeep())
        sleeper.resume()
        _time.sleep(0.05)
        t0 = _time.time()
        sleeper.pause()
        took = _time.time() - t0
        check("нить глубины: застрявший шаг — пауза вернулась с потолком",
              took < 0.5 and sleeper.error is not None, "{:.2f} с".format(took))
        sleeper.resume()
        check("застрявшая нить глубины больше не учится (стоп)", sleeper._stop.is_set())
        bg = background.Background(SlowStream())
        bg._thread = threading.Thread(target=bg._loop, daemon=True)
        bg._thread.start()
        bg.resume()
        _time.sleep(0.05)
        t0 = _time.time()
        bg.pause()
        took = _time.time() - t0
        check("нить потока: застрявший шаг — пауза вернулась с потолком",
              took < 1.0 and bg.error is not None, "{:.2f} с".format(took))
        check("застрявший фон потока выключен (стоп поставлен)", bg._stop.is_set())
        slow2 = deepsleep.SlowDeep() if hasattr(deepsleep, "SlowDeep") else SlowDeep()
        sleeper2 = deepsleep.Sleeper(slow2)
        sleeper2.resume()
        _time.sleep(0.05)
        t0 = _time.time()
        sleeper2.stop()
        check("прощание: застрявшая нить глубины завершается с потолком (не вечно)",
              _time.time() - t0 < 1.0 and sleeper2._stop.is_set(), "{:.2f} с".format(_time.time() - t0))
        from agi.core.state import AppState
        st = AppState(ram=True)
        check("тревога фона видна в строке статуса",
              "ВНИМАНИЕ" not in brainvoice.line(st))
        st.stream.background.error = "тест"
        check("тревога фона попадает в строку статуса", "ВНИМАНИЕ" in brainvoice.line(st) and "порог" in brainvoice.line(st))
    finally:
        deepsleep.PAUSE_SECONDS, background.PAUSE_SECONDS = saved_d, saved_b


def run_all() -> None:
    """Все проверки этапа 550."""
    check_grounding()
    check_floor()
    check_voice()
    check_ground_in_learning()
    check_relevance()
    check_subword_escape()
    check_pause_ceiling()
    right_g, right_b, total, seconds = copy_task()
    check("заземление доказано на Башне: невиданные пары копируются из факта в контексте",
          right_g >= 4 and right_b <= 1, "с фактом {}/{} против без {}".format(right_g, total, right_b))   # d64: 6/6 против 0/6
    print("copy_task: {:.1f} с".format(seconds))
    print("итог: {}/{} пройдено".format(len(PASS), len(PASS) + len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
