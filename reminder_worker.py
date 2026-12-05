"""Windows notification + audible local medication reminder."""
import argparse
import threading
import time
from pathlib import Path
import pygame
from winotify import Notification
from src.medication_schedule import heartbeat, notify_one
from src.alarm_settings import publish_alarm, clear_alarm, stop_requested

ALARM_SECONDS = 20
POLL_SECONDS = 10
ALARM_FILE = Path(__file__).resolve().parent / 'medication_alarm.wav'


def send_notice():
    Notification(app_id='Darona', title='دارونا | یادآوری دارو',
                 msg='زمان یکی از یادآوری‌های شما رسیده است. برنامه مصرف و نسخه خود را بررسی کنید.',
                 duration='long').show()


class Alarm:
    def __init__(self):
        self.deadline = 0.0
        self.token = None

    def start(self, details=None):
        if self.deadline:
            return  # Already ringing.
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(str(ALARM_FILE))
            pygame.mixer.music.set_volume(1.0)
            pygame.mixer.music.play(loops=-1)
            self.deadline = time.monotonic() + ALARM_SECONDS
            try:
                self.token = publish_alarm(ALARM_SECONDS, details)
            except OSError as exc:
                print(f"Alarm UI status unavailable: {exc}", flush=True)
            print('Medication alarm: press Enter to silence.', flush=True)
        except (pygame.error, RuntimeError, OSError) as exc:
            print(f'Alarm playback failed: {exc}', flush=True)

    def stop(self):
        if self.deadline:
            try:
                pygame.mixer.music.stop()
            finally:
                self.deadline = 0.0
                try:
                    clear_alarm(self.token)
                except OSError as exc:
                    print(f"Alarm UI cleanup failed: {exc}", flush=True)
                self.token = None

    def update(self, acknowledged=False):
        if not self.deadline:
            return
        try:
            requested = stop_requested(self.token)
        except OSError:
            requested = False
        if acknowledged or requested or time.monotonic() >= self.deadline:
            self.stop()


def listen_for_enter(event):
    while True:
        try:
            input()
        except (EOFError, OSError):
            return
        event.set()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()
    if not ALARM_FILE.is_file():
        parser.error(f'Missing alarm file: {ALARM_FILE}')
    acknowledged = threading.Event()
    threading.Thread(target=listen_for_enter, args=(acknowledged,), daemon=True).start()
    alarm = Alarm()
    try:
        if args.test:
            send_notice()
            from datetime import datetime, timezone
            alarm.start({'medicine': 'داروی آزمایشی (مصرف نکنید)',
                         'dose': 'فقط برای آزمایش؛ بدون مقدار مصرف',
                         'due_at': datetime.now(timezone.utc).isoformat(),
                         'timezone': 'UTC', 'test': True})
            if not alarm.deadline:
                raise SystemExit(1)
            while alarm.deadline:
                alarm.update(acknowledged.wait(0.1))
            return
        print('Darona reminder worker running. Keep this process open.', flush=True)
        next_poll = 0.0
        while True:
            alarm.update(acknowledged.is_set())
            acknowledged.clear()
            if time.monotonic() >= next_poll:
                try:
                    heartbeat()
                    # One reminder at a time: do not discard another medicine's details.
                    if not alarm.deadline:
                        details = notify_one(send_notice, return_details=True)
                        if details:
                            alarm.start(details)
                except Exception as exc:
                    print(f'Reminder worker error: {type(exc).__name__}', flush=True)
                next_poll = time.monotonic() + POLL_SECONDS
            time.sleep(0.1)
    except KeyboardInterrupt:
        print('Reminder worker stopped.', flush=True)
    finally:
        try:
            alarm.stop()
        finally:
            if pygame.mixer.get_init():
                pygame.mixer.quit()


if __name__ == '__main__':
    main()
