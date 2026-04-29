# Messagerie Ekip — Application de messagerie sécurisée

Application de messagerie chiffrée de bout en bout développée en Python, dans le cadre d'un projet de programmation orientée objet axé sur la sécurité des communications.

---

## Contexte

Ce projet a été développé dans le cadre d'un cours de programmation orientée objet et sécurité informatique. L'objectif est de concevoir une application de messagerie où aucun message n'est lisible en clair, même par quelqu'un ayant un accès direct à la base de données. Chaque message est chiffré côté client avant d'être transmis, et seul le destinataire peut le déchiffrer grâce à sa clé privée stockée localement.

---

## Fonctionnalités

- Chiffrement de bout en bout des messages texte (RSA-OAEP)
- Envoi et réception d'images chiffrées (chiffrement hybride AES-256 + RSA)
- Authentification par mot de passe hashé et salé (SHA-256)
- Génération automatique de paires de clés RSA à l'inscription
- Durée de vie configurable des messages (TTL)
- Suppression automatique après lecture ou après expiration
- Interface graphique avec navigation par conversations
- Rafraîchissement automatique des messages

---

## Stack technique

| Composant | Technologie |
|---|---|
| Langage | Python 3.12 |
| Interface graphique | Tkinter |
| Base de données | MySQL (via mysql-connector-python) |
| Chiffrement asymétrique | RSA-OAEP — bibliothèque `cryptography` |
| Chiffrement symétrique | AES-256-CBC — bibliothèque `cryptography` |
| Hachage des mots de passe | SHA-256 — bibliothèque `hashlib` |
| Traitement des images | Pillow |

---

## Installation

### Prérequis

- Python 3.12 ou supérieur
- Un serveur MySQL local (XAMPP, WAMP ou autre)

### Dépendances

```bash
pip install cryptography mysql-connector-python pillow
```

### Base de données

Créer une base de données MySQL nommée `messagerie_poo` et y exécuter le script suivant :

```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    public_key TEXT NOT NULL
);

CREATE TABLE conversations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at DATETIME DEFAULT NOW()
);

CREATE TABLE messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    conversation_id INT,
    sender_id INT,
    recepient_id INT,
    encrypted_content TEXT,
    ttl_seconds INT DEFAULT NULL,
    read_count INT DEFAULT 0,
    sent_at DATETIME,
    is_image TINYINT(1) DEFAULT 0,
    image_data LONGBLOB DEFAULT NULL,
    aes_key_enc VARBINARY(512) DEFAULT NULL
);
```

### Lancement

```bash
python main.py
```

---

## Structure du projet
projet/
├── main.py                  # Point d'entrée, navigation entre les écrans
├── config.py                # Constantes, connexion base de données
├── models.py                # Classes User, Message, Conversation
└── ui/
├── widgets.py           # Composants Tkinter réutilisables
├── login.py             # Ecran de connexion / inscription
├── conversations.py     # Ecran liste des conversations
└── chat.py              # Ecran de chat

---

## Architecture

### Paradigme

L'application suit les principes de la programmation orientée objet. Chaque entité métier est encapsulée dans une classe dédiée avec ses propres responsabilités.

### Navigation
LoginScreen  →  ConversationsScreen  →  ChatScreen
↑                      |
└──────────────────────┘
bouton retour

### Chiffrement des messages texte
Expéditeur                          Destinataire
|                                    |
|-- clé publique destinataire ------>|
|                                    |
|  chiffre(message, clé_publique)    |
|        = message_chiffré           |
|                                    |
|-- message_chiffré (BDD) ---------> |
|                                    |
|              déchiffre(message_chiffré, clé_privée)
|                                    |
|                              message en clair

### Chiffrement des images (hybride)

génère clé_AES (aléatoire, 256 bits)
chiffre image avec clé_AES  →  image_chiffrée (AES-256-CBC)
chiffre clé_AES avec clé_publique_destinataire  →  clé_AES_chiffrée (RSA)
stocke image_chiffrée + clé_AES_chiffrée en base

Destinataire :
5. déchiffre clé_AES_chiffrée avec sa clé_privée  →  clé_AES
6. déchiffre image_chiffrée avec clé_AES  →  image originale

---

## Sécurité

### Ce qui est protégé

- Les messages ne sont jamais stockés en clair en base de données.
- Les mots de passe ne sont jamais stockés en clair.
- La clé privée ne quitte jamais la machine de l'utilisateur.
- Même avec un accès complet à la base de données, les messages restent illisibles sans la clé privée locale.

### Limites connues

- Le sel utilisé pour le hachage des mots de passe est statique (identique pour tous les utilisateurs). Un sel unique par utilisateur serait plus robuste.
- Les messages envoyés ne sont pas déchiffrables par l'expéditeur (la copie chiffrée est destinée uniquement au destinataire). Une double chiffrement côté expéditeur permettrait d'afficher l'historique complet.
- La clé privée est stockée en clair sur le disque local, sans chiffrement par passphrase.

---

## Classes principales

### User
Gère l'authentification, la génération et le chargement des clés RSA.

### Message
Gère le chiffrement, le déchiffrement, le TTL et la suppression des messages texte et images.

### Conversation
Gère la liaison entre deux utilisateurs, la récupération des messages et l'envoi.

---

## Prj      
By Hanine et Chedi
