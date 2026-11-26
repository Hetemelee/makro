"""
Global Kısayol Yöneticisi (GlobalHotkeyListener)
Uygulama arka plandayken veya simge durumundayken bile F1, F2, F10, F11
tuşlarına basıldığında tetiklenen global dinleyici.
"""
import threading
from typing import Callable, Optional
from pynput import keyboard

class GlobalHotkeyListener:
    def __init__(
        self,
        on_record_start: Optional[Callable[[], None]] = None,
        on_record_stop: Optional[Callable[[], None]] = None,
        on_play_start: Optional[Callable[[], None]] = None,
        on_play_stop: Optional[Callable[[], None]] = None,
    ):
        self.on_record_start = on_record_start
        self.on_record_stop = on_record_stop
        self.on_play_start = on_play_start
        self.on_play_stop = on_play_stop

        self.listener: Optional[keyboard.Listener] = None
        self._running = False
        self._lock = threading.Lock()

    def start(self):
        with self._lock:
            if self._running:
                return
            self._running = True

            self.listener = keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release
            )
            self.listener.daemon = True
            self.listener.start()

    def stop(self):
        with self._lock:
            self._running = False
            if self.listener:
                self.listener.stop()
                self.listener = None

    def _on_press(self, key):
        pass

    def _on_release(self, key):
        if not self._running:
            return

        try:
            if key == keyboard.Key.f1:
                if self.on_record_start:
                    threading.Thread(target=self.on_record_start, daemon=True).start()

            elif key == keyboard.Key.f2:
                if self.on_record_stop:
                    threading.Thread(target=self.on_record_stop, daemon=True).start()

            elif key == keyboard.Key.f10:
                if self.on_play_start:
                    threading.Thread(target=self.on_play_start, daemon=True).start()

            elif key == keyboard.Key.f11:
                if self.on_play_stop:
                    threading.Thread(target=self.on_play_stop, daemon=True).start()

        except Exception as e:
            print(f"Kısayol işleme hatası: {e}")
