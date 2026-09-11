import hashlib
import io
from typing import Optional
from PIL import Image
import imagehash

def calculate_sha256(data: bytes) -> str:
    """Compute SHA-256 hash of binary data."""
    return hashlib.sha256(data).hexdigest()

def compute_perceptual_hash(image_bytes: bytes) -> Optional[str]:
    """Compute difference hash (dHash) for an image to detect visual duplicates."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        # Compute dhash
        h = imagehash.dhash(image)
        return str(h)
    except Exception:
        return None

def hamming_distance(hash1: str, hash2: str) -> int:
    """Calculate the Hamming distance between two hex hash strings."""
    try:
        h1 = imagehash.hex_to_hash(hash1)
        h2 = imagehash.hex_to_hash(hash2)
        return h1 - h2
    except Exception:
        return 999
