from tkinter import Tk
from tkinter import simpledialog, messagebox

from config import ensure_schema
from ui.widgets import apply_style
from ui.login import LoginScreen
from ui.conversations import ConversationsScreen
from ui.chat import ChatScreen
from models import User


class App:

    def __init__(self, root: Tk):
        self.root         = root
        self.root.title("Message App")
        self.root.geometry("400x520")
        self.root.resizable(False, False)

        self._current_user: User | None = None

        apply_style()
        ensure_schema()
        self._show_login()

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    # ── Navigation ────────────────────────────────────────────────────────────

    def _show_login(self):
        self._clear()
        LoginScreen(self.root, on_success=self._on_login)

    def _on_login(self, user: User):
        self._current_user = user
        self._show_conversations()

    def _show_conversations(self):
        self._clear()
        ConversationsScreen(
            self.root,
            current_user=self._current_user,
            on_open=self._open_chat,
            on_new=self._new_conversation,
        )

    def _open_chat(self, peer: User):
        self._clear()
        ChatScreen(
            self.root,
            current_user=self._current_user,
            peer=peer,
            on_back=self._show_conversations,
        )

    def _new_conversation(self):
        # demande le nom du destinataire via une petite boîte
        name = simpledialog.askstring(
            "Nouvelle conversation", "Nom d'utilisateur :", parent=self.root)
        if not name:
            return
        name = name.strip()
        if name == self._current_user.username:
            messagebox.showwarning("Attention", "Tu ne peux pas te parler à toi-même.")
            return
        peer = User.find(name)
        if not peer:
            messagebox.showerror("Erreur", f"Utilisateur « {name} » introuvable.")
            return
        self._open_chat(peer)


if __name__ == "__main__":
    root = Tk()
    App(root)
    root.mainloop()
