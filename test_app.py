"""
Bileşen Doğrulama ve Test Scripti
DPI, Storage, Recorder, Player ve Kısayol Tuşları (Ctrl+S dahil) testlerini icra eder.
"""
import sys
import time
from pynput.keyboard import Key, KeyCode
from dpi_manager import init_dpi_awareness, get_primary_screen_size, center_mouse_cursor, get_cursor_position
from macro_storage import MacroStorage
from recorder import MacroRecorder
from player import MacroPlayer

def run_tests():
    print("[1] DPI Awareness Testi...")
    dpi_ok = init_dpi_awareness()
    print(f"    DPI Awareness: {dpi_ok}")
    w, h = get_primary_screen_size()
    print(f"    Ekran Çözünürlüğü: {w}x{h}")
    assert w > 0 and h > 0, "Ekran boyutları alınamadı!"

    print("\n[2] İmleç Ortalama Testi...")
    cx, cy = center_mouse_cursor()
    print(f"    Ekran Ortası: ({cx}, {cy})")
    pos_x, pos_y = get_cursor_position()
    print(f"    Mevcut İmleç Konumu: ({pos_x}, {pos_y})")

    print("\n[3] Tuş Filtreleme Testi (SADECE F2 Filtrelenmeli)...")
    recorder = MacroRecorder()
    assert recorder._is_hotkey_to_filter(Key.f2) is True, "F2 filtrelenmeli!"
    assert recorder._is_hotkey_to_filter(Key.f1) is False, "F1 filtrelenmemeli (kayıt esnasında serbest)!"
    assert recorder._is_hotkey_to_filter(Key.f10) is False, "F10 filtrelenmemeli!"
    assert recorder._is_hotkey_to_filter(Key.f11) is False, "F11 filtrelenmemeli!"
    assert recorder._is_hotkey_to_filter(Key.ctrl_l) is False, "Ctrl filtrelenmemeli!"
    print("    Filtre kuralı doğrulandı: SADECE F2 filtreleniyor, diğer tüm tuşlar serbest.")

    print("\n[4] Ctrl + S ve Kısayol Tuş Serileştirme Testi...")
    # Windows'ta Ctrl basılıyken 's' basıldığında char='\x13', vk=83 gelir
    ctrl_key = Key.ctrl_l
    s_key_with_ctrl = KeyCode(char='\x13', vk=83)

    ser_ctrl = recorder._serialize_key(ctrl_key)
    ser_s = recorder._serialize_key(s_key_with_ctrl)

    print(f"    Ctrl serileştirme: {ser_ctrl}")
    print(f"    S (Ctrl ile) serileştirme: {ser_s}")

    assert ser_ctrl["key_type"] == "special" and ser_ctrl["value"] == "ctrl_l"
    assert ser_s["key_type"] == "char"
    assert ser_s["value"] == "s", f"Beklenen 's', gelen: {ser_s['value']}"
    assert ser_s["vk"] == 83, f"Beklenen vk 83, gelen: {ser_s['vk']}"
    print("    Ctrl + S serileştirme kusursuz ('\x13' -> 's', vk=83)!")

    print("\n[5] Makro Depolama (JSON) Testi...")
    storage = MacroStorage()
    sample_macro = {
        "name": "Test_Makro_Sample",
        "created_at": "2026-11-26T14:25:00",
        "total_duration": 1.25,
        "event_count": 4,
        "screen_resolution": [w, h],
        "events": [
            {"type": "move", "x": cx, "y": cy, "delay": 0.0},
            {"type": "key", "action": "press", "key_type": "special", "value": "ctrl_l", "vk": 162, "delay": 0.05},
            {"type": "key", "action": "press", "key_type": "char", "value": "s", "vk": 83, "delay": 0.02},
            {"type": "key", "action": "release", "key_type": "char", "value": "s", "vk": 83, "delay": 0.02},
            {"type": "key", "action": "release", "key_type": "special", "value": "ctrl_l", "vk": 162, "delay": 0.02}
        ]
    }
    saved_name = storage.save_macro(sample_macro)
    print(f"    Kaydedilen Makro Adı: {saved_name}")
    assert saved_name.startswith("Test_Makro_Sample")

    loaded = storage.load_macro(saved_name)
    assert loaded is not None
    assert len(loaded["events"]) == 5
    print(f"    Yüklenen Makro Olay Sayısı: {len(loaded['events'])}")

    # Temizlik
    storage.delete_macro(saved_name)
    print(f"    Test Makrosu Silindi.")

    print("\n[6] Oynatıcı (Player) Acil Durdurma ve Kısayol İcra Testi...")
    player = MacroPlayer()
    test_data = {
        "events": [
            {"type": "key", "action": "press", "key_type": "special", "value": "ctrl_l", "vk": 162, "delay": 0.01},
            {"type": "key", "action": "press", "key_type": "char", "value": "s", "vk": 83, "delay": 0.01},
            {"type": "key", "action": "release", "key_type": "char", "value": "s", "vk": 83, "delay": 0.01},
            {"type": "key", "action": "release", "key_type": "special", "value": "ctrl_l", "vk": 162, "delay": 0.01}
        ]
    }
    player.play(test_data, speed=2.0, repeat_count=1)
    time.sleep(0.08)
    player.stop()
    print("    Player kısayol icrası ve acil durdurma başarıyla çalıştı.")

    print("\n[7] GUI Import Kontrolü...")
    import customtkinter
    from gui_app import ModernMacroApp
    print("    CustomTkinter ve ModernMacroApp modülleri hatasız import edildi.")

    print("\n✅ TÜM TESTLER BAŞARIYLA GEÇTİ!")

if __name__ == "__main__":
    run_tests()
