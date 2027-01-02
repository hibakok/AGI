# -*- coding: utf-8 -*-
"""Проверки этапа 561 — ПИЩА УМА: диета источников, книги, живые диалоги, подача по ролям.

Без сети (секунды): локальный сервер-заглушка отвечает тем, что отвечают настоящие сервисы
(каталог и тексты Project Gutenberg, API Stack Exchange). Что доказывает:
1. seekhtml: HTML -> текст (теги, сущности, блок кода с отступами); cut — по предложению.
2. seekdiet: пропорции держатся на длинном отрезке и чередуются ровно; недоступный
   пропускается, пропорции остальных — верные; вернувшийся не наверстывает; без доступных — None.
3. книги: случайная страница Викисвитчины — «заголовок + чистый текст», разметка снята,
   страница-оглавление пропущена, счётчик знаков книг растёт.
4. seekqa: пары «вопрос, ответ» (взятый ответ прежде; короткий и безответный пропущены; HTML
   снят); страница через заглушку (два запроса: вопросы, ответы); низкая квота и «слишком много
   запросов» — пауза источника; сайты чередуются.
5. seeker: Portion — строка с родом и парами; нить добычи идёт по диете; копии «книгаNNNN.txt»
   и «вопросыNNNN.txt»; drain отдаёт диалоговые порции Потоку школьными парами, прочие — текстом;
   без сети остаются код и документация о себе.
6. ум: громоздкий слух уважает роль; voice.dialogue слышит вопрос под знаком человека,
   ответ — под знаком Агни; voice.material узнаёт диалоговую порцию.
Запуск: python3 tools/stage561_check.py (из корня репозитория).
"""
from __future__ import annotations

import contextlib
import http.server
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core import seekdiet, seekhtml, seekqa   # noqa: E402
from agi.core import seeker as S   # noqa: E402
from agi.core.seeker import Portion, Seeker   # noqa: E402
from agi.mind import text as mind_text, voice   # noqa: E402
from agi.mind.deep import AGENT_ROLE, FILE_ROLE, USER_ROLE, Deep   # noqa: E402
from agi.mind.mind import AGENT, FILE, USER, Mind   # noqa: E402
from agi.stream.config import TINY   # noqa: E402
from agi.stream.transformer.config import TOWER_TINY   # noqa: E402

FAILED = []
T0 = time.time()


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


# ---- заглушка сети: ответы настоящих сервисов --------------------------------------------
QUESTIONS = json.dumps({"items": [
    {"question_id": 1, "title": "Как &lt;прочитать&gt; файл?", "is_answered": True, "answer_count": 2,
     "body": "<p>Есть файл &quot;a.txt&quot;.</p><pre><code>f = open(&quot;a.txt&quot;)\n    print(f)</code></pre>"},
    {"question_id": 2, "title": "Без ответа", "is_answered": False, "answer_count": 0, "body": "<p>Вопрос</p>"},
    {"question_id": 3, "title": "Короткий ответ", "is_answered": True, "answer_count": 1, "body": "<p>Тело</p>"}],
    "quota_remaining": 120, "has_more": False})
ANSWERS = json.dumps({"items": [
    {"question_id": 1, "body": "<p>Через <code>open</code>.</p>", "score": 10, "is_accepted": False},
    {"question_id": 1, "is_accepted": True, "score": 5,
     "body": "<p>Взятый ответ: откройте файл и закройте его после чтения, иначе данные потеряются.</p>"},
    {"question_id": 3, "body": "<p>Да.</p>", "score": 1, "is_accepted": False}], "quota_remaining": 119})
THROTTLED = json.dumps({"error_id": 502, "error_message": "too many requests", "error_name": "throttled"})
Q = "?order=desc&sort=votes&site=%s&pagesize=100&page=1&filter=withbody"
_WIKI = {"query": {"pages": [
    {"title": "Белые ночи", "revisions": [{"slots": {"main": {"content": "''Тихо'' в городе. <poem>Ночь была светлая.</poem> " + "Текст главы. " * 200}}}]},
    {"title": "Оглавление", "revisions": [{"slots": {"main": {"content": "# [[Глава 1]]"}}}]}]}}
WIKISOURCE = json.dumps(_WIKI)


ROUTES = {
    "/w/api.php?action=query&format=json&formatversion=2&generator=random&grnnamespace=0&grnlimit=10&prop=revisions&rvprop=content&rvslots=main": (200, WIKISOURCE),
    "/2.3/questions" + (Q % "ru.stackoverflow"): (200, QUESTIONS),
    "/2.3/questions/1;3/answers?order=desc&sort=votes&site=ru.stackoverflow&pagesize=100&filter=withbody": (200, ANSWERS),
    "/2.3/questions" + (Q % "stackoverflow"): (200, THROTTLED),
}


class Handler(http.server.BaseHTTPRequestHandler):
    """Отдаёт заготовленные маршруты точным совпадением пути с запросом."""

    def do_GET(self) -> None:   # noqa: N802 — имя метода протокола
        status, body = ROUTES.get(self.path, (404, "нет маршрута"))
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args) -> None:
        pass


@contextlib.contextmanager
def fake_net():
    """Сеть подменена заглушкой: адреса книг и API смотрят на локальный сервер."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % server.server_address[1]
    keep = (S.BOOK_API, seekqa.API)
    S.BOOK_API, seekqa.API = base + "/w/api.php", base + "/2.3"
    try:
        yield base
    finally:
        S.BOOK_API, seekqa.API = keep
        server.shutdown()
        server.server_close()


class Stream:
    """Минимальный Поток: помнит, что услышал текстом, а что — школьной парой."""

    def __init__(self) -> None:
        self.texts, self.schools, self.tokens, self.dirty = [], [], 0, False

    def text(self, body: str) -> None:
        self.texts.append(body)

    def school(self, ask: str, reply: str) -> None:
        self.schools.append((ask, reply))


# ---- 1. HTML ------------------------------------------------------------------------------
def check_html() -> None:
    text = seekhtml.plain('<p>Есть файл &quot;a.txt&quot; &amp; ещё &lt;x&gt;.</p>'
                          '<pre><code>f = open(&quot;a.txt&quot;)\n    print(f)</code></pre>'
                          '<script>bad()</script><div>Конец<br>вторая строка</div>')
    ok("HTML: теги прочь, сущности раскрыты, скрипт выброшен",
       'Есть файл "a.txt" & ещё <x>.' in text and "Конец\nвторая строка" in text and "bad" not in text, text)
    ok("HTML: блок кода сохраняет переносы и отступы",
       "f = open(\"a.txt\")\n    print(f)" in text, "")
    ok("cut: короткий текст целиком", seekhtml.cut("Короткий. Текст.", 100) == "Короткий. Текст.", "")
    ok("cut: по границе предложения", seekhtml.cut("Первое предложение. Второе предложение. Третье.", 34) == "Первое предложение.",
       seekhtml.cut("Первое предложение. Второе предложение. Третье.", 34))
    ok("cut: без границы предложения — по слову", seekhtml.cut("слова без точек и знаков конца", 16) == "слова без точек", "")


# ---- 2. Диета -----------------------------------------------------------------------------
def check_diet() -> None:
    diet = seekdiet.Diet()
    names = [diet.next(lambda name: True) for _ in range(200)]
    for name, share in (("сеть", 38), ("книга", 28), ("вопросы", 19), ("код", 10), ("себя", 5)):
        got = names.count(name)
        ok("диета: «%s» — %d из 200 (задумано %d)" % (name, got, share * 2), abs(got - share * 2) <= 1)
    ok("диета: чередование ровное — первые шесть «сеть, книга, вопросы, сеть, код, книга»",
       names[:6] == ["сеть", "книга", "вопросы", "сеть", "код", "книга"], str(names[:6]))
    ok("диета: все пять источников за первые одиннадцать", set(names[:11]) == set(seekdiet.DIET), "")
    two = seekdiet.Diet({"книга": 28, "вопросы": 19})
    names = [two.next(lambda name: True) for _ in range(94)]
    ok("диета: два источника — 56 и 38 из 94 (пропорции между ними точные)",
       names.count("книга") == 56 and names.count("вопросы") == 38, str(names[:12]))
    back = seekdiet.Diet()
    alive = {"сеть": True, "код": False}
    first = [back.next(lambda name: alive.get(name, False)) for _ in range(10)]
    alive["код"] = True
    after = [back.next(lambda name: alive.get(name, False)) for _ in range(3)]
    ok("диета: пока источник недоступен — его нет; вернувшись, входит без скопления",
       first == ["сеть"] * 10 and after == ["сеть", "сеть", "код"], str(after))
    ok("диета: без доступных — None", back.next(lambda name: False) is None, "")
    ok("диета: доля источника", abs(seekdiet.Diet().share("книга") - 0.28) < 1e-9 and seekdiet.Diet().share("нет") == 0.0, "")


# ---- 3. Книги (Викисвитчина) ---------------------------------------------------------------
def check_books() -> None:
    with fake_net(), tempfile.TemporaryDirectory() as tmp:
        sk = Seeker(Stream(), Path(tmp) / "сеть", allow_net=True)
        got = sk._take("книга")
        ok("книги: страница Викисвитчины — «заголовок + чистый текст», разметка снята",
           got is not None and got[0].kind == "книга" and got[1] == 1
           and got[0].startswith("Белые ночи\nТихо в городе. Ночь была светлая. Текст главы.") and "<poem>" not in got[0],
           "" if got is None else got[0][:80])
        ok("книги: страница-оглавление короче BOOK_MIN пропущена, счётчик знаков книг растёт",
           got is not None and got[1] == 1 and sk.book_chars == len(got[0]) and sk.last_net, "")
        sk.allow_books = False
        ok("книги: выключенные — источник недоступен", not sk._alive("книга"), "")


# ---- 4. Живые диалоги ---------------------------------------------------------------------
def check_threads() -> None:
    pairs = seekqa.threads(json.loads(QUESTIONS)["items"], json.loads(ANSWERS)["items"])
    ok("диалоги: одна пара — безответный и короткий пропущены", len(pairs) == 1, str(len(pairs)))
    ask, reply = pairs[0] if pairs else ("", "")
    ok("диалоги: вопрос — заголовок и тело чистым текстом, код с отступом",
       ask == 'Как <прочитать> файл?\n\nЕсть файл "a.txt".\n\nf = open("a.txt")\n    print(f)', ask)
    ok("диалоги: взятый ответ прежде ответа с большим числом голосов",
       reply == "Взятый ответ: откройте файл и закройте его после чтения, иначе данные потеряются.", reply)
    ok("диалоги: текст порции — «Вопрос: … Ответ: …»",
       seekqa.portion(pairs) == "Вопрос: " + ask + "\nОтвет: " + reply, "")
    with fake_net():
        threads = seekqa.Threads()
        got = threads.next()
        ok("диалоги: страница через заглушку — два запроса (вопросы, ответы), квота записана",
           got == pairs and threads.quota == 119 and threads.count == 1, "квота %s" % threads.quota)
        ok("диалоги: следующий сайт — английский; «слишком много запросов» — пауза источника",
           threads.next() is None and not threads.alive() and "too many" in (threads.error or ""), threads.error or "")
        threads.pause_until = 0.0
        low = seekqa.Threads()
        saved = seekqa.QUOTA_FLOOR
        seekqa.QUOTA_FLOOR = 5000
        try:
            ok("диалоги: квота ниже порога — источник молчит до нового дня",
               low.next() is None and not low.alive() and "квота" in (low.error or ""), low.error or "")
        finally:
            seekqa.QUOTA_FLOOR = saved
        seekqa.API = "http://127.0.0.1:9/нет"
        gone = seekqa.Threads()
        ok("диалоги: сеть отказала — None и пауза", gone.next() is None and not gone.alive(), gone.error or "")


# ---- 5. Искатель --------------------------------------------------------------------------
def check_seeker() -> None:
    text = Portion("текст", "книга")
    ok("Portion: это строка (сравнение, длина, срез) с родом", text == "текст" and len(text) == 5 and text.kind == "книга"
       and text[:2] == "те" and Portion("а").kind == "сеть" and Portion("а").dialogues == (), "")
    with tempfile.TemporaryDirectory() as tmp, fake_net():
        stream = Stream()
        sk = Seeker(stream, Path(tmp) / "сеть", allow_net=True)
        sk._dump_portion = lambda: None                       # дампа в песочнице нет
        sk.fetch = lambda: (Portion("СТАТЬЯ ВИКИПЕДИИ. " * 50, "сеть"), 50)
        sk._fetch_api = lambda api, batch, minimum=0: (S._fetch_api(sk, api, batch, minimum))
        sk.own_rest = ["ДОК А", "ДОК Б", "ДОК В"]
        pace, S.PACE_NET = S.PACE_NET, 0.01
        try:
            sk.start()
            until = time.time() + 10
            while len(sk.ready) < 12 and time.time() < until:
                time.sleep(0.01)
        finally:
            S.PACE_NET = pace
            sk.stop()
        kinds = [one.kind for one in sk.ready[:12]]
        ok("искатель: нить добычи идёт по диете — сеть, вопросы, код и документация чередуются",
           kinds[0] == "сеть" and "вопросы" in kinds[:4] and "код" in kinds[:6], str(kinds))
        ok("искатель: за двенадцать порций дошла и документация о себе", "себя" in kinds, str(kinds))
        names = sorted(one.name for one in (Path(tmp) / "сеть").iterdir())
        ok("искатель: копии — «вопросыNNNN.txt» рядом с прежними",
           "вопросы0001.txt" in names and "код0001.txt" in names and "0000.txt" in names, str(names))
        got = []
        while sk.drain([got.append]):
            pass
        ok("искатель: drain — диалоговая порция Потоку школьной парой, прочие — текстом",
           stream.schools and len(stream.schools) == sum(len(one.dialogues) for one in got)
           and not any(one.dialogues for one in stream.texts) and len(got) >= 12,
           "школьных пар %d, текстов %d" % (len(stream.schools), len(stream.texts)))
        ok("искатель: потребители получили каждую порцию, диалоговую — с парами",
           any(len(one.dialogues) == 1 for one in got) and all(isinstance(one, Portion) for one in got), "")
    with tempfile.TemporaryDirectory() as tmp:
        sk = Seeker(Stream(), Path(tmp) / "сеть", allow_net=False)
        sk.own_rest = ["ДОК А", "ДОК Б"]
        kinds = [got[0].kind if got else None for got in (sk._portion() for _ in range(4))]
        ok("искатель: без сети остаются документация о себе (и код), затем — ждать",
           kinds[:2] == ["себя", "себя"] and kinds[2] in ("код", None), str(kinds))


# ---- 6. Ум --------------------------------------------------------------------------------
def check_mind() -> None:
    mind = Mind()
    mind.deep = Deep(mind.deep.lex, TOWER_TINY)
    mind.hear_items(mind_text.tokens("как открыть файл?"), USER, remember=False, bulk=True)
    mind.hear_items(mind_text.tokens("откройте файл командой open."), AGENT, remember=False, bulk=True)
    mind.hear_items(mind_text.tokens("просто текст файла"), FILE, bulk=True)
    heard = set(mind.deep.ring)
    rows = mind.deep._rows
    ok("ум: громоздкий вопрос услышан под знаком человека", rows.get(USER_ROLE) in heard, "")
    ok("ум: громоздкий ответ услышан под знаком Агни", rows.get(AGENT_ROLE) in heard, "")
    ok("ум: громоздкий файл — по-прежнему под знаком файла", rows.get(FILE_ROLE) in heard, "")
    state = type("State", (), {})()
    state.mind = mind
    before = mind.material
    heard_items = voice.dialogue([("вопрос один?", "ответ один."), ("вопрос два?", "ответ два.")], state)
    ok("голос ума: dialogue слушает пары по ролям и считает опыт",
       heard_items > 0 and mind.material == before + heard_items, "%d предметов" % heard_items)
    more = mind.material
    voice.material(Portion("Вопрос: а?\nОтвет: б.", "вопросы", [("а?", "б.")]), state)
    ok("голос ума: material узнаёт диалоговую порцию и слушает её по ролям (счёт опыта растёт)",
       mind.material > more, "")
    ok("голос ума: dialogue не пишет чужой разговор в эпизоды", len(mind.episodes.rows) == 0, str(len(mind.episodes.rows)))


def main() -> int:
    check_html()
    check_diet()
    check_books()
    check_threads()
    check_seeker()
    check_mind()
    print("stage561_check: %s (%.1f с)" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED),
                                            time.time() - T0))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all

if __name__ == "__main__":
    sys.exit(main())
