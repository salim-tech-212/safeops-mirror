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
