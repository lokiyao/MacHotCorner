import abc
import time
import threading
import os
import subprocess
import sys
import json
from datetime import datetime

# Check for libraries
try:
    from Quartz import (
        CGEventTapCreate,
        kCGSessionEventTap,
        kCGHeadInsertEventTap,
        kCGEventMouseMoved,
        kCGEventTapOptionListenOnly,
        CGEventTapEnable,
        CFRunLoopGetCurrent,
        CFRunLoopRun,
        CFRunLoopAddSource,
        kCFRunLoopCommonModes,
        CGEventGetLocation,
        CGMainDisplayID,
        CGDisplayBounds,
        CFMachPortCreateRunLoopSource
    )
except ImportError:
    print("Error: Missing libraries. Please run: pip install pyobjc-framework-Quartz pyobjc-framework-Cocoa")
    sys.exit(1)

# Configuration Constants
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
TRIGGER_CORNER_SIZE = 10  # pixels from the corner
TRIGGER_DELAY = 0.3       # seconds mouse must hover

class HotCornerListener:
    def __init__(self):
        self.screen_width = 0
        self.screen_height = 0
        self.update_screen_dimensions()
        self.hover_start_time = None
        self.active_corner = None
        self.triggered = False
        self.config = self.load_config()
        self.lock = threading.Lock()
        self.corner_active_event = threading.Event()
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        print("Initialized HotCornerListener", flush=True)
        print(f"Loaded config: {self.config}", flush=True)

    def load_config(self):
        default_config = {
            "top_left": None,
            "top_right": "AppGrid",
            "bottom_left": None,
            "bottom_right": None
        }
        if not os.path.exists(CONFIG_FILE):
            return default_config
        
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}", flush=True)
            return default_config

    def update_screen_dimensions(self):
        # Get main display bounds
        main_display_id = CGMainDisplayID()
        bounds = CGDisplayBounds(main_display_id)
        self.screen_width = bounds.size.width
        self.screen_height = bounds.size.height

    def get_corner(self, x, y):
        # Determine which corner the mouse is in, if any
        if x < TRIGGER_CORNER_SIZE and y < TRIGGER_CORNER_SIZE:
            return "top_left"
        if x > (self.screen_width - TRIGGER_CORNER_SIZE) and y < TRIGGER_CORNER_SIZE:
            return "top_right"
        if x < TRIGGER_CORNER_SIZE and y > (self.screen_height - TRIGGER_CORNER_SIZE):
            return "bottom_left"
        if x > (self.screen_width - TRIGGER_CORNER_SIZE) and y > (self.screen_height - TRIGGER_CORNER_SIZE):
            return "bottom_right"
        return None

    def event_callback(self, proxy, type, event, refcon):
        location = CGEventGetLocation(event)
        x, y = location.x, location.y

        current_corner = self.get_corner(x, y)

        with self.lock:
            if current_corner:
                app_to_trigger = self.config.get(current_corner)
                if not app_to_trigger:
                    self._reset_state_unlocked()
                    return event

                if self.active_corner == current_corner:
                    # Still in same corner, do nothing (thread handles trigger)
                    pass
                else:
                    # New corner entered
                    self.active_corner = current_corner
                    self.hover_start_time = time.time()
                    self.triggered = False
                    self.corner_active_event.set() # Wake up monitor thread
            else:
                self._reset_state_unlocked()

        return event

    def _reset_state_unlocked(self):
        if self.active_corner is not None:
            self.active_corner = None
            self.hover_start_time = None
            self.triggered = False
            self.corner_active_event.clear() # Put monitor thread back to sleep

    def monitor_loop(self):
        """Background thread to check for trigger condition"""
        while True:
            # Wait until a corner is active (0 CPU usage while waiting)
            self.corner_active_event.wait()
            
            # Active checking loop
            while self.corner_active_event.is_set():
                time.sleep(0.05)
                with self.lock:
                    if not self.active_corner:
                        # Should have been cleared, but safety break
                        break
                        
                    if self.hover_start_time and not self.triggered:
                        elapsed = time.time() - self.hover_start_time
                        if elapsed >= TRIGGER_DELAY:
                            app_to_trigger = self.config.get(self.active_corner)
                            if app_to_trigger:
                                print(f"[{datetime.now().strftime('%H:%M:%S')}] Triggering {self.active_corner}: {app_to_trigger}", flush=True)
                                self.open_app(app_to_trigger)
                                self.triggered = True

    def open_app(self, app_name):
        # Improved activation logic:
        # 1. If app is not running -> Launch it
        # 2. If app is running but not frontmost -> Bring to front (Forcefully)
        # 3. If app is already frontmost -> Hide it (Toggle behavior for utility apps)
        
        # Cleanup name if it's a path
        if app_name.endswith(".app") and "/" in app_name:
             # It's a full path
            shell_launch_cmd = f'open "{app_name}"'
            clean_name = os.path.basename(app_name).replace(".app", "")
        else:
             # It's likely just a name or "Name.app"
            clean_name = app_name.replace(".app", "")
            shell_launch_cmd = f'open -a "{clean_name}"'
            
        script = f'''
        tell application "System Events"
            set appRunning to (exists process "{clean_name}")
        end tell
        
        if appRunning then
            tell application "System Events"
                if frontmost of process "{clean_name}" then
                    set visible of process "{clean_name}" to false
                else
                    set frontmost of process "{clean_name}" to true
                end if
            end tell
            
            -- Fallback
            try
                tell application "{clean_name}" to activate
            end try
        else
            -- Launch it using shell open command (Reliable Cold Start)
            do shell script "{shell_launch_cmd}"
        end if
        '''
        
        try:
            # print(f"Executing AppleScript for {clean_name}", flush=True)
            subprocess.run(["osascript", "-e", script])
        except Exception as e:
            print(f"Error activating app: {e}", flush=True)

    def start(self):
        print("Starting Hot Corner Listener...", flush=True)
        
        # Create Event Tap
        tap = CGEventTapCreate(
            kCGSessionEventTap,
            kCGHeadInsertEventTap,
            kCGEventTapOptionListenOnly,
            (1 << kCGEventMouseMoved),
            self.event_callback,
            None
        )

        if tap is None:
            print("Error: Failed to create event tap. Permission denied? Check Accessibility settings.", flush=True)
            sys.exit(1)

        run_loop_source = CFMachPortCreateRunLoopSource(None, tap, 0)
        CFRunLoopAddSource(CFRunLoopGetCurrent(), run_loop_source, kCFRunLoopCommonModes)
        CGEventTapEnable(tap, True)

        print("Listening for mouse events... (Press Ctrl+C to stop)", flush=True)
        try:
            CFRunLoopRun()
        except KeyboardInterrupt:
            print("\nStopped.", flush=True)

if __name__ == "__main__":
    listener = HotCornerListener()
    listener.start()
