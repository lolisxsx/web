"""Минимальная реализация WebSocket (RFC 6455) на asyncio."""
import asyncio
import base64
import hashlib
import os
import struct

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
CONT, TEXT, BINARY, CLOSE, PING, PONG = 0x0, 0x1, 0x2, 0x8, 0x9, 0xA
MAX_SIZE = 64 * 1024


class ProtocolError(Exception):
    def __init__(self, reason, code=1002):
        super().__init__(reason)
        self.code = code


def accept_key(key):
    return base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()


def apply_mask(data, mask):
    return bytes(b ^ mask[i % 4] for i, b in enumerate(data))


def build_frame(opcode, payload=b"", masked=False):
    head = bytearray([0x80 | opcode])          # FIN=1
    bit = 0x80 if masked else 0
    n = len(payload)
    if n < 126:
        head.append(bit | n)
    elif n < 65536:
        head.append(bit | 126)
        head += struct.pack("!H", n)
    else:
        head.append(bit | 127)
        head += struct.pack("!Q", n)
    if masked:
        mask = os.urandom(4)                   # новый ключ на каждый кадр
        head += mask
        payload = apply_mask(payload, mask)
    return bytes(head) + payload


async def read_headers(reader):
    raw = await reader.readuntil(b"\r\n\r\n")
    first, *lines = raw.decode("latin-1").split("\r\n")
    headers = {}
    for line in lines:
        name, sep, value = line.partition(":")
        if sep:
            headers[name.strip().lower()] = value.strip()
    return first, headers


class WebSocket:
    def __init__(self, reader, writer, is_client):
        self.reader, self.writer, self.is_client = reader, writer, is_client
        self.close_sent = False
        self.on_pong = None

    async def send(self, opcode, payload=b""):
        if self.close_sent:
            return
        if opcode == CLOSE:
            self.close_sent = True
        self.writer.write(build_frame(opcode, payload, masked=self.is_client))
        await self.writer.drain()

    async def send_text(self, text):
        await self.send(TEXT, text.encode())

    async def close(self, code=1000):
        await self.send(CLOSE, struct.pack("!H", code))

    async def read_frame(self):
        b1, b2 = await self.reader.readexactly(2)
        fin, opcode = bool(b1 & 0x80), b1 & 0x0F
        masked, length = bool(b2 & 0x80), b2 & 0x7F
        if b1 & 0x70:
            raise ProtocolError("ненулевые биты RSV")
        if opcode not in (CONT, TEXT, BINARY, CLOSE, PING, PONG):
            raise ProtocolError("неизвестный опкод")
        if opcode >= CLOSE and (not fin or length > 125):
            raise ProtocolError("неверный управляющий кадр")
        # клиент обязан маскировать, сервер не должен
        if masked == self.is_client:
            raise ProtocolError("неверный бит MASK")
        if length == 126:
            length = struct.unpack("!H", await self.reader.readexactly(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", await self.reader.readexactly(8))[0]
        if length > MAX_SIZE:
            raise ProtocolError("слишком большое сообщение", 1009)
        mask = await self.reader.readexactly(4) if masked else None
        payload = await self.reader.readexactly(length)
        return fin, opcode, apply_mask(payload, mask) if mask else payload

    async def receive(self):
        """Следующее текстовое сообщение или None, если соединение закрыто.
        Ping, pong и close обрабатываются здесь."""
        parts = None
        try:
            while True:
                fin, opcode, payload = await self.read_frame()
                if opcode == PING:
                    await self.send(PONG, payload)
                elif opcode == PONG:
                    if self.on_pong:
                        self.on_pong(payload)
                elif opcode == CLOSE:
                    await self.send(CLOSE, payload[:2])    # ответный close
                    return None
                elif opcode == BINARY:
                    raise ProtocolError("поддерживается только текст", 1003)
                else:
                    if (opcode == CONT) == (parts is None):
                        raise ProtocolError("нарушена фрагментация")
                    parts = (parts or b"") + payload
                    if len(parts) > MAX_SIZE:
                        raise ProtocolError("слишком большое сообщение", 1009)
                    if fin:
                        return parts.decode("utf-8")
        except (ProtocolError, UnicodeDecodeError) as exc:
            try:
                await self.close(getattr(exc, "code", 1007))
            except ConnectionError:
                pass
            return None
        except (asyncio.IncompleteReadError, ConnectionError):
            return None


async def connect(host, port):
    reader, writer = await asyncio.open_connection(host, port)
    key = base64.b64encode(os.urandom(16)).decode()
    writer.write((f"GET /chat HTTP/1.1\r\nHost: {host}:{port}\r\n"
                  "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                  f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    status, headers = await read_headers(reader)
    if status.split()[1:2] != ["101"] or headers.get("sec-websocket-accept") != accept_key(key):
        writer.close()
        raise ConnectionError(f"рукопожатие не удалось: {status}")
    return WebSocket(reader, writer, is_client=True)
