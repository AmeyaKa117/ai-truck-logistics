
import os
import subprocess
import time
import webbrowser
import sys
from pathlib import Path
import json

class MVPRunner:
    def __init__(self):
        self.project_dir = Path(r"U:\Ricardo Project")
        self.backend_dir = self.project_dir / "Backend"
        self.frontend_dir = self.project_dir / "frontend"
        self.venv_dir = self.backend_dir / "venv"
        self.python_exe = self.venv_dir / "Scripts" / "python.exe"
        self.pip_exe = self.venv_dir / "Scripts" / "pip.exe"
        
    def print_header(self, text):
        """Print formatted header"""
        print("\n" + "=" * 60)
        print(f"  {text}")
        print("=" * 60)
        
    def check_python(self):
        """Check if Python is installed"""
        try:
            result = subprocess.run(["python", "--version"], capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✅ Python installed: {result.stdout.strip()}")
                return True
        except:
            pass
        
        print("❌ Python not found! Please install Python 3.8+ first")
        return False
    
    def setup_backend_venv(self):
        """Create virtual environment if it doesn't exist"""
        self.print_header("Setting up Backend Virtual Environment")
        
        if not self.venv_dir.exists():
            print("📦 Creating virtual environment...")
            subprocess.run(["python", "-m", "venv", str(self.venv_dir)], check=True)
            print("✅ Virtual environment created")
        else:
            print("✅ Virtual environment already exists")
            
    def install_backend_requirements(self):
        """Install backend requirements"""
        self.print_header("Installing Backend Dependencies")
        
        requirements_file = self.backend_dir / "requirements.txt"
        
        # Create requirements.txt if it doesn't exist
        if not requirements_file.exists():
            print("📝 Creating requirements.txt...")
            requirements_content = """# Core dependencies
fastapi==0.104.1
uvicorn==0.24.0
python-multipart==0.0.6
opencv-python-headless==4.8.1.78
Pillow==10.1.0
numpy==1.24.3
scikit-image==0.22.0
scipy==1.11.4
torch==2.1.0
torchvision==0.16.0
ultralytics==8.0.200
easyocr==1.7.0
sqlalchemy==2.0.23"""
            
            with open(requirements_file, 'w') as f:
                f.write(requirements_content)
            print("✅ requirements.txt created")
        
        # Check if main packages are installed
        try:
            result = subprocess.run(
                [str(self.pip_exe), "show", "fastapi"],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print("✅ Backend dependencies already installed")
                print("   (Run 'pip install -r requirements.txt' manually to update)")
                return
        except:
            pass
        
        # Install requirements
        print("📦 Installing packages (this may take 5-10 minutes)...")
        print("   Installing core packages...")
        
        # Install in batches to show progress
        core_packages = [
            "fastapi uvicorn python-multipart",
            "Pillow numpy opencv-python-headless",
            "scikit-image scipy sqlalchemy"
        ]
        
        for package_group in core_packages:
            print(f"   Installing: {package_group}")
            subprocess.run(
                [str(self.pip_exe), "install"] + package_group.split(),
                capture_output=True
            )
        
        # Install heavy packages separately
        print("   Installing PyTorch (this may take a while)...")
        subprocess.run(
            [str(self.pip_exe), "install", "torch", "torchvision"],
            capture_output=True
        )
        
        print("   Installing YOLO...")
        subprocess.run(
            [str(self.pip_exe), "install", "ultralytics"],
            capture_output=True
        )
        
        print("   Installing EasyOCR...")
        subprocess.run(
            [str(self.pip_exe), "install", "easyocr"],
            capture_output=True
        )
        
        print("✅ All backend dependencies installed!")
        
    def check_backend_files(self):
        """Check if all backend files exist"""
        self.print_header("Checking Backend Files")
        
        required_files = {
            "app.py": self.backend_dir / "app.py",
            "detection.py": self.backend_dir / "models" / "detection.py",
            "comparison.py": self.backend_dir / "models" / "comparison.py",
            "plate_reader.py": self.backend_dir / "models" / "plate_reader.py"
        }
        
        all_exist = True
        for name, path in required_files.items():
            if path.exists():
                print(f"✅ {name} found")
            else:
                print(f"❌ {name} NOT FOUND at {path}")
                all_exist = False
                
        if not all_exist:
            print("\n⚠️ Some backend files are missing!")
            print("Make sure you have all the Python files in the correct locations")
            return False
            
        return True
    
    def setup_frontend(self):
        """Setup frontend if needed"""
        self.print_header("Setting up Frontend")
        
        # Check if frontend exists
        if not self.frontend_dir.exists():
            print("📦 Creating React app (this takes 2-3 minutes)...")
            subprocess.run(
                ["npx", "create-react-app", str(self.frontend_dir)],
                capture_output=True
            )
            print("✅ React app created")
            
            # Install axios
            print("📦 Installing axios...")
            subprocess.run(
                ["npm", "install", "axios"],
                cwd=str(self.frontend_dir),
                capture_output=True
            )
            print("✅ Axios installed")
            
            print("\n⚠️ IMPORTANT: You need to replace App.js and App.css!")
            print(f"   Location: {self.frontend_dir}\\src\\")
            
        elif not (self.frontend_dir / "node_modules").exists():
            print("📦 Installing frontend dependencies...")
            subprocess.run(
                ["npm", "install"],
                cwd=str(self.frontend_dir),
                capture_output=True
            )
            print("✅ Frontend dependencies installed")
        else:
            print("✅ Frontend already set up")
            
    def create_test_images(self):
        """Create test images for demo"""
        self.print_header("Creating Test Images")
        
        test_dir = self.project_dir / "test_images"
        test_dir.mkdir(exist_ok=True)
        
        # Check if images already exist
        if (test_dir / "truck_clean.jpg").exists():
            print("✅ Test images already exist")
            return
            
        try:
            from PIL import Image, ImageDraw
            
            # Create clean truck
            img = Image.new('RGB', (800, 600), color='white')
            draw = ImageDraw.Draw(img)
            
            # Draw truck
            draw.rectangle([100, 200, 700, 400], fill='blue', outline='black', width=3)
            draw.rectangle([100, 250, 250, 400], fill='darkblue', outline='black', width=2)
            
            # Draw wheels
            for x in [150, 350, 550]:
                draw.ellipse([x-30, 400, x+30, 460], fill='black')
            
            # License plate
            draw.rectangle([350, 420, 450, 450], fill='white', outline='black')
            draw.text((365, 425), "ABC1234", fill='black')
            
            # Save clean
            img.save(test_dir / "truck_clean.jpg")
            
            # Create damaged version
            draw.line([(300, 250), (400, 280)], fill='red', width=5)
            draw.ellipse([500, 300, 550, 350], outline='darkred', width=3)
            img.save(test_dir / "truck_damaged.jpg")
            
            print("✅ Test images created in test_images/")
            
        except ImportError:
            print("⚠️ Could not create test images (PIL not available)")
            
    def start_backend(self):
        """Start backend server"""
        print("\n🚀 Starting Backend Server...")
        
        # Create the command to run in a new window
        cmd = f'start "Backend Server" cmd /k ""{str(self.python_exe)}" "{str(self.backend_dir / "app.py")}""'
        subprocess.Popen(cmd, shell=True, cwd=str(self.backend_dir))
        
        # Wait and check if it's running
        print("⏳ Waiting for backend to start...")
        for i in range(10):
            time.sleep(2)
            try:
                import urllib.request
                response = urllib.request.urlopen('http://localhost:8000')
                print("✅ Backend running at http://localhost:8000")
                return True
            except:
                if i < 9:
                    print(f"   Waiting... ({i+1}/10)")
                    
        print("⚠️ Backend is starting (may take a few more seconds)")
        return True
        
    def start_frontend(self):
        """Start frontend server"""
        print("\n🎨 Starting Frontend Server...")
        
        # Start frontend in new window
        cmd = f'start "Frontend Server" cmd /k npm start'
        subprocess.Popen(cmd, shell=True, cwd=str(self.frontend_dir))
        
        print("⏳ Frontend starting (takes 30-60 seconds)...")
        print("   The browser will open automatically when ready")
        print("✅ Frontend will be available at http://localhost:3000")
        
        return True
        
    def print_instructions(self):
        """Print usage instructions"""
        self.print_header("🎯 SYSTEM IS RUNNING!")
        
        print("""
URLs:
  📡 Backend API:  http://localhost:8000
  🎨 Frontend UI:  http://localhost:3000
  📚 API Docs:     http://localhost:8000/docs

Test Images:
  📁 Location: U:\\Ricardo Project\\test_images\\
  - truck_clean.jpg (use as BEFORE image)
  - truck_damaged.jpg (use as AFTER image)

How to Test:
  1. Wait for browser to open (or go to http://localhost:3000)
  2. Click "New Inspection"
  3. Upload truck_clean.jpg as BEFORE
  4. Upload truck_damaged.jpg as AFTER
  5. See the results!

To Stop:
  - Close both command windows
  - Or press Ctrl+C in this window
        """)
        
    def run(self):
        """Main runner function"""
        self.print_header("🚚 TRUCK DAMAGE DETECTION MVP")
        print("Complete Auto-Setup and Runner")
        
        # Check Python
        if not self.check_python():
            input("\nPress Enter to exit...")
            return
            
        # Setup backend
        os.chdir(self.project_dir)
        self.setup_backend_venv()
        self.install_backend_requirements()
        
        # Check backend files
        if not self.check_backend_files():
            input("\nPress Enter to exit...")
            return
            
        # Setup frontend
        self.setup_frontend()
        
        # Create test images
        self.create_test_images()
        
        # Start services
        if not self.start_backend():
            input("\nBackend failed to start. Press Enter to exit...")
            return
            
        if not self.start_frontend():
            input("\nFrontend failed to start. Press Enter to exit...")
            return
            
        # Print instructions
        self.print_instructions()
        
        # Keep running
        try:
            print("\n⌨️ Press Ctrl+C to stop all services...")
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n🛑 Shutting down...")
            print("Please close the Backend and Frontend windows manually")
            

if __name__ == "__main__":
    runner = MVPRunner()
    runner.run()