"""Daroonama: Persian medicine identification and RAG chat (Streamlit)."""

import os
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st
from src.schedule_ui import render_schedule
from src.alarm_settings import active_alarm_details, request_stop, stop_requested
from datetime import datetime
from zoneinfo import ZoneInfo
from html import escape

from src.medicine_lookup import find_medicines
from src.medicine_matcher import match_medicines
from src.ocr import extract_text
from src.conversation_memory import ask_with_memory, recent_history
from src.tts import text_to_speech
from src.chat_history import (create_chat, add_message, get_chats, get_chat,
                              get_messages, update_chat_medicine, rename_chat, delete_chat)


st.set_page_config(
    page_title="دارونا | دستیار هوشمند دارو",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Keep the document LTR so the sidebar stays LEFT; only Persian text is RTL.
st.html("""
<style>

/* Darona light design system — local fonts, no remote assets. */
:root {
  --ink:#17384D; --muted:#526E80; --teal:#0D9488; --teal-dark:#08756C;
  --canvas:#EDF5FA; --paper:#FFFFFF; --line:#D9E7EE; --soft:#E4F5F0;
}
.stApp, [data-testid="stMain"], [data-testid="stHeader"] {background:var(--canvas); color:var(--ink);}
.stApp {font-family:Tahoma,"Segoe UI",sans-serif; color-scheme:light;}
html, body, [data-testid="stMainBlockContainer"] {direction:ltr;}
.block-container {max-width:1040px; padding-top:2rem; padding-bottom:140px;}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp li {direction:rtl;text-align:right;}
.stApp h1,.stApp h2,.stApp h3 {color:var(--ink); letter-spacing:0;}
.stApp [data-testid="stMarkdownContainer"] {line-height:1.9; overflow-wrap:anywhere;}
.stApp [data-testid="stCaptionContainer"] p {color:var(--muted);}
.stApp [data-testid="stWidgetLabel"] {direction:rtl;text-align:right;}
.stApp input,.stApp textarea {font-family:Tahoma,"Segoe UI",sans-serif;direction:rtl;text-align:right;color:var(--ink);}
.stApp [data-baseweb="input"],.stApp [data-baseweb="select"] > div,.stApp [data-baseweb="textarea"] {background:#F8FBFD;border-color:var(--line);border-radius:12px;}
.stApp [data-baseweb="select"] {direction:rtl;color:var(--ink);}
.stApp [data-baseweb="input"]:focus-within,.stApp [data-baseweb="select"]:focus-within {border-color:var(--teal);}
.stApp button {font-family:Tahoma,"Segoe UI",sans-serif;}
.stApp .stButton button,.stApp .stFormSubmitButton button,.stApp [data-testid="stPopoverButton"] {
  min-height:44px;border-radius:12px;border:1px solid var(--line);background:var(--paper);color:var(--ink);font-weight:500;transition:background .15s,border-color .15s,color .15s;
}
.stApp .stButton button:hover:not(:disabled),.stApp .stFormSubmitButton button:hover:not(:disabled),.stApp [data-testid="stPopoverButton"]:hover:not(:disabled) {background:#F0FAF8;border-color:var(--teal);color:var(--teal-dark);}
.stApp button[kind="primary"],.stApp button[data-testid="stBaseButton-primary"] {background:var(--teal);border-color:var(--teal);color:white;}
.stApp button[kind="primary"]:hover:not(:disabled),.stApp button[data-testid="stBaseButton-primary"]:hover:not(:disabled) {background:var(--teal-dark);border-color:var(--teal-dark);color:white;}
.stApp button:focus-visible {outline:3px solid #148CBA;outline-offset:3px;}
.stApp .stButton button:disabled,.stApp .stFormSubmitButton button:disabled {opacity:.55;cursor:not-allowed;}
[data-testid="stSidebar"] {background:#FFFFFF;border-right:1px solid var(--line);}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:1rem;}
[data-testid="stSidebar"] h1 {font-size:1.65rem;color:#155B76;}
[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 {font-size:1rem;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {direction:rtl;text-align:right;}
.st-key-sidebar_navigation [class*="st-key-mode_"] button {min-height:48px;padding:5px;font-size:13px;border-radius:12px;}
.st-key-sidebar_navigation [class*="st-key-mode_"] button[kind="primary"]:disabled,.st-key-sidebar_navigation [class*="st-key-mode_"] button[data-testid="stBaseButton-primary"]:disabled {opacity:1;background:var(--teal);color:white;}
.st-key-sidebar_navigation [class*="st-key-restore_chat_"] button {min-height:42px;text-align:right;direction:rtl;justify-content:flex-start;font-weight:400;border-color:transparent;background:#F5F9FB;}
.st-key-sidebar_navigation [class*="st-key-restore_chat_"] button[kind="primary"],.st-key-sidebar_navigation [class*="st-key-restore_chat_"] button[data-testid="stBaseButton-primary"] {background:var(--soft);color:#125E4E;border-color:#B8E5D4;}
.st-key-sidebar_navigation [data-testid="stPopoverButton"] {min-height:42px;padding:4px;}
.stApp [data-testid="stExpander"] details {border:1px solid var(--line);border-radius:16px;background:var(--paper);overflow:hidden;}
.stApp [data-testid="stExpander"] summary {direction:rtl;min-height:50px;padding:12px 16px;color:#155B76;background:#F8FBFD;font-weight:600;}
.stApp [data-testid="stExpander"] summary:hover {background:#EAF6F4;color:var(--teal-dark);}
.stApp [data-testid="stExpanderDetails"] {padding:12px 16px;}
.stApp [data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--line);border-radius:16px;}
.stApp [data-testid="stForm"] {border-color:var(--line);border-radius:16px;}
.stApp [data-testid="stAlert"] {border-radius:12px;direction:rtl;}
.stApp hr {border-color:var(--line);}
.hero-box {background:#155B76;color:#FFFFFF;border-radius:24px;padding:30px 28px;margin-bottom:18px;}
.hero-box h1 {color:#FFFFFF!important;font-size:clamp(23px,3vw,34px);font-weight:700;margin:10px 0;}
.hero-box p {color:#E3F5F4;font-size:15px;line-height:1.9;margin:0;}
.hero-box small {display:block;text-align:right;color:#D2EBEF;font-size:11px;letter-spacing:1px;}
.medicine-card {background:#E4F7EE;border:1px solid #B8E5D4;border-radius:16px;padding:16px 18px;margin:12px 0;color:#125E4E;direction:rtl;text-align:right;}
.medicine-card .title {font-size:18px;font-weight:700;color:#125E4E;}
.medicine-card .sub {margin-top:6px;font-size:13px;color:#346B5D;}
[class*="st-key-user_bubble_"] {background:#DDF3F2;border:1px solid #BDE6DF;border-radius:22px 22px 6px 22px;padding:16px 20px;margin:12px 0 12px auto;max-width:80%;direction:rtl;text-align:right;}
[class*="st-key-assistant_bubble_"] {background:white;border:1px solid var(--line);border-radius:22px 22px 22px 6px;padding:18px 22px;margin:12px auto 12px 0;max-width:94%;direction:rtl;text-align:right;}
[class*="st-key-user_bubble_"] p,[class*="st-key-assistant_bubble_"] p {line-height:2;font-size:16px;}
[class*="st-key-user_bubble_"] img {border-radius:14px;max-width:100%;}
.source-ref {font-size:13px;color:var(--muted);margin-top:8px;}
.source-ref a {color:var(--teal-dark);}
.st-key-composer_bar {background:white;border:1px solid var(--line);border-radius:22px;padding:10px 12px;box-shadow:0 6px 24px #17384D10;}
.st-key-composer_bar [data-testid="stHorizontalBlock"] {align-items:center;}
.st-key-composer_text input {border:none!important;background:transparent!important;box-shadow:none!important;font-size:16px!important;padding-right:12px!important;}
.st-key-plus_menu button,.st-key-send_button button {border-radius:50%!important;width:46px;min-width:46px;height:46px;padding:0!important;font-size:21px!important;}
.st-key-plus_menu button {background:var(--soft)!important;color:var(--teal-dark)!important;border-color:transparent!important;}
.st-key-send_button button {background:var(--teal)!important;color:white!important;border-color:var(--teal)!important;}
[data-testid="InputInstructions"] {display:none!important;}
.processing-card {direction:rtl;text-align:right;padding:18px 20px;background:white;border:1px solid var(--line);border-radius:20px;margin:12px auto 12px 0;max-width:94%;color:var(--ink);}
.processing-track {height:6px;overflow:hidden;background:var(--soft);border-radius:999px;margin-top:12px;}
.processing-track::before {content:"";display:block;height:100%;width:35%;border-radius:999px;background:var(--teal);animation:processing-move 1.3s ease-in-out infinite alternate;}
@keyframes processing-move {0%{transform:translateX(-170%);}100%{transform:translateX(280%);}}
.st-key-suggested_questions [data-testid="stExpanderDetails"] {max-height:min(320px,42vh);overflow-y:auto;}
.st-key-suggested_questions .stButton button {min-height:48px;font-size:15px;white-space:normal;direction:rtl;}
.st-key-suggested_questions [class*="st-key-speech_suggestion_"] button {background:var(--soft);color:var(--teal-dark);font-size:19px;min-width:44px;}
@media (max-width:768px) {
  .block-container {padding-inline:1rem;}
  .hero-box {padding:22px 18px;}
  [class*="st-key-user_bubble_"],[class*="st-key-assistant_bubble_"] {max-width:100%;padding:14px;}
  .st-key-suggested_questions [data-testid="stExpanderDetails"] {max-height:36vh;}
  .st-key-suggested_questions [class*="st-key-suggestion_pair_"] [data-testid="stHorizontalBlock"] {flex-wrap:nowrap;}
  .st-key-suggested_questions [class*="st-key-suggestion_pair_"] [data-testid="stColumn"]:first-child {flex:0 0 48px!important;min-width:48px!important;}
  .st-key-suggested_questions [class*="st-key-suggestion_pair_"] [data-testid="stColumn"]:last-child {flex:1 1 0!important;min-width:0!important;}
}
@media(prefers-reduced-motion:reduce){.processing-track::before{animation:none;width:100%;opacity:.65;} .stApp button{transition:none;}}

/* Sidebar and portal-based popovers must be styled independently. */
[data-testid="stSidebar"],
[data-testid="stSidebarContent"],
[data-testid="stSidebarHeader"] {
  background:#F7FAFC !important; color:#17384D !important;
}
[data-testid="stSidebar"] {border-right:1px solid #D9E7EE; color-scheme:light;}
[data-testid="stPopoverBody"],
[data-baseweb="popover"] {
  background:#FFFFFF !important; color:#17384D !important;
  color-scheme:light;
}
[data-baseweb="popover"] > div {background:#FFFFFF !important; color:#17384D !important; border-radius:16px;}
[data-testid="stPopoverBody"] {border:1px solid #D9E7EE; border-radius:16px; padding:16px; box-shadow:0 10px 32px #17384D18;}
[data-testid="stPopoverBody"] :is(p,label,h1,h2,h3,[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"]) {color:#17384D !important; direction:rtl; text-align:right;}
[data-testid="stPopoverBody"] :is([data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"] > div) {background:#F5F9FB !important; color:#17384D !important; border-color:#D9E7EE !important; border-radius:12px;}
[data-testid="stPopoverBody"] :is(input,textarea) {background:transparent !important; color:#17384D !important; caret-color:#0D9488;}
[data-testid="stPopoverBody"] input::placeholder {color:#64748B !important;}
[data-testid="stPopoverBody"] :is(.stButton button,.stFormSubmitButton button,[data-testid="stPopoverButton"]) {background:#E4F5F0 !important; color:#125E4E !important; border:1px solid #B8E5D4 !important; border-radius:12px; min-height:44px;}
[data-testid="stPopoverBody"] :is(.stButton button,.stFormSubmitButton button):hover:not(:disabled) {background:#D0EEE6 !important; border-color:#0D9488 !important;}
[data-testid="stPopoverBody"] :is(.stButton button,.stFormSubmitButton button):disabled {opacity:.55; cursor:not-allowed;}
[data-testid="stPopoverBody"] button p {color:inherit !important;}
[data-testid="stPopoverBody"] [class*="st-key-delete_form_"] button {background:#FFF1F2 !important; color:#B91C1C !important; border-color:#FECACA !important;}
[data-testid="stPopoverBody"] [class*="st-key-delete_form_"] button:hover:not(:disabled) {background:#FEE2E2 !important; border-color:#DC2626 !important;}


/* Floating medication reminder — native Streamlit button, no injected JS. */
.st-key-medication_alarm_popup {
    position: fixed !important; top: 50% !important; left: 50% !important;
    right: auto !important; bottom: auto !important; transform: translate(-50%, -50%);
    width: min(500px, calc(100vw - 32px)) !important;
    max-height: calc(100dvh - 32px); overflow-y: auto;
    z-index: 9999; background: #FFFFFF; border: 2px solid #E6B7B7;
    border-radius: 26px; padding: 26px; box-shadow: 0 0 0 5px #B91C1C16, 0 24px 80px #17384D55;
    direction: rtl; text-align: right;
}
.alarm-heading {color:#991B1B; font-size:26px; font-weight:800; padding:16px 12px; text-align:center; background:#FFF1F2; border-radius:16px; border:1px solid #FECACA;}
.alarm-time {color:#155B76; font-size:19px; font-weight:700; text-align:center; margin:12px 0 16px;}
.alarm-detail {background:#EDF5FA; border-radius:14px; padding:12px 16px; margin:10px 0; overflow-wrap:anywhere;}
.alarm-detail small {display:block; color:#526E80; font-size:14px;}
.alarm-detail strong {display:block; color:#17384D; font-size:21px; line-height:1.7; white-space:pre-wrap;}
.alarm-note {font-size:14px; color:#526E80; line-height:1.8; margin:12px 0;}
.stApp .st-key-medication_alarm_popup button {background:#B91C1C!important;color:white!important;border-color:#B91C1C!important;min-height:54px;font-size:17px;border-radius:14px;}

</style>
""")


# ---------------------------------------------------------
# State and conversation management
# ---------------------------------------------------------
STATE_DEFAULTS = {
    "medicine": None,
    "candidates": [],
    "messages": [],
    "chat_id": None,
    "show_schedule": False,
    "schedule_draft": "",
    "schedule_section": "add",
    "history_error": "",
    "pending_question": "",
    "pending_image_bytes": None,
    "identification_error": "",
    "composer_text": "",
    "pending_send": None,
    "pending_response": None,
    "pending_ocr": None,
}

for key, default in STATE_DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default


def ensure_chat(title="گفتگوی جدید"):
    """Create a database conversation only when it has content or a medicine."""
    if st.session_state["chat_id"] is None:
        medicine = st.session_state["medicine"]
        st.session_state["chat_id"] = create_chat(
            title=medicine["name"] if medicine else title,
            medicine_id=medicine["medicine_id"] if medicine else None,
        )
    return st.session_state["chat_id"]


def persist_message(message):
    """Write once, then append the database-backed message to the UI."""
    title = " ".join(message.get("content", "").split())[:80] or "گفتگوی جدید"
    chat_id = ensure_chat(title)
    message_id = add_message(
        chat_id=chat_id, role=message["role"],
        content=message.get("content", ""),
        image_bytes=message.get("image_bytes"), sources=message.get("sources", []),
    )
    st.session_state["messages"].append({**message, "id": message_id})


def clear_chat():
    """Reset the view; saved PostgreSQL conversations remain intact."""
    st.session_state.update({
        "chat_id": None, "medicine": None, "candidates": [], "messages": [],
        "show_schedule": False, "schedule_draft": "", "schedule_section": "add",
        "pending_question": "", "pending_image_bytes": None,
        "identification_error": "", "pending_send": None,
        "pending_response": None, "pending_ocr": None,
        "last_scrolled_count": 0, "tts_audio_cache": {}, "history_error": "",
        "active_audio_key": None, "autoplay_audio_key": None,
    })
    for key in list(st.session_state.keys()):
        if key.startswith("tts_active_"):
            del st.session_state[key]


def new_chat():
    clear_chat()


def restore_chat(chat_id):
    # Load before clearing, so a database failure cannot discard the active view.
    restored = get_chat(chat_id)
    if restored is None:
        raise ValueError("گفتگو پیدا نشد.")
    messages = get_messages(chat_id)
    clear_chat()
    st.session_state["composer_text"] = ""
    st.session_state.update({"chat_id": chat_id, "medicine": restored["medicine"],
                             "messages": messages})


# ---------------------------------------------------------
# OCR, matching and medicine confirmation
# ---------------------------------------------------------
def process_image(uploaded_file):
    """Read an image with PP-OCRv5 and return its medicine candidates."""
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("فقط فایل‌های JPG و PNG پشتیبانی می‌شوند.")

    image_bytes = uploaded_file.getvalue()
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(image_bytes)
            temp_path = tmp.name

        ocr_text = extract_text(temp_path)
        matches = match_medicines(ocr_text=ocr_text, top_k=5)
        return image_bytes, matches
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def identify_image(uploaded_file, question=""):
    image_bytes, matches = process_image(uploaded_file)
    clear_chat()
    st.session_state["candidates"] = matches
    st.session_state["pending_question"] = question
    st.session_state["pending_image_bytes"] = image_bytes
    if not matches:
        st.session_state["identification_error"] = (
            "دارویی از تصویر شناسایی نشد. لطفاً نام دارو را دستی وارد کنید."
        )


def search_name(name, question=""):
    results = find_medicines(name)
    candidates = [
        {
            "medicine_id": item["id"],
            "name": item["name"],
            "source_url": item["source_url"],
        }
        for item in results
    ]
    clear_chat()
    st.session_state["candidates"] = candidates
    st.session_state["pending_question"] = question
    if not candidates:
        st.session_state["identification_error"] = "دارویی با این نام پیدا نشد."


def confirm_medicine(selected_item):
    """Persist the selected drug; return only the pending user input."""
    chat_id = ensure_chat(selected_item["name"])
    update_chat_medicine(chat_id, selected_item["medicine_id"], selected_item["name"])
    st.session_state["medicine"] = dict(selected_item)
    st.session_state["candidates"] = []
    st.session_state["identification_error"] = ""
    question = st.session_state["pending_question"]
    image_bytes = st.session_state["pending_image_bytes"]
    st.session_state["pending_question"] = ""
    st.session_state["pending_image_bytes"] = None
    return question, image_bytes


# ---------------------------------------------------------
# RAG and source references
# ---------------------------------------------------------
def queue_question(question, image_bytes=None):
    """Record the user's message now; answer after the chat has rendered."""
    question = question.strip()
    if not question:
        if image_bytes is not None:
            persist_message({
                "role": "user", "content": "", "image_bytes": image_bytes,
            })
        return

    medicine = st.session_state["medicine"]
    medicine_id = medicine["medicine_id"] if medicine else None
    history = recent_history(st.session_state["messages"])
    persist_message({
        "role": "user", "content": question, "image_bytes": image_bytes,
    })
    st.session_state["pending_response"] = {
        "question": question,
        "medicine_id": medicine_id,
        "medicine_name": medicine["name"] if medicine else None,
        "history": history,
    }


def generate_answer(request):
    """Generate a grounded answer and store it in the current conversation."""
    detected = None
    try:
        result = ask_with_memory(
            question=request["question"],
            medicine_id=request["medicine_id"],
            medicine_name=request.get("medicine_name"),
            history=request.get("history", []),
            top_k=5,
        )
        answer = str(result["answer"])
        sources = result.get("sources", [])
        detected = result.get("resolved_medicine")
    except Exception:
        answer = "در دریافت پاسخ مشکلی پیش آمد. لطفاً دوباره تلاش کنید."
        sources = []

    # A unique text lookup can identify the medicine even without OCR.
    # Keep the existing chat title (including any user rename).
    if detected is not None and st.session_state["medicine"] is None:
        try:
            chat_id = ensure_chat()
            chat = get_chat(chat_id)
            if chat is None:
                raise ValueError("Chat not found")
            update_chat_medicine(chat_id, detected["medicine_id"], chat["title"])
            st.session_state["medicine"] = dict(detected)
            st.session_state["identification_error"] = ""
        except Exception:
            st.session_state["history_error"] = "ثبت داروی شناسایی‌شده در پایگاه داده انجام نشد."

    persist_message({
        "role": "assistant", "content": answer, "sources": sources,
    })


def show_reference(sources):
    """Display a single minimal retrieved-source link."""
    for source in sources or []:
        url = source.get("source_url", "")
        parsed = urlparse(url)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            safe_url = url.replace(")", "%29")
            st.markdown(
                f'<div class="source-ref">📖 <a href="{safe_url}" '
                'target="_blank">منبع دارویی</a></div>',
                unsafe_allow_html=True,
            )
            break


# ---------------------------------------------------------
# Composer callbacks: execute before widget instantiation
# ---------------------------------------------------------
def composer_question():
    return st.session_state.get("composer_text", "").strip()


def handle_send_message():
    """Save the user's prompt and clear the input."""

    question = st.session_state.get(
        "composer_text", ""
    ).strip()

    if not question:
        return

    # Queue the prompt for processing
    st.session_state["pending_send"] = question

    # Clear the chat input safely
    st.session_state["composer_text"] = ""



def queue_ocr(widget_key):
    image = st.session_state.get(widget_key)

    if image is None:
        return

    st.session_state["pending_ocr"] = {
        "image": image,
        "question": composer_question()
    }

    st.session_state["composer_text"] = ""


def handle_upload():
    queue_ocr("upload_image")


def handle_camera():
    queue_ocr("camera_image")



def handle_manual_search():
    name = st.session_state.get("manual_search_name", "").strip()
    if not name:
        return
    search_name(name, question=composer_question())
    st.session_state["composer_text"] = ""


# Queue submitted text *before* rendering: the user's message can be seen
# immediately, even while Ollama is still generating its response.
pending = st.session_state.pop("pending_send", None)
if pending:
    try:
        queue_question(pending)
    except Exception:
        st.session_state["composer_text"] = pending
        st.session_state["history_error"] = "ذخیره پیام انجام نشد. اتصال پایگاه داده را بررسی و دوباره ارسال کنید."


# Suggested questions and shared offline audio playback
SUGGESTED_QUESTIONS = (
    "این دارو برای چیست؟",
    "عوارض جانبی این دارو چیست؟",
    "چه کسانی نباید این دارو را مصرف کنند؟",
    "این دارو با چه داروهایی تداخل دارد؟",
    "این دارو را چگونه نگهداری کنیم؟",
    "هنگام مصرف این دارو چه احتیاط‌هایی لازم است؟",
)


def submit_suggestion(question):
    st.session_state["pending_send"] = question
    st.session_state["composer_text"] = ""
    st.session_state["active_audio_key"] = None


def render_speech(text, item_key, label, help_text, busy=False, player_container=None):
    """One active player per chat; synthesize only on explicit request."""
    rate = f"{st.session_state['tts_speed']:+d}%"
    audio_key = (item_key, rate, text)
    cache = st.session_state.setdefault("tts_audio_cache", {})
    clicked = st.button(label, key=f"speech_{item_key}",
                        help=help_text, disabled=busy,
                        use_container_width=True)
    if clicked:
        st.session_state["active_audio_key"] = None
        try:
            if audio_key not in cache:
                with st.spinner("در حال تولید صدای فارسی..."):
                    cache[audio_key] = text_to_speech(text, voice="male", rate=rate)
                while len(cache) > 20:
                    del cache[next(iter(cache))]
            st.session_state["active_audio_key"] = audio_key
            # Rerender all players so earlier audio is removed as well.
            st.session_state["autoplay_audio_key"] = audio_key
            st.rerun()
        except Exception as error:
            st.error(f"خطا در تولید صدا: {error}")
    if st.session_state.get("active_audio_key") == audio_key and audio_key in cache:
        autoplay = st.session_state.get("autoplay_audio_key") == audio_key
        target = player_container if player_container is not None else st
        target.audio(cache[audio_key], format="audio/wav", autoplay=autoplay)
        if autoplay:
            st.session_state["autoplay_audio_key"] = None


# ---------------------------------------------------------
# Sidebar navigation and settings
# ---------------------------------------------------------
@st.fragment(run_every="1s")
def render_alarm_control():
    """Display a floating reminder card without rerunning the whole chat."""
    try:
        state = active_alarm_details()
        if not state or stop_requested(state['token']):
            return
        token = state['token']
        details = state.get('details') or {}
        medicine = escape(str(details.get('medicine') or 'نام دارو در دسترس نیست'))
        dose = escape(str(details.get('dose') or 'مقدار مصرف در دسترس نیست؛ نسخه را بررسی کنید.'))
        try:
            local = datetime.fromisoformat(details['due_at']).astimezone(ZoneInfo(details['timezone']))
            from src.schedule_ui import jalali_label, fa
            due = escape(jalali_label(local.date()) + ' | ' + fa(local.strftime('%H:%M')) + ' — ' + details['timezone'])
        except (KeyError, ValueError, TypeError):
            due = 'زمان ثبت‌شده در برنامه مصرف را بررسی کنید.'
        title = 'آزمایش زنگ — دارویی مصرف نکنید' if details.get('test') else 'یادآوری مصرف دارو'
        with st.container(key="medication_alarm_popup", border=False):
            st.html(f"""
                <div class="alarm-heading" role="alert">🔔 {title}</div>
                <div class="alarm-time">{due}</div>
                <div class="alarm-detail"><small>نام دارو</small><strong>{medicine}</strong></div>
                <div class="alarm-detail"><small>مقدار مصرف ثبت‌شده طبق نسخه</small><strong>{dose}</strong></div>
                <div class="alarm-note">قبل از مصرف، نسخه و آخرین نوبت مصرف را بررسی کنید. توقف زنگ به معنی ثبت مصرف نیست.</div>
            """)
            if st.button("توقف زنگ هشدار", icon=":material/notifications_off:",
                         key="stop_current_alarm", type="primary", use_container_width=True):
                request_stop(token)
                # Callback execution can occur during either a full or fragment rerun.
                st.rerun()
    except OSError:
        st.caption("وضعیت زنگ قابل دریافت نیست.")


# Main-area fragment remains active in both workspaces, including a collapsed sidebar.
render_alarm_control()


with st.sidebar:
    st.title("✚ دارونا")
    st.caption("دستیار هوشمند اطلاعات دارویی فارسی")
    st.divider()

    nav_busy = bool(st.session_state.get("pending_response") or st.session_state.get("pending_ocr"))
    in_schedule = st.session_state["show_schedule"]
    with st.container(key="sidebar_navigation"):
        chat_tab, schedule_tab = st.columns(2, gap="small")
        with chat_tab:
            if st.button("گفتگو", icon=":material/forum:", key="mode_chat",
                         type="secondary" if in_schedule else "primary",
                         use_container_width=True, disabled=nav_busy or not in_schedule):
                st.session_state["show_schedule"] = False
                st.session_state["composer_text"] = st.session_state.get("schedule_draft", "")
                st.session_state["last_scrolled_count"] = 0
                st.rerun()
        with schedule_tab:
            if st.button("برنامه مصرف", icon=":material/calendar_month:", key="mode_schedule",
                         type="primary" if in_schedule else "secondary",
                         use_container_width=True, disabled=nav_busy or in_schedule):
                st.session_state["schedule_draft"] = st.session_state.get("composer_text", "")
                st.session_state["show_schedule"] = True
                st.session_state["schedule_section"] = "add"
                st.session_state["active_audio_key"] = None
                st.session_state["autoplay_audio_key"] = None
                st.rerun()
        st.divider()
        if in_schedule:
            st.subheader("برنامه مصرف دارو")
            for section, label, icon in (
                ("add", "افزودن دارو", ":material/add_circle:"),
                ("reminders", "یادآوری‌ها", ":material/notifications:"),
                ("manage", "مدیریت برنامه‌ها", ":material/calendar_month:"),
            ):
                if st.button(label, icon=icon, key=f"schedule_nav_{section}",
                             type="primary" if st.session_state["schedule_section"] == section else "secondary",
                             use_container_width=True):
                    st.session_state["schedule_section"] = section
                    st.rerun()
        else:
            if st.button("چت جدید", icon=":material/edit_square:", key="nav_new_chat",
                         use_container_width=True, type="primary", disabled=nav_busy):
                new_chat()
                st.session_state["composer_text"] = ""
                st.rerun()
            st.caption("گفتگوهای اخیر")
            try:
                history = get_chats(limit=50)
            except Exception:
                history = []
                st.error("دریافت تاریخچه از پایگاه داده انجام نشد.")
            if not history:
                st.caption("گفت‌وگوی قبلی وجود ندارد.")
            flash = st.session_state.pop("chat_management_success", None)
            if flash:
                st.success(flash)
            for chat in history:
                chat_id = chat["id"]
                chat_col, menu_col = st.columns([4, 1], gap="small", vertical_alignment="center")
                with chat_col:
                    if st.button(chat["title"], key=f"restore_chat_{chat_id}", use_container_width=True,
                                 type="primary" if chat_id == st.session_state["chat_id"] else "secondary", disabled=nav_busy):
                        try:
                            restore_chat(chat_id)
                        except Exception:
                            st.error("بازیابی گفتگو انجام نشد.")
                        else:
                            st.rerun()
                with menu_col:
                    with st.popover("⋯", help="تغییر عنوان یا حذف گفتگو", disabled=nav_busy, use_container_width=True):
                        st.caption(chat["title"])
                        with st.form(f"rename_form_{chat_id}"):
                            title = st.text_input("عنوان جدید گفتگو", value=chat["title"], max_chars=255,
                                                  key=f"rename_title_{chat_id}")
                            if st.form_submit_button("تغییر عنوان", use_container_width=True):
                                if not title.strip():
                                    st.warning("عنوان گفتگو نباید خالی باشد.")
                                else:
                                    try:
                                        rename_chat(chat_id, title.strip())
                                    except Exception:
                                        st.error("تغییر عنوان انجام نشد.")
                                    else:
                                        st.session_state["chat_management_success"] = "عنوان گفتگو تغییر کرد."
                                        st.rerun()
                        st.divider()
                        with st.form(f"delete_form_{chat_id}"):
                            confirmed = st.checkbox("حذف دائمی این گفتگو را تأیید می‌کنم", key=f"delete_confirm_{chat_id}")
                            if st.form_submit_button("حذف گفتگو", use_container_width=True):
                                if not confirmed:
                                    st.warning("ابتدا حذف گفتگو را تأیید کنید.")
                                else:
                                    try:
                                        delete_chat(chat_id)
                                    except Exception:
                                        st.error("حذف گفتگو انجام نشد.")
                                    else:
                                        if chat_id == st.session_state["chat_id"]:
                                            clear_chat()
                                            st.session_state["composer_text"] = ""
                                        st.session_state["chat_management_success"] = "گفتگو حذف شد."
                                        st.rerun()
    st.divider()

    with st.expander("راهنما و تنظیمات", expanded=False):
        st.subheader("راهنمای استفاده")
        st.markdown("""
    **۱. معرفی دارو**  
    از دکمه **+** کنار نوار گفتگو استفاده کنید.

    **۲. تأیید دارو**  
    داروی صحیح را از فهرست انتخاب کنید.

    **۳. پرسیدن سؤال**  
    درباره داروی انتخاب‌شده یا هر داروی دیگری سؤال بپرسید.
    """)
        st.divider()

        st.subheader("داروی فعلی")
        if st.session_state["medicine"] is not None:
            st.success(f"💊 {st.session_state['medicine']['name']}")
            st.caption("داروی شناسایی‌شده در گفتگو")
        else:
            st.info("هنوز دارویی انتخاب نشده است.")
        st.divider()

        st.subheader("تنظیمات صدا")

        st.slider(
            "سرعت خواندن (%)",
            min_value=-50,
            max_value=50,
            value=0,
            step=10,
            key="tts_speed",
            help="۰ سرعت معمولی است. مقادیر منفی آهسته‌تر هستند.",
        )

        st.caption("🔊 تولید صدای فارسی به‌صورت آفلاین با Piper")
        st.divider()

        st.caption("OCR: PP-OCRv5")
        st.caption("LLM: Gemma 3 Persian")
        st.caption("Database: PostgreSQL + pgvector")
        st.warning("این سامانه آزمایشی است و جایگزین پزشک یا داروساز نیست.")


# ---------------------------------------------------------
# Main screen
# ---------------------------------------------------------
# Schedule occupies the main view without rendering the chat composer.
if st.session_state["show_schedule"]:
    with st.container(border=True):
        render_schedule(st.session_state["medicine"], section=st.session_state["schedule_section"])
    st.stop()

st.html("""
<div class="hero-box">
    <small>MEDICINE INTELLIGENCE • LOCAL AI</small>
    <h1>اطلاعات دارو را ساده‌تر بخوانید</h1>
    <p>داروی خود را با نام یا تصویر معرفی کنید
       و درباره آن به زبان فارسی سؤال بپرسید.</p>
</div>
""")

if st.session_state["history_error"]:
    st.error(st.session_state["history_error"])
    st.session_state["history_error"] = ""

medicine = st.session_state["medicine"]
candidates = st.session_state["candidates"]
if medicine is None and candidates:
    with st.container(border=True):
        st.subheader("تأیید دارو")
        st.write("داروهای احتمالی پیدا شدند. لطفاً داروی صحیح را انتخاب کنید.")
        labels = [
            f"{item['name']} — ID: {item['medicine_id']}"
            for item in candidates
        ]
        selected_index = st.selectbox(
            "انتخاب دارو",
            options=list(range(len(candidates))),
            format_func=lambda index: labels[index],
            key="candidate_selectbox",
        )
        st.caption("نام، مقدار و شکل دارویی را قبل از تأیید بررسی کنید.")
        if st.button("تأیید دارو", type="primary", key="confirm_button"):
            try:
                pending_question, pending_image = confirm_medicine(
                    candidates[selected_index]
                )
                if pending_question.strip():
                    queue_question(pending_question, image_bytes=pending_image)
                elif pending_image is not None:
                    persist_message({
                        "role": "user", "content": "", "image_bytes": pending_image,
                    })
            except Exception:
                st.session_state["history_error"] = "ثبت دارو یا پیام در پایگاه داده انجام نشد."
            st.rerun()
elif medicine is None:
    if st.session_state["identification_error"]:
        st.warning(st.session_state["identification_error"])
    else:
        st.info("سؤال خود را بنویسید یا از دکمه + برای معرفی دارو استفاده کنید.")

medicine = st.session_state["medicine"]
if medicine is not None:
    change_col1, change_col2 = st.columns(
        [5, 1], vertical_alignment="center"
    )
    with change_col1:
        st.markdown(
            f"""
            <div class="medicine-card">
                <div class="title">💊 داروی انتخاب‌شده: {medicine['name']}</div>
                <div class="sub">داروی مرتبط با گفتگو؛ نام، مقدار و شکل دارویی را قبل از زمان‌بندی بررسی کنید.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with change_col2:
        if st.button(
            "تغییر دارو", key="change_medicine", use_container_width=True
        ):
            new_chat()
            st.rerun()

for index, message in enumerate(st.session_state["messages"]):
    if message["role"] == "user":
        with st.container(key=f"user_bubble_{index}", border=False):
            if message.get("image_bytes") is not None:
                st.image(message["image_bytes"], width=300)
            if message.get("content", "").strip():
                st.markdown(message["content"])
    else:
        with st.container(key=f"assistant_bubble_{index}", border=False):
            st.markdown(message["content"])
            show_reference(message.get("sources", []))

            render_speech(
                message["content"], f"answer_{message['id']}",
                "🔊 پخش پاسخ", "شنیدن پاسخ دستیار",
                busy=bool(st.session_state.get("pending_response") or st.session_state.get("pending_ocr")),
            )


# ---------------------------------------------------------
# OCR loading indicator
# ---------------------------------------------------------

ocr_request = st.session_state.get("pending_ocr")

if ocr_request is not None:

    st.html("""
    <div class="processing-card"
         role="status"
         aria-live="polite">

        🔍 در حال بررسی تصویر و شناسایی دارو...

        <div class="processing-track"></div>

    </div>
    """)


# Render progress exactly where the next assistant message will appear.
request = st.session_state.get("pending_response")
if request is not None:
    st.html("""
    <div class="processing-card" role="status" aria-live="polite">
        🥼 در حال پردازش سؤال و آماده‌سازی پاسخ...
        <div class="processing-track"></div>
    </div>
    """)

# =========================================================
# AUTO-SCROLL TO THE LAST MESSAGE (also for image/layout delays)
# =========================================================
message_count = len(st.session_state["messages"])
if (
    message_count > st.session_state.get("last_scrolled_count", 0)
    or st.session_state.get("pending_ocr") is not None
):
    st.session_state["last_scrolled_count"] = message_count
    st.html(
        """
        <div id="chat-scroll-target"></div>
        <script>
        (() => {
            const scrollDown = () => {
                const target = document.getElementById("chat-scroll-target");
                if (!target) return;
                let ancestor = target.parentElement;
                while (ancestor) {
                    const style = getComputedStyle(ancestor);
                    const scrollable = ["auto", "scroll"].includes(style.overflowY);
                    if (scrollable && ancestor.scrollHeight > ancestor.clientHeight) {
                        ancestor.scrollTo({top: ancestor.scrollHeight, behavior: "instant"});
                        return;
                    }
                    ancestor = ancestor.parentElement;
                }
                target.scrollIntoView({behavior: "instant", block: "end"});
            };
            [0, 120, 300, 650].forEach(delay => setTimeout(scrollDown, delay));
        })();
        </script>
        """,
        unsafe_allow_javascript=True,
    )


# ---------------------------------------------------------
# Fixed bottom composer: upload, camera, manual search + text
# ---------------------------------------------------------
with st.bottom:
    with st.container(key="composer_bar", border=False):
        if medicine is not None:
            busy = bool(request is not None or ocr_request is not None)
            with st.container(key="suggested_questions"):
                suggestion_player = st.empty()
                with st.expander("💡 سؤالات پیشنهادی (۶ سؤال)", expanded=False):
                    st.caption("بلندگو: شنیدن سؤال | انتخاب متن: پرسیدن سؤال")
                    # Two columns of question/speaker pairs on wide screens.
                    for row_start in range(0, len(SUGGESTED_QUESTIONS), 2):
                        pair_columns = st.columns(2, gap="small")
                        for offset, pair_column in enumerate(pair_columns):
                            number = row_start + offset
                            if number >= len(SUGGESTED_QUESTIONS):
                                break
                            question = SUGGESTED_QUESTIONS[number]
                            with pair_column:
                                with st.container(key=f"suggestion_pair_{number}"):
                                    speech_col, question_col = st.columns(
                                        [1, 5], gap="small", vertical_alignment="center"
                                    )
                                    with speech_col:
                                        render_speech(
                                            question, f"suggestion_{number}", "🔊",
                                            f"شنیدن سؤال: {question}", busy,
                                            player_container=suggestion_player,
                                        )
                                    with question_col:
                                        st.button(
                                            question, key=f"ask_suggestion_{number}",
                                            on_click=submit_suggestion, args=(question,),
                                            disabled=busy, use_container_width=True,
                                        )
        plus_col, input_col, send_col = st.columns(
            [1, 10, 1], gap="small", vertical_alignment="center"
        )
        with plus_col:
            with st.popover(
                "＋", key="plus_menu", help="افزودن تصویر یا جستجوی دارو"
            ):
                st.markdown("**افزودن دارو**")
                upload_tab, camera_tab, search_tab = st.tabs(
                    ["آپلود", "دوربین", "جستجو"]
                )
                with upload_tab:
                    st.file_uploader(
                        "تصویر دارو را انتخاب کنید",
                        type=["jpg", "jpeg", "png"],
                        key="upload_image",
                    )
                    st.button(
                        "شناسایی تصویر",
                        on_click=handle_upload,
                        use_container_width=True,
                        disabled=st.session_state.get("upload_image") is None,
                    )
                with camera_tab:
                    st.camera_input("از دارو عکس بگیرید", key="camera_image")
                    st.button(
                        "استفاده از عکس",
                        on_click=handle_camera,
                        use_container_width=True,
                        disabled=st.session_state.get("camera_image") is None,
                    )
                with search_tab:
                    st.text_input(
                        "نام دارو",
                        placeholder="مثلاً متفورمین",
                        key="manual_search_name",
                    )
                    st.button(
                        "جستجوی دارو",
                        on_click=handle_manual_search,
                        use_container_width=True,
                    )
        with input_col:
            st.text_input(
                "پیام",
                placeholder="سؤال خود را درباره دارو بنویسید...",
                label_visibility="collapsed",
                key="composer_text",
                on_change=handle_send_message,
            )
        with send_col:
            st.button(
                "↑",
                key="send_button",
                type="primary",
                on_click=handle_send_message,
                use_container_width=True,
            )


# Complete processing after sending the visible user bubble and loading indicator.
# Clearing first prevents duplicate answers when Streamlit reruns.
if request is not None:
    st.session_state["pending_response"] = None
    try:
        generate_answer(request)
    except Exception:
        st.session_state["history_error"] = "ذخیره پاسخ انجام نشد. سؤال شما در تاریخچه محفوظ است."
    st.rerun()


# ---------------------------------------------------------
# Execute queued OCR request
# ---------------------------------------------------------

ocr_request = st.session_state.get("pending_ocr")

if ocr_request is not None:

    # Clear the request to prevent duplicate processing
    st.session_state["pending_ocr"] = None

    try:
        identify_image(
            uploaded_file=ocr_request["image"],
            question=ocr_request["question"]
        )

    except Exception as error:

        st.session_state["identification_error"] = (
            f"خطا در شناسایی دارو: {error}"
        )

    st.rerun()
