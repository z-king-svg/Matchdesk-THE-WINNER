"""Сборка Windows-версии MatchDesk в новый каталог AppData."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def build_exe(log=print):
    if sys.platform != "win32" or getattr(sys, "frozen", False):
        raise RuntimeError("Запустите сборку из исходного проекта на Windows.")
    try:
        import PyInstaller
    except ImportError as exc:
        raise RuntimeError("Установите сборщик: py -3.12 -m pip install pyinstaller") from exc
    source = Path(__file__).resolve().parent
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "MatchDeskBuild"
    base.mkdir(parents=True, exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix="build-", dir=base))
    cmd = [sys.executable, "-m", "PyInstaller", "--onedir", "--windowed",
           "--name", "MatchDeskStudio", str(source / "matchdesk.py")]
    with subprocess.Popen(cmd, cwd=target, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, errors="replace") as proc:
        for line in proc.stdout:
            log(line.rstrip())
        if proc.wait():
            raise RuntimeError("Ошибка PyInstaller. Подробности выше.")
    folder = target / "dist" / "MatchDeskStudio"
    if (source / "players").is_dir():
        shutil.copytree(source / "players", folder / "players")
    return folder / "MatchDeskStudio.exe"


if __name__ == "__main__":
    print(build_exe())
