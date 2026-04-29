import os
import hashlib
import datetime

from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

from config import db, cursor


class User:

    SALT = "coucou"

    def __init__(self, username: str):
        self.username = username
        self.id: int | None = None
        self.public_key_pem: str | None = None

    # ── Auth ──────────────────────────────────────────────────────────────────

    @staticmethod
    def hash_password(password: str) -> str:
        return hashlib.sha256((password + User.SALT).encode()).hexdigest()

    @classmethod
    def login(cls, username: str, password: str) -> "User | None":
        pw_hash = cls.hash_password(password)
        cursor.execute(
            "SELECT id, password_hash, public_key FROM users WHERE username = %s",
            (username,)
        )
        row = cursor.fetchone()
        if row and row[1] == pw_hash:
            user = cls(username)
            user.id = row[0]
            user.public_key_pem = row[2]
            return user
        return None

    @classmethod
    def register(cls, username: str, password: str) -> "User":
        pw_hash = cls.hash_password(password)
        user = cls(username)
        user.generate_keys()
        cursor.execute(
            "INSERT INTO users (username, password_hash, public_key) VALUES (%s, %s, %s)",
            (username, pw_hash, user.public_key_pem)
        )
        db.commit()
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        user.id = cursor.fetchone()[0]
        return user

    @classmethod
    def find(cls, username: str) -> "User | None":
        cursor.execute(
            "SELECT id, public_key FROM users WHERE username = %s", (username,)
        )
        row = cursor.fetchone()
        if not row:
            return None
        user = cls(username)
        user.id = row[0]
        user.public_key_pem = row[1]
        return user

    @classmethod
    def exists(cls, username: str) -> bool:
        cursor.execute("SELECT 1 FROM users WHERE username = %s", (username,))
        return cursor.fetchone() is not None

    # clees - logique importante !!!

    def generate_keys(self):
        # génère une paire RSA 2048 bits et sauvegarde la clé privée en local
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem_private = private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()
        )
        with open(self._private_key_path(), "wb") as f:
            f.write(pem_private)
        self.public_key_pem = private_key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode()

    def load_private_key(self):
        with open(self._private_key_path(), "rb") as f:
            return serialization.load_pem_private_key(f.read(), password=None)

    def get_public_key(self):
        return serialization.load_pem_public_key(self.public_key_pem.encode())

    def _private_key_path(self) -> str:
        return os.path.join("keys", f"{self.username}_private.pem")

    def has_private_key(self) -> bool:
        return os.path.exists(self._private_key_path())

    def __repr__(self):
        return f"<User {self.username} id={self.id}>"


class Message:

    def __init__(self, sender: User, recipient: User,
                 encrypted_content: str, ttl_seconds: int | None = None,
                 read_count: int = 0, sent_at: datetime.datetime | None = None,
                 msg_id: int | None = None,
                 is_image: bool = False,
                 image_data: bytes | None = None,
                 aes_key_enc: bytes | None = None):
        self.id                = msg_id
        self.sender            = sender
        self.recipient         = recipient
        self.encrypted_content = encrypted_content  # hex string
        self.ttl_seconds       = ttl_seconds
        self.read_count        = read_count
        self.sent_at           = sent_at or datetime.datetime.now()
        self._decrypted_cache: str | None = None
        self.is_image          = is_image
        self.image_data        = image_data    #l'image devait etre chiffree sepraement cause on peut pas chifher avec de rsa - donc propre cle :p
        self.aes_key_enc       = aes_key_enc  

    # chiffffreeerrrrr + ajout dans la db

    @classmethod
    def encrypt_and_create(cls, sender: User, recipient: User,
                           plaintext: str, ttl_seconds: int | None,
                           conversation_id: int) -> "Message":
        # chiffre avec la clé publique du destinataire et insère en BDD
        pub_key = recipient.get_public_key()
        encrypted_bytes = pub_key.encrypt(
            plaintext.encode(),
            padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                         algorithm=hashes.SHA256(), label=None)
        )
        encrypted_hex = encrypted_bytes.hex()

        cursor.execute(
            """INSERT INTO messages
               (conversation_id, sender_id, recepient_id,
                encrypted_content, ttl_seconds, read_count, sent_at)
               VALUES (%s, %s, %s, %s, %s, 0, NOW())""",
            (conversation_id, sender.id, recipient.id, encrypted_hex, ttl_seconds)
        )
        db.commit()
        cursor.execute("SELECT LAST_INSERT_ID()")
        msg_id = cursor.fetchone()[0]
        return cls(sender, recipient, encrypted_hex, ttl_seconds,
                   read_count=0, msg_id=msg_id)

    @classmethod
    def encrypt_image_and_create(cls, sender: User, recipient: User,
                                 image_bytes: bytes, ttl_seconds: int | None,
                                 conversation_id: int) -> "Message":
        # chiffrement hybride : AES pour l'image, RSA pour la clé AES
        aes_key = os.urandom(32)   # clé AES-256
        iv      = os.urandom(16)

        cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv),
                        backend=default_backend())
        enc = cipher.encryptor()

        # padding PKCS7 manuel pour que la taille soit un multiple de 16
        pad_len = 16 - (len(image_bytes) % 16)
        padded  = image_bytes + bytes([pad_len] * pad_len)
        encrypted_image = iv + enc.update(padded) + enc.finalize()

        # double chiffremenet go go go 
        pub_key     = recipient.get_public_key()
        aes_key_enc = pub_key.encrypt(
            aes_key,
            padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                         algorithm=hashes.SHA256(), label=None)
        )

        cursor.execute(
            """INSERT INTO messages
               (conversation_id, sender_id, recepient_id,
                encrypted_content, ttl_seconds, read_count, sent_at,
                is_image, image_data, aes_key_enc)
               VALUES (%s, %s, %s, '', %s, 0, NOW(), 1, %s, %s)""",
            (conversation_id, sender.id, recipient.id,
             ttl_seconds, encrypted_image, aes_key_enc)
        )
        db.commit()
        cursor.execute("SELECT LAST_INSERT_ID()")
        msg_id = cursor.fetchone()[0]
        return cls(sender, recipient, "", ttl_seconds,
                   read_count=0, msg_id=msg_id,
                   is_image=True, image_data=encrypted_image,
                   aes_key_enc=aes_key_enc)

    def decrypt_image(self, private_key) -> bytes | None:
        # déchiffre la clé AES avec RSA, puis déchiffre l'image avec AES
        if not self.is_image or not self.image_data or not self.aes_key_enc:
            return None
        try:
            aes_key = private_key.decrypt(
                self.aes_key_enc,
                padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                             algorithm=hashes.SHA256(), label=None)
            )
            iv              = self.image_data[:16]
            encrypted_body  = self.image_data[16:]
            cipher = Cipher(algorithms.AES(aes_key), modes.CBC(iv),
                            backend=default_backend())
            dec     = cipher.decryptor()
            padded  = dec.update(encrypted_body) + dec.finalize()
            pad_len = padded[-1]
            return padded[:-pad_len]
        except Exception:
            return None

    def decrypt(self, private_key) -> str | None:
        if self._decrypted_cache is not None:
            return self._decrypted_cache
        try:
            result = private_key.decrypt(
                bytes.fromhex(self.encrypted_content),
                padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                             algorithm=hashes.SHA256(), label=None)
            ).decode()
            self._decrypted_cache = result
            return result
        except Exception:
            return None

    # fonctionalité : messages qui disoaraissent  et se suppriment 

    def is_expired(self) -> bool:
        if not self.ttl_seconds or self.ttl_seconds <= 0:
            return False
        return (datetime.datetime.now() - self.sent_at).total_seconds() > self.ttl_seconds

    def is_burn_after_read(self) -> bool:
        return self.ttl_seconds == 0

    def time_remaining(self) -> str:
        if not self.ttl_seconds:
            return ""
        remaining = max(0, int(self.ttl_seconds -
                               (datetime.datetime.now() - self.sent_at).total_seconds()))
        h, r = divmod(remaining, 3600)
        m, s = divmod(r, 60)
        return f"{h}h{m:02d}m" if h else f"{m}m{s:02d}s"

    def delete(self):
        cursor.execute("DELETE FROM messages WHERE id = %s", (self.id,))
        db.commit()

    def mark_read(self):
        cursor.execute(
            "UPDATE messages SET read_count = read_count + 1 WHERE id = %s", (self.id,))
        db.commit()

    def __repr__(self):
        return f"<Message id={self.id} from={self.sender.username}>"


class Conversation:

    def __init__(self, conversation_id: int, created_at: datetime.datetime | None = None):
        self.id         = conversation_id
        self.created_at = created_at

    @classmethod
    def list_for_user(cls, user: User) -> list[dict]:
        cursor.execute("""
            SELECT
                u.id, u.username, u.public_key,
                mess.encrypted_content, mess.is_image, mess.sent_at,
                COUNT(CASE WHEN mess.read_count = 0 THEN 1 END) AS unread
            FROM messages mess
            JOIN users u ON u.id = mess.sender_id
            WHERE mess.recepient_id = %s
            AND mess.sent_at = (
                SELECT MAX(m2.sent_at)
                FROM messages m2
                WHERE m2.recepient_id = %s
                    AND m2.sender_id = u.id
            )
            GROUP BY u.id, u.username, u.public_key, mess.encrypted_content, mess.is_image, mess.sent_at
            ORDER BY mess.sent_at DESC
        """, (user.id, user.id))
        rows = cursor.fetchall()
        result = []
        for sender_id, sender_name, sender_pub, content, is_image, sent_at, unread in rows:
            sender = User(sender_name)
            sender.id = sender_id
            sender.public_key_pem = sender_pub  
            result.append({
                "sender":  sender,
                "preview": "[image]" if is_image else "...",
                "sent_at": sent_at,
                "unread":  unread,
            })
        return result

    @classmethod
    def get_or_create(cls, user_a: User, user_b: User) -> "Conversation":
        # cherche une conv existante entre les deux users
        cursor.execute("""
            SELECT DISTINCT mess.conversation_id
            FROM messages mess
            WHERE (mess.sender_id = %s AND mess.recepient_id = %s)
               OR (mess.sender_id = %s AND mess.recepient_id = %s)
            LIMIT 1
        """, (user_a.id, user_b.id, user_b.id, user_a.id))
        row = cursor.fetchone()
        if row:
            cursor.execute(
                "SELECT id, created_at FROM conversations WHERE id = %s", (row[0],))
            conv_row = cursor.fetchone()
            return cls(conv_row[0], conv_row[1])

        cursor.execute("INSERT INTO conversations () VALUES ()")
        db.commit()
        cursor.execute("SELECT LAST_INSERT_ID()")
        return cls(cursor.fetchone()[0])

    def fetch_messages(self, recipient: User) -> list[Message]:
        cursor.execute("""
            SELECT mess.id, mess.sender_id, mess.encrypted_content,
                   mess.ttl_seconds, mess.read_count, mess.sent_at,
                   u.username, u.public_key,
                   mess.is_image, mess.image_data, mess.aes_key_enc
            FROM messages mess
            JOIN users u ON mess.sender_id = u.id
            WHERE mess.conversation_id = %s
              AND mess.recepient_id = %s
            ORDER BY mess.sent_at ASC
        """, (self.id, recipient.id))

        messages = []
        for row in cursor.fetchall():
            msg_id, sender_id, content, ttl, read_count, sent_at, \
                sender_name, sender_pub, is_image, image_data, aes_key_enc = row
            sender = User(sender_name)
            sender.id = sender_id
            sender.public_key_pem = sender_pub
            messages.append(Message(
                sender=sender, recipient=recipient,
                encrypted_content=content, ttl_seconds=ttl,
                read_count=read_count, sent_at=sent_at, msg_id=msg_id,
                is_image=bool(is_image), image_data=image_data,
                aes_key_enc=aes_key_enc
            ))
        return messages

    def send_message(self, sender: User, recipient: User,
                     plaintext: str, ttl_seconds: int | None) -> Message:
        return Message.encrypt_and_create(
            sender, recipient, plaintext, ttl_seconds, self.id)

    def send_image(self, sender: User, recipient: User,
                   image_bytes: bytes, ttl_seconds: int | None) -> Message:
        return Message.encrypt_image_and_create(
            sender, recipient, image_bytes, ttl_seconds, self.id)
        
    

    def __repr__(self):
        return f"<Conversation id={self.id}>"
