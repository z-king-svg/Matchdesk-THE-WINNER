import os
import sys
from pathlib import Path


APP_NAME = "MatchDesk Studio"
APP_VERSION = "4.2.0"
APP_ID = f"esports.matchdesk.studio.{APP_VERSION}"

if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def get_app_storage_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home() / ".config"
    target = base / "MatchDeskStudio"
    target.mkdir(parents=True, exist_ok=True)
    return target


def get_script_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    try:
        return Path(__file__).resolve().parent
    except Exception:
        return Path.cwd()


# -----------------------------------------------------------------------------
# CYBERSPORT.KING Design Palette
# -----------------------------------------------------------------------------
MIN_TEAMS, MAX_TEAMS = 2, 64

BG = "#0B0C10"              # Глубокий обсидиановый фон окна
BG2 = "#0F1117"             # Фон холста турнирной сетки
PANEL = "#13161F"           # Панели и сайдбар
PANEL_ALT = "#181C26"       # Внутренние контейнеры и карточки
CARD = "#1C212E"            # Карточки и поля ввода
CARD_ALT = "#141822"        # Второстепенные строки и плашки
SURFACE = "#0D0F15"         # Утопленные поверхности (списки, логи)
BORDER = "#252B3A"          # Основные контурные линии
BORDER_SOFT = "#1A1F2B"     # Разделители
TEXT = "#F3F5F9"            # Основной белый текст
MUTED = "#788194"           # Служебные подписи
ACCENT = "#FF462D"          # Фирменный ярко-оранжевый акцент CYBERSPORT
ACCENT_HOVER = "#E03620"    # Активное состояние оранжевого
ACCENT_2 = "#FF6B4A"        # Дополнительный оранжевый свет
ORANGE_TINT = "#2B1714"     # Фон выбранных карточек формата
CYAN = "#38BDF8"            # Индикаторы и маркеры
GREEN = "#10B981"           # Победы и статус готовности
GOLD = "#F59E0B"            # Чемпионское золото
RED = "#EF4444"             # Ошибки
LINE = "#323847"            # Ортогональные коннекторы сетки

MODES = {
    "Single Elimination": "single",
    "Double Elimination": "double",
    "Round Robin": "round_robin",
}

PRESETS = {
    "CS2 Major (16)": [
        "Natus Vincere", "FaZe Clan", "Team Vitality", "G2 Esports",
        "Team Spirit", "MOUZ", "Virtus.pro", "Cloud9",
        "Heroic", "Eternal Fire", "Complexity", "FURIA Esports",
        "The MongolZ", "Imperial Esports", "paiN Gaming", "ECSTATIC"
    ],
    "Valorant Masters (8)": [
        "Sentinels", "Paper Rex", "Fnatic", "Gen.G Esports",
        "Team Heretics", "Leviatán", "EDward Gaming", "DRX"
    ],
    "FGC Local (8)": [
        "Striker", "Vortex", "Shadow", "Phoenix",
        "Titan", "Ghost", "Blaze", "Echo"
    ]
}

PINK = "#F472B6"
