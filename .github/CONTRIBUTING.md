# Guide de contribution

## 1. Nommage des branches

Format : `<id-issue>-<description-courte-en-kebab-case>`

| Exemple | Usage |
|---|---|
| `42-add-login-page` | nouvelle fonctionnalité liée à l'issue #42 |
| `17-fix-auth-token` | correction de bug liée à l'issue #17 |
| `99-docs-api-reference` | documentation liée à l'issue #99 |

Règles :
- Toujours partir d'une issue GitHub (l'id est obligatoire).
- Minuscules, tirets uniquement, pas d'espaces ni de slashes.
- Pas de préfixes `feature/`, `fix/`, `hotfix/` : l'id d'issue suffit à typer la branche.

---

## 2. Format des commits — Conventional Commits

Format : `<type>(<scope optionnel>): <description courte>`

Types autorisés :

| Type | Usage |
|---|---|
| `feat` | Nouvelle fonctionnalité |
| `fix` | Correction de bug |
| `chore` | Tâches de maintenance (CI, dépendances…) |
| `docs` | Documentation uniquement |
| `refactor` | Refactoring sans changement de comportement |
| `test` | Ajout ou modification de tests |
| `style` | Formatage, lint (pas de logique) |
| `perf` | Amélioration de performance |
| `ci` | Changement de pipeline CI/CD |

Règles :
- Description en minuscules, sans point final.
- Corps du commit (optionnel) séparé du titre par une ligne vide.
- Footer `BREAKING CHANGE:` pour tout changement incompatible.
- Exemple : `feat(auth): add JWT refresh token support`

---

## 3. Processus de PR et de relecture

### Création de la PR

1. Pousser la branche : `git push origin <branche>`.
2. Ouvrir la PR sur GitHub depuis l'interface ou `gh pr create`.
3. Titre de la PR = titre du premier commit (Conventional Commits).
4. Description : remplir le template (`.github/PULL_REQUEST_TEMPLATE.md`).
5. Lier l'issue : `Closes #<id>` dans la description.
6. Assigner au moins **1 relecteur** (reviewer).

### Relecture

- Le relecteur vérifie : fonctionnalité, lisibilité, tests, sécurité, respect des conventions.
- Toute demande de modification bloque le merge.
- Le relecteur approuve via **"Approve"** sur GitHub.

### Merge

- Merge uniquement après **1 approbation** (rule de branche sur `main`).
- Stratégie : **Squash and merge** pour garder un historique `main` propre.
- Supprimer la branche source après merge.
