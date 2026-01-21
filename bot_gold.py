import pydirectinput
import numpy as np
import cv2
from PIL import ImageGrab
import pygetwindow as gw
import time
import ctypes
import keyboard

ctypes.windll.user32.SetProcessDPIAware()

# =====================================================
# CONFIGURATION
# =====================================================
CLIENT_NAME = "DarkRO: Bloodshed | Gepard Shield 3.0"

# --- GUARDIAN THRESHOLDS ---
GUAR_LOWER = np.array([0, 15, 40])
GUAR_UPPER = np.array([13, 255, 255]) 

# --- TARGET THRESHOLDS ---
LOWER_HSV = np.array([14, 60, 100])
UPPER_HSV = np.array([45, 255, 255])

SCAN_SIZE = 600
DEBUG_SCALE = 1.0  

# ---- BLIND SPOTS ----
SAFE_ZONE_WIDTH = 90
PLAYER_HEIGHT = 90
OWL_HEIGHT = 60
PLAYER_OFFSET_Y = 30

TELEPORT_KEY = 'f4'
PAUSE_KEY = 'f9'
TELEPORT_DELAY = 1.2
SEARCH_TIMEOUT = 0.3
# =====================================================

pydirectinput.PAUSE = 0
is_paused = False

def toggle_pause():
    global is_paused
    is_paused = not is_paused
    print(">>> BOT PAUSED <<<" if is_paused else ">>> BOT RESUMED <<<")

keyboard.add_hotkey(PAUSE_KEY, toggle_pause)

def robust_attack_click(x, y):
    # Standard Human Click
    pydirectinput.moveTo(int(x), int(y))
    pydirectinput.mouseDown()
    time.sleep(0.03) # Valid delay
    pydirectinput.mouseUp()
    
def get_distance_to_center(c, cx, cy):
    M = cv2.moments(c)
    if M["m00"] == 0: return 99999
    x = int(M["m10"] / M["m00"])
    y = int(M["m01"] / M["m00"])
    return (x - cx)**2 + (y - cy)**2

def run_bot():
    print("BOT ACTIVE — TARGETING CHEST AREA")
    try:
        win = [w for w in gw.getWindowsWithTitle(CLIENT_NAME) if w.visible][0]
        win.activate()
    except IndexError:
        print(f"Game window '{CLIENT_NAME}' not found!")
        return
    except:
        pass

    cx, cy = SCAN_SIZE // 2, SCAN_SIZE // 2
    bs_left = cx - SAFE_ZONE_WIDTH // 2
    bs_right = cx + SAFE_ZONE_WIDTH // 2
    player_top = cy - PLAYER_HEIGHT // 2 - PLAYER_OFFSET_Y
    player_bottom = player_top + PLAYER_HEIGHT
    owl_bottom = player_top
    owl_top = owl_bottom - OWL_HEIGHT
    
    dilate_kernel = np.ones((5,5), np.uint8)
    erode_kernel = np.ones((3,3), np.uint8)

    last_seen_time = time.time()

    while True:
        if is_paused:
            time.sleep(0.1)
            last_seen_time = time.time()
            continue

        win_l, win_t = win.left, win.top
        left = int(win_l + win.width // 2 - SCAN_SIZE // 2)
        top = int(win_t + win.height // 2 - SCAN_SIZE // 2)

        screenshot = ImageGrab.grab(bbox=(left, top, left + SCAN_SIZE, top + SCAN_SIZE))
        img = np.array(screenshot) 
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        mx, my = pydirectinput.position()
        rm_x, rm_y = mx - left, my - top

        # =================================================
        # 1. GUARDIAN SCAN
        # =================================================
        guard_mask = cv2.inRange(hsv, GUAR_LOWER, GUAR_UPPER)
        
        if 0 <= rm_x < SCAN_SIZE and 0 <= rm_y < SCAN_SIZE:
            cv2.rectangle(guard_mask, (rm_x-20, rm_y-20), (rm_x+20, rm_y+20), 0, -1)

        guard_mask = cv2.dilate(guard_mask, dilate_kernel, iterations=2)
        contours_guard, _ = cv2.findContours(guard_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contours_guard:
            danger = max(contours_guard, key=cv2.contourArea)
            
            if cv2.contourArea(danger) > 500:
                x, y, w, h = cv2.boundingRect(danger)
                
                roi = hsv[y:y+h, x:x+w]
                avg_sat = np.mean(roi[:, :, 1]) 
                
                if avg_sat < 125: 
                    cv2.rectangle(img, (x, y), (x+w, y+h), (0, 0, 255), 3)
                    cv2.putText(img, f"DANGER {int(avg_sat)}", (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                    cv2.imshow("Bot Debug View", img)
                    cv2.waitKey(1)
                    
                    print(f"!!! GUARDIAN (Sat: {int(avg_sat)}) — TELEPORTING !!!")
                    pydirectinput.press(TELEPORT_KEY)
                    
                    time.sleep(0.5) 
                    last_seen_time = time.time()
                    continue 

        # =================================================
        # 2. TARGET SCAN
        # =================================================
        mask = cv2.inRange(hsv, LOWER_HSV, UPPER_HSV)
        
        cv2.rectangle(mask, (bs_left, player_top), (bs_right, player_bottom), 0, -1)
        cv2.rectangle(mask, (bs_left, owl_top), (bs_right, owl_bottom), 0, -1)
        if 0 <= rm_x < SCAN_SIZE and 0 <= rm_y < SCAN_SIZE:
            cv2.rectangle(mask, (rm_x-20, rm_y-20), (rm_x+20, rm_y+20), 0, -1)
        cv2.rectangle(mask, (0, 0), (SCAN_SIZE, 60), 0, -1)

        mask = cv2.erode(mask, erode_kernel, iterations=1)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        target_found = False

        if contours:
            contours = sorted(contours, key=lambda c: get_distance_to_center(c, cx, cy))

            for c in contours:
                if cv2.contourArea(c) < 20: continue

                M = cv2.moments(c)
                if M["m00"] == 0: continue
                cX = int(M["m10"] / M["m00"])
                cY = int(M["m01"] / M["m00"])

                if abs(cX - rm_x) < 30 and abs(cY - rm_y) < 30: continue
                if bs_left < cX < bs_right and ((player_top < cY < player_bottom) or (owl_top < cY < owl_bottom)): continue

                x, y, w, h = cv2.boundingRect(c)
                if w / h > 3.0: continue

                roi = hsv[y:y+h, x:x+w]
                avg_sat = np.mean(roi[:, :, 1])
                
                if avg_sat > 100:
                    # --- NEW TARGET CALCULATION ---
                    # Offset click to the lower-left chest area
                    target_x = x + int(w * 0.35)
                    target_y = y + int(h * 0.65)
                    
                    tx = max(win_l+10, min(left + target_x, win.right-10))
                    ty = max(win_t+30, min(top + target_y, win.bottom-10))
                    
                    # 1. CLICK
                    robust_attack_click(tx, ty)
                    
                    # 2. DRAW (Green box for monster, small green box for click point)
                    cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    # Draw the specific target area
                    cv2.rectangle(img, (target_x-10, target_y-10), (target_x+10, target_y+10), (0, 255, 0), -1)
                    cv2.putText(img, f"TARGET {int(avg_sat)}", (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                    cv2.imshow("Bot Debug View", img)
                    cv2.waitKey(1)

                    # 3. WAIT & TELEPORT
                    time.sleep(TELEPORT_DELAY)
                    pydirectinput.press(TELEPORT_KEY)
                    
                    last_seen_time = time.time()
                    target_found = True
                    time.sleep(0.3)
                    break

        if not target_found:
            if (time.time() - last_seen_time) > SEARCH_TIMEOUT:
                pydirectinput.press(TELEPORT_KEY)
                last_seen_time = time.time()
            
            cv2.rectangle(img, (bs_left, player_top), (bs_right, player_bottom), (255, 0, 0), 2)
            cv2.imshow("Bot Debug View", img)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

if __name__ == "__main__":
    run_bot()