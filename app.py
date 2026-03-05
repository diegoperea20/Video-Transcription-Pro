"""
Video Transcription App - Web application for transcribing MP4 videos using Whisper
"""

import json
import os
import subprocess
import tempfile
from datetime import timedelta
from pathlib import Path

import streamlit as st
import torch
import whisper


def get_device() -> tuple[str, str]:
    """Detects if GPU is available and returns (device, label)."""
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        vram = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        return "cuda", f"🟢 GPU: {gpu_name} ({vram:.1f} GB VRAM)"
    else:
        return "cpu", "🔵 CPU (no CUDA-compatible GPU detected)"

# Page configuration
st.set_page_config(
    page_title="Video Transcription Pro",
    page_icon="🎬",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Custom CSS styles
st.markdown(
    """
    <style>
    .main {
        max-width: 800px;
        padding: 2rem;
    }
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-size: 1.1rem;
        font-weight: 600;
        cursor: pointer;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(102, 126, 234, 0.4);
    }
    .stButton > button:disabled {
        background: #ccc;
        cursor: not-allowed;
        transform: none;
        box-shadow: none;
    }
    .format-card {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
    }
    .progress-container {
        background: white;
        border-radius: 12px;
        padding: 2rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    .status-badge {
        display: inline-block;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        font-weight: 600;
    }
    .status-processing {
        background: #fef3c7;
        color: #92400e;
    }
    .status-complete {
        background: #d1fae5;
        color: #065f46;
    }
    h1 {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    </style>
""",
    unsafe_allow_html=True,
)


def format_timestamp(seconds: float, format_type: str = "srt") -> str:
    """Formats seconds to timestamp format according to type."""
    td = timedelta(seconds=seconds)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    secs = td.seconds % 60
    millis = int((seconds % 1) * 1000)

    if format_type == "srt":
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    elif format_type == "vtt":
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
    else:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def convert_to_mp3(video_path: str, output_path: str) -> bool:
    """Converts video file to MP3 using ffmpeg directly."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-i", video_path, "-q:a", "0", "-map", "a", output_path, "-y"],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            st.error(f"ffmpeg error: {result.stderr}")
            return False
        return True
    except FileNotFoundError:
        st.error("ffmpeg not found. Install it from https://ffmpeg.org/download.html")
        return False
    except Exception as e:
        st.error(f"Conversion error: {e}")
        return False


def transcribe_audio(audio_path: str, model_size: str = "base", progress_callback=None):
    """Transcribes audio using Whisper, with GPU if available."""
    device, device_label = get_device()

    if progress_callback:
        progress_callback(0.3, f"🧠 Loading Whisper model on {device.upper()}...")

    model = whisper.load_model(model_size, device=device)

    if progress_callback:
        progress_callback(0.5, f"✍️ Transcribing audio ({device.upper()})...")

    # fp16 only works on GPU; on CPU it's forced to False
    result = model.transcribe(audio_path, verbose=False, fp16=(device == "cuda"))

    if progress_callback:
        progress_callback(0.9, "✍️ Finalizing transcription...")

    return result


def generate_srt(segments: list) -> str:
    srt_content = []
    for i, segment in enumerate(segments, 1):
        start = format_timestamp(segment["start"], "srt")
        end = format_timestamp(segment["end"], "srt")
        text = segment["text"].strip()
        srt_content.append(f"{i}\n{start} --> {end}\n{text}\n")
    return "\n".join(srt_content)


def generate_vtt(segments: list) -> str:
    vtt_content = ["WEBVTT\n"]
    for segment in segments:
        start = format_timestamp(segment["start"], "vtt")
        end = format_timestamp(segment["end"], "vtt")
        text = segment["text"].strip()
        vtt_content.append(f"{start} --> {end}\n{text}\n")
    return "\n".join(vtt_content)


def generate_txt(segments: list) -> str:
    txt_content = []
    for segment in segments:
        timestamp = format_timestamp(segment["start"], "txt")
        text = segment["text"].strip()
        txt_content.append(f"[{timestamp}] {text}")
    return "\n".join(txt_content)


def generate_json(result: dict) -> str:
    json_data = {
        "text": result["text"],
        "segments": [
            {
                "id": seg.get("id", i),
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip(),
            }
            for i, seg in enumerate(result["segments"])
        ],
        "language": result.get("language", "unknown"),
    }
    return json.dumps(json_data, indent=2, ensure_ascii=False)


def generate_download_content(segments: list, result: dict, format_type: str) -> tuple:
    generators = {
        "srt": (generate_srt(segments), ".srt", "text/plain"),
        "vtt": (generate_vtt(segments), ".vtt", "text/vtt"),
        "txt": (generate_txt(segments), ".txt", "text/plain"),
        "json": (generate_json(result), ".json", "application/json"),
    }
    return generators.get(format_type, generators["txt"])


# Initialize session_state
for key, default in {
    "selected_formats": {"srt": False, "vtt": False, "txt": True, "json": False},
    "processing": False,
    "show_results": False,
    "file_bytes": None,
    "file_name": None,
    "file_type": None,
    "transcription_result": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# Header
st.markdown(
    "<h1 style='text-align: center; margin-bottom: 0.5rem;'>🎬 Video Transcription Pro</h1>",
    unsafe_allow_html=True,
)
st.markdown(
    "<p style='text-align: center; color: #666; font-size: 1.2rem; margin-bottom: 1rem;'>Transcribe MP4 videos to text with accuracy</p>",
    unsafe_allow_html=True,
)

# Detected device badge
_device, _device_label = get_device()
_badge_color = "#d1fae5" if _device == "cuda" else "#dbeafe"
_text_color = "#065f46" if _device == "cuda" else "#1e40af"
st.markdown(
    f"""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <span style='display: inline-block; background: {_badge_color}; color: {_text_color};
                     padding: 0.4rem 1.2rem; border-radius: 20px; font-size: 0.9rem; font-weight: 600;'>
            {_device_label}
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Format selection
st.markdown("<div class='format-card'>", unsafe_allow_html=True)
st.subheader("📋 Select output formats")

format_cols = st.columns(4)
with format_cols[0]:
    st.session_state.selected_formats["srt"] = st.toggle(
        "SRT", value=st.session_state.selected_formats["srt"], help="YouTube-compatible SRT subtitles"
    )
with format_cols[1]:
    st.session_state.selected_formats["vtt"] = st.toggle(
        "VTT", value=st.session_state.selected_formats["vtt"], help="WebVTT for web"
    )
with format_cols[2]:
    st.session_state.selected_formats["txt"] = st.toggle(
        "TXT", value=st.session_state.selected_formats["txt"], help="Plain text with timestamps"
    )
with format_cols[3]:
    st.session_state.selected_formats["json"] = st.toggle(
        "JSON", value=st.session_state.selected_formats["json"], help="Complete JSON with metadata"
    )
st.markdown("</div>", unsafe_allow_html=True)

selected_count = sum(st.session_state.selected_formats.values())
if selected_count == 0:
    st.warning("⚠️ Select at least one output format")

# File upload
st.markdown("<h3 style='margin-top: 2rem;'>📁 Upload your video</h3>", unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Drag or drop your video file here",
    type=["mp4", "mov", "avi", "mkv", "webm"],
    help="Supported formats: MP4, MOV, AVI, MKV, WEBM",
    label_visibility="collapsed",
)

# When a new file is uploaded, save it to session_state
if uploaded_file is not None:
        # If it's a different file than the one we already had, reset results
    if st.session_state.file_name != uploaded_file.name:
        st.session_state.file_bytes = uploaded_file.getvalue()
        st.session_state.file_name = uploaded_file.name
        st.session_state.file_type = uploaded_file.type
        st.session_state.show_results = False
        st.session_state.transcription_result = None
        st.session_state.processing = False

# Show file info if there's one loaded (from session_state)
if st.session_state.file_bytes is not None:
    file_size_mb = len(st.session_state.file_bytes) / (1024 * 1024)

    st.markdown("<div class='progress-container'>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;'>
            <div>
                <strong style='font-size: 1.1rem;'>📹 {st.session_state.file_name}</strong>
                <div style='color: #666; font-size: 0.9rem; margin-top: 0.25rem;'>
                    Size: {file_size_mb:.2f} MB | Type: {st.session_state.file_type}
                </div>
            </div>
            <span class='status-badge status-complete'>✅ Loaded</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Process button — only visible if we're not processing or showing results
    if not st.session_state.processing and not st.session_state.show_results:
        process_disabled = selected_count == 0
        if st.button(
            "🚀 Process Video",
            disabled=process_disabled,
            use_container_width=True,
            type="primary",
        ):
            st.session_state.processing = True
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# Processing
if st.session_state.processing and st.session_state.file_bytes is not None:
    st.markdown("<div class='progress-container'>", unsafe_allow_html=True)
    st.subheader("⏳ Processing...")

    progress_bar = st.progress(0)
    status_text = st.empty()

    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            # Save video from session_state (persists between reruns)
            ext = Path(st.session_state.file_name).suffix or ".mp4"
            video_path = os.path.join(temp_dir, f"input_video{ext}")
            with open(video_path, "wb") as f:
                f.write(st.session_state.file_bytes)

            status_text.markdown(
                "<span class='status-badge status-processing'>🎵 Extracting audio...</span>",
                unsafe_allow_html=True,
            )
            progress_bar.progress(10)

            # Convert to MP3
            mp3_path = os.path.join(temp_dir, "audio.mp3")
            if not convert_to_mp3(video_path, mp3_path):
                st.error("❌ Error extracting audio from video")
                st.session_state.processing = False
                st.stop()

            progress_bar.progress(20)
            status_text.markdown(
                "<span class='status-badge status-processing'>🧠 Transcribing with Whisper...</span>",
                unsafe_allow_html=True,
            )

            def update_progress(progress, message):
                progress_bar.progress(min(int(progress * 100), 95))
                if message:
                    status_text.markdown(
                        f"<span class='status-badge status-processing'>{message}</span>",
                        unsafe_allow_html=True,
                    )

            result = transcribe_audio(mp3_path, model_size="base", progress_callback=update_progress)

            progress_bar.progress(100)
            status_text.markdown(
                "<span class='status-badge status-complete'>✅ Transcription completed!</span>",
                unsafe_allow_html=True,
            )

            st.session_state.transcription_result = result
            st.session_state.show_results = True
            st.session_state.processing = False

            st.success("🎉 Video processed successfully!")
            st.rerun()

        except Exception as e:
            st.error(f"❌ Processing error: {str(e)}")
            st.session_state.processing = False

    st.markdown("</div>", unsafe_allow_html=True)

# Results and downloads
if st.session_state.show_results and st.session_state.transcription_result is not None:
    result = st.session_state.transcription_result
    segments = result.get("segments", [])

    st.markdown("<div class='progress-container'>", unsafe_allow_html=True)
    st.subheader("📄 Transcription preview")

    with st.expander("📝 View full text", expanded=True):
        st.text_area("Transcription", result["text"], height=200, label_visibility="collapsed")

    duration = sum(seg["end"] - seg["start"] for seg in segments)
    st.markdown(
        f"""
        <div style='display: flex; gap: 1rem; margin: 1rem 0;'>
            <div style='background: #f3f4f6; padding: 1rem; border-radius: 8px; flex: 1; text-align: center;'>
                <div style='font-size: 1.5rem; font-weight: bold; color: #667eea;'>{len(segments)}</div>
                <div style='font-size: 0.9rem; color: #666;'>Segments</div>
            </div>
            <div style='background: #f3f4f6; padding: 1rem; border-radius: 8px; flex: 1; text-align: center;'>
                <div style='font-size: 1.5rem; font-weight: bold; color: #667eea;'>{len(result["text"].split())}</div>
                <div style='font-size: 0.9rem; color: #666;'>Words</div>
            </div>
            <div style='background: #f3f4f6; padding: 1rem; border-radius: 8px; flex: 1; text-align: center;'>
                <div style='font-size: 1.5rem; font-weight: bold; color: #667eea;'>{format_timestamp(duration)}</div>
                <div style='font-size: 0.9rem; color: #666;'>Duration</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    # Download buttons
    st.markdown("<h3 style='margin-top: 2rem;'>💾 Download files</h3>", unsafe_allow_html=True)

    active_formats = {k: v for k, v in st.session_state.selected_formats.items() if v}
    if active_formats:
        download_cols = st.columns(min(len(active_formats), 4))
        base_filename = Path(st.session_state.file_name).stem if st.session_state.file_name else "transcription"

        for col_idx, (format_type, _) in enumerate(active_formats.items()):
            content, ext, mime = generate_download_content(segments, result, format_type)
            with download_cols[col_idx % len(download_cols)]:
                st.download_button(
                    label=f"📥 Download .{format_type.upper()}",
                    data=content,
                    file_name=f"{base_filename}{ext}",
                    mime=mime,
                    use_container_width=True,
                )

    # Button to process another video
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Transcribe another video", use_container_width=True):
        st.session_state.file_bytes = None
        st.session_state.file_name = None
        st.session_state.file_type = None
        st.session_state.show_results = False
        st.session_state.transcription_result = None
        st.session_state.processing = False
        st.rerun()

# Footer
st.markdown(
    """
    <div style='text-align: center; margin-top: 3rem; padding: 1rem; color: #999; font-size: 0.9rem; border-top: 1px solid #eee;'>
        <p>Created by <strong>Diego Ivan Perea Montealegre</strong> </p>
    </div>
    """,
    unsafe_allow_html=True,
)
