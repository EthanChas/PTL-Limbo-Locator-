# ===================================================================
# PowerShell Setup Script
# Installs Chocolatey, Python 3.12, Tesseract, and required Python packages
# ===================================================================

# 1. Allow scripts to run in this session
Set-ExecutionPolicy Bypass -Scope Process -Force

# 2. Ensure TLS 1.2 is enabled (needed for Chocolatey install)
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072

# 3. Install Chocolatey
Write-Host "Installing Chocolatey..."
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# 4. Install Python 3.12
Write-Host "Installing Python 3.12..."
choco install python --version=3.12 -y

# 5. Install Tesseract OCR
Write-Host "Installing Tesseract OCR..."
choco install tesseract -y

# 6. Wait a few seconds to let installs finish properly
Start-Sleep -Seconds 5

# 7. Upgrade pip to the latest version
Write-Host "Upgrading pip..."
python -m pip install --upgrade pip

# 8. Install Python packages individually
Write-Host "Installing Python packages..."
python -m pip install mss
python -m pip install pytesseract
python -m pip install pyperclip
python -m pip install pynput
python -m pip install pillow
python -m pip install pygame

# 9. Install bulk packages in one go (for redundancy)
pip install numpy opencv-python pillow pytesseract pyperclip pynput mss

# 10. Show versions to confirm everything installed correctly
Write-Host "Checking Python version..."
python --version

Write-Host "Checking Tesseract version..."
tesseract --version

Write-Host "✅ Setup completed successfully!"
Write-Host "⚠️ If any command wasn't found, please restart PowerShell as Administrator."
