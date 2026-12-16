#!/usr/bin/env python3
"""P-001/E2: can a send that failed have been delivered?

Runs the real smtplib client against a local stand-in for the relay. The
stand-in stores the message when it has read the end of it ("." on its
own line), and only then replies. For the FIRST message it receives, that
reply comes after the client's timeout; every other reply comes at once.
Times are scaled down 20x as in E1 (timeout=10 becomes 0.5).

Three worker designs get the same relay:
  current      the scenario's worker: up to 3 attempts inside the job,
               2 s apart; acknowledge after a successful send
  one-attempt  candidate "remove the in-job retry loop": one send per
               delivery; on error the job is not acknowledged and the
               queue delivers it again (modelled as an immediate loop)
  mark-sent    candidate "mark the order 'sent' after a send and skip the
               send when the mark is there", on top of the current worker

Assumptions (change them and re-run):
  - The relay stores a message before it replies to the end of it, as
    SMTP servers do: the reply reports what happened to the message.
  - Only one reply is late; the relay is healthy before and after.
  - The queue redelivers a job that was not acknowledged, at most 5 times
    in this model (enough to see the effect).
  - The 'sent' mark is written in the same process right after a send
    that the client reports as successful. Nothing else writes it.
"""
import smtplib
import socketserver
import threading
import time

SCALE = 20
TIMEOUT = 10 / SCALE
PAUSE = 2 / SCALE
ATTEMPTS = 3
MAX_DELIVERIES = 5

MESSAGE = ("From: shop@example.invalid\r\nTo: customer@example.invalid\r\n"
           "Subject: Your receipt\r\n\r\nOrder 1001: 1 x teapot.\r\n")


class Relay(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.accepted = 0
        self.lock = threading.Lock()


class Handler(socketserver.StreamRequestHandler):
    def reply(self, text, wait=0.0):
        time.sleep(wait)
        try:
            self.wfile.write(text.encode() + b"\r\n")
            self.wfile.flush()
        except OSError:
            pass

    def handle(self):
        self.reply("220 stand-in relay")
        while True:
            line = self.rfile.readline()
            if not line:
                return
            cmd = line.strip().upper()
            if cmd == b"DATA":
                self.reply("354 go ahead")
                while True:
                    body = self.rfile.readline()
                    if not body:
                        return
                    if body == b".\r\n":
                        break
                with self.server.lock:
                    self.server.accepted += 1
                    first = self.server.accepted == 1
                self.reply("250 queued", 2 * TIMEOUT if first else 0.0)
            elif cmd == b"QUIT":
                self.reply("221 bye")
                return
            else:
                self.reply("250 ok")


def send(port):
    with smtplib.SMTP("127.0.0.1", port, timeout=TIMEOUT) as s:
        s.sendmail("shop@example.invalid", ["customer@example.invalid"], MESSAGE)


def current(port, log, order):
    for attempt in range(1, ATTEMPTS + 1):
        if order.get("sent"):
            log.append("skipped: order already marked 'sent'")
            return True
        try:
            send(port)
            log.append(f"attempt {attempt}: ok")
            if order.get("mark"):
                order["sent"] = True
            return True
        except (smtplib.SMTPException, OSError) as e:
            log.append(f"attempt {attempt}: {type(e).__name__}: {e}")
            if attempt < ATTEMPTS:
                time.sleep(PAUSE)
    return False


def one_attempt(port, log, order):
    try:
        send(port)
        log.append("send: ok")
        return True
    except (smtplib.SMTPException, OSError) as e:
        log.append(f"send: {type(e).__name__}: {e}")
        return False


def run(name, worker, mark=False):
    relay = Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    order, log, deliveries, acked = {"mark": mark}, [], 0, False
    try:
        while not acked and deliveries < MAX_DELIVERIES:
            deliveries += 1
            log.append(f"-- queue delivery {deliveries}")
            acked = worker(relay.server_address[1], log, order)
        time.sleep(2 * TIMEOUT)          # let a late reply finish before counting
    finally:
        relay.shutdown()
        relay.server_close()
    print(f"{name}")
    for line in log:
        print(f"  {line}")
    print(f"  => acknowledged after {deliveries} delivery(ies); copies the relay accepted: {relay.accepted}\n")


if __name__ == "__main__":
    print(f"smtplib timeout {TIMEOUT} s (= 10 s real); the relay's reply to the end of the first message comes after {2 * TIMEOUT} s\n")
    run("current (3 attempts inside the job)", current)
    run("one-attempt (no in-job retry; the queue redelivers)", one_attempt)
    run("mark-sent (current worker + 'sent' mark on the order)", current, mark=True)
