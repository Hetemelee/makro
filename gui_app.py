"""
Piramit Makro Kaydedici ve Oynatıcı - GUI (CustomTkinter)
Modern, karanlık temalı, modüler ve responsive masaüstü arayüzü.
"""
import os
import sys
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox
from typing import Optional, Dict, Any, List
from pathlib import Path

import customtkinter as ctk

from config import (
    THEME_MODE, COLOR_ACCENT, COLOR_SUCCESS, COLOR_DANGER,
    COLOR_WARNING, COLOR_BG_CARD, COLOR_BG_SIDEBAR,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    DEFAULT_PLAY_SPEED, DEFAULT_REPEAT_COUNT, MACROS_DIR
)
from dpi_manager import get_primary_screen_size
from toast_notifier import ToastNotification
from macro_storage import MacroStorage
from recorder import MacroRecorder
from player import MacroPlayer
from hotkey_listener import GlobalHotkeyListener

# CustomTkinter genel ayarları
ctk.set_appearance_mode(THEME_MODE)
ctk.set_default_color_theme("blue")

class ModernMacroApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Pencere Yapılandırması
        self.title("Piramit Makro Yöneticisi | Klavye & Fare Otomasyonu")
        self.geometry("980x680")
        self.minsize(860, 600)

        # Modüller
        self.storage = MacroStorage()
        self.recorder = MacroRecorder(
            on_status_change=self._on_recorder_status_change,
            on_event_recorded=self._on_event_recorded
        )
        self.player = MacroPlayer(
            on_status_change=self._on_player_status_change,
            on_progress=self._on_player_progress
        )

        # Durum Değişkenleri
        self.macros_list: List[Dict[str, Any]] = []
        self.selected_macro_name: Optional[str] = None
        self.selected_macro_data: Optional[Dict[str, Any]] = None
        self.current_app_state = "idle"  # "idle", "recording", "playing"

        # DPI ve Ekran Bilgisi
        screen_w, screen_h = get_primary_screen_size()
        self.screen_info = f"{screen_w}x{screen_h}"

        # Arayüz Bileşenlerini Oluştur
        self._build_ui()

        # Global Kısayol Dinleyicisini Başlat
        self.hotkey_listener = GlobalHotkeyListener(
            on_record_start=self.trigger_record_start,
            on_record_stop=self.trigger_record_stop,
            on_play_start=self.trigger_play_start,
            on_play_stop=self.trigger_play_stop
        )
        self.hotkey_listener.start()

        # Makro listesini yükle
        self.refresh_macro_list()

        # Pencere kapatma olayı
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        # Ana Konteyner (Grid 2 sütun: Sol Panel (Liste), Sağ Panel (Detay/Kontrol))
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=0, minsize=320)
        self.grid_columnconfigure(1, weight=1)

        # --- ÜST BAŞLIK ÇUBUĞU (HEADER) ---
        self.header_frame = ctk.CTkFrame(self, height=64, corner_radius=0, fg_color=COLOR_BG_SIDEBAR)
        self.header_frame.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=0, pady=0)
        self.header_frame.grid_columnconfigure(1, weight=1)

        header_title = ctk.CTkLabel(
            self.header_frame,
            text="⚡ PİRAMİT MAKRO YÖNETİCİSİ",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        header_title.grid(row=0, column=0, padx=20, pady=16, sticky="w")

        # Canlı Durum Rozeti (Badge)
        self.status_badge = ctk.CTkLabel(
            self.header_frame,
            text="● SİSTEM HAZIR",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLOR_SUCCESS,
            fg_color="#1f2937",
            corner_radius=12,
            padx=14,
            pady=6
        )
        self.status_badge.grid(row=0, column=1, padx=20, pady=16, sticky="e")

        # --- SOL PANEL (Kayıtlı Makrolar Listesi) ---
        self.left_panel = ctk.CTkFrame(self, corner_radius=0, fg_color=COLOR_BG_SIDEBAR)
        self.left_panel.grid(row=1, column=0, sticky="nsew", padx=(0, 2), pady=0)
        self.left_panel.grid_rowconfigure(1, weight=1)
        self.left_panel.grid_columnconfigure(0, weight=1)

        # Sol Panel Başlığı ve Yenile Butonu
        left_header = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        left_header.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 10))
        left_header.grid_columnconfigure(0, weight=1)

        list_title = ctk.CTkLabel(
            left_header,
            text="Kayıtlı Makrolar",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        list_title.grid(row=0, column=0, sticky="w")

        self.macro_count_badge = ctk.CTkLabel(
            left_header,
            text="0",
            font=ctk.CTkFont(size=12),
            fg_color="#21262d",
            corner_radius=8,
            padx=8,
            pady=2
        )
        self.macro_count_badge.grid(row=0, column=1, padx=(6, 8))

        btn_refresh = ctk.CTkButton(
            left_header,
            text="↻",
            width=32,
            height=32,
            font=ctk.CTkFont(size=16),
            fg_color="#21262d",
            hover_color="#30363d",
            command=self.refresh_macro_list
        )
        btn_refresh.grid(row=0, column=2)

        # Makro Kartları Kaydırılabilir Liste Alanı
        self.macro_scroll_frame = ctk.CTkScrollableFrame(
            self.left_panel,
            fg_color="transparent",
            corner_radius=0
        )
        self.macro_scroll_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.macro_scroll_frame.grid_columnconfigure(0, weight=1)

        # Alt Klasör Aç Butonu
        btn_open_folder = ctk.CTkButton(
            self.left_panel,
            text="📁 Makro Klasörünü Aç",
            height=34,
            fg_color="#21262d",
            hover_color="#30363d",
            font=ctk.CTkFont(size=12),
            command=self._open_macros_folder
        )
        btn_open_folder.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))

        # --- SAĞ PANEL (Kontrol ve Detaylar) ---
        self.right_panel = ctk.CTkFrame(self, fg_color="#0d1117", corner_radius=0)
        self.right_panel.grid(row=1, column=1, sticky="nsew", padx=0, pady=0)
        self.right_panel.grid_rowconfigure(3, weight=1)
        self.right_panel.grid_columnconfigure(0, weight=1)

        # 1. KART: Seçili Makro Detayları
        self.details_card = ctk.CTkFrame(self.right_panel, fg_color=COLOR_BG_CARD, corner_radius=12)
        self.details_card.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 10))
        self.details_card.grid_columnconfigure(0, weight=1)

        self.lbl_selected_title = ctk.CTkLabel(
            self.details_card,
            text="Hiçbir Makro Seçilmedi",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY,
            anchor="w"
        )
        self.lbl_selected_title.grid(row=0, column=0, padx=18, pady=(14, 4), sticky="w")

        # Detay İstatistik Rozetleri Çerçevesi
        stats_frame = ctk.CTkFrame(self.details_card, fg_color="transparent")
        stats_frame.grid(row=1, column=0, padx=18, pady=(0, 12), sticky="w")

        self.lbl_stat_duration = ctk.CTkLabel(
            stats_frame,
            text="⏱ Süre: - sn",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_SECONDARY
        )
        self.lbl_stat_duration.pack(side="left", padx=(0, 16))

        self.lbl_stat_steps = ctk.CTkLabel(
            stats_frame,
            text="📊 Toplam Adım: -",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_SECONDARY
        )
        self.lbl_stat_steps.pack(side="left", padx=(0, 16))

        self.lbl_stat_date = ctk.CTkLabel(
            stats_frame,
            text="📅 Tarih: -",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_SECONDARY
        )
        self.lbl_stat_date.pack(side="left")

        # Düzenleme Butonları (Yeniden Adlandır / Sil)
        action_btn_frame = ctk.CTkFrame(self.details_card, fg_color="transparent")
        action_btn_frame.grid(row=0, column=1, rowspan=2, padx=18, pady=14, sticky="e")

        self.btn_rename = ctk.CTkButton(
            action_btn_frame,
            text="✏️ Yeniden Adlandır",
            width=140,
            height=32,
            fg_color="#30363d",
            hover_color="#484f58",
            command=self._prompt_rename_macro,
            state="disabled"
        )
        self.btn_rename.pack(side="top", pady=(0, 6))

        self.btn_delete = ctk.CTkButton(
            action_btn_frame,
            text="🗑️ Makroyu Sil",
            width=140,
            height=32,
            fg_color="#b62324",
            hover_color="#da3633",
            command=self._confirm_delete_macro,
            state="disabled"
        )
        self.btn_delete.pack(side="top")

        # 2. KART: Oynatma Ayarları
        settings_card = ctk.CTkFrame(self.right_panel, fg_color=COLOR_BG_CARD, corner_radius=12)
        settings_card.grid(row=1, column=0, sticky="ew", padx=20, pady=6)
        settings_card.grid_columnconfigure((0, 1), weight=1)

        # Oynatma Hızı
        speed_frame = ctk.CTkFrame(settings_card, fg_color="transparent")
        speed_frame.grid(row=0, column=0, padx=18, pady=14, sticky="w")

        lbl_speed = ctk.CTkLabel(
            speed_frame,
            text="⚡ Oynatma Hızı:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        lbl_speed.pack(anchor="w", pady=(0, 6))

        self.seg_speed = ctk.CTkSegmentedButton(
            speed_frame,
            values=["0.5x", "1.0x", "1.5x", "2.0x", "3.0x", "5.0x"],
            selected_color=COLOR_ACCENT,
            height=32
        )
        self.seg_speed.set("1.0x")
        self.seg_speed.pack(anchor="w")

        # Tekrar Sayısı
        repeat_frame = ctk.CTkFrame(settings_card, fg_color="transparent")
        repeat_frame.grid(row=0, column=1, padx=18, pady=14, sticky="e")

        lbl_repeat = ctk.CTkLabel(
            repeat_frame,
            text="🔁 Tekrar Sayısı (0 = Süresiz):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        lbl_repeat.pack(anchor="w", pady=(0, 6))

        repeat_input_subframe = ctk.CTkFrame(repeat_frame, fg_color="transparent")
        repeat_input_subframe.pack(anchor="w")

        self.entry_repeat = ctk.CTkEntry(
            repeat_input_subframe,
            width=80,
            height=32,
            justify="center",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.entry_repeat.insert(0, str(DEFAULT_REPEAT_COUNT))
        self.entry_repeat.pack(side="left", padx=(0, 10))

        btn_infinite = ctk.CTkButton(
            repeat_input_subframe,
            text="∞ Süresiz Yap",
            width=100,
            height=32,
            fg_color="#30363d",
            hover_color="#484f58",
            command=lambda: self._set_repeat_count(0)
        )
        btn_infinite.pack(side="left")

        # 3. KART: Manuel İşlem Butonları (Büyük ve Vurgulu)
        control_card = ctk.CTkFrame(self.right_panel, fg_color=COLOR_BG_CARD, corner_radius=12)
        control_card.grid(row=2, column=0, sticky="ew", padx=20, pady=8)
        control_card.grid_columnconfigure((0, 1), weight=1)

        # Kayıt Butonları Grubu
        self.btn_record_start = ctk.CTkButton(
            control_card,
            text="🔴 Kaydı Başlat (F1)",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=46,
            fg_color="#238636",
            hover_color="#2ea043",
            command=self.trigger_record_start
        )
        self.btn_record_start.grid(row=0, column=0, padx=12, pady=14, sticky="ew")

        self.btn_record_stop = ctk.CTkButton(
            control_card,
            text="⏹ Kaydı Bitir (F2)",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=46,
            fg_color="#8957e5",
            hover_color="#a371f7",
            command=self.trigger_record_stop,
            state="disabled"
        )
        self.btn_record_stop.grid(row=0, column=1, padx=12, pady=14, sticky="ew")

        # Oynatma Butonları Grubu
        self.btn_play_start = ctk.CTkButton(
            control_card,
            text="▶ Makroyu Oynat (F10)",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=46,
            fg_color=COLOR_ACCENT,
            hover_color="#1a5c8e",
            command=self.trigger_play_start,
            state="disabled"
        )
        self.btn_play_start.grid(row=1, column=0, padx=12, pady=(0, 14), sticky="ew")

        self.btn_play_stop = ctk.CTkButton(
            control_card,
            text="🛑 Acil Durdur (F11)",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=46,
            fg_color="#da3633",
            hover_color="#f85149",
            command=self.trigger_play_stop,
            state="disabled"
        )
        self.btn_play_stop.grid(row=1, column=1, padx=12, pady=(0, 14), sticky="ew")

        # 4. ALAN: Olay Özeti & İlerleme Göstergesi
        self.summary_box = ctk.CTkTextbox(
            self.right_panel,
            fg_color=COLOR_BG_CARD,
            corner_radius=12,
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color=COLOR_TEXT_SECONDARY
        )
        self.summary_box.grid(row=3, column=0, sticky="nsew", padx=20, pady=(4, 14))
        self.summary_box.insert("1.0", self._get_welcome_guide())
        self.summary_box.configure(state="disabled")

        # --- EN ALT DURUM ÇUBUĞU (STATUS BAR) ---
        self.status_bar = ctk.CTkFrame(self, height=32, corner_radius=0, fg_color="#161b22")
        self.status_bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=0, pady=0)
        self.status_bar.grid_columnconfigure(0, weight=1)

        self.lbl_shortcuts_info = ctk.CTkLabel(
            self.status_bar,
            text="⌨️ Kısayollar: [ F1: Kayıt Başlat ]   [ F2: Kayıt Bitir ]   [ F10: Oynat ]   [ F11: Acil Durdur ]",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#c9d1d9"
        )
        self.lbl_shortcuts_info.grid(row=0, column=0, padx=20, pady=6, sticky="w")

        lbl_dpi_info = ctk.CTkLabel(
            self.status_bar,
            text=f"🖥️ Çözünürlük: {self.screen_info} (DPI Aware v2)",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_SECONDARY
        )
        lbl_dpi_info.grid(row=0, column=1, padx=20, pady=6, sticky="e")

    # --- YARDIMCI VE BİLGİLENDİRME METİNLERİ ---

    def _get_welcome_guide(self) -> str:
        return (
            "╔════════════════════════════════════════════════════════════════════════════╗\n"
            "║                 PİRAMİT MAKRO YÖNETİCİSİ KULLANIM REHBERİ                  ║\n"
            "╚════════════════════════════════════════════════════════════════════════════╝\n\n"
            "  1. [F1] TUŞUNA BASARAK KAYDI BAŞLATIN:\n"
            "     • Uygulama simge durumundayken bile F1 tuşuna basabilirsiniz.\n"
            "     • Fare imleci otomatik olarak birincil ekranınızın ortasına taşınacaktır.\n"
            "     • Sağ üstte 'Kayıt Başladı' uyarısı görünecek ve milisaniye hassasiyetinde\n"
            "       fare hareketleri, tıklamalar ve klavye girdileri kaydedilecektir.\n\n"
            "  2. [F2] TUŞUNA BASARAK KAYDI DURDURUN:\n"
            "     • Kayıt sonlanır, otomatik olarak dosya oluşturulur ve listeye eklenir.\n\n"
            "  3. [F10] İLE OYNATIN, [F11] İLE ANINDA ACİL DURDURUN:\n"
            "     • Seçtiğiniz makro belirlenen hız ve tekrar ile kusursuz icra edilir.\n"
            "     • Acil bir durumda F11 tuşuna basarak oynatmayı milisaniyeler içinde kesin!\n"
        )

    def _set_repeat_count(self, count: int):
        self.entry_repeat.delete(0, "end")
        self.entry_repeat.insert(0, str(count))

    def _open_macros_folder(self):
        try:
            os.startfile(str(MACROS_DIR))
        except Exception:
            subprocess.Popen(["explorer", str(MACROS_DIR)])

    # --- MAKRO LİSTESİ YÖNETİMİ ---

    def refresh_macro_list(self):
        """Kayıtlı makroları klasörden yeniden okuyup sol paneli günceller."""
        for widget in self.macro_scroll_frame.winfo_children():
            widget.destroy()

        self.macros_list = self.storage.list_macros()
        self.macro_count_badge.configure(text=str(len(self.macros_list)))

        if not self.macros_list:
            empty_lbl = ctk.CTkLabel(
                self.macro_scroll_frame,
                text="Henüz kayıtlı makro yok.\nBaşlamak için F1'e basın.",
                font=ctk.CTkFont(size=13),
                text_color=COLOR_TEXT_SECONDARY,
                justify="center"
            )
            empty_lbl.pack(pady=40)
            self._select_macro(None)
            return

        # Listeyi doldur
        for macro in self.macros_list:
            name = macro["name"]
            duration = macro.get("total_duration", 0.0)
            steps = macro.get("event_count", 0)

            card = ctk.CTkFrame(
                self.macro_scroll_frame,
                fg_color="#21262d" if name == self.selected_macro_name else "#161b22",
                border_width=2 if name == self.selected_macro_name else 1,
                border_color=COLOR_ACCENT if name == self.selected_macro_name else "#30363d",
                corner_radius=8,
                cursor="hand2"
            )
            card.pack(fill="x", pady=4, padx=2)

            # Tıklama olayı bağlama
            def on_card_click(event, m_name=name):
                self._select_macro(m_name)

            title_lbl = ctk.CTkLabel(
                card,
                text=name,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=COLOR_TEXT_PRIMARY,
                anchor="w"
            )
            title_lbl.pack(fill="x", padx=12, pady=(8, 2))

            sub_lbl = ctk.CTkLabel(
                card,
                text=f"⏱ {duration:.1f}s  |  {steps} adım",
                font=ctk.CTkFont(size=11),
                text_color=COLOR_TEXT_SECONDARY,
                anchor="w"
            )
            sub_lbl.pack(fill="x", padx=12, pady=(0, 8))

            for w in (card, title_lbl, sub_lbl):
                w.bind("<Button-1>", on_card_click)

        # Eğer seçili makro listede yoksa en güncel olanı seç
        if not self.selected_macro_name or not any(m["name"] == self.selected_macro_name for m in self.macros_list):
            if self.macros_list:
                self._select_macro(self.macros_list[0]["name"])

    def _select_macro(self, macro_name: Optional[str]):
        self.selected_macro_name = macro_name
        if not macro_name:
            self.selected_macro_data = None
            self.lbl_selected_title.configure(text="Hiçbir Makro Seçilmedi")
            self.lbl_stat_duration.configure(text="⏱ Süre: -")
            self.lbl_stat_steps.configure(text="📊 Toplam Adım: -")
            self.lbl_stat_date.configure(text="📅 Tarih: -")
            self.btn_rename.configure(state="disabled")
            self.btn_delete.configure(state="disabled")
            self.btn_play_start.configure(state="disabled")
            return

        data = self.storage.load_macro(macro_name)
        self.selected_macro_data = data

        if not data:
            return

        # Bilgileri güncelle
        self.lbl_selected_title.configure(text=f"📄 {macro_name}")
        self.lbl_stat_duration.configure(text=f"⏱ Süre: {data.get('total_duration', 0.0):.2f} sn")
        self.lbl_stat_steps.configure(text=f"📊 Toplam Adım: {data.get('event_count', len(data.get('events', [])))}")

        created_str = data.get("created_at", "")
        if "T" in created_str:
            created_str = created_str.replace("T", " ")[:19]
        self.lbl_stat_date.configure(text=f"📅 {created_str}")

        self.btn_rename.configure(state="normal" if self.current_app_state == "idle" else "disabled")
        self.btn_delete.configure(state="normal" if self.current_app_state == "idle" else "disabled")
        self.btn_play_start.configure(state="normal" if self.current_app_state == "idle" else "disabled")

        # Sağ özet kutusuna olay dökümünü yazdır
        self._update_event_breakdown(data)

        # Kart görünümlerini güncelle
        for card in self.macro_scroll_frame.winfo_children():
            if isinstance(card, ctk.CTkFrame):
                # İlk child label'ın metnine bak
                children = card.winfo_children()
                if children and isinstance(children[0], ctk.CTkLabel):
                    c_title = children[0].cget("text")
                    is_active = (c_title == macro_name)
                    card.configure(
                        fg_color="#21262d" if is_active else "#161b22",
                        border_width=2 if is_active else 1,
                        border_color=COLOR_ACCENT if is_active else "#30363d"
                    )

    def _update_event_breakdown(self, data: Dict[str, Any]):
        events = data.get("events", [])
        moves = sum(1 for e in events if e.get("type") == "move")
        clicks = sum(1 for e in events if e.get("type") == "click")
        scrolls = sum(1 for e in events if e.get("type") == "scroll")
        keys = sum(1 for e in events if e.get("type") == "key")

        text = (
            f"Makro Adı: {data.get('name')}\n"
            f"Oluşturulma: {data.get('created_at')}\n"
            f"Kayıt Çözünürlüğü: {data.get('screen_resolution', ['?'])[0]}x{data.get('screen_resolution', ['?'])[1]}\n"
            f"Toplam Süre: {data.get('total_duration')} saniye\n"
            f"────────────────────────────────────────────────────────────\n"
            f"OLAY DAĞILIMI:\n"
            f"  • Fare Hareketleri : {moves} adet\n"
            f"  • Tıklama İşlemleri : {clicks} adet\n"
            f"  • Tekerlek Kaydırma: {scrolls} adet\n"
            f"  • Klavye Tuş Vuruşu: {keys} adet\n"
            f"────────────────────────────────────────────────────────────\n"
            f"İLK 5 ADIM ÖNİZLEMESİ:\n"
        )
        for idx, ev in enumerate(events[:5]):
            text += f"  [{idx+1}] {ev.get('type').upper():<6} -> delay: {ev.get('delay', 0.0):.3f}s | detay: {ev}\n"

        if len(events) > 5:
            text += f"  ... ve {len(events) - 5} ek adım daha.\n"

        self.summary_box.configure(state="normal")
        self.summary_box.delete("1.0", "end")
        self.summary_box.insert("1.0", text)
        self.summary_box.configure(state="disabled")

    # --- MAKRO DÜZENLEME & SİLME ---

    def _prompt_rename_macro(self):
        if not self.selected_macro_name:
            return

        dialog = ctk.CTkInputDialog(
            text="Yeni makro adını girin:",
            title="Makroyu Yeniden Adlandır"
        )
        new_name = dialog.get_input()

        if new_name and new_name.strip() and new_name != self.selected_macro_name:
            success = self.storage.rename_macro(self.selected_macro_name, new_name.strip())
            if success:
                self.selected_macro_name = new_name.strip()
                self.refresh_macro_list()
                ToastNotification.show("Yeniden Adlandırıldı", f"Makro: {new_name.strip()}", toast_type="success", parent=self)
            else:
                messagebox.showerror("Hata", "Makro yeniden adlandırılamadı. Aynı isimde dosya olabilir.")

    def _confirm_delete_macro(self):
        if not self.selected_macro_name:
            return

        confirm = messagebox.askyesno(
            "Makroyu Sil",
            f"'{self.selected_macro_name}' isimli makroyu silmek istediğinize emin misiniz?",
            parent=self
        )
        if confirm:
            self.storage.delete_macro(self.selected_macro_name)
            self.selected_macro_name = None
            self.refresh_macro_list()
            ToastNotification.show("Makro Silindi", "Dosya başarıyla kaldırıldı.", toast_type="danger", parent=self)

    # --- TETİKLEYİCİLER (F1, F2, F10, F11) ---

    def trigger_record_start(self):
        """F1 ile veya butonla tetiklenir."""
        if self.current_app_state != "idle":
            return

        # Toast bildirimi göster
        ToastNotification.show(
            title="Kayıt Başladı",
            message="Fare ekran ortasına taşındı. (F2 ile Durdur)",
            toast_type="success",
            parent=self
        )

        started = self.recorder.start()
        if started:
            self.after(0, lambda: self._update_state_ui("recording"))

    def trigger_record_stop(self):
        """F2 ile veya butonla tetiklenir."""
        if self.current_app_state != "recording":
            return

        macro_data = self.recorder.stop()

        ToastNotification.show(
            title="Kayıt Durduruldu",
            message="Makro başarıyla kaydedildi.",
            toast_type="danger",
            parent=self
        )

        if macro_data:
            # Otomatik isimle kaydet
            name = self.storage.generate_default_name()
            macro_data["name"] = name
            saved_name = self.storage.save_macro(macro_data)

            # UI güncellemesi
            def _ui_update():
                self._update_state_ui("idle")
                self.selected_macro_name = saved_name
                self.refresh_macro_list()

            self.after(0, _ui_update)
        else:
            self.after(0, lambda: self._update_state_ui("idle"))

    def trigger_play_start(self):
        """F10 ile veya butonla tetiklenir."""
        if self.current_app_state != "idle":
            return

        if not self.selected_macro_name or not self.selected_macro_data:
            ToastNotification.show("Uyarı", "Lütfen önce oynatılacak bir makro seçin!", toast_type="info", parent=self)
            return

        # Hız ve Tekrar ayarlarını oku
        speed_str = self.seg_speed.get().replace("x", "")
        try:
            speed = float(speed_str)
        except ValueError:
            speed = 1.0

        repeat_str = self.entry_repeat.get().strip()
        try:
            repeat = int(repeat_str)
        except ValueError:
            repeat = 1

        ToastNotification.show(
            title="Oynatma Başladı",
            message=f"{self.selected_macro_name} ({speed}x Hız). Acil Durdur: F11",
            toast_type="info",
            parent=self
        )

        started = self.player.play(
            macro_data=self.selected_macro_data,
            speed=speed,
            repeat_count=repeat
        )

        if started:
            self.after(0, lambda: self._update_state_ui("playing"))

    def trigger_play_stop(self):
        """F11 Acil Durdurma ile tetiklenir."""
        if self.current_app_state != "playing":
            return

        self.player.stop()

        ToastNotification.show(
            title="Oynatma Durduruldu",
            message="Acil durdurma (F11) tetiklendi.",
            toast_type="danger",
            parent=self
        )

        self.after(0, lambda: self._update_state_ui("idle"))

    # --- DURUM VE DÖNGÜ GERİ ÇAĞIRIMLARI (CALLBACKS) ---

    def _update_state_ui(self, new_state: str):
        self.current_app_state = new_state

        if new_state == "recording":
            self.status_badge.configure(text="● KAYIT YAPILIYOR (F2 ile Durdur)", text_color="#f85149", fg_color="#3e1315")
            self.btn_record_start.configure(state="disabled")
            self.btn_record_stop.configure(state="normal")
            self.btn_play_start.configure(state="disabled")
            self.btn_play_stop.configure(state="disabled")
            self.btn_rename.configure(state="disabled")
            self.btn_delete.configure(state="disabled")

        elif new_state == "playing":
            self.status_badge.configure(text="▶ OYNATILIYOR (F11 Acil Durdur)", text_color="#58a6ff", fg_color="#102542")
            self.btn_record_start.configure(state="disabled")
            self.btn_record_stop.configure(state="disabled")
            self.btn_play_start.configure(state="disabled")
            self.btn_play_stop.configure(state="normal")
            self.btn_rename.configure(state="disabled")
            self.btn_delete.configure(state="disabled")

        else:  # idle
            self.status_badge.configure(text="● SİSTEM HAZIR", text_color=COLOR_SUCCESS, fg_color="#1f2937")
            self.btn_record_start.configure(state="normal")
            self.btn_record_stop.configure(state="disabled")
            self.btn_play_start.configure(state="normal" if self.selected_macro_data else "disabled")
            self.btn_play_stop.configure(state="disabled")
            self.btn_rename.configure(state="normal" if self.selected_macro_data else "disabled")
            self.btn_delete.configure(state="normal" if self.selected_macro_data else "disabled")

    def _on_recorder_status_change(self, status: str):
        self.after(0, lambda: self._update_state_ui(status))

    def _on_event_recorded(self, count: int):
        if count % 20 == 0:
            self.after(0, lambda: self.status_badge.configure(text=f"● KAYIT YAPILIYOR ({count} adım)"))

    def _on_player_status_change(self, status: str):
        self.after(0, lambda: self._update_state_ui(status))

    def _on_player_progress(self, current_iter: int, total_iter: int, step: int):
        rep_text = f"Döngü: {current_iter}" + (f"/{total_iter}" if total_iter > 0 else " (Süresiz)")
        self.after(0, lambda: self.status_badge.configure(text=f"▶ OYNATILIYOR | {rep_text} | Adım: {step}"))

    def _on_close(self):
        """Uygulama kapatılırken dinleyicileri ve oynatıcıyı temizler."""
        try:
            if self.hotkey_listener:
                self.hotkey_listener.stop()
            if self.player.is_playing:
                self.player.stop()
            if self.recorder.is_recording:
                self.recorder.stop()
        except Exception:
            pass
        self.destroy()
