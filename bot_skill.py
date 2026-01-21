import pydirectinput
import numpy as np
import cv2
from PIL import ImageGrab
import pygetwindow as gw
import time
import ctypes
import keyboard

ctypes.windll.user32.SetProcessDPIAware()

# --- CONFIGURATION ---
CLIENT_NAME = "DarkRO: Bloodshed | Gepard Shield 3.0"
TARGET_RGB = [0, 255, 0] 
SCAN_SIZE = 1000
DEAD_ZONE = 60

# KEYS
TELEPORT_KEY = 'f4'
PAUSE_KEY = 'f9'
SKILL_KEY = 'f1'  

# TIMEOUT SETTINGS
SEARCH_TIMEOUT = 0.3    
TARGET_TIMEOUT = 12      
STUCK_RADIUS = 100       
# ---------------------

pydirectinput.PAUSE = 0 
is_paused = False       

def toggle_pause():
    global is_paused
    is_paused = not is_paused
    print(">>> BOT PAUSED <<<" if is_paused else ">>> BOT RESUMED <<<")

keyboard.add_hotkey(PAUSE_KEY, toggle_pause)

def attack_with_skill(x, y):
    # 1. Move to target
    pydirectinput.moveTo(x, y)
    
    # 2. Press Skill Key (F1)
    pydirectinput.press(SKILL_KEY)
    
    # 3. Fast Click (Reduced delay from 0.1 to 0.02)
    pydirectinput.mouseDown()
    time.sleep(0.02) 
    pydirectinput.mouseUp()

def run_bot():
    print(f"BOT ACTIVE. Using Skill {SKILL_KEY}. Stuck detection: {TARGET_TIMEOUT}s")
    try:
        win = [w for w in gw.getWindowsWithTitle(CLIENT_NAME) if w.visible][0]
    except:
        print("Game window not found!")
        return

    last_seen_time = time.time()
    target_start_time = None
    last_target_pos = (0, 0)

    while True:
        if is_paused:
            time.sleep(0.1)
            last_seen_time = time.time()
            target_start_time = None 
            continue

        left = win.left + (win.width // 2) - (SCAN_SIZE // 2)
        top = win.top + (win.height // 2) - (SCAN_SIZE // 2)
        
        screenshot = ImageGrab.grab(bbox=(left, top, left + SCAN_SIZE, top + SCAN_SIZE))
        img = np.array(screenshot)

        mask = cv2.inRange(img, np.array(TARGET_RGB), np.array(TARGET_RGB))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        target_found = False
        if contours:
            c = max(contours, key=cv2.contourArea) 
            if cv2.contourArea(c) > 2:
                M = cv2.moments(c)
                if M["m00"] != 0:
                    cX, cY = int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"])
                    
                    if abs(cX - 500) < 30 and abs(cY - 500) < 30:
                        continue

                    target_x, target_y = cX + left, cY + top

                    # --- ENHANCED STUCK LOGIC ---
                    if target_start_time is None:
                        target_start_time = time.time()
                        print("New Target Locked.")
                    
                    dist = np.sqrt((target_x - last_target_pos[0])**2 + (target_y - last_target_pos[1])**2)
                    
                    if dist > STUCK_RADIUS:
                        target_start_time = time.time()
                    
                    last_target_pos = (target_x, target_y)

                    elapsed = time.time() - target_start_time
                    if elapsed > TARGET_TIMEOUT:
                        print(f"!!! STUCK FOR {int(elapsed)}s !!! Force Teleporting...")
                        pydirectinput.press(TELEPORT_KEY)
                        target_start_time = None
                        time.sleep(0.5)
                        last_seen_time = time.time()
                        continue

                    attack_with_skill(target_x, target_y)
                    
                    target_found = True
                    last_seen_time = time.time()
                    time.sleep(0.3) 
        
        if not target_found:
            target_start_time = None 
            if (time.time() - last_seen_time) > SEARCH_TIMEOUT:
                pydirectinput.press(TELEPORT_KEY)
                time.sleep(0.1) 
                last_seen_time = time.time()
        
        time.sleep(0.001)

if __name__ == "__main__":
    run_bot()