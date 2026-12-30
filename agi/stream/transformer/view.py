# -*- coding: utf-8 -*-
"""Адрес массива со сдвигом — «вид» для ядер Мотора.

Кирпичик: вход — массив array('f') и сдвиг в числах; выход — объект View;
функция — отдавать ядру адрес, сдвинутый на off чисел, не копируя массив
(ядро берёт адрес через buffer_info(); срез array копировал бы данные).

Зачем: ядра окна внимания ждут пустые строки ВПЕРЕДИ окна (набивка до
кратности 4), а шаги блоков пишут строки с начала буфера — видом одна и та же
память читается и с набивкой, и без неё.
"""
from __future__ import annotations

PADROW = 3   # пустые строки перед окном ключей: ядро внимания хочет набивку кратности 4 впереди


class View:
    """Массив, начинающийся на off чисел позже."""

    __slots__ = ("a", "off", "_bi")

    def __init__(self, a, off: int) -> None:
        self.a, self.off = a, off
        bi = a.buffer_info()                             # адрес массива не меняется — считать один раз (этап 500)
        self._bi = (bi[0] + 4 * off, bi[1] - off)

    def buffer_info(self) -> tuple:
        """Адрес и длина так, как их ждёт Kernel.__call__ (jit.py)."""
        return self._bi

    def _key(self, key):
        """Индекс или срез — с поправкой на сдвиг (для эталона на Python)."""
        if isinstance(key, slice):
            return slice(None if key.start is None else key.start + self.off,
                         None if key.stop is None else key.stop + self.off, key.step)
        return key + self.off if isinstance(key, int) else key

    def __len__(self) -> int:
        return len(self.a) - self.off

    def __getitem__(self, key):
        return self.a[self._key(key)]

    def __setitem__(self, key, value) -> None:
        self.a[self._key(key)] = value
