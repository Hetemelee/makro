"""
Makro Oynatıcı Motoru (MacroPlayer)
Kaydedilmiş makro olaylarını belirlenen hız çarpanı ve tekrar sayısıyla
birebir zamanlama ve koordinatlarla oynatır.
Sanal tuş kodları (VK) sayesinde Ctrl+S gibi tüm kısayolları donanım seviyesinde icra eder.
F11 acil durdurma desteğine sahiptir.
"""
import time
import threading
from typing import Dict, Any, Optional, Callable
from pynput import mouse, keyboard
from pynput.mouse import Button
from pynput.keyboard import Key, KeyCode

class MacroPlayer:
    def __init__(
        self,
        on_status_change: Optional[Callable[[str], None]] = None,
        on_progress: Optional[Callable[[int, int, int], None]] = None
    ):
        self.is_playing = False
        self.stop_requested = False
        self.current_thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()

        self.mouse_controller = mouse.Controller()
        self.keyboard_controller = keyboard.Controller()

        self.on_status_change = on_status_change
        self.on_progress = on_progress

        # Oynatma sırasında basılı kalan tuşları takip et (acil durdurmada serbest bırakmak için)
        self.pressed_keys = set()
        self.pressed_mouse_buttons = set()

    def play(
        self,
        macro_data: Dict[str, Any],
        speed: float = 1.0,
        repeat_count: int = 1
    ) -> bool:
        """
        Makroyu arka plan iş parçacığında (thread) oynatmaya başlar.
        speed: Oynatma hızı çarpanı (örn: 0.5x, 1.0x, 2.0x)
        repeat_count: Kaç kez tekrarlanacağı (0 = sonsuz döngü)
        """
        with self.lock:
            if self.is_playing:
                return False

            self.is_playing = True
            self.stop_requested = False
            self.pressed_keys.clear()
            self.pressed_mouse_buttons.clear()

            self.current_thread = threading.Thread(
                target=self._play_worker,
                args=(macro_data, max(0.1, speed), max(0, repeat_count)),
                daemon=True
            )
            self.current_thread.start()

        if self.on_status_change:
            self.on_status_change("playing")

        return True

    def stop(self):
        """Oynatmayı anında durdurur (Acil Durdurma - F11)."""
        self.stop_requested = True
        self._release_all_inputs()

        if self.on_status_change:
            self.on_status_change("idle")

    def _interruptible_sleep(self, duration: float) -> bool:
        """
        Küçük aralıklarla uyuyarak acil durdurma (F11) sinyaline anında (en fazla 5ms) tepki verir.
        Eğer durdurma istendiyse False döner.
        """
        if duration <= 0:
            return not self.stop_requested

        end_time = time.perf_counter() + duration
        while time.perf_counter() < end_time:
            if self.stop_requested:
                return False
            remaining = end_time - time.perf_counter()
            time.sleep(min(0.005, max(0.0, remaining)))

        return not self.stop_requested

    def _play_worker(self, macro_data: Dict[str, Any], speed: float, repeat_count: int):
        events = macro_data.get("events", [])
        total_events = len(events)
        iteration = 0

        try:
            while not self.stop_requested:
                iteration += 1

                for step_idx, event in enumerate(events):
                    if self.stop_requested:
                        break

                    # Gecikmeyi hız çarpanına bölerek bekle
                    delay = event.get("delay", 0.0) / speed
                    if not self._interruptible_sleep(delay):
                        break

                    # Olayı icra et
                    self._execute_event(event)

                    if self.on_progress and step_idx % 5 == 0:
                        self.on_progress(iteration, repeat_count, step_idx + 1)

                if self.stop_requested:
                    break

                # Belirlenen tekrar sayısına ulaşıldıysa bitir (0 = sonsuz)
                if repeat_count > 0 and iteration >= repeat_count:
                    break

        except Exception as e:
            print(f"Makro oynatma hatası: {e}")
        finally:
            self._release_all_inputs()
            with self.lock:
                self.is_playing = False
                self.stop_requested = False

            if self.on_status_change:
                self.on_status_change("idle")

    def _execute_event(self, event: Dict[str, Any]):
        event_type = event.get("type")

        try:
            if event_type == "move":
                x = event.get("x", 0)
                y = event.get("y", 0)
                self.mouse_controller.position = (x, y)

            elif event_type == "click":
                x = event.get("x")
                y = event.get("y")
                btn_name = event.get("button", "left")
                pressed = event.get("pressed", True)

                if x is not None and y is not None:
                    self.mouse_controller.position = (x, y)

                btn = getattr(Button, btn_name, Button.left)
                if pressed:
                    self.mouse_controller.press(btn)
                    self.pressed_mouse_buttons.add(btn)
                else:
                    self.mouse_controller.release(btn)
                    self.pressed_mouse_buttons.discard(btn)

            elif event_type == "scroll":
                x = event.get("x")
                y = event.get("y")
                dx = event.get("dx", 0)
                dy = event.get("dy", 0)

                if x is not None and y is not None:
                    self.mouse_controller.position = (x, y)
                self.mouse_controller.scroll(dx, dy)

            elif event_type == "key":
                action = event.get("action", "press")
                key_type = event.get("key_type")
                value = event.get("value")
                vk = event.get("vk")

                k = None

                # 1. Özel tuşlar (Ctrl, Shift, Alt, Enter, Space, Backspace, Esc vb.)
                if key_type == "special" and value:
                    k = getattr(Key, value, None)

                # 2. Sanal Tuş (VK) Kodu
                # Windows'ta Ctrl+S, Ctrl+C gibi kısayolların uygulamalarda tetiklenmesi için
                # donanım seviyesinde Sanal Tuş Kodu (VK) gereklidir.
                if k is None and vk is not None:
                    try:
                        k = KeyCode.from_vk(vk)
                    except Exception:
                        k = None

                # 3. Karakter tabanlı çözümleme
                if k is None and value:
                    if len(value) == 1 and 1 <= ord(value) <= 26:
                        # Eski kayıtlardan kalma kontrol karakteri varsa ('\x13' vb.)
                        real_char = chr(ord(value) + 96)
                        try:
                            k = KeyCode.from_vk(ord(real_char.upper()))
                        except Exception:
                            k = real_char
                    else:
                        k = value

                if k is not None:
                    if action == "press":
                        self.keyboard_controller.press(k)
                        self.pressed_keys.add(k)
                    else:
                        self.keyboard_controller.release(k)
                        self.pressed_keys.discard(k)

        except Exception as e:
            pass

    def _release_all_inputs(self):
        """Basılı kalmış klavye ve fare tuşlarını güvenle serbest bırakır."""
        for btn in list(self.pressed_mouse_buttons):
            try:
                self.mouse_controller.release(btn)
            except Exception:
                pass
        self.pressed_mouse_buttons.clear()

        for k in list(self.pressed_keys):
            try:
                self.keyboard_controller.release(k)
            except Exception:
                pass
        self.pressed_keys.clear()
