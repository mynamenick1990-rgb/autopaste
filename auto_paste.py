"""
Auto Paste - a small PC app that pastes your text automatically
into whatever window is active.

Install once:   pip install pyperclip pyautogui keyboard
Run:            python auto_paste.py

How to use:
 1. Type one or more snippets (one per line) in the box.
 2. Set the start delay, interval, and repeat count.
 3. Click Start (or press F8), then click into the target window.
 4. Press F9 or click Stop to cancel at any time.
"""
import threading
import time
import tkinter as tk
from tkinter import ttk

import pyautogui
import pyperclip

try:
    import keyboard  # global hotkeys
except ImportError:
    keyboard = None

pyautogui.FAILSAFE = True  # move mouse to a screen corner to abort


class AutoPasteApp:
    def __init__(self, root):
        self.root = root
        root.title("Auto Paste")
        root.geometry("460x520")
        root.attributes("-topmost", True)

        self.running = False
        self.stop_flag = threading.Event()

        frm = ttk.Frame(root, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Text to paste (one snippet per line):").pack(anchor="w")
        self.text = tk.Text(frm, height=10, wrap="word")
        self.text.pack(fill="both", expand=True, pady=(4, 10))

        grid = ttk.Frame(frm)
        grid.pack(fill="x")

        self.delay = tk.DoubleVar(value=5)
        self.interval = tk.DoubleVar(value=1)
        self.repeat = tk.IntVar(value=10)
        self.press_enter = tk.BooleanVar(value=True)
        self.use_clipboard = tk.BooleanVar(value=False)

        rows = [
            ("Start delay (sec):", self.delay),
            ("Interval between pastes (sec):", self.interval),
            ("Repeat count (0 = until stopped):", self.repeat),
        ]
        for i, (label, var) in enumerate(rows):
            ttk.Label(grid, text=label).grid(row=i, column=0, sticky="w", pady=2)
            ttk.Spinbox(grid, from_=0, to=100000, increment=1, textvariable=var,
                        width=8).grid(row=i, column=1, sticky="e", padx=8)
        grid.columnconfigure(0, weight=1)

        ttk.Checkbutton(frm, text="Press Enter after each paste",
                        variable=self.press_enter).pack(anchor="w", pady=(8, 0))
        ttk.Checkbutton(frm, text="Paste my current clipboard instead of the text above",
                        variable=self.use_clipboard).pack(anchor="w")

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=10)
        self.start_btn = ttk.Button(btns, text="Start (F8)", command=self.start)
        self.start_btn.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.stop_btn = ttk.Button(btns, text="Stop (F9)", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", expand=True, fill="x", padx=(4, 0))

        self.status = tk.StringVar(value="Ready")
        ttk.Label(frm, textvariable=self.status, foreground="#555").pack(anchor="w")

        if keyboard:
            keyboard.add_hotkey("f8", lambda: self.root.after(0, self.start))
            keyboard.add_hotkey("f9", lambda: self.root.after(0, self.stop))

    def set_status(self, msg):
        self.root.after(0, lambda: self.status.set(msg))

    def start(self):
        if self.running:
            return
        self.running = True
        self.stop_flag.clear()
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        threading.Thread(target=self.worker, daemon=True).start()

    def stop(self):
        self.stop_flag.set()

    def finish(self, msg):
        self.running = False
        self.set_status(msg)
        self.root.after(0, lambda: (self.start_btn.config(state="normal"),
                                    self.stop_btn.config(state="disabled")))

    def wait(self, seconds):
        """Sleep that can be interrupted. Returns False if stopped."""
        end = time.time() + seconds
        while time.time() < end:
            if self.stop_flag.is_set():
                return False
            time.sleep(0.05)
        return not self.stop_flag.is_set()

    def worker(self):
        try:
            delay, interval, repeat = self.delay.get(), self.interval.get(), self.repeat.get()
        except tk.TclError:
            self.finish("Please enter valid numbers.")
            return

        if self.use_clipboard.get():
            snippets = [pyperclip.paste()]
        else:
            snippets = [s for s in self.text.get("1.0", "end").splitlines() if s.strip()]
        if not snippets or not snippets[0]:
            self.finish("Nothing to paste.")
            return

        for s in range(int(delay), 0, -1):
            self.set_status(f"Starting in {s}s... click into the target window")
            if not self.wait(1):
                self.finish("Stopped.")
                return

        count = 0
        while not self.stop_flag.is_set() and (repeat == 0 or count < repeat):
            snippet = snippets[count % len(snippets)]
            pyperclip.copy(snippet)
            pyautogui.hotkey("ctrl", "v")
            if self.press_enter.get():
                pyautogui.press("enter")
            count += 1
            self.set_status(f"Pasted {count}" + (f" / {repeat}" if repeat else ""))
            if not self.wait(interval):
                break

        self.finish(f"Done. Pasted {count} time(s)." if not self.stop_flag.is_set()
                    else f"Stopped after {count} paste(s).")


if __name__ == "__main__":
    root = tk.Tk()
    AutoPasteApp(root)
    root.mainloop()
