# -*- coding: utf-8 -*-
"""Константы шва Внимания (этап 495): отдельно, чтобы attnmix не зависел от порядка импорта модулей Мотора."""

NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)
ATTN_MEASURE = 16    # токенов живого оборота для замера (полный словарь на токен — доли миллисекунды)
