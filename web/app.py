import os
import time
from datetime import datetime
import requests
import streamlit as st

OLLAMA = os.getenv("OLLAMA_URL", "http://ollama:11434")
DEFAULT_MODEL = os.getenv("MODEL", "llama3.2:1b")

st.set_page_config(page_title="Chedi IA", layout="wide")

st.markdown(
    """
    <style>
    .stApp { background: #f8fafc; color: #0f172a; }
    section[data-testid="stSidebar"] { background: #0f172a; }
    section[data-testid="stSidebar"] * { color: #f8fafc !important; }
    section[data-testid="stSidebar"] textarea,
    .stApp textarea, .stApp input {
        background: #ffffff !important;
        color: #0f172a !important;
        -webkit-text-fill-color: #0f172a !important;
    }
    .stButton > button, .stDownloadButton > button {
        background: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #94a3b8 !important;
        border-radius: 10px;
        font-weight: 600;
        text-align: left;
    }
    .stButton > button *, .stDownloadButton > button * {
        color: #0f172a !important;
        -webkit-text-fill-color: #0f172a !important;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background: #e0e7ff !important;
        border-color: #4f46e5 !important;
    }
    [data-testid="stChatMessage"] {
        background: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 12px;
    }
    [data-testid="stChatMessage"] * {
        color: #0f172a !important;
        -webkit-text-fill-color: #0f172a !important;
    }
    .hero {
        background: #ffffff;
        border-left: 4px solid #4f46e5;
        padding: 1rem 1.4rem;
        border-radius: 12px;
        margin-bottom: 1rem;
    }
    .meta-bar {
        font-size: 0.85rem;
        color: #334155;
        margin-bottom: 0.8rem;
    }
    </style>
    <div class="hero">
        <h2 style="margin:0;color:#0f172a;">Chedi IA — Assistant Local</h2>
        <p style="margin:4px 0 0;color:#334155;">Docker Compose • Ollama • Streamlit</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "msgs" not in st.session_state:
    st.session_state.msgs = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None
if "last_duration" not in st.session_state:
    st.session_state.last_duration = None


def build_export(messages, model_name, fmt="md"):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if not messages:
        return f"Date : {now_str}\nModele : {model_name}\n\nAucune conversation."

    if fmt == "md":
        lines = [
            "# Conversation Chedi IA",
            f"- **Date :** {now_str}",
            f"- **Modele :** `{model_name}`",
            f"- **Messages :** {len(messages)}",
            "",
            "---",
            "",
        ]
        for m in messages:
            role_label = "Utilisateur" if m["role"] == "user" else "Assistant"
            lines.append(f"### {role_label}")
            lines.append("")
            lines.append(m["content"])
            lines.append("")
        return "\n".join(lines)

    lines = [
        "CONVERSATION Chedi IA",
        f"Date : {now_str}",
        f"Modele : {model_name}",
        f"Messages : {len(messages)}",
        "-" * 40,
        "",
    ]
    for m in messages:
        role_label = "Utilisateur" if m["role"] == "user" else "Assistant"
        lines.append(f"[{role_label}]")
        lines.append(m["content"])
        lines.append("")
    return "\n".join(lines)


with st.sidebar:
    st.markdown("### Parametres")
    model = st.text_input("Modele", value=DEFAULT_MODEL)
    temp = st.slider("Temperature", 0.0, 1.0, 0.7, 0.1)
    if st.button("Effacer", use_container_width=True):
        st.session_state.msgs = []
        st.session_state.last_duration = None
        st.rerun()

    st.markdown("### Exporter la conversation")
    md_content = build_export(st.session_state.msgs, model, fmt="md")
    txt_content = build_export(st.session_state.msgs, model, fmt="txt")
    st.download_button(
        "Telecharger (.md)",
        data=md_content,
        file_name="conversation_ia.md",
        mime="text/markdown",
        use_container_width=True,
    )
    st.download_button(
        "Telecharger (.txt)",
        data=txt_content,
        file_name="conversation_ia.txt",
        mime="text/plain",
        use_container_width=True,
    )

# --- COMPTEUR ET TEMPS DE REPONSE ---
nb_msgs = len(st.session_state.msgs)
nb_tours = nb_msgs // 2
duration_txt = f"{st.session_state.last_duration:.2f} s" if st.session_state.last_duration is not None else "—"
st.markdown(
    f'<div class="meta-bar">Messages : <b>{nb_msgs}</b> ({nb_tours} echange(s)) • Derniere reponse : <b>{duration_txt}</b></div>',
    unsafe_allow_html=True,
)

if not st.session_state.msgs:
    st.markdown("#### Questions rapides")
    questions = [
        "Explique-moi ce qu'est un conteneur Docker simplement.",
        "Quelle est la difference entre un volume Docker et un bind mount ?",
        "Ecris un script Python court pour lire un fichier JSON.",
        "Donne-moi 3 bonnes pratiques pour ecrire un Dockerfile.",
    ]
    cols = st.columns(2)
    for i, q in enumerate(questions):
        if cols[i % 2].button(q, use_container_width=True):
            st.session_state.pending_prompt = q

for m in st.session_state.msgs:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

user_input = st.chat_input("Posez votre question...")
prompt = user_input or st.session_state.pending_prompt
st.session_state.pending_prompt = None

if prompt:
    st.session_state.msgs.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Reflexion..."):
            t0 = time.perf_counter()
            r = requests.post(
                f"{OLLAMA}/api/chat",
                json={"model": model, "messages": st.session_state.msgs, "stream": False, "options": {"temperature": temp}},
                timeout=300,
            )
            st.session_state.last_duration = time.perf_counter() - t0
            data = r.json()
            answer = data["message"]["content"] if "message" in data else f"Erreur : {data.get('error', data)}"
            st.markdown(answer)
            st.session_state.msgs.append({"role": "assistant", "content": answer})
    st.rerun()
