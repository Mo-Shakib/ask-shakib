# Mini Shakib

Official website assistant for [Md Shakib Molla](https://shakibmolla.com/), built with Streamlit and Groq.

**Live App:** [https://ask-shakib.streamlit.app/](https://ask-shakib.streamlit.app/)

## Features

- Answers questions based on live content fetched from [shakibmolla.com](https://shakibmolla.com/) (`/`, `/about/`, `/services/`, `/projects/`, `/blog/`, `/contact/`).
- Automatically refreshes cached website content every hour via `site_loader.py`, with a local fallback snapshot in `knowledge.md`.
- Streaming responses powered by Groq.

## Local Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Add your Groq API key in `.streamlit/secrets.toml`:
   ```toml
   GROQ_API_KEY = "your_groq_api_key"
   ```
3. Run the app:
   ```bash
   streamlit run app.py
   ```

To manually refresh the fallback `knowledge.md` snapshot:
```bash
python3 site_loader.py
```
