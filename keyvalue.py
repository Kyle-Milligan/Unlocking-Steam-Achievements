"""Минимальный парсер бинарных KeyValue-файлов Steam (как в SAM)."""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, BinaryIO, List, Optional


class KeyValueType(IntEnum):
    NONE = 0
    STRING = 1
    INT32 = 2
    FLOAT32 = 3
    POINTER = 4
    WIDE_STRING = 5
    COLOR = 6
    UINT64 = 7
    END = 8


@dataclass
class KeyValue:
    name: str = " "
    type: KeyValueType = KeyValueType.NONE
    value: Any = None
    valid: bool = False
    children: List["KeyValue"] = field(default_factory=list)

    def get(self, key: str) -> "KeyValue":
        key_lower = key.lower()
        for child in self.children:
            if child.name.lower() == key_lower:
                return child
        return KeyValue()

    def __getitem__(self, key: str) -> "KeyValue":
        return self.get(key)

    def as_string(self, default: str = "") -> str:
        if not self.valid or self.value is None:
            return default
        return str(self.value)

    def as_integer(self, default: int = 0) -> int:
        if not self.valid:
            return default
        if self.type in (KeyValueType.STRING,):
            try:
                return int(self.value)
            except (TypeError, ValueError):
                return default
        if self.type == KeyValueType.INT32:
            return int(self.value)
        if self.type == KeyValueType.FLOAT32:
            return int(self.value)
        if self.type == KeyValueType.UINT64:
            return int(self.value) & 0xFFFFFFFF
        return default

    def as_boolean(self, default: bool = False) -> bool:
        if not self.valid:
            return default
        if self.type in (KeyValueType.STRING,):
            try:
                return int(self.value) != 0
            except (TypeError, ValueError):
                return default
        if self.type == KeyValueType.INT32:
            return int(self.value) != 0
        if self.type == KeyValueType.FLOAT32:
            return int(self.value) != 0
        if self.type == KeyValueType.UINT64:
            return int(self.value) != 0
        return default


def _read_u8(stream: BinaryIO) -> int:
    data = stream.read(1)
    if not data:
        raise EOFError
    return data[0]


def _read_string_unicode(stream: BinaryIO) -> str:
    chars: list[str] = []
    while True:
        data = stream.read(1)
        if not data:
            break
        if data == b"\x00":
            break
        chars.append(data.decode("utf-8", errors="replace"))
    return "".join(chars)


def _read_as_binary(stream: BinaryIO) -> KeyValue:
    root = KeyValue()
    root.children = []

    while True:
        raw_type = _read_u8(stream)
        kv_type = KeyValueType(raw_type)
        if kv_type == KeyValueType.END:
            break

        current = KeyValue(type=kv_type, name=_read_string_unicode(stream))

        if kv_type == KeyValueType.NONE:
            nested = _read_as_binary(stream)
            current.children = nested.children
            current.valid = nested.valid
        elif kv_type == KeyValueType.STRING:
            current.valid = True
            current.value = _read_string_unicode(stream)
        elif kv_type == KeyValueType.WIDE_STRING:
            raise ValueError("wstring unsupported")
        elif kv_type == KeyValueType.INT32:
            current.valid = True
            current.value = struct.unpack("<i", stream.read(4))[0]
        elif kv_type == KeyValueType.UINT64:
            current.valid = True
            current.value = struct.unpack("<Q", stream.read(8))[0]
        elif kv_type == KeyValueType.FLOAT32:
            current.valid = True
            current.value = struct.unpack("<f", stream.read(4))[0]
        elif kv_type == KeyValueType.COLOR:
            current.valid = True
            current.value = struct.unpack("<I", stream.read(4))[0]
        elif kv_type == KeyValueType.POINTER:
            current.valid = True
            current.value = struct.unpack("<I", stream.read(4))[0]
        else:
            raise ValueError(f"unknown keyvalue type: {kv_type}")

        root.children.append(current)

    root.valid = True
    return root


def load_binary(path: str) -> Optional[KeyValue]:
    try:
        with open(path, "rb") as stream:
            return _read_as_binary(stream)
    except OSError:
        return None
