"""
Piramit Makro Kaydedici ve Oynatıcı - Yapılandırma Dosyası
"""
import os
from pathlib import Path

# Dizinler
BASE_DIR = Path(__file__).resolve().parent
MACROS_DIR = BASE_DIR / "macros"
MACROS_DIR.mkdir(parents=True, exist_ok=True)

# Kısayol Tuşları Tanımları
HOTKEYS = {
    "RECORD_START": "f1",
    "RECORD_STOP": "f2",
    "PLAY_START": "f10",
    "PLAY_STOP": "f11",
}

# Toast Bildirim Ayarları
TOAST_DURATION_MS = 1500  # 1.5 saniye
TOAST_ALPHA = 0.90        # Yarı saydamlık
TOAST_POSITION = "top-right"  # "top-right", "bottom-right", "center"

# Tema ve Renkler (Dark Theme)
THEME_MODE = "dark"
COLOR_ACCENT = "#1f6aa5"
COLOR_SUCCESS = "#2ea043"
COLOR_DANGER = "#da3633"
COLOR_WARNING = "#d29922"
COLOR_BG_CARD = "#21262d"
COLOR_BG_SIDEBAR = "#161b22"
COLOR_TEXT_PRIMARY = "#f0f6fc"
COLOR_TEXT_SECONDARY = "#8b949e"

# Oynatma Varsayılanları
DEFAULT_PLAY_SPEED = 1.0
DEFAULT_REPEAT_COUNT = 1  # 0 = Sonsuz döngü
