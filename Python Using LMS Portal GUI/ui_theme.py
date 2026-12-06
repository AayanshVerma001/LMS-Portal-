import shutil
import os
from datetime import datetime

THEME = {
    "primary": "#4CAF50",
    "primary_dark": "#1b5e20",
    "secondary": "#2c3e50",
    "accent": "#0d47a1",
    "bg_light": "#f4f7f6",
    "card_bg": "#ffffff",
    "danger": "#c62828",
    "font_family": "Segoe UI"
}


def backup_lms_database(db_path="lagviora_lms.db"):
    if not os.path.exists(db_path):
        return None
    os.makedirs("backups", exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join("backups", f"lagviora_lms_backup_{stamp}.db")
    shutil.copy2(db_path, dest)
    return dest