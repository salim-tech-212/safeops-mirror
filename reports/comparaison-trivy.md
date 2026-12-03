# Comparaison des scans Trivy

## 1. Objectif

Cette comparaison présente les résultats du premier scan Trivy réalisé le 30 novembre 2026 et du deuxième scan réalisé le 3 décembre 2026.

L'objectif est d'identifier les évolutions des vulnérabilités, des mauvaises configurations et des secrets détectés dans le dépôt SafeOps.

## 2. Comparaison des vulnérabilités

| Niveau | Premier scan (30/11) | Deuxième scan (03/12) |
|---|---:|---:|
| CRITICAL | 1 | 1 |
| HIGH | 6 | 6 |
| MEDIUM | 6 | 6 |
| LOW | 2 | 2 |
| **Total** | **15** | **15** |

Les vulnérabilités détectées dans les dépendances Python restent identiques en nombre entre les deux analyses.

PyJWT 2.6.0 et Flask 2.2.2 figurent notamment parmi les dépendances présentant des vulnérabilités.

## 3. Comparaison des secrets

| Élément | Premier scan (30/11) | Deuxième scan (03/12) |
|---|---:|---:|
| Secrets détectés | 1 | 0 |

Le premier scan avait détecté un secret de type JWT dans le fichier `openapi3.yml`.

Lors du deuxième scan, aucun secret n'a été détecté.

Cette amélioration est notamment liée au travail réalisé dans l'issue S2-03, qui a permis de traiter le secret identifié lors du premier scan.

Il s'agit de la principale amélioration constatée entre les deux analyses.

## 4. Comparaison des configurations Docker

| Élément | Premier scan (30/11) | Deuxième scan (03/12) |
|---|---:|---:|
| Mauvaises configurations Docker | 3 | 8 |

Lors du premier scan, trois mauvaises configurations étaient détectées sur le Dockerfile analysé :

- DS-0002 (HIGH) : absence d'un utilisateur non-root.
- DS-0025 (HIGH) : absence de l'option `--no-cache` lors de l'installation de paquets Alpine.
- DS-0026 (LOW) : absence d'une instruction HEALTHCHECK.

Le deuxième scan analyse plusieurs Dockerfiles :

- `Dockerfile.multi` : 1 alerte LOW.
- `Dockerfile.single` : 1 alerte HIGH et 1 alerte LOW.
- `docker/Dockerfile.brouillon` : 1 alerte HIGH et 1 alerte LOW.
- `vampi/Dockerfile` : 2 alertes HIGH et 1 alerte LOW.

Le Dockerfile original de VAmPI présente toujours les trois problèmes identifiés lors du premier scan.

Les trois fichiers `Dockerfile.multi`, `Dockerfile.single` et `docker/Dockerfile.brouillon` proviennent du travail de bootstrap. Ils seront supprimés dans le cadre d'une autre issue.

L'augmentation du nombre de mauvaises configurations, qui passe de 3 à 8, s'explique donc notamment par l'élargissement du périmètre d'analyse à ces nouveaux fichiers.

## 5. Conclusion

Les résultats montrent que le nombre de vulnérabilités des dépendances Python reste stable entre les deux scans.

La principale amélioration concerne la détection des secrets : le secret JWT présent dans `openapi3.yml` lors du premier scan n'est plus détecté lors du deuxième, à la suite du travail réalisé dans S2-03.

En revanche, le nombre de mauvaises configurations Docker passe de 3 à 8, principalement en raison de l'ajout de nouveaux Dockerfiles dans le périmètre d'analyse.

Ces résultats permettront de suivre les améliorations de sécurité lors des prochaines étapes du projet SafeOps.

Les rapports détaillés sont conservés dans :

- `reports/trivy-2026-11-30.txt`
- `reports/trivy-2026-12-03.txt`
