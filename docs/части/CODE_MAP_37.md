# Карта кода — часть 37

(открыта этапом 496 — БЫСТРОЕ ВНИМАНИЕ. Шапка карты — docs/CODE_MAP.md,
список частей — docs/README.md, склейка навигатором «(продолжение — …)».
Архитектура — docs/части/Поток_3.md, раздел 6с; замер — CHANGELOG 0.481.0.
Импорты только вниз: motor/jit → motor/kernels → motor/ref → motor/avx →
motor/attnref → motor/attnk → motor/attn; эталон и самопроверка — attnref.py,
машинный код и подключение — attnk.py.)

## Этап 496 — Быстрое Внимание (0.481.0; сессия 286)

| Элемент | Вход | Выход | Функция |
|---|---|---|---|
| `attnref.slopes_of(heads)` | число голов | list[float] | наклоны ALiBi голов |
| `attnref.r_triples(x, inn, t, d)` | вложения позиций, буфер, длина окна | — | эталон: вход-тройки всех позиций |
| `attnref.r_attn_fwd(kv, q, p, out, s, t, npad, d, heads, scale, slopes)` | окно KV, запрос, буферы | — | эталон: прямой ход внимания по всем головам |
| `attnref.r_attn_bwd(kv, p, gout, q, dq, dkv, s, t, npad, d, heads, ctx)` | окно KV, веса, градиент выхода | — | эталон: обратный ход внимания |
| `attnref.r_scatter(gin, gx, t, d)` | градиент троек | — | эталон: вклад троек трём соседям |
| `attnref.r_adam_rows(e, idx, g, n, d, om, ov, α, ε)` | матрица E, индексы строк, градиенты | — | эталон: шаг Адама строк окна |
| `attnref.python(d, heads, ctx, scale, slopes, om, ov)` | размеры окна | Window | те же пять ядер циклами Python (запасной путь) |
| `attnk.machine(k, d, heads, ctx, scale, slopes, om, ov)` | Machine, размеры окна | Window | собрать пять ядер машинного кода |
| `attnk.build(k, …)` | ядра Мотора, размеры, смещения моментов | Window | машинный код после selftest или эталон; кэш по конфигурации |
| `attnref.selftest(k, errs, make)` | ядра, ошибки базы, сборщик машинных ядер | list[str] | сверка машинных ядер окна с эталоном |
| `attnk.verdict()` | — | list[str] | итог самопроверки (один раз на процесс) |
| `avx.detect(m)` | Machine | (avx2, fma) | CPUID + XGETBV: доступны ли AVX2 и FMA |
| `avx.block_matvec / block_rmatvec / block_rank1(m, cols)` | Machine, ширина строки (кратна 8) | Kernel или None | блочные ядра по 8 чисел с FMA |
| `avx.selftest(m)` | Machine | list[str] | сверка AVX2-ядер с эталоном Python |
| `avx.upgrade(k, m)` | ядра, Machine | ядра | подменить три блочных ядра AVX2-версиями, если проверка прошла |

| `kparts._pro / _hsum / _splat / _adam_consts / _adam_tail / _jnz` | Asm, регистры, константы | — | общие команды сборки ядер (вынесены из kernels.py) |
| `kernels_block.BlockKernels.block_matvec / block_rmatvec / block_rank1(cols)` | W, X/A, Y, rows, blocks | Kernel | блочные ядра окна (вынесены из kernels.py; примесь Kernels) |

- `agi/stream/motor/kernels.py` — класс `Kernels(BlockKernels)`: общие команды и блочные ядра вынесены (потолок 500 строк).
- `agi/stream/motor/attn.py` — `Attn._w` (окно ядра), `_S` (черновик);
  `forward` и `_backward` зовут слитые ядра; `attend()` читает P с шагом
  длины окна.
- `agi/stream/motor/ref.py` — `build()` подключает `avx.upgrade`.
- `tools/stage496_check.py` — 17 проверок этапа; `tools/stages.py` — регистрация.
