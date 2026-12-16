#!/usr/bin/env python3
"""P-001/E1: how long can one receipt job run?

The worker in the (invented) scenario sends with Python's smtplib,
timeout=10, up to 3 attempts with 2 s between them, and the queue hands
the job to another worker if it is not acknowledged within 30 s.

This runs the real smtplib client against a local stand-in for the relay
that waits before every reply. Times are scaled down by SCALE so the run
takes seconds: timeout=10 becomes 0.5, the 2 s pause becomes 0.1.

Assumptions (change them and re-run):
  - The relay's slowness is a delay before each reply, not a slow
    transfer of the message body (the receipt is small).
  - "Slow but working" means every reply comes in under the timeout.
    The stand-in waits SLOW = 0.6 x the timeout before each reply.
  - "Failing late" means only the reply to the end of the message comes
    after the timeout; every other reply comes after SLOW.
  - One recipient per receipt, no TLS, no AUTH. TLS and AUTH add replies,
    so they make a slow send longer, not shorter.
  - Scaling holds: the client's timing does not depend on absolute time.

What the client does with the timeout (CPython 3.13 Lib/smtplib.py):
  - smtplib.py:320, _get_socket: socket.create_connection(..., timeout),
    so the timeout is set on the socket.
  - smtplib.py:404-410, getreply: each reply is read with
    self.file.readline(); a read that waits longer than the timeout
    raises, and the client closes and raises SMTPServerDisconnected.
  A socket timeout limits each blocking read, not the whole send.
"""
import smtplib
import socketserver
import threading
import time

SCALE = 20                      # real seconds per simulated second
TIMEOUT = 10 / SCALE            # smtplib timeout=10
PAUSE = 2 / SCALE               # 2 s between attempts
ATTEMPTS = 3
VISIBILITY = 30                 # seconds, real
SLOW = 0.6 * TIMEOUT            # each reply just under the timeout

MESSAGE = ("From: shop@example.invalid\r\nTo: customer@example.invalid\r\n"
           "Subject: Your receipt\r\n\r\nOrder 1001: 1 x teapot.\r\n")


class Relay(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, delay, final_delay):
        super().__init__(("127.0.0.1", 0), Handler)
        self.delay, self.final_delay = delay, final_delay
        self.accepted = 0
        self.lock = threading.Lock()


class Handler(socketserver.StreamRequestHandler):
    def reply(self, text, wait):
        time.sleep(wait)
        try:
            self.wfile.write(text.encode() + b"\r\n")
            self.wfile.flush()
        except OSError:
            pass                # the client gave up and closed

    def handle(self):
        d = self.server.delay
        self.reply("220 stand-in relay", d)
        while True:
            line = self.rfile.readline()
            if not line:
                return
            cmd = line.strip().upper()
            if cmd == b"DATA":
                self.reply("354 go ahead", d)
                while True:
                    body = self.rfile.readline()
                    if not body:
                        return
                    if body == b".\r\n":
                        break
                with self.server.lock:
                    self.server.accepted += 1     # stored before the reply
                self.reply("250 queued", self.server.final_delay)
            elif cmd == b"QUIT":
                self.reply("221 bye", d)
                return
            else:               # EHLO, MAIL, RCPT, RSET
                self.reply("250 ok", d)


def job(port):
    """The worker's job as the scenario describes it. Returns (seconds, attempts, errors)."""
    start, errors = time.monotonic(), []
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with smtplib.SMTP("127.0.0.1", port, timeout=TIMEOUT) as s:
                s.sendmail("shop@example.invalid", ["customer@example.invalid"], MESSAGE)
            return time.monotonic() - start, attempt, errors
        except (smtplib.SMTPException, OSError) as e:
            errors.append(type(e).__name__)
            if attempt < ATTEMPTS:
                time.sleep(PAUSE)
    return time.monotonic() - start, ATTEMPTS, errors


def run(label, delay, final_delay):
    relay = Relay(delay, final_delay)
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    try:
        secs, attempts, errors = job(relay.server_address[1])
    finally:
        relay.shutdown()
        relay.server_close()
    real = secs * SCALE
    print(f"{label}")
    print(f"  attempts {attempts}, client errors {errors or 'none'}, messages the relay accepted {relay.accepted}")
    print(f"  job time {secs:.2f} s scaled = {real:.0f} s real"
          f" = {secs / TIMEOUT:.1f} x the timeout; past the {VISIBILITY} s visibility timeout: {real > VISIBILITY}")
    return real


if __name__ == "__main__":
    print(f"smtplib timeout {TIMEOUT} s (= 10 s real), {ATTEMPTS} attempts, pause {PAUSE} s, scale 1:{SCALE}\n")
    run("A. healthy relay (replies at once)", 0.0, 0.0)
    run(f"B. slow but working relay (each reply after {SLOW:.2f} s, under the timeout)", SLOW, SLOW)
    run("C. slow relay whose reply to the end of the message comes after the timeout", SLOW, 2 * TIMEOUT)
