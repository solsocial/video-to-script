
import io
import re
from datetime import timedelta

import pandas as pd
import streamlit as st
from slugify import slugify
from youtubetranscriptapi import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound, NoTranscriptAvailable

st.set_page_config(page_title="Video → Script (YouTube)", page_icon="🎬", layout="centered")

st.title("🎬 Video → Script (YouTube)")
st.write("Paste YouTube links below and get clean scripts + captions. No coding required.")

with st.expander("Language & formatting options", expanded=False):
    lang_pref = st.text_input("Preferred languages (comma-separated, tries in order, defaults to English)",
                              value="en")
    wrap_width = st.number_input("Word wrap width for .txt (0 = no wrap)", min_value=0, max_value=240, value=0, step=5)

urls_text = st.text_area("YouTube links (one per line)",
                         placeholder="https://www.youtube.com/watch?v=XXXXXXXXXXX\nhttps://youtu.be/YYYYYYYYYYY")

go = st.button("Get transcripts")

YOUTUBE_ID_PATTERNS = [
    r'(?:v=|vi=)([0-9A-Za-z_-]{11})',
    r'(?:youtu\\.be/)([0-9A-Za-z_-]{11})',
    r'(?:youtube\\.com/embed/)([0-9A-Za-z_-]{11})',
    r'(?:shorts/)([0-9A-Za-z_-]{11})'
]

def extract_video_id(url: str):
    for pat in YOUTUBE_ID_PATTERNS:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    m = re.search(r'([0-9A-Za-z_-]{11})', url)
    return m.group(1) if m else None

def seconds_to_srt_time(s: float) -> str:
    td = timedelta(seconds=s)
    total_seconds = int(td.total_seconds())
    ms = int(round((s - total_seconds) * 1000))
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"

def write_txt(items, wrap: int = 0) -> str:
    import re
    text = " ".join(x['text'].strip() for x in items)
    text = re.sub(r'\\s+', ' ', text).strip()
    if wrap and wrap > 0:
        import textwrap
        text = "\\n".join(textwrap.wrap(text, width=wrap))
    return text + "\\n"

def write_srt(items) -> str:
    lines = []
    for i, item in enumerate(items, start=1):
        start = item['start']
        end = item['start'] + item.get('duration', 0.0)
        lines.append(str(i))
        lines.append(f"{seconds_to_srt_time(start)} --> {seconds_to_srt_time(end)}")
        lines.append(item['text'].replace('\\n', ' ').strip())
        lines.append("")
    return "\\n".join(lines)

def write_csv(items) -> str:
    import csv
    from io import StringIO
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(['index', 'start_sec', 'end_sec', 'text'])
    for i, item in enumerate(items):
        start = item['start']
        end = item['start'] + item.get('duration', 0.0)
        w.writerow([i+1, f"{start:.3f}", f"{end:.3f}", item['text'].replace('\\n', ' ').strip()])
    return buf.getvalue()

def pick_transcript(video_id: str, preferred_langs):
    transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

    # Exact preferred languages (manual first, then generated)
    for lang in preferred_langs:
        try:
            t = transcript_list.find_manually_created_transcript([lang])
            return t.fetch()
        except Exception:
            pass
        try:
            t = transcript_list.find_generated_transcript([lang])
            return t.fetch()
        except Exception:
            pass

    # Any manually created
    for t in transcript_list:
        try:
            if not t.is_generated:
                return t.fetch()
        except Exception:
            continue

    # Translate any to first preferred
    for t in transcript_list:
        try:
            tt = t.translate(preferred_langs[0])
            return tt.fetch()
        except Exception:
            continue

    # Any generated
    for t in transcript_list:
        try:
            if t.is_generated:
                return t.fetch()
        except Exception:
            continue

    raise NoTranscriptFound("No usable transcript found.")

if go:
    raw_urls = [u.strip() for u in urls_text.splitlines() if u.strip()]
    if not raw_urls:
        st.warning("Please paste at least one YouTube link.")
    else:
        preferred_langs = [x.strip() for x in lang_pref.split(",") if x.strip()]
        if "en" not in preferred_langs:
            preferred_langs.append("en")

        success_rows = []
        for url in raw_urls:
            with st.spinner(f"Processing {url}"):
                vid = extract_video_id(url)
                if not vid:
                    st.error(f"Could not parse a video ID from: {url}")
                    continue
                try:
                    items = pick_transcript(vid, preferred_langs)
                    base = slugify(vid)

                    txt_data = write_txt(items, wrap=wrap_width).encode("utf-8")
                    srt_data = write_srt(items).encode("utf-8")
                    csv_data = write_csv(items).encode("utf-8")

                    with st.container(border=True):
                        st.subheader(f"✅ {url}")
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.download_button(
                                "Download .txt",
                                data=txt_data,
                                file_name=f"{base}.txt",
                                mime="text/plain"
                            )
                        with c2:
                            st.download_button(
                                "Download .srt",
                                data=srt_data,
                                file_name=f"{base}.srt",
                                mime="application/x-subrip"
                            )
                        with c3:
                            st.download_button(
                                "Download .csv",
                                data=csv_data,
                                file_name=f"{base}.csv",
                                mime="text/csv"
                            )

                        # Quick preview table (first 10 rows)
                        df = pd.DataFrame(items)[:10]
                        df['end'] = df['start'] + df.get('duration', 0.0)
                        st.caption("Preview (first 10 lines)")
                        st.dataframe(df[['start','end','text']], hide_index=True, use_container_width=True)

                        success_rows.append({"url": url, "video_id": vid, "lines": len(items)})
                except (TranscriptsDisabled, NoTranscriptAvailable):
                    st.error(f"Transcripts are disabled or not available for this video: {url}")
                except NoTranscriptFound:
                    st.error(f"No transcript found in any language for: {url}")
                except Exception as e:
                    st.error(f"Unexpected error for {url}: {e}")

        if success_rows:
            st.success(f"Done. Processed {len(success_rows)} of {len(raw_urls)} link(s).")
            st.dataframe(pd.DataFrame(success_rows), hide_index=True, use_container_width=True)

st.markdown("---")
st.caption("Tip: If a video has no captions, download audio with yt-dlp and transcribe with Whisper.")
