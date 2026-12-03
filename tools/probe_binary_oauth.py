#!/usr/bin/env python3
"""Read-only Binary API OAuth compatibility probe; never prints credentials."""
import argparse
import getpass
import socket
import ssl
import struct

def read_exact(sock, n):
    data = bytearray()
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise EOFError("Incomplete response")
        data.extend(chunk)
    return bytes(data)

def decode(data):
    pos = 0
    strings = []
    def take(n):
        nonlocal pos
        if pos + n > len(data):
            raise ValueError("Truncated response")
        v = data[pos:pos+n]
        pos += n
        return v
    def num(n):
        return int.from_bytes(take(n), "little")
    def item(depth=0):
        if depth > 64:
            raise ValueError("Response nesting limit")
        t = num(1)
        if t < 4 or 100 <= t < 150:
            v = take(num(t+1) if t < 4 else t-100).decode("utf-8", "replace")
            strings.append(v)
            return v
        if 4 <= t < 8 or 150 <= t < 200:
            return strings[num(t-3) if t < 8 else t-150]
        if 8 <= t < 16:
            return num(t-7)
        if 200 <= t < 220:
            return t-200
        if t in (16,17):
            values = {} if t == 16 else []
            while pos < len(data) and data[pos] != 255:
                key = item(depth+1)
                if t == 16:
                    values[key] = item(depth+1)
                else:
                    values.append(key)
            if num(1) != 255:
                raise ValueError("Invalid terminator")
            return values
        if t in (18,19):
            return t == 19
        if t == 20:
            return num(8)
        raise ValueError("Unknown response type")
    return item()

def request(sock, command, params):
    cmd = command.encode("ascii")
    body = bytearray(bytes([len(cmd)]) + cmd + bytes([len(params)]))
    for name, value in params.items():
        key = name.encode("ascii")
        val = value.encode("utf-8")
        body.extend(bytes([len(key)]) + key + struct.pack("<I", len(val)) + val)
    sock.sendall(struct.pack("<H", len(body)) + body)
    size = struct.unpack("<I", read_exact(sock, 4))[0]
    if size > 8 * 1024 * 1024:
        raise ValueError("Response too large")
    return decode(read_exact(sock, size))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", choices=["us","eu"], required=True)
    args = parser.parse_args()
    host = "binapi.pcloud.com" if args.region == "us" else "bineapi.pcloud.com"
    token = getpass.getpass("Access Token: ").strip()
    if not token:
        parser.error("Empty token")
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    for key in ("auth", "access_token"):
        try:
            with socket.create_connection((host,443), timeout=15) as raw:
                with context.wrap_socket(raw, server_hostname=host) as sock:
                    result = request(sock, "userinfo", {key:token, "timeformat":"timestamp"})
                    print(key, "result:", result.get("result"), "auth returned:", bool(result.get("auth")))
                    if result.get("result") == 0:
                        follow = request(sock, "userinfo", {"timeformat":"timestamp"})
                        print("  same socket without token, result:", follow.get("result"))
        except (OSError, ValueError, EOFError, IndexError, TypeError, AttributeError) as exc:
            print(key, "probe failed:", type(exc).__name__)

if __name__ == "__main__":
    main()
