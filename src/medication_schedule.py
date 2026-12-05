"""Local, single-user medication reminders. No prescribing or AI-derived doses."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from src.database import get_connection


def build_occurrences(start, end, times, tz_name):
    zone = ZoneInfo(tz_name)
    if not 0 <= (end-start).days <= 365:
        raise ValueError('Choose a date range of at most 366 days.')
    if not times or len(times) > 12 or len(set(times)) != len(times):
        raise ValueError('Choose 1–12 distinct times.')
    result = []
    for i in range((end-start).days+1):
        day = start + timedelta(days=i)
        for t in sorted(times):
            local = datetime.combine(day, t, tzinfo=zone)
            utc = local.astimezone(timezone.utc)
            if utc.astimezone(zone).replace(tzinfo=None) != local.replace(tzinfo=None):
                raise ValueError('A selected time does not exist due to a clock change. Choose another time.')
            if local.replace(fold=1).utcoffset() != local.replace(fold=0).utcoffset():
                raise ValueError('A selected time is ambiguous due to a clock change. Choose another time.')
            result.append(utc)
    return result


def create_schedule(name, dose, start, end, times, tz_name):
    if not name.strip() or not dose.strip():
        raise ValueError('Medicine and prescribed dose are required.')
    if start < datetime.now(ZoneInfo(tz_name)).date():
        raise ValueError('Start date cannot be in the past.')
    future = [t for t in build_occurrences(start,end,times,tz_name) if t > datetime.now(timezone.utc)]
    if not future:
        raise ValueError('No future reminder times remain.')
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute('''INSERT INTO medication_schedules(medicine_name,prescribed_dose,start_date,end_date,daily_times,timezone)
                       VALUES (%s,%s,%s,%s,%s,%s) RETURNING id''', (name.strip(),dose.strip(),start,end,list(times),tz_name))
        sid = cur.fetchone()[0]
        cur.executemany('INSERT INTO medication_reminders(schedule_id,due_at) VALUES (%s,%s)', [(sid,t) for t in future])
    return sid


def list_schedules():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute('''SELECT id,medicine_name,prescribed_dose,start_date,end_date,daily_times,timezone FROM medication_schedules WHERE active ORDER BY id DESC''')
        return cur.fetchall()


def list_reminders():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute('''SELECT r.id,s.medicine_name,s.prescribed_dose,r.due_at,r.notified_at,r.taken_at,s.timezone
                       FROM medication_reminders r JOIN medication_schedules s ON s.id=r.schedule_id
                       WHERE s.active AND r.due_at BETWEEN now()-interval '24 hours' AND now()+interval '24 hours'
                       ORDER BY r.due_at,r.id''')
        return cur.fetchall()


def mark_taken(rid):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute('''UPDATE medication_reminders r SET taken_at=now() FROM medication_schedules s
                       WHERE r.id=%s AND r.schedule_id=s.id AND s.active AND r.taken_at IS NULL AND r.due_at<=now()''',(rid,))
        return cur.rowcount == 1


def cancel_schedule(sid):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute('UPDATE medication_schedules SET active=false WHERE id=%s',(sid,))


def worker_status():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT last_seen > now()-interval '60 seconds' FROM medication_worker_status WHERE id=1")
        row=cur.fetchone()
        return bool(row and row[0])


def heartbeat():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute('INSERT INTO medication_worker_status(id,last_seen) VALUES (1,now()) ON CONFLICT(id) DO UPDATE SET last_seen=excluded.last_seen')


def notify_one(send, *, return_details=False):
    # Hold a row lock during notification submission to avoid concurrent workers
    # sending the same occurrence. A crash between submission and commit can repeat it.
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute('''SELECT r.id, s.medicine_name, s.prescribed_dose, r.due_at, s.timezone FROM medication_reminders r JOIN medication_schedules s ON s.id=r.schedule_id
                       WHERE s.active AND r.taken_at IS NULL AND r.notified_at IS NULL
                       AND r.due_at BETWEEN now()-interval '15 minutes' AND now()
                       ORDER BY r.due_at,r.id LIMIT 1 FOR UPDATE OF r, s SKIP LOCKED''')
        row=cur.fetchone()
        if not row:
            return False
        send()
        cur.execute('UPDATE medication_reminders SET notified_at=now() WHERE id=%s',(row[0],))
        return {'reminder_id': row[0], 'medicine': row[1], 'dose': row[2],
                'due_at': row[3].isoformat(), 'timezone': row[4]} if return_details else True
