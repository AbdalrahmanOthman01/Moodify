"""
Build Script for Moodify AI Standalone Executable (.exe).
Bundles PyTorch model, Flask templates, static assets, database models, and OpenCV
into a single, zero-dependency MoodifyAI.exe desktop application.
"""
import os
import sys
import subprocess
import shutil

def build():
    print("==========================================================")
    print("MOODIFY AI — STANDALONE EXE BUILDER")
    print("==========================================================")

    # Clean old build/dist directories
    for folder in ["build", "dist"]:
        if os.path.exists(folder):
            print(f"Cleaning old '{folder}' directory...")
            shutil.rmtree(folder, ignore_errors=True)

    # Construct PyInstaller Command
    sep = ";" if sys.platform == "win32" else ":"
    
    # 1. Build Standalone Directory Application (Fast, instant boot)
    cmd_dir = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onedir",
        "--noconsole",
        "--name=MoodifyAI",
        "--clean",
        f"--add-data=templates{sep}templates",
        f"--add-data=static{sep}static",
        f"--add-data=models{sep}models",
        f"--add-data=.env{sep}.",
        "--copy-metadata=numpy",
        "--copy-metadata=torch",
        "--copy-metadata=requests",
        "--exclude-module=pandas",
        "--exclude-module=matplotlib",
        "--exclude-module=IPython",
        "--exclude-module=scipy",
        "--exclude-module=tkinter",
        "--exclude-module=pytest",
        "--exclude-module=notebook",
        "--exclude-module=tensorflow",
        "--exclude-module=tensorboard",
        "--exclude-module=statsmodels",
        "--exclude-module=spacy",
        "--exclude-module=datasets",
        "--exclude-module=plotly",
        "--exclude-module=skimage",
        "--exclude-module=sklearn",
        "--exclude-module=gevent",
        "--exclude-module=nltk",
        "--exclude-module=transformers",
        "--exclude-module=pyspark",
        "--exclude-module=mlflow",
        "--exclude-module=pyarrow",
        "--hidden-import=sqlalchemy.sql.default_comparator",
        "--collect-all=cv2",
        "--collect-all=spotipy",
        "desktop_app.py"
    ]

    print("Building standalone application executable...")
    result = subprocess.run(cmd_dir)

    if result.returncode == 0:
        exe_path = os.path.abspath(os.path.join("dist", "MoodifyAI", "MoodifyAI.exe"))
        print("==========================================================")
        print("SUCCESS! Standalone application executable created successfully:")
        print(f"Location: {exe_path}")
        print("==========================================================")
    else:
        print("PyInstaller build failed with exit code:", result.returncode)

if __name__ == "__main__":
    build()
