"""
Toast Bildirim Penceresi (Toast Notification)
Ekranın sağ üst veya alt köşesinde beliren, odağı ASLA çalmayan (focus almayan),
yarı saydam ve belirlenen süre (1.5s) sonra kendiliğinden kaybolan hafif bildirim.
"""
import tkinter as tk
import ctypes
import threading
from typing import Optional
from config import TOAST_DURATION_MS, TOAST_ALPHA, COLOR_SUCCESS, COLOR_DANGER, COLOR_ACCENT

# Windows API Sabitleri
GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST = 0x00000008
SWP_NOACTIVATE = 0x0010
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_SHOWWINDOW = 0x0040
HWND_TOPMOST = -1
SW_SHOWNOACTIVATE = 4

class ToastNotification:
    """Odağı çalmayan bağımsız Toast Bildirimi"""

    @classmethod
    def show(
        cls,
        title: str,
        message: str = "",
        toast_type: str = "info",
        duration_ms: int = TOAST_DURATION_MS,
        parent: Optional[tk.Tk] = None
    ):
        """
        Herhangi bir thread'den güvenle toast bildirim göstermek için yardımcı fonksiyon.
        Mevcut aktif pencerenin odağını kesinlikle bozmaz.
        """
        # Aktif pencere HWND'sini önceden al
        user32 = ctypes.windll.user32
        active_hwnd = user32.GetForegroundWindow()

        def _create():
            toast = cls(
                title=title,
                message=message,
                toast_type=toast_type,
                duration_ms=duration_ms,
                master=parent,
                prior_active_hwnd=active_hwnd
            )
            toast.display()

        if parent is not None:
            parent.after(0, _create)
        else:
            threading.Thread(target=_create, daemon=True).start()

    def __init__(
        self,
        title: str,
        message: str = "",
        toast_type: str = "info",
        duration_ms: int = TOAST_DURATION_MS,
        master: Optional[tk.Tk] = None,
        prior_active_hwnd: int = 0
    ):
        self.title_text = title
        self.message_text = message
        self.toast_type = toast_type
        self.duration_ms = duration_ms
        self.master = master
        self.prior_active_hwnd = prior_active_hwnd
        self.window = None

    def display(self):
        # Renk ve ikon seçimi
        if self.toast_type == "success":
            accent_color = COLOR_SUCCESS
            icon = "●"
        elif self.toast_type in ("danger", "stop"):
            accent_color = COLOR_DANGER
            icon = "■"
        else:
            accent_color = COLOR_ACCENT
            icon = "▶"

        # Bağımsız Toplevel oluştur
        self.window = tk.Toplevel()
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.attributes("-alpha", TOAST_ALPHA)
        self.window.configure(bg="#161b22")

        # Çerçeve ve Tasarım
        outer_frame = tk.Frame(
            self.window,
            bg=accent_color,
            bd=0,
            highlightthickness=1,
            highlightbackground=accent_color,
            highlightcolor=accent_color
        )
        outer_frame.pack(fill="both", expand=True)

        inner_frame = tk.Frame(outer_frame, bg="#161b22", padx=14, pady=10)
        inner_frame.pack(fill="both", expand=True, padx=1, pady=1)

        header_frame = tk.Frame(inner_frame, bg="#161b22")
        header_frame.pack(fill="x", anchor="w")

        icon_label = tk.Label(
            header_frame,
            text=icon,
            font=("Segoe UI", 12, "bold"),
            fg=accent_color,
            bg="#161b22"
        )
        icon_label.pack(side="left", padx=(0, 8))

        title_label = tk.Label(
            header_frame,
            text=self.title_text,
            font=("Segoe UI", 10, "bold"),
            fg="#f0f6fc",
            bg="#161b22"
        )
        title_label.pack(side="left")

        if self.message_text:
            msg_label = tk.Label(
                inner_frame,
                text=self.message_text,
                font=("Segoe UI", 9),
                fg="#8b949e",
                bg="#161b22"
            )
            msg_label.pack(anchor="w", padx=(22, 0), pady=(3, 0))

        # Boyut ve konumlandırma
        self.window.update_idletasks()
        w = max(240, self.window.winfo_reqwidth() + 10)
        h = max(55, self.window.winfo_reqheight() + 6)

        user32 = ctypes.windll.user32
        screen_w = user32.GetSystemMetrics(0)
        pos_x = screen_w - w - 24
        pos_y = 36

        self.window.geometry(f"{w}x{h}+{pos_x}+{pos_y}")

        # Win32 HWND ayarları: WS_EX_NOACTIVATE uygulayarak odağın çalınmasını kesinlikle engelle
        self._show_without_activation(pos_x, pos_y, w, h)

        # Otomatik kaybolma zamanlayıcısı
        self.window.after(self.duration_ms, self._fade_out_and_destroy)

    def _show_without_activation(self, x: int, y: int, w: int, h: int):
        """Pencereyi odak almadan en üstte (topmost) gösterir ve önceki aktif pencereyi korur."""
        try:
            user32 = ctypes.windll.user32
            hwnd = self.window.winfo_id()

            # Extended style: WS_EX_NOACTIVATE | WS_EX_TOPMOST
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style |= WS_EX_NOACTIVATE | WS_EX_TOPMOST
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)

            # SWP_NOACTIVATE ile görünür yap
            user32.SetWindowPos(
                hwnd, HWND_TOPMOST, x, y, w, h,
                SWP_SHOWWINDOW | SWP_NOACTIVATE
            )
            user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)

            # Eğer odak yine de kaydıysa önceki aktif uygulamaya geri ver
            if self.prior_active_hwnd and self.prior_active_hwnd != hwnd:
                user32.SetForegroundWindow(self.prior_active_hwnd)
        except Exception:
            try:
                self.window.deiconify()
            except Exception:
                pass

    def _fade_out_and_destroy(self):
        """Pencereyi yavaşça söndürerek yok eder."""
        try:
            if not self.window or not self.window.winfo_exists():
                return
            alpha = self.window.attributes("-alpha")
            if alpha > 0.15:
                self.window.attributes("-alpha", alpha - 0.15)
                self.window.after(30, self._fade_out_and_destroy)
            else:
                self.window.destroy()
        except Exception:
            if self.window and self.window.winfo_exists():
                self.window.destroy()
