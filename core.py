import os
import sys
import time
import json
import fcntl
import threading
import subprocess
from datetime import datetime
import signal
import atexit

from Quartz import (
    CGEventTapCreate,
    kCGSessionEventTap,
    kCGHeadInsertEventTap,
    kCGEventMouseMoved,
    kCGEventTapOptionListenOnly,
    kCGEventTapDisabledByTimeout,
    CGEventTapEnable,
    CFRunLoopGetCurrent,
    CFRunLoopRun,
    CFRunLoopAddSource,
    CFRunLoopStop,
    kCFRunLoopCommonModes,
    CGEventGetLocation,
    CGMainDisplayID,
    CGDisplayBounds,
    CFMachPortCreateRunLoopSource
)
from AppKit import (
    NSWorkspace,
    NSApplicationActivateIgnoringOtherApps,
    NSBundle,
    NSApplication,
    NSApplicationActivationPolicyAccessory
)
from Foundation import NSURL

# Constants
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
LOCK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hot_corner.lock")
LOG_FILE = "/tmp/hot_corner.log"

TRIGGER_CORNER_SIZE = 8       # pixels
TRIGGER_DELAY = 0.15          # seconds
COOLDOWN_PERIOD = 1.5         # seconds

def setup_logging():
    # Redirect stdout and stderr to log file
    sys.stdout = open(LOG_FILE, 'a', buffering=1)
    sys.stderr = sys.stdout

def acquire_lock():
    try:
        fp = open(LOCK_FILE, 'w')
        fcntl.lockf(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fp
    except IOError:
        print("Instance already running.")
        sys.exit(1)

def cleanup():
    """Remove lock file on exit."""
    try:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
    except Exception:
        pass

class AppController:
    """Manages application activation, hiding, and launching."""
    
    def _get_bundle_id(self, app_path):
        if not app_path or not os.path.exists(app_path):
            return None
        try:
            bundle = NSBundle.bundleWithPath_(app_path)
            if bundle:
                return bundle.bundleIdentifier()
        except Exception:
            pass
        return None

    def activate_app(self, app_name):
        """Smart Toggle: Active->Hide, Background->Activate"""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Request: {app_name}")
        
        app_path = None
        bundle_id = None
        clean_name = app_name.replace(".app", "")

        # 1. Resolve Path & Bundle ID
        if app_name.endswith(".app"):
            if "/" in app_name and os.path.exists(app_name):
                app_path = app_name
            else:
                potential = os.path.join("/Applications", app_name)
                if os.path.exists(potential):
                    app_path = potential
            
            if app_path:
                bundle_id = self._get_bundle_id(app_path)

        ws = NSWorkspace.sharedWorkspace()
        target_app = None

        # 2. Find Running Instance
        if bundle_id:
            target_app = next((a for a in ws.runningApplications() if a.bundleIdentifier() == bundle_id), None)
        
        # 3. Action Logic
        if target_app:
            if target_app.isActive():
                print(f"  -> {clean_name} is Frontmost. Hiding.")
                target_app.hide()
            else:
                # Background / Hidden / Minimized Logic
                # 1. Unhide if necessary (Handles Cmd+H)
                if target_app.isHidden():
                    print(f"  -> {clean_name} is Hidden (Cmd+H). Unhiding first.")
                    target_app.unhide()
                
                print(f"  -> {clean_name} is Background. Activating (Relaunch Loop).")
                
                # 2. Force Window Restoration (Handles Cmd+M and Closed Windows)
                # launchApplicationAtURL is the most robust way to do this.
                if app_path:
                    url = NSURL.fileURLWithPath_(app_path)
                    ws.launchApplicationAtURL_options_configuration_error_(url, 0, {}, None)
                else:
                    # Fallback
                    target_app.activateWithOptions_(NSApplicationActivateIgnoringOtherApps)
        else:
            print(f"  -> {clean_name} Not Running. Cold Launching.")
            try:
                if app_path:
                    url = NSURL.fileURLWithPath_(app_path)
                    ws.launchApplicationAtURL_options_configuration_error_(url, 0, {}, None)
                else:
                    # Fallback
                    subprocess.Popen(["open", "-a", clean_name])
            except Exception as e:
                print(f"  -> Launch Error: {e}")

class HotCornerMonitor:
    def __init__(self):
        self.width = 0
        self.height = 0
        self.update_dimensions()
        
        self.hover_start = None
        self.last_trigger = 0
        self.active_corner = None
        self.triggered = False
        self.running = False
        self.run_loop = None
        
        self.controller = AppController()

    def update_dimensions(self):
        try:
            mid = CGMainDisplayID()
            bounds = CGDisplayBounds(mid)
            self.width = bounds.size.width
            self.height = bounds.size.height
            print(f"Screen: {self.width}x{self.height}")
        except Exception:
            pass

    def load_config(self):
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def get_corner(self, x, y):
        # Strict checks against main display bounds
        if x < 0 or y < 0 or x > self.width or y > self.height:
            return None
        
        if x <= TRIGGER_CORNER_SIZE and y <= TRIGGER_CORNER_SIZE: return "top_left"
        if x >= (self.width - TRIGGER_CORNER_SIZE) and y <= TRIGGER_CORNER_SIZE: return "top_right"
        if x <= TRIGGER_CORNER_SIZE and y >= (self.height - TRIGGER_CORNER_SIZE): return "bottom_left"
        if x >= (self.width - TRIGGER_CORNER_SIZE) and y >= (self.height - TRIGGER_CORNER_SIZE): return "bottom_right"
        return None

    def event_callback(self, proxy, type, event, refcon):
        # Handle Event Tap Timeout/Disable (Critical for stability)
        if type == kCGEventTapDisabledByTimeout:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Event Tap Disabled (Timeout). Re-enabling.")
            CGEventTapEnable(proxy, True)
            return None

        loc = CGEventGetLocation(event)
        self.active_corner = self.get_corner(loc.x, loc.y)
        
        if self.active_corner:
            if not self.hover_start:
                self.hover_start = time.time()
                self.triggered = False
        else:
            self.hover_start = None
            self.triggered = False
        
        return event

    def monitor_loop(self):
        self.running = True
        while self.running:
            time.sleep(0.05) # Tick
            try:
                if self.hover_start and not self.triggered:
                    # Cooldown Check
                    if (time.time() - self.last_trigger) < COOLDOWN_PERIOD:
                        continue

                    # Delay Check
                    if (time.time() - self.hover_start) >= TRIGGER_DELAY:
                        config = self.load_config() # Dynamic Reload
                        app = config.get(self.active_corner)
                        
                        if app:
                            self.controller.activate_app(app)
                        
                        self.triggered = True
                        self.last_trigger = time.time()
            except Exception as e:
                print(f"Monitor Loop Error: {e}")

    def start(self):
        # Start the logic loop in a separate thread
        self.logic_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.logic_thread.start()

        # Start the Event Tap in a separate thread (it needs a run loop)
        self.tap_thread = threading.Thread(target=self._run_tap, daemon=True)
        self.tap_thread.start()
        
    def _run_tap(self):
        tap = CGEventTapCreate(
            kCGSessionEventTap, kCGHeadInsertEventTap, kCGEventTapOptionListenOnly,
            (1 << kCGEventMouseMoved), self.event_callback, None
        )
        if not tap:
            print("Failed to create Event Tap. permissions?")
            return

        src = CFMachPortCreateRunLoopSource(None, tap, 0)
        self.run_loop = CFRunLoopGetCurrent()
        CFRunLoopAddSource(self.run_loop, src, kCFRunLoopCommonModes)
        CGEventTapEnable(tap, True)
        CFRunLoopRun()
    
    def stop(self):
        self.running = False
        if self.run_loop:
            CFRunLoopStop(self.run_loop)
