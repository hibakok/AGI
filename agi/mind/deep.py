# -*- coding: utf-8 -*-
"""ГЛУБОКИЙ ВЗГЛЯД УМА: трансформер «Башня» — орган ума (этап 538; куски и повтор — этап 551;
граница в куске и сборка слова — этап 555).

Зачем: счёт (associate.py) помнит виденное точно, векторы (embed.py) переносят опыт на
похожие формы — но ни тот, ни другой не связывают слово с далёким словом окна и не
составляют смысл фразы из отношений её слов. Это умеет глубокая нейронная модель:
Башня (agi/stream/transformer) — стек блоков «внимание + смесь» на машинном коде,
который программа порождает сама. Ни одного рукописного знания: орган знает, как
предсказывать, а не что именно.

Словарь (этап 551): у Башни СВОЙ словарь строк. Предмет звучит так, как его произносит
speller.py: слово — куски BPE («b:▁вор», «b:она»; слияния выучены из услышанного),
знак конца, кусочек картинки, ход — сам предмет. Поэтому словарь — тысячи строк (каждая
слышится часто), а опыт одной формы слова помогает всем формам корня.

Повтор: услышанное копится в кольце (ring, до RING_CAP строк); во сне (learn) Башня
сначала учится на новом (buf), затем перечитывает кольцо REPLAY_EPOCHS раз. Смещения
выхода при рождении — логарифмы частот строк.

Роли и голос (этап 553): перед каждым предложением потока стоит знак роли — кто
говорит (r:ч человек, r:а Агни, r:ф файл), поэтому Башня различает вопрос и ответ.
speak порождает ответ после заземления (факты памяти) и знака Агни; lesson — школьная
пара с фактами; roles=False — поток без знаков (контроль замеров). Голосом распоряжается
оборот (apprentice.mind_propose).

Прогноз предмета (forecast): Башня предсказывает строки; кусок, открывающий слово,
достраивается лучом до конца слова — СБОРКА СЛОВА (этап 555): «ворона» и «вода» с общим
началом остаются разными предметами. Граница слова живёт ВНУТРИ первого куска («▁во»).

Потокобезопасность (этап 539): шаг учёбы, прогноз, перестройка и запись идут под замком;
слух (push) замок тоже берёт — произношение и словарь строк общие.

Кирпичики: Deep(lex, cfg, pieces=True, roles=True); push(item) — предмет в кольцо, буфер
учебы и контекст; note(item) — только в контекст; tail(n) -> последние n предметов;
forecast(ctx, top) -> [(предмет, вероятность)]; learn(budget) -> число шагов; done() ->
учить нечего; role(name) — знак роли в поток; lesson(ground, вопрос, ответ) — школьная
пара; speak(ground) -> (слова, вероятности, был ли конец) — голос; ready() — разгон шага
пройден; to_bytes()/load_bytes() — сохранение (deepstore.py, формат DP3).
"""
from __future__ import annotations

import math
import threading
import time
from array import array
from typing import Dict, List, Optional, Sequence, Tuple

from ..stream.transformer.config import TOWER_LIVE, TowerConfig
from ..stream.transformer.model import Tower
from . import text as mind_text
from ..stream.subwords import MARK
from .speller import NAME, Speller

DEEP_SHARE = 0.5       # доля бюджета сна на учёбу глубины (остальное — повторение эпизодов векторами)
RING_CAP = 1_000_000   # сколько строк повтора живёт в кольце (8 МБ); старейшие уходят
REPLAY_EPOCHS = 2      # сколько раз перечитать кольцо после порции нового
PIECES_MAX = 8          # потолок кусков в собираемом слове прогноза (этап 555)
ASSEMBLE_BEAM = 4       # ширина луча сборки слова (сколько начал слова достраиваются одновременно)
ASSEMBLE_BRANCH = 2     # продолжений куска в луче (два лучших куска середины слова)
WIDE_CTX = 64           # окно от стольких строк держит запас на путь луча и ходит по кэшу ключей (этап 566)
from .deepvoice import Voice, top_rows as _top
from .deeppool import LIVE_CAP, Pooled
from .deepgrow import GrownCortex
from .deepstore import MAGIC, MARGIN, ROWS0, DeepStore
from .roles import AGENT_ROLE, END, FILE_ROLE, ROLES, SPEAK_ROWS, USER_ROLE   # noqa: F401 — знаки ролей и конца (roles.py)

class Deep(DeepStore, Voice, Pooled, GrownCortex):     # этап 559/566: рост коры по опыту (ширина, эксперты) — deepgrow.py; диск — deepstore.py
    """Третий взгляд ума: Башня со своим словарем строк, кусками слов и повтором (примесь Pooled —
    круги работников сна, этап 554: deeppool.py)."""

    def __init__(self, lex, cfg: TowerConfig = TOWER_LIVE, pieces: bool = True, roles: bool = True) -> None:   # этап 559: рождение плотное, эксперты — по опыту (EXPERTS_AT)
        self.lex = lex
        self.cfg = cfg
        self.speller = Speller(pieces=pieces)   # pieces=False — целые слова (режим замера; живой ум — куски)
        self.roles = roles                     # roles=False — поток без знаков ролей, без голоса и школы (контроль замеров)
        self.names: List[str] = []              # строка -> имя (кусок «b:…» или предмет)
        self._rows: Dict[str, int] = {}         # имя -> строка
        self.counts: Dict[int, int] = {}        # строка -> сколько раз слышана
        self._mid: set = set()                  # строки-куски СЕРЕДИНЫ слова (без границы): ими слово продолжается (этап 555)
        self._hidden: List[float] = []          # скрытое состояние коры последней позиции последнего прогноза (вентиль gate.py, этап 556)
        self.rows = ROWS0
        self.tower: Optional[Tower] = None
        self.buf = array("q")                   # новое, ещё не прошедшее шаг учёбы
        self.ring = array("q")                  # всё услышанное — материал повтора
        self.recent = array("q")                # последние строки — контекст прогноза
        self.last: List[int] = []               # последние предметы ума (tail)
        self.heard = 0                          # сколько строк услышано за жизнь (инвариант: слышано = свежие шаги × ctx + buf)
        self._grant = -1                        # шагов повтора, разрешённых после опустошения buf
        self._cursor = 0                        # где стоит повтор в кольце
        self.lock = threading.RLock()
        self.steps = 0
        self.replayed = 0                       # из них на повторе
        self.epochs = 0                         # кругов повтора
        self.loss: Optional[float] = None
        self.rebuilds = 0
        self.spoken = 0                       # сколько раз голос Башни ума дал слова (этап 553)
        self.pooled = False                   # этап 554: круг работников сна в полёте — живые шаги копятся для повтора
        self._live: List[array] = []          # живые шаги главной нити во время круга (redo_live поверх среднего)
        self.sleep_workers = 0                # этап 554: живые работники сна (мера «статуса»; 0 — сон одной нитью)

    # --- словарь строк ----------------------------------------------------------

    @property
    def live(self) -> int:
        """Сколько строк словаря помещается в Башню."""
        return self.rows - 4

    def fit(self) -> None:
        """Строки покрывают словарь (без Башни — просто число; с Башней — перестройка при нужде)."""
        while len(self.names) > self.rows - 4:
            with self.lock:
                self._rebuild_locked()

    def _priors(self, live: int) -> List[float]:
        """Смещения выхода — логарифмы частот строк: слышанные делят 99 % массы по частотам,
        пустые строки — оставшийся 1 % поровну (урок 538)."""
        total = sum(self.counts.values())
        if not total:
            return [math.log(1.0 / live)] * live
        unknown = 0.01 * total / max(1, live - len(self.counts))
        return [math.log(0.99 * (self.counts[i] + 1e-3) / total) if i in self.counts else math.log(unknown / total)
                for i in range(live)]

    def _row(self, name: str, heard: bool) -> int:
        """Строка по имени; рождение строки при нехватке места перестраивает Башню большей.
        heard — предмет услышан (частота растёт) или только читается (прогноз, контекст)."""
        row = self._rows.get(name)
        if row is None:
            if len(self.names) >= self.rows - 4:
                self._rebuild_locked()
            row = len(self.names)
            self._rows[name] = row
            self.names.append(name)
            if name.startswith(NAME) and not name[len(NAME):].startswith(MARK):
                self._mid.add(row)               # кусок-продолжение: открывает не слово, а его середину
            self._bias(row)                    # этап 553: смещение новой строки — услышанного один раз, не неизвестного
        if heard:
            self.counts[row] = self.counts.get(row, 0) + 1
        return row

    def _bias(self, row: int) -> None:
        """Смещение выхода строки, рождённой ПОСЛЕ Башни: логарифм частоты «услышан один раз»
        (урок 553). Прежде такая строка держала смещение неизвестной (около −11,5): Адам поднимает
        смещение лишь на шаг обучения за шаг, и новое слово не могло прозвучать тысячи шагов —
        копирование из контекста не выучивалось (tools/stage553_check: 0/6 против 6/6)."""
        if self.tower is None:
            return
        total = sum(self.counts.values())
        d = self.tower.cfg.d
        self.tower.p["U"][row * (d + 4) + d] = math.log(0.99 * 1.001 / total) if total else -math.log(max(1, self.rows - 4))

    def _born(self) -> Tower:
        return Tower(self.rows, self.cfg, self._priors(self.rows - 4))

    def _rebuild_locked(self) -> None:
        old = self.tower
        rows = max(2 * self.rows, (len(self.names) + MARGIN + 3) & ~3)
        if old is None:
            self.rows = rows
            return
        new = Tower(rows, self.cfg, self._priors(rows - 4))
        d, du, live = self.cfg.d, self.cfg.d + 4, old.live
        for k in range(3):                     # секции одного массива: веса, m, v — у каждой свой сдвиг
            new.p["E"][k * rows * d:k * rows * d + live * d] = old.p["E"][k * old.rows * d:k * old.rows * d + live * d]
            new.p["U"][k * rows * du:k * rows * du + live * du] = old.p["U"][k * old.rows * du:k * old.rows * du + live * du]
        for name in new.p:
            if name not in ("E", "U"):
                new.p[name][:] = old.p[name]
        new.t = old.t
        self.tower, self.rows = new, rows
        self.rebuilds += 1

    def engine(self) -> Tower:
        """Башня (рождается при первой нужде)."""
        if self.tower is None:
            self.rows = max(self.rows, (len(self.names) + MARGIN + 3) & ~3)
            self.tower = self._born()
        return self.tower

    # --- слух -------------------------------------------------------------------

    def _rows_of(self, items: Sequence[int], heard: bool) -> List[int]:
        """Предметы ума -> строки Башни (произношение speller.py). Чужой номер предмета пропускается."""
        out: List[int] = []
        for item in items:
            if not 0 <= item < len(self.lex):
                continue
            name = self.lex.name(item)
            rows = self.speller.spell(name)
            out.extend(self._row(r, heard) for r in rows)
        return out

    def _hear_rows(self, rows: List[int]) -> None:
        """Услышанные строки — в буфер учёбы, кольцо повтора и контекст прогноза."""
        for row in rows:
            self.buf.append(row)
            self.heard += 1
            self.ring.append(row)
            self.recent.append(row)
        del self.ring[:-RING_CAP]
        del self.recent[:-self.cfg.ctx]
        self._grant = -1                         # новое пришло — круги повтора назначатся после опустошения buf

    def push(self, item: int) -> None:
        """Предмет — в кольцо, буфер учёбы и контекст; слияния кусков учатся из услышанных слов."""
        with self.lock:
            name = self.lex.name(item)
            if self.speller.pieces and name.startswith("w:") and self.speller.hear(name[2:]):
                self.speller.learn()
            self._hear_rows(self._rows_of([item], True))
            self.last.append(item)
            del self.last[:-self.cfg.ctx]

    def _mark(self, rows: List[int], name: str, heard: bool) -> None:
        """Знак роли в конец списка строк — после знака конца, если его там ещё нет."""
        if rows and self.names[rows[-1]] != END:
            rows.append(self._row(END, heard))
        rows.append(self._row(name, heard))

    def role(self, name: str) -> None:
        """Знак роли перед предложением потока (этап 553): кто говорит — услышан как строка;
        прежде — знак конца, если фраза его не несёт (один вид оборота у слуха, урока и голоса)."""
        if not self.roles:
            return
        with self.lock:
            if self.recent and self.names[self.recent[-1]] != END:
                self._hear_rows([self._row(END, True)])
            self._hear_rows([self._row(name, True)])

    def note(self, item: int) -> None:
        """Предмет только в контекст прогноза (без учёбы): так замер читает отложенный текст."""
        with self.lock:
            self.recent.extend(self._rows_of([item], False))
            self.last.append(item)
            del self.recent[:-self.cfg.ctx]
            del self.last[:-self.cfg.ctx]

    def tail(self, n: int) -> List[int]:
        """Последние n предметов ума."""
        return list(self.last[-n:]) if n > 0 else []

    # --- прогноз ----------------------------------------------------------------

    def forecast(self, ctx: Sequence[int], top: int = 10) -> List[Tuple[int, float]]:
        """Вероятности следующего ПРЕДМЕТА после предметов ctx (по последним cfg.ctx − 1 строкам Башни:
        одна позиция остаётся шагу за голой границей слова)."""
        if not ctx:
            return []
        with self.lock:
            rows = self._rows_of(ctx, False)[-(self.cfg.ctx - 1):]
            return self._forecast_rows(rows, top)

    def _after(self, base: array, path: List[int]) -> list:
        """Распределение строк после базового контекста base и пути path — строк ПОСЛЕ base (этап 566):
        пустой путь — полный ход по base (он заполняет кэш ключей); непустой — позиции пути поверх кэша,
        каждый путь с базового контекста заново (кэш базовых позиций пути не трогают). Один ход на строку
        вместо полного пересчёта окна (d512×8: 119 мс против 8,9 мс на позицию)."""
        tower = self.engine()
        if not path:
            return tower.probs_last(base)
        if len(base) + len(path) > self.cfg.ctx:            # путь за окном — полный ход со сдвигом, как прежде
            return tower.probs_last(array("q", (list(base) + path)[-(self.cfg.ctx - 1):]))
        start = len(base)                                # первая строка пути — позиция сразу за базовым контекстом
        for at, row in enumerate(path):
            each = tower.decode(row, start + at)
        return each

    def _room(self) -> int:
        """Запас строк пути в базовом контексте (этап 566): широкое окно (от WIDE_CTX строк) отдаёт
        пути кусков PIECES_MAX строк и ходит по кэшу; узкое (проверки, TINY) оставляет всё окно
        контексту, а путь за окном идёт полным ходом со сдвигом, как прежде."""
        return PIECES_MAX if self.cfg.ctx >= WIDE_CTX else 0

    def _base(self, rows: List[int]) -> array:
        """Базовый контекст прогноза: последние строки окна с запасом _room на куски собираемого слова."""
        return array("q", rows[-(self.cfg.ctx - 1 - self._room()):])

    def _forecast_rows(self, rows: List[int], top: int) -> List[Tuple[int, float]]:
        if not rows:
            return []
        base = self._base(rows)
        probs = self._after(base, [])
        self._hide(self.engine(), len(base))
        live = min(len(self.names), len(probs))
        ranked = [(r, p) for r, p in _top(probs[:live], top + len(ROLES)) if self.names[r] not in ROLES][:top]   # знак роли — не предмет
        return self._assemble(base, ranked, top)

    def _hide(self, engine, used: int) -> None:
        """Запомнить скрытое состояние коры последней позиции окна (норма перед выходом; XF — буфер Башни)."""
        d = engine.cfg.d
        at = (used - 1) * (d + 4)
        self._hidden = list(engine.XF[at:at + d])

    def hidden(self) -> List[float]:
        """Скрытое состояние коры последней позиции последнего прогноза — вход вентиля (gate.py)."""
        return list(self._hidden)

    def probability(self, ctx: Sequence[int], item: int) -> float:
        """Вероятность предмета после предметов ctx по Башне — произведение вероятностей строк предмета
        (этап 556: так вентиль узнаёт, насколько глубина верна для НАСТОЯЩЕГО продолжателя)."""
        with self.lock:
            rows = self._rows_of(ctx, False)[-(self.cfg.ctx - 1):]
            if not rows:
                return 0.0
            pieces = self._rows_of([item], False)
            base = array("q", rows[-(self.cfg.ctx - 1 - min(len(pieces), self._room())):])   # запас на куски предмета — в широком окне
            p = 1.0
            for at, row in enumerate(pieces):
                each = self._after(base, pieces[:at])                 # ход ДО строки — из него строка читается (этап 566)
                self._hide(self.engine(), min(len(base) + at, self.cfg.ctx - 1))
                p *= max(float(each[row]), 1e-12)
            return p

    def _assemble(self, base: array, ranked: List[Tuple[int, float]], top: int) -> List[Tuple[int, float]]:
        """Строки-кандидаты -> предметы (этап 555, СБОРКА СЛОВА ЛУЧОМ). Каждое начало слова (кусок с
        границей) достраивается по кусочкам середины: на шаге луч расширяется ASSEMBLE_BRANCH лучшими
        продолжениями, держит ASSEMBLE_BEAM вероятнейших; вероятность КОНЦА слова — масса строк, которыми
        слово не продолжается (следующее слово, знак, роль); вероятность слова — произведение кусков,
        помноженное на вероятность конца после них. Так слова с общим началом («ворона», «вода») оба
        Распределения читаются по кэшу ключей (_after): базовый контекст — один полный ход, пути луча —
        по одной позиции на строку (этап 566).
        попадают в прогноз. Прочая строка — сам предмет; обрывок без границы предметом не бывает."""
        words: Dict[int, float] = {}
        beam: List[Tuple[List[int], List[str], float]] = []      # (строки пути после базового контекста, куски слова, вероятность)
        for row, p in ranked:
            name = self.names[row]
            if not name.startswith(NAME):
                item = self.lex.id(name)
                words[item] = max(words.get(item, 0.0), p)
            elif name[len(NAME):].startswith(MARK):
                beam.append(([row], [name], p))
        for _ in range(PIECES_MAX):
            grown: List[Tuple[List[int], List[str], float]] = []
            for path, pieces, q in beam:
                each = self._after(base, path)                     # распределение после пути — по кэшу ключей (этап 566)
                live = min(len(self.names), len(each))
                mids = sorted(((each[r], r) for r in self._mid if r < live), reverse=True)[:ASSEMBLE_BRANCH]
                item = self.lex.id(self.speller.word(pieces))
                words[item] = max(words.get(item, 0.0), q * (1.0 - sum(pm for pm, _r in mids)))
                for pm, r in mids:
                    grown.append((path + [r], pieces + [self.names[r]], q * pm))
            if not grown:
                break
            grown.sort(key=lambda cand: -cand[2])
            beam = grown[:ASSEMBLE_BEAM]
        return sorted(words.items(), key=lambda kv: -kv[1])[:top]

    # --- роли, школа и голос (этап 553) ---------------------------------------

    def ready(self) -> bool:
        """Башня ума может говорить: рождена и прошла разгон шага учёбы (молодая лепечет)."""
        return self.tower is not None and self.steps >= self.cfg.warmup

    def _rows_of_text(self, text_in: str, heard: bool) -> List[int]:
        """Текст -> строки Башни: предметы текста через словарь ума и произношение (heard — считать услышанными)."""
        return self._rows_of([self.lex.id(item) for item, _kind in mind_text.tokens(text_in)], heard)

    def _turn_rows(self, ground: Sequence[Tuple[str, str]], question: str, answer: str) -> List[int]:
        """Строки оборота с заземлением (вид оборота прежнего Потока, этап 550): «знак роли, текст»
        каждой строки ground, знак человека, вопрос, конец, знак Агни, ответ, конец."""
        rows: List[int] = []
        for mark, text_in in ground:
            self._mark(rows, mark, True)
            rows.extend(self._rows_of_text(text_in, True))
        self._mark(rows, USER_ROLE, True)
        rows.extend(self._rows_of_text(question, True))
        rows.append(self._row(END, True))
        self._mark(rows, AGENT_ROLE, True)
        rows.extend(self._rows_of_text(answer, True))
        rows.append(self._row(END, True))
        return rows

    def _step_turn(self, rows: List[int], history: bool = False) -> bool:
        """Синхронный шаг по окну оборота: строки оборота (до ctx + 1), каждая — цель ровно один раз;
        длиннее окна — последние строки. history=False (школа): окно — ТОЛЬКО урок, без истории:
        прошлые уроки о тех же предметах с другими ответами мешают копированию (замер: 6/6 против
        1/6, tools/stage553_check); history=True (живой оборот, факты истинны): впереди история
        из кольца до окна, как в прежнем Потоке. False — авария модели."""
        if history and len(rows) < self.cfg.ctx + 1:
            rows = list(self.ring[-(self.cfg.ctx + 1 - len(rows)):]) + list(rows)
        try:
            window = array("q", rows[-(self.cfg.ctx + 1):])
            loss = self.engine().step(window)
        except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError, MemoryError):
            return False
        self.steps += 1
        if self.pooled:                       # этап 554: круг работников в полёте — шаг повторить поверх среднего
            self._live.append(window)
            del self._live[:-LIVE_CAP]
        self.loss = loss if self.loss is None else 0.98 * self.loss + 0.02 * loss
        return True

    def lesson(self, ground: Sequence[Tuple[str, str]], question: str, answer: str, replay: bool = True) -> int:
        """Школьная пара с заземлением (этап 553): оборот «факты, вопрос, ответ» — СИНХРОННЫЙ шаг
        Башни по окну урока целиком (копирование из контекста так и выучивается: этап 550), затем
        строки — в буфер повтора. replay=False (школа чтения, этап 565) — только чистый шаг: в кольце
        повтора урок встал бы с историей впереди, а история убивает копирование (6/6 -> 1/6, этап 553).
        -> сколько строк; без ролей — 0."""
        if not self.roles:
            return 0
        with self.lock:
            rows = self._turn_rows(ground, question, answer)
            self._step_turn(rows)
            if replay:
                for row in rows:              # учёба и повтор — да, контекст живого диалога — нет
                    self.buf.append(row)
                    self.ring.append(row)
                    self.heard += 1
                del self.ring[:-RING_CAP]
                self._grant = -1
        return len(rows)

    # --- сон --------------------------------------------------------------------

    def _window(self, span: int) -> Optional[Tuple[array, bool]]:
        """Окно учёбы и признак повтора: сперва новое из buf; когда buf пуст — повтор из кольца,
        пока не исчерпаны круги. None — учить нечего."""
        if len(self.buf) >= span:
            window = self.buf[:span]
            del self.buf[:span - 1]
            return window, False
        if len(self.ring) < span:
            return None
        if self._grant < 0:
            self._grant = REPLAY_EPOCHS * (len(self.ring) // span)
        if self._grant <= 0:
            return None
        if self._cursor + span > len(self.ring):
            self._cursor = 0
            self.epochs += 1
        window = self.ring[self._cursor:self._cursor + span]
        self._cursor += span - 1
        self._grant -= 1
        return window, True

    def learn(self, budget: float, limit: Optional[int] = None) -> int:
        """Сон: шаги учёбы окнами по cfg.ctx + 1 строк, пока есть что учить и не истёк бюджет;
        limit — потолок шагов (детерминированные проверки: шаги вместо времени)."""
        end = time.monotonic() + budget
        span = self.cfg.ctx + 1
        done = 0
        while time.monotonic() < end and (limit is None or done < limit):
            with self.lock:
                self.grow()                                       # этап 559/566: кора растёт по опыту — ширина, затем эксперты
                got = self._window(span)
                if got is None:
                    break
                loss = self.engine().step(got[0])
                if got[1]:
                    self.replayed += 1
            self.loss = loss if self.loss is None else 0.98 * self.loss + 0.02 * loss
            self.steps += 1
            done += 1
        return done

    def done(self) -> bool:
        """Учить нечего: нового нет и круги повтора исчерпаны (нить фонового сна засыпает)."""
        with self.lock:
            return len(self.buf) < self.cfg.ctx + 1 and (len(self.ring) < self.cfg.ctx + 1 or self._grant == 0)
