import ollama
import streamlit as st
from message import Message
from ollama import chat
from sidebar import sidebar

st.set_page_config(page_title="Chat", page_icon="💬")
st.title("💬 Chat")

if "messages" not in st.session_state:
    st.session_state.messages = []


if "replayIndex" not in st.session_state:
    st.session_state.replayIndex = None


if "chatName" not in st.session_state:
    st.session_state.chatName = None


if "loadedChat" not in st.session_state:
    st.session_state.loadedChat = None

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


def replay(index: int):
    if st.session_state.messages[index].child == None:
        st.session_state.messages[index].child = []
    st.session_state.replayIndex = index


def goBack():
    st.session_state.replayIndex = None


def render_message(message: Message):
    if message.thinking:
        with st.expander("💭 Thinking"):
            st.markdown(message.thinking)

    with st.chat_message(message.role):
        st.markdown(message.content)


def handle_input(messages: list[Message], widths: list[int], text_column: int) -> bool:
    """Read a prompt, show it, and stream the answer. True if something was sent."""
    prompt = st.chat_input("Say something...")
    if not prompt:
        return False

    messages.append(Message(role="user", content=prompt))

    with st.columns(widths)[text_column]:
        render_message(messages[-1])
        getModelAnswer(messages=messages, model=st.session_state.model)

    return True


def messages(messages: list[Message]):
    # History first, so the new exchange appears below it
    for index, message in enumerate(messages):
        col_text, col_button = st.columns([9, 1])

        with col_text:
            render_message(message)

        if message.role == "assistant":
            with col_button:
                st.button("↪️", key=f"replay_{index}", on_click=replay, args=(index,))

    if handle_input(messages, [9, 1], text_column=0):
        if len(messages) <= 5:
            st.session_state.chatName = generateName(messages)
        st.rerun()  # redraw so the new replay button and chat name show up


def replays(original: Message, messages: list[Message]):
    col_button, col_text = st.columns([1, 9])
    with col_button:
        st.button("⬅️", key="replay", on_click=goBack)
    with col_text:
        render_message(original)

    for message in messages:
        with st.columns([1, 9])[1]:
            render_message(message)

    if handle_input(messages, [1, 9], text_column=1):
        st.rerun()


def getModelAnswer(messages: list[Message], model: str):
    actualMessages = [{"role": "system", "content": st.session_state.systemInstructions}]
    actualMessages += [{"role": m.role, "content": m.content} for m in messages]

    # Empty placeholders that get overwritten as chunks arrive
    thinkingBox = None
    if st.session_state.think:
        thinkingBox = st.expander("💭 Thinking", expanded=True).empty()

    with st.chat_message("assistant"):
        contentBox = st.empty()
        contentBox.markdown("⏳")

    stream = chat(
        model=model,
        messages=actualMessages,
        think=st.session_state.think,
        options={"num_ctx": st.session_state.num_ctx, "temperature": st.session_state.temperature},
        stream=True,
    )

    messageThinking = "" if st.session_state.think else None
    messageContent = ""

    for chunk in stream:
        if chunk.message.thinking and thinkingBox:
            messageThinking += chunk.message.thinking
            thinkingBox.markdown(messageThinking)

        if chunk.message.content:
            messageContent += chunk.message.content
            contentBox.markdown(messageContent + "▌")

    contentBox.markdown(messageContent)

    messages.append(
        Message(role="assistant", content=messageContent, thinking=messageThinking)
    )


def generateName(messages: list[Message]) -> str:
    transcript = "\n".join(f"{m.role}: {m.content}" for m in messages)

    response = chat(
        model=st.session_state.model,
        messages=[{
            "role": "user",
            "content": (
                "Give a concise title (max 5 words) for the conversation below. "
                "Reply with the title only.\n\n"
                f"<conversation>\n{transcript}\n</conversation>"
            ),
        }],
        think=False,
    )

    return response.message.content.strip().strip('"')


with st.sidebar:
    sidebar()
        

if __name__ == '__main__':
    if st.session_state.replayIndex != None:
        replays(st.session_state.messages[st.session_state.replayIndex], st.session_state.messages[st.session_state.replayIndex].child)
    else:
        messages(st.session_state.messages)