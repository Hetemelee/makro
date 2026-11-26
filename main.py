"""
Piramit Makro Kaydedici ve Oynatıcı - Giriş Noktası
Windows DPI ayarlarını etkinleştirir ve ana arayüzü başlatır.
"""
import sys
from dpi_manager import init_dpi_awareness
from gui_app import ModernMacroApp

def main():
    # 1. Windows Ölçeklendirme (DPI Scaling %125, %150 vb.) koordinat kaymalarını önle
    init_dpi_awareness()

    # 2. Ana Arayüzü Başlat
    app = ModernMacroApp()
    app.mainloop()

if __name__ == "__main__":
    main()
