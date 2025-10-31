#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Map Position Tracker with Cubic Volume Detection + Multiplayer GPS + Authentication + Shared Markers
Improvements:
- Cubic volume-based map detection
- Multiple volumes per map with priority system
- Display coordinates separate from volume detection
- Smooth UI and fixed aspect ratio
- Player-to-player GPS with frequency system
- MAC address authentication system
- Shared marker/ping system for team coordination
Date: 2025-10-31
"""

import os
import re
import sys
import time
import threading
import traceback
import uuid
import hashlib
from datetime import datetime

from PIL import Image, ImageEnhance, ImageFilter, ImageDraw, ImageFont
import mss
import pytesseract
import pyperclip
from pynput import keyboard
import requests
import tkinter as tk
from tkinter import messagebox, simpledialog

try:
    import numpy as np
    import cv2
except ImportError as e:
    print("ERROR: Required library not installed")
    print(f"Missing: {e}")
    input("Press Enter to exit...")
    raise SystemExit(1)


# Get script directory for relative paths
try:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    SCRIPT_DIR = os.getcwd()

# Folder paths
AUDIO_DIR = os.path.join(SCRIPT_DIR, "audio")
MAPINFO_DIR = os.path.join(SCRIPT_DIR, "mapinfo")

# Authentication server URL
AUTH_SERVER_URL = "https://adminpanelwisp-production.up.railway.app"

# Multiplayer state
BASE_URL = "https://servercode13-production.up.railway.app"
multiplayer_enabled = False
player_username = None
player_frequency = None
other_players = {}
last_server_update = 0
SERVER_UPDATE_INTERVAL = 0.1

# Shared marker state
MARKER_TYPES = ["Voidling", "Butcher", "Blanky Tanky", "White Angel", "Scalpel", "Shiv", "Skewer", "Dissector", "Doomsday", "Junior Witness", "Witness", "Beserker", "Riot", "Camera Crawler", "Grammophone", "Strider", "Body snatcher/Bodybag", "Conduit", "Sentry", "Scorpion", "Monolith", "Psuedo-Apex", "Apex", "Engima", "Watchman", "Spider smiler", "Whistleblower", "Nomad", "Nomad Trader", "Nomad Warriors", "Conjoined", "Loot"]

marker_placement_mode = False
selected_marker_type = None
pending_marker_coords = None
shared_markers_data = {}
last_markers_fetch = 0
MARKERS_FETCH_INTERVAL = 2.0  # Fetch every 2 seconds

# Authentication state
authenticated_user = None
user_mac_address = None

# Audio system
AUDIO_AVAILABLE = False
AUDIO_METHOD = "none"

if os.name == 'nt':
    try:
        import winsound
        AUDIO_AVAILABLE = True
        AUDIO_METHOD = "winsound"
        print("[AUDIO] Using winsound for audio playback")
    except ImportError:
        print("[AUDIO] winsound not available - audio features disabled")
else:
    try:
        import subprocess
        result = subprocess.run(['which', 'aplay'], capture_output=True)
        if result.returncode == 0:
            AUDIO_AVAILABLE = True
            AUDIO_METHOD = "aplay"
            print("[AUDIO] Using aplay for audio playback")
    except:
        print("[AUDIO] aplay not available - audio features disabled")

# ============= CONFIGURATION =============
CAPTURE_REGION = {"top": 96, "left": 130, "width": 240, "height": 30}


HOTKEY = '<shift>+o'
HOTKEY_ALWAYS_ON_TOP = '<shift>+l'


PREPROCESSING = {
    "scale_factor": 3,
    "contrast": 2.0,
    "sharpness": 2.0,
    "threshold": True,
    "denoise": True,
    "color_filter": "green"
}
GREEN_HSV_RANGE = {"lower": (35, 100, 100), "upper": (85, 255, 255)}

MARKER_SETTINGS = {
    "dot_radius": 5,
    "crosshair_size": 10,
    "dot_outline_width": 2,
    "crosshair_width": 2,
    "text_size": 10,
    "show_coordinates": True,
    "show_coordinates_above_player": True
}

MARKERS_FILE_PATH = os.path.join(MAPINFO_DIR, "markers.txt")
MAP_CONFIG_FILE = os.path.join(MAPINFO_DIR, "map_config.txt")

UPDATE_INTERVAL = 0.02

UI_PANEL_WIDTH = 200
UI_PANEL_BG_COLOR = (40, 40, 40)
UI_BUTTON_HEIGHT = 30
UI_PADDING = 10

FIXED_MAP_DISPLAY_WIDTH = 800
FIXED_MAP_DISPLAY_HEIGHT = 600

# ============= STATE =============
current_position = None
map_images = {}
map_data = {}
current_map_key = None
previous_map_key = None
map_configs = []
map_display_window = None
clipboard_enabled = False
markers_data = []
enabled_groups = set()
hovered_marker = None
current_section = None
section_configs = {}
always_on_top = False

# VHS/Terminal UI State
update_blink_state = False
last_blink_toggle = 0
BLINK_INTERVAL = 0.3
scanline_offset = 0
SCANLINE_SPEED = 2

ui_needs_update = False
ui_update_lock = threading.Lock()
last_ui_update_time = 0
UI_UPDATE_THROTTLE = 0.16

last_no_section_state = False
no_section_start_time = None

# ============= AUTHENTICATION FUNCTIONS =============

def get_mac_address():
    try:
        mac = ':'.join(re.findall('..', '%012x' % uuid.getnode()))
        return mac
    except:
        return None

def authenticate_user():
    """Show login dialog and authenticate with server"""
    global authenticated_user, user_mac_address
    
    print("\n" + "="*60)
    print("AUTHENTICATION REQUIRED")
    print("="*60)
    
    mac = get_mac_address()
    if not mac:
        print("ERROR: Could not retrieve MAC address")
        return False
    
    user_mac_address = mac
    print(f"Your MAC Address: {mac}")
    print(f"Admin Panel: https://adminpanelwisp-production.up.railway.app/")
    print("="*60)
    
    max_attempts = 3
    attempts = 0
    
    while attempts < max_attempts:
        root = tk.Tk()
        root.withdraw()
        
        username = simpledialog.askstring(
            "Login Required",
            "Enter your username:",
            parent=root
        )
        
        if not username:
            root.destroy()
            print("Login cancelled")
            return False
        
        password = simpledialog.askstring(
            "Login Required",
            "Enter your password:",
            parent=root,
            show='*'
        )
        
        root.destroy()
        
        if not password:
            print("Login cancelled")
            return False
        
        print(f"\nAuthenticating user '{username}'...")
        print(f"Sending to: {AUTH_SERVER_URL}/login")
        print(f"MAC: {mac}")
        
        try:
            payload = {
                "username": username,
                "password": password,
                "mac_address": mac
            }
            print(f"Payload: username={username}, mac={mac}")
            
            response = requests.post(
                f"{AUTH_SERVER_URL}/login",
                json=payload,
                timeout=10
            )
            
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.text}")
            
            data = response.json()
            
            if response.status_code == 200 and data.get("success"):
                authenticated_user = username
                print(f"✓ Authentication successful! Welcome, {username}")
                
                if data.get("message") and "first login" in data.get("message").lower():
                    print(f"✓ MAC address automatically bound to your account")
                    root = tk.Tk()
                    root.withdraw()
                    messagebox.showinfo(
                        "First Login",
                        f"Welcome {username}!\n\n"
                        f"Your MAC address has been automatically bound to your account.\n"
                        f"MAC: {mac}\n\n"
                        "You can only use this application from this device."
                    )
                    root.destroy()
                
                print("="*60 + "\n")
                return True
            
            elif response.status_code == 403:
                error_msg = data.get("detail", "MAC address mismatch")
                print(f"✗ {error_msg}")
                
                if "not set" in error_msg.lower() or "null" in error_msg.lower():
                    root = tk.Tk()
                    root.withdraw()
                    bind_mac = messagebox.askyesno(
                        "Bind MAC Address",
                        f"Your account doesn't have a MAC address set.\n\n"
                        f"Would you like to bind this device?\n"
                        f"MAC: {mac}\n\n"
                        "This will allow you to use the application from this device only."
                    )
                    root.destroy()
                    
                    if bind_mac:
                        print("Attempting to bind MAC address...")
                        continue
                    else:
                        print("MAC binding declined by user")
                        return False
                else:
                    root = tk.Tk()
                    root.withdraw()
                    messagebox.showerror(
                        "MAC Address Mismatch",
                        f"{error_msg}\n\n"
                        f"Your MAC: {mac}\n\n"
                        "This account is bound to another device.\n"
                        "Contact administrator to reset MAC address."
                    )
                    root.destroy()
                    return False
            
            else:
                attempts += 1
                remaining = max_attempts - attempts
                error_msg = data.get("detail", "Authentication failed")
                
                print(f"✗ {error_msg}")
                
                if remaining > 0:
                    print(f"Attempts remaining: {remaining}\n")
                    
                    root = tk.Tk()
                    root.withdraw()
                    retry = messagebox.askretrycancel(
                        "Authentication Failed",
                        f"{error_msg}\n\nAttempts remaining: {remaining}"
                    )
                    root.destroy()
                    
                    if not retry:
                        print("Login cancelled by user")
                        return False
                else:
                    print("Maximum login attempts exceeded")
                    root = tk.Tk()
                    root.withdraw()
                    messagebox.showerror(
                        "Authentication Failed",
                        "Maximum login attempts exceeded.\n\n"
                        "Please contact the administrator or register at:\n"
                        "https://adminpanelwisp-production.up.railway.app/"
                    )
                    root.destroy()
                    return False
                    
        except requests.exceptions.RequestException as e:
            print(f"✗ Connection error: {e}")
            print(f"Full error: {traceback.format_exc()}")
            
            root = tk.Tk()
            root.withdraw()
            retry = messagebox.askretrycancel(
                "Connection Error",
                f"Could not connect to authentication server.\n\n{e}\n\nRetry?"
            )
            root.destroy()
            
            if not retry:
                return False
            
            attempts += 1
            
        except Exception as e:
            print(f"✗ Error: {e}")
            print(f"Full error: {traceback.format_exc()}")
            
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "Error",
                f"An unexpected error occurred:\n\n{e}"
            )
            root.destroy()
            return False
    
    return False

# ============= MULTIPLAYER FUNCTIONS =============

def show_multiplayer_setup():
    """Show a simple dialog to get username and frequency"""
    global player_username, player_frequency, multiplayer_enabled
    
    setup_window = tk.Tk()
    setup_window.title("Multiplayer GPS Setup")
    setup_window.geometry("300x150")
    setup_window.resizable(False, False)
    
    tk.Label(setup_window, text="Username:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
    username_entry = tk.Entry(setup_window, width=20)
    username_entry.insert(0, authenticated_user if authenticated_user else "")
    username_entry.grid(row=0, column=1, padx=10, pady=10)
    
    tk.Label(setup_window, text="Frequency:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
    freq_entry = tk.Entry(setup_window, width=20)
    freq_entry.grid(row=1, column=1, padx=10, pady=10)
    
    result = {"submitted": False}
    
    def on_submit():
        username = username_entry.get().strip()
        freq_str = freq_entry.get().strip()
        
        if not username:
            messagebox.showerror("Error", "Username cannot be empty")
            return
        
        try:
            freq = float(freq_str)
        except ValueError:
            messagebox.showerror("Error", "Frequency must be a number")
            return
        
        result["username"] = username
        result["frequency"] = freq
        result["submitted"] = True
        setup_window.destroy()
    
    def on_cancel():
        setup_window.destroy()
    
    button_frame = tk.Frame(setup_window)
    button_frame.grid(row=2, column=0, columnspan=2, pady=10)
    
    tk.Button(button_frame, text="Connect", command=on_submit, width=10).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Cancel", command=on_cancel, width=10).pack(side=tk.LEFT, padx=5)
    
    setup_window.mainloop()
    
    if result["submitted"]:
        player_username = result["username"]
        player_frequency = result["frequency"]
        multiplayer_enabled = True
        print(f"\n[MULTIPLAYER] Connected as '{player_username}' on frequency {player_frequency}")
        return True
    
    return False

def send_player_data():
    """Send current player data to server"""
    if not multiplayer_enabled or not current_position:
        return
    
    try:
        x, y, z = current_position
        level = current_section if current_section else "Unknown"
        
        payload = {
            "username": player_username,
            "level": level,
            "coords": {"x": x, "y": y, "z": z},
            "frequency": player_frequency
        }
        
        response = requests.post(f"{BASE_URL}/join", json=payload, timeout=3)
        data = response.json()
        
        if "error" in data:
            print(f"[MULTIPLAYER] Server error: {data['error']}")
        
    except requests.exceptions.RequestException:
        pass
    except Exception as e:
        print(f"[MULTIPLAYER] Error sending data: {e}")

def fetch_other_players():
    """Fetch other players from server"""
    global other_players
    
    if not multiplayer_enabled:
        return
    
    try:
        response = requests.get(f"{BASE_URL}/players", timeout=3)
        data = response.json()
        players = data.get("players", {})
        
        current_level = current_section if current_section else "Unknown"
        
        filtered_players = {}
        for username, info in players.items():
            if username == player_username:
                continue
            
            player_freq = info.get('frequency', 0)
            player_level = info.get('level', "Unknown")
            
            if player_freq == player_frequency and player_level == current_level:
                coords = info.get('coords', {})
                if coords:
                    filtered_players[username] = {
                        'coords': (coords.get('x', 0), coords.get('y', 0), coords.get('z', 0)),
                        'level': player_level,
                        'frequency': player_freq
                    }
        
        other_players = filtered_players
        
    except requests.exceptions.RequestException:
        pass
    except Exception as e:
        print(f"[MULTIPLAYER] Error fetching players: {e}")

def fetch_shared_markers():
    """Fetch shared markers from server"""
    global shared_markers_data, last_markers_fetch
    
    if not multiplayer_enabled or not current_section:
        return
    
    current_time = time.time()
    if current_time - last_markers_fetch < MARKERS_FETCH_INTERVAL:
        return
    
    try:
        params = {
            "frequency": player_frequency,
            "level": current_section
        }
        response = requests.get(f"{BASE_URL}/markers/get", params=params, timeout=3)
        data = response.json()
        shared_markers_data = data.get("markers", {})
        last_markers_fetch = current_time
    except:
        pass

def place_shared_marker(coords, marker_type):
    """Send marker placement to server"""
    if not multiplayer_enabled or not current_section:
        return False
    
    try:
        payload = {
            "username": player_username,
            "frequency": player_frequency,
            "level": current_section,
            "coords": {"x": coords[0], "y": coords[1], "z": coords[2]},
            "marker_type": marker_type,
            "expires_in": 1800  # 30 minutes
        }
        response = requests.post(f"{BASE_URL}/markers/place", json=payload, timeout=3)
        data = response.json()
        
        if data.get("status") == "success":
            print(f"[MARKER] Placed '{marker_type}' at {coords}")
            fetch_shared_markers()  # Refresh immediately
            return True
    except Exception as e:
        print(f"[MARKER] Error placing marker: {e}")
    
    return False

def multiplayer_update_loop():
    """Background thread to update multiplayer data"""
    global last_server_update
    
    while True:
        time.sleep(0.1)
        
        if not multiplayer_enabled:
            continue
        
        current_time = time.time()
        if current_time - last_server_update >= SERVER_UPDATE_INTERVAL:
            send_player_data()
            fetch_other_players()
            fetch_shared_markers()
            last_server_update = current_time

# ============= UTILITIES =============

def initialize_audio():
    """Initialize pygame mixer for audio playback"""
    global audio_initialized
    
    if not AUDIO_AVAILABLE:
        return False
    
    try:
        if audio_initialized:
            return True
    except NameError:
        pass
    
    try:
        import pygame
        pygame.mixer.init()
        audio_initialized = True
        print("[AUDIO] pygame mixer initialized")
        return True
    except Exception as e:
        print(f"[AUDIO] Could not initialize mixer: {e}")
        return False

def play_sound(filename, volume=1.0):
    """Play a sound once"""
    if not AUDIO_AVAILABLE:
        return
    
    audio_path = os.path.join(AUDIO_DIR, filename)
    
    if not os.path.exists(audio_path):
        return
    
    try:
        if initialize_audio():
            import pygame
            sound = pygame.mixer.Sound(audio_path)
            sound.set_volume(volume)
            sound.play()
    except Exception:
        pass
        
def play_sound_loop(filename, volume=1.0):
    """Play a sound on loop indefinitely"""
    if not AUDIO_AVAILABLE:
        return
    
    audio_path = os.path.join(AUDIO_DIR, filename)
    
    if not os.path.exists(audio_path):
        return
    
    try:
        if initialize_audio():
            import pygame
            sound = pygame.mixer.Sound(audio_path)
            sound.set_volume(volume)
            sound.play(loops=-1)
    except Exception:
        pass

# ============= VHS/TERMINAL UI FUNCTIONS =============

def draw_vhs_noise(canvas, intensity=0.05):
    """Add VHS-style noise overlay"""
    noise = np.random.randint(0, int(255 * intensity), canvas.shape, dtype=np.uint8)
    canvas[:] = cv2.addWeighted(canvas, 1.0, noise, 0.3, 0)
    return canvas

def draw_scanlines(canvas, offset=0):
    """Draw CRT-style scanlines"""
    height, width = canvas.shape[:2]
    for y in range(offset % 2, height, 6):
        canvas[y:y+1, :] = cv2.addWeighted(canvas[y:y+1, :], 0.85, 
                                           np.zeros((1, width, 3), dtype=np.uint8), 0.15, 0)
    return canvas
    
def draw_vignette(canvas):
    """Add vignette effect"""
    height, width = canvas.shape[:2]
    Y, X = np.ogrid[:height, :width]
    center_y, center_x = height // 2, width // 2

    dist_from_center = np.sqrt((X - center_x)**2 + (Y - center_y)**2)
    max_dist = np.sqrt(center_x**2 + center_y**2)

    vignette = 1 - (dist_from_center / max_dist) ** 2
    vignette = np.clip(vignette * 1.2, 0, 1)

    alpha = 0.9
    for i in range(3):
        original = canvas[:, :, i].astype(np.float32)
        darkened = original * vignette
        blended = (alpha * darkened + (1 - alpha) * original)
        canvas[:, :, i] = blended.astype(np.uint8)

    return canvas

def draw_glowing_text(canvas, text, position, font_scale=0.5, color=(0, 255, 100), 
                      thickness=1, glow_strength=3):
    """Draw text with glowing effect"""
    x, y = position
    glow_color = tuple(int(c * 0.3) for c in color)
    for i in range(glow_strength, 0, -1):
        glow_thick = thickness + i * 2
        cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 
                   font_scale, glow_color, glow_thick, cv2.LINE_AA)
    cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 
               font_scale, color, thickness, cv2.LINE_AA)

def draw_led_button(canvas, x, y, width, height, is_enabled, is_hovered=False, 
                   label="", led_color=(0, 255, 0)):
    """Draw button with LED indicator"""
    if is_enabled:
        bg_color = (20, 40, 20)
        border_color = (0, 200, 0)
    else:
        bg_color = (30, 30, 30)
        border_color = (80, 80, 80)
    
    if is_enabled:
        for i in range(3, 0, -1):
            glow_rect = (x - i, y - i, x + width + i, y + height + i)
            glow_color = tuple(int(c * 0.2) for c in border_color)
            cv2.rectangle(canvas, (glow_rect[0], glow_rect[1]), 
                         (glow_rect[2], glow_rect[3]), glow_color, 2)
    
    cv2.rectangle(canvas, (x, y), (x + width, y + height), bg_color, -1)
    cv2.rectangle(canvas, (x, y), (x + width, y + height), border_color, 2)
    
    led_x = x + 10
    led_y = y + height // 2
    led_radius = 4
    
    if is_enabled:
        for i in range(3, 0, -1):
            glow_radius = led_radius + i * 2
            alpha_color = tuple(int(c * (0.3 / i)) for c in led_color)
            cv2.circle(canvas, (led_x, led_y), glow_radius, alpha_color, -1)
        cv2.circle(canvas, (led_x, led_y), led_radius, led_color, -1)
        cv2.circle(canvas, (led_x, led_y), led_radius - 1, (255, 255, 255), 1)
    else:
        cv2.circle(canvas, (led_x, led_y), led_radius, (50, 50, 50), -1)
        cv2.circle(canvas, (led_x, led_y), led_radius, (80, 80, 80), 1)
    
    text_x = led_x + led_radius + 8
    text_y = y + height // 2 + 5
    text_color = (0, 255, 100) if is_enabled else (100, 100, 100)
    draw_glowing_text(canvas, label, (text_x, text_y), 0.4, text_color, 1, 2)

def draw_update_indicator(canvas, x, y, is_active):
    """Draw blinking update indicator LED"""
    radius = 6
    
    if is_active:
        for i in range(4, 0, -1):
            glow_radius = radius + i * 2
            alpha = 0.4 / i
            glow_color = (0, 0, int(255 * alpha))
            cv2.circle(canvas, (x, y), glow_radius, glow_color, -1)
        cv2.circle(canvas, (x, y), radius, (0, 0, 255), -1)
        cv2.circle(canvas, (x, y), radius - 1, (100, 100, 255), 1)
    else:
        cv2.circle(canvas, (x, y), radius, (30, 0, 0), -1)
        cv2.circle(canvas, (x, y), radius, (80, 0, 0), 1)

# ============= BOOT SEQUENCE =============

def boot_sequence():
    """Display VHS/Terminal boot sequence"""
    
    print("[BOOT] Starting VHS terminal boot sequence")
    play_sound("bootup.mp3", volume=0.3)
    
    window_width = 900
    window_height = 600
    window_name = "PATHFINDING TRIANGULATION LOCATOR v4.5"
    
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, window_width, window_height)
    
    boot_tasks = [
        "INITIALIZING SPATIAL RECOGNITION MATRIX",
        "LOADING CARTOGRAPHIC DATA STRUCTURES",
        "CALIBRATING COORDINATE TRANSFORMATION ENGINE",
        "ESTABLISHING OCR PATTERN RECOGNITION",
        "SYNCHRONIZING MULTI-DIMENSIONAL MAP LAYERS",
        "ACTIVATING REAL-TIME POSITION TRACKING"
    ]
    
    skip_pressed = False
    total_duration = 18.0
    scanline_offset_boot = 0
    
    for i, task in enumerate(boot_tasks):
        if skip_pressed:
            break
        
        task_duration = total_duration / len(boot_tasks)
        steps = 20
        
        for step in range(steps + 1):
            canvas = np.zeros((window_height, window_width, 3), dtype=np.uint8)
            canvas[:] = (10, 15, 5)
            canvas = draw_vhs_noise(canvas, intensity=0.08)
            
            title_y = 30
            draw_glowing_text(canvas, "╔═╗ PATHFINDING TRIANGULATION LOCATOR v4.5 ╔═╗", 
                            (50, title_y), 0.7, (0, 255, 100), 2, 4)
            
            status_y = 80
            cv2.rectangle(canvas, (40, status_y), (window_width - 40, status_y + 60), 
                         (0, 100, 0), 2)
            
            draw_glowing_text(canvas, "SYSTEM STARTUP IN PROGRESS...", 
                            (window_width // 2 - 150, status_y + 35), 
                            0.6, (0, 255, 0), 1, 3)
            
            draw_glowing_text(canvas, "[PRESS ANY KEY TO SKIP]", 
                            (window_width // 2 - 100, status_y + 55), 
                            0.4, (100, 150, 100), 1, 1)
            
            task_y = status_y + 100
            for j, t in enumerate(boot_tasks):
                led_x = 60
                led_y = task_y + j * 45
                
                if j < i:
                    led_color = (0, 200, 0)
                    status_text = "[OK]"
                elif j == i:
                    led_color = (0, 0, 255)
                    status_text = "[>>]"
                else:
                    led_color = (50, 50, 50)
                    status_text = "[--]"
                
                if j <= i:
                    for k in range(3, 0, -1):
                        glow_radius = 5 + k * 2
                        alpha_color = tuple(int(c * (0.4 / k)) for c in led_color)
                        cv2.circle(canvas, (led_x, led_y), glow_radius, alpha_color, -1)
                cv2.circle(canvas, (led_x, led_y), 5, led_color, -1)
                cv2.circle(canvas, (led_x, led_y), 4, (255, 255, 255) if j <= i else (80, 80, 80), 1)
                
                text_color = (0, 255, 0) if j < i else ((0, 200, 255) if j == i else (80, 100, 80))
                draw_glowing_text(canvas, f"{status_text} {t}", 
                                (led_x + 20, led_y + 5), 0.45, text_color, 1, 2)
                
                if j == i:
                    progress = step / steps
                    bar_x = led_x + 20
                    bar_y = led_y + 12
                    bar_width = window_width - bar_x - 80
                    bar_height = 8
                    
                    cv2.rectangle(canvas, (bar_x, bar_y), 
                                (bar_x + bar_width, bar_y + bar_height), (0, 100, 0), 1)
                    
                    fill_width = int(bar_width * progress)
                    if fill_width > 0:
                        cv2.rectangle(canvas, (bar_x + 1, bar_y + 1), 
                                    (bar_x + fill_width, bar_y + bar_height - 1), (0, 255, 0), -1)
                        if fill_width < bar_width:
                            glow_x = bar_x + fill_width
                            for k in range(5, 0, -1):
                                cv2.line(canvas, (glow_x, bar_y), (glow_x, bar_y + bar_height), 
                                       (0, int(255 * (0.5 / k)), 0), 1)
                    
                    percent = int(progress * 100)
                    draw_glowing_text(canvas, f"{percent}%", 
                                    (bar_x + bar_width + 10, bar_y + 7), 
                                    0.4, (0, 255, 0), 1, 2)
            
            overall_progress = (i + step / steps) / len(boot_tasks)
            overall_y = window_height - 80
            
            cv2.rectangle(canvas, (40, overall_y - 10), (window_width - 40, overall_y + 40), 
                         (0, 80, 0), 1)
            
            draw_glowing_text(canvas, "OVERALL SYSTEM PROGRESS:", 
                            (50, overall_y + 5), 0.5, (0, 255, 0), 1, 2)
            
            overall_bar_width = window_width - 120
            overall_bar_height = 16
            
            cv2.rectangle(canvas, (50, overall_y + 15), 
                         (50 + overall_bar_width, overall_y + 15 + overall_bar_height), 
                         (0, 150, 0), 2)
            
            overall_fill = int(overall_bar_width * overall_progress)
            if overall_fill > 0:
                cv2.rectangle(canvas, (52, overall_y + 17), 
                            (50 + overall_fill, overall_y + 15 + overall_bar_height - 2), 
                            (0, 255, 0), -1)
            
            overall_percent = int(overall_progress * 100)
            draw_glowing_text(canvas, f"{overall_percent}%", 
                            (50 + overall_bar_width + 15, overall_y + 28), 
                            0.6, (0, 255, 0), 2, 3)
            
            canvas = draw_scanlines(canvas, scanline_offset_boot)
            canvas = draw_vignette(canvas)
            scanline_offset_boot = (scanline_offset_boot + 1) % 4
            
            cv2.imshow(window_name, canvas)
            
            key = cv2.waitKey(int((task_duration / steps) * 1000))
            if key != -1:
                skip_pressed = True
                print("[BOOT] Skip detected")
                break
        
        if skip_pressed:
            break
    
    canvas = np.zeros((window_height, window_width, 3), dtype=np.uint8)
    canvas[:] = (10, 15, 5)
    canvas = draw_vhs_noise(canvas, intensity=0.08)
    
    if skip_pressed:
        draw_glowing_text(canvas, "╠ BOOT SEQUENCE SKIPPED ╣", 
                        (window_width // 2 - 150, window_height // 2), 
                        0.9, (0, 200, 255), 2, 4)
    else:
        draw_glowing_text(canvas, "╠ SYSTEM INITIALIZATION COMPLETE ╣", 
                        (window_width // 2 - 220, window_height // 2 - 40), 
                        0.9, (0, 255, 0), 2, 4)
        draw_glowing_text(canvas, "[READY FOR OPERATION]", 
                        (window_width // 2 - 120, window_height // 2 + 20), 
                        0.6, (0, 255, 100), 1, 3)
        draw_glowing_text(canvas, "Press any key to continue...", 
                        (window_width // 2 - 140, window_height // 2 + 60), 
                        0.5, (100, 150, 100), 1, 2)
    
    canvas = draw_scanlines(canvas, 0)
    canvas = draw_vignette(canvas)
    
    cv2.imshow(window_name, canvas)
    cv2.waitKey(500 if skip_pressed else 1500)
    if not skip_pressed:
        cv2.waitKey(0)
    
    cv2.destroyWindow(window_name)
    print("[BOOT] Boot sequence complete")
    time.sleep(0.3)

def get_group_color(group_name):
    colors_in_group = {}
    for marker in markers_data:
        if marker['group'] == group_name:
            color = marker['color']
            colors_in_group[color] = colors_in_group.get(color, 0) + 1
    if colors_in_group:
        return max(colors_in_group.items(), key=lambda x: x[1])[0]
    return None

def get_color_rgb(color_name):
    colors = {
        'red': (255, 0, 0), 'blue': (0, 0, 255), 'green': (0, 255, 0),
        'yellow': (255, 255, 0), 'purple': (128, 0, 128), 'orange': (255, 165, 0),
        'pink': (255, 192, 203), 'cyan': (0, 255, 255), 'white': (255, 255, 255)
    }
    return colors.get(color_name.lower() if color_name else None, (255, 255, 255))

def parse_coord_string(coord_str):
    try:
        parts = [float(x.strip()) for x in coord_str.split(',')]
        if len(parts) == 3:
            return tuple(parts)
    except:
        pass
    return None

def is_point_in_cube(point, cube_min, cube_max):
    """Check if a point is within a cubic volume"""
    px, py, pz = point
    min_x, min_y, min_z = cube_min
    max_x, max_y, max_z = cube_max
    
    return (min_x <= px <= max_x and 
            min_y <= py <= max_y and 
            min_z <= pz <= max_z)

def get_current_map_groups():
    """Return only groups that have markers in the current map"""
    if not current_map_key:
        return set()
    
    groups = set()
    for marker in markers_data:
        marker_map = marker.get('map')
        if marker_map and current_map_key:
            if marker_map.lower() == current_map_key.lower():
                groups.add(marker['group'])
    return groups

# ============= MAP CONFIGURATION =============
def load_map_config():
    global map_configs, map_data, section_configs
    map_configs = []
    map_data = {}
    section_configs = {}
    current_section_name = None

    if not os.path.exists(MAP_CONFIG_FILE):
        print(f"WARNING: Map config not found: {MAP_CONFIG_FILE}")
        return

    try:
        with open(MAP_CONFIG_FILE, 'r', encoding='utf-8') as f:
            current_map_filename = None
            current_map_entry = None
            
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith('#'):
                    continue

                section_match = re.match(r'^\[([^\]]+)\]', line)
                if section_match:
                    current_section_name = section_match.group(1)
                    section_configs[current_section_name] = {
                        'multi_map_enabled': False,
                        'show_coordinates_above_player': True,
                        'maps': []
                    }
                    current_map_filename = None
                    current_map_entry = None
                    continue

                if line.lower().startswith('multi_map_enabled'):
                    parts = line.split('=', 1)
                    if len(parts) == 2:
                        value = parts[1].strip().lower() in ['true', '1', 'yes']
                        if current_section_name:
                            section_configs[current_section_name]['multi_map_enabled'] = value
                    continue

                if line.lower().startswith('show_coordinates_above_player'):
                    parts = line.split('=', 1)
                    if len(parts) == 2:
                        value = parts[1].strip().lower() in ['true', '1', 'yes']
                        if current_section_name:
                            section_configs[current_section_name]['show_coordinates_above_player'] = value
                    continue

                for setting_name in ['player_marker_size', 'crosshair_size', 'crosshair_width', 'text_size', 'marker_size']:
                    if line.lower().startswith(setting_name):
                        parts = line.split('=', 1)
                        if len(parts) == 2:
                            try:
                                value = int(parts[1].strip())
                                if current_section_name:
                                    section_configs[current_section_name][setting_name] = value
                            except ValueError:
                                pass
                        break
                else:
                    if line.lower().endswith('.png') or line.lower().endswith('.png,'):
                        current_map_filename = line.rstrip(',').strip()
                        current_map_entry = {
                            'filename': current_map_filename,
                            'section': current_section_name,
                            'display': {},
                            'volumes': [],
                            'priority': 1,
                            'dimensions': {}
                        }
                        continue
                    
                    if current_map_entry:
                        if line.lower().startswith('display:'):
                            display_str = line[8:].strip()
                            corners = {}
                            for corner_name in ['top left', 'top right', 'bottom left', 'bottom right']:
                                pattern = rf'{corner_name}\s*:\s*([-]?\d+\.?\d*\s*,\s*[-]?\d+\.?\d*\s*,\s*[-]?\d+\.?\d*)'
                                match = re.search(pattern, display_str, re.IGNORECASE)
                                if match:
                                    coord = parse_coord_string(match.group(1))
                                    if coord:
                                        corners[corner_name.replace(' ', '_')] = coord
                            current_map_entry['display'] = corners
                        
                        elif re.match(r'volume\d+:', line, re.IGNORECASE):
                            volume_str = re.sub(r'volume\d+:\s*', '', line, flags=re.IGNORECASE)
                            coords = [x.strip() for x in volume_str.split(',')]
                            if len(coords) == 6:
                                try:
                                    volume = {
                                        'min': (float(coords[0]), float(coords[1]), float(coords[2])),
                                        'max': (float(coords[3]), float(coords[4]), float(coords[5]))
                                    }
                                    current_map_entry['volumes'].append(volume)
                                except ValueError:
                                    pass
                        
                        elif line.lower().startswith('priority'):
                            parts = line.split('=', 1)
                            if len(parts) == 2:
                                try:
                                    current_map_entry['priority'] = int(parts[1].strip().rstrip(','))
                                except ValueError:
                                    pass
                        
                        elif re.search(r'(\d+)\s*[xX×]\s*(\d+)', line):
                            dim_match = re.search(r'(\d+)\s*[xX×]\s*(\d+)', line)
                            if dim_match:
                                try:
                                    current_map_entry['dimensions'] = {
                                        'width': int(dim_match.group(1)),
                                        'height': int(dim_match.group(2))
                                    }
                                except ValueError:
                                    pass
                            
                            if current_map_entry['filename'] and current_map_entry['display']:
                                map_data[current_map_entry['filename']] = current_map_entry
                                map_configs.append(current_map_entry)
                                if current_section_name:
                                    section_configs[current_section_name]['maps'].append(current_map_entry)
                            current_map_entry = None
                            current_map_filename = None

            if current_map_entry and current_map_entry['filename'] and current_map_entry['display']:
                map_data[current_map_entry['filename']] = current_map_entry
                map_configs.append(current_map_entry)
                if current_section_name:
                    section_configs[current_section_name]['maps'].append(current_map_entry)

        print(f"Loaded {len(map_configs)} map configs in {len(section_configs)} sections")

    except Exception as e:
        print(f"ERROR loading config: {e}")
        traceback.print_exc()

def detect_current_section(world_coords):
    global current_section
    
    if not section_configs:
        return None
    
    best_match = None
    best_priority = -1
    
    for section_name, section_data in section_configs.items():
        for map_config in section_data['maps']:
            for volume in map_config.get('volumes', []):
                if is_point_in_cube(world_coords, volume['min'], volume['max']):
                    priority = map_config.get('priority', 1)
                    if priority > best_priority:
                        best_match = section_name
                        best_priority = priority
    
    if best_match != current_section:
        current_section = best_match
    
    return current_section

def select_map_by_position(world_coords):
    global current_map_key, previous_map_key

    if not current_section:
        return

    section_data = section_configs.get(current_section)
    if not section_data:
        return

    old_map_key = current_map_key
    
    best_match = None
    best_priority = -1
    
    for map_config in section_data['maps']:
        filename = map_config['filename']
        
        if filename not in map_images:
            continue
        
        for volume in map_config.get('volumes', []):
            if is_point_in_cube(world_coords, volume['min'], volume['max']):
                priority = map_config.get('priority', 1)
                if priority > best_priority:
                    best_match = filename
                    best_priority = priority
                break
    
    if best_match:
        if best_match != current_map_key:
            current_map_key = best_match
            if old_map_key is not None and old_map_key != current_map_key:
                play_sound("lvlchange.mp3", volume=0.8)
    else:
        for map_cfg in section_data['maps']:
            if map_cfg['filename'] in map_images:
                current_map_key = map_cfg['filename']
                return

def get_current_map():
    if current_map_key and current_map_key in map_images:
        return map_images[current_map_key]
    elif map_images:
        return list(map_images.values())[0]
    return None

def get_current_map_settings():
    if current_map_key and current_map_key in map_data:
        return map_data[current_map_key]
    return {'display': {}, 'dimensions': {}, 'volumes': [], 'priority': 1}

# ============= MARKERS =============

def load_markers():
    global markers_data, enabled_groups
    markers_data = []
    enabled_groups = set()
    current_marker_map = None

    if not os.path.exists(MARKERS_FILE_PATH):
        print(f"WARNING: Markers file not found: {MARKERS_FILE_PATH}")
        return

    try:
        with open(MARKERS_FILE_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                section_match = re.match(r'^\[([^\]]+)\]', line)
                if section_match:
                    current_marker_map = section_match.group(1)
                    continue
                
                try:
                    parts = [p.strip().strip('"') for p in line.split('",')]
                    if len(parts) >= 4:
                        name = parts[0].strip('"')
                        group = parts[1].strip()
                        color = parts[2].strip()
                        coords_str = parts[3].strip().strip('"')
                        coords = [float(c.strip()) for c in coords_str.split(',')]
                        if len(coords) == 3:
                            markers_data.append({
                                'name': name, 'group': group,
                                'color': color, 'coords': tuple(coords),
                                'map': current_marker_map
                            })
                            enabled_groups.add(group)
                except:
                    continue

        print(f"Loaded {len(markers_data)} markers")

    except Exception as e:
        print(f"ERROR loading markers: {e}")

# ============= DRAWING =============

def world_to_pixel(world_x, world_y, world_z, map_width, map_height, display_corners):
    """Convert world coordinates to pixel coordinates using display corners"""
    if len(display_corners) != 4:
        return 0, 0
    
    tl = display_corners["top_left"]
    bl = display_corners["bottom_left"]
    tr = display_corners["top_right"]
    br = display_corners["bottom_right"]

    x_min = min(tl[0], bl[0], tr[0], br[0])
    x_max = max(tl[0], bl[0], tr[0], br[0])
    z_min = min(tl[2], bl[2], tr[2], br[2])
    z_max = max(tl[2], bl[2], tr[2], br[2])

    norm_x = (world_x - x_min) / (x_max - x_min) if (x_max - x_min) != 0 else 0.5
    norm_z = (world_z - z_min) / (z_max - z_min) if (z_max - z_min) != 0 else 0.5

    pixel_x = int(norm_x * map_width)
    pixel_y = int(norm_z * map_height)

    pixel_x = max(0, min(map_width - 1, pixel_x))
    pixel_y = max(0, min(map_height - 1, pixel_y))

    return pixel_x, pixel_y
    
def draw_position_on_map(world_coords):
    map_image = get_current_map()
    if map_image is None:
        return None

    map_settings = get_current_map_settings()
    display_corners = map_settings.get('display', {})
    if not all(k in display_corners for k in ("top_left", "top_right", "bottom_left", "bottom_right")):
        return None

    map_copy = map_image.copy()
    draw = ImageDraw.Draw(map_copy)
    map_width, map_height = map_copy.size

    default_marker_size = 4
    if current_section and current_section in section_configs:
        default_marker_size = section_configs[current_section].get('marker_size', 4)

    for marker in markers_data:
        if marker['group'] in enabled_groups:
            marker_map = marker.get('map')
            
            if marker_map and current_map_key:
                if marker_map.lower() == current_map_key.lower():
                    mx, my, mz = marker['coords']
                    pixel_x, pixel_y = world_to_pixel(mx, my, mz, map_width, map_height, display_corners)
                    
                    marker_radius = marker.get('size', default_marker_size)
                    
                    color = get_color_rgb(marker['color'])
                    draw.ellipse(
                        [(pixel_x - marker_radius, pixel_y - marker_radius),
                         (pixel_x + marker_radius, pixel_y + marker_radius)],
                        fill=color, outline='black'
                    )

    # Draw shared markers
    if multiplayer_enabled and shared_markers_data:
        for marker_id, marker_info in shared_markers_data.items():
            mx, my, mz = marker_info['coords']['x'], marker_info['coords']['y'], marker_info['coords']['z']
            pixel_x, pixel_y = world_to_pixel(mx, my, mz, map_width, map_height, display_corners)
            
            # Blinking effect
            blink_on = int(time.time() * 3) % 2 == 0
            
            # Alternate between purple and red
            if blink_on:
                color = (128, 0, 128)  # Purple
            else:
                color = (255, 0, 0)  # Red
            
            marker_radius = 6
            
            # Draw glow effect
            for i in range(3, 0, -1):
                glow_radius = marker_radius + i * 2
                glow_color = tuple(int(c * (0.3 / i)) for c in color)
                draw.ellipse(
                    [(pixel_x - glow_radius, pixel_y - glow_radius),
                     (pixel_x + glow_radius, pixel_y + glow_radius)],
                    fill=glow_color, outline=None
                )
            
            # Draw main marker
            draw.ellipse(
                [(pixel_x - marker_radius, pixel_y - marker_radius),
                 (pixel_x + marker_radius, pixel_y + marker_radius)],
                fill=color, outline='white'
            )
            
            # Draw X mark
            draw.line([(pixel_x - 3, pixel_y - 3), (pixel_x + 3, pixel_y + 3)],
                      fill='white', width=2)
            draw.line([(pixel_x - 3, pixel_y + 3), (pixel_x + 3, pixel_y - 3)],
                      fill='white', width=2)

    if multiplayer_enabled:
        for player_name, player_info in other_players.items():
            px, py, pz = player_info['coords']
            pixel_x, pixel_y = world_to_pixel(px, py, pz, map_width, map_height, display_corners)
            
            other_player_radius = 5
            draw.ellipse(
                [(pixel_x - other_player_radius, pixel_y - other_player_radius),
                 (pixel_x + other_player_radius, pixel_y + other_player_radius)],
                fill=(0, 255, 0), outline='white'
            )
            
            crosshair_size = 8
            draw.line([(pixel_x - crosshair_size, pixel_y), (pixel_x + crosshair_size, pixel_y)],
                      fill='white', width=2)
            draw.line([(pixel_x, pixel_y - crosshair_size), (pixel_x, pixel_y + crosshair_size)],
                      fill='white', width=2)
            
            try:
                font = ImageFont.truetype("arial.ttf", 10)
            except:
                font = ImageFont.load_default()
            
            name_text = player_name
            try:
                text_bbox = draw.textbbox((0, 0), name_text, font=font)
                text_width = text_bbox[2] - text_bbox[0]
                text_height = text_bbox[3] - text_bbox[1]
            except:
                text_width, text_height = (len(name_text) * 6, 10)
            
            text_x = pixel_x - text_width // 2
            text_y = pixel_y - other_player_radius - text_height - 5
            
            draw.rectangle(
                [(text_x - 3, text_y - 2), (text_x + text_width + 3, text_y + text_height + 2)],
                fill='black', outline='green'
            )
            draw.text((text_x, text_y), name_text, fill='lime', font=font)

    world_x, world_y, world_z = world_coords
    pixel_x, pixel_y = world_to_pixel(world_x, world_y, world_z, map_width, map_height, display_corners)

    dot_radius = MARKER_SETTINGS["dot_radius"]
    crosshair_size = MARKER_SETTINGS["crosshair_size"]
    crosshair_width = MARKER_SETTINGS["crosshair_width"]
    text_size = MARKER_SETTINGS["text_size"]
    show_coords = MARKER_SETTINGS.get("show_coordinates_above_player", True)
    
    if current_section and current_section in section_configs:
        dot_radius = section_configs[current_section].get('player_marker_size', dot_radius)
        crosshair_size = section_configs[current_section].get('crosshair_size', crosshair_size)
        crosshair_width = section_configs[current_section].get('crosshair_width', crosshair_width)
        text_size = section_configs[current_section].get('text_size', text_size)
        show_coords = section_configs[current_section].get('show_coordinates_above_player', show_coords)

    draw.ellipse(
        [(pixel_x - dot_radius, pixel_y - dot_radius),
         (pixel_x + dot_radius, pixel_y + dot_radius)],
        fill='red', outline='white'
    )

    draw.line([(pixel_x - crosshair_size, pixel_y), (pixel_x + crosshair_size, pixel_y)],
              fill='white', width=crosshair_width)
    draw.line([(pixel_x, pixel_y - crosshair_size), (pixel_x, pixel_y + crosshair_size)],
              fill='white', width=crosshair_width)

    if show_coords:
        coord_text = f"({world_x:.1f}, {world_y:.1f}, {world_z:.1f})"
        try:
            font = ImageFont.truetype("arial.ttf", text_size)
        except:
            font = ImageFont.load_default()
        try:
            text_bbox = draw.textbbox((0, 0), coord_text, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]
        except:
            text_width, text_height = (len(coord_text) * 6, 10)
        
        text_x = pixel_x - text_width // 2
        text_y = pixel_y - dot_radius - text_height - 5
        
        draw.rectangle(
            [(text_x - 5, text_y - 2), (text_x + text_width + 5, text_y + text_height + 2)],
            fill='black', outline='white'
        )
        draw.text((text_x, text_y), coord_text, fill='white', font=font)

    return map_copy
    
def create_ui_layout(map_img_bgr, world_coords):
    """Create VHS/Terminal styled UI"""
    global scanline_offset, update_blink_state, last_blink_toggle
    
    current_time = time.time()
    if current_time - last_blink_toggle > BLINK_INTERVAL:
        update_blink_state = not update_blink_state
        last_blink_toggle = current_time
    
    current_groups = get_current_map_groups()
    all_groups = sorted(current_groups)
    
    buttons_height = len(all_groups) * (UI_BUTTON_HEIGHT + 5) + 70
    info_panel_height = 150
    
    total_height = FIXED_MAP_DISPLAY_HEIGHT + info_panel_height
    
    total_width = FIXED_MAP_DISPLAY_WIDTH + UI_PANEL_WIDTH
    canvas = np.zeros((total_height, total_width, 3), dtype=np.uint8)
    canvas[:] = (5, 10, 5)
    
    map_height, map_width = map_img_bgr.shape[:2]
    scale = min(FIXED_MAP_DISPLAY_WIDTH / map_width, FIXED_MAP_DISPLAY_HEIGHT / map_height)
    new_width = int(map_width * scale)
    new_height = int(map_height * scale)
    
    scaled_map = cv2.resize(map_img_bgr, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
    
    map_x = UI_PANEL_WIDTH + (FIXED_MAP_DISPLAY_WIDTH - new_width) // 2
    map_y = (FIXED_MAP_DISPLAY_HEIGHT - new_height) // 2
    
    canvas[map_y:map_y+new_height, map_x:map_x+new_width] = scaled_map
    
    for i in range(2, -1, -1):
        offset = i * 2
        alpha = 0.3 / (i + 1)
        glow_color = (0, int(100 * alpha), 0)
        cv2.line(canvas, (UI_PANEL_WIDTH - offset, 0), 
                (UI_PANEL_WIDTH - offset, FIXED_MAP_DISPLAY_HEIGHT), glow_color, 2)
        cv2.line(canvas, (0, FIXED_MAP_DISPLAY_HEIGHT + offset), 
                (total_width, FIXED_MAP_DISPLAY_HEIGHT + offset), glow_color, 2)
    
    cv2.line(canvas, (UI_PANEL_WIDTH, 0), (UI_PANEL_WIDTH, FIXED_MAP_DISPLAY_HEIGHT), (0, 200, 0), 2)
    cv2.line(canvas, (0, FIXED_MAP_DISPLAY_HEIGHT), (total_width, FIXED_MAP_DISPLAY_HEIGHT), (0, 200, 0), 2)

    header_y = UI_PADDING
    draw_glowing_text(canvas, "MARKER GROUPS", (UI_PADDING, header_y + 15),
                     0.5, (0, 255, 100), 1, 3)
    
    indicator_x = UI_PANEL_WIDTH - 25
    indicator_y = header_y + 10
    draw_update_indicator(canvas, indicator_x, indicator_y, update_blink_state)
    
    button_y = header_y + 35

    for group in all_groups:
        button_x = UI_PADDING
        button_width = UI_PANEL_WIDTH - 2 * UI_PADDING
        is_enabled = group in enabled_groups
        
        group_color_name = get_group_color(group)
        led_color = get_color_rgb(group_color_name) if group_color_name else (0, 255, 0)
        
        draw_led_button(canvas, button_x, button_y, button_width, UI_BUTTON_HEIGHT,
                       is_enabled, False, group, led_color)

        button_y += UI_BUTTON_HEIGHT + 5

    # Add marker placement button (if multiplayer enabled)
    if multiplayer_enabled:
        button_y += 10  # Add some spacing
        marker_button_x = UI_PADDING
        marker_button_width = UI_PANEL_WIDTH - 2 * UI_PADDING
        
        is_marker_mode = marker_placement_mode
        button_color = (40, 20, 60) if is_marker_mode else (30, 30, 30)
        border_color = (200, 100, 255) if is_marker_mode else (80, 80, 80)
        
        # Draw glow if active
        if is_marker_mode:
            for i in range(3, 0, -1):
                glow_rect = (marker_button_x - i, button_y - i, 
                           marker_button_x + marker_button_width + i, button_y + UI_BUTTON_HEIGHT + i)
                glow_color = tuple(int(c * (0.2 / i)) for c in border_color)
                cv2.rectangle(canvas, (glow_rect[0], glow_rect[1]), 
                            (glow_rect[2], glow_rect[3]), glow_color, 2)
        
        cv2.rectangle(canvas, (marker_button_x, button_y), 
                     (marker_button_x + marker_button_width, button_y + UI_BUTTON_HEIGHT),
                     button_color, -1)
        cv2.rectangle(canvas, (marker_button_x, button_y), 
                     (marker_button_x + marker_button_width, button_y + UI_BUTTON_HEIGHT),
                     border_color, 2)
        
        button_text = "PLACE MARKER" if not is_marker_mode else f"{selected_marker_type or '...'}"
        text_color = (200, 100, 255) if is_marker_mode else (150, 150, 150)
        draw_glowing_text(canvas, button_text, 
                         (marker_button_x + 10, button_y + 20),
                         0.4, text_color, 1, 2)

    info_y = FIXED_MAP_DISPLAY_HEIGHT + 20
    info_x = UI_PADDING
    
    cv2.rectangle(canvas, (5, FIXED_MAP_DISPLAY_HEIGHT + 5), 
                 (total_width - 5, total_height - 5), (0, 150, 0), 1)

    world_x, world_y, world_z = world_coords
    coord_text = f"POS: X={world_x:.1f} Y={world_y:.1f} Z={world_z:.1f}"
    draw_glowing_text(canvas, coord_text, (info_x, info_y),
                     0.45, (0, 255, 100), 1, 2)

    info_y += 25
    if current_section:
        section_text = f"SEC: [{current_section}]"
        draw_glowing_text(canvas, section_text, (info_x, info_y),
                         0.45, (255, 200, 100), 1, 2)
    
    info_y += 25
    map_text = f"MAP: {current_map_key if current_map_key else 'NONE'}"
    draw_glowing_text(canvas, map_text, (info_x, info_y),
                     0.4, (200, 200, 200), 1, 2)

    info_y += 25
    if multiplayer_enabled:
        mp_text = f"MP: {player_username} | F:{player_frequency}"
        draw_glowing_text(canvas, mp_text, (info_x, info_y),
                         0.4, (100, 255, 255), 1, 2)
        
        info_y += 20
        players_text = f"PLAYERS: {len(other_players)}"
        draw_glowing_text(canvas, players_text, (info_x, info_y),
                         0.35, (100, 255, 100), 1, 2)
        
        info_y += 20
        markers_text = f"MARKERS: {len(shared_markers_data)}"
        draw_glowing_text(canvas, markers_text, (info_x, info_y),
                         0.35, (200, 100, 255), 1, 2)
    else:
        mp_text = "MP: OFFLINE"
        draw_glowing_text(canvas, mp_text, (info_x, info_y),
                         0.4, (100, 100, 100), 1, 1)

    info_y = FIXED_MAP_DISPLAY_HEIGHT + 20
    info_x_right = total_width - 280
    
    if hovered_marker:
        tooltip_text = f">> {hovered_marker}"
        draw_glowing_text(canvas, tooltip_text, (info_x_right, info_y),
                         0.4, (255, 255, 100), 1, 2)
    
    if always_on_top:
        aot_text = "[ALWAYS ON TOP]"
        draw_glowing_text(canvas, aot_text, (total_width - 280, total_height - 120),
                         0.35, (255, 100, 255), 1, 2)
    
    timestamp = datetime.now().strftime("%H:%M:%S")
    draw_glowing_text(canvas, timestamp, (total_width - 300, total_height - 100),
                     0.35, (100, 150, 100), 1, 1)
    
    canvas = draw_vhs_noise(canvas, intensity=0.03)
    canvas = draw_scanlines(canvas, scanline_offset)
    canvas = draw_vignette(canvas)
    
    scanline_offset = (scanline_offset + SCANLINE_SPEED) % 4

    return canvas, scale, map_x, map_y, new_width, new_height

# ============= DISPLAY =============

play_sound_loop("background.mp3", volume=0.05)

def set_window_always_on_top(window_name, always_on_top_flag):
    """Set window always-on-top property using cv2.setWindowProperty"""
    try:
        property_value = 1 if always_on_top_flag else 0
        cv2.setWindowProperty(window_name, cv2.WND_PROP_TOPMOST, property_value)
        return True
    except Exception as e:
        print(f"[WINDOW] Error setting always-on-top: {e}")
        if os.name == 'nt':
            try:
                import win32gui
                import win32con
                
                hwnd = win32gui.FindWindow(None, window_name)
                if hwnd:
                    if always_on_top_flag:
                        win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0,
                                            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)
                    else:
                        win32gui.SetWindowPos(hwnd, win32con.HWND_NOTOPMOST, 0, 0, 0, 0,
                                            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)
                    return True
            except ImportError:
                print("[WINDOW] pywin32 not available - always-on-top may not work")
                return False
            except Exception as e2:
                print(f"[WINDOW] Fallback error: {e2}")
                return False
        return False

def display_map_with_position(world_coords):
    global map_display_window, ui_needs_update, last_ui_update_time
    global last_no_section_state, no_section_start_time

    detect_current_section(world_coords)
    select_map_by_position(world_coords)

    marked_map = draw_position_on_map(world_coords)
    if marked_map is None:
        return

    current_time = time.time()
    if current_time - last_ui_update_time < UI_UPDATE_THROTTLE:
        return
    last_ui_update_time = current_time

    try:
        img_array = np.array(marked_map.convert('RGB'))
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        canvas, scale, map_x, map_y, scaled_width, scaled_height = create_ui_layout(img_bgr, world_coords)

        if not current_section or current_section == "No Section":  
            if no_section_start_time is None:
                no_section_start_time = current_time

            elif current_time - no_section_start_time >= 5.0:
                uncharted_path = os.path.join(MAPINFO_DIR, "uncharted.png")
                if os.path.exists(uncharted_path):
                    overlay = cv2.imread(uncharted_path)
                    if overlay is not None:
                        overlay = cv2.resize(overlay, (canvas.shape[1], canvas.shape[0]), interpolation=cv2.INTER_LINEAR)
                        alpha = 0.8
                        canvas = cv2.addWeighted(overlay, alpha, canvas, 1 - alpha, 0)

                        if not last_no_section_state:
                            play_sound("NORECOVER.mp3", volume=0.7)
                            last_no_section_state = True
        else:
            last_no_section_state = False
            no_section_start_time = None

        window_name = "Map Position Tracker"
        if map_display_window is None:
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            map_display_window = window_name
            h, w = canvas.shape[:2]
            cv2.resizeWindow(window_name, w, h)
            
            if always_on_top:
                set_window_always_on_top(window_name, True)

        cv2.setMouseCallback(window_name, lambda event, x, y, flags, param:
                             mouse_callback(event, x, y, flags, param, scale, map_x, map_y, scaled_width, scaled_height))

        cv2.imshow(window_name, canvas)
        cv2.waitKey(1)

    except Exception as e:
        print(f"ERROR displaying map: {e}")


# ============= MOUSE =============

def show_marker_type_selection():
    """Show dialog to select marker type with search and custom prompt"""
    global marker_placement_mode, selected_marker_type
    
    selection_window = tk.Tk()
    selection_window.title("Select Marker Type")
    selection_window.geometry("300x500")
    selection_window.resizable(False, False)
    
    tk.Label(selection_window, text="Select Marker Type:", font=("Arial", 12, "bold")).pack(pady=10)
    
    result = {"selected": False}
    
    # Search frame
    search_frame = tk.Frame(selection_window)
    search_frame.pack(pady=5, padx=10, fill=tk.X)
    
    tk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
    search_var = tk.StringVar()
    search_entry = tk.Entry(search_frame, textvariable=search_var, width=25)
    search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
    
    # Scrollable frame for marker types
    scroll_frame = tk.Frame(selection_window)
    scroll_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
    
    canvas = tk.Canvas(scroll_frame, highlightthickness=0)
    scrollbar = tk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas)
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    # Mouse wheel scrolling
    def on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    canvas.bind_all("<MouseWheel>", on_mousewheel)
    
    def on_select(marker_type):
        result["type"] = marker_type
        result["selected"] = True
        canvas.unbind_all("<MouseWheel>")
        selection_window.destroy()
    
    def show_custom_prompt():
        """Show dialog for custom marker prompt"""
        custom_window = tk.Toplevel(selection_window)
        custom_window.title("Custom Marker Prompt")
        custom_window.geometry("350x150")
        custom_window.resizable(False, False)
        custom_window.transient(selection_window)
        custom_window.grab_set()
        
        tk.Label(custom_window, text="Enter custom marker prompt:", font=("Arial", 10, "bold")).pack(pady=10)
        
        custom_entry = tk.Entry(custom_window, width=40)
        custom_entry.pack(pady=10, padx=20)
        custom_entry.focus()
        
        def submit_custom():
            custom_text = custom_entry.get().strip()
            if custom_text:
                # Destroy custom window first, then call on_select
                try:
                    custom_window.destroy()
                except:
                    pass
                on_select(custom_text)
        
        def on_enter(event):
            submit_custom()
        
        custom_entry.bind("<Return>", on_enter)
        
        button_frame = tk.Frame(custom_window)
        button_frame.pack(pady=10)
        
        tk.Button(button_frame, text="OK", command=submit_custom, width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Cancel", command=custom_window.destroy, width=10).pack(side=tk.LEFT, padx=5)
    
    def update_marker_list(*args):
        """Update the marker list based on search query"""
        search_query = search_var.get().lower()
        
        # Clear existing buttons
        for widget in scrollable_frame.winfo_children():
            widget.destroy()
        
        # Filter marker types
        filtered_markers = [mt for mt in MARKER_TYPES if search_query in mt.lower()]
        
        # Add filtered marker buttons
        for marker_type in filtered_markers:
            btn = tk.Button(
                scrollable_frame,
                text=marker_type,
                command=lambda mt=marker_type: on_select(mt),
                width=30,
                height=2,
                anchor="w",
                padx=10
            )
            btn.pack(pady=2, padx=5, fill=tk.X)
        
        # Show "no results" message if no matches
        if not filtered_markers:
            tk.Label(
                scrollable_frame,
                text="No matching markers found",
                font=("Arial", 10, "italic"),
                fg="gray"
            ).pack(pady=20)
    
    # Bind search function
    search_var.trace("w", update_marker_list)
    
    # Initial population of marker list
    update_marker_list()
    
    # Bottom buttons frame
    bottom_frame = tk.Frame(selection_window)
    bottom_frame.pack(pady=10, padx=10, fill=tk.X)
    
    tk.Button(
        bottom_frame,
        text="Custom Prompt",
        command=show_custom_prompt,
        width=15,
        bg="#4CAF50",
        fg="white",
        font=("Arial", 9, "bold")
    ).pack(side=tk.LEFT, padx=5)
    
    tk.Button(
        bottom_frame,
        text="Cancel",
        command=lambda: [canvas.unbind_all("<MouseWheel>"), selection_window.destroy()],
        width=15
    ).pack(side=tk.RIGHT, padx=5)
    
    # Focus on search entry
    search_entry.focus()
    
    selection_window.mainloop()
    
    if result["selected"]:
        selected_marker_type = result["type"]
        marker_placement_mode = True
        print(f"[MARKER] Placement mode activated: {selected_marker_type}")

def mouse_callback(event, x, y, flags, param, scale, map_x, map_y, scaled_width, scaled_height):
    global hovered_marker, enabled_groups, current_position
    global marker_placement_mode, selected_marker_type, pending_marker_coords
    
    map_image = get_current_map()
    if map_image is None or current_position is None:
        return
    
    map_settings = get_current_map_settings()
    display_corners = map_settings.get('display', {})
    original_width, original_height = map_image.size
    
    if event == cv2.EVENT_LBUTTONDOWN:
        # Check if clicking in UI panel
        if x < UI_PANEL_WIDTH:
            current_groups = get_current_map_groups()
            all_groups = sorted(current_groups)
            
            button_y = UI_PADDING + 35
            
            # Check group buttons
            for group in all_groups:
                button_x = UI_PADDING
                button_width = UI_PANEL_WIDTH - 2 * UI_PADDING
                if (button_x <= x <= button_x + button_width and
                    button_y <= y <= button_y + UI_BUTTON_HEIGHT):
                    
                    play_sound("buttonsfx.mp3", volume=0.5)
                    
                    if group in enabled_groups:
                        enabled_groups.remove(group)
                    else:
                        enabled_groups.add(group)
                    if current_position:
                        display_map_with_position(current_position)
                    return
                button_y += UI_BUTTON_HEIGHT + 5
            
            # Check marker placement button
            if multiplayer_enabled:
                button_y += 10
                marker_button_x = UI_PADDING
                marker_button_width = UI_PANEL_WIDTH - 2 * UI_PADDING
                
                if (marker_button_x <= x <= marker_button_x + marker_button_width and
                    button_y <= y <= button_y + UI_BUTTON_HEIGHT):
                    
                    play_sound("buttonsfx.mp3", volume=0.5)
                    
                    if not marker_placement_mode:
                        # Show marker type selection
                        show_marker_type_selection()
                    else:
                        # Cancel marker placement
                        marker_placement_mode = False
                        selected_marker_type = None
                        pending_marker_coords = None
                    
                    if current_position:
                        display_map_with_position(current_position)
                    return
        
        # Check if clicking on map for marker placement
        elif marker_placement_mode and selected_marker_type:
            if (map_x <= x < map_x + scaled_width and 
                map_y <= y < map_y + scaled_height):
                
                # Convert pixel to world coords
                relative_x = (x - map_x) / scale
                relative_y = (y - map_y) / scale
                
                if all(k in display_corners for k in ("top_left", "top_right", "bottom_left", "bottom_right")):
                    # Reverse the world_to_pixel calculation
                    tl = display_corners["top_left"]
                    bl = display_corners["bottom_left"]
                    tr = display_corners["top_right"]
                    br = display_corners["bottom_right"]
                    
                    x_min = min(tl[0], bl[0], tr[0], br[0])
                    x_max = max(tl[0], bl[0], tr[0], br[0])
                    z_min = min(tl[2], bl[2], tr[2], br[2])
                    z_max = max(tl[2], bl[2], tr[2], br[2])
                    
                    norm_x = relative_x / original_width
                    norm_z = relative_y / original_height
                    
                    world_x = x_min + norm_x * (x_max - x_min)
                    world_z = z_min + norm_z * (z_max - z_min)
                    world_y = current_position[1]  # Use player's Y
                    
                    pending_marker_coords = (world_x, world_y, world_z)
                    
                    # Confirm placement
                    root = tk.Tk()
                    root.withdraw()
                    confirm = messagebox.askyesno(
                        "Confirm Marker",
                        f"Place '{selected_marker_type}' marker at:\n"
                        f"X: {world_x:.1f}\n"
                        f"Y: {world_y:.1f}\n"
                        f"Z: {world_z:.1f}\n\n"
                        "This will be visible to all players on your frequency."
                    )
                    root.destroy()
                    
                    if confirm:
                        if place_shared_marker(pending_marker_coords, selected_marker_type):
                            play_sound("buttonsfx.mp3", volume=0.7)
                    
                    # Reset placement mode
                    marker_placement_mode = False
                    selected_marker_type = None
                    pending_marker_coords = None
                    
                    if current_position:
                        display_map_with_position(current_position)
                    return
    
    # Hover detection for shared markers and regular markers
    if event == cv2.EVENT_MOUSEMOVE:
        if (map_x <= x < map_x + scaled_width and 
            map_y <= y < map_y + scaled_height):
            
            relative_x = (x - map_x) / scale
            relative_y = (y - map_y) / scale
            
            old_hovered = hovered_marker
            hovered = None
            
            # Check shared markers first
            if multiplayer_enabled and shared_markers_data:
                if all(k in display_corners for k in ("top_left", "top_right", "bottom_left", "bottom_right")):
                    for marker_id, marker_info in shared_markers_data.items():
                        mx = marker_info['coords']['x']
                        my = marker_info['coords']['y']
                        mz = marker_info['coords']['z']
                        px, py = world_to_pixel(mx, my, mz, original_width, original_height, display_corners)
                        
                        distance = ((relative_x - px)**2 + (relative_y - py)**2) ** 0.5
                        if distance <= 10:  # Hover radius
                            marker_type = marker_info.get('marker_type', 'Unknown')
                            placed_by = marker_info.get('username', 'Unknown')
                            hovered = f"{marker_type} (by {placed_by})"
                            break
            
            # Check regular markers if no shared marker hovered
            if not hovered:
                default_marker_size = 4
                if current_section and current_section in section_configs:
                    default_marker_size = section_configs[current_section].get('marker_size', 4)
                
                if all(k in display_corners for k in ("top_left", "top_right", "bottom_left", "bottom_right")):
                    for marker in markers_data:
                        if marker['group'] in enabled_groups:
                            marker_map = marker.get('map')
                            
                            if marker_map and current_map_key:
                                if marker_map.lower() == current_map_key.lower():
                                    mx, my, mz = marker['coords']
                                    px, py = world_to_pixel(mx, my, mz, original_width, original_height, display_corners)
                                    
                                    marker_size = marker.get('size', default_marker_size)
                                    hover_radius = marker_size + 4
                                    
                                    distance = ((relative_x - px)**2 + (relative_y - py)**2) ** 0.5
                                    if distance <= hover_radius:
                                        hovered = marker['name']
                                        break
            
            if hovered != old_hovered:
                hovered_marker = hovered
                if current_position:
                    display_map_with_position(current_position)
        elif hovered_marker is not None:
            hovered_marker = None
            if current_position:
                display_map_with_position(current_position)

# ============= OCR =============

def preprocess_image(image):
    scale = PREPROCESSING.get("scale_factor", 1)
    new_size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
    image = image.resize(new_size, Image.LANCZOS)

    if PREPROCESSING.get("color_filter") == "green":
        img_array = np.array(image)
        hsv = cv2.cvtColor(img_array, cv2.COLOR_RGB2HSV)
        lower_green = np.array(GREEN_HSV_RANGE["lower"])
        upper_green = np.array(GREEN_HSV_RANGE["upper"])
        mask = cv2.inRange(hsv, lower_green, upper_green)
        img_array = cv2.bitwise_not(mask)
        image = Image.fromarray(img_array)
    else:
        image = image.convert('L')

    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(PREPROCESSING.get("contrast", 1.0))

    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(PREPROCESSING.get("sharpness", 1.0))

    if PREPROCESSING.get("denoise"):
        image = image.filter(ImageFilter.MedianFilter(size=3))

    if PREPROCESSING.get("threshold"):
        img_array = np.array(image)
        threshold_value = 128
        img_array = np.where(img_array > threshold_value, 255, 0).astype(np.uint8)
        image = Image.fromarray(img_array)

    return image

def capture_screen_region():
    try:
        with mss.mss() as sct:
            screenshot = sct.grab(CAPTURE_REGION)
            img = Image.frombytes('RGB', screenshot.size, screenshot.rgb)
            return img
    except Exception as e:
        print(f"ERROR capturing screen: {e}")
        return None

def perform_ocr(image):
    try:
        psm_modes = [7, 6, 11]
        text = ""
        for psm in psm_modes:
            custom_config = f'--psm {psm} -c tessedit_char_whitelist=xyz:0123456789-. '
            text = pytesseract.image_to_string(image, config=custom_config)
            if text and re.search(r'\d', text):
                return text
        return text
    except Exception as e:
        print(f"ERROR performing OCR: {e}")
        return None

def parse_coordinates(text):
    if not text:
        return None
    numbers = re.findall(r'-?\d+\.?\d*', text)
    numbers = [num for num in numbers if num and num not in ['-', '.']]
    if len(numbers) >= 3:
        try:
            x, y, z = float(numbers[0]), float(numbers[1]), float(numbers[2])
            return (x, y, z)
        except ValueError:
            return None
    return None

# ============= MAIN PROCESSING =============

def capture_and_process():
    global current_position
    image = capture_screen_region()
    if image is None:
        return
    processed_image = preprocess_image(image)
    raw_text = perform_ocr(processed_image)
    if raw_text is None:
        return
    coords = parse_coordinates(raw_text)
    if coords:
        current_position = coords
        formatted_text = f"{coords[0]}, {coords[1]}, {coords[2]}"
        
        section_info = f"[{current_section}]" if current_section else "[No Section]"
        map_info = current_map_key if current_map_key else "none"
        
        if clipboard_enabled:
            try:
                pyperclip.copy(formatted_text)
                print(f"{section_info} {map_info} | {formatted_text} [Copied]")
            except Exception as e:
                print(f"{section_info} {map_info} | {formatted_text} [Copy failed]")
        else:
            print(f"{section_info} {map_info} | {formatted_text}")

        map_image = get_current_map()
        if map_image:
            try:
                display_map_with_position(coords)
            except Exception as e:
                print(f"ERROR updating map: {e}")

def on_activate():
    global clipboard_enabled
    clipboard_enabled = not clipboard_enabled
    status = "ENABLED" if clipboard_enabled else "DISABLED"
    print(f"\nClipboard copying {status}")
    capture_and_process()

def on_always_on_top_toggle():
    """Toggle always-on-top state"""
    global always_on_top
    always_on_top = not always_on_top
    
    window_name = "Map Position Tracker"
    
    if map_display_window:
        success = set_window_always_on_top(window_name, always_on_top)
        status = "ENABLED" if always_on_top else "DISABLED"
        print(f"\n[WINDOW] Always-on-top {status}")
    else:
        status = "ENABLED" if always_on_top else "DISABLED"
        print(f"\n[WINDOW] Always-on-top {status} (will apply when window opens)")
    
    if current_position:
        display_map_with_position(current_position)

def auto_update_loop():
    while True:
        time.sleep(UPDATE_INTERVAL)
        capture_and_process()


# ============= MAP LOADING =============

def validate_map_entry(filename):
    entry = map_data.get(filename, {})
    display_corners = entry.get('display', {})
    dims = entry.get('dimensions', {})

    if not all(k in display_corners for k in ("top_left", "top_right", "bottom_left", "bottom_right")):
        return False, "Missing display corners"

    if not ('width' in dims and 'height' in dims):
        return False, "Missing dimensions"

    return True, ""

def load_map_images():
    global map_images, current_map_key

    loaded_count = 0
    
    for config in map_configs:
        filename = config['filename']
        
        map_path = os.path.join(MAPINFO_DIR, filename)
        if not os.path.exists(map_path):
            print(f"WARNING: Map not found: {map_path}")
            continue

        valid, reason = validate_map_entry(filename)
        if not valid:
            print(f"WARNING: Invalid map entry for {filename}: {reason}")
            continue

        try:
            map_img = Image.open(map_path).convert("RGBA")
            dims = map_data[filename]['dimensions']
            
            if (map_img.width != dims['width'] or map_img.height != dims['height']):
                print(f"WARNING: {filename} size mismatch. Expected {dims['width']}x{dims['height']}, got {map_img.width}x{map_img.height}")
                map_img = map_img.resize((dims['width'], dims['height']), Image.LANCZOS)
            
            map_images[filename] = map_img
            loaded_count += 1
            print(f"Loaded: {filename} ({dims['width']}x{dims['height']})")
            
        except Exception as e:
            print(f"ERROR loading {filename}: {e}")
            continue

    print(f"\nSuccessfully loaded {loaded_count}/{len(map_configs)} maps")
    
    if map_images and not current_map_key:
        current_map_key = list(map_images.keys())[0]
        print(f"Default map: {current_map_key}")

# ============= FOLDER INITIALIZATION =============

def initialize_folders():
    """Create necessary folders if they don't exist"""
    folders = [AUDIO_DIR, MAPINFO_DIR]
    
    for folder in folders:
        if not os.path.exists(folder):
            try:
                os.makedirs(folder)
                print(f"Created folder: {folder}")
            except Exception as e:
                print(f"ERROR creating folder {folder}: {e}")
                return False
    
    return True

def check_required_files():
    """Check if required files exist and provide helpful messages"""
    required_files = {
        'config': MAP_CONFIG_FILE,
        'markers': MARKERS_FILE_PATH
    }
    
    missing = []
    for file_type, filepath in required_files.items():
        if not os.path.exists(filepath):
            missing.append((file_type, filepath))
    
    if missing:
        print("\n" + "="*60)
        print("WARNING: Missing required files:")
        for file_type, filepath in missing:
            print(f"  - {file_type}: {filepath}")
        print("\nPlace these files in the 'mapinfo' folder:")
        print(f"  {MAPINFO_DIR}")
        print("="*60 + "\n")
        return False
    
    return True

def check_audio_files():
    """Check for audio files and provide info"""
    if not AUDIO_AVAILABLE:
        return
    
    required_audio = ['bootup.mp3', 'background.mp3', 'lvlchange.mp3', 
                      'buttonsfx.mp3', 'NORECOVER.mp3']
    
    missing = []
    for audio_file in required_audio:
        audio_path = os.path.join(AUDIO_DIR, audio_file)
        if not os.path.exists(audio_path):
            missing.append(audio_file)
    
    if missing:
        print(f"\nINFO: Optional audio files not found in '{AUDIO_DIR}':")
        for audio_file in missing:
            print(f"  - {audio_file}")
        print("Audio features will be limited.\n")

# ============= MAIN =============

def main():
    global clipboard_enabled
    
    print("="*60)
    print("MAP POSITION TRACKER v4.5 + MULTIPLAYER GPS + MARKERS")
    print("Cubic Volume Detection with Player GPS + Shared Markers")
    print("MAC Address Authentication Required")
    print("="*60)
    
    # CRITICAL: Authentication must happen first
    if not authenticate_user():
        print("\n" + "="*60)
        print("AUTHENTICATION FAILED")
        print("="*60)
        print("\nYou must be authenticated to use this application.")
        print(f"Register at: https://adminpanelwisp-production.up.railway.app/")
        print("\nExiting...")
        input("Press Enter to exit...")
        return
    
    # Initialize folder structure
    if not initialize_folders():
        print("FATAL: Could not create required folders")
        input("Press Enter to exit...")
        return
    
    # Check for required files
    if not check_required_files():
        response = input("\nContinue anyway? (y/n): ").strip().lower()
        if response != 'y':
            return
    
    # Check audio files (optional)
    check_audio_files()
    
    print("\nLoading configuration...")
    load_map_config()
    load_markers()
    load_map_images()
    
    if not map_images:
        print("\nERROR: No maps loaded. Check your configuration.")
        input("Press Enter to exit...")
        return
    
    # Multiplayer setup
    print("\n" + "="*60)
    print("MULTIPLAYER GPS SETUP")
    print("="*60)
    response = input("\nEnable multiplayer GPS? (y/n): ").strip().lower()
    
    if response == 'y':
        if show_multiplayer_setup():
            mp_thread = threading.Thread(target=multiplayer_update_loop, daemon=True)
            mp_thread.start()
            print("Multiplayer GPS enabled!")
            print(f"  Username: {player_username}")
            print(f"  Frequency: {player_frequency}")
            print("  Shared marker placement enabled!")
        else:
            print("Multiplayer GPS disabled.")
    else:
        print("Multiplayer GPS disabled.")
    
    print("\n" + "="*60)
    print("CONTROLS:")
    print(f"  {HOTKEY} - Toggle clipboard copying")
    print(f"  {HOTKEY_ALWAYS_ON_TOP} - Toggle always-on-top window")
    print("  Mouse: Click marker group buttons to toggle")
    print("  Mouse: Hover over markers for info")
    if multiplayer_enabled:
        print(f"\n  MULTIPLAYER FEATURES:")
        print(f"    - Connected as '{player_username}' on frequency {player_frequency}")
        print(f"    - Green markers = other players on same frequency/level")
        print(f"    - Click 'PLACE MARKER' button to ping locations")
        print(f"    - Blinking purple/red markers = team pings (visible to frequency)")
        print(f"    - Markers expire after 30 minutes")
    print(f"\nAuthenticated as: {authenticated_user}")
    print(f"MAC Address: {user_mac_address}")
    print("="*60)
    
    # Boot sequence
    try:
        boot_sequence()
    except KeyboardInterrupt:
        print("\nBoot sequence interrupted")
    except Exception as e:
        print(f"Boot sequence error: {e}")
    
    # Start systems
    print("\nStarting tracking system...")
    
    clipboard_enabled = False
    
    update_thread = threading.Thread(target=auto_update_loop, daemon=True)
    update_thread.start()
    
    listener = keyboard.GlobalHotKeys({
        HOTKEY: on_activate,
        HOTKEY_ALWAYS_ON_TOP: on_always_on_top_toggle
    })
    listener.start()
    
    print(f"System active. Press {HOTKEY} to begin.")
    print("Press Ctrl+C to exit.\n")
    
    try:
        while True:
            time.sleep(0.1)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        listener.stop()
        cv2.destroyAllWindows()
        print("Cleanup complete. Goodbye!")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        traceback.print_exc()
        input("\nPress Enter to exit...")