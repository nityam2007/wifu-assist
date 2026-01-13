#!/usr/bin/env python3
"""Pre-download all RVC required models."""
import warnings
warnings.filterwarnings("ignore")

import torch

# Fix for PyTorch 2.6+ weights_only default
_original_load = torch.load
def _patched_load(*args, **kwargs):
    kwargs.setdefault('weights_only', False)
    return _original_load(*args, **kwargs)
torch.load = _patched_load

print("="*50)
print("RVC Model Downloader")
print("="*50)
print("\nThis will download all required models (~500MB total)")
print("Models: hubert_base.pt, rmvpe.pt, rmvpe.onnx\n")

from rvc_python.infer import RVCInference

print("Initializing RVC (this triggers downloads)...")
rvc = RVCInference(device="cpu")

print("\n" + "="*50)
print("All RVC models downloaded successfully!")
print("="*50)
print("\nYou can now run: uv run python src/main.py")
