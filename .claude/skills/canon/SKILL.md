---
name: canon
description: Vérifier le contenu du dépôt avant un commit — graphies sans accents (Konigsfell, Gore, Uberlieben, Erloser), fichiers écrits au clavier US, noms canoniques, traces de D&D, balises ::: mj / ::: dev, secrets hors bloc MJ. À utiliser avant un commit ou sur demande (« vérifie le canon », « passe de relecture »).
---

# Vérification du canon

Le MJ code au quotidien et tape sur un clavier US : du texte sans accents peut entrer dans le dépôt à tout moment (prompts recopiés, notes collées). Ce skill le rattrape, avec le reste du canon.

## 1. Lancer le script

```
python -I .claude/skills/canon/verifier.py $ARGUMENTS
```

- Sans argument : fichiers modifiés ou non suivis (`git status`). `tout` : tout le dépôt. Sinon un fichier ou un dossier.
- Exclus d'office : `prive/`, `dev/sessions/`, `.claude/`. Les URL, chemins, liens et code en ligne sont ignorés.
- Le script **signale sans corriger**. Catégories :
  - `[graphie]` : forme fautive d'un nom canonique (table `GRAPHIES` du script : Königsfell, Göre, Überlieben, Erlöser invariable, Alammania, Morgenwelle, Glockenturm, Fragriment, Assur Sandergul). Aussi vérifié dans les diagrammes en bloc de code.
  - `[accents]` : mot français jamais valide sans accent (« deja », « etre », « reve »…), ou **fichier peu accentué** (moins de 1,2 accent pour 100 lettres : relire le fichier en entier, la liste de mots ne voit pas tout).
  - `[d&d-contenu]` / `[d&d-historique]` : terme de D&D (créature, DD, sauvegarde, caractéristique). *Historique* = la ligne explique une conversion (« Sources : », « à la table », « Conversion ») : permis.
  - `[balise]` : `::: mj` / `::: dev` mal ouvert ou jamais refermé.
  - `[secret?]` : secret du MJ hors bloc `::: mj` dans un fichier lu par les joueurs (`univers/`, `regles/`, `bestiaire/`, `pitch.md`, `vue-joueurs.md`).

## 2. Juger chaque signalement

Relire la ligne avant d'agir : le script se trompe parfois (mot anglais, nom de dossier, citation).

- **À corriger** sans demander : graphies, accents, balises.
- **À décider** par le MJ : nom sous deux graphies que la table ne tranche pas, terme D&D utilisé comme contenu (proposer un équivalent du monde, sans inventer de canon), secret hors bloc MJ.
- Dans `dev/journal.md`, une entrée qui raconte une correction (« → », « au lieu de », « et non », « jamais ») garde l'ancienne forme : ne pas la réécrire.

## 3. Tenir le script à jour

Quand le MJ tranche une graphie, l'ajouter à `GRAPHIES` ; un nouveau secret, à `SECRETS` ; un faux positif récurrent, le retirer de `SANS_ACCENT`. Une graphie tranchée se journalise aussi avec `/acter`.

## Rendu

Une liste par fichier avec `fichier:ligne`, en deux groupes : **corrigé** / **à décider**. Relancer le script après corrections pour montrer qu'il ne reste que des mentions historiques.
