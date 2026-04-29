from tkinter import *
from tkinter import messagebox

from config import BG, SURFACE, BORDER, TEXT, MUTED, FONTS
from models import User
from ui.widgets import make_entry, make_button


class LoginScreen:

    def __init__(self, root: Tk, on_success):
        self.root       = root
        self.on_success = on_success

        self._build()

    def _build(self):
        hf = Frame(self.root, bg=SURFACE, pady=16)
        hf.pack(fill=X)
        Label(hf, text="Messagerie Ekip", bg=SURFACE, fg=TEXT,
              font=("Georgia", 15, "bold")).pack()
        Label(hf, text="messagerie chiffrée", bg=SURFACE,
              fg=MUTED, font=FONTS).pack()
        Frame(self.root, height=1, bg=BORDER).pack(fill=X)

        f = Frame(self.root, bg=BG, padx=40, pady=30)
        f.pack(fill=BOTH, expand=True)

        Label(f, text="Identifiant", bg=BG, fg=MUTED, font=FONTS).pack(anchor=W)
        self.username_entry = make_entry(f)
        self.username_entry.pack(fill=X, pady=(2, 12))

        Label(f, text="Mot de passe", bg=BG, fg=MUTED, font=FONTS).pack(anchor=W)
        self.password_entry = make_entry(f, show="•")
        self.password_entry.pack(fill=X, pady=(2, 20))

        make_button(f, "Connexion / Inscription", self._submit).pack(fill=X)
        Label(f, text="Compte créé automatiquement si inexistant.",
              bg=BG, fg=MUTED, font=("Georgia", 8)).pack(pady=(8, 0))

        self.username_entry.focus_set()
        self.root.bind("<Return>", lambda e: self._submit())

    def _validate_password(self, password: str) -> str | None:
        # retourne un message d'erreur ou None si le mot de passe est valide
        if len(password) < 8:
            return "Au moins 8 caractères requis."
        if not any(c.isupper() for c in password):
            return "Au moins une majuscule requise."
        if not any(c.isdigit() for c in password):
            return "Au moins un chiffre requis."
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            return "Au moins un caractère spécial requis."
        return None

    def _submit(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showwarning("Attention", "Champs vides !")
            return

        if User.exists(username):
            user = User.login(username, password)
            if not user:
                messagebox.showerror("Erreur", "Mot de passe incorrect")
                return
            if not user.has_private_key():
                messagebox.showerror("Erreur", "Clé privée introuvable.")
                return
        else:
            error = self._validate_password(password)
            if error:
                messagebox.showwarning("Mot de passe invalide", error)
                return
            user = User.register(username, password)
            messagebox.showinfo("Compte créé",
                                f"Bienvenue {username} !\n"
                                f"Clé privée : keys/{username}_private.pem")

        self.on_success(user)