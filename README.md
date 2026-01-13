# Wifu Assist - Lite Local Anime Assistant

A fully local, anime-style desktop assistant using PNGTuber-style visuals, offline STT, GPU-accelerated TTS, and a small local LLM.

## ✨ Features
- 🎤 **Voice Input**: Speak to the assistant (Faster Whisper)
- 🗣️ **Natural Voice**: Kokoro v1 TTS with 8 language support
- 🎭 **RVC Voice Conversion**: Transform TTS voice to any character
- 🧠 **Local AI Brain**: Powered by Ollama (Qwen 2.5 1.5B)
- ⚡ **No Delay Feel**: Pre-generated interjection clips for instant feedback
- 🎨 **PNGTuber Animation**: Simple image-swapping for expressions
- 💻 **Runs Offline**: No internet required after setup

## Requirements

### Hardware
- **CPU**: Intel i5 6th gen or equivalent
- **RAM**: 8GB minimum (4GB for LLM + overhead)
- **GPU** (Optional): NVIDIA GPU with 4GB+ VRAM for faster Ollama
- **Microphone**: Any USB/built-in mic

### Software
- **Python 3.10 or 3.11** (3.10 recommended)
- **Docker** 
- **Ollama** - [Install Ollama](https://ollama.com/download)

## Installation

### 1. Install System Dependencies

#### Ubuntu/Debian:
```bash
# Build tools (required for fairseq/RVC)
sudo apt update
sudo apt install -y build-essential g++ python3-dev

# Audio libraries
sudo apt install -y portaudio19-dev libportaudio2 ffmpeg espeak-ng

# Install UV package manager
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### For GPU-accelerated Kokoro TTS (Optional):
```bash
# Install NVIDIA Container Toolkit
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg

curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
  sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

sudo apt update
sudo apt install -y nvidia-container-toolkit

# Configure Docker
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# Verify GPU in Docker
docker run --rm --gpus all nvidia/cuda:12.0-base nvidia-smi
```

### 2. Set up Kokoro TTS (Docker)

```bash
# Clone Kokoro-FastAPI
git clone https://github.com/remsky/Kokoro-FastAPI.git
cd Kokoro-FastAPI/docker

# CPU mode (works on any machine)
cd cpu && docker compose up --build

# OR GPU mode (requires NVIDIA Container Toolkit)
cd gpu && docker compose up --build
```

Kokoro API runs at `http://localhost:8880`

### 3. Set up Wifu Assist

```bash
git clone https://github.com/nityam2007/wifu-assist.git
cd wifu-assist

# Install dependencies
uv sync

# Pre-download RVC models (~500MB, one-time)
uv run python scripts/download_rvc_models.py

# Pull LLM model
ollama pull qwen2.5:1.5b
```

### 4. Set up ART files
Create PNG images in `./ART/` directory:
- `idle.png` - Default resting state
- `thinking.png` - Processing/thinking state
- `talk_1.png`, `talk_2.png`, `talk_3.png` - Talking animation frames
- `happy.png`, `surprised.png` - Emotion expressions

### 5. (Optional) RVC Voice Conversion
Place any `.pth` RVC model in `models/rvc/` to enable voice conversion:
```bash
# Download RVC models from sites like:
# - https://voice-models.com
# - https://huggingface.co/models?search=rvc

# Place in models/rvc/
cp your-voice-model.pth models/rvc/
cp your-voice-model.index models/rvc/  # Optional, improves quality
```

## Usage

1. **Start Kokoro Docker**:
   ```bash
   cd Kokoro-FastAPI/docker/cpu && docker compose up
   ```

2. **Start Ollama** (if not running as service):
   ```bash
   ollama serve
   ```

3. **Run the assistant**:
   ```bash
   cd wifu-assist
   uv run python src/main.py
   ```

## Project Structure
```
wifu-assist/
├── ART/                # PNG images for expressions
├── models/
│   ├── interjections/  # Pre-generated audio clips (auto-created)
│   └── rvc/            # RVC voice models (.pth and .index files)
├── scripts/
│   └── download_rvc_models.py  # Pre-download RVC dependencies
├── src/
│   ├── main.py         # Entry point
│   ├── gui.py          # Tkinter UI with PNGTuber animation
│   ├── audio.py        # STT (Whisper) + TTS (Kokoro) + RVC
│   ├── brain.py        # Ollama LLM interface
│   └── utils.py        # Constants and paths
└── pyproject.toml
```

## Troubleshooting

### PortAudio library not found
```bash
sudo apt install -y portaudio19-dev libportaudio2
```

### c++ compiler not found (fairseq build error)
```bash
sudo apt install -y build-essential g++ python3-dev
```

### Kokoro API not available
```bash
cd Kokoro-FastAPI/docker/cpu && docker compose up
```

### Docker GPU error: "could not select device driver nvidia"
Either install NVIDIA Container Toolkit (see Installation step 1) or use CPU mode.

### RVC not working
- Ensure `.pth` file is in `models/rvc/`
- Run `uv run python scripts/download_rvc_models.py` to download dependencies
- RVC auto-detects GPU compatibility (falls back to CPU if unsupported)

### GPU not used by RVC
RVC requires PyTorch 2.x which only supports NVIDIA GPUs with compute capability 7.0+ (RTX 2000 series or newer). Older GPUs (GTX 1000 series, Quadro M series) will use CPU mode automatically.

## License
MIT
- First run downloads required models (~300MB)
- CPU mode uses "pm" pitch detection (fastest)

## License
MIT
