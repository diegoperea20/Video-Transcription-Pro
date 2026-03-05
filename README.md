# 🎬 Video Transcription Pro

Modern web application for transcribing MP4 videos to text using **Whisper**.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red.svg)
![Whisper](https://img.shields.io/badge/Whisper-OpenAI-green.svg)





<p align="center">
  <img src="README-images/video transcription.png" alt="Step1">
</p>




<p align="center">
  <img src="README-images/file download.png" alt="Step2">
</p>


## ✨ Features

- 🎥 **Multiple format support**: MP4, MOV, AVI, MKV, WEBM
- 🎵 **Automatic conversion**: Extracts audio and converts to MP3
- 🧠 **Whisper transcription**: High precision with timestamps
- 📋 **Multiple output formats**:
  - `.srt` - YouTube-compatible subtitles
  - `.vtt` - WebVTT for web players
  - `.txt` - Plain text with timestamps
  - `.json` - Complete JSON with metadata
- ⏱️ **Precise timestamps**: Hour, minute and second
- 🎨 **Modern interface**: Elegant design with Streamlit
- ⚡ **Simple process**: Drag, select format and download

## 🚀 Installation

### Prerequisites

- Python 3.11 or higher
- [uv](https://docs.astral.sh/uv/) - Ultra-fast Python package manager
- [FFmpeg](https://ffmpeg.org/download.html) - For audio/video processing

### Installation steps

1. **Clone or navigate to the project**:

```bash
cd transciptionpy
```

2. **Install dependencies with uv**:

```bash
# Create virtual environment and install dependencies
uv sync
```

Create the project with uv without initializing git use --bare

```python
uv init --python 3.11 --bare
```

But create the file .python-version

Option A: Using requirements.txt

```python
# Generate requirements.txt from pyproject.toml
uv pip compile pyproject.toml -o requirements.txt

#if use pip :
pip install -r requirements.txt 

# Install dependencies from requirements.txt

uv add -r requirements.txt
```

Option B: Direct sync

```python
uv sync
```

3. **Install FFmpeg** (if you don't have it):
   - **Windows**: `winget install Gyan.FFmpeg` or download from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/)
    ```bash
    # Con winget (recomendado en Windows)
    winget install Gyan.FFmpeg
    ```
   - **macOS**: `brew install ffmpeg`
   - **Linux**: `sudo apt install ffmpeg`

4. **Verify PyTorch installation**:

```bash
uv run python -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
```

## 🎯 Usage

### Start the application

```bash
# Activate virtual environment
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # macOS/Linux
```

or / and

```bash
# Run application
uv run streamlit run app.py
```

The application will automatically open in your browser at `http://localhost:8501`

### How to use

1. **Select output formats**: Activate the toggles for SRT, VTT, TXT or JSON
2. **Upload your video**: Drag or paste your MP4 file (or other supported formats)
3. **Click "Process"**: The system will extract audio and transcribe automatically
4. **Download the files**: Get your transcriptions in the selected formats

## 🔧 Configuration

### Available Whisper models

Choose the model according to your balance between speed and accuracy:

| Model  | Parameters | Required VRAM | Speed  | Accuracy   |
| ------ | ---------- | ------------- | ------ | ---------- |
| tiny   | 39M        | ~1 GB         | ⚡⚡⚡ | 🎯         |
| base   | 74M        | ~1 GB         | ⚡⚡   | 🎯🎯       |
| small  | 244M       | ~2 GB         | ⚡     | 🎯🎯🎯     |
| medium | 769M       | ~5 GB         | 🐢     | 🎯🎯🎯🎯   |
| large  | 1550M      | ~10 GB        | 🐢🐢   | 🎯🎯🎯🎯🎯 |

To change the model, edit `app.py` and modify:

```python
result = transcribe_audio(mp3_path, model_size="base", ...)
```

## 📝 Output formats

### SRT (SubRip Subtitle)

```
1
00:00:01,000 --> 00:00:05,000
Hello, welcome to this video.

2
00:00:05,500 --> 00:00:10,000
Today we are going to learn about...
```

### VTT (Web Video Text Tracks)

```
WEBVTT

00:00:01.000 --> 00:00:05.000
Hello, welcome to this video.

00:00:05.500 --> 00:00:10.000
Today we are going to learn about...
```

### TXT (Plain text)

```
[00:00:01] Hello, welcome to this video.
[00:00:06] Today we are going to learn about...
```

### JSON (Complete metadata)

```json
{
  "text": "Hello, welcome...",
  "segments": [
    {
      "id": 0,
      "start": 1.0,
      "end": 5.0,
      "text": "Hello, welcome..."
    }
  ],
  "language": "en"
}
```

## ⚠️ Important notes

- **First run**: The first time it will download the Whisper model (~150MB for base)
- **File size**: Very large videos may require more RAM memory
- **Privacy**: All processing is local, files are not uploaded to the cloud
- **Languages**: Whisper automatically detects the audio language

## 🐛 Troubleshooting

### Error: "ffmpeg not found"

Install FFmpeg and make sure it's in the system PATH.

### Error: "CUDA out of memory"

The model is too large for your GPU. Use a smaller model (tiny, base) or process on CPU.

### Slow transcription

Consider:

- Using a smaller model (base or tiny)
- Reducing audio quality before processing
- Using GPU if available

### 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author / Autor

**Diego Ivan Perea Montealegre**

- GitHub: [@diegoperea20](https://github.com/diegoperea20)

---

Created by [Diego Ivan Perea Montealegre](https://github.com/diegoperea20)
