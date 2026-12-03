# AI-ZTB : le guide complet, de A à Z

> Ce guide explique tout le projet simplement, avec des exemples. Aucune connaissance préalable n'est nécessaire.
> Pour les détails techniques, voir aussi le [README](../README.md), [DOCKER.md](DOCKER.md) et [SPRING_ANGULAR.md](SPRING_ANGULAR.md).

## Sommaire

1. [Le projet en une minute](#1-le-projet-en-une-minute)
2. [Le problème résolu : un exemple concret](#2-le-problème-résolu--un-exemple-concret)
3. [Le trajet d'une demande de recharge](#3-le-trajet-dune-demande-de-recharge)
4. [Les briques du projet (qui fait quoi)](#4-les-briques-du-projet-qui-fait-quoi)
5. [Le Zero Trust : où et comment](#5-le-zero-trust--où-et-comment)
6. [L'intelligence artificielle : où et comment](#6-lintelligence-artificielle--où-et-comment)
7. [La blockchain : où et comment](#7-la-blockchain--où-et-comment)
8. [La MFA (code à 6 chiffres)](#8-la-mfa-code-à-6-chiffres)
9. [Trois exemples complets, chiffres à l'appui](#9-trois-exemples-complets-chiffres-à-lappui)
10. [Les utilisateurs, les rôles et les pages](#10-les-utilisateurs-les-rôles-et-les-pages)
11. [Démarrer l'application, pas à pas](#11-démarrer-lapplication-pas-à-pas)
12. [Faire une démonstration](#12-faire-une-démonstration)
13. [Les tests](#13-les-tests)
14. [Où se trouve quoi dans les dossiers](#14-où-se-trouve-quoi-dans-les-dossiers)
15. [Sécurité : ce qui est en place et les limites](#15-sécurité--ce-qui-est-en-place-et-les-limites)
16. [Petit glossaire](#16-petit-glossaire)

---

## 1. Le projet en une minute

**AI-ZTB** (*AI Zero Trust Blockchain*) protège des **bornes de recharge pour voitures électriques**.

Chaque fois qu'un conducteur veut recharger, le système se pose quatre questions **avant** d'autoriser la charge :

| # | Question | Qui répond |
|---|---|---|
| 1 | **Qui es-tu ?** | Keycloak (identité, mot de passe, MFA) |
| 2 | **Est-ce que cette demande est dangereuse ?** | L'IA, qui donne une note de risque de 0 à 100 |
| 3 | **Les règles t'autorisent-elles ?** | Un smart contract sur la blockchain |
| 4 | **Peut-on prouver la décision plus tard ?** | Le journal blockchain + une copie sur IPFS |

La réponse est toujours l'une de ces trois décisions :

| Décision | Signification | Ce que voit le conducteur |
|---|---|---|
| ✅ **ALLOW** | Risque faible | La charge démarre |
| 🔐 **MFA** | Risque moyen ou appareil inconnu | On lui demande le code à 6 chiffres de son téléphone |
| ⛔ **DENY** | Risque trop élevé ou règle non respectée | La charge est refusée, avec la raison |

**Analogie** : c'est le contrôle de sécurité d'un aéroport, mais **à chaque passage** et pas seulement à l'entrée. Même si vous êtes déjà dans l'aéroport, on revérifie votre carte à chaque porte.

---

## 2. Le problème résolu : un exemple concret

Une borne de recharge est un objet connecté. Sans protection, un pirate pourrait :

- **voler un compte** et recharger aux frais de quelqu'un d'autre ;
- **rejouer** une demande enregistrée (copier-coller une requête qui a déjà fonctionné) ;
- **inonder la borne de requêtes** (attaque DoS) ou **scanner** le réseau pour trouver une faille ;
- **effacer ses traces** en modifiant l'historique.

**Exemple.** Alice habite à Lyon et recharge toujours avec son téléphone. Un matin :

- 08:00, Alice recharge à **Lyon** avec **son téléphone** → tout est normal → **ALLOW**.
- 08:02, quelqu'un utilise son compte depuis **Marseille** (300 km en 2 minutes : impossible en voiture) → **DENY**.
- 09:00, Alice utilise **l'ordinateur d'un ami** → appareil inconnu → **MFA** : elle tape le code de son téléphone → **ALLOW**.
- Toutes ces décisions sont **inscrites dans la blockchain** : impossible de les effacer ou de les modifier sans que cela se voie.

---

## 3. Le trajet d'une demande de recharge

```text
 Alice clique « Démarrer la charge »
        │
        ▼
┌──────────────────┐   jeton de connexion (JWT)   ┌───────────────────┐
│ Site web Angular │ ───────────────────────────▶ │ Backend Java      │  bornes, historique,
│ localhost:4200   │                              │ Spring Boot :8081 │  comptes (PostgreSQL)
└──────────────────┘                              └─────────┬─────────┘
                                                            │ « Alice peut-elle charger ? »
                                                            ▼
                                     ┌──────────────────────────────────────────┐
                                     │ Moteur Zero Trust — Python FastAPI :8000 │
                                     │                                          │
                                     │ 1. Vérifie le jeton (Keycloak)           │
                                     │ 2. Anti-rejeu : nonce + horodatage (Redis)│
                                     │ 3. Note de risque de l'IA (0-100)        │
                                     │ 4. + risque du contexte (lieu, voyage…)  │
                                     │ 5. Demande la décision au smart contract │
                                     │ 6. Vérifie le code MFA si besoin         │
                                     │ 7. Écrit la preuve (disque + IPFS)       │
                                     │ 8. Inscrit l'empreinte sur la blockchain │
                                     └──────────────────────────────────────────┘
                                          │            │             │
                                          ▼            ▼             ▼
                                     Blockchain      Redis         IPFS
                                    (Hardhat :8545) (nonces,    (copie des
                                     3 contrats     attaque)     preuves)
```

En parallèle, le **sniffer** surveille le trafic réseau. S'il détecte une attaque, il le signale dans Redis, et toutes les demandes suivantes sont refusées tant que l'attaque dure.

---

## 4. Les briques du projet (qui fait quoi)

| Service | Technologie | Rôle, en une phrase | Dossier | Adresse |
|---|---|---|---|---|
| `frontend` | Angular 22 | Le site web que voient les utilisateurs | `frontend/` | http://localhost:4200 |
| `backend` | Java 21, Spring Boot | Gère les bornes, les sessions de charge, les comptes | `backend/` | http://localhost:8081 |
| `postgres` | PostgreSQL 17 | Base de données : bornes, historique des charges | — | interne |
| `api` | Python, FastAPI | **Le cerveau Zero Trust** : IA, règles, MFA, preuves | `api/`, `ai/` | http://localhost:8000/docs |
| `keycloak` | Keycloak 26 | Connexion, mots de passe, rôles, jetons | `keycloak/` | http://127.0.0.1:8180 |
| `chain` | Hardhat (Ethereum local) | La blockchain et ses 3 smart contracts | `blockchain/` | http://127.0.0.1:8545 |
| `redis` | Redis 7 | Mémoire rapide : nonces anti-rejeu, état d'attaque | — | interne |
| `ipfs` | Kubo | Copie des preuves, adressée par leur contenu | — | http://localhost:8089 |
| `sniffer` | Python, Scapy | Détecte les attaques réseau (flood SYN) | `scripts/sniffer.py` | — |
| `attacker` | hping3 | Simule une attaque, uniquement pour la démo | `docker/` | — |

Trois services ne tournent qu'une fois au démarrage, puis s'arrêtent : c'est normal.

- `keycloak-init` crée les comptes et applique le thème de connexion.
- `deploy` déploie les smart contracts.
- `seed` inscrit les utilisateurs et leurs appareils sur la blockchain.

---

## 5. Le Zero Trust : où et comment

**Zero Trust = « ne jamais faire confiance, toujours vérifier ».** Être connecté ne suffit pas : chaque demande est contrôlée.

| Principe | Comment le projet l'applique | Où dans le code |
|---|---|---|
| **Vérifier à chaque demande** | Chaque clic « Démarrer la charge » repasse par tous les contrôles | `api/main.py` (`/access`) |
| **Vérifier l'identité** | Jeton signé par Keycloak, vérifié par le backend **et** par l'API | `api/security.py`, `backend/.../SecurityConfig.java` |
| **Tenir compte du contexte** | Lieu, appareil, heure, trafic réseau, refus passés | `api/pdp.py`, `api/request_security.py` |
| **Moindre privilège** | Chaque rôle n'accède qu'à ce qu'il lui faut | smart contract `AccessPolicy` |
| **Micro-segmentation** | Chaque ressource a sa propre règle (charge, facturation, flotte, firmware) | `blockchain/scripts/deploy.js` |
| **Appareils de confiance** | Un appareil inconnu déclenche la MFA | contrat `IdentityRegistry` |
| **Anti-rejeu** | Chaque requête a un identifiant unique (nonce) et une heure ; une copie est refusée | `api/request_security.py` + Redis |
| **Réévaluation** | Une session en cours peut être réévaluée ; si le trafic devient suspect, elle est coupée | `/session/{id}/reverify` |
| **Tout journaliser** | Chaque décision est prouvée et ancrée sur la blockchain | contrat `AuditLog` |

**Exemple d'anti-rejeu.** Un pirate intercepte la requête d'Alice et la renvoie à l'identique 2 secondes plus tard.
Le **nonce** (identifiant unique) est déjà enregistré dans Redis, donc la décision est **DENY** (« nonce déjà utilisé », +100 au risque).
Une requête vieille de plus de 30 secondes est refusée aussi.

---

## 6. L'intelligence artificielle : où et comment

### Où est l'IA ?

| Élément | Emplacement |
|---|---|
| Préparation des données | `ai/preprocess.py` |
| Entraînement et comparaison des modèles | `ai/train.py` |
| Modèle utilisé en direct | `models/risk_bundle.joblib` |
| Code qui calcule la note en direct | `ai/risk.py` (appelé par `api/pdp.py`) |
| Résultats de l'entraînement | `reports/model_comparison.csv`, `reports/metrics.json` |
| Exemples de trafic pour la démo | `data/processed/demo_flows.json` (75 flux) |

### Sur quoi a-t-elle appris ?

Sur **CICEVSE2024**, un jeu de données public de trafic réseau de vraies bornes de recharge (partie EVSE-A).
Chaque « flux réseau » est décrit par **40 caractéristiques** : durée, nombre de paquets, taille des paquets, drapeaux TCP, etc.
L'IA classe chaque flux en 3 catégories :

- **Benign** : trafic normal ;
- **DoS** : attaque par saturation (on inonde la borne) ;
- **Recon** : reconnaissance (un pirate scanne le réseau).

### Trois modèles qui votent ensemble

Pour être plus fiable, la note combine **trois modèles** différents :

| Modèle | Type | Idée simple |
|---|---|---|
| **Random Forest / XGBoost** | supervisé | A appris sur des exemples étiquetés « normal » ou « attaque » |
| **Isolation Forest** | non supervisé | Repère ce qui est **inhabituel**, même jamais vu |
| **Autoencodeur** | non supervisé | Essaie de « recopier » le trafic : s'il y arrive mal, le trafic est anormal |

Une **régression logistique** fusionne les trois avis en une note finale de **0 à 100**.
L'intérêt : un modèle supervisé reconnaît très bien les attaques connues, et les deux autres aident à repérer les attaques nouvelles.

**Résultats sur des données jamais vues pendant l'entraînement** (extrait de `reports/model_comparison.csv`) :

| Modèle | Exactitude | F1 attaque | Trafic normal bien reconnu |
|---|---|---|---|
| XGBoost | 99,99 % | 0,9999 | 96,9 % |
| Random Forest | 99,98 % | 0,9999 | 90,6 % |
| Isolation Forest (seul) | 67,5 % | 0,81 | 93,8 % |
| Autoencodeur (seul) | 33,3 % | 0,50 | 81,3 % |
| **Fusion (utilisée)** | **99,98 %** | **0,9999** | **90,6 %** |

### Du score de l'IA au risque final

```text
risque final = note de l'IA + risque du contexte        (plafonné à 100)
```

| Situation détectée | Points ajoutés |
|---|---|
| Recharge hors de la ville habituelle | +25 |
| Voyage impossible (plus de 150 km/h entre deux recharges) | +50 |
| Refus déjà enregistrés sur la blockchain | +5 par refus (max +20) |
| Requête rejouée, trop vieille ou datée dans le futur | +100 |
| Attaque en cours détectée par le sniffer | L'IA reçoit un flux d'attaque : note ≈ 95-100 |

**Exemple.** Trafic normal, l'IA donne **8**. Alice recharge à **Paris** au lieu de Lyon : +25.
Risque final = 8 + 25 = **33**. La règle de la recharge demande la MFA à partir de 30 : décision **MFA**.

> **À savoir (démo)** : le navigateur ne peut pas transmettre son trafic réseau brut. Le backend envoie donc à l'IA un flux tiré du jeu de démonstration (`ZTB_FLOW_SAMPLE`, « Benign » par défaut). Pendant une vraie attaque, c'est le sniffer qui fait basculer l'IA sur un flux d'attaque.

---

## 7. La blockchain : où et comment

### Pourquoi une blockchain ?

Pour deux choses :

1. **Les règles** ne peuvent être changées que par un compte autorisé, et tout changement est visible.
2. **L'historique** ne peut pas être modifié en cachette, même par un administrateur.

### Les 3 smart contracts (`blockchain/contracts/`)

| Contrat | Rôle | Exemple |
|---|---|---|
| `IdentityRegistry.sol` | Registre des utilisateurs (rôle, actif ou révoqué) et de leurs **appareils de confiance** | « `dev-alice-01` appartient à alice » ; « eve est révoquée » |
| `AccessPolicy.sol` | **Les règles** de chaque ressource et la fonction `evaluate()` qui rend la décision | « `charge:start` : rôle User minimum, MFA dès 30, refus dès 60 » |
| `AuditLog.sol` | **Le journal** : chaque décision avec l'empreinte de sa preuve | « décision n°42 : alice, DENY, risque 80, empreinte 0x9f3a… » |

### Comment le smart contract décide (dans cet ordre)

```text
1. La ressource existe-t-elle et est-elle active ?           sinon DENY
2. L'utilisateur est-il inscrit ?                            sinon DENY (USER_UNKNOWN)
3. L'utilisateur est-il actif (non révoqué) ?                sinon DENY (USER_REVOKED)
4. Son rôle est-il suffisant ?                               sinon DENY (ROLE_TOO_LOW)
5. Est-on dans la plage horaire autorisée ?                  sinon DENY (OUTSIDE_HOURS)
6. Appareil de confiance exigé et absent ?                   alors DENY (DEVICE_UNTRUSTED)
7. Risque ≥ seuil de refus ?                                 alors DENY (RISK_DENY)
8. Risque ≥ seuil MFA ?                                      alors MFA  (RISK_MFA)
9. Appareil inconnu ?                                        alors MFA  (DEVICE_UNKNOWN_MFA)
10. Sinon                                                    ALLOW (OK)
```

### Les règles en place (micro-segments)

| Ressource | Rôle minimum | MFA dès | Refus dès | Heures (UTC) | Appareil de confiance obligatoire |
|---|---|---|---|---|---|
| `charge:start` (démarrer une charge) | User | 30 | 60 | toute la journée | non |
| `charge:stop` (arrêter une charge) | User | 40 | 70 | toute la journée | non |
| `billing:read` (facturation) | User | 30 | 60 | toute la journée | non |
| `fleet:dashboard` (espace flotte) | Fleet | 25 | 55 | 6 h – 22 h | non |
| `admin:firmware` (mise à jour des bornes) | Admin | 20 | 40 | 6 h – 20 h | **oui** |

Les rôles sont ordonnés : **User < Fleet < Admin**.

### La preuve d'intégrité, expliquée simplement

1. Pour chaque décision, l'API écrit une **preuve** : un document JSON avec l'utilisateur, l'appareil, la borne, la note de l'IA, les raisons et la décision.
2. Elle calcule son **empreinte SHA-256**, une sorte d'« empreinte digitale » du document : si on change une seule lettre, l'empreinte change complètement.
3. Cette empreinte est **inscrite dans le contrat `AuditLog`**.
4. Une copie de la preuve est déposée sur **IPFS**, qui la retrouve grâce à son contenu (le **CID**).

**Vérifier une preuve** : dans **Supervision**, l'administrateur clique sur **Vérifier**. L'API recalcule l'empreinte de la preuve et la compare à celle de la blockchain.
Si quelqu'un a modifié le fichier, les deux empreintes ne correspondent plus et l'intégrité est déclarée rompue.

---

## 8. La MFA (code à 6 chiffres)

**MFA** = authentification multifacteur. En plus du mot de passe, on prouve qu'on a **son téléphone**.

**Activation (une seule fois)** :

1. Menu **Sécurité (MFA)** → **Activer la MFA**.
2. Scanner le **QR code** avec Google Authenticator ou Microsoft Authenticator.
3. Taper le premier code affiché pour confirmer.

**Ensuite**, quand une décision **MFA** apparaît, on tape le code du moment et la charge démarre.

**Protections en place** :

- Le secret du QR code n'est montré **qu'une fois, et qu'à son propriétaire**. L'administrateur ne le voit **jamais**.
- Les secrets sont **chiffrés** sur le disque (clé `ZTB_MASTER_KEY` du fichier `.env`).
- Un code accepté **ne peut pas resservir**. Un QR code non confirmé **expire au bout de 10 minutes**.
- **Nouveau téléphone** : on renouvelle avec un code de l'ancien. **Téléphone perdu** : l'administrateur clique **Réinitialiser MFA**.

---

## 9. Trois exemples complets, chiffres à l'appui

### ✅ Exemple 1 : ALLOW

Alice, son téléphone de confiance (`dev-alice-01`), Borne A à **Lyon**, trafic normal.

| Étape | Résultat |
|---|---|
| Jeton Keycloak | valide, rôle User |
| Nonce, horodatage | nouveaux, récents |
| Note de l'IA | 8 |
| Contexte | Lyon = ville habituelle : +0 |
| Risque final | **8** |
| Smart contract `charge:start` | 8 < 30 et appareil de confiance |
| **Décision** | **ALLOW** : la charge démarre ; preuve ancrée sur la blockchain |

### 🔐 Exemple 2 : MFA

Alice, mais depuis l'**ordinateur d'un ami** (appareil inconnu), à Lyon.

| Étape | Résultat |
|---|---|
| Risque final | 8 (rien d'anormal) |
| Smart contract | appareil inconnu : **MFA** (`DEVICE_UNKNOWN_MFA`) |
| Alice tape le code de son téléphone | code valide |
| **Décision** | **ALLOW** (MFA validée) |

### ⛔ Exemple 3 : DENY

Le compte d'Alice est utilisé à **Marseille**, 2 minutes après une recharge à Lyon.

| Étape | Résultat |
|---|---|
| Note de l'IA | 8 |
| Contexte | ville inhabituelle +25 ; voyage impossible +50 |
| Risque final | 8 + 25 + 50 = **83** |
| Smart contract | 83 ≥ 60 : **DENY** (`RISK_DENY`) |
| **Décision** | **DENY** : refus expliqué, enregistré dans l'historique et sur la blockchain |

> 💡 La page d'accueil contient un **simulateur** (section « Simulateur ») qui reproduit ces calculs : changez l'appareil, la ville ou le trafic et regardez la décision changer.

---

## 10. Les utilisateurs, les rôles et les pages

### Comptes de démonstration

| Identifiant | Mot de passe | Rôle | Ville habituelle | À quoi il sert |
|---|---|---|---|---|
| `alice` | `alice123` | Conducteur (User) | Lyon | Recharger, tester ALLOW / MFA / DENY |
| `bob` | `bob123` | Gestionnaire de flotte (Fleet) | Paris | Espace flotte + recharge |
| `root` | `root123` | Administrateur (Admin) | Lyon | Supervision, comptes, politiques |
| `eve` | `eve123` | Conducteur | Lyon | Compte à **révoquer** pendant la démo |

Console d'administration Keycloak : http://127.0.0.1:8180, identifiants `admin` / `admin`.

**Appareils de confiance enregistrés** : `dev-alice-01`, `alice-phone`, `dev-bob-01`, `bob-laptop`, `root-laptop`, `eve-phone`, etc.
Le navigateur crée son propre identifiant d'appareil, inconnu de la blockchain, ce qui déclenche la MFA. Pour tester ALLOW directement : touche F12 → **Application** → **Local Storage** → mettre `ztb_device_id` à `dev-alice-01`, puis recharger la page.

### Ce que chaque rôle voit

| Page | Conducteur | Flotte | Admin |
|---|:-:|:-:|:-:|
| Accueil, inscription, connexion (publiques) | ✅ | ✅ | ✅ |
| **Recharger** (démarrer / arrêter une charge) | ✅ | ✅ | arrêter seulement |
| **Historique** de ses charges | ✅ | ✅ | — |
| **Sécurité (MFA)** | ✅ | ✅ | ✅ |
| **Espace flotte** | — | ✅ | — |
| **Supervision** (statistiques, graphiques, journal blockchain, alertes) | — | — | ✅ |
| **Politiques d'accès** (voir et tester les règles) | — | — | ✅ |
| **Utilisateurs** (créer, réinitialiser la MFA, révoquer) | — | — | ✅ |

### Créer un compte soi-même

Sur http://localhost:4200, bouton **Créer un compte** :

- Le compte est créé **dans Keycloak et sur la blockchain** en même temps (ou pas du tout si une étape échoue).
- Le rôle est **toujours Conducteur**. Les rôles Flotte et Admin sont attribués par un administrateur.
- Le mot de passe doit faire au moins 10 caractères, contenir une lettre et un chiffre, et ne pas contenir l'identifiant.
- Protections contre les robots : un champ piège invisible et une limite d'inscriptions par heure.
- Après l'inscription, on se connecte, puis on active sa MFA.

---

## 11. Démarrer l'application, pas à pas

### Ce qu'il faut installer

**Uniquement Docker Desktop** (avec WSL 2 sous Windows). Java, Node, Python, la base de données… tout tourne dans Docker.
Prévoyez 6 à 8 Go de mémoire pour Docker.

### Première fois

**1. Récupérer le projet**

```powershell
git clone https://github.com/Sultan-zd/archi_0_trust-main.git
cd archi_0_trust-main
```

**2. Créer le fichier de configuration `.env`**

```powershell
Copy-Item .env.example .env
```

**3. Générer la clé de chiffrement MFA** puis la coller après `ZTB_MASTER_KEY=` dans `.env` :

```powershell
docker run --rm python:3.12-slim python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
```

> ⚠️ Sans cette clé, Docker refuse de démarrer avec le message « Ajoutez ZTB_MASTER_KEY dans le fichier .env ». Le fichier `.env` n'est jamais envoyé sur GitHub.

**4. Lancer tout le projet**

```powershell
docker compose up --build
```

La première fois, comptez 10 à 20 minutes, le temps que Docker télécharge et construise tout. Les fois suivantes sont beaucoup plus rapides.

**5. Vérifier que tout tourne** (dans un deuxième terminal)

```powershell
docker compose ps
```

Les services doivent être `running`. Pour `keycloak-init`, `deploy` et `seed`, l'état `exited (0)` est normal.

**6. Ouvrir** http://localhost:4200 et se connecter, par exemple avec `alice` / `alice123`.

### Les adresses utiles

| Quoi | Adresse |
|---|---|
| Application | http://localhost:4200 |
| Documentation interactive de l'API Zero Trust | http://localhost:8000/docs |
| Backend | http://localhost:8081/api/health |
| Console Keycloak | http://127.0.0.1:8180 |
| Lire une preuve sur IPFS | http://localhost:8089/ipfs/CID (le CID figure dans la réponse de l'API, champ `ipfs_cid`) |

> Utilisez toujours `localhost` ou `127.0.0.1`, jamais l'adresse IP de la machine, sinon vous obtiendrez l'erreur `401 invalid_token`.

### Arrêter et repartir de zéro

| Besoin | Commande |
|---|---|
| Arrêter (garder les données) | `docker compose down` |
| Tout remettre à zéro | `docker compose down -v` puis `docker compose up --build` |
| Voir les messages d'un service | `docker compose logs -f api` (ou `backend`, `sniffer`…) |
| Après une reconstruction de l'API | `docker compose up -d --force-recreate sniffer` |

### Problèmes fréquents

| Symptôme | Solution |
|---|---|
| `Cannot connect to the Docker daemon` | Démarrer Docker Desktop |
| `port is already allocated` | Un autre programme utilise le port. Pour IPFS, changer `IPFS_GATEWAY_PORT` dans `.env` |
| Erreur sur `ZTB_MASTER_KEY` | Générer la clé (étape 3) et l'ajouter dans `.env` |
| Alice a toujours MFA | C'est normal avec un navigateur inconnu ; voir l'astuce `ztb_device_id` (section 10) |
| « Compte bloqué » après plusieurs essais | Protection anti-force brute : attendre 1 minute |
| Tout est cassé | `docker compose down -v` puis `docker compose up --build` |

---

## 12. Faire une démonstration

Un déroulé de 10 minutes qui montre tout le projet :

1. **Accueil** : présenter le produit et jouer avec le **simulateur**.
2. **Inscription** : créer un compte, voir la jauge de solidité du mot de passe.
3. **alice** : **Sécurité (MFA)** → activer la MFA avec un téléphone.
4. **alice** : **Recharger** → borne de Lyon → **MFA** (navigateur inconnu) → taper le code → **ALLOW**.
5. **Attaque réseau** : dans un terminal, lancer
   ```powershell
   docker compose --profile attack run --rm attacker
   ```
   et dans un autre, suivre la détection :
   ```powershell
   docker compose logs -f sniffer
   ```
   Pendant 20 secondes, toute demande est **DENY** (risque 95-100), et un bandeau rouge apparaît en supervision. L'accès revient quelques secondes après.
6. **root** : **Supervision** → statistiques et graphiques → **Vérifier** une preuve dans le journal blockchain.
7. **root** : **Politiques d'accès** → tester `admin:firmware` (règle stricte).
8. **root** : **Utilisateurs** → **Révoquer** eve → eve est refusée partout (`USER_REVOKED`).

---

## 13. Les tests

| Tests | Commande | Ce qu'ils vérifient |
|---|---|---|
| API Python (15 tests) | `docker compose exec api python -m unittest api.test_mfa api.test_request_security` | MFA, anti-rejeu, voyage impossible |
| Scénarios de bout en bout (17) | `docker compose exec api python -m scenarios.run_scenarios` | Toute la chaîne avec les vrais services ; rapport dans `reports/scenarios.json` |
| Backend Java (11 tests) | voir le README, section « Tests backend Spring » | Rôles, décisions, inscription, limite anti-abus |
| Performance | `docker compose exec api python scenarios/benchmark.py` | Temps de réponse ; rapport dans `reports/benchmark.json` |

Les 17 scénarios couvrent notamment : utilisateur légitime, session qui devient suspecte, appareil inconnu, voyage impossible, horodatage expiré, rejeu, attaque DoS, scan, compte révoqué, rôle insuffisant, hors horaires et intégrité du journal.

---

## 14. Où se trouve quoi dans les dossiers

```text
archi_0_trust-main/
├── README.md                 Documentation technique
├── docker-compose.yml        Lance les 13 services en une commande
├── .env.example              Modèle de configuration (copier en .env)
│
├── frontend/                 SITE WEB (Angular)
│   └── src/app/
│       ├── landing/          Page d'accueil (scène 3D, simulateur)
│       ├── public/           Page d'inscription
│       ├── layout/           Barre latérale de l'espace connecté
│       └── pages/            Bornes, historique, MFA, supervision, utilisateurs…
│
├── backend/                  BACKEND MÉTIER (Java Spring Boot)
│   └── src/main/java/…/      Contrôleurs, inscription, sécurité, accès PostgreSQL
│
├── api/                      MOTEUR ZERO TRUST (Python FastAPI)
│   ├── main.py               Les routes : /access, /mfa/*, /audit…
│   ├── pdp.py                La décision : IA + contexte + smart contract
│   ├── mfa.py                Activation et vérification de la MFA
│   ├── crypto.py             Chiffrement des secrets MFA
│   ├── request_security.py   Anti-rejeu, voyage impossible
│   ├── chain.py              Dialogue avec la blockchain
│   └── evidence.py           Preuves : disque + IPFS + empreinte
│
├── ai/                       INTELLIGENCE ARTIFICIELLE
│   ├── preprocess.py         Nettoyage des données
│   ├── train.py              Entraînement et comparaison des modèles
│   └── risk.py               Calcul de la note de risque en direct
├── models/                   Modèles entraînés (risk_bundle.joblib)
├── data/processed/           Exemples de trafic pour la démo
├── reports/                  Résultats (comparaison des modèles, scénarios)
│
├── blockchain/               BLOCKCHAIN (Solidity + Hardhat)
│   ├── contracts/            IdentityRegistry, AccessPolicy, AuditLog
│   └── scripts/deploy.js     Déploiement et règles des micro-segments
│
├── keycloak/themes/ztb/      Design de la page de connexion
├── scripts/                  Initialisation (Keycloak, identités) et sniffer
├── scenarios/                Scénarios automatisés et benchmark
├── docker/                   Images Docker Python et attaquant
└── docs/                     Documentation (dont ce guide)
```

---

## 15. Sécurité : ce qui est en place et les limites

### En place

- Connexion par **OpenID Connect** (Keycloak) : le mot de passe ne passe jamais par l'application.
- **MFA** par QR code ; secrets **chiffrés** ; codes à usage unique.
- **Protection contre la force brute** : compte bloqué 60 secondes après 5 échecs, durée qui double jusqu'à 15 minutes.
- **Anti-rejeu** : nonce unique et horodatage (30 s dans le passé, 5 min dans le futur pour tolérer un décalage d'horloge).
- **Détection d'attaque réseau** en temps réel.
- **Moindre privilège** et **micro-segmentation** par smart contract.
- **Journal infalsifiable** : empreintes sur la blockchain, copie des preuves sur IPFS (nœud **local**, pour ne rien publier sur le réseau public).
- **Inscription** protégée : rôle imposé, mot de passe solide, piège à robots, limite par heure.

### Limites (c'est un projet de démonstration)

- **Mots de passe de démo** dans le code (`admin/admin`, `change-me`, comptes `alice123`…), et une clé blockchain de test publique.
- **Pas de HTTPS** : tout est en HTTP local.
- La blockchain **Hardhat est éphémère**, et Keycloak ne garde pas ses données si on recrée son conteneur.
- L'IA note un **flux de démonstration** et non le trafic réel du navigateur (voir section 6).
- L'identifiant d'appareil est stocké dans le navigateur, donc copiable. En production, il faudrait des **passkeys** ou des certificats.
- Aucun e-mail n'est envoyé (pas de serveur SMTP).

---

## 16. Petit glossaire

| Mot | Explication simple |
|---|---|
| **Zero Trust** | Ne jamais faire confiance par défaut : chaque demande est vérifiée |
| **JWT (jeton)** | « Badge » numérique signé par Keycloak qui prouve qui vous êtes |
| **MFA / TOTP** | Code à 6 chiffres qui change toutes les 30 secondes sur votre téléphone |
| **Smart contract** | Programme stocké sur la blockchain, que personne ne peut modifier en cachette |
| **Hash / empreinte SHA-256** | « Empreinte digitale » d'un fichier : un seul caractère modifié change tout |
| **IPFS / CID** | Stockage où un fichier est retrouvé grâce à son contenu (le CID) |
| **Nonce** | Numéro unique par requête, pour empêcher de la rejouer |
| **DoS** | Attaque qui inonde un service pour le saturer |
| **Recon** | Reconnaissance : un pirate scanne le réseau pour trouver une faille |
| **SYN flood** | Type de DoS : des milliers de demandes de connexion à la seconde |
| **Micro-segmentation** | Chaque ressource a sa propre règle d'accès |
| **Moindre privilège** | Chacun n'a que les droits strictement nécessaires |
| **Révocation** | Coupure définitive des accès d'un compte |
