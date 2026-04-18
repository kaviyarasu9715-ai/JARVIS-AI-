# ╔══════════════════════════════════════════════════════════════════════╗
# ║     PRO MAX ENGLISH EDITION - Windows 11 Voice + Gesture Controller  ║
# ║     English Voice Command System - 100+ Commands Active              ║
# ║     Version 4.1 | Optimized English Engine + Advanced CMD Scripts    ║
# ╚══════════════════════════════════════════════════════════════════════╝

import cv2
import mediapipe as mp
import pyautogui
import math
import numpy as np
import time
import os
import threading
import subprocess
import datetime
import ctypes
import speech_recognition as sr
import webbrowser
from ctypes import cast, POINTER
try:
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    PYCAW_AVAILABLE = True
except ImportError:
    PYCAW_AVAILABLE = False

# ══════════════════════════════════════════════════════
#  PRO MAX CONFIGURATION
# ══════════════════════════════════════════════════════
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0

SMOOTHING = 5
prev_x, prev_y = 0, 0
curr_x, curr_y = 0, 0

# Colors (BGR)
COLOR_GREEN   = (0, 255, 0)
COLOR_CYAN    = (255, 255, 0)
COLOR_YELLOW  = (0, 255, 255)
COLOR_RED     = (0, 0, 255)
COLOR_WHITE   = (255, 255, 255)
COLOR_ORANGE  = (0, 165, 255)
COLOR_PINK    = (203, 192, 255)
COLOR_BLACK   = (0, 0, 0)

# ══════════════════════════════════════════════════════
#  MEDIAPIPE INITIALIZATION
# ══════════════════════════════════════════════════════
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
hands = mp_hands.Hands(
    model_complexity=1,
    min_detection_confidence=0.8,
    min_tracking_confidence=0.8
)

# ══════════════════════════════════════════════════════
#  STATE VARIABLES
# ══════════════════════════════════════════════════════
is_pinching = False
last_action_time = {
    "close": 0, "delete": 0, "double_click": 0, "right_click": 0,
    "vol_up": 0, "vol_down": 0, "desktop": 0, "enter": 0,
    "space": 0, "mute_gesture": 0, "task_view": 0, "lock_screen": 0,
    "switch_window": 0, "zoom": 0
}

voice_status    = "Initializing... | Ready"
is_running      = True
cmd_history     = []

# ══════════════════════════════════════════════════════
#  HELPER: DISTANCE
# ══════════════════════════════════════════════════════
def get_dist(p1, p2):
    return math.hypot(p1.x - p2.x, p1.y - p2.y)

# ══════════════════════════════════════════════════════
#  HUD OVERLAY
# ══════════════════════════════════════════════════════
def draw_hud(img, gesture_text, voice_text):
    h, w = img.shape[:2]

    # Top Header Bar
    cv2.rectangle(img, (0, 0), (w, 75), COLOR_BLACK, -1)
    cv2.putText(img, "PRO MAX ENGLISH CONTROLLER | 100+ COMMANDS",
                (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_GREEN, 2)
    cv2.putText(img, f"GESTURE: {gesture_text}",
                (10, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_YELLOW, 2)
    cv2.putText(img, f"VOICE: {voice_text[:70]}",
                (10, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_CYAN, 1)

    # Bottom Status Bar
    cv2.rectangle(img, (0, h - 30), (w, h), COLOR_BLACK, -1)
    cv2.putText(img, f"LANG: ENGLISH | Gestures Active | Press 'Q' to Quit",
                (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

    # Side command history panel
    if cmd_history:
        panel_x = w - 270
        cv2.rectangle(img, (panel_x, 80), (w, 80 + min(len(cmd_history), 6) * 22 + 10),
                      (20, 20, 20), -1)
        cv2.putText(img, "Recent Commands:", (panel_x + 5, 97),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, COLOR_ORANGE, 1)
        for i, cmd in enumerate(cmd_history[-6:]):
            cv2.putText(img, f"> {cmd[:28]}", (panel_x + 5, 115 + i * 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, COLOR_WHITE, 1)

def log_cmd(cmd):
    cmd_history.append(cmd)
    if len(cmd_history) > 20:
        cmd_history.pop(0)

# ══════════════════════════════════════════════════════
#  OS / FILE UTILITIES
# ══════════════════════════════════════════════════════
def get_desktop_path():
    onedrive_desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
    if os.path.exists(onedrive_desktop):
        return onedrive_desktop
    return os.path.join(os.path.expanduser("~"), "Desktop")

def create_item_on_desktop(item_type, name):
    try:
        desktop_path = get_desktop_path()
        if item_type == "folder":
            os.makedirs(os.path.join(desktop_path, name), exist_ok=True)
        elif item_type == "file":
            ext = "" if "." in name else ".txt"
            with open(os.path.join(desktop_path, f"{name}{ext}"), 'w') as f:
                pass
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def search_and_open(name):
    pyautogui.press('win')
    time.sleep(0.5)
    pyautogui.write(name, interval=0.05)
    time.sleep(1.2)
    pyautogui.press('enter')

def take_screenshot():
    screenshots_path = os.path.join(os.path.expanduser("~"), "Pictures", "Screenshots")
    os.makedirs(screenshots_path, exist_ok=True)
    filename = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    filepath = os.path.join(screenshots_path, filename)
    screenshot = pyautogui.screenshot()
    screenshot.save(filepath)
    return filename

def set_volume_level(level_percent):
    if PYCAW_AVAILABLE:
        try:
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(level_percent / 100.0, None)
        except:
            for _ in range(50): pyautogui.press('volumedown')
            steps = int(level_percent / 2)
            for _ in range(steps): pyautogui.press('volumeup')
    else:
        for _ in range(50): pyautogui.press('volumedown')
        steps = int(level_percent / 2)
        for _ in range(steps): pyautogui.press('volumeup')

# ══════════════════════════════════════════════════════
#  🇺🇸 ENGLISH COMMAND ENGINE - 100+ COMMANDS
# ══════════════════════════════════════════════════════
def handle_english_command(text, recognizer, microphone):
    global voice_status

    # ─────────────────────────────────────────────────
    # 1. SYSTEM POWER 
    # ─────────────────────────────────────────────────
    if any(k in text for k in ["shutdown computer", "turn off computer", "shut down", "power off"]):
        voice_status = "Shutting down..."
        log_cmd("Shutdown")
        time.sleep(2)
        os.system("shutdown /s /t 0")

    elif any(k in text for k in ["restart computer", "reboot computer", "restart pc"]):
        voice_status = "Restarting..."
        log_cmd("Restart")
        time.sleep(1)
        os.system("shutdown /r /t 0")

    elif any(k in text for k in ["sleep mode", "go to sleep", "sleep computer", "put computer to sleep"]):
        voice_status = "Sleeping..."
        log_cmd("Sleep")
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")

    elif any(k in text for k in ["hibernate computer", "hibernate pc"]):
        voice_status = "Hibernating..."
        log_cmd("Hibernate")
        os.system("shutdown /h")

    elif any(k in text for k in ["lock screen", "lock computer", "lock pc"]):
        voice_status = "Screen Locked"
        log_cmd("Lock Screen")
        ctypes.windll.user32.LockWorkStation()

    elif any(k in text for k in ["turn off monitor", "monitor off", "screen off"]):
        voice_status = "Monitor Off"
        log_cmd("Monitor Off")
        pyautogui.hotkey('win', 'x')
        time.sleep(0.3)

    elif any(k in text for k in ["system properties", "system info", "about this pc"]):
        voice_status = "System Properties Opened"
        log_cmd("System Properties")
        os.system("start ms-settings:about")

    # ─────────────────────────────────────────────────
    # 2. WINDOW MANAGEMENT
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["maximize window", "maximize this", "full screen"]):
        pyautogui.hotkey('win', 'up')
        voice_status = "Maximized Window"
        log_cmd("Maximize")

    elif any(k in text for k in ["minimize window", "minimize this", "hide window"]):
        pyautogui.hotkey('win', 'down')
        voice_status = "Minimized Window"
        log_cmd("Minimize")

    elif any(k in text for k in ["close window", "close this", "close application", "exit app"]):
        pyautogui.hotkey('alt', 'f4')
        voice_status = "Window Closed"
        log_cmd("Close Window")

    elif any(k in text for k in ["snap left", "split left", "move left"]):
        pyautogui.hotkey('win', 'left')
        voice_status = "Snapped Left"
        log_cmd("Snap Left")

    elif any(k in text for k in ["snap right", "split right", "move right"]):
        pyautogui.hotkey('win', 'right')
        voice_status = "Snapped Right"
        log_cmd("Snap Right")

    elif any(k in text for k in ["show desktop", "go to desktop", "hide everything"]):
        pyautogui.hotkey('win', 'd')
        voice_status = "Showing Desktop"
        log_cmd("Show Desktop")

    elif any(k in text for k in ["task view", "show all windows", "open windows"]):
        pyautogui.hotkey('win', 'tab')
        voice_status = "Task View Active"
        log_cmd("Task View")

    elif any(k in text for k in ["switch window", "next window", "alt tab"]):
        pyautogui.hotkey('alt', 'tab')
        voice_status = "Window Switched"
        log_cmd("Switch Window")

    elif any(k in text for k in ["new virtual desktop", "create desktop", "new desktop"]):
        pyautogui.hotkey('win', 'ctrl', 'd')
        voice_status = "New Virtual Desktop"
        log_cmd("New Virtual Desktop")

    elif any(k in text for k in ["close virtual desktop", "remove desktop", "delete desktop"]):
        pyautogui.hotkey('win', 'ctrl', 'f4')
        voice_status = "Virtual Desktop Closed"
        log_cmd("Close Virtual Desktop")

    elif any(k in text for k in ["minimize all", "minimize everything"]):
        pyautogui.hotkey('win', 'm')
        voice_status = "All Minimized"
        log_cmd("Minimize All")

    elif any(k in text for k in ["restore all", "bring windows back"]):
        pyautogui.hotkey('win', 'shift', 'm')
        voice_status = "All Restored"
        log_cmd("Restore All")

    # ─────────────────────────────────────────────────
    # 3. APPLICATION LAUNCH
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["open notepad", "start notepad"]):
        os.system("start notepad")
        voice_status = "Notepad Opened"
        log_cmd("Open Notepad")

    elif any(k in text for k in ["open calculator", "start calculator"]):
        os.system("start calc")
        voice_status = "Calculator Opened"
        log_cmd("Open Calculator")

    elif any(k in text for k in ["open file explorer", "open my computer", "open folder", "file explorer"]):
        os.system("start explorer")
        voice_status = "File Explorer Opened"
        log_cmd("File Explorer")

    elif any(k in text for k in ["open task manager", "start task manager"]):
        pyautogui.hotkey('ctrl', 'shift', 'esc')
        voice_status = "Task Manager Opened"
        log_cmd("Task Manager")

    elif any(k in text for k in ["open command prompt", "start cmd", "open cmd"]):
        os.system("start cmd")
        voice_status = "Command Prompt Opened"
        log_cmd("Open CMD")

    elif any(k in text for k in ["open powershell", "start powershell"]):
        os.system("start powershell")
        voice_status = "PowerShell Opened"
        log_cmd("Open PowerShell")

    elif any(k in text for k in ["open settings", "start settings", "windows settings"]):
        os.system("start ms-settings:")
        voice_status = "Settings Opened"
        log_cmd("Open Settings")

    elif any(k in text for k in ["open paint", "start paint", "ms paint"]):
        os.system("start mspaint")
        voice_status = "Paint Opened"
        log_cmd("Open Paint")

    elif any(k in text for k in ["open word", "microsoft word", "start word"]):
        os.system("start winword")
        voice_status = "Word Opened"
        log_cmd("Open Word")

    elif any(k in text for k in ["open excel", "microsoft excel", "start excel"]):
        os.system("start excel")
        voice_status = "Excel Opened"
        log_cmd("Open Excel")

    elif any(k in text for k in ["open control panel", "start control panel"]):
        os.system("start control")
        voice_status = "Control Panel Opened"
        log_cmd("Control Panel")

    elif any(k in text for k in ["open registry editor", "regedit"]):
        os.system("start regedit")
        voice_status = "Registry Editor Opened"
        log_cmd("Registry Editor")

    elif any(k in text for k in ["open services", "services manager"]):
        os.system("start services.msc")
        voice_status = "Services Opened"
        log_cmd("Services")

    elif any(k in text for k in ["open vs code", "visual studio code"]):
        search_and_open("visual studio code")
        voice_status = "VS Code Opening..."
        log_cmd("VS Code")

    elif any(k in text for k in ["open microsoft store", "open app store"]):
        os.system("start ms-windows-store:")
        voice_status = "Microsoft Store Opened"
        log_cmd("Microsoft Store")

    elif any(k in text for k in ["open onenote", "start onenote"]):
        search_and_open("onenote")
        voice_status = "OneNote Opening..."
        log_cmd("OneNote")

    elif any(k in text for k in ["open snipping tool", "start snipping tool"]):
        os.system("start snippingtool")
        voice_status = "Snipping Tool Opened"
        log_cmd("Snipping Tool")

    elif any(k in text for k in ["windows security", "open defender", "open antivirus"]):
        os.system("start windowsdefender:")
        voice_status = "Windows Security Opened"
        log_cmd("Windows Security")

    elif any(k in text for k in ["open bitlocker", "bitlocker settings"]):
        os.system("start ms-settings:deviceencryption")
        voice_status = "BitLocker Settings Opened"
        log_cmd("BitLocker")

    # ─────────────────────────────────────────────────
    # 4. BROWSER CONTROL
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["open youtube", "go to youtube"]):
        webbrowser.open("https://www.youtube.com")
        voice_status = "YouTube Opened"
        log_cmd("Open YouTube")

    elif any(k in text for k in ["open google", "go to google"]):
        webbrowser.open("https://www.google.com")
        voice_status = "Google Opened"
        log_cmd("Open Google")

    elif any(k in text for k in ["search google for", "search for", "google search"]):
        query = text
        for k in ["search google for", "search for", "google search", "search google"]:
            query = query.replace(k, "").strip()
        if query:
            webbrowser.open(f"https://www.google.com/search?q={query}")
            voice_status = f"Searching: {query}"
            log_cmd(f"Search: {query}")

    elif any(k in text for k in ["open whatsapp", "whatsapp web"]):
        webbrowser.open("https://web.whatsapp.com")
        voice_status = "WhatsApp Web Opened"
        log_cmd("Open WhatsApp")

    elif any(k in text for k in ["open gmail", "check my mail"]):
        webbrowser.open("https://mail.google.com")
        voice_status = "Gmail Opened"
        log_cmd("Open Gmail")

    elif any(k in text for k in ["open twitter", "open x"]):
        webbrowser.open("https://www.x.com")
        voice_status = "Twitter/X Opened"
        log_cmd("Open Twitter")

    elif any(k in text for k in ["open facebook"]):
        webbrowser.open("https://www.facebook.com")
        voice_status = "Facebook Opened"
        log_cmd("Open Facebook")

    elif any(k in text for k in ["open instagram"]):
        webbrowser.open("https://www.instagram.com")
        voice_status = "Instagram Opened"
        log_cmd("Open Instagram")

    elif any(k in text for k in ["open netflix", "watch netflix"]):
        webbrowser.open("https://www.netflix.com")
        voice_status = "Netflix Opened"
        log_cmd("Open Netflix")

    elif any(k in text for k in ["open github", "go to github"]):
        webbrowser.open("https://www.github.com")
        voice_status = "GitHub Opened"
        log_cmd("Open GitHub")

    elif any(k in text for k in ["new tab", "open new tab"]):
        pyautogui.hotkey('ctrl', 't')
        voice_status = "New Tab Opened"
        log_cmd("New Tab")

    elif any(k in text for k in ["close tab", "close current tab"]):
        pyautogui.hotkey('ctrl', 'w')
        voice_status = "Tab Closed"
        log_cmd("Close Tab")

    elif any(k in text for k in ["new window", "open new browser window"]):
        pyautogui.hotkey('ctrl', 'n')
        voice_status = "New Window Opened"
        log_cmd("New Window")

    elif any(k in text for k in ["incognito mode", "private window", "open incognito"]):
        pyautogui.hotkey('ctrl', 'shift', 'n')
        voice_status = "Incognito Window Opened"
        log_cmd("Incognito")

    elif any(k in text for k in ["reopen tab", "restore closed tab"]):
        pyautogui.hotkey('ctrl', 'shift', 't')
        voice_status = "Tab Restored"
        log_cmd("Reopen Tab")

    elif any(k in text for k in ["refresh page", "reload page", "hit f5"]):
        pyautogui.press('f5')
        voice_status = "Page Refreshed"
        log_cmd("Refresh")

    elif any(k in text for k in ["go to home page", "home page"]):
        pyautogui.press('alt+home')
        voice_status = "Home Page"
        log_cmd("Home Page")

    elif any(k in text for k in ["bookmark this page", "add bookmark"]):
        pyautogui.hotkey('ctrl', 'd')
        voice_status = "Page Bookmarked"
        log_cmd("Bookmark")

    elif any(k in text for k in ["select address bar", "go to url bar"]):
        pyautogui.hotkey('ctrl', 'l')
        voice_status = "Address Bar Selected"
        log_cmd("Address Bar")

    elif any(k in text for k in ["open downloads", "show downloads"]):
        pyautogui.hotkey('ctrl', 'j')
        voice_status = "Downloads Opened"
        log_cmd("Downloads")

    elif any(k in text for k in ["open history", "browser history"]):
        pyautogui.hotkey('ctrl', 'h')
        voice_status = "Browser History"
        log_cmd("History")

    # ─────────────────────────────────────────────────
    # 5. MEDIA CONTROL
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["volume up", "increase volume", "louder"]):
        for _ in range(5): pyautogui.press('volumeup')
        voice_status = "Volume Increased"
        log_cmd("Volume Up")

    elif any(k in text for k in ["volume down", "decrease volume", "quieter"]):
        for _ in range(5): pyautogui.press('volumedown')
        voice_status = "Volume Decreased"
        log_cmd("Volume Down")

    elif any(k in text for k in ["mute volume", "mute audio", "silence"]):
        pyautogui.press('volumemute')
        voice_status = "Audio Muted"
        log_cmd("Mute")

    elif any(k in text for k in ["volume max", "maximum volume", "full volume"]):
        for _ in range(50): pyautogui.press('volumeup')
        voice_status = "Volume at Max"
        log_cmd("Volume Max")

    elif any(k in text for k in ["volume 50 percent", "half volume", "volume fifty"]):
        set_volume_level(50)
        voice_status = "Volume at 50%"
        log_cmd("Volume 50%")

    elif any(k in text for k in ["volume 25 percent", "quarter volume", "low volume"]):
        set_volume_level(25)
        voice_status = "Volume at 25%"
        log_cmd("Volume 25%")

    elif any(k in text for k in ["volume 75 percent", "volume seventy five"]):
        set_volume_level(75)
        voice_status = "Volume at 75%"
        log_cmd("Volume 75%")

    elif any(k in text for k in ["play media", "pause media", "play video", "pause video", "play song", "pause song"]):
        pyautogui.press('playpause')
        voice_status = "Play/Pause Toggled"
        log_cmd("Play/Pause")

    elif any(k in text for k in ["next track", "next song", "next video", "skip forward"]):
        pyautogui.press('nexttrack')
        voice_status = "Skipped to Next Track"
        log_cmd("Next Track")

    elif any(k in text for k in ["previous track", "previous song", "previous video", "go back song"]):
        pyautogui.press('prevtrack')
        voice_status = "Returned to Previous Track"
        log_cmd("Previous Track")

    # ─────────────────────────────────────────────────
    # 6. FILE & FOLDER OPERATIONS
    # ─────────────────────────────────────────────────
    elif any(text.startswith(k) for k in ["create folder ", "make folder "]):
        name = text.replace("create folder", "").replace("make folder", "").replace("named", "").replace("called", "").strip()
        if name:
            create_item_on_desktop("folder", name)
            voice_status = f"Folder Created: {name}"
            log_cmd(f"Create Folder: {name}")

    elif any(text.startswith(k) for k in ["create file ", "make file "]):
        name = text.replace("create file", "").replace("make file", "").replace("named", "").replace("called", "").strip()
        if name:
            create_item_on_desktop("file", name)
            voice_status = f"File Created: {name}"
            log_cmd(f"Create File: {name}")

    elif any(text.startswith(k) for k in ["open file ", "launch file "]):
        name = text.replace("open file", "").replace("launch file", "").strip()
        if name:
            search_and_open(name)
            voice_status = f"Opening File: {name}"
            log_cmd(f"Open: {name}")

    elif any(k in text for k in ["save file", "save this", "save document"]):
        pyautogui.hotkey('ctrl', 's')
        voice_status = "File Saved"
        log_cmd("Save")

    elif any(k in text for k in ["save as", "save file as"]):
        pyautogui.hotkey('ctrl', 'shift', 's')
        voice_status = "Save As Dialog Opened"
        log_cmd("Save As")

    elif any(k in text for k in ["print file", "print document", "print this"]):
        pyautogui.hotkey('ctrl', 'p')
        voice_status = "Print Dialog Opened"
        log_cmd("Print")

    elif any(k in text for k in ["delete file", "delete this", "trash file"]):
        pyautogui.press('delete')
        voice_status = "File Sent to Trash"
        log_cmd("Delete")

    elif any(k in text for k in ["permanent delete", "shift delete", "delete permanently"]):
        pyautogui.hotkey('shift', 'delete')
        voice_status = "File Permanently Deleted"
        log_cmd("Permanent Delete")

    elif any(k in text for k in ["rename file", "rename this", "change name"]):
        pyautogui.press('f2')
        voice_status = "Rename Mode Active"
        log_cmd("Rename")

    elif any(k in text for k in ["new document", "create new document"]):
        pyautogui.hotkey('ctrl', 'n')
        voice_status = "New Document Created"
        log_cmd("New Document")

    # ─────────────────────────────────────────────────
    # 7. CLIPBOARD ACTIONS
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["copy that", "copy this", "copy text", "copy item"]):
        pyautogui.hotkey('ctrl', 'c')
        voice_status = "Copied to Clipboard"
        log_cmd("Copy")

    elif any(k in text for k in ["paste that", "paste here", "paste text"]):
        pyautogui.hotkey('ctrl', 'v')
        voice_status = "Pasted from Clipboard"
        log_cmd("Paste")

    elif any(k in text for k in ["cut that", "cut this", "cut text"]):
        pyautogui.hotkey('ctrl', 'x')
        voice_status = "Cut to Clipboard"
        log_cmd("Cut")

    elif any(k in text for k in ["select all", "highlight everything"]):
        pyautogui.hotkey('ctrl', 'a')
        voice_status = "All Selected"
        log_cmd("Select All")

    elif any(k in text for k in ["undo action", "undo that", "control z"]):
        pyautogui.hotkey('ctrl', 'z')
        voice_status = "Action Undone"
        log_cmd("Undo")

    elif any(k in text for k in ["redo action", "redo that", "control y"]):
        pyautogui.hotkey('ctrl', 'y')
        voice_status = "Action Redone"
        log_cmd("Redo")

    elif any(k in text for k in ["find and replace", "search and replace"]):
        pyautogui.hotkey('ctrl', 'h')
        voice_status = "Find & Replace Opened"
        log_cmd("Find & Replace")

    elif any(k in text for k in ["find in file", "search file", "find text"]):
        pyautogui.hotkey('ctrl', 'f')
        voice_status = "Find Dialog Opened"
        log_cmd("Find")

    # ─────────────────────────────────────────────────
    # 8. NAVIGATION
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["scroll up", "move up"]):
        pyautogui.scroll(800)
        voice_status = "Scrolled Up"
        log_cmd("Scroll Up")

    elif any(k in text for k in ["scroll down", "move down"]):
        pyautogui.scroll(-800)
        voice_status = "Scrolled Down"
        log_cmd("Scroll Down")

    elif any(k in text for k in ["scroll to top", "go to top", "page top"]):
        pyautogui.hotkey('ctrl', 'home')
        voice_status = "Moved to Top"
        log_cmd("Scroll Top")

    elif any(k in text for k in ["scroll to bottom", "go to bottom", "page bottom"]):
        pyautogui.hotkey('ctrl', 'end')
        voice_status = "Moved to Bottom"
        log_cmd("Scroll Bottom")

    elif any(k in text for k in ["go back", "navigate back", "previous page"]):
        pyautogui.hotkey('alt', 'left')
        voice_status = "Navigated Back"
        log_cmd("Go Back")

    elif any(k in text for k in ["go forward", "navigate forward", "next page"]):
        pyautogui.hotkey('alt', 'right')
        voice_status = "Navigated Forward"
        log_cmd("Go Forward")

    elif any(k in text for k in ["page down"]):
        pyautogui.press('pagedown')
        voice_status = "Page Down Pressed"
        log_cmd("Page Down")

    elif any(k in text for k in ["page up"]):
        pyautogui.press('pageup')
        voice_status = "Page Up Pressed"
        log_cmd("Page Up")

    elif any(k in text for k in ["line start", "start of line", "home key"]):
        pyautogui.press('home')
        voice_status = "Moved to Line Start"
        log_cmd("Line Start")

    elif any(k in text for k in ["line end", "end of line", "end key"]):
        pyautogui.press('end')
        voice_status = "Moved to Line End"
        log_cmd("Line End")

    # ─────────────────────────────────────────────────
    # 9. KEYBOARD SHORTCUTS
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["press enter", "hit enter"]):
        pyautogui.press('enter')
        voice_status = "Enter Pressed"
        log_cmd("Press Enter")

    elif any(k in text for k in ["press escape", "hit escape", "escape key"]):
        pyautogui.press('escape')
        voice_status = "Escape Pressed"
        log_cmd("Press Escape")

    elif any(k in text for k in ["press tab", "hit tab"]):
        pyautogui.press('tab')
        voice_status = "Tab Pressed"
        log_cmd("Press Tab")

    elif any(k in text for k in ["press backspace", "hit backspace", "delete backward"]):
        pyautogui.press('backspace')
        voice_status = "Backspace Pressed"
        log_cmd("Press Backspace")

    elif any(k in text for k in ["press delete", "hit delete", "delete forward"]):
        pyautogui.press('delete')
        voice_status = "Delete Key Pressed"
        log_cmd("Press Delete")

    elif any(k in text for k in ["control alt delete", "ctrl alt del"]):
        pyautogui.hotkey('ctrl', 'alt', 'delete')
        voice_status = "Ctrl+Alt+Del Triggered"
        log_cmd("Ctrl+Alt+Del")

    elif any(k in text for k in ["focus taskbar", "select taskbar"]):
        pyautogui.hotkey('win', 'b')
        voice_status = "Taskbar Focused"
        log_cmd("Taskbar Focus")

    elif any(k in text for k in ["open run dialog", "run dialog", "windows run"]):
        pyautogui.hotkey('win', 'r')
        voice_status = "Run Dialog Opened"
        log_cmd("Run Dialog")

    elif any(k in text for k in ["take screenshot", "capture screen", "print screen"]):
        fname = take_screenshot()
        voice_status = f"Screenshot Saved: {fname}"
        log_cmd("Take Screenshot")

    elif any(k in text for k in ["screen snip", "take a snip", "snip screen"]):
        pyautogui.hotkey('win', 'shift', 's')
        voice_status = "Screen Snip Tool Active"
        log_cmd("Screen Snip")

    elif any(k in text for k in ["open notification center", "view notifications"]):
        pyautogui.hotkey('win', 'n')
        voice_status = "Notification Center Opened"
        log_cmd("Notification Center")

    elif any(k in text for k in ["quick settings", "open quick settings"]):
        pyautogui.hotkey('win', 'a')
        voice_status = "Quick Settings Opened"
        log_cmd("Quick Settings")

    elif any(k in text for k in ["emoji keyboard", "open emojis"]):
        pyautogui.hotkey('win', '.')
        voice_status = "Emoji Keyboard Opened"
        log_cmd("Emoji Keyboard")

    elif any(k in text for k in ["clipboard history", "show clipboard"]):
        pyautogui.hotkey('win', 'v')
        voice_status = "Clipboard History Opened"
        log_cmd("Clipboard History")

    elif any(k in text for k in ["zoom in", "magnify in"]):
        pyautogui.hotkey('ctrl', '+')
        voice_status = "Zoomed In"
        log_cmd("Zoom In")

    elif any(k in text for k in ["zoom out", "magnify out"]):
        pyautogui.hotkey('ctrl', '-')
        voice_status = "Zoomed Out"
        log_cmd("Zoom Out")

    elif any(k in text for k in ["reset zoom", "normal zoom", "default zoom"]):
        pyautogui.hotkey('ctrl', '0')
        voice_status = "Zoom Reset to Normal"
        log_cmd("Reset Zoom")

    # ─────────────────────────────────────────────────
    # 10. SYSTEM SETTINGS
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["wifi settings", "network settings"]):
        os.system("start ms-settings:network-wifi")
        voice_status = "WiFi Settings Opened"
        log_cmd("WiFi Settings")

    elif any(k in text for k in ["bluetooth settings", "open bluetooth"]):
        os.system("start ms-settings:bluetooth")
        voice_status = "Bluetooth Settings Opened"
        log_cmd("Bluetooth Settings")

    elif any(k in text for k in ["display settings", "screen settings"]):
        os.system("start ms-settings:display")
        voice_status = "Display Settings Opened"
        log_cmd("Display Settings")

    elif any(k in text for k in ["sound settings", "audio settings"]):
        os.system("start ms-settings:sound")
        voice_status = "Sound Settings Opened"
        log_cmd("Sound Settings")

    elif any(k in text for k in ["battery settings", "power settings"]):
        os.system("start ms-settings:batterysaver")
        voice_status = "Battery Settings Opened"
        log_cmd("Battery Settings")

    elif any(k in text for k in ["windows update", "check for updates"]):
        os.system("start ms-settings:windowsupdate")
        voice_status = "Windows Update Opened"
        log_cmd("Windows Update")

    elif any(k in text for k in ["privacy settings", "security settings"]):
        os.system("start ms-settings:privacy")
        voice_status = "Privacy Settings Opened"
        log_cmd("Privacy Settings")

    elif any(k in text for k in ["printer settings", "devices and printers"]):
        os.system("start ms-settings:printers")
        voice_status = "Printer Settings Opened"
        log_cmd("Printer Settings")

    elif any(k in text for k in ["mouse settings", "touchpad settings"]):
        os.system("start ms-settings:mousetouchpad")
        voice_status = "Mouse Settings Opened"
        log_cmd("Mouse Settings")

    elif any(k in text for k in ["keyboard settings"]):
        os.system("start ms-settings:keyboard")
        voice_status = "Keyboard Settings Opened"
        log_cmd("Keyboard Settings")

    elif any(k in text for k in ["dark mode", "night mode", "change color theme"]):
        os.system("start ms-settings:personalization-colors")
        voice_status = "Color/Theme Settings Opened"
        log_cmd("Dark Mode Settings")

    elif any(k in text for k in ["language settings", "input language"]):
        os.system("start ms-settings:regionlanguage")
        voice_status = "Language Settings Opened"
        log_cmd("Language Settings")

    # ─────────────────────────────────────────────────
    # 11. TEXT DICTATION
    # ─────────────────────────────────────────────────
    elif any(text.startswith(k) for k in ["type ", "write ", "dictate "]):
        for prefix in ["type ", "write ", "dictate "]:
            if text.startswith(prefix):
                phrase = text[len(prefix):].strip()
                break
        if phrase:
            pyautogui.write(phrase + " ", interval=0.01)
            voice_status = f"Typed: {phrase[:30]}"
            log_cmd(f"Type: {phrase[:20]}")

    elif any(k in text for k in ["new line", "next line"]):
        pyautogui.press('enter')
        voice_status = "Inserted New Line"
        log_cmd("New Line")

    elif any(k in text for k in ["space bar", "hit space"]):
        pyautogui.press('space')
        voice_status = "Space Bar Pressed"
        log_cmd("Space")

    # ─────────────────────────────────────────────────
    # 12. SMART QUERIES
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["what time is it", "current time", "time now"]):
        now = datetime.datetime.now().strftime("%I:%M %p")
        voice_status = f"Time: {now}"
        log_cmd(f"Time: {now}")
        print(f"🕐 Current Time: {now}")

    elif any(k in text for k in ["what is the date", "today's date", "date today"]):
        today = datetime.datetime.now().strftime("%d %B %Y")
        voice_status = f"Date: {today}"
        log_cmd(f"Date: {today}")
        print(f"📅 Today: {today}")

    elif any(k in text for k in ["computer name", "pc name", "system name"]):
        name = os.environ.get('COMPUTERNAME', 'Unknown')
        voice_status = f"PC Name: {name}"
        log_cmd(f"PC Name: {name}")
        print(f"💻 Computer Name: {name}")

    elif any(k in text for k in ["username", "user name", "who am i"]):
        user = os.environ.get('USERNAME', 'Unknown')
        voice_status = f"User: {user}"
        log_cmd(f"User: {user}")
        print(f"👤 Username: {user}")

    elif any(k in text for k in ["my ip address", "what is my ip"]):
        import socket
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except:
            ip = "Unknown"
        voice_status = f"IP: {ip}"
        log_cmd(f"IP: {ip}")
        print(f"🌐 IP Address: {ip}")

    # ─────────────────────────────────────────────────
    # 13. ACCESSIBILITY
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["open magnifier", "zoom glass", "start magnifier"]):
        os.system("start magnify")
        voice_status = "Magnifier Opened"
        log_cmd("Open Magnifier")

    elif any(k in text for k in ["on screen keyboard", "virtual keyboard"]):
        os.system("start osk")
        voice_status = "On-Screen Keyboard Opened"
        log_cmd("On-Screen Keyboard")

    elif any(k in text for k in ["start narrator", "screen reader"]):
        os.system("start narrator")
        voice_status = "Narrator Started"
        log_cmd("Narrator")

    elif any(k in text for k in ["high contrast", "toggle high contrast"]):
        pyautogui.hotkey('alt', 'shift', 'printscreen')
        voice_status = "High Contrast Toggled"
        log_cmd("High Contrast")

    # ─────────────────────────────────────────────────
    # 14. ADVANCED / MOUSE ACTIONS
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["left click", "click mouse", "click that"]):
        pyautogui.click()
        voice_status = "Left Click Performed"
        log_cmd("Left Click")

    elif any(k in text for k in ["right click", "context menu"]):
        pyautogui.rightClick()
        voice_status = "Right Click Performed"
        log_cmd("Right Click")

    elif any(k in text for k in ["double click"]):
        pyautogui.doubleClick()
        voice_status = "Double Click Performed"
        log_cmd("Double Click")

    elif any(k in text for k in ["center cursor", "center mouse"]):
        pyautogui.moveTo(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        voice_status = "Cursor Centered"
        log_cmd("Center Cursor")

    elif any(k in text for k in ["disk cleanup", "clean my disk", "free up space"]):
        os.system("start cleanmgr")
        voice_status = "Disk Cleanup Opened"
        log_cmd("Disk Cleanup")

    elif any(k in text for k in ["device manager", "hardware manager"]):
        os.system("start devmgmt.msc")
        voice_status = "Device Manager Opened"
        log_cmd("Device Manager")

    elif any(k in text for k in ["group policy", "policy editor", "gpedit"]):
        os.system("start gpedit.msc")
        voice_status = "Group Policy Editor Opened"
        log_cmd("Group Policy")

    elif any(k in text for k in ["event viewer", "system logs"]):
        os.system("start eventvwr")
        voice_status = "Event Viewer Opened"
        log_cmd("Event Viewer")

    elif any(k in text for k in ["change wallpaper", "desktop background"]):
        os.system("start ms-settings:personalization-background")
        voice_status = "Wallpaper Settings Opened"
        log_cmd("Change Wallpaper")

    elif any(k in text for k in ["focus mode", "do not disturb", "focus assist"]):
        pyautogui.hotkey('win', 'n')
        voice_status = "Focus Mode Panel Opened"
        log_cmd("Focus Mode")

    # ─────────────────────────────────────────────────
    # 15. NEW PRO COMMANDS
    # ─────────────────────────────────────────────────
    elif any(k in text for k in ["activate f code", "activate fcode"]):
        voice_status = "Activating f Code..."
        log_cmd("Activate f Code")
        os.system('start cmd /k "color 2 & curl ascii.live/can-you-hear-me"')
   
    elif any(k in text for k in ["activate weather", "activate weather"]):
        voice_status = "Activating weather..."
        log_cmd("Activate weather")
        os.system('start cmd /k "curl wttr.in"')

    elif any(k in text for k in ["activate earth"]):
        voice_status = "Activating Earth..."
        log_cmd("Activate Earth")
        os.system('start cmd /k "color 2 & curl ascii.live/earth"')

    elif any(k in text for k in ["activate d"]):
        voice_status = "Activating D..."
        log_cmd("Activate D")
        os.system('start cmd /k "color 2 & c: & dir/s"')

    # ─────────────────────────────────────────────────
    # APP FALLBACK
    # ─────────────────────────────────────────────────
    elif text.startswith("open ") and "notepad" not in text:
        name = text.replace("open ", "").strip()
        if name:
            voice_status = f"Opening: {name}..."
            search_and_open(name)
            log_cmd(f"Open: {name}")

    else:
        voice_status = f"Unknown Command: {text[:45]}"

# ══════════════════════════════════════════════════════
#  VOICE RECOGNITION THREAD (ENGLISH ENGINE)
# ══════════════════════════════════════════════════════
def voice_worker():
    global voice_status, is_running
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.dynamic_energy_threshold = True

    print("\n🎤 English Voice Engine Starting...")
    print("=" * 60)
    print("100+ English Commands Loaded | Voice System Ready")
    print("=" * 60)

    try:
        microphone = sr.Microphone()
        with microphone as source:
            print("⚙️  Calibrating microphone...")
            recognizer.adjust_for_ambient_noise(source, duration=1.5)
            print("✅ Microphone Ready")
    except Exception as e:
        voice_status = "Mic Error! Check permissions."
        print(f"❌ Mic Error: {e}")
        return

    while is_running:
        try:
            with microphone as source:
                voice_status = "Listening..."
                audio = recognizer.listen(source, timeout=3, phrase_time_limit=6)

            voice_status = "Processing..."

            text = None
            try:
                text = recognizer.recognize_google(audio, language='en-US').lower()
                print(f"🗣️  Recognized: {text}")
            except sr.UnknownValueError:
                voice_status = "Listening..."
                continue
            except Exception as e:
                print(f"Voice API Error: {e}")
                continue

            if text:
                handle_english_command(text, recognizer, microphone)

        except sr.WaitTimeoutError:
            voice_status = "Listening..."
        except sr.RequestError:
            voice_status = "Network Error!"
        except Exception as e:
            print(f"Unexpected Voice Error: {e}")

# ══════════════════════════════════════════════════════
#  START VOICE THREAD
# ══════════════════════════════════════════════════════
voice_thread = threading.Thread(target=voice_worker, daemon=True)
voice_thread.start()

# ══════════════════════════════════════════════════════
#  MAIN CAMERA / GESTURE LOOP
# ══════════════════════════════════════════════════════
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

print("\n✋ Hand Gesture Engine Active")
print("Press 'Q' on the video window to quit\n")

while cap.isOpened():
    success, image = cap.read()
    if not success:
        continue

    image = cv2.flip(image, 1)
    h, w, _ = image.shape
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_image)

    current_gesture = "IDLE"

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_drawing.draw_landmarks(
                image, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                mp_drawing_styles.get_default_hand_landmarks_style(),
                mp_drawing_styles.get_default_hand_connections_style())

            lm = hand_landmarks.landmark

            # ── PRECISION CURSOR MOVEMENT ──
            target_x = np.interp(lm[8].x, [0.15, 0.85], [0, SCREEN_WIDTH])
            target_y = np.interp(lm[8].y, [0.15, 0.85], [0, SCREEN_HEIGHT])

            curr_x = prev_x + (target_x - prev_x) / SMOOTHING
            curr_y = prev_y + (target_y - prev_y) / SMOOTHING
            pyautogui.moveTo(curr_x, curr_y)
            prev_x, prev_y = curr_x, curr_y

            # Hand scale reference
            hand_scale = get_dist(lm[0], lm[9])

            # Finger states
            thumb_out     = abs(lm[4].x - lm[2].x) > (hand_scale * 0.4)
            index_up      = lm[8].y < lm[6].y
            middle_up     = lm[12].y < lm[10].y
            ring_up       = lm[16].y < lm[14].y
            ring_down     = not ring_up
            pinky_up      = lm[20].y < lm[18].y
            pinky_down    = not pinky_up

            # ── A. PINCH → Click / Drag ──
            pinch_dist = get_dist(lm[4], lm[8])
            if pinch_dist < (hand_scale * 0.3) and not middle_up:
                current_gesture = "CLICK/DRAG"
                if not is_pinching:
                    pyautogui.mouseDown()
                    is_pinching = True
            else:
                if is_pinching:
                    pyautogui.mouseUp()
                    is_pinching = False

            # ── B. MIDDLE PINCH → Right Click ──
            mid_pinch_dist = get_dist(lm[4], lm[12])
            if mid_pinch_dist < (hand_scale * 0.3) and not index_up:
                current_gesture = "RIGHT CLICK"
                if time.time() - last_action_time["right_click"] > 1.0:
                    pyautogui.rightClick()
                    last_action_time["right_click"] = time.time()

            # ── C. PEACE SIGN (separated) → Double Click ──
            if (index_up and middle_up and ring_down and pinky_down
                    and get_dist(lm[8], lm[12]) > (hand_scale * 0.3)):
                current_gesture = "DOUBLE CLICK"
                if time.time() - last_action_time["double_click"] > 1.0:
                    pyautogui.doubleClick()
                    last_action_time["double_click"] = time.time()

            # ── D. TWO FINGERS TOGETHER → Scroll ──
            if (index_up and middle_up and ring_down and pinky_down
                    and get_dist(lm[8], lm[12]) < (hand_scale * 0.3)):
                current_gesture = "SCROLLING"
                pyautogui.scroll(30 if target_y < (SCREEN_HEIGHT / 2) else -30)

            # ── E. L-SHAPE → Delete ──
            if thumb_out and index_up and ring_down and pinky_down and not middle_up:
                current_gesture = "DELETE"
                if time.time() - last_action_time["delete"] > 2:
                    pyautogui.press('delete')
                    last_action_time["delete"] = time.time()

            # ── F. FIST → Close App (Alt+F4) ──
            if all(get_dist(lm[i], lm[0]) < hand_scale * 1.2 for i in [8, 12, 16, 20]):
                current_gesture = "CLOSE APP"
                if time.time() - last_action_time["close"] > 2.0:
                    pyautogui.hotkey('alt', 'f4')
                    last_action_time["close"] = time.time()

            # ── G. V-SHAPE (wide) → Volume Up ──
            if (index_up and middle_up and not thumb_out
                    and get_dist(lm[8], lm[12]) > (hand_scale * 0.6)):
                current_gesture = "VOLUME UP"
                if time.time() - last_action_time["vol_up"] > 0.3:
                    pyautogui.press('volumeup')
                    last_action_time["vol_up"] = time.time()

            # ── H. SHAKA → Volume Down ──
            if thumb_out and pinky_up and not index_up and not middle_up and ring_down:
                current_gesture = "VOLUME DOWN"
                if time.time() - last_action_time["vol_down"] > 0.3:
                    pyautogui.press('volumedown')
                    last_action_time["vol_down"] = time.time()

            # ── I. SPIDERMAN → Show Desktop ──
            if thumb_out and index_up and pinky_up and not middle_up and ring_down:
                current_gesture = "SHOW DESKTOP"
                if time.time() - last_action_time["desktop"] > 2:
                    pyautogui.hotkey('win', 'd')
                    last_action_time["desktop"] = time.time()

            # ── J. OK SIGN → Enter ──
            if get_dist(lm[4], lm[8]) < (hand_scale * 0.2) and middle_up and ring_up and pinky_up:
                current_gesture = "PRESS ENTER"
                if time.time() - last_action_time["enter"] > 1.5:
                    pyautogui.press('enter')
                    last_action_time["enter"] = time.time()

            # ── K. THUMBS UP → Play/Pause ──
            thumb_pointing_up = lm[4].y < lm[3].y < lm[2].y
            if thumb_pointing_up and not index_up and not middle_up and ring_down and pinky_down:
                current_gesture = "PLAY/PAUSE"
                if time.time() - last_action_time["space"] > 1.5:
                    pyautogui.press('space')
                    last_action_time["space"] = time.time()

            # ── L. THUMBS DOWN → Mute ──
            thumb_pointing_down = lm[4].y > lm[3].y > lm[2].y
            if thumb_pointing_down and not index_up and not middle_up and ring_down and pinky_down:
                current_gesture = "MUTE AUDIO"
                if time.time() - last_action_time["mute_gesture"] > 1.5:
                    pyautogui.press('volumemute')
                    last_action_time["mute_gesture"] = time.time()

            # ── M. THREE FINGERS → Task View ──
            if index_up and middle_up and ring_up and pinky_down and not thumb_out:
                current_gesture = "TASK VIEW"
                if time.time() - last_action_time["task_view"] > 2.0:
                    pyautogui.hotkey('win', 'tab')
                    last_action_time["task_view"] = time.time()

            # ── N. ROCK ON → Lock Screen ──
          

            # ── O. PINKY ONLY → Switch Window ──
            if pinky_up and not index_up and not middle_up and ring_down and not thumb_out:
                current_gesture = "SWITCH WINDOW"
                if time.time() - last_action_time["switch_window"] > 2.0:
                    pyautogui.hotkey('alt', 'tab')
                    last_action_time["switch_window"] = time.time()

            # ── P. GUN SIGN → Zoom In ──
            if thumb_out and index_up and not middle_up and ring_down and pinky_down:
                current_gesture = "ZOOM IN"
                if time.time() - last_action_time["zoom"] > 0.5:
                    pyautogui.hotkey('ctrl', '+')
                    last_action_time["zoom"] = time.time()

    draw_hud(image, current_gesture, voice_status)
    cv2.imshow('PRO MAX English Controller', image)

    if cv2.waitKey(5) & 0xFF == ord('q'):
        is_running = False
        break

cap.release()
cv2.destroyAllWindows()
print("\n👋 PRO MAX English Controller Stopped")