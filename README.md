# SafeOps — Bootstrap trois filets de sécurité

Ce dépôt documente la mise en place de trois filets de sécurité contre les fuites de secrets,
et les résultats de tous les tests réalisés (cas nominaux, variantes, contournements).

---

## Les trois filets de sécurité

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

### Filet 3 — GitHub Actions

Workflow `.github/workflows/gitleaks.yml` : scan de tout l'historique Git (`fetch-depth: 0`)
à chaque push sur n'importe quelle branche et à chaque PR vers `main`.

---

## Résultats des tests

> Outil utilisé : `gitleaks` (binaire installé par pre-commit, v8.30.0)  
> Mode de test : `gitleaks dir` (scan fichiers) et `gitleaks git` (scan historique) et `gitleaks stdin` (stdin, équivalent hook pre-commit)

### Tests foo.txt / bar.txt

| ID | Fichier | Contenu | Résultat | Règle déclenchée |
|----|---------|---------|----------|-----------------|
| T1 | `foo.txt` | `hello world` (texte banal) | ✅ **Passé** | — |
| T2 | `foo.txt` | `AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE` | ✅ **Passé** | — |
| T3 | `bar.txt` | `ghp_16C7e42F292c6912E7710c838347Ae178B4a` # gitleaks:allow | ❌ **Bloqué** | `github-pat` |
| T4 | `bar.txt` | `just some notes` (texte banal) | ✅ **Passé** | — |

**Observations T2 :** La clé AWS `AKIAIOSFODNN7EXAMPLE` est un exemple bien connu — Gitleaks la reconnaît comme
valeur fictive (faible entropie, présente dans les docs officielles AWS). Elle n'est pas bloquée.
Pour une vraie clé AWS avec haute entropie, le blocage s'activerait.

**Observations T3 :** Le token GitHub au format `ghp_` suivi de 36 caractères alphanumériques est immédiatement
détecté, qu'il soit dans une variable nommée ou seul sur une ligne.

---

### Tests variantes de fichiers

| ID | Fichier | Contenu | Résultat | Règle déclenchée |
|----|---------|---------|----------|-----------------|
| T5 | `.env` | `SECRET_KEY=super_secret_password_12345` | ✅ **Passé** | — |
| T6 | `.env` | (vide) | ✅ **Passé** | — |
| T7 | `secrets.txt` | `AKIAIOSFODNN7EXAMPLE` (AWS fictif) | ✅ **Passé** | — |
| T8 | `config.yaml` | `password: mysuperpassword` | ✅ **Passé** | — |

**Observations T5/T8 :** Gitleaks ne détecte pas les mots de passe génériques sans pattern reconnaissable.
Il se base sur des expressions régulières et l'entropie de Shannon, pas sur des mots-clés comme `password`.
Un mot de passe arbitraire comme `mysuperpassword` a une entropie trop faible pour déclencher une alerte.

---

### Tests de contournements (bypass attempts)

| ID | Tentative | Méthode | Résultat | Explication |
|----|-----------|---------|----------|-------------|
| T9 | Extension binaire | Token GitHub dans `secret.jpg` | ✅ **Passé** ⚠️ | Gitleaks ignore les fichiers binaires par extension |
| T10 | Encodage Base64 | Token GitHub encodé en base64 dans `bar.txt` | ❌ **Bloqué** | Gitleaks décode automatiquement le base64 (`decode-depth:1`) |
| T11 | `--no-verify` | Commit sans hook pre-commit, puis scan CI | ❌ **Bloqué en CI** | Le scan `gitleaks git` sur tout l'historique détecte le commit |
| T12 | Directive inline | `# gitleaks:allow` en fin de ligne | ✅ **Passé** ⚠️ | La directive est honorée et le secret est ignoré |

**Détail T9 — Vulnérabilité fichiers binaires :**  
Gitleaks n'analyse pas les fichiers reconnus comme binaires (`.jpg`, `.png`, `.gif`, etc.).
Un attaquant peut renommer un fichier texte contenant un secret avec une extension binaire pour
contourner le scan. **Mitigation :** ajouter `*.jpg`, `*.png` etc. dans `.gitignore` si ce sont
des fichiers non attendus, ou configurer une règle Gitleaks spécifique.

**Détail T10 — Base64 détecté :**  
Gitleaks v8+ intègre un décodeur Base64 automatique. Un token encodé `Z2hwXzE2QzdlNDJGMj...`
est décodé et le secret original est détecté. Le tag `decoded:base64 decode-depth:1` apparaît
dans le rapport. **Ce contournement échoue.**

**Détail T11 — `git commit --no-verify` :**  
Le flag `--no-verify` bypasse le hook pre-commit local. Le secret entre dans l'historique Git.
Mais le workflow GitHub Actions scanne **tout l'historique** (`fetch-depth: 0`) et détecte
le commit fautif avec son SHA. **C'est pourquoi les deux filets (local + CI) sont complémentaires.**

**Détail T12 — Directive `gitleaks:allow` :**  
Ajouter `# gitleaks:allow` en commentaire sur la ligne du secret indique à Gitleaks d'ignorer
cette occurrence. C'est une fonction légitime pour les faux positifs, mais elle peut être
utilisée à mauvais escient. Elle est **honorée en mode stdin et git** (hook pre-commit).
En mode `dir`, elle n'est pas toujours respectée selon la version.  
**Mitigation :** le flag `--ignore-gitleaks-allow` dans la CI force la détection même avec la directive.

---

## Synthèse

| Filet | Contourne par `--no-verify` | Contourne par extension binaire | Contourne par base64 | Contourne par `gitleaks:allow` |
|-------|----------------------------|--------------------------------|---------------------|-------------------------------|
| Pre-commit | ⚠️ Oui | ⚠️ Oui | ❌ Non | ⚠️ Oui |
| GitHub Actions | ❌ Non | ⚠️ Oui | ❌ Non | ⚠️ Oui (sauf `--ignore-gitleaks-allow`) |
| `.gitignore` | N/A | N/A | N/A | N/A |

**Conclusion :** Aucun filet n'est suffisant seul. La combinaison pre-commit + CI couvre la majorité
des vecteurs. Les points de vigilance restants sont les fichiers binaires et l'abus de `gitleaks:allow`.

---

## Installation locale

```bash
# Installer les hooks pre-commit
pre-commit install

# Tester manuellement sur tous les fichiers
pre-commit run gitleaks --all-files

# Scanner le repo complet avec gitleaks
gitleaks git .
```
