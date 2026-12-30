# Карта кода — часть 29

(открыта этапом 475 — карта получает новый пакет agi/stream и швы
Потока; шапка карты — docs/CODE_MAP.md, список частей — docs/README.md,
склейка навигатором «(продолжение — …)» в конце каждой части.
Архитектура и правила — docs/Поток.md.)

## Этап 475 — Поток: единая предсказывающая модель (0.460.0; сессия 266)

Коренной разбор: мышление — 44 рукописные ветви, каждая со своей формой
речи; обучаемые субстраты малы и учатся каждая своему; рост «одна форма
за сессию». Лечение: один ученик на весь опыт — маленький трансформер
чистого Python, учащийся предсказывать следующий токен потока
(текст, реплики, ответы; далее — восприятие и события).

Новый пакет `agi/stream/` (импорты только вниз: ничего из core/console):

| Кирпичик | Вход | Выход | Функция |
|---|---|---|---|
| `config.py` — `Config`, `DEFAULT`, `TINY` | — | именованные числа | размеры модели и лимиты обучения (полная и малая) |
| `tokens.py` — `tokenize` | текст | список слов/знаков | слова и одиночные знаки в нижнем регистре |
| `tokens.py` — `Vocab.id_of` | слово | номер | новый номер до предела словаря, дальше корзина |
| `tokens.py` — `Vocab.encode` | текст | номера | текст → номера без учёта |
| `tokens.py` — `Vocab.word_of` | номер | слово/None | обратное чтение (корзина — None) |
| `tokens.py` — `Vocab.count` | номера | — | счётчики встреч, веса частот, подъём таблицы |
| `tokens.py` — `Vocab.table`, `weight_of` | — | таблица / q | сэмплирование частот (счёт^0.75) |
| `linalg.py` — `matvec`, `rmatvec`, `colsvec`, `outer_add` | матрица, вектор | вектор | произведения и накопление градиента |
| `linalg.py` — `rmsnorm`, `rmsnorm_back`, `rmsnorm_gain` | x, g | y / dx / dg | норма и её обратный ход |
| `linalg.py` — `softmax`, `quick_gelu(_grad)`, `sigmoid` | числа | числа | распределение и нелинейность |
| `grads.py` — `Param` | форма, масштаб, rng | w, g, m, v, cols | плотный параметр |
| `grads.py` — `Emb` | строки, ширина | строки вложения | растущее вложение, ленивые градиенты |
| `grads.py` — `Adam.zero/norm/update` | параметры | — | обнуление, норма, шаг Адама с клипингом |
| `block.py` — `Block.forward` | x, кэш K/V | x2, состояние | позиция слоя вперёд |
| `block.py` — `Block.backward` | состояние, dOut, кэш, dK, dV, t | dx | позиция слоя назад (BPTT по окну) |
| `model.py` — `Net.run` | номера, кэш, позиции | скрытые, кэши, состояния | проход сети |
| `model.py` — `Net.logits` | скрытое | оценки | головка = вложение |
| `model.py` — `Net.generate` | контекст, лимит | номера, вероятности, конец | жадное порождение |
| `train.py` — `sample_negatives` | словарь, цель, k | номера, q | сэмплы из частот |
| `train.py` — `window_grads` | сеть, окно, словарь | потеря | сэмплированный softmax, градиенты в параметрах |
| `train.py` — `train_window` | окно | потеря | шаг Адама |
| `store.py` — `save`, `load`, `weights_of/into` | папка | — | json + сжатый float32 |
| `stream.py` — `Stream.turn` | реплика, ответ | потеря | услышать оборот, шаг обучения |
| `stream.py` — `Stream.text` | материал | потери | окна файла, шаг на каждое |
| `stream.py` — `Stream.context`, `forecast` | фраза | контекст; номера, вероятности, конец | вопрос модели |
| `stream.py` — `Stream.consolidate` | обороты журнала, бюджет | число шагов | учёба старта полными окнами |
| `stream.py` — `Stream.save/flush/load` | — | — | переживание перезапуска |
| `stream.py` — `profile`, `turns_of` | ram / строки журнала | Config / обороты | выбор модели; разбор журнала |

Швы ядра и консоли:

| Кирпичик | Вход | Выход | Функция |
|---|---|---|---|
| `agi/core/streammind.py` — `learn_turn` | реплика, ответ, state | — | шов учёбы оборота (живой путь и проверки — одна точка) |
| `agi/core/streammind.py` — `startup`, `farewell` | state | число шагов / — | консолидация журнала при старте; запись на диск |
| `agi/core/streammind.py` — `reply` | фраза, state | ответ/None | ветвь «поток»: предсказание с воротами честности |
| `agi/core/streammind.py` — `speak` | слова | текст | знаки прилипают к слову |
| `agi/core/checks_stream.py` — `run_self_checks` | — | [Check] | самопроверка «статус»: модель учится |
| `agi/core/state.py` — `AppState.stream` | — | Stream | полная модель пользователю, малая — проверкам |
| `agi/console/repl.py` — `turn` | реплика | ответ | + шов потока в конце оборота |
| `agi/core/journal.py` — `Journal.turns` | — | обороты | обороты файла журнала |
| `agi/core/skillreg.py` — `BRANCHES` | — | — | ветвь «поток» последняя (44 → 45) |
| `agi/core/skillbranch.py` — `_stream_branch` | фраза, state | ответ/None | обёртка ветви |
| `agi/core/answerkind.py` — `no_answer`, `kind` | причина | bool / вид | «поток»: предсказание не закрывает зону |
| `agi/console/status.py` — `cmd_status` | state | текст | строка потока |
| `agi/main.py` — `run` | — | — | консолидация при старте, запись при прощании |
| `tools/stage475_check.py`, `tools/streamlab.py` | — | — | проверки и лаборатория обучения |
| `agi/stream/background.py` — `Background.resume/pause/stop`, `stopping` | поток опыта | фоновые шаги / флаг прощания | учёба в паузах диалога; pause ждёт конца шага; stop ждёт конца шага (рана 487: ждал 5 с и писал модель, пока фон учил — этап 488); stopping — прощание: тяжёлую учёбу не начинать |
| `agi/stream/stream.py` — `replay_step`, `_remember` | история опыта | потеря / — | случайное окно истории → шаг; потолок 65 536 токенов; ушедшие — в резервуар репетиции (этап 488, rehearsemix) |
| `agi/stream/stream.py` — `history`, `background_steps`, `background` | — | — | корм фона, счётчик, рабочий поток |
| `agi/core/streammind.py` — `background_resume`, `background_pause` | state | — | шовы пауз диалога (repl.run) |
| `agi/stream/binary.py` — `popcount`, `pack(_rows/_cols)`, `dot_packed`, `matvec` | числа / целые | целые / суммы знаков | двоичная арифметика (кирпич, в сеть не встроен) |
| `agi/console/repl.py` — `run` | — | — | resume до чтения строки, pause после |
| `tools/stage476_check.py`, `scripts/bench476_*.py`, `scripts/этап476_порядок.py` | — | — | проверки, замеры, наведение порядка |

(продолжение — docs/части/CODE_MAP_30.md)
