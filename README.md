
# No-Code Video → Script (YouTube) — Streamlit App

This is a one-file web app. Paste YouTube links, click **Get transcripts**, and download **.txt**, **.srt**, and **.csv** for each video.

## 1) Install
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

## 2) Run the app
```bash
streamlit run streamlit_app.py
```
It will open in your browser automatically. If not, visit the local URL printed in your terminal.

## 3) Use
- Paste one YouTube link per line.
- (Optional) set preferred languages (e.g., `en,es`), and a word-wrap width.
- Click **Get transcripts**.
- Download `.txt`, `.srt`, `.csv` for each processed link.

## Notes
- Works with videos that have human or auto-generated captions. If none exist or captions are disabled, you'll see a clear error.
- For videos without captions, use the fallback: download audio with `yt-dlp` and transcribe using OpenAI Whisper or another ASR tool.
