import subprocess
import sys
import os


def install_requirements():
    print("Checking and installing required packages (Pillow, PyInstaller)...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pillow", "pyinstaller"])


def build_executable():
    install_requirements()
    print("\nBuilding standalone Lagviora_Academy_LMS.exe ...")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name", "Lagviora_Academy_LMS",
        "--hidden-import", "PIL",
        "--hidden-import", "sqlite3",
        "main.py"
    ]
    subprocess.check_call(cmd)

    print("\n" + "=" * 55)
    print("BUILD COMPLETE!")
    print(f"Executable ready at: {os.path.abspath('dist/Lagviora_Academy_LMS.exe')}")
    print("Aap 'dist' folder ke andar ki .exe file kisi ko bhi de sakte hain.")
    print("=" * 55)


if __name__ == "__main__":
    build_executable()