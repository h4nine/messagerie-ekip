from tkinter import *
from tkinter import font as tkfont

from config import BG, SURFACE, BORDER, ACCENT, TEXT, MUTED, DESTRUCT, FONTS
from models import User, Conversation
from ui.widgets import make_button


class ConversationsScreen:

    def __init__(self, root: Tk, current_user: User, on_open, on_new):
        self.root         = root
        self.current_user = current_user
        self.on_open      = on_open  # callback(sender: User)
        self.on_new       = on_new   # callback() → ouvre une fenêtre pour démarrer une conv
        self._refresh_job = None

        self._build()
        self._load()
        self._schedule_refresh()

    def _build(self):
        # header
        hf = Frame(self.root, bg=SURFACE, pady=10)
        hf.pack(fill=X)
        Label(hf, text="Messagerie Ekip", bg=SURFACE, fg=TEXT,
              font=("Georgia", 13, "bold")).pack()
        Label(hf, text=f"session : {self.current_user.username}",
              bg=SURFACE, fg=MUTED, font=FONTS).pack()
        Frame(self.root, height=1, bg=BORDER).pack(fill=X)

        # bouton nouvelle conv
        bf = Frame(self.root, bg=BG, padx=14, pady=10)
        bf.pack(fill=X)
        make_button(bf, "+ Nouvelle conversation", self.on_new).pack(fill=X)
        # un peu d'espace
        # bouton quitter 
        make_button(bf, "Quitter", self.root.destroy, color=DESTRUCT).pack(fill=X)

        Frame(self.root, height=1, bg=BORDER).pack(fill=X)

        # liste scrollable
        outer = Frame(self.root, bg=BG)
        outer.pack(fill=BOTH, expand=True)

        sb = Scrollbar(outer, bg=SURFACE, troughcolor=BG,
                       highlightthickness=0, bd=0)
        sb.pack(side=RIGHT, fill=Y)

        self.canvas = Canvas(outer, bg=BG, highlightthickness=0,
                             yscrollcommand=sb.set)
        self.canvas.pack(fill=BOTH, expand=True)
        sb.config(command=self.canvas.yview)

        self.list_frame = Frame(self.canvas, bg=BG)
        self._canvas_win = self.canvas.create_window(
            (0, 0), window=self.list_frame, anchor=NW)

        self.list_frame.bind("<Configure>", self._on_frame_resize)
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        # barre de statut
        sf = Frame(self.root, bg=SURFACE, pady=3)
        sf.pack(fill=X, side=BOTTOM)
        self._status_lbl = Label(sf, text="", bg=SURFACE,
                                 fg=MUTED, font=("Georgia", 8))
        self._status_lbl.pack()

    def _on_frame_resize(self, e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_resize(self, e):
        self.canvas.itemconfig(self._canvas_win, width=e.width)



    def _load(self):
        try:
            self.list_frame.winfo_exists()
            children = self.list_frame.winfo_children()
        except Exception:
            return
        for w in children:
            w.destroy()

        convs = Conversation.list_for_user(self.current_user)

        if not convs:
            Label(self.list_frame, text="Aucune conversation.",
                  bg=BG, fg=MUTED, font=FONTS, pady=20).pack()
            return

        for conv in convs:
            self._add_row(conv)

        import datetime
        self._status_lbl.config(
            text=f"Actualisé à {datetime.datetime.now().strftime('%H:%M:%S')}")

    def _add_row(self, conv: dict):
        sender  = conv["sender"]
        unread  = conv["unread"]
        sent_at = conv["sent_at"]

        row = Frame(self.list_frame, bg=BG, cursor="hand2")
        row.pack(fill=X)

        # séparateur
        Frame(row, height=1, bg=BORDER).pack(fill=X)

        inner = Frame(row, bg=BG, padx=14, pady=10)
        inner.pack(fill=X)

        # avatar avec initiales
        initials = sender.username[:2].upper()
        av = Label(inner, text=initials, bg=ACCENT, fg="#FAF7F2",
                   font=("Georgia", 9, "bold"), width=3, height=1,
                   relief=FLAT)
        av.pack(side=LEFT, padx=(0, 10))

        # infos
        info = Frame(inner, bg=BG)
        info.pack(side=LEFT, fill=X, expand=True)

        name_row = Frame(info, bg=BG)
        name_row.pack(fill=X)

        Label(name_row, text=sender.username, bg=BG, fg=TEXT,
              font=("Georgia", 10, "bold" if unread else "normal"),
              anchor=W).pack(side=LEFT)

        if sent_at:
            time_str = sent_at.strftime("%H:%M")
            Label(name_row, text=time_str, bg=BG, fg=MUTED,
                  font=("Georgia", 8)).pack(side=RIGHT)

        # badge non lus
        if unread:
            badge = Label(inner, text=str(unread), bg=ACCENT, fg="#FAF7F2",
                          font=("Georgia", 8, "bold"), padx=5, pady=1,
                          relief=FLAT)
            badge.pack(side=RIGHT)

        # click sur toute la ligne
        for widget in [row, inner, info, name_row, av]:
            widget.bind("<Button-1>", lambda e, s=sender: self.on_open(s))
            widget.bind("<Enter>", lambda e, r=row, i=inner: self._hover(r, i, True))
            widget.bind("<Leave>", lambda e, r=row, i=inner: self._hover(r, i, False))

    def _hover(self, row, inner, entering: bool):
        color = SURFACE if entering else BG
        row.config(bg=color)
        inner.config(bg=color)
        for w in inner.winfo_children():
            try:
                w.config(bg=color)
            except Exception:
                pass

    # refresh auto

    def _schedule_refresh(self):
        self._refresh_job = self.root.after(10000, self._auto_refresh)

    def _auto_refresh(self):
        self._load()
        self._schedule_refresh()

    def cancel_refresh(self):
        if self._refresh_job:
            self.root.after_cancel(self._refresh_job)
            self._refresh_job = None
