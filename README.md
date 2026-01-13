# Wifu Assist - Lite Local Anime Assistant

A fully local, anime-style desktop assistant using PNGTuber-style visuals, offline STT, GPU-accelerated TTS, and a small local LLM.

## ✨ Features
- 🎤 **Voice Input**: Speak to the assistant (Faster Whisper)
- 🗣️ **Natural Voice**: Kokoro v1 TTS with 8 language support, GPU accelerated
- 🧠 **Local AI Brain**: Powered by Ollama (Qwen 2.5 1.5B)
- ⚡ **No Delay Feel**: Pre-generated interjection clips for instant feedback
- 🎨 **PNGTuber Animation**: Simple image-swapping for expressions
- 💻 **Runs Offline**: No internet required after setup

## Requirements

### System Dependencies
- **Python 3.10 or 3.11** (3.10 recommended for RVC compatibility)
- **Docker** (CPU mode - no GPU required)
- **Ollama** - [Install Ollama](https://ollama.com/download)
- **espeak-ng** (for Kokoro phonemizer):
  ```bash
  sudo apt install espeak-ng
  ```

### Hardware
- CPU: Intel i5 6th gen or equivalent
- RAM: 4GB minimum
- GPU: 4GB+ VRAM (Ollama ~1.8GB + Kokoro ~500MB)
- Microphone: Any USB/built-in mic

## Installation

### 1. Set up Kokoro TTS (Docker)

```bash
# Clone Kokoro-FastAPI
git clone https://github.com/remsky/Kokoro-FastAPI.git
cd Kokoro-FastAPI/docker/gpu

# First time (builds container)
docker compose up --build

# Future starts
docker compose up
```

Kokoro API runs at `http://localhost:8880`

### 2. Set up Wifu Assist

```bash
git clone <repo-url>
cd wifu-assist

# Install UV
pipx install uv

# Install dependencies
uv sync

# Pull LLM model
ollama pull qwen2.5:1.5b
```

### 3. Ensure ART files exist in `./ART/`:
- `idle.png`, `thinking.png`
- `talk_1.png`, `talk_2.png`, `talk_3.png`
- `happy.png`, `surprised.png`

### 4. (Optional) RVC Voice Conversion
Place any `.pth` RVC model in `models/rvc/` to enable voice conversion:
```bash
# Example: already included egirl.pth
ls models/rvc/
# egirl.pth
```
RVC runs natively on CPU - no Docker needed.

## Usage

1. **Start Kokoro Docker** (CPU mode):
   ```bash
   cd Kokoro-FastAPI/docker/cpu && docker compose up
   ```

2. **Start Ollama** (if not running as service):
   ```bash
   ollama serve
   ```

3. **Run the assistant**:
   ```bash
   uv run python src/main.py
   ```

## Project Structure
```
wifu-assist/
├── ART/           # PNG images for expressions
├── data/          # Reference docs
├── models/
│   ├── interjections/  # Pre-generated audio clips
│   └── rvc/            # RVC voice models (.pth files)
├── src/
│   ├── main.py    # Entry point
│   ├── gui.py     # Tkinter UI
│   ├── audio.py   # STT (Whisper) & TTS (Kokoro) & RVC
│   ├── brain.py   # Ollama LLM interface
│   └── utils.py   # Constants
└── pyproject.toml
```

## Troubleshooting

### Kokoro API not available
```bash
cd Kokoro-FastAPI/docker/cpu && docker compose up
```

### RVC not working
- Ensure `.pth` file is in `models/rvc/`
- First run downloads required models (~300MB)
- CPU mode uses "pm" pitch detection (fastest)

## License
MIT
