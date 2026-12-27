#!/usr/bin/env python3
"""Сравнение Protobuf и JSON по размеру и скорости на одних и тех же данных."""
import gzip
import json
import platform
import timeit

import google.protobuf
from google.protobuf.internal import api_implementation

import model_pb2


def make_data(count):
    return {"messages": [{
        "id": i,
        "author": {"id": i % 10 + 1, "name": f"user{i % 10}", "role": 1},
        "text": "Привет! Это тестовое сообщение чата.",
        "sent_at": 1_790_000_000 + i,
        "tags": ["chat", "test"],
    } for i in range(1, count + 1)]}


def to_proto(data):
    return model_pb2.History(**data)


def best_us(func, number):
    """Лучшее из 5 измерений, микросекунды на один вызов."""
    return min(timeit.repeat(func, number=number, repeat=5)) / number * 1e6


def main():
    print(f"Python {platform.python_version()}, protobuf {google.protobuf.__version__} "
          f"({api_implementation.Type()})\n")
    print("| Сообщений | Формат | Байт | gzip, байт | Кодирование, мкс | Декодирование, мкс |")
    print("|---|---|---|---|---|---|")
    for count, number in ((1, 20000), (100, 500), (1000, 50)):
        data = make_data(count)
        proto = to_proto(data)
        pb = proto.SerializeToString()
        js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()

        # оба формата должны восстанавливать исходные данные
        assert model_pb2.History.FromString(pb) == proto
        assert json.loads(js) == data

        rows = (
            ("JSON", js,
             lambda: json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode(),
             lambda: json.loads(js)),
            ("Protobuf", pb,
             proto.SerializeToString,
             lambda: model_pb2.History.FromString(pb)),
        )
        for name, raw, encode, decode in rows:
            print(f"| {count} | {name} | {len(raw)} | {len(gzip.compress(raw))} "
                  f"| {best_us(encode, number):.1f} | {best_us(decode, number):.1f} |")
    data = make_data(1000)
    print(f"\nПостроение объектов Protobuf из dict (1000 сообщений): "
          f"{best_us(lambda: to_proto(data), 50):.1f} мкс")


if __name__ == "__main__":
    main()
