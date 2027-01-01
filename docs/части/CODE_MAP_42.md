## Карточки кода 42 — САМОШКОЛА (этап 526, сессия 305)

Во сне обучаемая модель (Башня) тренируется отвечать на вопросы по своим знаниям; рукописный
учитель сверяет ответ дословно; ошибка — синхронный урок; доказанный ответ даёт модели голос.
Архитектура — docs/Поток.md, раздел 6з; факты — CHANGELOG 0.510.0.

### agi/core/selfschool.py — самошкола

- `SelfSchool.answer(question, state)` — вход: вопрос, состояние; выход: ответ учителя (строка) или None (учитель не знает — урока нет); функция: эталон для сверки (mind.think_with_source), кэш с пересчётом через REFRESH шагов.
- `SelfSchool.questions(state)` — вход: состояние; выход: список вопросов (school.questions — «что такое X?» по определениям памяти); функция: вопросы самошколы; при смене числа вопросов кэш сбрасывается.
- `SelfSchool.judge(proposal, teacher)` — вход: проба модели (слова, вероятности, был конец) или None, ответ учителя; выход: True / False / None; функция: дословная сверка слов с ответом или его ядром (текст до скобки); None — пробы не было.
- `SelfSchool.pick(questions, want)` — вход: вопросы, сколько; выход: отобранные вопросы; функция: приоритет учебного прогресса — неспрошенные, затем слабейшие (меньше доля зачётов), доля KEEP случайных.
- `SelfSchool.step(state, budget=SECONDS)` — вход: состояние, бюджет секунд; выход: число уроков; функция: один шаг самошколы (крючок сна): до PER_STEP вопросов — проба -> зачёт или урок (`stream.practice`); дословный ответ — доказательство (`_prove`).
- `SelfSchool._prove(state, question, tokens, teacher)` — вход: состояние, вопрос, слова пробы, ответ учителя; выход: ничего; функция: запись исхода «удачен» пары (streamtalk._note, рука бандита None) один раз на вопрос.
- `SelfSchool.line()` — вход: ничего; выход: строка «статуса»; функция: вопросы, верно своим голосом (доля), доказано, уроки, шаги.

- `SelfSchool.harvest(state, budget=HARVEST_SECONDS)` — вход: состояние, бюджет секунд; выход: число вопросов, добавленных в пул; функция (этап 527): не разобранные предложения `stream.episodes` -> `_forms` -> вопрос принят, если `answer` не None и `missing(answer, слово)`; вопросные предложения человека пропускаются; разобранное — в `done` (потолок DONE_MAX).
- `SelfSchool._forms(state, ids, words)` — вход: состояние, номера слов предложения, слова; выход: [(вопрос, пропущенное слово)]; функция: для каждого значимого слова (bindkeys.is_word) — вопросные слова `_asks` в формах FORMS.
- `SelfSchool._asks(state, head)` — вход: состояние, номера слов перед пропуском; выход: до ASK_TOP вопросных слов; функция: ранжирование roleparse.QUESTION_WORDS по правдоподобию `stream.step_scores` модели; опыта нет — пусто.
- `SelfSchool.missing(answer, word)` — вход: ответ учителя, пропущенное слово; выход: да/нет; функция: все значимые слова ответа той же основы (bindkeys.key), что слово.
- `SelfSchool.questions(state)` — изменение: определения памяти + пул `self.pool` (из услышанного).

### agi/stream/practicemix.py — практика

- `Stream.practice(user_text, agent_text)` — вход: фраза, ответ; выход: число шагнутых окон; функция: `school` (счёт, веса, история, связи) + синхронный шаг Башни в окне голоса (`_tower_live(answer_ids, live=False, lead=context(фраза, wide=True))`); счётчик `tpractice_steps`.

### agi/stream/towermix.py — живой шаг с параметрами

- `_tower_live(ids, live=True, lead=None)` — изменение: `live=False` не считает шаг в меру диалога (`tlive_steps`); `lead` задаёт контекст окна вместо конца history (самошкола — окно голоса).

- `SelfSchool.knows(question)` — вход: вопрос; выход: да/нет; функция (этап 529): вопрос самошколы — учитель на него отвечает (кэш).
- `voicepolicy.choose / speak` — изменение (этап 529): на фразе, где учитель ответил (`selfschool.answer(phrase, state) is not None`), голос модели, отличный от ответа учителя, звучит лишь с судимой парой: choose гасит его до правила превосходства, speak не пробует; состояния без `selfschool` — прежние правила.
- `SelfSchool._refute(state, question, proposal, teacher)` — вход: состояние, вопрос, проба модели, ответ учителя; выход: ничего; функция (этап 528): проба уверена (apprentice.sure с EXPLORE_FLOOR) и потолок REFUTE_MAX не достигнут -> `streamtalk._note(вопрос, текст пробы, ответ учителя, «неудачен», count=False)`; `refuted` +1.
- `SelfSchool.step` — изменение: при вердикте False зовёт `_refute`.
- `streamtalk.StreamTalk._note(…, count=True)` — изменение: count=False — доказательство самошколы: пара судима (`judged`), исходы диалога (good/bad) не считаются, бандит не тронут.
- `streamtalk.StreamTalk._value` — изменение: заслон «нет опыта» — по good, bad ИЛИ judged (доказательство судит пару без живых исходов).

### agi/core/voicepolicy.py — доказанный дословный ответ

- `speak(…)` — изменение: дословный ответ модели отбрасывается только без доказательств (пара не судима); судимая пара (доказано в самошколе или реакцией человека) — голос модели, в причине «как учитель; ».

### agi/core/state.py, agi/console/status.py — проводка

- `AppState._sleep_hook()` — вход: ничего; выход: ничего; функция: крючок шага сна — `seeker.drain()`, затем `selfschool.step(self)` (авария самошколы сон не рвёт).
- `AppState.selfschool` — SelfSchool состояния (создаётся в __init__, импорт локальный — мышление знает AppState).
- «статус» — строка «— самошкола: …» после строки связей (когда самошкола делала шаги).

## Карточки кода 42 (продолжение) — МОЗГ ВЕДЁТ (этап 550, сессия 313)

Голос Башни заземлён (знание программы — в контекст голоса), порог голоса выучен
исходами оборотов, шаги учёбы оборота/школы/самошколы идут с теми же фактами впереди;
паузы фона — с потолком (диалог не замирает). Факты — CHANGELOG 0.535.0.

### agi/core/grounding.py — заземление: знание программы по теме фразы в контекст голоса

- `Grounding(memory, episodes, vocab)` — вход: память фактов, эпизоды ума, словарь потока; выход: индекс «ключ основы → строки» (вид, текст, ответ), перестраивается сам по версии памяти и числу эпизодов; функция: находить знание по словам фразы без словарей. Служебные слова — не темы, выучено из опыта: слово в большей половине строк знания (строк ≥ 4) либо среди 200 частых слов словаря (Vocab.common_floor); `related(phrase, слова ответа, state)` — ответ обязан касаться найденного знания (общее слово по основе) иначе голос пуст.
- `Grounding.lines(phrase)` — вход: фраза; выход: до LINES=6 строк (факт памяти / пара «вопрос → ответ» эпизода), по убыванию числа слов фразы (сходство по основе — stems.alike).
- `ids(phrase, state)` — вход: фраза, состояние; выход: номера токенов `<ф> факты` + обороты пар, ≤ TOKENS=48; `facts(phrase, state)` — только факты (`<ф> …`, без концов реплики — для школы); `context(phrase, state, limit)` — заземление + память разговора + `<п> фраза <к> <а>` (окно limit).
- `grounding(state)` / `hits(state)` — одно заземление на состояние; счёт фраз с заземлением (мера).

### agi/core/brainvoice.py — порог голоса мозга, выученный исходами

- `BrainVoice(path=None)` — ОЗУ или data/brainvoice.json; `floor` (старт FLOOR_START 0,45, границы 0,05–0,90), `tried`, `won`, `spoken`.
- `sure(probs)` — вход: вероятности слов продолжения; выход: каждое слово после первого ≥ floor; функция — воротá голоса вместо рукописного 0,55.
- `note(won)` — вход: исход оборота руки «башня»; неудача: floor × UP 1,25, удача: × DOWN 0,9; `spoke()` — счёт голоса; `line()` — строка «статуса»; `line(state)` — она же + тревоги фона («ВНИМАНИЕ, поток/ум: …»); `floor_of(state)` — порог состояния или None (проверки без склада — прежний порог).

### agi/core/apprentice.py — голос Башни

- `tower_propose(phrase, state)` — контекст → `grounding.context` (факты + пары + разговор + фраза); эхо слов фразы голосом не бывает; ответ, не касающийся знания о теме («Агни.»), — не голос (этап 550).

### agi/stream/tokens.py — частые слова опыта

- `Vocab.frequency(word)` — счёт активного слова в потоке (0 — нет); `Vocab.common_floor(top=200)` — счёт top-го по частоте слова (малый словарь — верхняя восьмёрка, меньше 16 слов — 0), кэш по размеру таблицы; нужны заземлению, чтобы «это» темой не бывало.
- `tower_voice(state, proposal, explore)` — порог: `state.brainvoice.sure` (выученный), explore/без склада — прежние EXPLORE_FLOOR/SURE_FLOOR; `brain.spoke()` при звуке.

### agi/core/streamtalk.py — исходы → порог

- `StreamTalk.brain` (None — проверкам достаточно); `StreamTalk._note(..., arm)` — рука «башня» и счёт исходов → `brain.note(outcome == GOOD)`.

### agi/stream/stream.py, towermix.py, practicemix.py — учёба с заземлением

- `Stream.turn(user_text, agent_text, ground=None)` — шаг Башни окном «<ф> факты … разговор, вопрос, ответ»; `Stream.school(user_text, agent_text, ground=None)` — школьная пара с фактами впереди (в истории и в окнах сна).
- `TowerMix._tower_live(ids, live, lead, ground)` — ground встаёт в контекст ВПЕРЕДИ оборота (после истории), обрезка по ctx.
- `Stream.practice(user_text, agent_text, ground=None)` — самошкола: lead = факты + контекст голоса.

### agi/core/school.py, selfschool.py, streammind.py — провода заземления

- `school.lesson(state)` — `stream.school(question, answer, ground=grounding.facts(question, state))`.
- `SelfSchool.step(state, budget)` — `stream.practice(question, teacher, ground=grounding.facts(...))`.
- `streammind.learn_turn(user_text, reply_text, state)` — `stream.turn(..., ground=grounding.facts(user_text, state))`.

### agi/stream/background.py, agi/mind/deepsleep.py — потолок паузы

- `PAUSE_SECONDS = 60` (пауза), `STOP_SECONDS = 15` (прощание): `Background.pause/stop`, `Sleeper.pause/stop` ждут конец шага с потолком; застрявший шаг → `_stuck(where)`: `error` с причиной, `_stop` поставлен (фон выключен до конца встречи), диалог не замирает. `Background.paused` (пауза запрошена) — `Stream.replay_step` видит его ДО тяжёлых взглядов и возвращается рано (0,03 с вместо 2–5 с); hook корма в паузу не идёт.

- `TowerPool.close` — сначала `poll()` (этап 550): круг в полёте собирается, иначе работник, ждущий читателя своих 28 МБ, висит в send и прощание ждёт его.

### agi/stream/subwords.py — куски подслов: escape (живая находка)

- `Subwords._chars` — знак «~» сам кодируется escape (`~` + 6 цифр), иначе читался как начало кода; `_split` — блоки escape заморожены: слияния (выученные на других словах) их не рвут; `words` — читает только односимвольные hex-куски, рваный блок (старые данные) — знак «~» как есть без аварии.

### agi/core/state.py, agi/system/paths.py, agi/console/status.py — проводка

- `AppState.brainvoice = BrainVoice(path=paths.brainvoice_path())`; `state.streamtalk.brain = state.brainvoice`; `paths.brainvoice_path()` → data/brainvoice.json; «статус»: строка `brainvoice.line(state)` после строки ученика.
- Проверки: tools/stage550_check.py (35); замер: scripts/probe550_ground.py. Урок методики — раздел 7 (4 строки набивки словаря тестовой модели).
