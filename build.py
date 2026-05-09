import os
import shutil
import PyInstaller.__main__

def build():
    print("🚀 Starting PyInstaller build for MegaLive Console...")
    
    # 1. PyInstaller 프로그램으로 빌드 실행
    PyInstaller.__main__.run([
        'main.py',
        '--noconfirm',
        '--onefile',
        '--windowed',
        '--add-data=backend/templates;backend/templates',
        '--collect-all=uvicorn',
        '--collect-all=fastapi',
        '--name=MegaLiveConsole'
    ])
    
    # 2. 빌드 완료 후 mediamtx 폴더를 dist 내부로 자동 복사
    print("\n📦 Copying MediaMTX directory to the 'dist' folder...")
    
    source_mtx = 'mediamtx'
    dist_dir = 'dist'
    target_mtx = os.path.join(dist_dir, 'mediamtx')
    
    if os.path.exists(source_mtx):
        # 이미 존재하면 삭제 후 다시 복사
        if os.path.exists(target_mtx):
            print(f"Cleaning up old {target_mtx} directory...")
            shutil.rmtree(target_mtx)
            
        shutil.copytree(source_mtx, target_mtx)
        print(f"✅ Successfully copied '{source_mtx}' to '{target_mtx}'")
    else:
        print(f"⚠️ Warning: '{source_mtx}' directory not found in the root project folder.")
        print("Please make sure you downloaded MediaMTX and placed it in the 'mediamtx' folder.")

    print("\n🎉 Build Process Complete!")
    print(f"👉 Your ready-to-use standalone application is located at: {os.path.abspath(dist_dir)}")

if __name__ == "__main__":
    build()
