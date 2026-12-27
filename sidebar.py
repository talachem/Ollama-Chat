import streamlit as st
import ollama
from message import Message
import os
import time
import json

systemPrompt = (
    "Your are an assisstant."
)


THINK_OPTIONS = {"Off": False, "On": True, "Low": "low", "Medium": "medium", "High": "high"}


if "model" not in st.session_state:
    st.session_state.model = None

if "think" not in st.session_state:
    st.session_state.think = None

if "temperature" not in st.session_state:
    st.session_state.temperature = None

if "num_ctx" not in st.session_state:
    st.session_state.num_ctx = None

if "systemInstructions" not in st.session_state:
    st.session_state.systemInstructions = None

def sidebar():
    st.header("Settings")
    chatsSidebar, modelsSidebar = st.tabs(["Chats", "Models"])

    models = getModels()

    if not models:
        st.error("No Models")
        st.stop()

    with modelsSidebar:
        st.session_state.model = st.selectbox("Model", models)

        with st.expander("Advanced"):
            think_label = st.selectbox(
                "Thinking",
                list(THINK_OPTIONS),
                help="Off = answer directly. On = reasoning models (qwen3, deepseek-r1, ...) think first "
                        "and the reasoning is shown in a collapsible box. Low/Medium/High only work with "
                        "gpt-oss. Models without thinking support raise an error if thinking is on.",
            )
            st.session_state.think = THINK_OPTIONS[think_label]
            st.session_state.temperature = st.slider("Temperature", 0.0, 1.5, 0.8, 0.05)
            st.session_state.num_ctx = st.select_slider(
                "Context window (tokens)",
                options=range(32768, 11*32768, 32768),
                value=32768,
                help="Bigger remembers more of the conversation but uses more memory.",
            )

        st.session_state.systemInstructions = st.text_area("System Prompt", value=systemPrompt, height=300,
                                        label_visibility="collapsed")

        with chatsSidebar:
            st.button("New Chat", use_container_width=True, on_click=newChat)
            st.button("Save Chat", use_container_width=True, on_click=saveChat)
            st.markdown("## Chat History")
            col_load, col_delete = st.columns([9, 1])
            for (root, dirs, files) in os.walk("chats"):
                for f in files[::-1]:
                    if f.endswith(".json"):
                        name = f.partition("--")[-1].replace(".json", "")
                        with col_load:
                            st.button(name, key=f, use_container_width=True, on_click=loadChat, args=(f"chats/{f}",))

                        with col_delete:
                            if st.button("", icon=":material/delete:", key=f"delete_{f}"):
                                confirmDelete(f, name)


def getModels():
    try:
        models = ollama.list()["models"]
        names = []
        for m in models:
            try:
                names.append(m["model"])
            except (KeyError, TypeError):
                names.append(m["model"])
        return names
    except:
        return []


def newChat():
    st.session_state.messages = []
    st.session_state.replayIndex = None
    st.session_state.loadedChat = None
    st.session_state.chatName = None


def saveChat():
    isdir = os.path.isdir("chats")
    if not isdir:
        os.mkdir("chats")

    if st.session_state.loadedChat:
        ts = time.time()
        json_str = {
            "name": st.session_state.chatName,
            "timestamp": str(ts),
            "chat": [message.asDict for message in st.session_state.messages]
        }

        if os.path.exists(st.session_state.loadedChat):
            os.remove(st.session_state.loadedChat)
        with open(f"chats/{ts}--{st.session_state.chatName}.json", "w") as f:
            json.dump(json_str, f, indent=4)
    else:
        ts = time.time()
        json_str = {
            "name": st.session_state.chatName,
            "timestamp": str(ts),
            "chat": [message.asDict for message in st.session_state.messages]
        }
        with open(f"chats/{ts}--{st.session_state.chatName}.json", "w") as f:
            json.dump(json_str, f, indent=4)
    

def loadChat(file):
    with open(file, 'r') as f:
        d = json.load(f)

    st.session_state.messages = [Message.fromDict(dic) for dic in d["chat"]]
    st.session_state.chatName = d["name"]
    st.session_state.loadedChat = file


@st.dialog("Delete chat?")
def confirmDelete(file: str, name: str):
    st.write(f"**{name}** will be permanently deleted.")
    col_cancel, col_confirm = st.columns(2)

    with col_cancel:
        if st.button("Cancel", use_container_width=True):
            st.rerun()

    with col_confirm:
        if st.button("Delete", type="primary", use_container_width=True):
            deleteChat(file)
            st.rerun()


def deleteChat(file: str):
    if os.path.exists(file):
        os.remove(file)

    # If the open chat was deleted, start a fresh one
    if st.session_state.get("loadedChat") == file:
        newChat()
        st.session_state.loadedChat = None