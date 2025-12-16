import curses
import os
import subprocess
import sys
import json

# Configuration
PLIST_NAME = "com.lokiyao.hotcorner.plist"
PLIST_PATH = os.path.expanduser(f"~/Library/LaunchAgents/{PLIST_NAME}")
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {"top_left": None, "top_right": None, "bottom_left": None, "bottom_right": None}

def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

def get_service_status():
    try:
        output = subprocess.check_output(["launchctl", "list"], text=True)
        if "com.lokiyao.hotcorner" in output:
            for line in output.splitlines():
                if "com.lokiyao.hotcorner" in line:
                    parts = line.split()
                    if parts[0].isdigit():
                        return f"RUNNING (PID: {parts[0]})", curses.color_pair(2)
                    else:
                        return "LOADED (Not Running)", curses.color_pair(3)
        return "STOPPED", curses.color_pair(1)
    except Exception:
        return "UNKNOWN", curses.color_pair(1)

def manage_service(action):
    if action == "start":
        os.system(f"launchctl load {PLIST_PATH} > /dev/null 2>&1")
    elif action == "stop":
        os.system(f"launchctl unload {PLIST_PATH} > /dev/null 2>&1")
    elif action == "restart":
        os.system(f"launchctl unload {PLIST_PATH} > /dev/null 2>&1")
        os.system(f"launchctl load {PLIST_PATH} > /dev/null 2>&1")

def configure_corner(stdscr, corner_key, current_val):
    stdscr.clear()
    h, w = stdscr.getmaxyx()
    title = f"Configure {corner_key.replace('_', ' ').title()}"
    stdscr.addstr(1, w//2 - len(title)//2, title, curses.A_BOLD)

    msg = "Enter App Name or Drag .app file here:"
    stdscr.addstr(3, 2, msg)
    
    current_display = f"Current: {current_val if current_val else 'None'}"
    stdscr.addstr(4, 2, current_display, curses.color_pair(3))

    # Instructions
    stdscr.addstr(6, 2, " Controls: ", curses.A_REVERSE)
    stdscr.addstr(7, 4, "ENTER : Confirm & Save")
    stdscr.addstr(8, 4, "q     : Quit / Back")
    stdscr.addstr(9, 4, "CLEAR : Leave empty & Enter")

    # Input line
    stdscr.addstr(11, 2, "> ")
    curses.echo()
    input_bytes = stdscr.getstr(11, 4)
    curses.noecho()
    
    input_str = input_bytes.decode('utf-8').strip()
    
    # Handle Back/Cancel
    if input_str.lower() == 'q':
        return current_val # Return existing value (cancel)
    
    # Handle Drag and Drop (which might add quotes and spaces)
    
    # Handle Drag and Drop (which might add quotes and spaces)
    # usually path /Applications/AppGrid.app/
    if input_str:
        # cleanup quotes
        input_str = input_str.replace("'", "").replace('"', "").strip()
        # if it's a path, maybe we just want the name or keep the path?
        # The python script handles both name and path ending in .app
        return input_str
    else:
        return None # Clear it

def draw_menu(stdscr):
    # Colors
    curses.start_color()
    curses.init_pair(1, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_BLACK, curses.COLOR_WHITE) # Highlight
    curses.init_pair(5, curses.COLOR_CYAN, curses.COLOR_BLACK)

    current_row = 0
    
    while True:
        config = load_config()
        
        main_menu_items = [
            "Start Service", 
            "Stop Service", 
            "Restart Service", 
            "Refresh Status"
        ]
        
        corner_items = [
            ("Top Left", "top_left"),
            ("Top Right", "top_right"),
            ("Bottom Left", "bottom_left"),
            ("Bottom Right", "bottom_right")
        ]
        
        menu_display_list = main_menu_items + [f"Config: {label}" for label, key in corner_items] + ["Exit"]
        
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        
        # Title
        title = "Hot Corner Manager"
        stdscr.addstr(1, w//2 - len(title)//2, title, curses.A_BOLD)

        # Status
        status_text, color = get_service_status()
        stdscr.addstr(3, w//2 - 8, "Service: ", curses.A_NORMAL)
        stdscr.addstr(status_text, color | curses.A_BOLD)

        # Draw Config Status (Grid-like)
        # TL  TR
        # BL  BR
        grid_y = 5
        col1_x = w//2 - 20
        col2_x = w//2 + 5
        
        def fmt_corner(val):
            return val if val else "[Empty]"
            
        stdscr.addstr(grid_y, col1_x, "TL: ", curses.color_pair(5))
        stdscr.addstr(fmt_corner(config.get("top_left")))
        
        stdscr.addstr(grid_y, col2_x, "TR: ", curses.color_pair(5))
        stdscr.addstr(fmt_corner(config.get("top_right")))
        
        stdscr.addstr(grid_y+1, col1_x, "BL: ", curses.color_pair(5))
        stdscr.addstr(fmt_corner(config.get("bottom_left")))
        
        stdscr.addstr(grid_y+1, col2_x, "BR: ", curses.color_pair(5))
        stdscr.addstr(fmt_corner(config.get("bottom_right")))

        # Menu List
        menu_start_y = grid_y + 4
        
        for idx, row in enumerate(menu_display_list):
            x = w//2 - len(row)//2
            y = menu_start_y + idx
            if idx == current_row:
                stdscr.attron(curses.color_pair(4))
                stdscr.addstr(y, x, row)
                stdscr.attroff(curses.color_pair(4))
            else:
                stdscr.addstr(y, x, row)

        stdscr.refresh()

        key = stdscr.getch()

        if key == curses.KEY_UP and current_row > 0:
            current_row -= 1
        elif key == curses.KEY_DOWN and current_row < len(menu_display_list) - 1:
            current_row += 1
        elif key == curses.KEY_ENTER or key in [10, 13]:
            selected_text = menu_display_list[current_row]
            
            if selected_text == "Exit":
                break
            elif "Config:" in selected_text:
                # Find which corner key
                label = selected_text.split(": ")[1]
                corner_key = next(k for l, k in corner_items if l == label)
                
                new_app = configure_corner(stdscr, corner_key, config.get(corner_key))
                config[corner_key] = new_app
                save_config(config)
                
                # Auto-restart service to apply changes
                stdscr.clear()
                stdscr.addstr(h//2, w//2 - 10, "Saving & Restarting...", curses.color_pair(3))
                stdscr.refresh()
                curses.napms(500)
                manage_service("restart")
                
            elif selected_text == "Refresh Status":
                pass
            else:
                action = selected_text.split()[0].lower() # start, stop, restart
                manage_service(action)
                curses.napms(200)

def main():
    curses.wrapper(draw_menu)

if __name__ == "__main__":
    main()
