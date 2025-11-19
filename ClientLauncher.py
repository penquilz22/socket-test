# ClientLauncher.py
import sys
from tkinter import *
from Client import Client
import threading

def main():
    if len(sys.argv) < 5:
        print("Usage: python ClientLauncher.py <serverAddr> <serverPort> <RTP_port> <videoFile>")
        sys.exit(1)

    serverAddr = sys.argv[1]
    serverPort = int(sys.argv[2])
    rtpPort = int(sys.argv[3])
    videoFile = sys.argv[4]

    # create client with cache params (adjust as necessary)
    client = Client(serverAddr, serverPort, rtpPort, videoFile,
                    cache_max_size=80, cache_start_threshold=5, gui_update_interval=40)

    # build simple GUI
    root = Tk()
    root.title("RTSP Client with Cache")
    image_label = Label(root)
    image_label.pack()

    # cache status label
    cache_label = Label(root, text="Cache: 0")
    cache_label.pack()

    def update_cache_label():
        stats = client.get_cache_stats()
        cache_label.config(text=f"Cache: {stats['size']}  received:{stats['total_received']} dropped:{stats['total_dropped']}")

    # attach callback
    client.update_cache_label_cb = update_cache_label

    # control buttons
    def on_setup():
        client.connect_rtsp()
        # send SETUP via existing function in your original client if present
        client.send_rtsp_request_setup()
        client.state = 1  # READY

    def on_play():
        client.send_rtsp_request_play()
        # start render loop
        client.start_render_loop(root, image_label)

    def on_pause():
        client.send_rtsp_request_pause()

    def on_teardown():
        client.send_rtsp_request_teardown()
        root.destroy()

    btn_frame = Frame(root)
    Button(btn_frame, text="Setup", command=on_setup).pack(side=LEFT)
    Button(btn_frame, text="Play", command=on_play).pack(side=LEFT)
    Button(btn_frame, text="Pause", command=on_pause).pack(side=LEFT)
    Button(btn_frame, text="Teardown", command=on_teardown).pack(side=LEFT)
    btn_frame.pack()

    # periodic update for cache label
    def periodic_update():
        update_cache_label()
        root.after(200, periodic_update)
    root.after(200, periodic_update)

    root.mainloop()

if __name__ == "__main__":
    main()
