#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Capture Region Overlay - Visual representation of OCR capture area
Shows exactly where the script is reading coordinates from the screen
"""

import tkinter as tk
from tkinter import ttk
import threading
import time

class CaptureRegionOverlay:
    def __init__(self, region_config):
        self.region = region_config.copy()
        self.window = None
        self.visible = False
        self.blink_state = True
        self.running = False
        
    def create_overlay(self):
        """Create a transparent overlay window showing the capture region"""
        self.window = tk.Tk()
        self.window.title("OCR Capture Region")
        
        # Make window transparent and always on top
        self.window.attributes('-alpha', 0.7)
        self.window.attributes('-topmost', True)
        
        # Remove window decorations
        self.window.overrideredirect(True)
        
        # Position and size the window
        self.window.geometry(f"{self.region['width']}x{self.region['height']}+"
                           f"{self.region['left']}+{self.region['top']}")
        
        # Create canvas for drawing
        self.canvas = tk.Canvas(
            self.window,
            width=self.region['width'],
            height=self.region['height'],
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Draw border and info
        self.update_overlay()
        
        # Bind keys
        self.window.bind('<Escape>', lambda e: self.toggle())
        self.window.bind('q', lambda e: self.close())
        
    def update_overlay(self):
        """Update the overlay appearance"""
        if not self.window or not self.visible:
            return
            
        self.canvas.delete('all')
        
        w = self.region['width']
        h = self.region['height']
        
        # Draw border with blink effect
        border_color = '#00ff00' if self.blink_state else '#00aa00'
        self.canvas.create_rectangle(
            2, 2, w-2, h-2,
            outline=border_color,
            width=4
        )
        
        # Draw corner markers
        corner_size = 15
        for x, y in [(0, 0), (w, 0), (0, h), (w, h)]:
            self.canvas.create_line(
                x, y, 
                x + (corner_size if x == 0 else -corner_size), y,
                fill='#ff0000', width=2
            )
            self.canvas.create_line(
                x, y,
                x, y + (corner_size if y == 0 else -corner_size),
                fill='#ff0000', width=2
            )
        
        # Draw crosshair in center
        cx, cy = w // 2, h // 2
        self.canvas.create_line(cx - 20, cy, cx + 20, cy, fill='#ffff00', width=1)
        self.canvas.create_line(cx, cy - 20, cx, cy + 20, fill='#ffff00', width=1)
        
        # Draw info text
        info_text = f"OCR CAPTURE REGION\n{w}x{h} @ ({self.region['left']}, {self.region['top']})"
        self.canvas.create_text(
            w // 2, cy + 35,
            text=info_text,
            fill='#00ff00',
            font=('Courier', 8, 'bold'),
            justify=tk.CENTER
        )
        
        # Draw key hints
        hints = "ESC: Toggle | Q: Close"
        self.canvas.create_text(
            w // 2, h - 10,
            text=hints,
            fill='#aaaaaa',
            font=('Courier', 7)
        )
        
    def blink_loop(self):
        """Animate the border"""
        while self.running:
            self.blink_state = not self.blink_state
            if self.visible:
                self.update_overlay()
            time.sleep(0.5)
    
    def toggle(self):
        """Toggle overlay visibility"""
        self.visible = not self.visible
        
        if self.visible:
            self.window.deiconify()
            self.window.attributes('-alpha', 0.7)
        else:
            self.window.withdraw()
    
    def show(self):
        """Show the overlay"""
        self.visible = True
        self.running = True
        
        # Create overlay window
        self.create_overlay()
        
        # Start blink animation in separate thread
        blink_thread = threading.Thread(target=self.blink_loop, daemon=True)
        blink_thread.start()
        
        print("\n" + "="*60)
        print("CAPTURE REGION OVERLAY ACTIVE")
        print("="*60)
        print(f"Region: {self.region['width']}x{self.region['height']}")
        print(f"Position: ({self.region['left']}, {self.region['top']})")
        print("\nControls:")
        print("  ESC - Toggle overlay visibility")
        print("  Q   - Close overlay")
        print("="*60 + "\n")
        
        self.window.mainloop()
    
    def close(self):
        """Close the overlay"""
        self.running = False
        self.visible = False
        if self.window:
            self.window.quit()
            self.window.destroy()


class OverlayController:
    """Control panel for the overlay"""
    def __init__(self, capture_region):
        self.region = capture_region.copy()
        self.original_region = capture_region.copy()
        self.overlay = None
        self.overlay_thread = None
        self.root = None
        self.labels = {}
        
    def create_control_panel(self):
        """Create a control panel window"""
        self.root = tk.Tk()
        self.root.title("Capture Region Overlay Control")
        self.root.geometry("450x500")
        self.root.resizable(False, False)
        
        # Title
        title = tk.Label(
            self.root,
            text="OCR Capture Region Overlay",
            font=('Arial', 14, 'bold'),
            fg='#00aa00'
        )
        title.pack(pady=10)
        
        # Current settings frame
        settings_frame = tk.LabelFrame(self.root, text="Current Settings", padx=10, pady=10)
        settings_frame.pack(padx=20, pady=10, fill=tk.BOTH)
        
        self.labels['top'] = tk.Label(settings_frame, text=f"Top: {self.region['top']}")
        self.labels['top'].pack(anchor=tk.W)
        
        self.labels['left'] = tk.Label(settings_frame, text=f"Left: {self.region['left']}")
        self.labels['left'].pack(anchor=tk.W)
        
        self.labels['width'] = tk.Label(settings_frame, text=f"Width: {self.region['width']}")
        self.labels['width'].pack(anchor=tk.W)
        
        self.labels['height'] = tk.Label(settings_frame, text=f"Height: {self.region['height']}")
        self.labels['height'].pack(anchor=tk.W)
        
        # Adjustment frame
        adjust_frame = tk.LabelFrame(self.root, text="Adjust Region", padx=10, pady=10)
        adjust_frame.pack(padx=20, pady=10, fill=tk.BOTH)
        
        # Position adjustments
        pos_frame = tk.Frame(adjust_frame)
        pos_frame.pack(pady=5)
        
        tk.Label(pos_frame, text="Position:", font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=5)
        
        tk.Button(pos_frame, text="↑", command=lambda: self.adjust_position(0, -10), width=3).pack(side=tk.LEFT, padx=2)
        tk.Button(pos_frame, text="↓", command=lambda: self.adjust_position(0, 10), width=3).pack(side=tk.LEFT, padx=2)
        tk.Button(pos_frame, text="←", command=lambda: self.adjust_position(-10, 0), width=3).pack(side=tk.LEFT, padx=2)
        tk.Button(pos_frame, text="→", command=lambda: self.adjust_position(10, 0), width=3).pack(side=tk.LEFT, padx=2)
        
        # Size adjustments
        size_frame = tk.Frame(adjust_frame)
        size_frame.pack(pady=5)
        
        tk.Label(size_frame, text="Size:", font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=5)
        
        tk.Button(size_frame, text="W-", command=lambda: self.adjust_size(-10, 0), width=3).pack(side=tk.LEFT, padx=2)
        tk.Button(size_frame, text="W+", command=lambda: self.adjust_size(10, 0), width=3).pack(side=tk.LEFT, padx=2)
        tk.Button(size_frame, text="H-", command=lambda: self.adjust_size(0, -10), width=3).pack(side=tk.LEFT, padx=2)
        tk.Button(size_frame, text="H+", command=lambda: self.adjust_size(0, 10), width=3).pack(side=tk.LEFT, padx=2)
        
        # Fine adjustments
        fine_frame = tk.Frame(adjust_frame)
        fine_frame.pack(pady=5)
        
        tk.Label(fine_frame, text="Fine (±1):", font=('Arial', 8)).pack(side=tk.LEFT, padx=5)
        tk.Button(fine_frame, text="T-", command=lambda: self.adjust_position(0, -1), width=3).pack(side=tk.LEFT, padx=1)
        tk.Button(fine_frame, text="T+", command=lambda: self.adjust_position(0, 1), width=3).pack(side=tk.LEFT, padx=1)
        tk.Button(fine_frame, text="L-", command=lambda: self.adjust_position(-1, 0), width=3).pack(side=tk.LEFT, padx=1)
        tk.Button(fine_frame, text="L+", command=lambda: self.adjust_position(1, 0), width=3).pack(side=tk.LEFT, padx=1)
        
        # Reset button
        reset_btn = tk.Button(
            adjust_frame,
            text="Reset to Original",
            command=self.reset_region,
            bg='#ff9900',
            fg='white'
        )
        reset_btn.pack(pady=5)
        
        # Copy button
        copy_btn = tk.Button(
            adjust_frame,
            text="Copy Config to Clipboard",
            command=self.copy_config,
            bg='#0099ff',
            fg='white'
        )
        copy_btn.pack(pady=5)
        
        # Buttons frame
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=20)
        
        self.toggle_btn = tk.Button(
            btn_frame,
            text="Show Overlay",
            command=self.toggle_overlay,
            width=15,
            height=2,
            bg='#00aa00',
            fg='white',
            font=('Arial', 10, 'bold')
        )
        self.toggle_btn.pack(side=tk.LEFT, padx=5)
        
        close_btn = tk.Button(
            btn_frame,
            text="Close",
            command=self.root.quit,
            width=15,
            height=2,
            bg='#aa0000',
            fg='white',
            font=('Arial', 10, 'bold')
        )
        close_btn.pack(side=tk.LEFT, padx=5)
        
        # Info
        info = tk.Label(
            self.root,
            text="The overlay shows where the script reads coordinates.\n"
                 "Use buttons to adjust position and size in real-time.\n"
                 "Copy the final config to update your script.",
            font=('Arial', 9),
            fg='#666666',
            wraplength=400,
            justify=tk.CENTER
        )
        info.pack(pady=10)
        
        self.root.mainloop()
    
    def update_labels(self):
        """Update the setting labels"""
        self.labels['top'].config(text=f"Top: {self.region['top']}")
        self.labels['left'].config(text=f"Left: {self.region['left']}")
        self.labels['width'].config(text=f"Width: {self.region['width']}")
        self.labels['height'].config(text=f"Height: {self.region['height']}")
    
    def adjust_position(self, dx, dy):
        """Adjust the position of the capture region"""
        self.region['left'] += dx
        self.region['top'] += dy
        self.update_labels()
        self.update_overlay()
    
    def adjust_size(self, dw, dh):
        """Adjust the size of the capture region"""
        new_width = max(1, self.region['width'] + dw)
        new_height = max(1, self.region['height'] + dh)
        self.region['width'] = new_width
        self.region['height'] = new_height
        self.update_labels()
        self.update_overlay()
    
    def reset_region(self):
        """Reset to original region settings"""
        self.region = self.original_region.copy()
        self.update_labels()
        self.update_overlay()
    
    def copy_config(self):
        """Copy the current config to clipboard"""
        config_text = (
            f'CAPTURE_REGION = {{'
            f'"top": {self.region["top"]}, '
            f'"left": {self.region["left"]}, '
            f'"width": {self.region["width"]}, '
            f'"height": {self.region["height"]}'
            f'}}'
        )
        self.root.clipboard_clear()
        self.root.clipboard_append(config_text)
        self.root.update()
        
        # Show confirmation
        confirm_label = tk.Label(
            self.root,
            text="✓ Config copied to clipboard!",
            font=('Arial', 9, 'bold'),
            fg='#00aa00'
        )
        confirm_label.pack()
        self.root.after(2000, confirm_label.destroy)
    
    def update_overlay(self):
        """Update the overlay with new region settings"""
        if self.overlay and self.overlay.visible:
            self.overlay.region = self.region.copy()
            self.overlay.window.geometry(
                f"{self.region['width']}x{self.region['height']}+"
                f"{self.region['left']}+{self.region['top']}"
            )
            self.overlay.canvas.config(
                width=self.region['width'],
                height=self.region['height']
            )
            self.overlay.update_overlay()
    
    def toggle_overlay(self):
        """Toggle the overlay on/off"""
        if self.overlay is None or not self.overlay.visible:
            # Start overlay
            if self.overlay_thread is None or not self.overlay_thread.is_alive():
                self.overlay = CaptureRegionOverlay(self.region)
                self.overlay_thread = threading.Thread(
                    target=self.overlay.show,
                    daemon=True
                )
                self.overlay_thread.start()
                self.toggle_btn.config(text="Hide Overlay")
                time.sleep(0.5)  # Give it time to start
        else:
            # Hide overlay
            if self.overlay:
                self.overlay.toggle()
                self.toggle_btn.config(
                    text="Show Overlay" if not self.overlay.visible else "Hide Overlay"
                )


# Quick integration function for your main script
def show_capture_region_overlay(capture_region):
    """
    Quick function to show the capture region overlay.
    Add this to your main script:
    
    from capture_region_overlay import show_capture_region_overlay
    
    # Show overlay (optional at startup)
    show_capture_region_overlay(CAPTURE_REGION)
    """
    controller = OverlayController(capture_region)
    controller.create_control_panel()


if __name__ == "__main__":
    # Example usage - matches your script's CAPTURE_REGION
    CAPTURE_REGION = {"top": 40, "left": 130, "width": 220, "height": 110}
    show_capture_region_overlay(CAPTURE_REGION)
