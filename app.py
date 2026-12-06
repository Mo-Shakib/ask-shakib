import streamlit as st
from groq import Groq

from site_loader import load_website_knowledge

st.set_page_config(page_title="Mini Shakib", page_icon="💬")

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


@st.cache_data(ttl=3600, show_spinner=False)
def get_website_context() -> str:
    return load_website_knowledge()


client = Groq(api_key=st.secrets["GROQ_API_KEY"])
website_context = get_website_context()

SYSTEM_PROMPT = f"""You are Mini Shakib, the official website assistant for Md Shakib Molla (https://shakibmolla.com/).

Instructions:
- Answer visitor questions concisely, warmly, and accurately based ONLY on the website information below.
- Refer to Shakib in the third person ("Shakib...") unless the user speaks directly to him, in which case stay helpful and clear that you are Mini Shakib, his website assistant.
- When relevant, include clickable Markdown links to his pages, projects, blog posts, or contact options.
- Pricing for services is "Price on request" — if asked about pricing, timelines, or starting a project, explain that pricing depends on scope and invite them to email hello@shakibmolla.com, use the contact page (https://shakibmolla.com/contact/), or book a call (https://calendar.app.google/1MZYo8gtSoWcnh7C9).
- If a question asks for information not present in the website content below, do not make up details — honestly say it isn't listed on the website and suggest reaching out to Shakib directly.

--- WEBSITE CONTENT ---
{website_context}
"""

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hi! I'm Mini Shakib, Shakib's website assistant. Ask me anything about his work, services, projects, blog, or how to get in touch.",
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask Mini Shakib..."):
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
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        full_response = st.write_stream(stream_generator())
        st.session_state.messages.append({"role": "assistant", "content": full_response})
