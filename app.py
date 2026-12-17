import os
import uuid
import time
import io
import streamlit as st
from dotenv import load_dotenv
from PIL import Image
from pypdf import PdfReader
from pptx import Presentation
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

st.set_page_config(page_title="AI Workspace", page_icon="✨", layout="wide")

# Dark Theme styling
st.markdown("""
<style>
    .stApp, [data-testid="stAppViewContainer"] {
        background-color: #181818 !important;
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] {
        background-color: #111111 !important;
        border-right: 1px solid #282828 !important;
    }
    [data-testid="stSidebar"] button,
    [data-testid="stSidebar"] [data-testid="baseButton-secondary"] {
        background-color: #212121 !important;
        color: #FFFFFF !important;
        border: 1px solid #3a3a3a !important;
        border-radius: 8px !important;
        text-align: left !important;
        padding: 8px 12px !important;
        margin-bottom: 4px !important;
    }
    [data-testid="stSidebar"] button:hover,
    [data-testid="stSidebar"] [data-testid="baseButton-secondary"]:hover {
        background-color: #2f2f2f !important;
        border-color: #555555 !important;
    }
    [data-testid="stSidebar"] button p, 
    [data-testid="stSidebar"] button span {
        color: #FFFFFF !important;
    }
    div[data-testid="stBottom"], [data-testid="stBottomBlockContainer"] {
        background-color: #181818 !important;
    }
    [data-testid="stChatInput"], 
    [data-testid="stChatInputContainer"], 
    [data-testid="stChatInput"] [data-baseweb="textarea"] {
        background-color: #212121 !important;
        border-color: #3e3e3e !important;
        border-radius: 12px !important;
    }
    [data-testid="stChatInput"] textarea {
        background-color: #212121 !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-size: 15px !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #888888 !important;
        -webkit-text-fill-color: #888888 !important;
    }
    [data-testid="stChatInput"] button svg {
        fill: #FFFFFF !important;
    }
    h1, h2, h3, h4, h5, h6, p, li, span {
        color: #ECECEC !important;
    }
    pre, code, div[data-testid="stCodeBlock"] {
        background-color: #0d1117 !important;
        border: 1px solid #30363d !important;
        color: #e6edf3 !important;
    }
    [data-testid="stFileUploader"] {
        background-color: #1e1e1e !important;
        border: 1px dashed #3a3a3a !important;
        border-radius: 10px !important;
        padding: 6px !important;
    }
</style>
""", unsafe_allow_html=True)

if not API_KEY:
    st.error("Missing Gemini API Key! Please verify GEMINI_API_KEY in your .env file.")
    st.stop()

# ----------------- SESSION STATE ----------------- #
if "all_chats" not in st.session_state:
    st.session_state.all_chats = {}

if "current_chat_id" not in st.session_state:
    default_id = str(uuid.uuid4())
    st.session_state.current_chat_id = default_id
    st.session_state.all_chats[default_id] = {
        "title": "New Chat",
        "messages": []
    }

# ----------------- SIDEBAR ----------------- #
with st.sidebar:
    st.markdown("### 💬 Workspace")

    if st.button("➕ New Chat", use_container_width=True):
        new_id = str(uuid.uuid4())
        st.session_state.current_chat_id = new_id
        st.session_state.all_chats[new_id] = {
            "title": "New Chat",
            "messages": []
        }
        st.rerun()

    st.markdown("---")
    st.markdown("#### **Attach Media / Documents**")
    uploaded_file = st.file_uploader(
        "Upload PDF, PPTX, Images, CSV, TXT:",
        type=["pdf", "pptx", "png", "jpg", "jpeg", "txt", "csv"],
        key="file_upload"
    )

    st.markdown("---")
    st.markdown("#### **Recent Chats**")

    for chat_id, chat_data in list(st.session_state.all_chats.items()):
        col_title, col_del = st.columns([0.82, 0.18])
        label = f"💬 {chat_data['title']}"
        if chat_id == st.session_state.current_chat_id:
            label = f"▶ {chat_data['title']}"

        with col_title:
            if st.button(label, key=f"btn_{chat_id}", use_container_width=True):
                st.session_state.current_chat_id = chat_id
                st.rerun()

        with col_del:
            if st.button("✕", key=f"del_{chat_id}", help="Delete chat"):
                del st.session_state.all_chats[chat_id]
                if not st.session_state.all_chats:
                    fresh_id = str(uuid.uuid4())
                    st.session_state.all_chats[fresh_id] = {"title": "New Chat", "messages": []}
                    st.session_state.current_chat_id = fresh_id
                else:
                    st.session_state.current_chat_id = list(st.session_state.all_chats.keys())[0]
                st.rerun()

# ----------------- MAIN WORKSPACE ----------------- #
current_chat = st.session_state.all_chats[st.session_state.current_chat_id]

for msg in current_chat["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Bottom Chat Input Bar
if prompt := st.chat_input("Message your assistant..."):
    if len(current_chat["messages"]) == 0:
        short_title = prompt.strip()[:24] + ("..." if len(prompt.strip()) > 24 else "")
        current_chat["title"] = short_title

    attached_parts = []
    file_display_info = ""

    if uploaded_file is not None:
        filename = uploaded_file.name
        file_ext = filename.split(".")[-1].lower()

        if file_ext in ["png", "jpg", "jpeg"]:
            image = Image.open(uploaded_file)
            buffered = io.BytesIO()
            img_format = image.format if image.format else "PNG"
            image.save(buffered, format=img_format)
            img_bytes = buffered.getvalue()
            mime = f"image/{file_ext if file_ext != 'jpg' else 'jpeg'}"
            attached_parts.append(types.Part.from_bytes(data=img_bytes, mime_type=mime))
            file_display_info = f"🖼️ *Attached Image: `{filename}`*\n\n"

        elif file_ext == "pdf":
            reader = PdfReader(uploaded_file)
            pdf_text = ""
            for idx, page in enumerate(reader.pages):
                extracted = page.extract_text()
                if extracted:
                    pdf_text += f"\n--- Page {idx + 1} ---\n{extracted}\n"
            attached_parts.append(types.Part.from_text(text=f"[Attached PDF '{filename}':\n{pdf_text}]"))
            file_display_info = f"📄 *Attached PDF: `{filename}`*\n\n"

        elif file_ext == "pptx":
            prs = Presentation(uploaded_file)
            ppt_text = ""
            for idx, slide in enumerate(prs.slides):
                slide_lines = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_lines.append(shape.text.strip())
                if slide_lines:
                    ppt_text += f"\n--- Slide {idx + 1} ---\n" + "\n".join(slide_lines) + "\n"
            attached_parts.append(types.Part.from_text(text=f"[Attached PPTX '{filename}':\n{ppt_text}]"))
            file_display_info = f"📊 *Attached Presentation: `{filename}`*\n\n"

        elif file_ext in ["txt", "csv"]:
            raw_text = uploaded_file.getvalue().decode("utf-8", errors="replace")
            attached_parts.append(types.Part.from_text(text=f"[Attached File '{filename}':\n{raw_text}]"))
            file_display_info = f"📋 *Attached File: `{filename}`*\n\n"

    display_content = f"{file_display_info}{prompt}"
    current_chat["messages"].append({"role": "user", "content": display_content})
    with st.chat_message("user"):
        st.markdown(display_content)

    # ----------------- ASSISTANT DYNAMIC CALL ----------------- #
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        client = genai.Client(api_key=API_KEY)

        # Explicit modern endpoints as indicated by the API
        MODELS_TO_TRY = [
            "gemini-3.5-flash-lite",
            "gemini-3.8-flash"
        ]

        formatted_contents = []
        for i, m in enumerate(current_chat["messages"]):
            if i == len(current_chat["messages"]) - 1 and attached_parts:
                all_parts = attached_parts + [types.Part.from_text(text=prompt)]
                formatted_contents.append(types.Content(role="user", parts=all_parts))
            else:
                formatted_contents.append(
                    types.Content(
                        role="user" if m["role"] == "user" else "model",
                        parts=[types.Part.from_text(text=m["content"])]
                    )
                )

        full_response = ""
        success = False
        last_error = None

        with st.spinner("Thinking..."):
            for model_name in MODELS_TO_TRY:
                for attempt in range(2):
                    try:
                        response = client.models.generate_content(
                            model=model_name,
                            contents=formatted_contents,
                            config=types.GenerateContentConfig(
                                system_instruction=(
                                    "You are an executive-level, clear, and highly capable AI assistant. "
                                    "Format answers cleanly with Markdown, bullet points, and code blocks."
                                )
                            )
                        )
                        if response.text:
                            full_response = response.text
                            success = True
                            break
                    except Exception as e:
                        last_error = e
                        err_str = str(e).lower()
                        # If model is unavailable (503), rate-limited (429), or retired (404), switch
                        if any(k in err_str for k in ["503", "unavailable", "429", "quota", "not_found", "404"]):
                            time.sleep(1)
                            continue
                        break
                if success:
                    break

        if success:
            message_placeholder.markdown(full_response)
            current_chat["messages"].append({"role": "assistant", "content": full_response})
        else:
            st.error(f"Error connecting to models: {last_error}")