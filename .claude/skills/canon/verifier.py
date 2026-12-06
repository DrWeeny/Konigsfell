"""Vérification du canon de Königsfell : graphies, accents, D&D, balises, secrets.

    python -I .claude/skills/canon/verifier.py            # fichiers modifiés (git)
    python -I .claude/skills/canon/verifier.py tout       # tout le dépôt
    python -I .claude/skills/canon/verifier.py regles/    # un dossier ou un fichier

Sortie : une ligne par problème, `fichier:ligne [catégorie] détail`. Le script signale,
il ne corrige rien : les faux positifs se jugent à la lecture.
"""
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
EXCLUS = {"prive", "sessions", ".claude", ".git", ".idea", "node_modules"}

# --- 1. Graphies canoniques sans accents -------------------------------------------
GRAPHIES = {
    r"Konigsfell|Koenigsfell": "Königsfell",
    r"Gore": "Göre",
    r"Uberlieben|Ueberlieben": "Überlieben",
    r"Erloser|Erlösers|Erlosers": "Erlöser (invariable)",
    r"Alamania|Alamannia|Alemannia": "Alammania",
    r"Morgenwell": "Morgenwelle",
    r"Glockentorm": "Glockenturm",
    r"Fragments?": "Fragriment (si c'est le piment)",
    r"Assour|Sandergull": "Assur Sandergul",
}

# --- 1b. Mots français jamais valides sans accent ------------------------------------
SANS_ACCENT = (
    "deja etre apres tres meme memes ete epee epees debut premiere derniere eglise "
    "systeme systemes tete fete fetes foret chateau fenetre reve reves regle regles "
    "role creer cree creee eleve eleves eveque frere freres pere mere soeur "
    "siecle siecles epoque genie tenebres theurge theurgie necromancie necromant "
    "necromants societe verite annee annees armee armees ecole etait etaient etat "
    "etude etudes egalement deuxieme troisieme interet hopital tresor tresors deces "
    "degats echec echecs reussite reussites equipe evenement evenements general "
    "generale idee idees periode probleme problemes memoire mystere planete "
    "matiere lumiere priere prieres misere riviere guerriere sorciere premieres "
    "derniers dernieres premiers chevalier"
).split()
# « general », « premiers », « derniers », « chevalier » sont valides : on les retire.
SANS_ACCENT = [m for m in SANS_ACCENT if m not in {"general", "premiers", "derniers", "chevalier"}]

# --- 3. Traces de D&D (hors dev/) --------------------------------------------------
DND = (
    r"abadar|tiefling|tieffelin|drow|beholder|tyrannœil|aboleth|archon|beithir|bulette|"
    r"gobelours|kobold|flagelleur|mind ?flayer|cube gélatineux|halfelin|tabaxi|"
    r"DD ?\d+|sauvegarde de (?:Force|Dextérité|Constitution|Intelligence|Sagesse|Charisme)|"
    r"jet de (?:Force|Dextérité|Constitution|Intelligence|Sagesse|Charisme)|"
    r"niveau \d+ de sort|emplacement de sort|avantage/désavantage|classe d'armure"
)
SOURCE_HISTORIQUE = re.compile(r"Sources?\s*:|à la table|D&D|Pathfinder|Conversion|converti|remplac", re.I)

# --- 4. Secrets hors bloc mj dans les fichiers lus par les joueurs -----------------
FICHIERS_JOUEURS = ("univers/", "regles/", "bestiaire/", "campagnes/trames-du-onzieme/pitch.md",
                    "campagnes/trames-du-onzieme/pnj/vue-joueurs.md", "index.html")
SECRETS = (
    r"Kette\s*=|=\s*Überlieben|Maître des rêves|Kette[^.\n]{0,40}(?:vivant|réfugi|Rêve)|"
    r"Hans d.Aragon[^.\n]{0,60}(?:commandit|financ)|finance[^.\n]{0,30}meurtre|Lucie|Iggigi du Rêve|Physarum|"
    r"tuer Kette|doubles de Göre|chair accumulée"
)

ACCENTS = set("àâäçéèêëîïôöùûüÿœæÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŸŒÆ")


def fichiers(arg):
    if arg == "tout":
        cands = list(RACINE.rglob("*.md")) + list(RACINE.rglob("*.html"))
    elif arg:
        p = (RACINE / arg).resolve()
        cands = list(p.rglob("*.md")) + list(p.rglob("*.html")) if p.is_dir() else [p]
    else:
        sortie = subprocess.run(
            ["git", "-C", str(RACINE), "status", "--porcelain", "-uall"],
            capture_output=True, text=True, encoding="utf-8").stdout
        cands = [RACINE / l[3:].strip().strip('"') for l in sortie.splitlines()]
        cands = [c for c in cands if c.suffix in {".md", ".html"} and c.exists()]
    return sorted(c for c in cands if not EXCLUS & set(c.relative_to(RACINE).parts))


def nettoyer(ligne):
    """Retire code en ligne, cibles de liens, URL et chemins : seuls les mots du texte restent."""
    ligne = re.sub(r"`[^`]*`", " ", ligne)
    ligne = re.sub(r"\]\([^)]*\)", "]", ligne)
    ligne = re.sub(r"https?://\S+|\S+\.(?:md|html|py|jpg|png)\b|[\w-]+/(?=\s|$)", " ", ligne)
    return ligne


def verifier(chemin, rapport):
    rel = chemin.relative_to(RACINE).as_posix()
    lignes = chemin.read_text(encoding="utf-8").splitlines()
    dans_dev = rel.startswith("dev/")
    joueur = rel.startswith(FICHIERS_JOUEURS)
    code = False
    bloc, ouverture = None, 0
    lettres = accentuees = 0
    mot_sans_accent = re.compile(r"(?<![\w-])(" + "|".join(SANS_ACCENT) + r")(?![\w-])", re.I)

    for n, brute in enumerate(lignes, 1):
        if brute.lstrip().startswith("```"):
            code = not code
            continue
        # Balises Pandoc
        m = re.match(r"^:::\s*(\w+)", brute)
        if m and not code:
            if bloc:
                rapport.append((rel, n, "balise", f"`::: {m.group(1)}` ouvert dans un bloc `{bloc}` (ligne {ouverture})"))
            bloc, ouverture = m.group(1), n
            continue
        if re.match(r"^:::\s*$", brute) and not code:
            if not bloc:
                rapport.append((rel, n, "balise", "`:::` fermant sans ouverture"))
            bloc = None
            continue

        texte = nettoyer(brute)
        # Les diagrammes en bloc de code restent du texte lu : on y vérifie les graphies.
        for motif, bon in GRAPHIES.items():
            for t in re.finditer(r"(?<![\w-])(?:" + motif + r")(?![\w-])", texte):
                if dans_dev and re.search(r"→|au lieu|et non|jamais|corrig|tranch|retenu|graphie|Note MJ", brute):
                    continue  # le journal raconte la correction
                rapport.append((rel, n, "graphie", f"« {t.group(0)} » → {bon}"))
        if code:
            continue

        lettres += sum(c.isalpha() for c in texte)
        accentuees += sum(c in ACCENTS for c in texte)
        trouves = sorted({t.lower() for t in mot_sans_accent.findall(texte)})
        if trouves:
            rapport.append((rel, n, "accents", ", ".join(trouves)))

        if not dans_dev and bloc != "dev":
            for t in re.finditer(r"(?<![\w-])(?:" + DND + r")(?![\w-])", texte, re.I):
                genre = "historique" if SOURCE_HISTORIQUE.search(brute) else "contenu"
                rapport.append((rel, n, f"d&d-{genre}", f"« {t.group(0)} »"))

        if joueur and bloc not in {"mj", "dev"}:
            for t in re.finditer(SECRETS, texte):
                rapport.append((rel, n, "secret?", f"« {t.group(0)} » hors bloc `::: mj`"))

    if bloc:
        rapport.append((rel, ouverture, "balise", f"`::: {bloc}` jamais refermé"))
    # Densité d'accents : le français en a environ 3 à 5 pour 100 lettres.
    if lettres > 800 and accentuees / lettres < 0.012:
        rapport.append((rel, 1, "accents", f"fichier peu accentué ({accentuees}/{lettres} lettres) : relire en entier"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    rapport = []
    liste = fichiers(arg)
    for f in liste:
        verifier(f, rapport)
    for rel, n, cat, detail in rapport:
        print(f"{rel}:{n} [{cat}] {detail}")
    print(f"--- {len(liste)} fichier(s), {len(rapport)} signalement(s)")


if __name__ == "__main__":
    main()
