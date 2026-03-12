# -*- coding: utf-8 -*-
"""
PosClientMonitor - POS Client Display Server (HTTP API)
=======================================================
1C  --POST JSON-->  server  --GET AJAX-->  Chrome

API:
  POST /api/update   - update display (JSON body)
  POST /api/clear    - clear display
  GET  /data.json    - browser polls this
  GET  /             - serves index.html

Port: 7700
"""

import http.server
import os
import sys
import json
import threading
import time
import subprocess

PORT = 7700
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

# In-memory data store (thread-safe)
_lock = threading.Lock()
_data = "{}"
_version = 0


class POSHandler(http.server.SimpleHTTPRequestHandler):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-cache, no-store")
        self.send_header("Pragma", "no-cache")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        global _data, _version

        # Browser polls this
        if self.path.startswith("/data.json"):
            with _lock:
                content = _data
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(content.encode("utf-8"))
            return

        # Health check
        if self.path == "/api/ping":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "version": _version}).encode())
            return

        # Default: serve static files
        if self.path == "/" or self.path == "":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        global _data, _version

        content_length = int(self.headers.get("Content-Length", 0))

        # POST /api/update - 1C sends full POS data
        if self.path == "/api/update":
            try:
                body = self.rfile.read(content_length).decode("utf-8")
                # Validate JSON
                json.loads(body)
                with _lock:
                    _data = body
                    _version += 1
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "v": _version}).encode())
            except Exception as e:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode())
            return

        # POST /api/clear - clear display
        if self.path == "/api/clear":
            with _lock:
                _data = '{"command":"clear"}'
                _version += 1
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "v": _version}).encode())
            return

        # POST /api/shutdown - server + chrome bagla
        if self.path == "/api/shutdown":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "msg": "shutting down"}).encode())
            print("[!] Shutdown emri alindi. Baglanir...")
            # Chrome-u bagla
            try:
                if sys.platform == "win32":
                    subprocess.Popen(["taskkill", "/f", "/im", "chrome.exe",
                        "/fi", "COMMANDLINE eq *chrome_data*"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            # Serveri bagla (bashqa thread-de)
            threading.Thread(target=lambda: (time.sleep(0.5), os._exit(0)), daemon=True).start()
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        msg = format % args
        if "/data.json" not in msg:
            sys.stderr.write("[POS] %s\n" % msg)


def detect_monitors():
    """Windows monitorlarini ashkarla, [(x, y, w, h), ...] qaytar"""
    monitors = []
    try:
        import ctypes
        import ctypes.wintypes

        MONITOR_ENUM_PROC = ctypes.WINFUNCTYPE(
            ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
            ctypes.POINTER(ctypes.wintypes.RECT), ctypes.c_double
        )

        def callback(hMonitor, hdcMonitor, lprcMonitor, dwData):
            r = lprcMonitor[0]
            monitors.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
            return 1

        ctypes.windll.user32.EnumDisplayMonitors(
            None, None, MONITOR_ENUM_PROC(callback), 0
        )
    except Exception as e:
        print("[!] Monitor ashkarlama xetasi: %s" % e)

    if monitors:
        print("[OK] %d monitor tapildi:" % len(monitors))
        for i, m in enumerate(monitors):
            print("     Monitor %d: X=%d Y=%d %dx%d" % (i + 1, m[0], m[1], m[2], m[3]))

    return monitors


def find_customer_monitor():
    """Ikinci monitoru tap, yoxdursa esas monitoru qaytar: (x, y)"""
    monitors = detect_monitors()

    if len(monitors) >= 2:
        # Esas monitor (0,0) olandir, digerini sec
        for m in monitors:
            if m[0] != 0 or m[1] != 0:
                print("[OK] Ikinci monitor tapildi: X=%d Y=%d (%dx%d)" % m)
                return m[0], m[1]
        # Hamisi (0,0)-dir? - ikincini gotur
        m = monitors[1]
        print("[OK] Ikinci monitor: X=%d Y=%d (%dx%d)" % m)
        return m[0], m[1]
    elif len(monitors) == 1:
        print("[!] Tek monitor tapildi - esas monitorda acilir")
        return 0, 0
    else:
        print("[!] Monitor ashkarlana bilmedi - default movqe")
        return 0, 0


def setup_chrome_prefs(data_dir):
    """Chrome preferences - translate sondur"""
    prefs_dir = os.path.join(data_dir, "Default")
    prefs_file = os.path.join(prefs_dir, "Preferences")

    os.makedirs(prefs_dir, exist_ok=True)

    prefs = {
        "translate": {"enabled": False},
        "translate_blocked_languages": ["az", "tr", "ru", "en"],
        "browser": {
            "enable_spellchecking": False,
            "check_default_browser": False
        },
        "intl": {"accept_languages": "az,tr,ru,en"},
        "profile": {"default_content_setting_values": {"automatic_downloads": 1}}
    }

    # Eger movcud prefs varsa, uzerine yaz
    try:
        if os.path.exists(prefs_file):
            with open(prefs_file, "r", encoding="utf-8") as f:
                existing = json.load(f)
            existing["translate"] = prefs["translate"]
            existing["translate_blocked_languages"] = prefs["translate_blocked_languages"]
            prefs = existing
    except Exception:
        pass

    with open(prefs_file, "w", encoding="utf-8") as f:
        json.dump(prefs, f, indent=2)

    print("[OK] Chrome translate sonduruld: %s" % prefs_file)


def launch_chrome(monitor_x=None):
    """Chrome-u kiosk rejiminde ac"""
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    chrome = None
    for p in chrome_paths:
        if os.path.exists(p):
            chrome = p
            break

    if not chrome:
        print("[!] Chrome tapilmadi, manual acin: http://localhost:%d" % PORT)
        return

    data_dir = os.path.join(DIRECTORY, "chrome_data")
    url = "http://localhost:%d" % PORT

    # Translate-i sondur
    setup_chrome_prefs(data_dir)

    # Monitor movqeyini tap
    if monitor_x is not None:
        pos_x, pos_y = monitor_x, 0
        print("[OK] Manual monitor movqeyi: X=%d" % pos_x)
    else:
        pos_x, pos_y = find_customer_monitor()

    cmd = [
        chrome,
        "--kiosk",
        "--window-position=%d,%d" % (pos_x, pos_y),
        "--app=%s" % url,
        "--disable-translate",
        "--disable-features=Translate,TranslateUI,AutofillServerCommunication",
        "--disable-client-side-phishing-detection",
        "--disable-infobars",
        "--disable-extensions",
        "--disable-session-crashed-bubble",
        "--disable-popup-blocking",
        "--disable-pinch",
        "--overscroll-history-navigation=0",
        "--noerrdialogs",
        "--no-first-run",
        "--no-default-browser-check",
        "--lang=az",
        "--user-data-dir=%s" % data_dir,
    ]

    try:
        proc = subprocess.Popen(cmd)
        print("[OK] Chrome acildi: %s (X=%d, Y=%d)" % (url, pos_x, pos_y))

        # Watchdog: Chrome baglanarsa yeniden ach
        def watchdog():
            while True:
                proc.wait()
                print("[!] Chrome baglandi! 3 saniyeye yeniden acilir...")
                time.sleep(3)
                try:
                    new_proc = subprocess.Popen(cmd)
                    print("[OK] Chrome yeniden acildi")
                    # Update reference for next restart
                    watchdog_loop(new_proc)
                    return
                except Exception as e:
                    print("[!] Chrome yeniden acila bilmedi: %s" % e)
                    time.sleep(5)

        def watchdog_loop(p):
            while True:
                p.wait()
                print("[!] Chrome baglandi! Yeniden acilir...")
                time.sleep(3)
                try:
                    p = subprocess.Popen(cmd)
                    print("[OK] Chrome yeniden acildi")
                except Exception as e:
                    print("[!] Xeta: %s. 10 san sonra tekrar..." % e)
                    time.sleep(10)

        wd = threading.Thread(target=watchdog_loop, args=(proc,), daemon=True)
        wd.start()
        print("[OK] Watchdog aktiv: Chrome baglanarsa avtomatik acilacaq")

    except Exception as e:
        print("[!] Chrome acilamadi: %s" % e)


if __name__ == "__main__":
    # Command line args
    chrome_auto = "--chrome" in sys.argv
    monitor_x = None  # None = auto-detect

    for arg in sys.argv:
        if arg.startswith("--monitor="):
            val = arg.split("=")[1]
            if val.lower() == "auto":
                monitor_x = None
            else:
                try:
                    monitor_x = int(val)
                except:
                    pass
        if arg.startswith("--port="):
            try:
                PORT = int(arg.split("=")[1])
            except:
                pass

    print("=" * 50)
    print("  PosClientMonitor - POS Display Server")
    print("=" * 50)
    print("  Port    : %d" % PORT)
    print("  URL     : http://localhost:%d" % PORT)
    print("  Monitor : %s" % ("AUTO" if monitor_x is None else str(monitor_x)))
    print("  API     : POST /api/update")
    print("            POST /api/clear")
    print("            GET  /api/ping")
    print("=" * 50)

    server = http.server.HTTPServer(("0.0.0.0", PORT), POSHandler)

    # Start server in thread
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print("[OK] Server ishlayir.")

    # Auto-launch Chrome if requested
    if chrome_auto:
        time.sleep(1)
        launch_chrome(monitor_x)

    print("  Dayandirmaq: Ctrl+C")
    print()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[OK] Server dayandirildi.")
        server.shutdown()
