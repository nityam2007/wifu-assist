# Changelog

All notable changes to this project will be documented in this file.

## [0.5.0] - 2026-01-12

### Changed
- **TTS Engine**: Upgraded to Kokoro v1 Docker API (8 languages, GPU accelerated)
- Replaced `kokoro-onnx` library with HTTP API calls via `httpx`
- Voice: `af_heart` (best English voice)

### Added
- Docker-based TTS via OpenAI-compatible API at `localhost:8880`
- GPU acceleration for TTS (~500MB VRAM)
- Interjections regenerated via API for consistency

### Removed
- `kokoro-onnx` Python library (now uses Docker container)

### Setup Required
```bash
git clone https://github.com/remsky/Kokoro-FastAPI.git
cd Kokoro-FastAPI/docker/gpu
docker compose up --build
```

---

## [0.4.0] - 2026-01-10

### Changed
- **Personality**: From generic assistant to "bestie" friend (Plan v5)
- System prompt updated for casual, playful, human interaction
- Speaks Hindi/Hinglish/English naturally

### Personality Traits
- Casual and warm, like a real friend
- Can tease, be sarcastic, show emotions
- Short responses (1-2 sentences)
- No romantic terms, no "AI assistant" phrases

---

## [0.3.0] - 2026-01-10

### Changed
- **TTS Engine**: Back to Kokoro ONNX (natural voice) with instant interjection clips
- **Perception Fix**: No more "dead silence" during TTS generation

### Added
- **Pre-generated interjections**: "Hmm", "Let me think", "One moment", "Okay"
  - Generated once on first run, stored in `models/interjections/`
  - Play instantly before full response, masking Kokoro's 3-4s generation time
- Interjections auto-generated using Kokoro voice for consistency

### Flow
1. User speaks → transcribed
2. `thinking.png` shown
3. Interjection plays instantly ("Hmm~")
4. Kokoro generates full response in background
5. Full response plays with talk animation
6. Return to `idle.png`

---

## [0.2.0] - 2026-01-10

### Changed
- **TTS Engine**: Switched from Kokoro ONNX to espeak-ng for instant audio
- **Performance**: Near-zero TTS latency

### Added
- Multilingual TTS (English, Hindi, Gujarati via espeak-ng)
- Language detection based on Unicode character ranges

### Removed
- Kokoro ONNX TTS engine

---

## [0.1.0] - 2026-01-10

### Added
- Initial implementation of Lite Local Anime Assistant
- PNGTuber-style GUI using Tkinter with image-swapping animation
- Speech-to-Text using Faster Whisper (tiny model, CPU, int8)
- Text-to-Speech using Kokoro ONNX (high quality, offline)
- LLM integration via Ollama (Qwen 2.5 1.5B)
- Automatic model downloading for Kokoro TTS
- Voice activity detection for hands-free listening
- Expression states: idle, thinking, talking (with mouth flap), happy, surprised

### Technical Details
- Managed with `uv` for reproducible installs
- All source code in `src/` directory
- ART assets in `ART/` directory
- CPU-only, designed for low-end hardware (i5 6th gen, 8GB RAM)
