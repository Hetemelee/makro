"""
DPI ve Ekran Yöneticisi
Windows ölçeklendirme (%125, %150 vb.) kaynaklı koordinat kaymalarını önler
ve ekran metrikleri / imleç ortalama işlemlerini sağlar.
"""
import ctypes
from typing import Tuple

_dpi_initialized = False

def init_dpi_awareness() -> bool:
    """
    Windows DPI Awareness ayarını etkinleştirir.
    ctypes.windll.shcore.SetProcessDpiAwareness(2) önceliklidir (Per-Monitor DPI Aware v2).
    Eski Windows sürümleri için SetProcessDPIAware() fallback olarak çağrılır.
    """
    global _dpi_initialized
    if _dpi_initialized:
        return True

    success = False
    try:
        # 2 = PROCESS_PER_MONITOR_DPI_AWARE
        res = ctypes.windll.shcore.SetProcessDpiAwareness(2)
        success = (res == 0)
    except Exception:
        try:
            # Fallback for Windows Vista/7/8
            res = ctypes.windll.user32.SetProcessDPIAware()
            success = bool(res)
        except Exception:
            success = False

    _dpi_initialized = True
    return success

def get_primary_screen_size() -> Tuple[int, int]:
    """
    Birincil ekranın piksel genişlik ve yükseklik değerlerini döner.
    DPI aware çağrısı yapıldığı için gerçek fiziksel pikselleri verir.
    """
    init_dpi_awareness()
    user32 = ctypes.windll.user32
    # SM_CXSCREEN = 0, SM_CYSCREEN = 1
    width = user32.GetSystemMetrics(0)
    height = user32.GetSystemMetrics(1)
    return width, height

def center_mouse_cursor() -> Tuple[int, int]:
    """
    Fare imlecini otomatik olarak birincil ekranın tam ortasına taşır.
    (ekran_genişliği // 2, ekran_yüksekliği // 2)
    """
    width, height = get_primary_screen_size()
    center_x = width // 2
    center_y = height // 2
    ctypes.windll.user32.SetCursorPos(center_x, center_y)
    return center_x, center_y

def get_cursor_position() -> Tuple[int, int]:
    """Mevcut fare imleci koordinatlarını döner."""
    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y
