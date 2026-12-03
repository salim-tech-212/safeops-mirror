# Anti-patterns de pipeline

**1. Inconvénients d'un pipeline où tout tourne dans un seul job, à la suite ?**
C'est lent car rien ne tourne en parallèle. Et une erreur au début arrête tout, donc on ne voit pas les résultats des autres vérifications.

**2. Durée maximale acceptable pendant le développement ?**
Environ 10 minutes. Au-delà, les développeurs attendent ou ignorent la CI. Ça dépend de la taille du projet, du nombre de tests et de l'utilisation du cache.

**3. Dans quel ordre lancer secrets, SAST, tests et build ?**
Secrets, puis SAST, puis tests, puis build. On commence par ce qui est rapide et grave : inutile de builder du code qui contient une clé qui a fuité.

**4. Risques de télécharger les dépendances depuis Internet à chaque run ?**
C'est lent, et le pipeline casse si le site est en panne. Une version piégée peut aussi arriver sans qu'on le voie (attaque sur la supply chain).

**5. Que peut-il se passer si le tag de actions/checkout@v4 est déplacé en silence ?**
Le tag peut pointer vers du code malveillant qui tourne dans notre CI, avec accès à nos secrets. Il faut fixer l'action sur un SHA de commit.

**6. Autres protections que le SHA contre les changements de la supply chain ?**
Dependabot pour suivre les mises à jour, des lockfiles avec hash, un cache des dépendances, n'autoriser que des actions de confiance, et vérifier les signatures (Cosign).

**7. Risques d'un secret écrit en dur dans un workflow ou dans l'historique ?**
Toute personne qui lit le repo peut le voir, et il reste dans l'historique git même après suppression. Il faut le révoquer et utiliser les GitHub Secrets.

**8. Pourquoi déclarer les permissions du GITHUB_TOKEN ?**
Par défaut, le token peut avoir trop de droits. Si un job est piraté, il peut modifier le repo. On donne le minimum nécessaire, par exemple contents: read.

**9. Un job échoue tôt : faut-il lancer la suite ?**
En production, non : on arrête tout (fail-fast) pour ne rien déployer de cassé. En debug, on peut continuer pour voir toutes les erreurs d'un coup.
