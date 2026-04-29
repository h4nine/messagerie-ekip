import mysql.connector
import os

# couleurs
BG       = "#F5F0E8"
SURFACE  = "#EDE8DF"
BORDER   = "#D6CEBC"
ACCENT   = "#8B6F47"
TEXT     = "#3B2F1E"
MUTED    = "#7A6E5F"
DESTRUCT = "#B85C38"
FONT     = ("Georgia", 10)
FONTS    = ("Georgia", 9)

# durées de vie des messages
TTL_OPTIONS = {
    "Permanent":     None,
    "Après lecture": 0,
    "5 secondes":    5,
    "5 minutes":     300,
    "1 heure":       3600,
    "24 heures":     86400,
}

os.makedirs("keys", exist_ok=True)

# connexion base de données
try:
    db = mysql.connector.connect(
        host="localhost", user="root", password="", database="messagerie_poo"
    )
    cursor = db.cursor()
except Exception as e:
    print(f"Erreur connexion : {e}")
    exit()

def ensure_schema():
    # ajoute les colonnes TTL si absentes
    for col, definition in [
        ("ttl_seconds", "INT DEFAULT NULL"),
        ("read_count",  "INT DEFAULT 0"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE messages ADD COLUMN {col} {definition}")
            db.commit()
        except Exception:
            db.rollback()
