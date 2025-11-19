# Cache.py
# Simple FIFO frame cache (jitter buffer) for MJPEG frames (bytes).
# Use add_frame() to push a frame, get_frame() to pop for rendering.

import threading
import time

class FrameCache:
    def __init__(self, max_size=100, start_threshold=5):
        """
        max_size: maximum number of frames to hold
        start_threshold: number frames required before playback starts (prebuffer)
        """
        self.buffer = []
        self.lock = threading.Lock()
        self.max_size = int(max_size)
        self.start_threshold = int(start_threshold)
        self.total_received = 0
        self.total_dropped = 0

    def add_frame(self, frame_bytes):
        """Add a frame (bytes) to the cache. If full, drop oldest."""
        with self.lock:
            if len(self.buffer) >= self.max_size:
                # drop the oldest (or could drop newest)
                self.buffer.pop(0)
                self.total_dropped += 1
            self.buffer.append(frame_bytes)
            self.total_received += 1

    def get_frame(self):
        """Pop and return oldest frame, or None if empty."""
        with self.lock:
            if not self.buffer:
                return None
            return self.buffer.pop(0)

    def size(self):
        with self.lock:
            return len(self.buffer)

    def clear(self):
        with self.lock:
            self.buffer.clear()

    def enough_to_start(self):
        """Return True if buffer has reached start threshold."""
        with self.lock:
            return len(self.buffer) >= self.start_threshold

    def stats(self):
        with self.lock:
            return {
                "size": len(self.buffer),
                "total_received": self.total_received,
                "total_dropped": self.total_dropped,
                "max_size": self.max_size,
                "start_threshold": self.start_threshold
            }
