# Pipeline de sécurité SafeOps – Documentation

Ce document décrit les choix d'outillage et les décisions de design prises
dans le projet **SafeOps** (fork pédagogique de VAmPI) pour la mise en place
du pipeline de sécurité CI/CD.

---

## 1. Concepts – SAST, SCA, scan de secrets

Trois familles d'analyse automatisée tournent dans le pipeline, chacune avec
un rôle précis.

### 1.1 SAST – *Static Application Security Testing*

Analyse **statique** du code source : l'outil lit le code **sans l'exécuter**
et cherche des patterns connus de vulnérabilité (injection SQL, XSS,
désérialisation unsafe, mauvais usage de la crypto, etc.).

- Outil utilisé dans le projet : **Semgrep** `1.188.0`
- Cible : `vampi/` (le code applicatif Python)
- Règles chargées : `p/python` (patterns Python) + `p/secrets` (secrets hardcodés)
- Job GitHub Actions : `sast`

**Analogie :** c'est un relecteur qui connaît par cœur les mauvaises pratiques
du langage et qui lit ton code à la recherche de phrases dangereuses.

### 1.2 SCA – *Software Composition Analysis*

Analyse de la **chaîne de dépendances** : l'outil regarde les librairies
tierces que ton projet utilise (`requirements.txt`, `package-lock.json`, etc.)
et croise leurs versions avec des bases de données publiques de vulnérabilités
(CVE, GHSA, OSV…).

- Outil utilisé dans le projet : **Trivy** `v0.77.0`
- Cible : `vampi/` (en particulier `vampi/requirements.txt`)
- Seuils bloquants : `CRITICAL` et `HIGH`
- Job GitHub Actions : `sca`

Dans SafeOps, Trivy détecte actuellement **7 CVE** (dont 1 CRITICAL) dans
`PyJWT 2.6.0` et `flask 2.2.2` — c'est volontaire côté VAmPI (projet
pédagogique volontairement vulnérable), le job reste donc rouge tant qu'on
ne bump pas les versions.

**Différence clé avec le SAST :** le SAST analyse **ton** code, le SCA
analyse le code **des autres** que tu embarques.

### 1.3 Scan de secrets

Cherche dans le repo (code + historique Git) les éventuels tokens, clés API,
mots de passe oubliés en clair.

- Outil utilisé : **Gitleaks** `v8.30.0`
- Configuration : `.gitleaks.toml`
- `fetch-depth: 0` sur le checkout → scan de **tout l'historique**, pas
  seulement du dernier commit
- Job GitHub Actions : `secrets`

---

## 2. GitHub Packages et GHCR

### 2.1 GitHub Packages, c'est quoi ?

**GitHub Packages** est le service de stockage d'artefacts intégré à GitHub.
Un *package* est tout ce qui n'est pas du code source mais qui est **produit
à partir** du code et qu'on veut distribuer : images Docker, JAR, paquets npm…

C'est l'équivalent de Docker Hub / npmjs.com / Maven Central, hébergé **chez
GitHub** à côté de ton repo.

| Dans un repo tu stockes… | Service GitHub | Analogie |
|---|---|---|
| Du code source | **Repositories** | « Le disque dur du projet » |
| Des artefacts compilés/packagés | **Packages** | « L'entrepôt de livraison » |
| Des binaires versionnés officiels | **Releases** | « La vitrine des versions » |
| Des fichiers temporaires d'un workflow | **Actions artifacts** | « Le bureau de la CI » |

### 2.2 GHCR – *GitHub Container Registry*

**GHCR** (`ghcr.io`) est le registre d'**images Docker / OCI** à l'intérieur
de GitHub Packages. C'est lui qui stocke l'image CI du projet.

Nom de notre image :

```
ghcr.io/epitechbachelorpromo2027/safeops-ci
```

Tags poussés par le workflow :

- `ghcr.io/.../safeops-ci:<sha>` → une image unique par commit (immuable)
- `ghcr.io/.../safeops-ci:latest` → pointeur mouvant vers la dernière version

### 2.3 Pourquoi on en a besoin dans SafeOps

Sans GHCR, l'image CI construite par le job `docker-build` reste dans le cache
Docker **local** du runner qui l'a buildée. Comme l'organisation utilise
**plusieurs runners self-hosted**, les autres jobs (`secrets`, `sast`, `sca`)
tombent souvent sur un runner différent et n'ont pas accès à l'image →
erreur `Unable to find image 'safeops-ci:latest' locally` → `exit 125`.

Avec GHCR :

1. `docker-build` **pousse** l'image sur `ghcr.io` après le build
2. Chaque job de scan fait un `docker pull` depuis `ghcr.io`
3. N'importe quel runner peut accéder à l'image → le pipeline marche

### 2.4 Bénéfices concrets au-delà du bug

**a) Reproductibilité parfaite**
Chaque commit a son image taggée avec `${{ github.sha }}`. Pour rejouer
exactement le scan d'un commit ancien :

```bash
docker pull ghcr.io/epitechbachelorpromo2027/safeops-ci:4c4762a1a8...
```

Mêmes versions de Semgrep, Gitleaks et Trivy qu'au jour J.

**b) Pipeline rapide**
L'image est buildée **une fois**, puis simplement pullée (quelques secondes)
par les 3 jobs de scan au lieu de réinstaller chaque outil à chaque run.

**c) Parité CI ↔ local**
Depuis ta machine, tu peux lancer exactement les mêmes scans que la CI :

```bash
docker pull ghcr.io/epitechbachelorpromo2027/safeops-ci:latest
docker run --rm -v "$(pwd):/workspace" -w /workspace \
  ghcr.io/epitechbachelorpromo2027/safeops-ci:latest \
  semgrep scan --config p/python vampi/
```

Fini le « ça passe sur ma machine mais pas en CI ».

**d) Partage inter-projets**
Si un autre repo de l'org a besoin du même toolkit sécu, il tire directement
`ghcr.io/.../safeops-ci:latest`. Un seul endroit où maintenir les versions
de Semgrep, Trivy et Gitleaks.

**e) Historique & audit**
L'onglet **Packages** de l'org liste toutes les versions de l'image, qui
l'a poussée, quand et depuis quel commit. Utile si on doit prouver
« avec quel Trivy a-t-on scanné la release vX.Y ? ».

**f) Scan de l'image elle-même**
Trivy peut analyser notre propre image CI pour détecter des CVE dans ses
librairies système :

```bash
trivy image ghcr.io/epitechbachelorpromo2027/safeops-ci:latest
```

### 2.5 Authentification

Le workflow s'authentifie à GHCR avec le `GITHUB_TOKEN` automatiquement
fourni par GitHub Actions. Aucun secret à créer manuellement :

```yaml
- name: Login to GHCR
  uses: docker/login-action@74a5d142397b4f367a81961eba4e8cd7edddf772  # v3.4.0
  with:
    registry: ghcr.io
    username: ${{ github.actor }}
    password: ${{ secrets.GITHUB_TOKEN }}
```

Prérequis : `permissions.packages: write` au niveau du workflow **et**
*Settings > Actions > General > Workflow permissions* en *Read and write*
au niveau du repo.

---

## 3. Durcissement du conteneur VAmPI – `USER app` → `USER 10001:10001`

### 3.1 Contexte

Dans `vampi/Dockerfile`, un utilisateur non-root est créé puis activé avec
`USER`. Avant le durcissement :

```dockerfile
RUN groupadd --system --gid 10001 app \
    && useradd  --system --uid 10001 --gid app app
...
USER app
```

Après :

```dockerfile
USER 10001:10001
```

**Fonctionnellement c'est le même utilisateur** (même UID, même GID). Ce qui
change, c'est la **façon** de le référencer.

### 3.2 Pourquoi un UID numérique est préférable

Avec `USER app`, Docker doit résoudre le nom `app` en lisant `/etc/passwd`
dans l'image. Trois situations où cette résolution pose problème :

**a) Scans de sécurité / policies**

Des outils comme `hadolint`, OPA, Kyverno ou le propre check de Kubernetes
`runAsNonRoot: true` vérifient que le conteneur ne tourne pas en root
**sans monter l'image** et donc sans accès à `/etc/passwd`.

- `USER app` → l'outil ne peut pas garantir que l'UID n'est pas 0
  → warning / policy denied.
- `USER 10001:10001` → UID numérique non-nul visible → ✅ check passé.

C'est exactement ce que **hadolint** signalait avec la règle **DL3066** :

> Non-numeric user-id may not be resolvable by host system

**b) Kubernetes `runAsNonRoot: true`**

```yaml
securityContext:
  runAsNonRoot: true
```

Avec cette directive, Kubernetes refuse de démarrer le pod si l'image ne
déclare pas un UID numérique > 0 :

```
container has runAsNonRoot and image has non-numeric user (app)
```

Avec `USER 10001:10001`, le pod démarre normalement.

**c) Volumes montés depuis l'hôte**

Les permissions de fichiers utilisent l'UID numérique, pas le nom. Déclarer
`USER 10001:10001` rend la correspondance évidente : « ce conteneur tourne
en UID 10001, donc un dossier monté depuis l'hôte doit être `chown 10001:10001` ».

### 3.3 Pourquoi `:10001` et pas juste `10001`

La syntaxe est `USER <uid>:<gid>`.

- `USER 10001` seul → UID 10001, mais **GID par défaut** (souvent `0` = groupe
  `root`). Un process non-root hériterait quand même du groupe root et
  pourrait écrire dans des fichiers `root:root g+w`.
- `USER 10001:10001` → UID **et** GID non-root → pleinement isolé.

### 3.4 Récapitulatif

| Aspect | `USER app` | `USER 10001:10001` |
|---|---|---|
| Utilisateur réel | UID 10001 | UID 10001 (identique) |
| Lisible par Kubernetes / hadolint / OPA | ❌ non | ✅ oui |
| `runAsNonRoot: true` K8s | ❌ bloqué | ✅ OK |
| Perms de volumes hôte | 🤔 à deviner | ✅ clair |
| Dépend de `/etc/passwd` dans l'image | ✅ | ❌ |
| Hadolint DL3066 | ⚠️ warning | ✅ clean |

---

## 4. Synthèse – Comment ça s'articule dans SafeOps

```
┌──────────────────────────────────────────────────────────────────────┐
│                           pre-commit (local)                         │
│  no-commit-to-branch · check-yaml · gitleaks · hadolint              │
└──────────────────────────────────────────────────────────────────────┘
                                 │  git push
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                    .github/workflows/security.yml                    │
│                                                                      │
│   ┌────────────────┐                                                 │
│   │ docker-build   │ build + push ghcr.io/.../safeops-ci:<sha>       │
│   └────────┬───────┘                                                 │
│            │ needs                                                   │
│   ┌────────┴────────────┐                                            │
│   ▼        ▼            ▼                                            │
│ secrets   sast         sca                                           │
│ (gitleaks)(semgrep)  (trivy)   ← docker run sur l'image GHCR         │
└──────────────────────────────────────────────────────────────────────┘
```

- **Local** : `pre-commit` attrape tout de suite les erreurs évidentes
  (secrets, YAML cassé, Dockerfile mal lintable).
- **CI** : les 3 scans (SAST, SCA, secrets) tournent dans la **même image
  reproductible** (`safeops-ci`) stockée sur **GHCR**.
- **Runtime VAmPI** : l'image applicative utilise `USER 10001:10001` pour
  satisfaire les politiques de sécurité des orchestrateurs type Kubernetes.

Chaque brique corrige une classe différente de risque :

| Brique | Risque mitigé |
|---|---|
| Gitleaks | Fuite de secrets dans le code / historique |
| Semgrep (SAST) | Bugs de sécurité dans notre propre code |
| Trivy (SCA) | CVE dans les dépendances tierces |
| GHCR | Reproductibilité des outils de scan entre runners |
| `USER 10001:10001` | Escalade de privilèges depuis le conteneur VAmPI |

---

## 6. Rapports et métriques (job `sca`)

Depuis la branche `25-rapport-et-métrique`, chaque exécution du pipeline
produit un **rapport Trivy complet horodaté** et un **résumé chiffré** lisible
directement dans l'interface GitHub.

### 6.1 Ce qui est produit à chaque run

Le job `sca` écrit **deux fichiers** dans `reports/ci/` sur le runner :

| Fichier | Format | À quoi ça sert |
|---|---|---|
| `trivy-<sha7>-<YYYY-MM-DD>.json` | JSON  | Format machine — diff, archivage, requêtes `jq` |
| `trivy-<sha7>-<YYYY-MM-DD>.txt`  | Table | Version lisible humain (le gros tableau ASCII de Trivy) |

Un seul scan est fait : le `.txt` est produit à partir du `.json` via
`trivy convert`, pour éviter de rescanner.

### 6.2 Où les retrouver dans GitHub

**Les chiffres (résumé par sévérité)**
*Actions* → run → job **SCA – Trivy** → en haut de la page, dans le bloc
**Trivy — Résumé des CVE** :

| Sévérité | Nombre |
|---|---:|
| CRITICAL | n |
| HIGH     | n |
| MEDIUM   | n |
| LOW      | n |
| UNKNOWN  | n |

**Les rapports téléchargeables**
*Actions* → run → **page d'accueil du run** (pas celle du job) → tout en bas,
section **Artifacts** → `trivy-reports-<sha>` → clic pour télécharger un
`.zip` contenant les 2 fichiers. **Rétention : 60 jours (2 mois)**.

### 6.3 Pourquoi le job peut rester rouge mais quand même publier

Le job `sca` est structuré en 4 étapes dans cet ordre :

1. **Trivy – scan + rapport horodaté** — un seul scan JSON + conversion en
   texte via `trivy convert`, le tout écrit dans `reports/ci/`.
2. **Résumé CVE par sévérité** — boucle bash + `jq` sur le JSON, écrit un
   tableau markdown dans `$GITHUB_STEP_SUMMARY`.
3. **Upload des rapports** (`if: always()`) — publie l'artifact
   `trivy-reports-<sha>`.
4. **Gate — échec si CVE HIGH/CRITICAL** (`if: always()`) — relance
   `trivy convert --severity HIGH,CRITICAL --exit-code 1` sur le JSON déjà
   produit. Trivy fait lui-même l'échec si au moins une CVE HIGH/CRITICAL
   est présente.

Conséquence : même quand Trivy détecte un HIGH/CRITICAL (cas actuel sur VAmPI,
dont `PyJWT 2.6.0` et `flask 2.2.2` sont volontairement vulnérables), le job
est rouge **mais** le rapport reste téléchargeable et les chiffres restent
visibles. On n'est jamais aveugle à cause d'un échec.

### 6.4 Relire un rapport en local

Après téléchargement de l'artifact :

```bash
unzip trivy-reports-*.zip
# Toutes les CVE CRITICAL
jq '.Results[].Vulnerabilities[] | select(.Severity=="CRITICAL")
    | {id: .VulnerabilityID, pkg: .PkgName, version: .InstalledVersion, fix: .FixedVersion}' \
   trivy-*.json
# Compte par sévérité
jq '[.Results[].Vulnerabilities[]?.Severity] | group_by(.) | map({sev: .[0], n: length})' \
   trivy-*.json
```

---

## 7. Références

- Semgrep : <https://semgrep.dev/>
- Trivy : <https://trivy.dev/>
- Gitleaks : <https://github.com/gitleaks/gitleaks>
- GitHub Container Registry : <https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry>
- Hadolint DL3066 : <https://github.com/hadolint/hadolint/wiki/DL3066>
- Kubernetes `runAsNonRoot` : <https://kubernetes.io/docs/concepts/security/pod-security-standards/>
