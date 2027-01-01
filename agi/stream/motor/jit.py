# -*- coding: utf-8 -*-
"""Исполняемая память, мини-ассемблер x86-64 и вызов ядра — фундамент «Мотора» (этап 494).

Кирпичик: вход — машинные коды, собранные классом Asm; выход — функция, которую
Python вызывает через ctypes (класс Kernel); функция — один раз занять память
с правом исполнения и складывать в неё короткие ядра: векторные операции над
float32 командами SSE2 (они есть на любом процессоре x86-64; AVX не используется,
чтобы работать на любом компьютере). Сторонних библиотек нет.

Почему так: внутренний цикл нейросети на языке Python в 30–100 раз медленнее
машинного кода (уроки этапов 476–486); упаковка чисел в большие целые сжимает
счёт, но не снимает потолок. Здесь нужные несколько десятков машинных операций
порождаются прямо во время работы программы.

Правила безопасности:
1. Используются только регистры, которые разрешено портить в обеих системах
   вызова (System V — Linux; x64 — Windows): RAX, RCX, RDX, R8–R11 и XMM0–XMM5.
   Стек не трогается.
2. Все аргументы ядра — один указатель на блок 64-разрядных ячеек: адреса
   массивов, целые числа и float32 (в младших 4 байтах ячейки).
3. Возвращаемое число — float в XMM0.
4. При старте каждое ядро сверяется с эталоном на Python (kernels.selftest);
   расхождение или сбой выключает Мотор — программа работает прежним путём.
"""
from __future__ import annotations

import ctypes
import threading
import sys
from array import array
from struct import pack
from typing import Callable

WIN = sys.platform == "win32"
ARG = 7 if not WIN else 1        # регистр первого аргумента-указателя: RDI (System V) / RCX (Windows)
RAX, RCX, RDX, R8, R9, R10, R11 = 0, 1, 2, 8, 9, 10, 11


class MotorUnavailable(Exception):
    """Мотор недоступен на этом компьютере (нет памяти с правом исполнения или иная архитектура)."""


def fbits(v: float) -> int:
    """float32 → младшие 4 байта 64-разрядной ячейки."""
    return int.from_bytes(pack("<f", v), "little")


class Asm:
    """Сборщик машинного кода x86-64 (только команды, нужные Мотору)."""

    def __init__(self) -> None:
        self.code = bytearray()
        self._fix: list[tuple[int, str]] = []     # (место disp32, имя константы)
        self._lab: dict[str, int] = {}            # имя константы → позиция

    def b(self, *bs: int) -> None:
        self.code.extend(bs)

    def u32(self, v: int) -> None:
        self.code.extend(int(v).to_bytes(4, "little", signed=True))

    def rex(self, w: int = 0, r: int = 0, x: int = 0, b: int = 0) -> None:
        v = 0x40 | (w << 3) | (r << 2) | (x << 1) | b
        if v != 0x40:
            self.code.append(v)

    def modrm(self, mod: int, reg: int, rm: int) -> None:
        self.code.append((mod << 6) | ((reg & 7) << 3) | (rm & 7))

    # ---- целые числа и адреса ----
    def ld64(self, dst: int, base: int, disp: int) -> None:
        """dst = 8 байт по адресу base + disp."""
        self.rex(1, dst >> 3, 0, base >> 3)
        self.b(0x8B)
        self.modrm(2, dst, base)
        self.u32(disp)

    def mov64(self, dst: int, src: int) -> None:
        """dst = src (регистры). В команде 89 /r поле reg — источник, rm — приёмник."""
        self.rex(1, src >> 3, 0, dst >> 3)
        self.b(0x89)
        self.modrm(3, src, dst)

    def add64(self, dst: int, imm: int) -> None:
        """dst += imm."""
        self.rex(1, 0, 0, dst >> 3)
        self.b(0x81, 0xC0 | (dst & 7))
        self.u32(imm)

    def addr64(self, dst: int, src: int) -> None:
        """dst += src (регистры)."""
        self.rex(1, src >> 3, 0, dst >> 3)
        self.b(0x01)
        self.modrm(3, src, dst)

    def sub64(self, dst: int, src: int) -> None:
        """dst -= src (регистры)."""
        self.rex(1, dst >> 3, 0, src >> 3)                 # у SUB (2B) поле reg — приёмник
        self.b(0x2B)
        self.modrm(3, dst, src)

    def imul64(self, dst: int, base: int, imm: int) -> None:
        """dst = 8 байт по адресу [base], умноженные на imm."""
        self.rex(1, dst >> 3, 0, base >> 3)
        self.b(0x69)
        self.modrm(0, dst, base)
        self.u32(imm)

    def shl64(self, dst: int, imm: int) -> None:
        """dst <<= imm."""
        self.rex(1, 0, 0, dst >> 3)
        self.b(0xC1)
        self.modrm(3, 4, dst)
        self.b(imm)

    def shr64(self, dst: int, imm: int) -> None:
        """dst >>= imm (для беззнакового счётчика)."""
        self.rex(1, 0, 0, dst >> 3)
        self.b(0xC1)
        self.modrm(3, 5, dst)
        self.b(imm)

    def dec64(self, dst: int) -> None:
        """dst -= 1."""
        self.rex(1, 0, 0, dst >> 3)
        self.b(0xFF)
        self.modrm(3, 1, dst)

    def jnz(self, target: int) -> None:
        """Переход на позицию target, если счётчик не ноль."""
        self.b(0x0F, 0x85)
        self.u32(target - (len(self.code) + 4))

    def ret(self) -> None:
        self.b(0xC3)

    def here(self) -> int:
        return len(self.code)

    # ---- векторные операции над 4 числами float32 ----
    def _rex_mem(self, x: int, base: int, idx: int | None) -> None:
        """Префикс REX для обращения к памяти (обязан идти ДО кода операции)."""
        self.rex(0, x >> 3, (idx >> 3) if idx is not None else 0, base >> 3)

    def _rest(self, x: int, base: int, disp: int, idx: int | None) -> None:
        if idx is None:
            self.modrm(2, x, base)
            self.u32(disp)
        else:
            self.modrm(2, x, 4)
            self.b((idx & 7) << 3 | (base & 7))
            self.u32(disp)

    def ldps(self, x: int, base: int, disp: int = 0, idx: int | None = None) -> None:
        """xmm = 4 числа по адресу base (+ idx) + disp."""
        self._rex_mem(x, base, idx)
        self.b(0x0F, 0x10)
        self._rest(x, base, disp, idx)

    def stps(self, x: int, base: int, disp: int = 0, idx: int | None = None) -> None:
        """4 числа по адресу base (+ idx) + disp = xmm."""
        self._rex_mem(x, base, idx)
        self.b(0x0F, 0x11)
        self._rest(x, base, disp, idx)

    def ldss(self, x: int, base: int, disp: int = 0) -> None:
        """xmm = одно число (в старшие три — нули) по адресу base + disp."""
        self.b(0xF3)
        self._rex_mem(x, base, None)
        self.b(0x0F, 0x10)
        self._rest(x, base, disp, None)

    def stss(self, x: int, base: int, disp: int = 0) -> None:
        """Одно число по адресу base + disp = младшее число xmm."""
        self.b(0xF3)
        self._rex_mem(x, base, None)
        self.b(0x0F, 0x11)
        self._rest(x, base, disp, None)

    def op(self, opcode: int, dst: int, src: int) -> None:
        """xmm_dst = xmm_dst ОПЕРАЦИЯ xmm_src (4 числа сразу)."""
        self.rex(0, dst >> 3, 0, src >> 3)
        self.b(0x0F, opcode)
        self.modrm(3, dst, src)

    def op66(self, opcode: int, dst: int, src: int) -> None:
        """То же для команд с префиксом 66 (целочисленные операции над 4 int32)."""
        self.b(0x66)
        self.op(opcode, dst, src)

    def opimm(self, opcode: int, reg: int, rm: int, imm: int, p66: bool = False) -> None:
        """Команда с байтом-модификатором (сдвиги, перестановки, сравнение)."""
        if p66:
            self.b(0x66)
        self.rex(0, reg >> 3, 0, rm >> 3)
        self.b(0x0F, opcode)
        self.modrm(3, reg, rm)
        self.b(imm)

    def opmem(self, opcode: int, dst: int, name: str, p66: bool = False) -> None:
        """xmm_dst = xmm_dst ОПЕРАЦИЯ [константа name] (адрес — относительно команды)."""
        if p66:
            self.b(0x66)
        self.rex(0, dst >> 3)
        self.b(0x0F, opcode)
        self.modrm(0, dst, 5)
        self._fix.append((len(self.code), name))
        self.u32(0)

    def ldconst(self, x: int, name: str) -> None:
        """xmm = константа name (4 одинаковых числа)."""
        self.rex(0, x >> 3)
        self.b(0x0F, 0x10)
        self.modrm(0, x, 5)
        self._fix.append((len(self.code), name))
        self.u32(0)

    def const4(self, name: str, v: float) -> None:
        """Записать константу: 4 одинаковых float32, выравнивание 16 байт."""
        while len(self.code) % 16:
            self.code.append(0x90)
        self._lab[name] = len(self.code)
        for _ in range(4):
            self.code.extend(pack("<f", v))

    def const4i(self, name: str, v: int) -> None:
        """Записать константу: 4 одинаковых целых int32 (для целочисленных команд)."""
        while len(self.code) % 16:
            self.code.append(0x90)
        self._lab[name] = len(self.code)
        for _ in range(4):
            self.code.extend(pack("<i", v))

    def const_fix(self) -> None:
        """Проставить адреса констант (звать после записи всех констант)."""
        for pos, name in self._fix:
            self.code[pos:pos + 4] = (self._lab[name] - (pos + 4)).to_bytes(4, "little", signed=True)


FTZ = 0x9FC0          # регистр MXCSR: округление к ближайшему, исключения замаскированы, денормалы — нули (FTZ, DAZ)
SAVE_SLOT, FTZ_SLOT = 11, 10


def _save_mxcsr(a: "Asm") -> None:
    """В начале ядра: сохранить управление числами потока, включить «денормалы — нули».
    Без этого моменты Адама редких весов (величины ~1e-39) замедляли ядра в разы
    по ходу обучения (замер этапа 494)."""
    a.rex(0, 0, 0, R11 >> 3)
    a.b(0x0F, 0xAE)
    a.modrm(2, 3, R11 & 7)
    a.u32(8 * SAVE_SLOT)
    a.rex(0, 0, 0, R11 >> 3)
    a.b(0x0F, 0xAE)
    a.modrm(2, 2, R11 & 7)
    a.u32(8 * FTZ_SLOT)


def _restore_mxcsr(a: "Asm") -> None:
    """Перед возвратом из ядра: вернуть потоку его прежнее управление числами."""
    a.rex(0, 0, 0, R11 >> 3)
    a.b(0x0F, 0xAE)
    a.modrm(2, 2, R11 & 7)
    a.u32(8 * SAVE_SLOT)


_FN = ctypes.CFUNCTYPE(None, ctypes.c_void_p)
_FNF = ctypes.CFUNCTYPE(ctypes.c_float, ctypes.c_void_p)


class Kernel:
    """Готовое ядро: вызов машинного кода с аргументами из блока ячеек.

    Блок аргументов — у каждой НИТИ свой (этап 552). Ядра одного размера общи для всех
    Моторов процесса (ref._shared, attnk._CACHE), и две Башни (старого потока и ума)
    учатся в двух нитях. Прежде блок был один на ядро: вторая нить перезаписывала
    указатели первой, и машинный код читал чужие массивы с чужими размерами — запись
    за границу (порча весов) и SIGSEGV при прощании (faulthandler: обе нити в
    gemm.run -> Kernel.__call__). Машинный код сам по себе потокобезопасен — он читает
    только свой блок; теперь блок не общий. Ячейка 10 — управление числами потока
    внутри ядра (денормалы — нули), ячейка 11 — сохранённое прежнее управление."""

    __slots__ = ("_fn", "_nslots", "_local")

    def __init__(self, fn: Callable, nslots: int) -> None:
        self._fn = fn
        self._nslots = nslots
        self._local = threading.local()

    @property
    def _block(self) -> array:
        """Блок ячеек вызывающей нити (рождается при первом вызове в ней)."""
        blk = getattr(self._local, "blk", None)
        if blk is None:
            blk = self._local.blk = array("q", bytes(8 * self._nslots))
            blk[10] = FTZ
            self._local.addr = blk.buffer_info()[0]
        return blk

    @property
    def _addr(self) -> int:
        """Адрес блока вызывающей нити."""
        self._block
        return self._local.addr

    def __call__(self, *args) -> float | None:
        blk = self._block
        for i, v in enumerate(args):
            if type(v) is float:
                blk[i] = fbits(v)
            elif type(v) is int:
                blk[i] = v
            else:
                blk[i] = v.buffer_info()[0]
        return self._fn(self._local.addr)


class Machine:
    """Исполняемая память на все ядра (одна на процесс)."""

    def __init__(self, cap: int = 1 << 18) -> None:
        self._cap = cap
        self._pos = 0
        self._base = _alloc(cap)

    def load(self, a: Asm, ret_float: bool = False) -> Kernel:
        """Собрать код, переписать в исполняемую память, вернуть ядро."""
        a.const_fix()
        n = len(a.code)
        if self._pos + n > self._cap:
            raise MotorUnavailable("исполняемая память закончилась")
        ctypes.memmove(self._base + self._pos, bytes(a.code), n)
        addr = self._base + self._pos
        self._pos = (self._pos + n + 15) & ~15
        return Kernel((_FNF if ret_float else _FN)(addr), 12)

    def close(self) -> None:
        if self._base:
            _free(self._base, self._cap)
            self._base = 0


def _alloc(cap: int) -> int:
    """Занять cap байт памяти с правом чтения, записи и исполнения."""
    if sys.platform == "win32":
        k32 = ctypes.windll.kernel32
        k32.VirtualAlloc.restype = ctypes.c_void_p
        k32.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong, ctypes.c_ulong]
        addr = k32.VirtualAlloc(None, cap, 0x3000, 0x40)   #_reserve+commit, execute_readwrite
        if not addr:
            raise MotorUnavailable("VirtualAlloc не дал исполняемую память")
        return addr
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mmap.restype = ctypes.c_void_p
    libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
    anon = 0x1000 if sys.platform == "darwin" else 0x20
    addr = libc.mmap(None, cap, 1 | 2 | 4, 0x02 | anon, -1, 0)   #_private+anonymous, read+write+exec
    if not addr or addr == (1 << 64) - 1:
        raise MotorUnavailable("mmap не дал исполняемую память")
    return addr


def _free(addr: int, cap: int) -> None:
    if sys.platform == "win32":
        k32 = ctypes.windll.kernel32
        k32.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong]
        k32.VirtualFree(ctypes.c_void_p(addr), 0, 0x8000)
    else:
        libc = ctypes.CDLL(None, use_errno=True)
        libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        libc.munmap(ctypes.c_void_p(addr), cap)
