"""Persian scheduling panel; all schedules are entered by the user."""
from datetime import datetime, timedelta, timezone, time
from zoneinfo import ZoneInfo
import streamlit as st
from contextlib import contextmanager
import jdatetime
from src.medication_schedule import (create_schedule, list_schedules, list_reminders,
                                     mark_taken, cancel_schedule, worker_status)


MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
          'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']
ZONES = {'Asia/Tehran': 'ایران — تهران', 'Europe/Berlin': 'آلمان — برلین',
         'Europe/Amsterdam': 'هلند — آمستردام', 'UTC': 'UTC'}


def fa(value):
    return str(value).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))


def jalali_label(day):
    j = jdatetime.date.fromgregorian(date=day)
    return fa(f'{j.day} {MONTHS[j.month - 1]} {j.year}')


def jalali_picker(label, key, minimum, maximum, default=None, expandable=True):
    """Compact Persian date selectors; return a validated Gregorian date."""
    if maximum < minimum:
        st.error('بازه تاریخ معتبر نیست.')
        return None
    lo = jdatetime.date.fromgregorian(date=minimum)
    hi = jdatetime.date.fromgregorian(date=maximum)
    focus = jdatetime.date.fromgregorian(
        date=default if default is not None and minimum <= default <= maximum else minimum
    )
    st.markdown(f'**{label}**')
    with st.container(border=True):
        year_col, month_col, day_col = st.columns([1, 1.4, 1], gap='small')
        years = list(range(lo.year, hi.year + 1))
        year = year_col.selectbox('سال', years, index=years.index(focus.year),
                                  format_func=fa, key=key+'_compact_year')
        months = list(range(lo.month if year == lo.year else 1,
                            (hi.month if year == hi.year else 12) + 1))
        month = month_col.selectbox('ماه', months,
                                    index=months.index(focus.month) if focus.month in months else 0,
                                    format_func=lambda m: MONTHS[m-1], key=key+'_compact_month')
        length = 31 if month <= 6 else 30 if month <= 11 else (
            30 if jdatetime.date(year, month, 1).isleap() else 29)
        days = [d for d in range(1, length + 1)
                if minimum <= jdatetime.date(year, month, d).togregorian() <= maximum]
        if not days:
            st.warning('در این ماه تاریخ معتبری وجود ندارد.')
            return None
        default_day = (focus.day if default is not None and minimum <= default <= maximum
                       and (year, month) == (focus.year, focus.month) and focus.day in days else None)
        day = day_col.selectbox('روز', days,
                                index=days.index(default_day) if default_day is not None else None,
                                placeholder='روز', format_func=fa, key=key+'_compact_day')
        if day is None or day not in days:
            st.caption('روز را انتخاب کنید.')
            return None
        selected = jdatetime.date(year, month, day).togregorian()
        st.caption('تاریخ انتخاب‌شده: ' + jalali_label(selected))
        return selected


@contextmanager
def accordion_card(form_key, index, title):
    """Keep every field mounted so closing a card never discards widget values."""
    state_key = form_key + '_open_card'
    active = st.session_state.setdefault(state_key, 0) == index
    header_key = f'{form_key}_card_header_{index}'
    body_key = f'{form_key}_card_body_{index}'

    def toggle():
        st.session_state[state_key] = -1 if st.session_state.get(state_key) == index else index

    # Keys are constructed from a database ID and form version (or manual).
    # Use native buttons for keyboard access and callbacks for state updates.
    background = '#155B76' if active else '#E4F5F0'
    foreground = '#FFFFFF' if active else '#17384D'
    st.html(f"""<style>
    .stApp .st-key-{header_key} button {{
        background: {background} !important; color: {foreground} !important;
        border: 2px solid {'#155B76' if active else '#B8DDD7'} !important;
        border-radius: 16px !important; min-height: 60px !important;
        padding: 12px 18px !important; justify-content: flex-start !important;
        direction: rtl; font-weight: 800 !important; font-size: 19px !important;
        box-shadow: 0 3px 8px #17384D12;
    }}
    .stApp .st-key-{header_key} button p {{color:inherit !important; font-weight:800 !important; font-size:18px !important;}}
    .stApp .st-key-{header_key} button:hover {{border-color:#0D9488 !important;}}
    .stApp .st-key-{body_key} {{
        {'display:none !important;' if not active else ''}
        background:#FFFFFF; border:2px solid #B8DDD7; border-radius:16px;
        padding:18px; margin-bottom:8px; box-shadow:0 4px 12px #17384D0D;
    }}
    </style>""")
    with st.container(key=header_key):
        st.button(('▾  ' if active else '◂  ') + title,
                  key=header_key+'_toggle', on_click=toggle, use_container_width=True,
                  help='بستن بخش' if active else 'باز کردن بخش')
    with st.container(key=body_key):
        yield


def render_schedule(medicine=None, section=None):
    """Render a selected page, or all sections for backwards compatibility."""
    st.subheader('برنامه مصرف دارو')
    flash = st.session_state.pop('schedule_save_success', None)
    if flash:
        st.success(flash)
    st.button('به‌روزرسانی وضعیت', key='schedule_refresh')
    st.caption('فقط طبق نسخه پزشک یا دستور داروساز زمان‌بندی کنید. این سامانه دوز یا زمان مصرف تعیین نمی‌کند.')
    try:
        if worker_status():
            st.success('سرویس یادآوری اخیراً فعال بوده است؛ نمایش اعلان به تنظیمات ویندوز وابسته است.')
        else:
            st.warning('سرویس یادآوری فعال نیست. reminder_worker.py را اجرا کنید.')
        schedules = list_schedules()
        reminders = list_reminders()
    except Exception:
        st.error('دریافت برنامه مصرف انجام نشد. اتصال و جداول PostgreSQL را بررسی کنید.')
        return
    if section in (None, 'add'):
        version = st.session_state.get('schedule_form_version', 0)
        med_key = medicine['medicine_id'] if medicine else 'manual'
        key = f'schedule_{med_key}_{version}'
        with st.container():
            # Each section retains its widgets while collapsed.
            with accordion_card(key, 0, '۱. مشخصات دارو'):
                name = st.text_input('نام دارو', value=medicine['name'] if medicine else '', key=key+'_name')
                dose = st.text_input('مقدار مصرف طبق نسخه (همراه با واحد)', key=key+'_dose')
                tz = st.selectbox('منطقه زمانی یادآوری', list(ZONES), format_func=ZONES.get, key='schedule_timezone')
            today = datetime.now(ZoneInfo(tz)).date()

            with accordion_card(key, 1, '۲. ساعت‌های یادآوری'):
                st.caption('تعداد نوبت و ساعت دقیق هر نوبت را مطابق نسخه انتخاب کنید. ساعت‌ها ۲۴ ساعته هستند.')
                count = st.selectbox('تعداد نوبت در روز', list(range(1, 13)), format_func=fa, key=key+'_count_select')
                times = []
                for i in range(count):
                    with st.container(border=True):
                        st.markdown(f'**نوبت {fa(i+1)}**')
                        minute_col, hour_col = st.columns(2)
                        hour = hour_col.selectbox('ساعت', list(range(24)), index=None,
                                                  placeholder='ساعت', format_func=lambda n: fa(f'{n:02d}'),
                                                  key=f'{key}_hour_{i}')
                        minute = minute_col.selectbox('دقیقه', list(range(60)), index=None,
                                                      placeholder='دقیقه', format_func=lambda n: fa(f'{n:02d}'),
                                                      key=f'{key}_minute_{i}')
                        if hour is not None and minute is not None:
                            t = time(hour, minute)
                            times.append(t)
                            st.markdown('**زمان انتخاب‌شده: '+fa(t.strftime('%H:%M'))+'**')
                st.caption(f'{fa(len(times))} از {fa(count)} نوبت تکمیل شده است.')
                if len(times) != len(set(times)):
                    st.warning('ساعت‌های تکراری را تغییر دهید.')

            with accordion_card(key, 2, '۳. بازه مصرف (تقویم شمسی)'):
                maximum = today + timedelta(days=365)
                # Compact Persian date selectors replace the full month grids.
                start = jalali_picker('تاریخ شروع', key+'_start', today, maximum, today, expandable=False)
                st.divider()
                end = jalali_picker('تاریخ پایان طبق نسخه', key+'_end', start or today, maximum, expandable=False)

            with accordion_card(key, 3, '۴. بررسی و ذخیره'):
                complete = len(times) == count and len(set(times)) == count
                st.write('دارو: '+(name.strip() or '—'))
                st.write('مقدار طبق نسخه: '+(dose.strip() or '—'))
                st.write('ساعت‌های یادآوری: '+ ('، '.join(fa(t.strftime('%H:%M')) for t in sorted(times)) or '—'))
                st.write('شروع: '+(jalali_label(start) if start else '—'))
                st.write('پایان: '+(jalali_label(end) if end else '—'))
                st.caption('منطقه زمانی: '+ZONES[tz])
                import hashlib
                signature = hashlib.sha256(repr((name, dose, tz, start, end, times, count)).encode()).hexdigest()[:20]
                confirm = st.checkbox('نام دارو، مقدار، ساعت‌ها و تاریخ‌ها را طبق نسخه بررسی کردم.',
                                      key=key+'_confirm_'+signature)
                ready = bool(name.strip() and dose.strip() and complete and start and end and start <= end and confirm)
                if not ready:
                    st.caption('برای ذخیره، همه اطلاعات و زمان‌ها را تکمیل و تأیید کنید.')
                if st.button('ذخیره برنامه مصرف', type='primary', use_container_width=True,
                             disabled=not ready, key=key+'_save'):
                    try:
                        create_schedule(name.strip(), dose.strip(), start, end, sorted(times), tz)
                    except ValueError as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error('ذخیره برنامه انجام نشد.')
                    else:
                        st.session_state['schedule_save_success'] = f'✅ برنامه مصرف «{name.strip()}» با موفقیت ذخیره شد.'
                        st.session_state['schedule_form_version'] = version + 1
                        st.rerun()
    if section in (None, 'reminders'):
        st.markdown('**یادآوری‌های ۲۴ ساعت گذشته و آینده**')
        if not reminders:
            st.caption('یادآوری ثبت نشده است.')
        now=datetime.now(timezone.utc)
        for rid,name,dose,due,notified,taken,zone in reminders:
            with st.container(border=True):
                st.write(name, '—', dose)
                local = due.astimezone(ZoneInfo(zone))
                st.caption(jalali_label(local.date())+' | '+fa(local.strftime('%H:%M'))+' — '+zone)
                if taken:
                    st.success('مصرف ثبت شده')
                elif due > now:
                    st.info('در انتظار زمان یادآوری')
                else:
                    st.caption('اعلان به ویندوز ارسال شده است.' if notified else 'ارسال اعلان ثبت نشده است.')
                    st.warning('مصرف ثبت نشده؛ در صورت تأخیر، دستور نسخه را بررسی کنید. دوز اضافی مصرف نکنید مگر طبق راهنمای پزشک یا داروساز.')
                    if st.button('ثبت مصرف انجام‌شده',key=f'schedule_taken_{rid}'):
                        try:
                            mark_taken(rid)
                        except Exception:
                            st.error('ثبت مصرف انجام نشد.')
                        else:
                            st.rerun()
    if section in (None, 'manage'):
        with (st.expander('مدیریت برنامه‌ها') if section is None else st.container()):
            if not schedules:
                st.caption('برنامه فعالی ثبت نشده است.')
            for sid,name,dose,start,end,times,zone in schedules:
                st.write(name,'—',dose)
                st.caption(f'{jalali_label(start)} تا {jalali_label(end)} | '+ '، '.join(fa(t.strftime('%H:%M')) for t in times)+' | '+zone)
                confirm=st.checkbox('لغو یادآوری‌های آینده',key=f'schedule_cancel_confirm_{sid}')
                if st.button('لغو برنامه',key=f'schedule_cancel_{sid}',disabled=not confirm):
                    try:
                        cancel_schedule(sid)
                    except Exception:
                        st.error('لغو برنامه انجام نشد.')
                    else:
                        st.rerun()
