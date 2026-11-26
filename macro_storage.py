"""
Makro Depolama Yöneticisi
JSON formatında makroların kaydedilmesi, yüklenmesi, listelenmesi,
yeniden adlandırılması ve silinmesi işlemlerini yönetir.
"""
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from config import MACROS_DIR

class MacroStorage:
    def __init__(self, storage_dir: Optional[Path] = None):
        self.storage_dir = storage_dir or MACROS_DIR
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _sanitize_filename(self, name: str) -> str:
        """Dosya adı için geçersiz karakterleri temizler."""
        clean = re.sub(r'[\\/*?:"<>|]', "", name).strip()
        return clean or "Makro_Adsiz"

    def generate_default_name(self) -> str:
        """Geçici benzersiz makro adı üretir (Örn: Makro_2026-11-26_13-25)."""
        now = datetime.now()
        base_name = f"Makro_{now.strftime('%Y-%m-%d_%H-%M-%S')}"
        return base_name

    def get_macro_path(self, name: str) -> Path:
        """Makro adına karşılık gelen dosya yolunu döner."""
        clean_name = self._sanitize_filename(name)
        if not clean_name.lower().endswith(".json"):
            clean_name += ".json"
        return self.storage_dir / clean_name

    def save_macro(self, macro_data: Dict[str, Any]) -> str:
        """
        Makro verisini JSON olarak kaydeder.
        Kaydedilen makronun adını döner.
        """
        name = macro_data.get("name") or self.generate_default_name()
        file_path = self.get_macro_path(name)

        # Eğer aynı isimde dosya varsa sonuna numara ekle
        counter = 1
        stem = file_path.stem
        while file_path.exists():
            file_path = self.storage_dir / f"{stem}_{counter}.json"
            counter += 1

        final_name = file_path.stem
        macro_data["name"] = final_name
        if "created_at" not in macro_data:
            macro_data["created_at"] = datetime.now().isoformat()

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(macro_data, f, ensure_ascii=False, indent=2)

        return final_name

    def load_macro(self, name: str) -> Optional[Dict[str, Any]]:
        """İsmi verilen makroyu JSON dosyasından okur."""
        file_path = self.get_macro_path(name)
        if not file_path.exists():
            return None

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["name"] = file_path.stem
            return data
        except Exception as e:
            print(f"Makro yükleme hatası ({file_path}): {e}")
            return None

    def list_macros(self) -> List[Dict[str, Any]]:
        """
        Kayıtlı tüm makroların özet bilgilerini listeler.
        Tarihe göre en yeniden eskiye doğru sıralanır.
        """
        macros = []
        for file in self.storage_dir.glob("*.json"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                macros.append({
                    "name": file.stem,
                    "file_path": str(file),
                    "created_at": data.get("created_at", ""),
                    "total_duration": data.get("total_duration", 0.0),
                    "event_count": data.get("event_count", len(data.get("events", []))),
                    "screen_resolution": data.get("screen_resolution", [0, 0]),
                })
            except Exception as e:
                print(f"Hatalı makro dosyası ({file.name}): {e}")

        # created_at veya dosya düzenlenme tarihine göre sırala
        macros.sort(key=lambda m: m.get("created_at") or "", reverse=True)
        return macros

    def rename_macro(self, old_name: str, new_name: str) -> bool:
        """Makro dosyasını ve içerisindeki ismi günceller."""
        old_path = self.get_macro_path(old_name)
        new_clean = self._sanitize_filename(new_name)
        new_path = self.storage_dir / f"{new_clean}.json"

        if not old_path.exists():
            return False
        if new_path.exists() and old_path != new_path:
            return False

        try:
            with open(old_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["name"] = new_clean
            with open(new_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            if old_path != new_path:
                old_path.unlink()
            return True
        except Exception as e:
            print(f"Yeniden adlandırma hatası: {e}")
            return False

    def delete_macro(self, name: str) -> bool:
        """Makro dosyasını siler."""
        path = self.get_macro_path(name)
        if path.exists():
            try:
                path.unlink()
                return True
            except Exception as e:
                print(f"Makro silme hatası: {e}")
                return False
        return False
