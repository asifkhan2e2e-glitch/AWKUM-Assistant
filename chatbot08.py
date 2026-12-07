"""
AWKUM Assistant - the web page (Phase 6).

Run on your computer:   streamlit run app/streamlit_app.py        (or: streamlit run chatbot08.py)
The Groq key comes from .env, an environment variable, or Streamlit's secrets (GROQ_API_KEY).
"""
import html, os, random, re, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "app" else HERE
for p in (HERE, ROOT / "bot", ROOT / "indexer", ROOT):
    sys.path.insert(0, str(p))

try:                                                   # Streamlit Cloud keeps settings in "secrets"
    for _name in ("GROQ_API_KEY", "CAMPUS_LATLNG"):
        if _name in st.secrets and not os.environ.get(_name):
            os.environ[_name] = str(st.secrets[_name])
except Exception:
    pass

try:
    import brain
except ImportError:                                    # flat folder where the file was renamed
    import chatbot07 as brain


@st.cache_resource(show_spinner="Preparing the university data…")
def ensure_index():
    """On a fresh server the search index may not exist yet: build it from data/docs once."""
    if Path(brain.DB).exists():
        return True
    try:
        try:
            import build_index
        except ImportError:
            import chatbot04 as build_index
        build_index.main()
    except BaseException:                              # the builder exits with a message when there is no data
        return False
    return Path(brain.DB).exists()


def data_updated_label():
    for base in (ROOT, HERE):
        f = base / "data" / "last_run.txt"
        if f.exists():
            txt = f.read_text(encoding="utf-8", errors="ignore").strip()
            if txt:
                return txt
    return ""


st.set_page_config(
    page_title="AWKUM Assistant",
    page_icon="🎓",
    layout="centered",
    initial_sidebar_state="auto",
)

AVATAR = {"assistant": "🎓", "user": "🙂"}
ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
GREETINGS = {
    "morning": [
        "Assalam o Alaikum & good morning! How can I help you today?",
        "Good morning! Ready to help with anything at AWKUM.",
        "Morning! Ask me anything about admissions, fees, or campus life.",
    ],
    "afternoon": [
        "Assalam o Alaikum & good afternoon! What can I help you with?",
        "Good afternoon! Ask away — I'm here to help.",
        "Hey there! Need help with AWKUM admissions, fees, or departments?",
    ],
    "evening": [
        "Assalam o Alaikum & good evening! How can I help?",
        "Good evening! What would you like to look up today?",
        "Hey! Ask me anything about AWKUM, or just say hi.",
    ],
    "night": [
        "Still up? I'm here to help — ask me anything about AWKUM.",
        "Assalam o Alaikum! How can I help you tonight?",
        "Late-night study or admission prep? Let me know what you need!",
    ],
}
SUGGESTIONS = [
    ("💰 Fee structure", "What is the fee structure?", "Semester tuition & dues"),
    ("📋 Merit lists", "Where can I find the latest merit lists?", "BS, MS & PhD lists"),
    ("🎓 Admissions", "How can I apply for admission?", "Apply & eligibility"),
    ("🏛️ Departments", "Which faculties and departments does AWKUM have?", "Faculties & programs"),
    ("🏅 Scholarships", "What scholarships are available?", "Financial aid options"),
    ("🔐 MIS login", "How do I open the MIS portal?", "Results & attendance"),
]
QUICK_SIDEBAR = [
    ("💰 Fee Structure", "What is the fee structure?"),
    ("📋 Merit Lists", "Where can I find the latest merit lists?"),
    ("🎓 Admissions", "How can I apply for admission?"),
    ("🗺️ Campus Directions", "Where is AWKUM Garden Campus located?"),
]
LANG_OPTIONS = {
    "Auto (match my message)": "",
    "English": "English",
    "Roman Urdu": "Roman Urdu (Latin letters, NOT Urdu script)",
    "اردو (Urdu)": "Urdu script (Arabic letters, plain natural Urdu)",
    "پښتو (Pashto)": "Pashto script (plain natural Pashto)",
}

st.markdown("""
<style>
.block-container {max-width: 780px; padding-top: 1.5rem; padding-bottom: 2.5rem;}
.hero {text-align: center; margin: 1.2rem 0 1rem;}
.campus-pill {
    display: inline-block; padding: .28rem .85rem; border-radius: 999px;
    font-size: .78rem; font-weight: 600; letter-spacing: .02em;
    background: rgba(15, 118, 110, 0.14); color: #14b8a6;
    border: 1px solid rgba(20, 184, 166, 0.30); margin-bottom: .65rem;
}
.hero h1 {font-size: 2.15rem; font-weight: 700; margin: .1rem 0 .25rem; letter-spacing: -.02em;}
.hero .sub {opacity: .78; font-size: .96rem; margin: 0 0 .7rem;}
.lang-strip {display: flex; justify-content: center; flex-wrap: wrap; gap: .4rem; margin-top: .35rem;}
.lang-chip {
    font-size: .75rem; padding: .16rem .6rem; border-radius: 999px;
    border: 1px solid rgba(128, 128, 128, 0.25); opacity: .82;
}
.greet-card {
    text-align: center; font-size: 1.08rem; font-weight: 500;
    margin: 1rem 0 1.25rem; padding: .95rem 1.15rem; border-radius: 14px;
    background: rgba(15, 118, 110, 0.08);
    border: 1px solid rgba(20, 184, 166, 0.22);
}
.hint-row {text-align: center; font-size: .82rem; opacity: .7; margin-top: .75rem;}
div[data-testid="stChatMessage"] {
    border-radius: 14px; padding: .65rem .85rem; margin-bottom: .5rem;
    border: 1px solid rgba(128, 128, 128, 0.14);
}
div.stButton > button[kind="secondary"] {
    border-radius: 12px; padding: .6rem .75rem; min-height: 3.1rem;
    border: 1px solid rgba(128, 128, 128, 0.24);
    transition: transform .12s ease, border-color .15s ease, background-color .15s ease;
    text-align: left;
}
div.stButton > button[kind="secondary"]:hover {
    border-color: rgba(20, 184, 166, 0.65);
    transform: translateY(-1px);
}
.rtl {
    direction: rtl; text-align: right; line-height: 2.0; font-size: 1.05rem;
    font-family: 'Noto Nastaliq Urdu', 'Jameel Noori Nastaleeq', 'Segoe UI', Tahoma, sans-serif;
}
.map-card {
    margin-top: .55rem; border-radius: 12px; overflow: hidden;
    border: 1px solid rgba(128, 128, 128, 0.22);
}
.sidebar-badge {
    display: inline-block; font-size: .74rem; padding: .18rem .55rem; border-radius: 999px;
    background: rgba(15, 118, 110, 0.14); color: #14b8a6;
    border: 1px solid rgba(20, 184, 166, 0.28); margin-bottom: .4rem;
}
</style>""", unsafe_allow_html=True)


def pk_now():
    return datetime.now(timezone.utc) + timedelta(hours=5)             # Pakistan time


def greeting():
    h = pk_now().hour
    slot = "morning" if 5 <= h < 12 else "afternoon" if 12 <= h < 17 else "evening" if 17 <= h < 22 else "night"
    return random.choice(GREETINGS[slot])


def is_rtl(text):
    return len(ARABIC.findall(text)) > len(re.findall(r"[A-Za-z]", text))


def rtl_html(text):
    """Urdu / Pashto answers must read right-to-left."""
    t = html.escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^\s<)]+)\)", r'<a href="\2" target="_blank">\1</a>', t)
    t = re.sub(r'(?<!href=")(https?://[^\s<)]+)', r'<a href="\1" target="_blank">\1</a>', t)
    return f'<div class="rtl">{t.replace(chr(10), "<br>")}</div>'


def show(msg):
    if msg["role"] == "assistant" and is_rtl(msg["content"]):
        st.markdown(rtl_html(msg["content"]), unsafe_allow_html=True)
    else:
        st.markdown(msg["content"])
    gmap = msg.get("map")
    if gmap:
        st.markdown('<div class="map-card">', unsafe_allow_html=True)
        components.html(
            f'<iframe src="{html.escape(gmap["embed"])}" width="100%" height="310" style="border:0;" '
            f'loading="lazy" allowfullscreen referrerpolicy="no-referrer-when-downgrade"></iframe>',
            height=316,
        )
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f"[📍 Open route in Google Maps]({gmap['url']})")
    sources = msg.get("sources") or []
    if sources:
        with st.expander(f"🔗 Sources ({len(sources)})"):
            for title, url in sources:
                st.markdown(f"- [{title}]({url})")


def transcribe(audio):
    """Voice question -> text with Groq Whisper (free)."""
    import requests
    key = brain.load_key()
    models = [m for m in brain.available_models() if "whisper" in m]
    model = "whisper-large-v3" if "whisper-large-v3" in models else (models[0] if models else "whisper-large-v3")
    r = requests.post(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("voice.wav", audio.getvalue() if hasattr(audio, "getvalue") else audio.read(), "audio/wav")},
        data={"model": model, "temperature": 0},
        timeout=(10, 60),
    )
    r.raise_for_status()
    return r.json().get("text", "").strip()


if not ensure_index():
    st.error("The university data is not ready yet. Please try again in a few minutes.")
    st.stop()

# ---------- state ----------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "greet" not in st.session_state:
    st.session_state.greet = greeting()
if "pending" not in st.session_state:
    st.session_state.pending = None
if "lang_choice" not in st.session_state:
    st.session_state.lang_choice = "Auto (match my message)"

with st.sidebar:
    st.markdown("### 🎓 AWKUM Assistant")
    st.markdown('<span class="sidebar-badge">Garden Campus • Mardan</span>', unsafe_allow_html=True)
    if st.button("✨ New chat", type="primary", use_container_width=True):
        st.session_state.messages, st.session_state.greet, st.session_state.pending = [], greeting(), None
        st.rerun()

    st.divider()
    lang_label = st.selectbox(
        "🌐 Reply language",
        list(LANG_OPTIONS.keys()),
        key="lang_choice",
        help="Leave on Auto to match whatever language you write in.",
    )
    preferred_lang = LANG_OPTIONS.get(lang_label, "")

    st.markdown("**⚡ Quick topics**")
    for q_label, q_prompt in QUICK_SIDEBAR:
        if st.button(q_label, key=f"sb_{q_label}", use_container_width=True):
            st.session_state.pending = q_prompt
            st.rerun()

    st.divider()
    st.markdown("**🔗 Official links**")
    st.markdown(
        "- [Official Website](https://awkum.edu.pk/)\n"
        "- [News & Notices](https://news.awkum.edu.pk/)\n"
        "- [MIS Student Portal](https://eservices.awkum.edu.pk/)\n"
        "- [Fee Structure](https://awkum.edu.pk/admissions/fee-structure/)\n"
        "- [Admissions](https://awkum.edu.pk/admissions/)"
    )

    updated = data_updated_label()
    st.divider()
    if updated:
        st.caption(f"Data synced: {updated}")
    st.caption(f"Messages in chat: {len(st.session_state.messages)}")

if not brain.load_key():
    st.warning("GROQ_API_KEY is not configured yet. Add it to your `.env` file or Streamlit Secrets to start chatting.")

# ---------- layout: chat on top, (fallback) voice box below it ----------
chat_area = st.container()
voice_area = st.container()

# ---------- input: the search bar has its own microphone button when this Streamlit version supports it ----------
audio, mic_in_bar = None, True
try:
    value = st.chat_input("Ask anything about AWKUM (English, Urdu, Roman Urdu, Pashto)…", accept_audio=True)
except TypeError:                                      # older Streamlit: plain bar + a voice box under the chat
    value, mic_in_bar = st.chat_input("Ask anything about AWKUM…"), False


def _field(v, name):
    got = getattr(v, name, None)
    return got if got is not None else (v.get(name) if hasattr(v, "get") else None)


question = value if isinstance(value, str) or value is None else (_field(value, "text") or None)
if value is not None and not isinstance(value, str):
    audio = _field(value, "audio")
if not mic_in_bar and hasattr(st, "audio_input"):
    with voice_area:
        audio = st.audio_input("🎤 Ask with your voice", key=f"voice{st.session_state.get('voice_n', 0)}")
if audio is not None and not question:
    try:
        with st.spinner("Converting your voice to text…"):
            question = transcribe(audio)                # the question is shown as TEXT, not as a recording
    except Exception:
        st.warning("Sorry, I could not understand the recording. Please try again or type your question.")
    st.session_state.voice_n = st.session_state.get("voice_n", 0) + 1     # clears the voice box for the next time
question = question or st.session_state.pop("pending", None)
st.session_state.pending = None

with chat_area:
    if not st.session_state.messages and not question:
        st.markdown(
            '<div class="hero">'
            '<div class="campus-pill">🏛️ Garden Campus • Mardan</div>'
            '<h1>🎓 AWKUM Assistant</h1>'
            '<p class="sub">Abdul Wali Khan University Mardan — Student Help Desk</p>'
            '<div class="lang-strip">'
            '<span class="lang-chip">English</span>'
            '<span class="lang-chip">Roman Urdu</span>'
            '<span class="lang-chip">اردو</span>'
            '<span class="lang-chip">پښتو</span>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.markdown(f'<div class="greet-card">{html.escape(st.session_state.greet)}</div>', unsafe_allow_html=True)
        cols = st.columns(3)
        for i, (label, suggestion, desc) in enumerate(SUGGESTIONS):
            if cols[i % 3].button(f"{label}\n\n{desc}", key=f"sug{i}", use_container_width=True):
                st.session_state.pending = suggestion
                st.rerun()
        st.markdown(
            '<div class="hint-row">💡 Tip: Ask naturally — whether you want fees, merit lists, MIS help, or just guidance!</div>',
            unsafe_allow_html=True,
        )
    for m in st.session_state.messages:
        with st.chat_message(m["role"], avatar=AVATAR[m["role"]]):
            show(m)

with chat_area:
    if question:
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user", avatar=AVATAR["user"]):
            st.markdown(question)
        with st.chat_message("assistant", avatar=AVATAR["assistant"]):
            slot = st.empty()                                  # the loading box lives here and is removed when the answer is ready
            with slot.container(), st.status("Understanding your question…", expanded=False) as status:   # spinning circle + current step
                try:
                    result = brain.ask(
                        question,
                        history,
                        progress=lambda text: status.update(label=text),
                        preferred_lang=preferred_lang,
                    )
                    status.update(label="Done", state="complete")
                    msg = {"role": "assistant", "content": result["answer"], "sources": result["sources"], "map": result.get("map")}
                except brain.BrainError as e:
                    status.update(label="Something went wrong", state="error")
                    msg = {"role": "assistant", "content": f"Sorry, I could not answer right now. {e}", "sources": []}
                except Exception:
                    status.update(label="Something went wrong", state="error")
                    msg = {"role": "assistant", "content": "Sorry, something went wrong. Please try again in a moment.", "sources": []}
            slot.empty()
            show(msg)
        st.session_state.messages.append(msg)
