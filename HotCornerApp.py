import objc
from AppKit import (
    NSApplication,
    NSApp,
    NSApplicationActivationPolicyAccessory,
    NSStatusBar,
    NSMenu,
    NSMenuItem,
    NSImage,
    NSSize,
    NSAlert
)
from Foundation import NSObject, NSLog
import os
import sys
import subprocess
import threading

# Import our core logic
from core import HotCornerMonitor, acquire_lock, setup_logging, cleanup, CONFIG_FILE

class AppDelegate(NSObject):
    def applicationDidFinishLaunching_(self, notification):
        self.monitor = HotCornerMonitor()
        self.is_running = False

        # 1. Setup Menu Bar
        self.statusbar = NSStatusBar.systemStatusBar()
        self.statusitem = self.statusbar.statusItemWithLength_(-1) 
        
        # Set Icon
        icon = NSImage.imageNamed_("NSComputer")
        icon.setSize_(NSSize(18, 18))
        icon.setTemplate_(True)
        self.statusitem.button().setImage_(icon)

        # 2. Build Initial Menu
        self.updateMenu()

        # 3. Auto-Start Service
        self.startService_(None)

    def updateMenu(self):
        menu = NSMenu.alloc().init()

        # Status Line
        status_title = "Status: ● Running" if self.is_running else "Status: ○ Stopped"
        status_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(status_title, None, "")
        if not self.is_running:
            status_item.setTitle_("Status: ○ Stopped")
        else:
            status_item.setTitle_("Status: ● Running")
        menu.addItem_(status_item)
        menu.addItem_(NSMenuItem.separatorItem())

        # Controls
        if self.is_running:
            menu.addItemWithTitle_action_keyEquivalent_("Stop Service", "stopService:", "s")
            menu.addItemWithTitle_action_keyEquivalent_("Restart Service", "restartService:", "r")
        else:
            menu.addItemWithTitle_action_keyEquivalent_("Start Service", "startService:", "s")

        menu.addItem_(NSMenuItem.separatorItem())

        # Config
        menu.addItemWithTitle_action_keyEquivalent_("Edit Config File...", "openConfig:", "e")
        menu.addItemWithTitle_action_keyEquivalent_("Reload Config", "reloadConfig:", "")
        
        menu.addItem_(NSMenuItem.separatorItem())
        menu.addItemWithTitle_action_keyEquivalent_("Quit", "terminate:", "q")

        self.statusitem.setMenu_(menu)

    def startService_(self, sender):
        if not self.is_running:
            print("Starting Service...")
            self.monitor.start()
            self.is_running = True
            self.updateMenu()

    def stopService_(self, sender):
        if self.is_running:
            print("Stopping Service...")
            self.monitor.stop()
            self.is_running = False
            self.updateMenu()

    def restartService_(self, sender):
        self.stopService_(sender)
        # Verify strict stop before restart might need a small delay or check
        # core.py stop() attempts to stop runloop.
        # For safety/simplicity in this UI wrapper, we just re-start logic.
        # Since monitor.start() creates new threads, we might want to recreate the monitor object to be safe.
        self.monitor = HotCornerMonitor() 
        self.startService_(sender)

    def openConfig_(self, sender):
        if os.path.exists(CONFIG_FILE):
            subprocess.call(["open", CONFIG_FILE])
        else:
            print("Config file not found!")

    def reloadConfig_(self, sender):
        # Core loads config dynamically on trigger, so this is mostly a placebo/verification 
        # But we can verify syntax here if we wanted.
        print("Config reloaded (will apply on next trigger).")

if __name__ == "__main__":
    setup_logging()
    
    _lock = acquire_lock()
    import atexit
    atexit.register(cleanup)

    app = NSApplication.sharedApplication()
    delegate = AppDelegate.alloc().init()
    app.setDelegate_(delegate)
    
    # Accessory App (No Dock Icon)
    NSApp.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    
    app.run()
