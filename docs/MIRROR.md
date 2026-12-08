### 📘 Le repo miroir `safeops-mirror` - ce que c’est, pourquoi, comment l’utiliser

Salut à vous deux 👋

Comme l’école nous bloque l’onglet **Security** sur le repo GitHub Epitech, j’ai créé un **repo miroir** sur mon compte perso :

👉 **[https://github.com/salim-tech-212/safeops-mirror](https://github.com/salim-tech-212/safeops-mirror)** (public, lecture pour tout le monde)

#### À quoi il sert

C’est une **copie automatique** du repo école. Son seul but : nous donner accès à l’onglet **Security** de GitHub (Dependabot, Secret scanning, Code scanning) qu’on ne peut pas activer côté Epitech. Les rapports Trivy / Semgrep / Gitleaks s’affichent là-bas et c’est ce qu’on pourra montrer à la soutenance.

#### Ce que vous devez faire

**Rien de spécial.** Vous continuez à bosser **exactement comme avant** : clone, branches, PR, push, tout se passe sur le repo école (`origin`). C’est Salim qui se charge de re-synchroniser le miroir régulièrement avec une seule commande.

#### Ce que vous ne devez PAS faire

- ❌ **Ne pas cloner le miroir pour travailler dessus.** Le miroir est écrasé à chaque resync : vos commits seraient perdus.
- ❌ **Ne pas ajouter le miroir comme remote dans votre repo local**, sauf si vous voulez juste le consulter en lecture.
- ❌ **Ne jamais push sur le miroir.** De toute façon vous n’avez pas les droits (lecture seule).

#### Ce que vous pouvez faire

- ✅ **Consulter l’onglet Security du miroir** quand vous voulez vérifier une alerte Dependabot ou un résultat de scan : [https://github.com/salim-tech-212/safeops-mirror/security](https://github.com/salim-tech-212/safeops-mirror/security)
- ✅ **Regarder l’onglet Actions du miroir** pour voir les workflows CI tourner avec les SARIF uploadés.
- ✅ **Pinger Salim** si vous voyez une alerte Security importante : on en discute et la correction se fait via une PR sur le repo école comme d’habitude, puis resynchro.

#### Règle d’or

> **Le repo école (`origin`) est la seule source de vérité. Le miroir n’est qu’un reflet.** Tout commit, toute PR, toute issue → côté Epitech. Le miroir est consulté, jamais modifié.

#### Workflow quotidien résumé

```
[vous]  --- push / PR --->  [origin Epitech]  <--- Salim resync ---  [miroir perso]
                                                                            |
                                                                            v
                                                                  onglet Security ✅
```
