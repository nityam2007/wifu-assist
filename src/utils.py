import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent
ART_DIR = BASE_DIR / "ART"
DATA_DIR = BASE_DIR / "data"

# Image Constants
IMG_IDLE = "idle.png"
IMG_THINKING = "thinking.png"
IMG_TALK_1 = "talk_1.png"
IMG_TALK_2 = "talk_2.png"
IMG_TALK_3 = "talk_3.png"
IMG_HAPPY = "happy.png"
IMG_SURPRISED = "surprised.png"

# Image Mapping for easy access
IMAGES = {
    "idle": IMG_IDLE,
    "thinking": IMG_THINKING,
    "talk_1": IMG_TALK_1,
    "talk_2": IMG_TALK_2,
    "talk_3": IMG_TALK_3,
    "happy": IMG_HAPPY,
    "surprised": IMG_SURPRISED,
}

# Talking Sequence
TALK_SEQUENCE = ["talk_1", "talk_2", "talk_3", "talk_2"]

def check_art_exists():
    """Verifies that all required art files exist."""
    missing = []
    for name, filename in IMAGES.items():
        if not (ART_DIR / filename).exists():
            missing.append(filename)
    
    if missing:
        print(f"WARNING: The following ART files are missing in {ART_DIR}:")
        for m in missing:
            print(f"  - {m}")
        print("Please ensure they exist as per data/idea2.md")
        return False
    return True
