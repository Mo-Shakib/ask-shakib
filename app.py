import streamlit as st
from groq import Groq

st.set_page_config(page_title="Chat Assistant", page_icon="💬")

# Hide Streamlit header/footer for a clean iframe embed
st.markdown(
    """
    <style>
    #MainMenu, footer, header {visibility: hidden;}
    .block-container {padding-top: 1rem; padding-bottom: 1rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

SYSTEM_PROMPT = """
You are the official website assistant. Answer visitor questions concisely and helpfully based on this info:
- [Paste your business services, pricing, contact info, and FAQs here]
"""

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hi! How can I help you today?"}
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask a question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        api_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + st.session_state.messages

        stream = client.chat.completions.create(
            model="openai/gpt-oss-20b",  # Or "openai/gpt-oss-120b" / "qwen/qwen3.8-27b"
            messages=api_messages,
            temperature=0.4,
            max_tokens=1024,
            stream=True,
        )

        def stream_generator():
            for chunk in stream:
                content = chunk.choices[0].delta.content
                if content:
                    yield content

        full_response = st.write_stream(stream_generator())
        st.session_state.messages.append({"role": "assistant", "content": full_response})