# Comparaison des scans Trivy

## 1. Objectif

Cette comparaison présente les résultats du premier scan Trivy réalisé le 30 novembre 2026 et du deuxième scan réalisé le 3 décembre 2026.

L'objectif est d'identifier les évolutions des vulnérabilités et des mauvaises configurations détectées dans le dépôt SafeOps.

## 2. Comparaison des vulnérabilités

| Niveau | Premier scan (30/11) | Deuxième scan (03/12) |
|---|---:|---:|
| CRITICAL | 1 | 1 |
| HIGH | 6 | 6 |
| MEDIUM | 6 | 6 |
| LOW | 2 | 2 |
| **Total** | **15** | **15** |

Les vulnérabilités détectées dans les dépendances Python reste identiques en nombre entre les deux analyses.

PyJWT 2.6.0 et Flask 2.2.2 figurent notamment parmi les dépendances présentant des vulnérabilités.

## 3. Comparaison des configurations Docker

Lors du premier scan, trois mauvaises configurations étaient détectées sur le Dockerfile analysé :

- DS-0002 (HIGH) : absence d'un utilisateur non-root.
- DS-0025 (HIGH) : absence de l'option `--no-cache` lors de l'installation de paquets Alpine.
- DS-0026 (LOW) : absence d'une instruction HEALTHCHECK.

Le deuxième scan analyse plusieurs Dockerfiles supplémentaires :

- Dockerfile.multi : une alerte LOW.
- Dockerfile.single : une alerte HIGH et une alerte LOW.
- docker/Dockerfile.brouillon : une alerte HIGH et une alerte LOW.
- vampi/Dockerfile : deux alertes HIGH et une alerte LOW.

Le Dockerfile original de VAmPI présente toujours les trois problèmes identifiés lors du premier scan.

Le nombre total d'alertes de configuration augmente principalement parce que le périmètre du deuxième scan comprend davantage de fichiers Docker.

## 4. Conclusion

Les résultats montrent que le nombre de vulnérabilités des dépendances Python reste stable entre les deux scans.

L'analyse couvre désormais plusieurs fichiers Docker, ce qui permet d'identifier des problèmes de configuration supplémentaires.

Les résultats devront être pris en compte lors des prochaines étapes de sécurisation du projet, notamment pour l'utilisation d'un utilisateur non-root et l'ajout de contrôles HEALTHCHECK.

Les rapports détaillés sont conservés dans :

- `reports/trivy-2026-11-30.txt`
- `reports/trivy-2026-12-03.txt`
