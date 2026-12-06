---
name: acter
description: Consigner une décision de conception (règle, canon, méthode) dans dev/journal.md et dans le journal de CLAUDE.md, avec son statut et son pourquoi. À utiliser dès que le MJ tranche, propose ou annule une règle ou un point de canon.
---

# Acter une décision

Une décision n'existe pas tant qu'elle n'est pas écrite à deux endroits : l'**historique** (`dev/journal.md`) et l'**état actuel** (section *Journal de conception* de `CLAUDE.md`). Arguments éventuels : `$ARGUMENTS` (la décision en quelques mots).

## 1. Qualifier

- **Statut** : `acté` (tranché par le MJ), `en test` (proposé, à valider en partie), `ouvert` (question posée), `acté (canon)` (fait du monde), `constat` (résultat de simulation ou de partie), `acté (leçon)`.
- **Pourquoi** : la raison du MJ, ou le problème que la décision résout. Si le pourquoi n'est pas connu, le demander : une entrée sans pourquoi ne sert à rien.
- **Fichier de référence** : où vit la règle (`regles/…`, `mj/…`, `univers/…`). Mettre la règle elle-même à jour dans ce fichier si ce n'est pas déjà fait.

## 2. Écrire dans `dev/journal.md`

Ouvrir la fin du fichier. Si une section du jour existe (`### AAAA-MM-JJ — Sujet` ou `### AAAA-MM-JJ (suite) — Sujet`), ajouter dessous ; sinon en ouvrir une avec la date du jour (absolue, jamais « aujourd'hui »).

Format d'une entrée, une seule ligne :

```
- **en test** — **Nom de la règle** (`regles/fichier.md`) : ce qui change, chiffres compris. *Pourquoi* : la raison.
```

Une décision qui en remplace une autre le dit (« remplace… », « retiré », « corrigé partout »). On n'efface jamais une entrée ancienne du journal.

## 3. Mettre à jour `CLAUDE.md`

Dans *Journal de conception*, trouver la ligne du sujet (Système D10, Magie, Canon tranché, Campagne et méthode) :

- **Changer la ligne existante** plutôt qu'en ajouter une : CLAUDE.md donne l'état actuel, une ligne par décision.
- Statut en tête (`- **acté** — …`), texte court, renvoi au fichier entre parenthèses.
- Si la décision ferme une **question ouverte** ou un **chantier**, le barrer (`~~…~~ → tranché le AAAA-MM-JJ`).
- Le détail et l'historique restent dans `dev/journal.md`, pas ici.

## 4. Vérifier

- Accents et graphies canoniques dans tout ce qui a été écrit (voir le skill `canon`).
- Si la règle touche un seuil, renvoyer à `regles/jets-de-des.md` plutôt que de recopier la table.
- Si la décision change une ressource du joueur, elle doit apparaître dans les règles et sur `regles/fiche-de-personnage.md` ou `regles/aide-de-jeu.md` (leçon des points de karma).

Ne pas commiter sans que le MJ le demande.
