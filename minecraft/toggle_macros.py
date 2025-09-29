import time
import keyboard
import pyautogui
import threading
import ctypes
from ctypes import wintypes


# Windows API functions for detecting active window
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

def get_active_window_title():
    """Get the title of the currently active window"""
    hwnd = user32.GetForegroundWindow()
    length = user32.GetWindowTextLengthW(hwnd)
    buff = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buff, length + 1)
    return buff.value

def is_minecraft_active():
    """Check if Minecraft is the active window"""
    window_title = get_active_window_title().lower()
    # Common Minecraft window titles
    minecraft_indicators = [
        'minecraft',
        'java edition',
        'bedrock',
        'forge',
        'fabric',
        'optifine',
        'lunar client',
        'badlion',
        'feather'
    ]
    return any(indicator in window_title for indicator in minecraft_indicators)


KEY_LEFT = 'left'
KEY_RIGHT = 'right'
KEY_UP = 'up'
KEY_DOWN = 'down'
KEY_CAPSLOCK = 'caps lock'
KEY_PAGEUP = 'page up'
KEY_PAGEDOWN = 'page down'
ALLOWED_KEYS = {k.lower() for k in [KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_CAPSLOCK, KEY_PAGEUP, KEY_PAGEDOWN]}
WASD_KEYS = {'w', 'a', 's', 'd'}


key_map = {
    KEY_UP: 'w',
    KEY_LEFT: 'a',
    KEY_DOWN: 's',
    KEY_RIGHT: 'd'
}

key_events = {k: threading.Event() for k in key_map}
key_events[KEY_CAPSLOCK] = threading.Event()

# Thread-safe locks for each toggle
key_locks = {k: threading.Lock() for k in key_map}
key_locks[KEY_CAPSLOCK] = threading.Lock()


def hold_left_click():
    pyautogui.mouseDown(button='left')
    ev = key_events[KEY_CAPSLOCK]
    try:
        while ev.is_set():
            time.sleep(0.01)
    finally:
        # Ensure mouse is always released, even if exception occurs
        pyautogui.mouseUp(button='left')


def hold_key(event, key):
    keyboard.press(key)
    try:
        while event.is_set():
            time.sleep(0.01)
    finally:
        # Ensure key is always released, even if exception occurs
        keyboard.release(key)


def toggle_click(e):
    if not is_minecraft_active():
        return
    with key_locks[KEY_CAPSLOCK]:  # Thread-safe toggle
        ev = key_events[KEY_CAPSLOCK]
        if not ev.is_set():
            ev.set()
            threading.Thread(target=hold_left_click, daemon=True).start()
        else:
            ev.clear()


def toggle_key_hold(direction):
    def handler(e):
        if not is_minecraft_active():
            return
        with key_locks[direction]:  # Thread-safe toggle
            # Only release other arrow key events, not caps lock
            for dir2 in key_map:
                if dir2 != direction:
                    key_events[dir2].clear()
            ev = key_events[direction]
            key = key_map[direction]
            if not ev.is_set():
                ev.set()
                threading.Thread(target=hold_key, args=(ev, key), daemon=True).start()
            else:
                ev.clear()
    return handler


# AI Generated
# Use Windows SendInput for raw mouse movement (works in games)
def move_mouse_raw(dx, dy):
    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", ctypes.c_long),
            ("dy", ctypes.c_long),
            ("mouseData", ctypes.c_ulong),
            ("dwFlags", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]
    class _INPUT_UNION(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    class INPUT(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("u", _INPUT_UNION)]
    INPUT_MOUSE = 0
    MOUSEEVENTF_MOVE = 0x0001
    extra = ctypes.c_ulong(0)
    mi = MOUSEINPUT(dx, dy, 0, MOUSEEVENTF_MOVE, 0, ctypes.pointer(extra))
    union = _INPUT_UNION()
    union.mi = mi
    inp = INPUT(INPUT_MOUSE, union)
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def release_all_toggles():
    for ev in key_events.values():
        if ev == key_events[KEY_CAPSLOCK]:
            continue
        ev.clear()


def monitor_minecraft_focus():
    """Monitor if Minecraft loses focus and release all toggles"""
    last_minecraft_active = False
    while True:
        current_minecraft_active = is_minecraft_active()
        
        # If we switched away from Minecraft, release all toggles
        if last_minecraft_active and not current_minecraft_active:
            release_all_toggles()
            # Also release caps lock toggle
            key_events[KEY_CAPSLOCK].clear()
            
        last_minecraft_active = current_minecraft_active
        time.sleep(0.5)  # Check every 500ms


def on_left_release(e):
    if not is_minecraft_active():
        return
    toggle_key_hold(KEY_LEFT)(e)
    move_mouse_raw(5, 0)


def on_right_release(e):
    if not is_minecraft_active():
        return
    toggle_key_hold(KEY_RIGHT)(e)
    move_mouse_raw(-5, 0)
    

def on_pageup_release(e):
    if not is_minecraft_active():
        return
    move_mouse_raw(-1, 0)


def on_pagedown_release(e):
    if not is_minecraft_active():
        return
    move_mouse_raw(1, 0)


keyboard.on_release_key(KEY_UP, toggle_key_hold(KEY_UP))
keyboard.on_release_key(KEY_DOWN, toggle_key_hold(KEY_DOWN))
keyboard.on_release_key(KEY_LEFT, on_left_release)
keyboard.on_release_key(KEY_RIGHT, on_right_release)
keyboard.on_release_key(KEY_CAPSLOCK, toggle_click)
keyboard.on_release_key(KEY_PAGEUP, on_pageup_release)
keyboard.on_release_key(KEY_PAGEDOWN, on_pagedown_release)

def filtered_any_key_release(e):
    if not is_minecraft_active():
        return
    key_name = (e.name or '').lower()
    # Only call release_all_toggles for keys that are NOT our toggle keys
    if key_name not in ALLOWED_KEYS:
        release_all_toggles()

keyboard.on_release(filtered_any_key_release)

# Start monitoring thread to auto-release toggles when switching away from Minecraft
monitor_thread = threading.Thread(target=monitor_minecraft_focus, daemon=True)
monitor_thread.start()

print("Minecraft Macro Controls - Only active when Minecraft is the focused window:")
print("Press Caps Lock to toggle holding left click.")
print("Press Arrow Keys to toggle holding WASD keys.")
print("Press Page Up/Down to move mouse left/right.")
print("Press any other key to release all toggles.")
print("\nWaiting for Minecraft to become active...")
keyboard.wait()