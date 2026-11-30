# SafeOps

Projet DevSecOps : sécurisation du cycle de vie de l'application VAmPI.

## Cartographie de VAmPI (phase 1 : inspection)

> Version analysée : [erev0s/VAmPI](https://github.com/erev0s/VAmPI), commit `f16052dce83f05847133ec98f01c5193a41de7d8` (7 avril 2026).
> Le code de VAmPI n'est **pas** ajouté à ce dépôt à cette étape : il a été lu dans un clone séparé.

### 1. Présentation

VAmPI (*Vulnerable API*) est une API REST écrite en Python/Flask, **volontairement vulnérable**. Elle sert à tester des outils de sécurité et à apprendre les failles du [OWASP API Security Top 10](https://owasp.org/API-Security/).

Elle gère deux types de données : des **utilisateurs** (inscription, connexion, modification) et des **livres** qui contiennent un champ « secret » propre à chaque utilisateur.

Un interrupteur global, la variable d'environnement `vulnerable` (lue dans `app.py`), active (`1`, valeur par défaut) ou désactive (`0`) la plupart des failles. Certaines restent présentes même avec `vulnerable=0` (endpoint de debug, mode debug Flask, clé secrète faible...).

### 2. Stack technique

| Élément | Technologie | Version (au commit analysé) | Source |
|---|---|---|---|
| Langage | Python | 3.11 (image `python:3.11-alpine`) | `Dockerfile` |
| Framework web | Flask | 2.2.2 | `requirements.txt` |
| Couche API / routage | Connexion (+ Swagger UI) | 2.14.2 | `requirements.txt` |
| Contrat d'API | OpenAPI 3.0.1 | - | `openapi_specs/openapi3.yml` |
| ORM | SQLAlchemy / Flask-SQLAlchemy | 2.0.2 / 3.0.3 | `requirements.txt` |
| Base de données | SQLite (fichier `database/database.db`) | - | `config.py` |
| Authentification | JWT (HS256) via PyJWT | 2.6.0 | `requirements.txt`, `models/user_model.py` |
| Validation des entrées | jsonschema | 4.17.3 | `requirements.txt`, `api_views/json_schemas.py` |
| Autres dépendances | markupsafe 2.1.2, swagger-ui-bundle (**version non fixée**) | - | `requirements.txt` |
| Conteneurisation | Docker (build multi-étapes), Docker Compose | - | `Dockerfile`, `docker-compose.yaml` |
| CI d'origine | GitHub Actions (build + push sur Docker Hub) | - | `.github/workflows/docker-image.yml` |

### 3. Composants

| Composant | Fichier(s) | Rôle |
|---|---|---|
| Point d'entrée | `app.py` | Lit `vulnerable` et `tokentimetolive`, démarre le serveur sur `0.0.0.0:5000` avec `debug=True` |
| Configuration | `config.py` | Crée l'app Connexion, charge `openapi3.yml`, configure SQLite et la `SECRET_KEY` |
| Contrat OpenAPI | `openapi_specs/openapi3.yml` | Déclare toutes les routes et la fonction Python appelée pour chacune (`operationId`) |
| Vues « main » | `api_views/main.py` | Page d'accueil et (ré)initialisation de la base |
| Vues « users » | `api_views/users.py` | Inscription, connexion, profil, modification, suppression, contrôle du JWT (`token_validator`) |
| Vues « books » | `api_views/books.py` | Liste, ajout et lecture des livres |
| Schémas de validation | `api_views/json_schemas.py` | Schémas JSON des corps de requête |
| Modèles de données | `models/user_model.py`, `models/books_model.py` | Tables `users` (id, username, password, email, admin) et `books` (id, book_title, secret_content, user_id), création/lecture des JWT |
| Base de données | `database/database.db` (créé à l'exécution) | Stockage SQLite local, dans le conteneur |
| Conteneurs | `Dockerfile`, `docker-compose.yaml` | Image `python:3.11-alpine` ; Compose lance 2 instances : `vampi-secure` (port 5001, `vulnerable=0`) et `vampi-vulnerable` (port 5002, `vulnerable=1`) |

### 4. Flux de données

```mermaid
flowchart LR
    C["Client<br/>(navigateur, curl, Postman)"]
    subgraph Conteneur["Conteneur Docker (python:3.11-alpine, port 5000)"]
        CX["Connexion + Flask<br/>routage via openapi3.yml"]
        V["api_views<br/>main / users / books"]
        J["JWT HS256<br/>SECRET_KEY = 'random'"]
        M["models<br/>User / Book (SQLAlchemy)"]
        DB[("SQLite<br/>database/database.db")]
    end
    C -- "HTTP (sans TLS) + JSON<br/>Authorization: Bearer JWT" --> CX
    CX --> V
    V -- "login : crée le token<br/>autres : vérifie le token" --> J
    V --> M
    M -- "requêtes SQL" --> DB
    V -- "réponse JSON" --> C
```

Parcours typique :

1. **Initialisation** : `GET /createdb` vide puis remplit la base avec 3 comptes (`name1`, `name2`, `admin`) et un livre chacun.
2. **Inscription** : `POST /users/v1/register` avec `username`, `password`, `email` → l'utilisateur est enregistré en base (mot de passe **en clair**).
3. **Connexion** : `POST /users/v1/login` → l'API compare le mot de passe et renvoie un **JWT** signé avec la `SECRET_KEY` (durée de vie = `tokentimetolive` secondes).
4. **Appels authentifiés** : le client envoie `Authorization: Bearer <jwt>` ; `token_validator` décode le token et récupère le nom d'utilisateur (`sub`), puis la vue lit ou écrit en base.

Variables d'environnement d'entrée : `vulnerable` (0/1) et `tokentimetolive` (secondes).


### 5. Points d'exposition (routes de l'API)

Port interne `5000` (5001 et 5002 avec Compose). La documentation interactive Swagger UI est aussi exposée sur `/ui/`.

| Méthode | Route | Auth (JWT) | Rôle | Fonction |
|---|---|---|---|---|
| GET | `/` | Non | Message d'accueil, indique si le mode vulnérable est actif | `main.basic` |
| GET | `/createdb` | **Non** | Supprime et recrée la base avec des données de test | `main.populate_db` |
| GET | `/users/v1` | Non | Liste tous les utilisateurs (username, email) | `users.get_all_users` |
| GET | `/users/v1/_debug` | **Non** | Liste tous les utilisateurs **avec mot de passe et statut admin** | `users.debug` |
| POST | `/users/v1/register` | Non | Crée un compte | `users.register_user` |
| POST | `/users/v1/login` | Non | Connexion, renvoie un JWT | `users.login_user` |
| GET | `/me` | Oui | Profil de l'utilisateur connecté | `users.me` |
| GET | `/users/v1/{username}` | Non | Détails d'un utilisateur | `users.get_by_username` |
| DELETE | `/users/v1/{username}` | Oui (admin) | Supprime un utilisateur | `users.delete_user` |
| PUT | `/users/v1/{username}/email` | Oui | Modifie l'email | `users.update_email` |
| PUT | `/users/v1/{username}/password` | Oui | Modifie le mot de passe | `users.update_password` |
| GET | `/books/v1` | Non | Liste tous les livres et leur propriétaire | `books.get_all_books` |
| POST | `/books/v1` | Oui | Ajoute un livre avec un secret | `books.add_new_book` |
| GET | `/books/v1/{book_title}` | Oui | Lit un livre et **son secret** | `books.get_by_title` |
| GET | `/ui/` | Non | Swagger UI (documentation interactive) | Connexion |

### 6. Analyse de sécurité : scan Trivy initial

Commande utilisée sur VAmPI au commit `f16052d` :

```bash
trivy fs --scanners vuln,secret,misconfig --format table ../VAmPI
```

Rapport complet dans `reports/`.

#### Synthèse

| Cible | Type | Total | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|---|---|
| `requirements.txt` | Dépendances vulnérables | 15 | 1 | 6 | 6 | 2 |
| `Dockerfile` | Mauvaises configurations | 3 | 0 | 2 | 0 | 1 |
| `openapi_specs/openapi3.yml` | Secret | 1 | 0 | 0 | 1 | 0 |
| **Total** | | **19** | **1** | **8** | **7** | **3** |

#### Dépendances vulnérables

| Librairie | Version | CVE | Gravité | Version corrigée | Description |
|---|---|---|---|---|---|
| PyJWT | 2.6.0 | CVE-2026-102268 | **CRITICAL** | 2.14.0 | Contournement d'authentification par validation incorrecte de clé publique |
| PyJWT | 2.6.0 | CVE-2026-102267 | HIGH | 2.14.0 | Substitution de clé de vérification via redirections JWKS |
| PyJWT | 2.6.0 | CVE-2026-102271 | HIGH | 2.14.0 | Contournement d'authentification : clés DER acceptées comme clé HMAC |
| PyJWT | 2.6.0 | CVE-2026-32597 | HIGH | 2.12.0 | En-tête `crit` inconnu accepté |
| PyJWT | 2.6.0 | CVE-2026-48526 | HIGH | 2.13.0 | Contournement d'authentification par JWT falsifié |
| PyJWT | 2.6.0 | GHSA-pxh4-856f-4h89 | HIGH | 2.14.0 | Clé HMAC vide acceptée via JWK |
| PyJWT | 2.6.0 | CVE-2026-101917 | MEDIUM | 2.14.0 | Déni de service par amplification de requêtes |
| PyJWT | 2.6.0 | CVE-2026-101918 | MEDIUM | 2.15.0 | Déni de service via JSON très imbriqué |
| PyJWT | 2.6.0 | CVE-2026-102269 | MEDIUM | 2.14.0 | Contournement de révocation de token |
| PyJWT | 2.6.0 | CVE-2026-102270 | MEDIUM | 2.14.0 | Déni de service par regex (ReDoS) |
| PyJWT | 2.6.0 | CVE-2026-102275 | MEDIUM | 2.15.0 | Contournement de vérification via clés OKP |
| PyJWT | 2.6.0 | CVE-2026-48522 | MEDIUM | 2.13.0 | SSRF via PyJWKClient |
| PyJWT | 2.6.0 | CVE-2026-48524 | LOW | 2.13.0 | Déni de service via identifiants de clé non vérifiés |
| Flask | 2.2.2 | CVE-2023-30861 | HIGH | 2.2.5 / 2.3.2 | Fuite possible du cookie de session |
| Flask | 2.2.2 | CVE-2026-27205 | LOW | 3.1.3 | Fuite d'informations par mise en cache des sessions |

#### Mauvaises configurations du Dockerfile

| ID | Gravité | Problème | Correction |
|---|---|---|---|
| DS-0002 | HIGH | Aucun `USER` : le conteneur tourne en root | Ajouter un utilisateur non-root |
| DS-0025 | HIGH | `apk --update add bash nano g++` sans `--no-cache` (ligne 2) | Utiliser `apk add --no-cache` |
| DS-0026 | LOW | Pas d'instruction `HEALTHCHECK` | Ajouter un `HEALTHCHECK` |

#### Secrets

| Fichier | Ligne | Gravité | Type | Analyse |
|---|---|---|---|---|
| `openapi_specs/openapi3.yml` | 193 | MEDIUM | Token JWT | Exemple de réponse dans la documentation de l'API : probable faux positif, à confirmer |

#### Conclusion

- **PyJWT** est le point le plus critique : 13 failles sur 15, dont plusieurs contournements d'authentification. La mise à jour vers **2.15.0** corrige toutes ses failles.
- **Flask** doit passer en **3.1.3**.
- Le **Dockerfile** devra être durci en phase 3 : utilisateur non-root, `--no-cache`, `HEALTHCHECK`.
- Limite : Trivy ne détecte pas les failles de logique du code (injections, contrôles d'accès). Elles seront couvertes par l'analyse SAST en phase 4.


