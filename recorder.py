"""
Makro Kaydedici Motoru (MacroRecorder)
Pynput dinleyicilerini kullanarak fare ve klavye hareketlerini milisaniye
hassasiyetinde kaydeder.
Kayıt F1 ile başladıktan sonra SADECE F2 (durdurma tuşu) filtrelenir,
Ctrl+S dahil tüm tuş kombinasyonları eksiksiz kaydedilir.
"""
import time
import threading
from datetime import datetime
from typing import List, Dict, Any, Optional, Callable
from pynput import mouse, keyboard
from dpi_manager import center_mouse_cursor, get_primary_screen_size

class MacroRecorder:
    def __init__(
        self,
        on_status_change: Optional[Callable[[str], None]] = None,
        on_event_recorded: Optional[Callable[[int], None]] = None
    ):
        self.is_recording = False
        self.events: List[Dict[str, Any]] = []
        self.start_time: float = 0.0
        self.last_event_time: float = 0.0
        self.lock = threading.Lock()

        self.mouse_listener: Optional[mouse.Listener] = None
        self.keyboard_listener: Optional[keyboard.Listener] = None

        self.on_status_change = on_status_change
        self.on_event_recorded = on_event_recorded

        # Son fare pozisyonu (gereksiz sıfır hareketleri filtrelemek için)
        self.last_mouse_pos = (-1, -1)

    def start(self) -> bool:
        """Kayıt sürecini başlatır."""
        with self.lock:
            if self.is_recording:
                return False

            self.events = []
            self.is_recording = True

            # 1. Fare imlecini birincil ekranın tam ortasına taşı
            center_x, center_y = center_mouse_cursor()
            self.last_mouse_pos = (center_x, center_y)

            # 2. Zamanlayıcıyı başlat
            self.start_time = time.perf_counter()
            self.last_event_time = self.start_time

            # İlk olay olarak ekran ortasını kaydet (delay = 0.0)
            self.events.append({
                "type": "move",
                "x": center_x,
                "y": center_y,
                "delay": 0.0
            })

            # 3. Dinleyicileri başlat
            self.mouse_listener = mouse.Listener(
                on_move=self._on_mouse_move,
                on_click=self._on_mouse_click,
                on_scroll=self._on_mouse_scroll
            )
            self.keyboard_listener = keyboard.Listener(
                on_press=self._on_key_press,
                on_release=self._on_key_release
            )

            self.mouse_listener.daemon = True
            self.keyboard_listener.daemon = True

            self.mouse_listener.start()
            self.keyboard_listener.start()

        if self.on_status_change:
            self.on_status_change("recording")

        return True

    def stop(self) -> Optional[Dict[str, Any]]:
        """Kayıt sürecini durdurur ve toplanan makro verisini döner."""
        with self.lock:
            if not self.is_recording:
                return None

            self.is_recording = False
            total_duration = max(0.0, time.perf_counter() - self.start_time)

            if self.mouse_listener:
                self.mouse_listener.stop()
                self.mouse_listener = None

            if self.keyboard_listener:
                self.keyboard_listener.stop()
                self.keyboard_listener = None

            screen_w, screen_h = get_primary_screen_size()

            macro_data = {
                "name": "",  # Kaydetme sırasında atanacak
                "created_at": datetime.now().isoformat(),
                "total_duration": round(total_duration, 3),
                "event_count": len(self.events),
                "screen_resolution": [screen_w, screen_h],
                "events": list(self.events)
            }

        if self.on_status_change:
            self.on_status_change("idle")

        return macro_data

    def _add_event(self, event_dict: Dict[str, Any]):
        """Olayı gecikme süresi ile listeye ekler."""
        if not self.is_recording:
            return

        now = time.perf_counter()
        delay = max(0.0, now - self.last_event_time)
        self.last_event_time = now

        event_dict["delay"] = round(delay, 5)
        self.events.append(event_dict)

        if self.on_event_recorded:
            self.on_event_recorded(len(self.events))

    # --- Fare Dinleyicileri ---

    def _on_mouse_move(self, x: int, y: int):
        if not self.is_recording:
            return
        if (x, y) == self.last_mouse_pos:
            return
        self.last_mouse_pos = (x, y)
        self._add_event({
            "type": "move",
            "x": int(x),
            "y": int(y)
        })

    def _on_mouse_click(self, x: int, y: int, button: mouse.Button, pressed: bool):
        if not self.is_recording:
            return
        self._add_event({
            "type": "click",
            "x": int(x),
            "y": int(y),
            "button": button.name,
            "pressed": pressed
        })

    def _on_mouse_scroll(self, x: int, y: int, dx: int, dy: int):
        if not self.is_recording:
            return
        self._add_event({
            "type": "scroll",
            "x": int(x),
            "y": int(y),
            "dx": int(dx),
            "dy": int(dy)
        })

    # --- Klavye Dinleyicileri ---

    def _is_hotkey_to_filter(self, key) -> bool:
        """
        Kayıt başladıktan sonra SADECE F2 (kayıt durdurma tuşu) filtrelenir.
        Kullanıcı isteği: F2 hariç tüm tuşlar (F1, F10, F11, Ctrl+S vb.) serbesttir.
        """
        if key == keyboard.Key.f2:
            return True
        return False

    def _on_key_press(self, key):
        if not self.is_recording:
            return
        if self._is_hotkey_to_filter(key):
            return

        event_data = self._serialize_key(key)
        event_data["action"] = "press"
        self._add_event(event_data)

    def _on_key_release(self, key):
        if not self.is_recording:
            return
        if self._is_hotkey_to_filter(key):
            return

        event_data = self._serialize_key(key)
        event_data["action"] = "release"
        self._add_event(event_data)

    def _serialize_key(self, key) -> Dict[str, Any]:
        """
        Klavye tuşunu JSON uyumlu sözlüğe dönüştürür.
        Windows'ta Ctrl basılıyken gelen ASCII kontrol karakterlerini ('\x13' -> 's')
        ve Sanal Tuş (VK) kodlarını kusursuz şekilde çözümler.
        """
        event_data = {"type": "key"}

        if hasattr(key, "name") and key.name is not None:
            # Özel tuşlar: ctrl_l, ctrl_r, shift, alt, enter, space, f1 vb.
            event_data["key_type"] = "special"
            event_data["value"] = key.name
            vk_val = getattr(key, "value", None)
            if hasattr(vk_val, "vk"):
                event_data["vk"] = vk_val.vk
            else:
                event_data["vk"] = getattr(key, "vk", None)

        elif hasattr(key, "char") and key.char is not None:
            ch = key.char
            vk = getattr(key, "vk", None)

            # Ctrl kombinasyonları (ASCII 1..26: Ctrl+A..Ctrl+Z)
            # Örneğin Ctrl+S durumunda ch = '\x13' (19) gelir.
            # Bunu gerçek 's' harfine ve sanal tuş kodu vk=83'e dönüştürüyoruz!
            if len(ch) == 1 and 1 <= ord(ch) <= 26:
                real_char = chr(ord(ch) + 96)  # 19 -> 's'
                if vk is None:
                    vk = ord(real_char.upper())  # 83
                event_data["key_type"] = "char"
                event_data["value"] = real_char
                event_data["vk"] = vk
            elif len(ch) == 1 and ord(ch) < 32:
                # Diğer özel kontrol kodları
                event_data["key_type"] = "char"
                event_data["value"] = None
                event_data["vk"] = vk
            else:
                event_data["key_type"] = "char"
                event_data["value"] = ch
                event_data["vk"] = vk

        elif hasattr(key, "vk") and key.vk is not None:
            event_data["key_type"] = "vk"
            event_data["value"] = None
            event_data["vk"] = key.vk

        else:
            event_data["key_type"] = "unknown"
            event_data["value"] = str(key)
            event_data["vk"] = getattr(key, "vk", None)

        return event_data
