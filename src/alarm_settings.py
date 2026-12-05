"""Local IPC for the active alarm; stopping one alarm never mutes future alarms."""
import json
import os
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTIVE = ROOT / '.medication_alarm_active.json'
STOP = ROOT / '.medication_alarm_stop.json'


def _write(path, data):
    tmp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        tmp.write_text(json.dumps(data), encoding='utf-8')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _read(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, ValueError):
        return {}


def publish_alarm(seconds, details=None):
    token = uuid.uuid4().hex
    _write(ACTIVE, {'token': token, 'expires': time.time() + seconds, 'details': details or {}})
    return token


def active_alarm_details():
    state = _read(ACTIVE)
    if state.get('expires', 0) > time.time() and state.get('token'):
        return state
    return None


def active_alarm():
    state = active_alarm_details()
    return state['token'] if state else None


def request_stop(token):
    _write(STOP, {'token': token})


def stop_requested(token):
    return bool(token and _read(STOP).get('token') == token)


def clear_alarm(token):
    if token and _read(ACTIVE).get('token') == token:
        ACTIVE.unlink(missing_ok=True)
