# Карта кода — часть 38

(открыта этапом 497 — МНОГОЯДЕРНЫЙ СОН ВНИМАНИЯ. Шапка карты — docs/CODE_MAP.md,
список частей — docs/README.md. Архитектура и замеры — docs/части/Поток_3.md,
раздел 6т. Импорты только вниз: motor/attnpool → motor/attn, motor/attnstore;
attnmix → motor/attnpool (шов — часть 36, карточки attnmix обновлены здесь же).)

## Этап 497 — Многоядерный сон Внимания (0.482.0; сессия 287)

### agi/stream/motor/attnpool.py — работники-процессы сна

- Константы: `POOL_TOKENS` (256 токенов на работника за круг), `WORKERS_MAX` (4), `SHARE_MOMENTS` (True — передавать и усреднять моменты Адама), `PARTICIPANTS` (True — строки E и U усреднять только по коснувшимся), `MERGE` ("mean"; "sum" — опыт).

- `auto_workers()` — вход: ничего; выход: число работников; функция: все ядра процессора, кроме одного (главный процесс), но не больше `WORKERS_MAX` (4).
- `mean_into(dst, parts, touches, mode)` — вход: сеть, части работников (по массивам attnstore.ARRAYS), по работнику строки E и U, которых коснулся круг (или None), режим; выход: число слагаемых; функция: среднее арифметическое частей (ядра Мотора addv/mulv; режим "sum" — опыт, хуже), затем `_merge_rows` — строки вложений и выхода усредняются только по коснувшимся работникам (PARTICIPANTS).
- `_merge_rows(a, parts, touches, rows, rowlen, addv, mulv)` — вход: массив (области веса, m, v — каждая rows × rowlen), части работников, строки-участники, размеры; выход: ничего; функция: для строк, которых коснулось меньше всех работников, — среднее по коснувшимся (лечение штрафа разделения данных).
- `_layout(m)` / `_put(m, buf, layout)` / `_get(m, buf, layout)` — вход: сеть; буфер общей памяти и раскладка (смещение, длина передаваемой части каждого массива); выход: раскладка / ничего; функция: состояние сети <-> общая память копированием памяти (`SHARE_MOMENTS` — весь массив: веса и моменты Адама подряд; иначе — только веса, `PARTS` = 3).
- `_Shared(size, path)` — вход: размер байтов и путь (пустой — создать файл во временной папке); выход: объект с буфером `buf` и путём; функция: общая память круга — файл, отображённый в память (mmap); `close(remove)` — закрыть и (главный) удалить файл. Не multiprocessing.shared_memory: потолок /dev/shm в контейнерах 64 МБ, запись сверх — SIGBUS.
- `_worker(conn, model, paths)` — вход: конец канала, сеть (fork — унаследована) или (строки, конфигурация) (spawn — строится здесь), пути общей памяти или None (части — сообщением); выход: ничего (отвечает в канал); функция: тело работника — получить круг, подставить состояние главного, учить на своём куске обычными шагами `Attn.step` (собирая строки E и U, которых коснулся круг: `Attn.wctx`, `Attn.cands`), вернуть состояние и эти строки; авария шага — («error», текст), работник жив; авария связи — («crash», текст).
- `AttnPool(attn, workers)` — вход: сеть и число работников; выход: пул; функция: блоки общей памяти (weights главного + ответ каждому; запись всего блока сразу — нет места: веса пойдут сообщением) и процессы (Linux — fork, иначе — spawn) с каналом каждому.
- `AttnPool.busy()` / `alive()` / `live()` / `elapsed()` — вход: ничего; выход: признак круга в полёте / наличие живых / число живых / секунд с раздачи круга; функция: состояние круга.
- `AttnPool.dispatch(attn, jobs, counts, gen, seed)` — вход: сеть, куски [(строки окна, замер?)], частоты и их поколение, зерно; выход: число взявших круг; функция: раздать веса и куски (частоты — только при смене поколения), не ожидая.
- `AttnPool.poll()` — вход: ничего; выход: None (круг идёт) или результаты по работникам (словарь weights/t/before/pid/touch либо None); функция: собрать готовые ответы (часть — копией из общей памяти работника); павший, аварийный или зависший работник — None (текст аварии — в `errors`), круг не рвётся.
- `AttnPool.close()` — вход: ничего; выход: ничего; функция: попросить остановиться, освободить каналы от ждущих отправок, дождаться выхода (иначе прекратить).

### agi/stream/attnmix.py — дополнения шва (этап 497)

- `AttnMix.attn_wake()` — вход: ничего (только ГЛАВНАЯ нить); выход: `_attn_pool`; функция: создать работников сна по config.attn_workers (-1 — по числу ядер, 0 — одна нить, k — k работников); авария создания — сон остаётся в одной нити.
- `AttnMix.attn_sleep_end()` — вход: ничего; выход: ничего; функция: прощание — закрыть работников до записи модели.
- `AttnMix._attn_merge(pool, done, loss_count, loss_weights)` — вход: пул, результаты круга, потери счёта и весов; выход: ничего (меняет attn, aretention, ashare, atokens, aspeed); функция: среднее состояния работников → модель (строки E и U — по коснувшимся работникам); потеря первого круга → доля в смеси; живая скорость.
- `AttnMix._attn_sleep_pool(pool, loss_count, loss_weights)` — вход: пул и потери; выход: ничего; функция: собрать готовый круг, раздать следующий — каждому живому работнику кусок истории от курсора (256 токенов + окно), без ожидания.
- `AttnMix._attn_feed()` — теперь считает поколение частот `_attn_feedgen` (работники получают частоты только при его смене).
- `AttnMix._attn_line()` — строка состояния называет число работников сна и их скорость (т/с).

### agi/stream/background.py — дополнения (этап 497)

- `Background.resume()` — перед первым запуском зовёт `stream.attn_wake` (если есть): работники сна рождаются в главной нити.
- `Background.stop()` — после остановки нити зовёт `stream.attn_sleep_end`: работники закрыты до записи модели.

### agi/stream/config.py — дополнение (этап 497)

- `Config.attn_workers` — вход: ничего; выход: -1 (по числу ядер) | 0 (одна нить) | k; функция: режим многоядерного сна Внимания; TINY — 0 (проверки мастерской процессов не порождают).

## Этап 499 — честная цель, правило на масштабе, шов башни (0.484.0; сессия 289)

### agi/stream/towermix.py — примесь фасада: башня в живом Потоке

- `TowerMix._tower_init()` — вход: config, частоты словаря (`_motor_priors`); выход: —; функция: создать башню `Tower(vocab_max + 1, config.tower, priors)`, обнулить долю, курсор, круги, скорость.
- `_tower_rows(ids)` — вход: номера токенов; выход: array('q') строк (корзина редких — одна строка «редкое»); функция: тот же маппинг строк, что у Мотора.
- `_tower_sleep(loss_count, loss_weights)` — вход: потеря счёта и весов на окне сна; выход: —; функция: шаг сна башни — с долей `rehearse_share` блок из резервуара репетиции (loss до → step → loss после → `rehearse.note`, приоритет по прогрессу), иначе окно истории ctx + 1 от своего курсора (на первом круге замер до учёбы → `_learn_tshare`); обновляет ttokens, tspeed, dirty.
- `_learn_tshare(tloss, other)` — вход: потеря башни и лучший из соперников; выход: —; функция: доля в смеси сигмоидой разности потерь (EMA).
- `_tower_view(ctx, syms)` — вход: контекст, кандидаты; выход: {номер: вероятность}; функция: `tower.probs_last` для следующего токена после ctx.
- `_tower_line()`, `_tower_save()`, `_tower_load()` — строка «статуса»; файл stream.tower (чужой размер — новая; та же сеть по store.same_shape — веса, моменты и счётчик прежние, правило — действующее, этап 508).

### Изменённые карточки

- agi/stream/transformer/model.py `Tower.loss(ids)`: ids — 2…ctx + 1 токенов, цель позиции t — ids[t + 1] (этап 499); `Tower._kernels`: вложения — adam_rows (этап 508).
- agi/stream/transformer/backward.py `_alpha()` → (шаг Адама, ε, шаг расписания): косинус по кругам с рестартом; `apply(alpha, eps, sched, embed=None)`: распад AdamW через `mulv` (этап 508 — только W* и E; embed — (строки, градиенты) накопления); этап 508: `_alpha` — anneal > 0: множитель √(anneal/t) без рестартов; `step_many(windows)` → средняя потеря окон до шага, градиент шага — среднее по окнам.
- agi/stream/towerpool.py `TowerPool.dispatch(weights, jobs, slots, steps)`: steps — счётчик шагов главного, с которым работник продолжает расписание шага (этап 508; `_worker` ставит tw.t = steps).
- agi/stream/transformer/config.py: поля decay, cycle, lr_floor, anneal, every; TOWER_LIVE (d=128 × 4, decay 0, anneal 2000 (спад шага √(2000/t), без рестартов)).
- agi/stream/config.py: `Config.tower` (TOWER_LIVE; в TINY — TOWER_TINY).
- agi/stream/stream.py: `_tower_init` в конструкторе, `_tower_sleep` в replay_step, `_tower_view` в forecast.
- agi/stream/persist.py: поля tshare/tcursor/tepochs/tretention/ttokens в stream.json, `_tower_save/_tower_load`.
- agi/stream/viewlines.py: TowerMix в основаниях, `_tower_line` в статусе.
- agi/stream/motor/attnk.py `_m_bwd`, attnref.py `r_attn_bwd`: ds умножается на scale (константа «scale»).
- tools/stage499_check.py (13 проверок), tools/stage498_check.py (отрицательный контроль, честное связывание), tools/stage495_check.py (эталон с масштабом), scripts/bench498_tower.py (--decay, --cycle; окна ctx + 1).

### agi/stream/towerpool.py — многоядерный сон башни (этап 499)

- `auto_workers()` — вход: ничего; выход: число работников; функция: все ядра, кроме одного, но ≤ WORKERS_MAX (8) и ≥ 1.
- `_worker(conn, rows, cfg)` — вход: канал, размер словаря, конфиг; выход: —; функция: тело процесса — построить свою башню, круг «получить веса → учить на своих окнах → вернуть веса» (потеря до/после по 4 окнам).
- `mean_into(tower, parts, addv, mulv)` — вход: башня, словари весов работников, ядра; выход: число частей; функция: среднее (веса, m, v) в tower.p ядрами Мотора.
- `TowerPool(rows, cfg, workers)` — `dispatch(weights, jobs)` раздать окна живым работникам; `poll()` — None (круг идёт) или результаты; `busy()`, `live()`, `elapsed()`; `close()` — остановить работников.
- Швы: towermix.py `tower_wake` / `tower_sleep_end` / `_tower_pool_turn` / `_tower_merge`; background.py зовёт их из resume/stop; config.py `tower_workers`; `_tower_sleep` при живом пуле работает через него.

## Этап 500 — ядра «записанными блоками» (0.485.0; сессия 290)

### agi/stream/motor/gemm.py — быстрые блочные ядра (AVX2+FMA, 16 регистров YMM)

- `gemm_nt(m, cols)` — вход: Machine, ширина строки; выход: ядро (W, X, Y, rows, blocks, panel): Y[j][r] = Σ_i W[r][i]·X[j][i] по r < panel.
- `gemm_tn(m, cols)` — ядро (W, A, Y, rows, blocks, panel): Y[j][i] += Σ_r A[j][r]·W[r][i] по r < panel.
- `gemm_ru(m, cols)` — ядро (W, A, X, rows, blocks, panel): W[r][i] += Σ_j A[j][r]·X[j][i] по r < panel.
- `_nt_body/_tn_body/_ru_body` — тела регистровых блоков (R × J накопителей); `_panels(cols, chunks)` — разбиение строки на панели векторов (хвост в 4 числа — L = 0).
- `_vex/_mem/_ld/_st/_fma/_bc/_rr/_hsum` — команды VEX для регистров 0–15; `_push/_pop` — сохранение YMM6–YMM15 через стек; `_jz/_to/_test/_and/_bit/_addmem` — целые команды и переходы.
- `block_matvec/block_rmatvec/block_rank1(m, cols, budget)` — фабрики с теми же аргументами (…, rows, blocks): обёртка делит матрицу на панели по budget байт (`_Off` — массив со сдвигом без копирования).
- `selftest(m)` — сверка с ref.r_block_* (два бюджета панели); `upgrade(k, m)` — поставить ядра в объект ядер Мотора, если самопроверка чиста.
- agi/stream/motor/gemmvex.py — кирпич кодирования: `_vex` (регистры 0–15), `_mem/_ld/_st/_fma/_bc/_rr/_zero/_hsum`, `_st64/_jz/_to/_test/_and/_bit/_addmem`, `_push/_pop` (YMM6–YMM15 через стек), `_panels`, константы карманов.
- agi/stream/transformer/view.py `View`: адрес (`buffer_info`) считается один раз при рождении — этап 500.
- agi/stream/transformer/model.py `Tower._views()`: виды ядра внимания всех позиций окна (`vf` — прямой ход, `vb` — обратный); читают `_forward_core` и `backward.backward` (раньше 2048 видов строились на каждом шаге).
- Швы: avx.py `upgrade` зовёт gemm.upgrade прежде старых AVX2-ядер; jit.py `Asm.sub64`; tools/stage500_check.py (11 проверок).

## Этап 501 — живой опыт Башни (0.486.0; сессия 291)

### agi/stream/towermix.py — состав круга сна Башни (одно правило для нити и работников)

- `_tower_windows(lead, win)` — вход: блок репетиции; выход: список окон по ctx целей; функция: блок целиком окнами — каждый токен блока цель ровно раз.
- `_tower_fresh(want)` — вход: число окон; выход: [(окно, None)]; функция: свежие окна первого прохода; курсор `tcursor` вперёд без круга (проход окончен — пусто).
- `_tower_recall(need)` — вход: число окон; выход: [(окно, слот)]; функция: репетиция блоков `trehearse` по приоритету, в круге блок не повторяется сверх своих окон.
- `_tower_lap(need)` — вход: число окон; выход: [(окно, LAP)]; функция: слепой круг курсором `tlap` — лишь остаток мощности (счётчик `tepochs`).
- `_tower_jobs(want)` — вход: число окон; выход: (окна по работникам, слоты по окнам); функция: порядок «свежие → репетиция → слепой круг», раздача по POOL_TOKENS // ctx окон на работника.
- `_tower_sleep` — шаг одной нити: одно окно состава; потеря до шага — даром из `step`; репетиция — `trehearse.note`.
- `_tower_pool_turn` / `_tower_merge` — раздача со слотами; сбор: среднее весов, шаги круга (`pool.steps` — длина длиннейшего списка), проба до учёбы → `tretention`/`tshare`, прогресс блоков → `trehearse.note`.
- `_tower_line` — строка «статуса» называет резервуар (блоки, репетиции).

### agi/stream/towerpool.py — слоты окон в протоколе работников
- `_worker`: `("run", веса, окна, слоты)`; слот None — свежее (проба до учёбы по первым 4), LAP — слепой круг, число — блок репетиции → `("done", веса, before, None, progress)`; progress — (слот, потеря до шага средняя по окнам блока, потеря после круга на блок).
- `TowerPool.dispatch(weights, jobs, slots=None)` — слоты всегда список (нет — все окна свежие); `steps` = длина длиннейшего списка окон.

### agi/stream/rehearsemix.py — два резервуара; agi/stream/config.py; прочие швы
- `_rehearse_init` — рождает `rehearse` (Кора) и `trehearse` (Башня; бюджет `tower_rehearse_tokens`); `_blocks_feed(res, carry, lead, gone, step)` — один резервуар: токены → целые блоки с полным lead; `_rehearse_feed` кормит оба.
- `_trehearse_save/_trehearse_load` — файл stream.trehearse (заведены внутри `_rehearse_save/_load`).
- config.py: `tower_rehearse_tokens` (16 млн; TINY — 40 тыс.); stream.py `_remember`: курсоры `tcursor`/`tlap` следуют за обрезкой; persist.py: `tlap` в stream.json; rehearse.py: сжатие уровнем 1.
- tools/stages.py: вне­сены stage499/500/501 (прежде 499 и 500 были вне реестра); stage500_check.run_all.
- towerpool.py `POOL_TOKENS` 2560 → 10240 (80 окон: передача весов ~28 МБ — 15 % круга при 20 окнах, ≈ 0 при 80).
- Этап 502: neuromix.py `_neuro_sleep` — проходы замера по cfg.measure токенам (64), учёба — по всему окну; шаг сна полной модели 4,5 → 2,95 с.
- Диагностика: tools/probe501_pool.py (накладные круга работников), tools/probe501_live.py (живая проба полного размера).
- Замер: scripts/bench501_life.py (`Life` — минимальный фасад: настоящие `_tower_jobs`/`Reservoir`, история с обрезкой; `round_old` — прежний режим). Проверка: tools/stage501_check.py (19).

### Этап 504 — опыт не ждёт медленного (stream.py, seeker.py, background.py, towermix.py, rehearsemix.py)

- `agi/stream/stream.py` — `W_QUEUE_CAP`, `W_SPAN`; `Stream._queue_trim` (очередь весов свыше потолка → старшие невыученные уходят); `Stream._weights_span(need)` (веса учат до W_SPAN окон очереди за шаг → средняя потеря | None); `Stream._remember` — обрезка истории и корм резервуаров под `_tlock`; `Stream._feed_note` (→ `feed_rate`, темп живой подачи скользящим средним), `Stream.wlearned` (счётчик выученного весами; хранится в stream.json).
- `agi/stream/viewlines.py` — `ViewLines._feed_line` (→ «подача N т/с, веса выучили X% услышанного»).
- `agi/core/seeker.py` — `Seeker.full()` (→ добычу тормозят только потолки статей и знаков), `Seeker.article_ceiling()` (→ потолок статей: не меньше MAX_ARTICLES и GROW × токенов / ART_CHARS — растёт с опытом); `QUEUE_FULL` удалён. Этап 506: `Seeker.code_list()` (→ файлы кода стандартной библиотеки), `Seeker.next_code()` (→ текст с первой строкой «# имя» | None), `Seeker._portion()` (→ (текст, статей, это код) | None: каждое CODE_EVERY-е обращение — код), `_store(text, prefix, number)`. Проверка: tools/stage506_check.py.
- `agi/core/seekdump.py` — `part_names()` (→ имена частей дампа по номерам; читается один раз), `download(name)` (→ разжатый XML начала части), `pages(xml, clean)` (→ тексты статей от MIN_WORDS слов: без перенаправлений и не-статей), `load(index, clean)` (→ статьи части № index | []). Этап 507: `agi/core/seeker.py` — `Seeker._dump_portion()` (→ (текст, статей) | None: буфер дампа режется по DUMP_CHARS; пустой — выгрузка следующей части, нет сети — дамп выключен), `Seeker.fetch()` (→ дамп прежде API; `last_net` — было обращение к сети), `Seeker._loop()` (→ пауза PACE_NET только после сети, пустой добычи и при очереди READY_MAX). Проверка: tools/stage507_check.py; живой замер: tools/probe507_dump.py; корпус для замеров: scripts/fetch_corpus.py.
- `agi/stream/background.py` — `Background.resume/pause/stop` (обе нити: сон и круг Башни), `Background.tower_serving` (→ жива ли нить круга), `Background._tower_loop` (тело нити круга: `stream.tower_turn`).
- `agi/stream/towermix.py` — этап 508: `_tower_pool_turn` передаёт `pool.dispatch(..., self.tower.t)` — работники продолжают счётчик шагов; `TowerMix.tower_served` (→ есть пул), `TowerMix.tower_turn` (→ один оборот круга; был ли материал), `_tower_jobs`/`_tower_merge`/`_tower_save` — под `_tlock`; `_tower_sleep` при живой нити круг не обслуживает.
- `agi/stream/rehearsemix.py` — `_trehearse_save` под `_tlock`. Проверки: tools/stage504_check.py; замер: tools/probe504_feed.py.

### Этап 505 — память о человеке (rehearse.py, rehearsemix.py, towermix.py)

- `agi/stream/rehearse.py` — `DIALOGUE`, `Reservoir.add(…, worth)`, `Reservoir.pick_talk(step)` (турнир только по оборотам с человеком → (lead, окно, слот) | None), `_write` (ведёт список talk), `dumps/loads` (формат 2 — важность в шапке; формат 1 читается с важностью 1); `worth`, `talk`.
- `agi/stream/rehearsemix.py` — `_block_worth(ext, at, block)` (→ DIALOGUE, если в блоке есть маркер `<п>`, `<а>` или `<с>`, иначе 1); `_blocks_feed` передаёт важность в `add`.
- `agi/stream/towermix.py` — `TALK_SHARE = 8`; `_tower_recall(need)` (→ обороты — доля need // TALK_SHARE окон, затем турнир прогресса), `_tower_take(want, picker, seen, cut)` (окна репетиций одним выбирателем); `_tower_line` — «оборотов K». Проверки: tools/stage505_check.py.

