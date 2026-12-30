# Карта кода — часть 27: ГЛУБОКИЙ ПОТОК (этап 498)

Карта кода: каждый кирпичик — вход, выход, функция. Части склеивает
codemap.join_parts; карта читается программой (свои методы — знание системы).

## Этап 498 (сессия 288) — Глубокий Поток: декодер-трансформер на ядрах Мотора

| кирпичик | вход | выход | функция |
|---|---|---|---|
| `agi/stream/motor/kernels_norm.py` — НОВЫЙ | Machine / эталон; ширина d, шаги строк | NormKernels.rmsnorm(d, xs, ys), rmsnorm_bwd(d, xs, ys); RefNorm; norm_selftest | RMS-норма строк блока одним вызовом (y = x/rms(x)·g) и обратный ход (dx, dg +=); эталон на Python — запасной путь; самопроверка входит в ref.selftest |
| `agi/stream/transformer/config.py` — НОВЫЙ | ничего | TowerConfig, TOWER_TINY | размеры и правила обучения башни в одном месте |
| `agi/stream/transformer/view.py` — НОВЫЙ | массив, сдвиг | View; PADROW = 3 | адрес массива со сдвигом для ядер (набивка окна впереди); индексация со сдвигом для эталона |
| `agi/stream/transformer/model.py` — НОВЫЙ | rows, TowerConfig, частоты | Tower; probe_scale | веса (веса+m+v), буферы по слоям, прямой ход окном ≤ ctx, loss (потеря и pos_loss), probs_last, state; проба масштаба ядра окна |
| `agi/stream/transformer/backward.py` — НОВЫЙ | Tower после loss | градиенты g, dE; apply; step | обратное распространение через все блоки (остаточные связи, поправка масштаба окна), Адам |
| `agi/stream/transformer/reference.py` — НОВЫЙ | веса, cfg, rows, окно | ref_loss | независимый эталон двойной точности (сверка прямого хода и конечных разностей) |
| `agi/stream/transformer/store.py` — НОВЫЙ | Tower, путь | dumps/loads/save/load | файл stream.tower: заголовок JSON + float32 |
| `tools/stage498_check.py` — НОВЫЙ | — | 10 проверок | окно этапа 498 (selfcheck --stages 498) |
| `scripts/bench498_tower.py` — НОВЫЙ | размеры, N | перплексия, база, т/с | честная мерка башни по протоколу bench495 |
| `agi/stream/motor/kernels.py`, `ref.py` (правка 498) | — | — | класс Kernels/Ref получил примесь норм; имена rmsnorm/rmsnorm_bwd — в общем кэше ядер |
| `tools/stages.py` (правка 498) | — | — | stage498_check в STAGE_MODULES |

(конец)
