from tkinter import *
from tkinter import ttk
from config import BG, SURFACE, BORDER, ACCENT, TEXT, MUTED, FONT, FONTS


def make_entry(parent, show=None) -> Entry:
    return Entry(parent, show=show, bg="#FAF7F2", fg=TEXT,
                 insertbackground=ACCENT, relief=FLAT, font=FONT,
                 highlightthickness=1, highlightcolor=ACCENT,
                 highlightbackground=BORDER)


def make_button(parent, text: str, cmd, color=ACCENT) -> Button:
    b = Button(parent, text=text, command=cmd, bg=color, fg="#FAF7F2",
               relief=FLAT, font=("Georgia", 10, "bold"),
               cursor="hand2", pady=5,
               activebackground=MUTED, activeforeground="#FAF7F2")
    b.bind("<Enter>", lambda e: b.config(bg=MUTED))
    b.bind("<Leave>", lambda e: b.config(bg=color))
    return b


def apply_style():
    s = ttk.Style()
    s.theme_use("clam")
    s.configure("TCombobox", fieldbackground="#FAF7F2", background="#FAF7F2",
                foreground=TEXT, selectbackground=SURFACE,
                bordercolor=BORDER, arrowcolor=ACCENT)
