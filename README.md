# MacHotCorner 🧙‍♂️

**MacHotCorner** is a lightweight, zero-dependency(ish), and highly efficient Python tool that brings "Super Hot Corners" to your macOS.

Unlike the default macOS triggers that only sleep/lock/screen-saver, this tool lets you **Trigger ANY App** by simply hovering your mouse in a corner.

**"It just works."** - Features the same "hover-and-wait" trigger behavior as native macOS.

---

### Key Features ✨
*   **4-Corner Support**: Configure Top-Left, Top-Right, Bottom-Left, Bottom-Right individually.
*   **Drag & Drop Config**: Easy TUI (Terminal UI) to manage settings. Just drag your `.app` in!
*   **Smart Activation** 🧠:
    *   **Auto-Hide**: If the app is already frontmost, triggering it again will hide it (great for Tools like Termius, Wechat, etc.).
    *   **Force Front**: If the app is buried under windows, it forces it to the front.
*   **Zero Battery Drain** 🔋: Uses OS-level event taps. Changes to 0% CPU usage when the mouse is idle.

---

### 📦 Installation

1.  **Clone the repo**
    ```bash
    git clone https://github.com/your-username/MacHotCorner.git
    cd MacHotCorner
    ```

2.  **Run Install Script**
    ```bash
    chmod +x install.sh
    ./install.sh
    ```
    *This will install python dependencies, setup the background service, and create a `hotcorner` alias.*

3.  **Finish Setup**
    *   Reload your shell configuration: `source ~/.zshrc`
    *   Grant **Accessibility Permissions** to `Terminal` or `Python` if asked (System Settings -> Privacy & Security -> Accessibility).

---

### 🎮 Usage

Simply type `hotcorner` in your terminal to open the Control Center.

```bash
hotcorner
```

*   **Arrow Keys**: Navigate.
*   **Enter**: Select.
*   **Config: [Corner]**: Select a corner, then **Drag & Drop** an application file (e.g. `Calculator.app`) into the window to bind it.
    *   *Tip: To clear a corner, select it and just press Enter.*

---

### 🛠️ Manual Requirements

If you prefer not to use the install script:

```bash
pip3 install -r requirements.txt
python3 hot_corner.py
```

### 🤝 Contributing

Pull requests are welcome!

### 📄 License

MIT.
