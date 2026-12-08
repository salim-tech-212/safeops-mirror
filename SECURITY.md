# Security – Pre-commit Hooks

## 1. Introduction

Ce document présente les hooks de sécurité configurés dans le fichier "pre-commit-config.yaml" du projet SafeOpsCe document présente les hooks de sécurité configurés dans le fichier ".pre-commit-config.yaml" du projet SafeOps.

Ces hooks sont exécutés automatiquement avant chaque commit afin de contrôler certains fichiers, empêcher des erreurs de configuration et limiter les risques de divulgation d'informations sensibles.


## 2. Hooks configurés

### 2.1 no-commit-to-branch

- But : empêcher les commits directs sur la branche principale "main".
- Méthode : vérifier la branche Git active au moment du commit. Si la branche est "main", le hook bloque l'opération.
- Outil : "pre-commit-hooks", version "v5.0.0".
- Limites : ne protège pas contre les modifications directes sur GitHub, les commits réalisés avec "--no-verify" ou les autres méthodes permettant de contourner les hooks locaux.

### 2.2 check-yaml

- But : détecter les erreurs de syntaxe dans les fichiers YAML.
- Méthode : analyser les fichiers YAML concernés pour vérifier que leur structure respecte la syntaxe attendue.
- Outil : "pre-commit-hooks", version "v5.0.0".
- Limites : vérifie principalement la syntaxe. Il ne garantit pas que les configurations soient fonctionnelles, sécurisées ou conformes aux bonnes pratiques.

### 2.3 check-json

- But : détecter les erreurs de syntaxe dans les fichiers JSON.
- Méthode : analyser les fichiers JSON pour vérifier qu'ils respectent le format attendu.
- Outil :"pre-commit-hooks", version "v5.0.0".
- Limites : ne vérifie pas automatiquement la cohérence des données, leur conformité à un schéma JSON ou l'absence d'informations sensibles.

### 2.4 detect-private-key

- But : empêcher l'ajout accidentel de clés privées dans le dépôt.
- Méthode : rechercher dans les fichiers concernés des motifs caractéristiques de clés privées.
- Outil : "pre-commit-hooks", version "v5.0.0".
- Limites : ne détecte pas nécessairement tous les formats de clés ou toutes les formes de secrets. Il ne remplace pas un outil spécialisé dans la détection des secrets.

### 2.5 gitleaks

- But : détecter les secrets susceptibles d'être exposés dans le code ou les fichiers du projet.
- Méthode : analyser les modifications destinées au commit à la recherche de motifs correspondant notamment à des clés API, des jetons d'authentification, des mots de passe ou d'autres identifiants sensibles.
- Outil :"Gitleaks", version "v8.30.0".
- Limites : peut produire des faux positifs ou ne pas reconnaître certains secrets, notamment lorsqu'ils sont obfusqués, chiffrés ou dans un format inconnu. Il ne garantit pas qu'aucun secret ne soit présent dans l'ensemble du dépôt ou dans son historique.

## 3. Limites générales des hooks

Les hooks Pre-commit constituent une protection locale exécutée sur la machine du développeur.

Ils présentent plusieurs limites :

- Ils peuvent être contournés avec l'option "--no-verify".
- Ils doivent être installés et configurés sur chaque environnement de développement.
- Ils ne remplacent pas les contrôles de sécurité réalisés dans une pipeline CI/CD.
- Ils ne garantissent pas l'absence de vulnérabilités dans le projet.
- Ils ne remplacent pas une revue de code ou un audit de sécurité.

Il est donc recommandé de compléter ces contrôles par des analyses automatisées dans la pipeline CI/CD et par une protection des branches sur le dépôt distant.

## 4. Versions utilisées

| Outil | Version |
|---|---|
| pre-commit-hooks | v5.0.0 |
| Gitleaks | v8.30.0 |

## 5. Conclusion

Les cinq hooks configurés permettent de renforcer la sécurité du workflow Git en empêchant les commits directs sur "main", en contrôlant la syntaxe des fichiers YAML et JSON et en détectant certaines informations sensibles.

Ils représentent une première couche de sécurité avant l'intégration de contrôles complémentaires dans la pipeline DevSecOps.

## 6. Analyse des dépendances – Trivy (SCA)

- But : trouver les failles connues (CVE) dans les bibliothèques utilisées par l'application.
- Méthode : SCA (analyse de composants). Trivy lit `requirements.txt` et compare les versions à une base de failles.
- Outil : Trivy v0.76.2 (`trivy fs`).
- Limites : ne lit pas le code de l'application. DVWA donne 0 faille avec Trivy alors qu'elle est très vulnérable : ses failles sont dans son code PHP.

### 6.1 Résultats

| Application | Critical | High | Medium |
|---|---|---|---|
| VAmPI | 1 | 6 | 6 |
| Tiredful-API | 4 | 13 | 14 |
| DVWA | 0 | 0 | 0 |

### 6.2 VAmPI : failles avec un CVSS supérieur à 5

11 failles : 10 dans PyJWT 2.6.0, 1 dans Flask 2.2.2.
Passer PyJWT en 2.15.0 et Flask en 2.2.5 corrige les 11.

| CVE | Paquet | Corrigé en | CVSS | Vecteur | Risque |
|---|---|---|---|---|---|
| CVE-2026-102268 | PyJWT 2.6.0 | 2.14.0 | 9.1 | AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N | On peut fabriquer un faux token et se connecter comme un autre utilisateur. |
| CVE-2026-102267 | PyJWT 2.6.0 | 2.14.0 | 9.1 | AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N | La clé qui vérifie les tokens peut être remplacée, les faux tokens passent. |
| CVE-2026-102275 | PyJWT 2.6.0 | 2.15.0 | 8.2 | AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:H/A:N | Des données peuvent être modifiées sans compte. |
| CVE-2026-32597 | PyJWT 2.6.0 | 2.12.0 | 7.5 | AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:H/A:N | Des tokens qui devraient être refusés sont acceptés. |
| CVE-2026-101917 | PyJWT 2.6.0 | 2.14.0 | 7.5 | AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H | Un token piégé peut faire planter l'API. |
| CVE-2026-101918 | PyJWT 2.6.0 | 2.15.0 | 7.5 | AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H | Pareil : l'API peut être rendue indisponible. |
| CVE-2023-30861 | Flask 2.2.2 | 2.2.5 | 7.5 | AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N | Un utilisateur peut récupérer la session d'un autre via le cache. |
| CVE-2026-102271 | PyJWT 2.6.0 | 2.14.0 | 7.4 | AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N | La clé publique peut servir à signer des tokens. |
| CVE-2026-48526 | PyJWT 2.6.0 | 2.13.0 | 7.4 | AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N | Plus dur à exploiter, mais les données peuvent être lues et modifiées. |
| GHSA-pxh4-856f-4h89 | PyJWT 2.6.0 | 2.14.0 | 7.4 | AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N | Même type de risque. |
| CVE-2026-102269 | PyJWT 2.6.0 | 2.14.0 | 5.4 | AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:N | Un utilisateur connecté peut lire ou modifier un peu de données. |

Ces failles sont graves pour VAmPI car toute la connexion repose sur les JWT.

### 6.3 SARIF

Le SARIF est un format JSON standard pour partager les résultats des outils de sécurité. Notre fichier : `trivy-report.sarif`.
Intérêt en CI : tous les outils (Trivy, Semgrep, Gitleaks) peuvent écrire ce format, donc GitHub affiche tous les résultats au même endroit (onglet Security), directement sur les lignes de code.

## 7. Analyse du code – Semgrep (SAST)

- But : trouver les erreurs de sécurité dans le code de l'application.
- Méthode : SAST (analyse statique). Semgrep lit le code sans le lancer et applique des règles.
- Outil : Semgrep 1.188.0 (`semgrep scan --config auto`).
- Limites : peut donner des faux positifs, et ne voit pas les failles des bibliothèques.
- Résultats : 85 problèmes dans DVWA (exécution de commandes, injections SQL), 8 dans VAmPI, dont `SECRET_KEY = 'random'` que Gitleaks avait raté, et un Dockerfile sans `USER` (le conteneur tourne en root).

Trivy et Semgrep se complètent : aucun des deux ne suffit seul.

## 8. Stratégie de seuils

**Quels niveaux doivent bloquer le pipeline ?**
CRITICAL et HIGH. Elles sont souvent exploitables à distance et mènent à des vols de données ou de comptes. MEDIUM et LOW sont signalées sans bloquer, sinon le pipeline échouerait tout le temps et l'équipe finirait par le contourner.

**Différence entre un gate bloquant et un gate informatif ?**
Un gate bloquant arrête le pipeline : le code ne peut pas être mergé ou déployé. Un gate informatif affiche les résultats et laisse continuer.

**Une faille n'est pas exploitable dans notre contexte : que faire ?**
On ne baisse pas le seuil pour tout le monde. On ignore seulement cette faille dans `.trivyignore`, avec un commentaire qui explique pourquoi et une date pour la revérifier.

**Quand une faille est-elle acceptable ?**
Quand il n'existe pas encore de correctif, qu'elle n'est pas exploitable chez nous (fonction pas utilisée ou pas exposée) ou que son score est faible, et que la décision est écrite avec une date de revue.

## 9. Sécurité Docker

### 9.1 Objectif

Réduire la surface d'attaque des conteneurs VAmPI, limiter les privilèges accordés à l'application et protéger les informations sensibles.

### 9.2 Protections mises en place

| Protection | Méthode | Objectif |
|---|---|---|
| Construction multi-stage | Deux étapes dans `vampi/Dockerfile` (`builder` et `runtime`) | Séparer l'installation des dépendances de l'image finale. |
| Utilisateur non-root | Utilisateur `app`, UID 10001 | Éviter l'exécution de l'application avec les privilèges administrateur. |
| Permissions limitées | Application appartenant à `root`, dossier `database` accessible en écriture par `app` | Limiter les modifications possibles dans le conteneur. |
| Debug désactivé | `FLASK_DEBUG=0` | Éviter l'exposition des informations de débogage. |
| Vérification de santé | Instruction `HEALTHCHECK` | Vérifier périodiquement la disponibilité de l'API. |
| Protection des secrets | Variable `SECRET_KEY` injectée depuis l'environnement | Éviter d'inscrire directement la clé secrète dans le fichier Compose. |
| Exclusion des fichiers sensibles | `.dockerignore` et `.gitignore` | Exclure les fichiers `.env`, clés et fichiers inutiles. |
| Réseau Docker | Réseau `backend` de type `bridge` | Permettre la communication entre les services sans publier directement les ports des applications. |
| Reverse proxy | Nginx publie le port `8080` et redirige vers les applications | Centraliser l'accès aux deux instances VAmPI. |
| Montage en lecture seule | Configuration Nginx montée avec `:ro` | Empêcher sa modification depuis le conteneur. |

### 9.3 Outils utilisés

- **Docker** : construction et exécution des conteneurs.
- **Docker Compose** : orchestration des services et configuration du réseau.
- **Nginx** : reverse proxy entre les utilisateurs et les applications.
- **Trivy** : analyse des images et de leurs vulnérabilités, secrets et mauvaises configurations.

### 9.4 Vérifications effectuées

- Construction des images Docker réussie.
- Configuration Compose validée avec `docker compose config --quiet`.
- Démarrage des trois conteneurs vérifié avec `docker compose ps`.
- Accès aux deux instances vérifié via Nginx :
  - `/secure/` : instance avec `vulnerable=0`.
  - `/vulnerable/` : instance avec `vulnerable=1`.
- Vérification de l'absence d'accès direct aux ports applicatifs depuis l'hôte.
- Exclusion des fichiers `.env` vérifiée dans `.dockerignore` et `.gitignore`.

### 9.5 Limites

Ces protections réduisent certains risques, mais ne garantissent pas une sécurité complète :

- L'utilisateur non-root reste exposé aux vulnérabilités présentes dans l'application ou ses dépendances.
- L'image `python:3.12-slim` et l'image `nginx:alpine` peuvent contenir des vulnérabilités nécessitant des mises à jour.
- Le réseau Docker `bridge` permet la communication entre les services qui y sont connectés ; il ne constitue pas une isolation complète.
- La variable `SECRET_KEY` reste accessible aux processus autorisés dans le conteneur.
- Le reverse proxy Nginx ne remplace pas un pare-feu applicatif ni une configuration HTTPS.
- Le service vulnérable reste volontairement présent pour les exercices de sécurité.

**Conclusion :** les protections Docker appliquent le principe du moindre privilège, limitent l'exposition des services et réduisent les risques liés à la construction et à l'exécution des conteneurs. Elles doivent être complétées par des mises à jour régulières et des analyses de sécurité.

## 10. Configuration des scanners en CI

### Ce qu'on analyse
On analyse uniquement le dossier `vampi/`. C'est le seul endroit du dépôt qui contient du code Python et des dépendances (`requirements.txt`). Le reste (workflows, documentation, rapports) n'a rien que Semgrep ou Trivy puisse vérifier utilement : l'analyser ne ferait qu'ajouter du bruit.

Les autres risques sont couverts par d'autres outils :
- les secrets, par Gitleaks, sur tout le dépôt et son historique ;
- l'image Docker, par le scan d'image de la chaîne de déploiement.

### Semgrep (analyse du code)
On utilise deux jeux de règles :
- `p/python` : les erreurs de sécurité classiques en Python (injection SQL, commandes système, désérialisation…) ;
- `p/flask` : les pièges propres à Flask (mode debug activé, cookies mal configurés…).

On n'utilise pas `p/secrets`, car Gitleaks fait déjà ce travail, et mieux. Avoir deux outils sur le même sujet donnerait des alertes en double.

Le pipeline échoue dès que Semgrep trouve un problème (option `--error`).

### Trivy (analyse des dépendances)
Trivy cherche les failles connues (CVE) dans les bibliothèques utilisées par VAmPI.

Le pipeline bloque seulement les failles **HIGH** et **CRITICAL** (score CVSS ≥ 7). Ce sont les failles qui peuvent avoir un impact grave, souvent exploitables à distance.

Les failles **MEDIUM** et **LOW** ne bloquent pas, mais elles ne sont pas ignorées : elles apparaissent dans le rapport publié à chaque exécution, et on les traite au cas par cas. Bloquer sur tout rendrait le pipeline rouge en permanence, pour des risques faibles ou impossibles à corriger. L'équipe finirait alors par ne plus regarder les alertes.

### Risque accepté
- CVE-2026-27205 (Flask, LOW) : elle n'est corrigée que dans Flask 3.x, qui n'est pas compatible avec Connexion 2, utilisé par VAmPI. Le risque est faible, donc on l'accepte. À revoir en cas de migration vers Connexion 3.

### Où sont les réglages
Tous ces réglages sont dans `.github/workflows/sec_ci.yml`.
