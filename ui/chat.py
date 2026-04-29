import io
import datetime
from tkinter import *
from tkinter import messagebox, ttk, filedialog

from PIL import Image, ImageTk

from config import (BG, SURFACE, BORDER, ACCENT, TEXT, MUTED,
                    DESTRUCT, FONTS, TTL_OPTIONS, cursor, db)
from models import User, Message, Conversation
from ui.widgets import make_entry, make_button


class ChatScreen:

    def __init__(self, root: Tk, current_user: User,
                 peer: User, on_back):
        self.root         = root
        self.current_user = current_user
        self.peer         = peer       # le destinataire
        self.on_back      = on_back    
        self._refresh_job = None
        self._photo_refs  = []

        self._build()
        self.read_messages()
        self._schedule_refresh()

    def _build(self):
        # header avec bouton retour
        hf = Frame(self.root, bg=SURFACE, pady=8)
        hf.pack(fill=X)

        

        Label(hf, text=self.peer.username, bg=SURFACE, fg=TEXT,
              font=("Georgia", 13, "bold")).pack(side=LEFT, padx=8)
        Label(hf, text=f"(session : {self.current_user.username})",
              bg=SURFACE, fg=MUTED, font=FONTS).pack(side=LEFT)

        Frame(self.root, height=1, bg=BORDER).pack(fill=X)

        # zone de saisie — destinataire fixé, pas d'entry "À :"
        cf = Frame(self.root, bg=SURFACE, padx=14, pady=12)
        cf.pack(fill=X)

        r2 = Frame(cf, bg=SURFACE); r2.pack(fill=X, pady=(0, 6))
        Label(r2, text="Msg :", bg=SURFACE, fg=MUTED,
              font=FONTS, width=5, anchor=W).pack(side=LEFT)
        self.msg_entry = make_entry(r2)
        self.msg_entry.pack(side=LEFT, fill=X, expand=True)

        r3 = Frame(cf, bg=SURFACE); r3.pack(fill=X, pady=(0, 10))
        Label(r3, text="TTL :", bg=SURFACE, fg=MUTED,
              font=FONTS, width=5, anchor=W).pack(side=LEFT)
        self.ttl_var = StringVar(value="Permanent")
        ttk.Combobox(r3, textvariable=self.ttl_var,
                     values=list(TTL_OPTIONS.keys()),
                     state="readonly", width=16, font=FONTS).pack(side=LEFT)
        self._ttl_hint = Label(r3, text="", bg=SURFACE, fg=DESTRUCT, font=FONTS)
        self._ttl_hint.pack(side=LEFT, padx=(8, 0))
        self.ttl_var.trace_add("write", self._update_ttl_hint)

        br = Frame(cf, bg=SURFACE); br.pack(fill=X)
        make_button(br, "Envoyer", self.send_message).pack(side=LEFT)
        make_button(br, "Photo", self.send_image,
                    color=ACCENT).pack(side=LEFT, padx=(8, 0))
        make_button(br, "Actualiser", self.read_messages,
                    color=MUTED).pack(side=LEFT, padx=(8, 0))
        make_button(br, "Quitter", self._go_back,
                    color=DESTRUCT).pack(side=LEFT, padx=(8, 0))

        Frame(self.root, height=1, bg=BORDER).pack(fill=X)

        # zone d'affichage des messages
        mf = Frame(self.root, bg=BG)
        mf.pack(fill=BOTH, expand=True, padx=12, pady=8)
        sb = Scrollbar(mf, bg=SURFACE, troughcolor=BG,
                       highlightthickness=0, bd=0)
        sb.pack(side=RIGHT, fill=Y)
        self.chat_display = Text(
            mf, bg=BG, fg=TEXT, font=("Courier", 9),
            relief=FLAT, bd=0, wrap=WORD, yscrollcommand=sb.set,
            state=DISABLED, spacing1=3, spacing3=3, cursor="arrow"
        )
        self.chat_display.pack(fill=BOTH, expand=True)
        sb.config(command=self.chat_display.yview)

        self.chat_display.tag_config("sender",  foreground=ACCENT,   font=("Georgia", 9, "bold"))
        self.chat_display.tag_config("me",      foreground=MUTED,    font=("Georgia", 9, "bold"))
        self.chat_display.tag_config("ttl",     foreground=DESTRUCT, font=("Georgia", 8, "italic"))
        self.chat_display.tag_config("muted",   foreground=MUTED,    font=("Georgia", 8, "italic"))
        self.chat_display.tag_config("divider", foreground=BORDER)

        # barre de statut
        sf = Frame(self.root, bg=SURFACE, pady=3)
        sf.pack(fill=X, side=BOTTOM)
        self._status_lbl = Label(sf, text="", bg=SURFACE,
                                 fg=MUTED, font=("Georgia", 8))
        self._status_lbl.pack()

        self.root.bind("<Return>", lambda e: self.send_message())
        self.msg_entry.focus_set()

    def _go_back(self):
        self.cancel_refresh()
        self.on_back()

    def _update_ttl_hint(self, *_):
        hints = {
            "Permanent":     "",
            "Après lecture": "supprimé après 1 lecture",
            "5 minutes":     "expire dans 5 min",
            "1 heure":       "expire dans 1h",
            "24 heures":     "expire dans 24h",
        }
        self._ttl_hint.config(text=hints.get(self.ttl_var.get(), ""))

    # refresh automat

    def _schedule_refresh(self):
        self._refresh_job = self.root.after(15000, self._auto_refresh)

    def _auto_refresh(self):
        self.read_messages(silent=True)
        self._schedule_refresh()

    def cancel_refresh(self):
        if self._refresh_job:
            self.root.after_cancel(self._refresh_job)
            self._refresh_job = None

    # messages send / read

    def send_message(self):
        text = self.msg_entry.get().strip()
        if not text:
            return

        conversation = Conversation.get_or_create(self.current_user, self.peer)
        ttl = TTL_OPTIONS[self.ttl_var.get()]
        conversation.send_message(self.current_user, self.peer, text, ttl)

        self.msg_entry.delete(0, END)
        self._status_lbl.config(text="Message envoyé.")
        self.read_messages(silent=True)

    def send_image(self):
        path = filedialog.askopenfilename(
            title="Choisir une image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp")]
        )
        if not path:
            return

        with open(path, "rb") as f:
            image_bytes = f.read()

        conversation = Conversation.get_or_create(self.current_user, self.peer)
        ttl = TTL_OPTIONS[self.ttl_var.get()]
        conversation.send_image(self.current_user, self.peer, image_bytes, ttl)

        self._status_lbl.config(text="Image envoyée.")
        self.read_messages(silent=True)

    def read_messages(self, silent=False):
        if not self.current_user.has_private_key():
            if not silent:
                messagebox.showerror("Erreur", "Clé privée introuvable dans keys/")
            return

        try:
            private_key = self.current_user.load_private_key()
        except Exception:
            if not silent:
                messagebox.showerror("Erreur", "Impossible de charger la clé privée")
            return

        # récupère les messages reçus de ce peer + les messages envoyés à ce peer
        cursor.execute("""
            SELECT mess.id, mess.sender_id, mess.recepient_id, mess.encrypted_content,
                   mess.ttl_seconds, mess.read_count, mess.sent_at,
                   u.username, u.public_key,
                   mess.is_image, mess.image_data, mess.aes_key_enc
            FROM messages mess
            JOIN users u ON mess.sender_id = u.id
            WHERE (mess.recepient_id = %s AND mess.sender_id = %s)
               OR (mess.recepient_id = %s AND mess.sender_id = %s)
            ORDER BY mess.sent_at ASC
        """, (self.current_user.id, self.peer.id,
              self.peer.id, self.current_user.id))
        rows = cursor.fetchall()

        now = datetime.datetime.now()

        # supprime les messages expirés (reçus uniquement)
        expired_ids = [
            row[0] for row in rows
            if row[4] and row[4] > 0 and row[6]
            and row[2] == self.current_user.id   # recepient_id == moi
            and (now - row[6]).total_seconds() > row[4]
        ]
        if expired_ids:
            cursor.execute(
                f"DELETE FROM messages WHERE id IN ({','.join(['%s']*len(expired_ids))})",
                expired_ids
            )
            db.commit()
            rows = [r for r in rows if r[0] not in expired_ids]

        self.chat_display.config(state=NORMAL)
        self.chat_display.delete("1.0", END)
        self._photo_refs.clear()

        if not rows:
            self.chat_display.insert(END, "Aucun message.\n", "muted")
        else:
            for row in rows:
                msg_id, sender_id, recepient_id, content, ttl, \
                    read_count, sent_at, sender_name, sender_pub, \
                    is_image, image_data, aes_key_enc = row

                i_am_sender = (sender_id == self.current_user.id)

                sender = User(sender_name)
                sender.id = sender_id
                sender.public_key_pem = sender_pub

                recipient = self.peer if i_am_sender else self.current_user

                msg = Message(
                    sender=sender, recipient=recipient,
                    encrypted_content=content, ttl_seconds=ttl,
                    read_count=read_count, sent_at=sent_at, msg_id=msg_id,
                    is_image=bool(is_image), image_data=image_data,
                    aes_key_enc=aes_key_enc
                )

                time_str = sent_at.strftime("%H:%M") if sent_at else ""
                label    = f"moi  {time_str}" if i_am_sender else f"{sender_name}  {time_str}"
                tag      = "me" if i_am_sender else "sender"
                self.chat_display.insert(END, f"{label}\n", tag)

                if msg.is_image:
                    # les images envoyées ne sont pas déchiffrables (clé privée du destinataire)
                    if i_am_sender:
                        self.chat_display.insert(END, "  [image envoyée]\n", "muted")
                    else:
                        img_bytes = msg.decrypt_image(private_key)
                        if img_bytes:
                            img = Image.open(io.BytesIO(img_bytes))
                            img.thumbnail((200, 200))
                            photo = ImageTk.PhotoImage(img)
                            self._photo_refs.append(photo)
                            self.chat_display.image_create(END, image=photo, padx=4)
                            self.chat_display.insert(END, "\n")
                        else:
                            self.chat_display.insert(END, "  [image illisible]\n", "muted")
                else:
                    if i_am_sender:
                        # les messages envoyés sont chiffrés pour le destinataire,
                        # on ne peut pas les déchiffrer — on affiche un placeholder
                        self.chat_display.insert(END, "  [message envoyé]\n", "muted")
                    else:
                        decrypted = msg.decrypt(private_key)
                        if decrypted is None:
                            continue
                        self.chat_display.insert(END, f"  {decrypted}\n")

                if not i_am_sender:
                    if msg.is_burn_after_read():
                        self.chat_display.insert(END, "  * supprimé après lecture\n", "ttl")
                        msg.delete()
                    elif ttl:
                        self.chat_display.insert(
                            END, f"  * {msg.time_remaining()} restantes\n", "ttl")
                        msg.mark_read()

                self.chat_display.insert(END, "─" * 44 + "\n", "divider")

        self.chat_display.config(state=DISABLED)
        self.chat_display.see(END)
        self._status_lbl.config(text=f"Actualisé à {now.strftime('%H:%M:%S')}")
