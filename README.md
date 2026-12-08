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

---

## Phase 1 — Cartographie de VAmPI

Version étudiée : [erev0s/VAmPI](https://github.com/erev0s/VAmPI), commit `f16052d`. Le code n'est pas encore dans le dépôt.

### C'est quoi VAmPI ?

Une API REST en Python/Flask. On peut créer un compte, se connecter, et ajouter des livres qui ont chacun un « secret ».

La variable `vulnerable` (1 par défaut) active les failles. Même à 0, certaines restent, comme la route de debug.

### Stack

- Python 3.11, Flask 2.2.2, Connexion 2.14.2
- SQLite avec SQLAlchemy
- Authentification par JWT (PyJWT 2.6.0)
- Docker et Docker Compose

### Organisation du code

| Fichier / Dossier | Rôle |
|-------------------|------|
| `app.py` | Lance le serveur |
| `config.py` | Config de la base et clé secrète |
| `openapi_specs/openapi3.yml` | Liste des routes |
| `api_views/` | Code des routes (users, books) |
| `models/` | Tables de la base |

### Fonctionnement

```mermaid
flowchart LR
  C[Client] -- HTTP + JWT --> A[Flask / Connexion]
  A --> V[api_views]
  V --> M[models]
  M --> DB[(SQLite)]
```

On s'inscrit, on se connecte, l'API renvoie un token JWT. Ensuite on envoie ce token pour accéder aux routes protégées.

### Routes

| Route | Token | Rôle |
|-------|-------|------|
| `GET /createdb` | Non | Réinitialise la base |
| `POST /users/v1/register` | Non | Inscription |
| `POST /users/v1/login` | Non | Connexion |
| `GET /users/v1` | Non | Liste des utilisateurs |
| `GET /users/v1/_debug` | Non | Liste avec les mots de passe |
| `GET /me` | Oui | Mon profil |
| `PUT /users/v1/{username}/email` | Oui | Changer l'email |
| `PUT /users/v1/{username}/password` | Oui | Changer le mot de passe |
| `DELETE /users/v1/{username}` | Admin | Supprimer un compte |
| `GET /books/v1` | Non | Liste des livres |
| `POST /books/v1` | Oui | Ajouter un livre |
| `GET /books/v1/{book_title}` | Oui | Lire un livre et son secret |

> ⚠️ `/createdb` et `/_debug` sont accessibles sans être connecté.

### Premier scan Trivy

```bash
trivy fs --scanners vuln,secret,misconfig ../VAmPI
```

**Résultat : 19 problèmes (1 CRITICAL, 8 HIGH, 7 MEDIUM, 3 LOW).** Rapport complet dans `reports/`.

| Catégorie | Détail |
|-----------|--------|
| **Dépendances (15)** | PyJWT 2.6.0 : faille critique permettant de contourner l'authentification → passer en 2.15.0. Flask : 2 failles → passer en 3.1.3. |
| **Dockerfile (3)** | Conteneur tourne en root, pas de `--no-cache`, pas de `HEALTHCHECK`. À corriger en phase 3. |
| **Secret (1)** | JWT d'exemple dans la doc OpenAPI, probablement un faux positif. |

> Trivy ne détecte pas les failles dans le code (injection SQL, accès aux données des autres). Un outil SAST sera utilisé en phase 4.

---

## Bootstrap — Trois filets de sécurité

Ce dépôt documente la mise en place de trois filets de sécurité contre les fuites de secrets, et les résultats de tous les tests réalisés (cas nominaux, variantes, contournements).

| # | Filet | Déclenchement | Fichier |
|---|-------|---------------|---------|
| 1 | **`.gitignore`** | Avant `git add` | `.gitignore` |
| 2 | **Hook pre-commit Gitleaks** | Avant chaque `git commit` local | `.pre-commit-config.yaml` |
| 3 | **GitHub Actions Gitleaks** | À chaque push / pull request | `.github/workflows/gitleaks.yml` |

### Filet 1 — `.gitignore`

Exclut du suivi Git les fichiers typiquement sensibles :

- Fichiers d'environnement (`.env`, `.env.*`)
- Clés et certificats (`*.pem`, `*.key`, `*.p12`, `*.pfx`)
- Fichiers de test sensibles (`secret*.txt`, `*_secret.*`)
- Artefacts Python et IDE

### Filet 2 — Hook pre-commit Gitleaks

Configuré dans `.pre-commit-config.yaml` (Gitleaks v8.30.0).  
Installation locale : `pre-commit install`  
Le hook scanne les fichiers staged avant chaque commit et bloque si un secret est détecté.

### pre-commit 
- faire la commande `pre-commit install`

voici un exemple de ce que pre-commit vérifie :
```
pre-commit run --all-files
	[INFO] Initializing environment for https://github.com/pre-commit/pre-commit-hooks.
	[INFO] Installing environment for https://github.com/pre-commit/pre-commit-hooks.
	[INFO] Once installed this environment will be reused.
	[INFO] This may take a few minutes...
	don't commit to branch...................................................Passed
	check yaml...............................................................Passed
	check json...........................................(no files to check)Skipped
	detect private key.......................................................Passed
	Detect hardcoded secrets.................................................Passed
```

- A chaque commit il y'aura cette vérification, si l'un d'eux en rouge.
exemple : un fichier avec une clé privée (fausse) quand on veut essayer de commit :
``` bash
git add fake_key.py
gc "test: fake key"
	don't commit to branch...................................................Passed
	check yaml...........................................(no files to check)Skipped
	check json...........................................(no files to check)Skipped
	detect private key.......................................................Failed
	- hook id: detect-private-key
	- exit code: 1

	Private key found: fake_key.txt

	Detect hardcoded secrets.................................................Failed
	- hookid: gitleaks
	- exit code: 1

	○
	    │╲
	    │ ○
	    ○ ░
	    ░    gitleaks

	Finding:     REDACTED
	Secret:      REDACTED
	RuleID:      private-key
	Entropy:     4.980773
	File:        fake_key.txt
	Line:        1
	Fingerprint: fake_key.txt:private-key:1

	5:34PM INF 0 commits scanned.
	5:34PM INF scanned ~126 bytes (126 bytes) in 33ms
	5:34PM WRN leaks found: 1
```

- pre-commit pour docker avec Hadolint :
```bash
pre-commit run hadolint-docker --all-files
	[INFO] Initializing environment for https://github.com/hadolint/hadolint.
	Lint Dockerfiles.........................................................Failed
	- hook id: hadolint-docker
	- exit code: 1

	Unable to find image 'ghcr.io/hadolint/hadolint:latest' locally
	latest: Pulling from hadolint/hadolint
	83cf56c1bf8f: Pull complete 
	3c27a54fbbc3: Download complete 
	Digest: sha256:32dac94127fd60b7b7e3fbfc65e1383b9b5e25c9bfd7b8536de7a539fe68a12d
	Status: Downloaded newer image for ghcr.io/hadolint/hadolint:latest
	docker/Dockerfile.brouillon:12 DL3064 warning: Potentially sensitive data should not be used in the `ARG` or `ENV` commands
	vampi/Dockerfile:15 DL3064 warning: Potentially sensitive data should not be used in the `ARG` or `ENV` commands
	vampi/Dockerfile:39 DL3066 info: Non-numeric user-id may not be resolvable by host system
```

## Docker 

### mettre à jour le .env et la clé secrète 
```bash
cd vampi/
cp .env.example .env
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))" > .env
```

### lancer docker 
```bash
docker compose up -d --build
```

### visualisation de docker
```bash
docker compose ps
NAME               IMAGE                    COMMAND                  SERVICE            CREATED          STATUS                   PORTS
vampi-proxy        nginx:alpine             "/docker-entrypoint.…"   nginx              11 minutes ago   Up 8 seconds             0.0.0.0:8080->80/tcp, [::]:8080->80/tcp
vampi-secure       vampi-vampi-secure       "gunicorn --bind 0.0…"   vampi-secure       9 seconds ago    Up 9 seconds (healthy)   5000/tcp
vampi-vulnerable   vampi-vampi-vulnerable   "gunicorn --bind 0.0…"   vampi-vulnerable   9 seconds ago    Up 8 seconds (healthy)   5000/tcp
```

### url des pages de VAmPI
- pour la page vampi-secure : http://localhost:8080/secure/
- pour la page vampi-vulnerable : http://localhost:8080/vulnerable/

## Pipeline — rapports de scan Trivy

À chaque passage du pipeline, le job **SCA – Trivy** produit un rapport complet
sur les dépendances Python de VAmPI, plus un petit tableau résumé.

**Scanners activés :** `vuln` (CVE dans les dépendances), `secret` (tokens/clés codés en dur), `misconfig` (mauvaises configs Dockerfile et docker-compose).

### Voir les chiffres (CVE par sévérité)

Onglet **Actions** → cliquer sur le run → cliquer sur le job **SCA – Trivy**.
Le bloc **Trivy — Résumé des CVE** s'affiche en haut de la page, avec le
nombre de CRITICAL, HIGH, MEDIUM, LOW et UNKNOWN.

### Télécharger le rapport complet

Onglet **Actions** → cliquer sur le run → section **Artifacts** en bas de la
page d'accueil du run → `trivy-reports-<sha>`. L'archive contient deux
fichiers horodatés :

- `trivy-<sha7>-<YYYY-MM-DD>.json` — format machine
- `trivy-<sha7>-<YYYY-MM-DD>.txt` — version lisible humain

Les artifacts sont **conservés 60 jours (2 mois)**.

### Relire un rapport en local

```bash
unzip trivy-reports-*.zip
jq '.Results[].Vulnerabilities[] | {sev: .Severity, id: .VulnerabilityID, pkg: .PkgName}' trivy-*.json
```

> Le job reste rouge tant qu'une CVE HIGH ou CRITICAL est présente, mais le
> rapport et le résumé sont publiés **avant** l'échec — on ne perd jamais les
> chiffres.

---

## Pipeline — rapports SAST (Semgrep)

À chaque passage du pipeline, le job **SAST – Semgrep** produit un rapport
JSON horodaté sur le code source de VAmPI, plus un tableau résumé.

**Règles activées :**| Rule pack | Failles ciblées sur VAmPI ||---|---|| `p/flask` | Routes sans auth (`/_debug`), mass assignment, BOLA, mauvaise config Flask || `p/sql-injection` | Requêtes SQLAlchemy potentiellement non paramétrées || `p/jwt` | Clé secrète faible, algorithme HS256 mal configuré || `p/secrets` | Secrets codés en dur dans le code Python |

### Voir les chiffres (findings par sévérité)

Onglet **Actions** → cliquer sur le run → cliquer sur le job **SAST – Semgrep**.
Le bloc **Semgrep — Résumé des findings SAST** s'affiche en haut de la page,
avec le nombre d'`ERROR`, `WARNING` et `INFO`.

> Semgrep utilise ces niveaux : `ERROR` = problème critique (ex. injection SQL),
> `WARNING` = à corriger, `INFO` = indication à vérifier.

### Télécharger le rapport complet

Onglet **Actions** → cliquer sur le run → section **Artifacts** en bas →
`semgrep-reports-<sha>`. L'archive contient un fichier JSON horodaté :

- `semgrep-<sha7>-<YYYY-MM-DD>.json` — format machine (liste complète des findings)

Les artifacts sont **conservés 60 jours (2 mois)**.

### Lire le rapport en local

```bash
unzip semgrep-reports-*.zip
# Lister tous les findings avec leur sévérité et la règle déclenchée
jq '.results[] | {sev: .extra.severity, rule: .check_id, file: .path, line: .start.line}' semgrep-*.json
# Compter par sévérité
jq '[.results[] | .extra.severity] | group_by(.) | map({sev: .[0], count: length})' semgrep-*.json
```

> Le job reste rouge si Semgrep détecte des findings, mais le rapport et le
> résumé sont publiés **avant** l'échec — les chiffres sont toujours disponibles.

---

## Pipeline — rapports Gitleaks (secrets)

À chaque passage du pipeline, le job **Scan secrets – Gitleaks** produit un
rapport JSON horodaté sur l'ensemble du dépôt, plus un tableau résumé.

### Voir les résultats

Onglet **Actions** → cliquer sur le run → cliquer sur le job
**Scan secrets – Gitleaks**.
Le bloc **Gitleaks — Résumé des secrets détectés** s'affiche en haut, avec
le nombre de secrets par règle (ou ✅ si rien n'est trouvé).

> Gitleaks ne classe pas par CRITICAL/HIGH/LOW : il regroupe par `RuleID`
> (ex. `aws-access-token`, `private-key`, `generic-api-key`…).

### Télécharger le rapport complet

Onglet **Actions** → cliquer sur le run → section **Artifacts** en bas →
`gitleaks-reports-<sha>`. L'archive contient :

- `gitleaks-<sha7>-<YYYY-MM-DD>.json` — liste JSON de chaque secret détecté (secrets caviardés)

Les artifacts sont **conservés 60 jours (2 mois)**.

### Lire le rapport en local

```bash
unzip gitleaks-reports-*.zip
# Lister les secrets par règle et fichier
jq '.[] | {rule: .RuleID, file: .File, line: .StartLine}' gitleaks-*.json
# Compter par règle
jq 'group_by(.RuleID) | map({rule: .[0].RuleID, count: length})' gitleaks-*.json
```

> Si le fichier JSON est vide (`[]`) ou absent, c'est qu'aucun secret n'a été
> trouvé — le job passe au vert.
