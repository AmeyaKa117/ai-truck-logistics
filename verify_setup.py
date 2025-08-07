"""
SAVE THIS AS: U:\Ricardo Project\verify_setup.py
Run this to check if everything is properly set up
"""

import os
import sys
from pathlib import Path

def check_setup():
    print("=" * 60)
    print("  TRUCK DAMAGE DETECTION - SETUP VERIFICATION")
    print("=" * 60)
    print()
    
    issues = []
    warnings = []
    
    # Define paths
    project_dir = Path(r"U:\Ricardo Project")
    backend_dir = project_dir / "Backend"
    frontend_dir = project_dir / "frontend"
    
    print("📁 Checking Directory Structure...")
    print("-" * 40)
    
    # Check Backend
    backend_files = {
        "app.py": backend_dir / "app.py",
        "requirements.txt": backend_dir / "requirements.txt",
        "models/detection.py": backend_dir / "models" / "detection.py",
        "models/comparison.py": backend_dir / "models" / "comparison.py",
        "models/plate_reader.py": backend_dir / "models" / "plate_reader.py",
        "venv": backend_dir / "venv"
    }
    
    for name, path in backend_files.items():
        if path.exists():
            print(f"✅ Backend: {name}")
        else:
            print(f"❌ Backend: {name} NOT FOUND")
            issues.append(f"Missing: {path}")
    
    # Check Frontend
    print()
    frontend_items = {
        "folder": frontend_dir,
        "package.json": frontend_dir / "package.json",
        "node_modules": frontend_dir / "node_modules",
        "src/App.js": frontend_dir / "src" / "App.js",
        "src/App.css": frontend_dir / "src" / "App.css"
    }
    
    for name, path in frontend_items.items():
        if path.exists():
            print(f"✅ Frontend: {name}")
            
            # Check if App.js has been modified
            if name == "src/App.js":
                with open(path, 'r') as f:
                    content = f.read()
                    if "Learn React" in content:
                        warnings.append("App.js still has default React content - needs to be replaced!")
        else:
            print(f"❌ Frontend: {name} NOT FOUND")
            if name != "node_modules":  # node_modules can be installed
                issues.append(f"Missing: {path}")
    
    # Check test images
    print()
    test_dir = project_dir / "test_images"
    if test_dir.exists():
        print(f"✅ Test images folder exists")
        if (test_dir / "truck_clean.jpg").exists():
            print(f"✅ Test images created")
        else:
            warnings.append("Test images folder exists but no images - run create_test_images.py")
    else:
        warnings.append("No test_images folder - run create_test_images.py")
    
    # Check runner files
    print()
    runner_files = {
        "run_mvp.py": project_dir / "run_mvp.py",
        "START_MVP.bat": project_dir / "START_MVP.bat",
        "SETUP_AND_RUN.bat": project_dir / "SETUP_AND_RUN.bat"
    }
    
    for name, path in runner_files.items():
        if path.exists():
            print(f"✅ Runner: {name}")
        else:
            print(f"⚠️ Runner: {name} not found (optional)")
    
    # Summary
    print()
    print("=" * 60)
    print("  VERIFICATION RESULTS")
    print("=" * 60)
    
    if issues:
        print("\n❌ CRITICAL ISSUES FOUND:")
        for issue in issues:
            print(f"   - {issue}")
        print("\n   These must be fixed before running!")
    
    if warnings:
        print("\n⚠️ WARNINGS:")
        for warning in warnings:
            print(f"   - {warning}")
    
    if not issues:
        print("\n✅ ALL CRITICAL COMPONENTS ARE IN PLACE!")
        print("\n🚀 Ready to run! Use one of these methods:")
        print("   1. Double-click SETUP_AND_RUN.bat")
        print("   2. Run: python run_mvp.py")
        print("   3. Double-click START_MVP.bat")
        
        if warnings:
            print("\n   But check the warnings above for best results.")
    else:
        print("\n❌ Fix the issues above, then run this verification again.")
    
    print()
    return len(issues) == 0

if __name__ == "__main__":
    success = check_setup()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)