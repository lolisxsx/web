#!/usr/bin/env python3
"""Два клиента: отправка, приём, ping/pong и закрытие (сервер должен быть запущен)."""
import asyncio
import sys

import ws


async def main(port):
    alice = await ws.connect("127.0.0.1", port)
    bob = await ws.connect("127.0.0.1", port)
    await asyncio.sleep(0.2)

    for sender, receiver, name, other, text in (
            (alice, bob, "alice", "bob", "привет, Боб"),
            (bob, alice, "bob", "alice", "привет, Алиса")):
        await sender.send_text(f"{name}: {text}")
        print(f"{name} отправил: {text}")
        print(f"{other} получил: {await asyncio.wait_for(receiver.receive(), 5)}")

    await alice.send(ws.PING, b"check")
    _, opcode, payload = await asyncio.wait_for(alice.read_frame(), 5)
    assert (opcode, payload) == (ws.PONG, b"check")
    print(f"alice: ping -> pong {payload.decode()!r}")

    for name, sock in (("alice", alice), ("bob", bob)):
        await sock.close()
        _, opcode, payload = await asyncio.wait_for(sock.read_frame(), 5)
        assert opcode == ws.CLOSE
        print(f"{name}: close {int.from_bytes(payload[:2], 'big')} подтверждён")
        sock.writer.close()


asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 8765))
