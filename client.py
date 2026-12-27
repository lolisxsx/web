#!/usr/bin/env python3
"""Консольный клиент чата. Команды: /ping, /quit."""
import asyncio
import sys
import threading

import ws


async def show(sock):
    while (text := await sock.receive()) is not None:
        print(text, flush=True)
    print("Соединение закрыто", flush=True)


async def main(name, port):
    sock = await ws.connect("127.0.0.1", port)
    sock.on_pong = lambda data: print("получен pong", flush=True)
    loop, lines = asyncio.get_running_loop(), asyncio.Queue()

    def read_stdin():   # input() блокирует, поэтому в отдельном потоке
        for line in sys.stdin:
            loop.call_soon_threadsafe(lines.put_nowait, line.rstrip("\n"))
        loop.call_soon_threadsafe(lines.put_nowait, "/quit")

    threading.Thread(target=read_stdin, daemon=True).start()
    reader = asyncio.create_task(show(sock))
    while not reader.done():
        getter = asyncio.create_task(lines.get())
        await asyncio.wait({getter, reader}, return_when=asyncio.FIRST_COMPLETED)
        if not getter.done():
            getter.cancel()
            break
        line = getter.result()
        if line == "/quit":
            await sock.close()
            break
        if line == "/ping":
            await sock.send(ws.PING, b"hi")
        else:
            await sock.send_text(f"{name}: {line}")
    try:
        await asyncio.wait_for(reader, 5)
    finally:
        sock.writer.close()


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "guest"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
    try:
        asyncio.run(main(name, port))
    except KeyboardInterrupt:
        pass
    except OSError as exc:
        sys.exit(f"Ошибка соединения: {exc}")
