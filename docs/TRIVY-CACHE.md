# Trivy, cache et droits dans le pipeline

Petit mémo pour comprendre ce qui s'est passé pendant le travail sur la
branche `25-rapport-et-métrique`, et pourquoi le job `sca` a planté deux
fois. À lire si tu touches un jour aux `docker run` de Trivy dans
`.github/workflows/security.yml`.

---

## 1. C'est quoi Trivy, en une phrase ?

Trivy est un scanner de sécurité open source d'Aqua Security. On lui
donne un dossier (ex. `vampi/`) et il regarde le `requirements.txt`, les
Dockerfiles, les binaires… puis il nous dit : *« voici les CVE connues
pour ces versions »*.

Dans SafeOps on l'utilise sur `vampi/` pour détecter les vulnérabilités
des dépendances Python (job `sca` du pipeline).

## 2. C'est quoi une CVE ?

**CVE** = *Common Vulnerabilities and Exposures*. C'est un identifiant
unique mondial pour chaque faille connue, du style `CVE-2024-1234`. Une
même base (`PyJWT 2.6.0` par exemple) peut avoir plusieurs CVE
rattachées, chacune avec une sévérité : `CRITICAL`, `HIGH`, `MEDIUM`,
`LOW` ou `UNKNOWN`.

## 3. Pourquoi Trivy a besoin d'un cache ?

Pour trouver les CVE, Trivy télécharge une **base de données** (environ
140 Mo) qui liste toutes les failles publiques. Ce téléchargement est
lent, donc Trivy le fait **une seule fois** et stocke la base dans un
dossier qu'on appelle *le cache*.

Chemin par défaut du cache : `~/.cache/trivy/` (c'est-à-dire
`$HOME/.cache/trivy/`).

- Quand Trivy tourne en **root** dans un container, `$HOME = /root`,
  donc le cache va dans `/root/.cache/trivy/` → aucun problème,
  root a tous les droits.
- Quand Trivy tourne en **utilisateur non-root**, il faut lui donner un
  endroit où il a le droit d'écrire, sinon il échoue avec
  `permission denied`.

## 4. Pourquoi on fait tourner Trivy en non-root ?

Sans précaution, le `docker run` tourne en root. Résultat : les fichiers
de rapport écrits dans `reports/ci/` appartiennent à `root`, et le
runner GitHub (qui est un utilisateur normal) ne peut pas les lire pour
les uploader en artifact. On est obligé de faire un `sudo chown` après
le scan.

Pour éviter ça, on ajoute `--user "$(id -u):$(id -g)"` au `docker run` :
le processus tourne avec l'UID et le GID du runner, donc les fichiers
produits appartiennent directement au runner.

**Mais** on introduit un nouveau problème : cet utilisateur n'a pas de
home déclaré dans l'image → `$HOME` tombe sur `/` → Trivy essaie de
créer `/.cache` → **permission denied** (seul root peut écrire à la
racine).

## 5. La solution : dire à Trivy où écrire

Deux variables d'environnement passées au `docker run` :

```
-e HOME=/tmp
-e TRIVY_CACHE_DIR=/tmp/.cache/trivy
```

- `HOME=/tmp` → les outils qui regardent `$HOME` (dont Trivy) iront
  chercher leur dossier dans `/tmp`.
- `TRIVY_CACHE_DIR=/tmp/.cache/trivy` → on dit directement à Trivy :
  « ton cache c'est là, pas besoin de deviner ».

Pourquoi `/tmp` ? Parce que dans un container Linux, `/tmp` est
**toujours accessible en écriture à n'importe quel utilisateur**. Pas
de problème de permission possible.

Ceinture + bretelles : on met les deux variables même si une seule
suffirait, pour que le code reste explicite.

## 6. Les deux erreurs qu'on a rencontrées

### Erreur 1 — `mkdir /.cache: permission denied`

**Pourquoi :** on avait `--user` sans `HOME=/tmp` ni
`TRIVY_CACHE_DIR`. Trivy a essayé d'écrire son cache à la racine `/`
et s'est fait rejeter.

**Fix :** ajouter les deux `-e` vus en section 5.

### Erreur 2 — `open reports/ci/.json: no such file`

**Pourquoi :** le nom du rapport (`BASENAME`) était calculé **dans le
même step que le scan**, et transmis aux étapes suivantes par la
toute dernière ligne (`echo "BASENAME=..." >> "$GITHUB_ENV"`). Comme
l'erreur 1 a stoppé le step **avant** cette dernière ligne, la
variable n'a jamais été transmise. Les étapes suivantes (gate,
résumé) ont vu `BASENAME` **vide** → le chemin est devenu
`reports/ci/.json` → fichier inexistant.

**Fix :**

1. Calculer `BASENAME` dans un **step dédié tout en haut**, qui ne
   peut pas rater.
2. Dans les steps qui utilisent le rapport, vérifier d'abord qu'il
   existe (`if [ ! -f "$JSON" ]`) et afficher un message clair si non.

## 7. Règles à retenir pour la suite

- **`--user` sans `HOME` writable = cache impossible pour la plupart
  des outils.** Toujours passer `HOME=/tmp` (ou équivalent) en plus.
- **Les variables de step ne survivent qu'après le succès du step
  qui les définit.** Si une valeur sert à plusieurs steps, la
  calculer dans son propre step en début de job.
- **`if: always()` ne garantit rien de plus que le déclenchement du
  step.** Il faut vérifier soi-même, à l'intérieur, que les
  conditions pour travailler sont réunies (fichier présent, variable
  non vide, etc.).

---

**Fichiers concernés dans le repo :**
- `.github/workflows/security.yml` → job `sca`
- `docker/Dockerfile.ci` → image contenant Trivy + jq
- `docs/PIPELINE.md` → vue d'ensemble du pipeline (section 6)
