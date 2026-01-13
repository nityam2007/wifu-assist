import os
import threading
import queue
import time
import random
import io
import tempfile
import warnings
import logging

# Suppress noisy logs and warnings BEFORE importing torch
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)
logging.getLogger("fairseq").setLevel(logging.ERROR)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("faster_whisper").setLevel(logging.WARNING)
logging.getLogger("rvc_python").setLevel(logging.WARNING)

import numpy as np
import sounddevice as sd
import soundfile as sf
import httpx
from faster_whisper import WhisperModel
from utils import BASE_DIR

# Constants for Audio
SAMPLE_RATE = 16000
CHANNELS = 1
SILENCE_THRESHOLD = 0.08   # Energy threshold (RMS) - INCREASE if too sensitive
SILENCE_DURATION = 0.8     # Seconds of silence to consider speech ended
MIN_RECORD_SECONDS = 0.3   # Minimum recording duration
MAX_RECORD_SECONDS = 8     # Maximum recording duration

# Kokoro v1 API Constants
KOKORO_API_URL = "http://localhost:8880/v1/audio/speech"
KOKORO_VOICE = "af_heart"  # af = American Female, Grade A voice
KOKORO_MODEL = "kokoro"

# RVC Voice Conversion
RVC_MODEL_DIR = BASE_DIR / "models" / "rvc"
RVC_ENABLED = False  # Will be set to True if RVC model found

# Models directory
MODELS_DIR = BASE_DIR / "models"
INTERJECTIONS_DIR = MODELS_DIR / "interjections"

# Pre-generated interjection phrases
INTERJECTION_PHRASES = [
    "Hmm",
    "Let me think",
    "One moment",
    "Okay",
]


class AudioEngine:
    def __init__(self, model_size="tiny", language="en"):
        # Ensure models dir
        MODELS_DIR.mkdir(exist_ok=True)
        INTERJECTIONS_DIR.mkdir(exist_ok=True)
        RVC_MODEL_DIR.mkdir(exist_ok=True)
        
        # HTTP client for Kokoro API
        self.http_client = httpx.Client(timeout=60.0)
        self.tts_queue = queue.Queue()
        self.is_speaking = False
        self.is_processing = False  # True when generating OR speaking
        self.ready = False  # True when all models are loaded
        
        # Check if Kokoro API is available
        self._check_kokoro_api()
        
        # Initialize RVC FIRST (blocking - wait for it to complete)
        self.rvc_enabled = False
        self.rvc = None
        self._init_rvc()  # Blocking call - loads before anything else
        
        # STT Init
        print("Loading Whisper model...")
        self.stt_model = WhisperModel(model_size, device="cpu", compute_type="int8")
        print("Whisper model loaded.")
        
        # Start TTS Thread AFTER models are loaded
        threading.Thread(target=self._tts_loop, daemon=True).start()
        
        # Mark as ready
        self.ready = True
        print("AudioEngine ready!")
    
    def _check_gpu_compatible(self):
        """Check if GPU is compatible with current PyTorch version."""
        try:
            import torch
            if not torch.cuda.is_available():
                return False, "CUDA not available"
            
            # Get GPU compute capability
            device_props = torch.cuda.get_device_properties(0)
            major, minor = device_props.major, device_props.minor
            compute_cap = f"{major}.{minor}"
            
            # PyTorch 2.x requires compute capability >= 7.0 (Volta+)
            # sm_52 (Maxwell), sm_60/61 (Pascal) are NOT supported
            if major >= 7:
                return True, f"GPU {device_props.name} (sm_{major}{minor}) supported"
            else:
                return False, f"GPU {device_props.name} (sm_{major}{minor}) not supported by PyTorch 2.x (requires sm_70+)"
        except Exception as e:
            return False, f"GPU check failed: {e}"
    
    def _predownload_rvc_models(self):
        """Pre-download all required RVC models (hubert, rmvpe, etc.).
        Only downloads if not already cached.
        """
        try:
            from rvc_python.infer import RVCInference
            # Just initializing downloads the models if not present
            temp_rvc = RVCInference(device="cpu")
            del temp_rvc
        except Exception as e:
            print(f"RVC: Model pre-download check failed - {e}")
    
    def _init_rvc(self):
        """Initialize RVC voice conversion.
        Auto-detects GPU compatibility, falls back to CPU if needed.
        Pre-downloads all required models first.
        """
        # Check if RVC model exists
        pth_files = list(RVC_MODEL_DIR.glob("*.pth"))
        if not pth_files:
            print("RVC: No .pth model in models/rvc/ - voice conversion disabled")
            return
        
        try:
            # Fix for PyTorch 2.6+ weights_only default change
            import torch
            _original_load = torch.load
            def _patched_load(*args, **kwargs):
                kwargs.setdefault('weights_only', False)
                return _original_load(*args, **kwargs)
            torch.load = _patched_load
            
            # Pre-download required models first
            self._predownload_rvc_models()
            
            from rvc_python.infer import RVCInference
            
            model_path = str(pth_files[0])
            print(f"RVC: Loading model {pth_files[0].name}...")
            
            # Check for index file (improves voice quality)
            index_files = list(RVC_MODEL_DIR.glob("*.index"))
            index_path = str(index_files[0]) if index_files else None
            if index_path:
                print(f"RVC: Using index file for better quality")
            
            # Check GPU compatibility
            gpu_ok, gpu_msg = self._check_gpu_compatible()
            if gpu_ok:
                device = "cuda:0"
                print(f"RVC: {gpu_msg}")
            else:
                device = "cpu"
                print(f"RVC: {gpu_msg} - using CPU")
            
            # Initialize RVC
            self.rvc = RVCInference(device=device)
            self.rvc.load_model(model_path, index_path=index_path)
            
            # Set params based on device
            if device == "cpu":
                # CPU-optimized settings
                self.rvc.set_params(
                    f0method="pm",       # pm is fastest for CPU
                    f0up_key=0,
                    index_rate=0.5 if index_path else 0,
                    filter_radius=3,
                    resample_sr=0,
                    rms_mix_rate=0.25,
                    protect=0.33
                )
            else:
                # GPU settings - can use better pitch detection
                self.rvc.set_params(
                    f0method="rmvpe",    # rmvpe is best quality (GPU accelerated)
                    f0up_key=0,
                    index_rate=0.5 if index_path else 0,
                    filter_radius=3,
                    resample_sr=0,
                    rms_mix_rate=0.25,
                    protect=0.33
                )
            
            self.rvc_enabled = True
            self.rvc_device = device
            print(f"RVC: Voice conversion enabled ({device})!")
        except Exception as e:
            print(f"RVC: Failed to initialize - {e}")
            print("RVC: Voice conversion disabled. App will use TTS voice directly.")
            import traceback
            traceback.print_exc()
            self.rvc_enabled = False

    def _check_kokoro_api(self):
        """Check if Kokoro Docker API is running."""
        try:
            # Try a simple request to check if API is up
            response = self.http_client.get("http://localhost:8880/health", timeout=5.0)
            print("Kokoro v1 API ready.")
        except Exception:
            print("WARNING: Kokoro API not available at localhost:8880")
            print("Start Kokoro Docker: cd Kokoro-FastAPI/docker/cpu && docker compose up")

    def _generate_speech(self, text: str) -> bytes:
        """Generate speech audio using Kokoro API."""
        response = self.http_client.post(
            KOKORO_API_URL,
            json={
                "model": KOKORO_MODEL,
                "input": text,
                "voice": KOKORO_VOICE,
                "language": "en",
                "response_format": "mp3"  # MP3 is more reliable
            },
            timeout=60.0
        )
        response.raise_for_status()
        return response.content

    def _generate_and_play_speech(self, text: str, on_play_start=None):
        """Generate TTS speech, optionally convert with RVC, and play.
        on_play_start is called right before audio playback begins.
        """
        import re
        
        # Strip emojis and special characters that can cause TTS errors
        clean_text = re.sub(r'[^\w\s\'".,!?;:-]', '', text).strip()
        if not clean_text:
            clean_text = text  # Fallback to original if stripping removes everything
        
        # Generate TTS audio via Kokoro API
        response = self.http_client.post(
            KOKORO_API_URL,
            json={
                "model": KOKORO_MODEL,
                "input": clean_text,
                "voice": KOKORO_VOICE,
                "response_format": "wav",
                "stream": False
            },
            timeout=60.0
        )
        response.raise_for_status()
        
        # Save TTS audio to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(response.content)
            tts_path = f.name
        
        try:
            # Apply RVC voice conversion if enabled
            if self.rvc_enabled and self.rvc:
                print("RVC: Converting voice...")
                try:
                    output_path = tts_path.replace(".wav", "_rvc.wav")
                    self.rvc.infer_file(tts_path, output_path)
                    audio_path = output_path
                    print("RVC: Conversion successful!")
                except Exception as e:
                    print(f"RVC: Conversion failed - {e}")
                    audio_path = tts_path
            else:
                audio_path = tts_path
            
            # Play audio - trigger callback right before playback
            data, sr = sf.read(audio_path)
            print(f"Playing audio: {len(data)} samples at {sr}Hz")
            
            # NOW start the talking animation (audio is ready to play)
            self.is_speaking = True
            if on_play_start:
                on_play_start()
            
            sd.play(data, sr)
            sd.wait()
            
            # Cleanup converted file
            if audio_path != tts_path and os.path.exists(audio_path):
                os.unlink(audio_path)
        finally:
            # Cleanup TTS temp file
            if os.path.exists(tts_path):
                os.unlink(tts_path)

    def _play_audio_bytes(self, audio_bytes: bytes):
        """Play audio from bytes using sounddevice."""
        import tempfile
        import subprocess
        import os
        
        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(audio_bytes)
            temp_path = f.name
        
        try:
            # Convert mp3 to wav using ffmpeg
            wav_path = temp_path.replace(".mp3", ".wav")
            subprocess.run(
                ["ffmpeg", "-y", "-i", temp_path, "-ar", "24000", "-ac", "1", wav_path],
                capture_output=True, check=True
            )
            
            # Play with sounddevice (reliable in threads)
            data, sr = sf.read(wav_path)
            print(f"Playing audio: {len(data)} samples at {sr}Hz")
            sd.play(data, sr)
            sd.wait()
            
            os.unlink(wav_path)
        except Exception as e:
            print(f"Audio playback error: {e}")
        finally:
            os.unlink(temp_path)

    def _ensure_interjections(self):
        """Pre-generates interjection audio clips using PCM streaming."""
        for phrase in INTERJECTION_PHRASES:
            filepath = INTERJECTIONS_DIR / f"{phrase.lower().replace(' ', '_')}.npy"
            if not filepath.exists():
                print(f"Generating interjection: '{phrase}'...")
                try:
                    # Use streaming to get PCM data
                    with self.http_client.stream(
                        "POST",
                        KOKORO_API_URL,
                        json={
                            "model": KOKORO_MODEL,
                            "input": phrase,
                            "voice": KOKORO_VOICE,
                            "response_format": "pcm",
                            "stream": False
                        },
                        timeout=60.0
                    ) as response:
                        response.raise_for_status()
                        pcm_data = response.read()
                    
                    # Convert to numpy array and save
                    audio_array = np.frombuffer(pcm_data, dtype=np.int16).astype(np.float32) / 32768.0
                    np.save(str(filepath), audio_array)
                except Exception as e:
                    print(f"Failed to generate interjection '{phrase}': {e}")
        print("Interjection clips ready.")

    def _play_interjection(self):
        """Plays a random pre-generated interjection clip."""
        phrase = random.choice(INTERJECTION_PHRASES)
        filepath = INTERJECTIONS_DIR / f"{phrase.lower().replace(' ', '_')}.npy"
        
        if filepath.exists():
            try:
                audio_array = np.load(str(filepath))
                sd.play(audio_array, 24000)
                sd.wait()
            except Exception as e:
                print(f"Interjection playback error: {e}")

    def _tts_loop(self):
        """Thread to handle TTS without blocking GUI."""
        while True:
            text, on_start, on_end, play_interjection = self.tts_queue.get()
            if text is None: break 

            self.is_processing = True  # Start of TTS cycle
            
            try:
                # Generate and play audio (non-streaming, more reliable)
                print("Generating TTS audio...")
                # on_start is passed to _generate_and_play_speech and called right before playback
                self._generate_and_play_speech(text, on_play_start=on_start)
            except Exception as e:
                print(f"TTS Error: {e}")
            
            self.is_speaking = False
            self.is_processing = False  # End of TTS cycle
            if on_end: on_end()
            self.tts_queue.task_done()

    def speak(self, text, on_start=None, on_end=None, use_interjection=True):
        """Queues text to be spoken. If use_interjection=True, plays a filler sound first."""
        self.tts_queue.put((text, on_start, on_end, use_interjection))

    def listen(self):
        """
        Records audio until silence is detected, then transcribes.
        Returns text or None.
        Blocking call (run in thread).
        """
        print("Listening...")
        audio_data = []
        started = False
        silence_start = None
        recording_start = None
        
        # Blocking read loop
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS) as stream:
            while True:
                # Read chunks (100ms)
                indata, overflow = stream.read(int(SAMPLE_RATE * 0.1)) 
                
                # Check energy (RMS)
                energy = np.sqrt(np.mean(indata.flatten() ** 2))
                
                if energy > SILENCE_THRESHOLD:
                    if not started:
                        started = True
                        recording_start = time.time()
                        print("Voice detected...")
                    silence_start = None
                    audio_data.append(indata)
                elif started:
                    # Recording silence after speech
                    audio_data.append(indata)
                    current_time = time.time()
                    if silence_start is None:
                        silence_start = current_time
                    elif (current_time - silence_start) > SILENCE_DURATION:
                        print("Silence detected, stopping.")
                        break
                
                # Check max duration
                if started and recording_start:
                    if (time.time() - recording_start) > MAX_RECORD_SECONDS:
                        print("Max recording time reached, stopping.")
                        break
        
        if not audio_data:
            return ""

        # Concatenate and flatten audio to 1D array
        full_audio = np.concatenate(audio_data, axis=0).flatten().astype(np.float32)
        
        # Skip if too short
        duration = len(full_audio) / SAMPLE_RATE
        if duration < MIN_RECORD_SECONDS:
            return ""

        print(f"Audio captured: {duration:.1f}s, {len(full_audio)} samples")
        
        # Transcribe - force English since TTS outputs English
        segments, info = self.stt_model.transcribe(
            full_audio, 
            beam_size=5,
            language="en"
        )
        text = " ".join([segment.text for segment in segments]).strip()
        print(f"Transcribed: {text}")
        return text

    def __del__(self):
        """Cleanup HTTP client."""
        if hasattr(self, 'http_client'):
            self.http_client.close()
