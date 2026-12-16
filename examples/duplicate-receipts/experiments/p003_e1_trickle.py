#!/usr/bin/env python3
"""P-003/E1: does a slow trickle of bytes keep smtplib waiting?

A local stand-in relay answers everything at once, except the reply to
the end of the message, which it sends one byte at a time with a pause
of 0.6 x the client's timeout between bytes. Times are scaled 1:20 as in
P-001/E1 (timeout=10 becomes 0.5).

  A. plain smtplib, timeout=10
  B. the same send with a hard deadline: a timer that shuts the socket
     down 20 s (real) after the send started (candidate on P-003)

Assumptions (change them and re-run):
  - The relay stores the message before it replies, as in P-001/E2.
  - Each byte arrives in its own TCP segment (the stand-in flushes after
    every byte); the client's reads return as soon as a byte is there.
  - The reply is 20 bytes long. A longer reply takes proportionally longer.
"""
import smtplib
import socket
import socketserver
import threading
import time

SCALE = 20
TIMEOUT = 10 / SCALE
GAP = 0.6 * TIMEOUT             # between bytes, inside the timeout
DEADLINE = 20 / SCALE
FINAL = b"250 queued as 7F3A\r\n"

MESSAGE = ("From: shop@example.invalid\r\nTo: customer@example.invalid\r\n"
           "Subject: Your receipt\r\n\r\nOrder 1001: 1 x teapot.\r\n")


class Relay(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.accepted = 0


class Handler(socketserver.StreamRequestHandler):
    def put(self, data):
        try:
            self.wfile.write(data)
            self.wfile.flush()
            return True
        except OSError:
            return False

    def handle(self):
        self.put(b"220 stand-in relay\r\n")
        while True:
            line = self.rfile.readline()
            if not line:
                return
            cmd = line.strip().upper()
            if cmd == b"DATA":
                self.put(b"354 go ahead\r\n")
                while True:
                    body = self.rfile.readline()
                    if not body:
                        return
                    if body == b".\r\n":
                        break
                self.server.accepted += 1
                for i in range(len(FINAL)):
                    if i:
                        time.sleep(GAP)
                    if not self.put(FINAL[i:i + 1]):
                        return
            elif cmd == b"QUIT":
                self.put(b"221 bye\r\n")
                return
            else:
                self.put(b"250 ok\r\n")


def send(port, deadline=None):
    s = smtplib.SMTP(timeout=TIMEOUT)
    timer = None
    if deadline is not None:
        def cut():
            try:
                if s.sock is not None:
                    s.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        timer = threading.Timer(deadline, cut)
        timer.start()
    try:
        s.connect("127.0.0.1", port)
        s.sendmail("shop@example.invalid", ["customer@example.invalid"], MESSAGE)
        s.quit()
        return "ok"
    except (smtplib.SMTPException, OSError) as e:
        return f"{type(e).__name__}: {e}"
    finally:
        if timer:
            timer.cancel()
        s.close()


def run(label, deadline=None):
    relay = Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    t0 = time.monotonic()
    try:
        outcome = send(relay.server_address[1], deadline)
    finally:
        secs = time.monotonic() - t0
        relay.shutdown()
        relay.server_close()
    print(label)
    print(f"  outcome: {outcome}")
    print(f"  time {secs:.2f} s scaled = {secs * SCALE:.0f} s real = {secs / TIMEOUT:.1f} x the timeout;"
          f" messages the relay accepted: {relay.accepted}")


if __name__ == "__main__":
    print(f"timeout {TIMEOUT} s (= 10 s real); final reply {len(FINAL)} bytes, one every {GAP:.2f} s\n")
    run("A. plain smtplib")
    run(f"B. with a hard deadline of {DEADLINE} s (= 20 s real)", DEADLINE)
