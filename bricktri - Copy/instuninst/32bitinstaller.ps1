# ===================================================================
# PowerShell Setup Script (32-bit)
# Installs Chocolatey, 32-bit Python 3.12, 32-bit Tesseract, and required Python packages
# ===================================================================

# 1. Allow scripts to run in this session
Set-ExecutionPolicy Bypass -Scope Process -Force

# 2. Ensure TLS 1.2 is enabled (needed for Chocolatey install)
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072

# 3. Install Chocolatey
Write-Host "Installing Chocolatey..."
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# 4. Install 32-bit Python 3.12
Write-Host "Installing Python 3.12 (32-bit)..."
choco install python --version=3.12.0 --forcex86 -y

# 5. Install 32-bit Tesseract using official installer
Write-Host "Installing Tesseract OCR (32-bit)..."
$TesseractInstaller = "$env:TEMP\tesseract-ocr-w32.exe"
Invoke-WebRequest "https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w32-setup-v5.3.0.20221214.exe" -OutFile $TesseractInstaller
Start-Process -FilePath $TesseractInstaller -ArgumentList "/S" -Wait
Remove-Item $TesseractInstaller

# 6. Upgrade pip to the latest version
Write-Host "Upgrading pip..."
python -m pip install --upgrade pip

# 7. Install Python packages individually
Write-Host "Installing Python packages..."
python -m pip install mss
python -m pip install pytesseract
python -m pip install pyperclip
python -m pip install pynput
python -m pip install pillow
python -m pip install pygame

# 8. Install bulk packages (redundancy)
pip install numpy opencv-python pillow pytesseract pyperclip pynput mss

# 9. Show versions to confirm everything installed correctly
Write-Host "Checking Python version..."
python --version

Write-Host "Checking Tesseract version..."
tesseract --version

Write-Host "✅ 32-bit Setup completed successfully!"
Write-Host "⚠️ If any command wasn't found, please restart PowerShell as Administrator."
