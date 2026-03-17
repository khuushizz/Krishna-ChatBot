import os
import json
import requests
import streamlit as st
import tempfile
from dotenv import load_dotenv
from PyPDF2 import PdfReader
from gtts import gTTS
import io

# ---- CHAPTER DATA ----
chapters = [
    {"num": 1, "sanskrit": "[translate:अर्जुन विषाद योग]", "english": "Arjuna Vishada Yoga", "desc": "Arjuna is overwhelmed by sorrow on the battlefield; the stage is set for Krishna’s teachings."},
    {"num": 2, "sanskrit": "[translate:सांख्य योग]", "english": "Sankhya Yoga", "desc": "Krishna teaches about the eternal soul and selfless duty."},
    {"num": 3, "sanskrit": "[translate:कर्म योग]", "english": "Karma Yoga", "desc": "Perform your duty without attachment to results."},
    {"num": 4, "sanskrit": "[translate:ज्ञान कर्म संन्यास योग]", "english": "Jnana Karma Sanyasa Yoga", "desc": "The science of selfless action and God's intervention."},
    {"num": 5, "sanskrit": "[translate:कर्म संन्यास योग]", "english": "Karma Sanyasa Yoga", "desc": "Paths of renunciation and selfless action are compared."},
    {"num": 6, "sanskrit": "[translate:आत्मसंयम योग]", "english": "Atma Samyama Yoga", "desc": "Krishna teaches meditation and discipline of the mind."},
    {"num": 7, "sanskrit": "[translate:ज्ञान विज्ञान योग]", "english": "Jnana Vijnana Yoga", "desc": "The nature of God and the path to realization."},
    {"num": 8, "sanskrit": "[translate:अक्षर ब्रह्म योग]", "english": "Akshara Brahma Yoga", "desc": "The process of dying and the eternal soul."},
    {"num": 9, "sanskrit": "[translate:राजविद्या राजगुह्य योग]", "english": "Raja Vidya Raja Guhya Yoga", "desc": "Divine power and the importance of pure devotion."},
    {"num": 10, "sanskrit": "[translate:विभूति योग]", "english": "Vibhuti Yoga", "desc": "Krishna's divine glories throughout the universe."},
    {"num": 11, "sanskrit": "[translate:विश्व रूप दर्शन योग]", "english": "Vishvarupa Darshana Yoga", "desc": "Krishna shows his universal form."},
    {"num": 12, "sanskrit": "[translate:भक्ति योग]", "english": "Bhakti Yoga", "desc": "The power and qualities of true devotion."},
    {"num": 13, "sanskrit": "[translate:क्षेत्र क्षेत्रज्ञ विभाग योग]", "english": "Kshetra Kshetrajna Vibhaga Yoga", "desc": "Difference between body (field) and soul (knower)."},
    {"num": 14, "sanskrit": "[translate:गुणत्रय विभाग योग]", "english": "Gunatraya Vibhaga Yoga", "desc": "The influence of sattva, rajas, tamas (gunas)."},
    {"num": 15, "sanskrit": "[translate:पुरुषोत्तम योग]", "english": "Purushottama Yoga", "desc": "Nature of the supreme person (Krishna)."},
    {"num": 16, "sanskrit": "[translate:दैवासुर संपद विभाग योग]", "english": "Daivasura Sampad Vibhaga Yoga", "desc": "Divine and demoniac qualities compared."},
    {"num": 17, "sanskrit": "[translate:श्रद्धात्रय विभाग योग]", "english": "Shraddha Traya Vibhaga Yoga", "desc": "Three kinds of faith and their effect on destiny."},
    {"num": 18, "sanskrit": "[translate:मोक्ष संन्यास योग]", "english": "Moksha Sanyasa Yoga", "desc": "Summary of Gita teachings; renunciation and liberation."},
]

# ---- ENVIRONMENT ----
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
)

# ---- SESSION STATE ----
if "krishna_response" not in st.session_state:
    st.session_state.krishna_response = ""
if "extracted_text" not in st.session_state:
    st.session_state.extracted_text = ""
if "gita_quiz" not in st.session_state:
    st.session_state.gita_quiz = ""
if "play_response_audio" not in st.session_state:
    st.session_state.play_response_audio = False
if "play_quiz_audio" not in st.session_state:
    st.session_state.play_quiz_audio = False
if "play_custom_audio" not in st.session_state:
    st.session_state.play_custom_audio = False
if "custom_text" not in st.session_state:
    st.session_state.custom_text = ""

# ---- HELPERS ----
def make_api_request(url, headers, data):
    try:
        response = requests.post(url, json=data, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error contacting Gemini API: {str(e)}")
        return None

def get_gemini_response(prompt):
    if not GEMINI_API_KEY:
        return "Error: Gemini API key not found in environment variables."
    headers = {"Content-Type": "application/json"}
    data = {"contents": [{"parts": [{"text": prompt}]}]}
    response_data = make_api_request(GEMINI_API_URL, headers, data)
    if response_data:
        try:
            return response_data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError):
            return "Error: Unexpected response format from Gemini API."
    return "Failed to get response from Gemini API."

def get_krishna_response(prompt):
    full_prompt = (
        "You are Lord Shri Krishna from the Bhagavad Gita. "
        "Answer every question using spiritual wisdom, referencing Hindu philosophy, "
        "the Bhagavad Gita, and using gentle, guiding language as Krishna would. "
        "If possible, quote or reference relevant shlokas. "
        "Here is the question: \n" + prompt
    )
    return get_gemini_response(full_prompt)

def extract_text_from_pdf(pdf_file):
    try:
        text = ""
        pdf_reader = PdfReader(pdf_file)
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        st.error(f"Error extracting text from PDF: {str(e)}")
        return ""

def generate_quiz(text):
    prompt = (
        "You are Shri Krishna, the spiritual teacher of the Bhagavad Gita. "
        "Based on the following passage, generate 5 multiple-choice questions "
        "that test knowledge of Hindu spiritual concepts and Gita teachings. "
        "After each question, give the correct answer and explain it in a spiritual way as Krishna would.\n"
        + text
    )
    return get_gemini_response(prompt)

def text_to_speech(text, lang="en"):
    if not text or len(text.strip()) == 0:
        st.warning("No text to convert to speech.")
        return None
    try:
        tts = gTTS(text=text, lang=lang, slow=False)
        audio_bytes = io.BytesIO()
        tts.write_to_fp(audio_bytes)
        audio_bytes.seek(0)
        return audio_bytes
    except Exception as e:
        st.error(f"Error generating speech: {str(e)}")
        return None

# ---- CALLBACKS ----
def on_get_answer_click():
    user_input = st.session_state.user_input
    if user_input:
        with st.spinner("Fetching Krishna's answer..."):
            st.session_state.krishna_response = get_krishna_response(user_input)

def on_listen_response_click():
    st.session_state.play_response_audio = True

def on_generate_quiz_click():
    if st.session_state.extracted_text:
        with st.spinner("Generating spiritual quiz..."):
            st.session_state.gita_quiz = generate_quiz(st.session_state.extracted_text)

def on_listen_quiz_click():
    st.session_state.play_quiz_audio = True

def on_speak_custom_text_click():
    st.session_state.custom_text = st.session_state.tts_text
    st.session_state.play_custom_audio = True

# ---- UI ----
st.title("Krishna Chatbot: Wisdom of the Bhagavad Gita🕉️")
st.markdown(
    "Ask Lord [श्रीकृष्ण] (Shri Krishna) any question about life, spirituality, or Hinduism. Receive deep spiritual answers from the [भगवद्गीता] (Bhagavad Gita)."
)
st.markdown("""
<style>

/* ====== APP BACKGROUND ====== */
html, body, [class*="css"]  {
    background: linear-gradient(145deg, #0a0f2c, #000814, #0a0f2c) !important;
    background-attachment: fixed !important;
    color: #f7d774 !important;
}

/* Soft golden glow */
body {
    box-shadow: inset 0 0 200px rgba(255, 215, 0, 0.05);
}

/* ====== MAIN CONTAINER ====== */
section.main > div {
    background: rgba(10, 10, 25, 0.6) !important;
    padding: 25px;
    border-radius: 14px;
    border: 1px solid rgba(255, 215, 0, 0.3);
    backdrop-filter: blur(4px);
}

/* ====== HEADERS ====== */
h1, h2, h3 {
    color: #ffd95a !important;
    text-shadow: 0px 0px 12px rgba(255, 200, 60, 0.55);
}

/* ====== TEXT INPUTS ====== */
textarea, input {
    background-color: rgba(20, 20, 40, 0.7) !important;
    color: #fce9a0 !important;
    border: 1px solid rgba(255, 215, 0, 0.4) !important;
    border-radius: 10px !important;
}

/* ====== DROPDOWNS ====== */
.stSelectbox div[data-baseweb="select"] {
    background-color: rgba(20, 20, 40, 0.7) !important;
    color: #fce9a0 !important;
    border: 1px solid rgba(255, 215, 0, 0.4) !important;
    border-radius: 10px !important;
}

/* ====== BUTTONS ====== */
.stButton>button {
    background: linear-gradient(90deg, #d4af37, #f7d774);
    color: #000;
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: bold;
    border: none;
    transition: 0.3s ease;
}

.stButton>button:hover {
    background: linear-gradient(90deg, #ffdf66, #ffe899);
    box-shadow: 0px 0px 14px rgba(255, 215, 100, 0.7);
}

/* ====== SIDEBAR ====== */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d122b, #000a18);
    border-right: 1px solid rgba(255, 215, 0, 0.3);
}

[data-testid="stSidebar"] * {
    color: #f7d774 !important;
}

/* Sidebar buttons */
[data-testid="stSidebar"] .stButton > button {
    background: linear-gradient(90deg, #d4af37, #f7d774);
    color: black;
    border-radius: 10px;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: #ffe899;
}

</style>
""", unsafe_allow_html=True)


# SIDEBAR: Docs & TTS
st.sidebar.header("Upload Bhagavad Gita / Spiritual PDF")
uploaded_files = st.sidebar.file_uploader("Upload PDF", type=["pdf"], accept_multiple_files=True)
if st.sidebar.button("Today's Gita Verse"):
    verse_sanskrit = "[कर्मण्येवाधिकारस्ते मा फलेषु कदाचन।]"
    verse_translation = "(You have the right to perform your prescribed duties, but you are not entitled to the fruits of your actions.)"
    st.sidebar.markdown(verse_sanskrit)
    st.sidebar.markdown(verse_translation)
st.sidebar.header("Text-to-Speech Language")
tts_language = st.sidebar.selectbox(
    "Select Language",
    options=[
        "English", "Hindi", "Spanish", "French", "German", "Italian", "Portuguese", "Chinese"
    ]
)
language_codes = {
    "English": "en", "Hindi": "hi", "Sanskrit": "sa",
    "Spanish": "es", "French": "fr", "German": "de",
    "Italian": "it", "Portuguese": "pt", "Chinese": "zh-CN"
}

# PDF Processing
if uploaded_files:
    for uploaded_file in uploaded_files:
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(uploaded_file.read())
            temp_file_path = temp_file.name
        extracted_text = extract_text_from_pdf(temp_file_path)
        st.session_state.extracted_text = extracted_text
        st.text_area("Extracted Gita Text", extracted_text, height=200)
        try:
            os.unlink(temp_file_path)
        except:
            pass

# ---- CHAPTERS SECTION ----
st.markdown("## Explore All 18 Chapters of the [भगवद्गीता] (Bhagavad Gita)")
chapter_options = [f"Chapter {c['num']}: {c['english']} {c['sanskrit']}" for c in chapters]
selected_idx = st.selectbox("Select a chapter to view summary and ask Krishna:", range(18), format_func=lambda i: chapter_options[i])
selected_chap = chapters[selected_idx]
st.markdown(f"### {selected_chap['sanskrit']} ({selected_chap['english']})")
st.write(selected_chap['desc'])
with st.expander("Ask Krishna about this chapter:"):
    chap_query = st.text_area("What do you want to ask about this chapter?", key="chapter_query")
    if st.button("Ask Shri Krishna", key="chapter_ask"):
        if chap_query:
            full_prompt = (
                f"This question is about Chapter {selected_chap['num']} ({selected_chap['english']}): {selected_chap['desc']}.\n"
                f"User's question: {chap_query}"
            )
            answer = get_krishna_response(full_prompt)
            st.markdown("**Shri Krishna's Guidance:**")
            st.write(answer)

# ---- CHATBOT ----
st.text_input("Ask Lord Krishna:", key="user_input")
st.button("Get Krishna's Answer", on_click=on_get_answer_click)
if st.session_state.krishna_response:
    st.subheader("Shri Krishna's Spiritual Answer:")
    st.write(st.session_state.krishna_response)
    col1, _ = st.columns([1, 5])
    with col1:
        st.button("🔊 Listen", key="listen_response_button", on_click=on_listen_response_click)
    if st.session_state.play_response_audio:
        lang_code = language_codes.get(tts_language, "en")
        with st.spinner("Generating audio..."):
            response_text = st.session_state.krishna_response
            if len(response_text) > 5000:
                response_text = response_text[:5000] + "..."
            audio_bytes = text_to_speech(response_text, lang=lang_code)
            if audio_bytes:
                st.audio(audio_bytes, format="audio/mp3")
            else:
                st.error("Failed to generate audio.")
        st.session_state.play_response_audio = False



# ---- TTS SECTION ----
st.subheader("Speak Any Spiritual Text Aloud")
st.text_area("Enter any Gita verse, Sanskrit, or spiritual text:", height=100, key="tts_text")
st.button("🔊 Speak Text", on_click=on_speak_custom_text_click)
if st.session_state.play_custom_audio and st.session_state.custom_text:
    lang_code = language_codes.get(tts_language, "en")
    with st.spinner("Converting text to speech..."):
        audio_bytes = text_to_speech(st.session_state.custom_text, lang=lang_code)
        if audio_bytes:
            st.audio(audio_bytes, format="audio/mp3")
    st.session_state.play_custom_audio = False
