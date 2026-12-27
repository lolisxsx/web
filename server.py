#!/usr/bin/env python3
"""WebSocket-чат: сообщение одного клиента получают все остальные."""
import asyncio
import sys

import ws

clients = set()


async def handle(reader, writer):
    sock = None
    try:
        first, headers = await asyncio.wait_for(ws.read_headers(reader), 10)
        key = headers.get("sec-websocket-key")
        if (not first.startswith("GET ") or not key
                or headers.get("upgrade", "").lower() != "websocket"
                or headers.get("sec-websocket-version") != "13"):
            writer.write(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n"
                         b"Connection: close\r\n\r\n")
            return
        writer.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                      "Connection: Upgrade\r\n"
                      f"Sec-WebSocket-Accept: {ws.accept_key(key)}\r\n\r\n").encode())
        sock = ws.WebSocket(reader, writer, is_client=False)
        clients.add(sock)
        print(f"+ клиент, всего {len(clients)}", flush=True)

        while (text := await sock.receive()) is not None:
            print(f"получено: {text}", flush=True)
            for other in list(clients - {sock}):
                try:
                    # медленный клиент не должен надолго задерживать отправителя
                    await asyncio.wait_for(other.send_text(text), 5)
                except (ConnectionError, asyncio.TimeoutError):
                    clients.discard(other)
                    other.writer.close()
    except (asyncio.TimeoutError, asyncio.IncompleteReadError,
            asyncio.LimitOverrunError, ConnectionError):
        pass
    finally:
        if sock:
            clients.discard(sock)
            print(f"- клиент, всего {len(clients)}", flush=True)
        writer.close()


async def main(port):
    server = await asyncio.start_server(handle, "127.0.0.1", port)
    print(f"Чат: ws://127.0.0.1:{port}  (Ctrl+C — остановка)", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 8765))
    except KeyboardInterrupt:
        print("Остановка")
