# Client.py
# RTSP/RTP client with client-side caching (jitter buffer).
# Assumes existence of RtpPacket.py and VideoStream.py from the repo.

import sys
import socket
import threading
from tkinter import *
from PIL import Image, ImageTk
import io
import time

from RtpPacket import RtpPacket
from Cache import FrameCache

# RTSP states
INIT = 0
READY = 1
PLAYING = 2

class Client:
    def __init__(self, serverAddr, serverPort, rtpPort, fileName,
                 cache_max_size=100, cache_start_threshold=5, gui_update_interval=40):
        self.serverAddr = serverAddr
        self.serverPort = int(serverPort)
        self.rtpPort = int(rtpPort)
        self.fileName = fileName

        self.state = INIT
        self.sessionId = 0
        self.rtspSeq = 0
        self.requestSent = -1

        # sockets
        self.rtspSocket = None
        self.rtpSocket = None

        # cache
        self.cache = FrameCache(max_size=cache_max_size, start_threshold=cache_start_threshold)

        # GUI update interval (ms)
        self.gui_update_interval = gui_update_interval

        # movie image handle
        self.photo = None

        # threads & control
        self.rtp_listen_thread = None
        self.rtp_listen_event = threading.Event()
        self.render_event = threading.Event()

        # callbacks (set by launcher)
        self.update_cache_label_cb = None

    ######################
    # RTSP / Socket code (simplified placeholders)
    ######################

    def connect_rtsp(self):
        """Create RTSP TCP connection to server (control channel)."""
        self.rtspSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.rtspSocket.connect((self.serverAddr, self.serverPort))
        # In original repo they send SETUP/PLAY messages - keep that behavior in launcher

    def setup_rtp_socket(self):
        """Create UDP socket for RTP reception."""
        self.rtpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rtpSocket.settimeout(0.5)
        try:
            self.rtpSocket.bind(('', self.rtpPort))
        except Exception as e:
            print("Failed to bind RTP port:", e)
            raise

    ######################
    # RTP receiving: only decode and push to cache
    ######################

    def listenRtp(self):
        """Thread target: listen for RTP packets and push frames to cache."""
        print("[Client] RTP listener started on port", self.rtpPort)
        while not self.rtp_listen_event.is_set():
            try:
                data, _ = self.rtpSocket.recvfrom(65536)  # large buffer
                if data:
                    rtp_packet = RtpPacket()
                    rtp_packet.decode(data)
                    payload = rtp_packet.getPayload()
                    if payload:
                        # payload is JPEG bytes — push into cache
                        self.cache.add_frame(payload)
            except socket.timeout:
                continue
            except Exception as e:
                # If socket closed etc.
                # print("RTP listen error:", e)
                break
        print("[Client] RTP listener stopped")

    def start_rtp_listener(self):
        if self.rtpSocket is None:
            self.setup_rtp_socket()
        self.rtp_listen_event.clear()
        self.rtp_listen_thread = threading.Thread(target=self.listenRtp, daemon=True)
        self.rtp_listen_thread.start()

    def stop_rtp_listener(self):
        self.rtp_listen_event.set()
        # socket will be closed elsewhere (teardown)

    ######################
    # Rendering: pull frames from cache at steady rate
    ######################

    def start_render_loop(self, root, image_label):
        """Start periodic GUI update that pulls frames from cache and shows them."""
        self.render_event.clear()

        def _render_tick():
            # Only render if playing
            if self.state == PLAYING:
                # If not enough buffered yet, skip until enough (prebuffer)
                if not self.cache.enough_to_start():
                    # still prebuffering
                    # update cache label if provided
                    if self.update_cache_label_cb:
                        self.update_cache_label_cb()
                else:
                    frame = self.cache.get_frame()
                    if frame is not None:
                        try:
                            image = Image.open(io.BytesIO(frame))
                            self.photo = ImageTk.PhotoImage(image)
                            image_label.config(image=self.photo)
                        except Exception as e:
                            # decoding failed; skip
                            pass
                    if self.update_cache_label_cb:
                        self.update_cache_label_cb()

            # schedule next tick unless stopped
            if not self.render_event.is_set():
                root.after(self.gui_update_interval, _render_tick)

        # first call immediately
        root.after(0, _render_tick)

    def stop_render_loop(self):
        self.render_event.set()

    ######################
    # RTSP control placeholders: use your existing RTSP message handlers
    ######################

    def send_rtsp_request_setup(self):
        # implement original SETUP (send RTSP over TCP) from your repo
        pass

    def send_rtsp_request_play(self):
        # send PLAY; then set state PLAYING and start listener + renderer
        self.state = PLAYING
        # start listening for RTP
        self.start_rtp_listener()

    def send_rtsp_request_pause(self):
        # send PAUSE; then set state READY and stop listener
        self.state = READY
        self.stop_rtp_listener()

    def send_rtsp_request_teardown(self):
        # send TEARDOWN; cleanup sockets and threads
        self.state = INIT
        self.stop_rtp_listener()
        try:
            if self.rtpSocket:
                self.rtpSocket.close()
        except:
            pass

    ######################
    # Utility to expose stats to UI
    ######################

    def get_cache_stats(self):
        return self.cache.stats()
