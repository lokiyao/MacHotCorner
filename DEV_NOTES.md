# Developer Notes & Context 🧠

*Created: December 2025*
*Author: Antigravity & User*

## User Preferences
- **Language**: Think in English, Answer in Chinese.

## Project Context
This project, **MacHotCorner**, was built to solve the limitation of macOS Hot Corners (which only support system actions). It allows triggering **ANY application** by hovering in a corner.

## Key Implementation Details (For Future AI)

### 1. Trigger Logic
- **File**: `hot_corner.py`
- **Mechanism**: strictly **Event-Driven**.
- We use a `threading.Event` to pause the monitoring thread when the mouse is NOT in a corner.
- **CPU Usage**: Effectively 0% when idle.
- **Trigger**: Holds for `0.3s` before firing.

### 2. app Activation (Crucial)
- We switched from `open -a` to **AppleScript via `osascript`**.
- **Why?** To handle the "Utility App Paradox" (e.g., AppGrid, Raycast, WeChat).
- **Logic**:
    1.  Check Process Existence.
    2.  If Running & Background `->` **Force Front** (`set frontmost to true`).
    3.  If Running & Frontmost `->` **Hide** (`set visible to false`).
    4.  If Not Running `->` Launch.
- This ensures no flashing and perfect toggle behavior.

## Project Structure
- `hot_corner.py`: Main daemon. Uses `pyobjc-framework-Quartz`.
- `config.json`: Stores corner mapping (Auto-generated).
- `interactive_menu.py`: Curses-based TUI for config.
- `install.sh`: Setup script. Handles `pip` deps and `launchctl` plist generation.

## Future Roadmap / Unfinished Ideas
- [ ] **GUI Settings App**: Replace the terminal TUI with a native macOS SwiftUI app (Menu Bar).
- [ ] **Custom Actions**: Support running shell scripts or Shortcuts, not just opening Apps.
- [ ] **Sensitivity Config**: Allow user to adjust the 0.3s delay.

## How to Resume Work
1.  Read `README.md` for usage.
2.  Review `hot_corner.py` for the core logic described above.
3.  Run `python3 interactive_menu.py` to test the config UI.
