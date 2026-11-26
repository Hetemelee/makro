# ⚡ Piramit Makro Yöneticisi (Keyboard & Mouse Macro Recorder & Player)

Windows işletim sistemi için geliştirilmiş, yüksek performanslı, Python tabanlı ve modern **CustomTkinter** arayüzüne sahip profesyonel klavye ve fare makro kayıt ve oynatma yazılımı.

---

## 🌟 Öne Çıkan Özellikler

- **Modern & Şık Arayüz**: CustomTkinter ile oluşturulmuş koyu tema (Dark Theme), akıcı ve modüler tasarım.
- **Global Kısayol Desteği (Background Hotkeys)**:
  - `F1`: Kaydı Başlat (Uygulama simge durumundayken veya arka plandayken dahi çalışır).
  - `F2`: Kaydı Bitir ve Kaydet.
  - `F10`: Seçili Makroyu Oynat.
  - `F11`: Acil Durdurma (Oynatmayı anında milisaniyeler içinde keser).
- **Yüksek DPI ve Ölçeklendirme Uyumluluğu**:
  - `ctypes.windll.shcore.SetProcessDpiAwareness(2)` (Per-Monitor DPI Aware v2) ile %125, %150 veya %200 gibi Windows ölçeklendirmelerinde fare koordinatlarında herhangi bir kayma yaşanmaz.
- **Akıllı İmleç Ortalama**:
  - F1 tuşuna basıldığı anda fare imleci otomatik olarak birincil ekranın tam merkezine (`genişlik / 2`, `yükseklik / 2`) taşınır ve kayıt buradan başlar.
- **Odağı Çalmayan Toast Bildirimleri (Non-Activating Toast)**:
  - Kayıt başladığında veya durduğunda, aktif olan pencerenin veya oyunun odağını çalmayan (`WS_EX_NOACTIVATE`), yarı saydam ve 1.5 saniye sonra kendi kendine kaybolan zarif ekran bildirimleri.
- **Milisaniye Hassasiyetinde Olay Kaydı**:
  - Fare hareketleri (kesintisiz koordinat takibi), tıklamalar (sol, sağ, orta basma/bırakma), tekerlek kaydırmaları ve klavye tuş basma/bırakma olayları.
  - F1, F2, F10 ve F11 kontrol tuşları makro içeriğine dahil edilmez.
- **Gelişmiş Oynatıcı (Player)**:
  - **Hız Çarpanı**: 0.5x, 1.0x, 1.5x, 2.0x, 3.0x, 5.0x hız seçenekleri.
  - **Tekrar Sayısı**: Belirlenen sayıda tekrar veya `0` girilerek süresiz (sonsuz döngü) oynatma.
  - **Acil Durdurma Koruması**: Oynatma F11 ile aniden durdurulduğunda basılı kalmış olabilecek klavye ve fare tuşları otomatik olarak serbest bırakılır.
- **JSON Tabanlı Depolama**:
  - Tüm makrolar `macros/` dizini altında bağımsız, okunabilir `.json` dosyaları olarak saklanır.
  - Arayüz üzerinden kolayca yeniden adlandırılabilir veya silinebilir.

---

## 📂 Proje Mimarisi

```text
piramit-bilgisayar/
├── main.py               # Uygulama giriş noktası ve DPI başlatma
├── gui_app.py            # Modern CustomTkinter masaüstü arayüzü
├── recorder.py           # Pynput tabanlı fare/klavye kayıt motoru
├── player.py             # Kesintiye duyarlı ve hızlı oynatma motoru
├── hotkey_listener.py    # Global arka plan kısayol dinleyicisi (F1, F2, F10, F11)
├── macro_storage.py      # JSON dosya kayıt, okuma, adlandırma ve silme yönetimi
├── dpi_manager.py        # Windows DPI Awareness ve ekran metrikleri
├── toast_notifier.py     # Win32 odağı çalmayan Toast bildirim penceresi
├── config.py             # Yapılandırma, renkler ve kısayol tanımları
├── requirements.txt      # Gerekli Python kütüphaneleri
├── run.bat               # Windows için tek tıkla çalıştırma betiği
└── macros/               # Kaydedilen JSON makro dosyaları
```

---

## 🚀 Kurulum ve Çalıştırma

### 1. Gereksinimleri Yükleme
Terminal veya PowerShell üzerinde proje dizinindeyken:
```bash
pip install -r requirements.txt
```

### 2. Uygulamayı Başlatma
Doğrudan `run.bat` dosyasına çift tıklayabilir veya konsoldan şu komutu çalıştırabilirsiniz:
```bash
python main.py
```

---

## ⌨️ Kısayol Tuşları Tablosu

| Tuş | Fonksiyon | Açıklama |
|---|---|---|
| **F1** | 🔴 Kaydı Başlat | İmleç ekran ortasına alınır, toast gösterilir ve kayıt başlar. |
| **F2** | ⏹ Kaydı Bitir | Kayıt durdurulur ve otomatik tarih ismiyle JSON'a kaydedilir. |
| **F10** | ▶ Makroyu Oynat | Seçili makro belirtilen hız ve tekrar ile oynatılır. |
| **F11** | 🛑 Acil Durdurma | Oynatma döngüsü anında kesilir ve tüm tuşlar bırakılır. |

---

## 🛡️ Teknik Güvenlik ve Kararlılık
- Arayüzün donmasını engellemek için tüm dinleyiciler ve oynatıcı arka plan thread'lerinde çalışır.
- Thread-safe UI güncellemeleri Tkinter `after()` mekanizması ile ana iş parçacığına yönlendirilir.
