"""Kit de premier jeu imprimable : livret joueur et feuillet MJ, en HTML puis en PDF.

    python outils/kit.py                         # les onze archétypes
    python outils/kit.py --archetype runiste     # un seul archétype (sous-chaîne, sans accents)
    python outils/kit.py --html                  # HTML seulement, sans PDF

Sorties dans `_build/kit/` (ignoré par git). Le PDF passe par Chrome ou Edge en mode headless.

Le Markdown du dépôt reste la source : ce script en choisit des passages, retire les blocs
`::: dev` partout et les blocs `::: mj` du livret joueur. Il ne comprend que le sous-ensemble
de Markdown utilisé dans les règles (titres, tableaux, listes, citations, gras, italique) :
c'est un pont en attendant le script Pandoc des deux manuels.
"""
import argparse
import html
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "_build" / "kit"

NAVIGATEURS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


# --- Sélection des passages -------------------------------------------------------------

def lire(rel):
    return (RACINE / rel).read_text(encoding="utf-8")


def entre(md, debut=None, fin=None):
    """Le texte du titre `debut` (inclus) au titre `fin` (exclu). Titres comparés au début de ligne."""
    lignes = md.splitlines()
    i = 0 if debut is None else next(n for n, l in enumerate(lignes) if l.startswith(debut))
    j = len(lignes) if fin is None else next(n for n, l in enumerate(lignes) if n > i and l.startswith(fin))
    return "\n".join(lignes[i:j])


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def archetypes(filtre):
    md = entre(lire("regles/archetypes.md"), None, "## Grille de Métiers")
    if not filtre:
        return md
    morceaux = re.split(r"(?m)^(?=## )", md)
    garde = [morceaux[0]]  # titre et chapeau
    garde += [m for m in morceaux if m.startswith("## Lire un archétype")]
    choisis = [m for m in morceaux[1:] if m.startswith("## ") and not m.startswith("## Lire")
               and not m.startswith("## Archétypes ") and sans_accents(filtre) in sans_accents(m.splitlines()[0])]
    if not choisis:
        sys.exit(f"Aucun archétype ne correspond à « {filtre} ».")
    return "\n".join(garde + choisis)


def livret_joueur(filtre):
    return [
        ("Aide de jeu", lire("regles/aide-de-jeu.md"), "aide"),
        ("Fiche de personnage", lire("regles/fiche-de-personnage.md"), "fiche"),
        ("Création de personnage", lire("regles/creation-de-personnage.md"), ""),
        ("Compétences", entre(lire("regles/competences.md"), None, "## ⚠️ Pour le MJ"), ""),
        ("Archétypes", archetypes(filtre), ""),
        ("Armurerie", entre(lire("regles/armurerie.md"), "# Armurerie", "## Au-delà du départ"), ""),
    ]


def feuillet_mj():
    return [
        ("Scène courte", lire("mj/scene-courte.md"), ""),
        ("Fiche de personnage", lire("regles/fiche-de-personnage.md"), "fiche"),
        ("Aide de jeu", lire("regles/aide-de-jeu.md"), "aide"),
    ]


# --- Markdown → HTML (sous-ensemble) -----------------------------------------------------

def filtrer_blocs(md, garder_mj):
    sortie, bloc = [], None
    for l in md.splitlines():
        m = re.match(r"^:::\s*(\w+)\s*$", l)
        if m:
            bloc = m.group(1)
            if bloc == "mj" and garder_mj:
                sortie.append("<!--mj-->")
            continue
        if re.match(r"^:::\s*$", l):
            if bloc == "mj" and garder_mj:
                sortie.append("<!--/mj-->")
            bloc = None
            continue
        if bloc == "dev" or (bloc == "mj" and not garder_mj):
            continue
        sortie.append(l)
    return "\n".join(sortie)


def en_ligne(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)  # sur papier, un lien n'est que son texte
    t = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def est_navigation(l):
    """Ligne de liens de bas de page (« [← Retour] · [Magie](…) ») : inutile sur papier."""
    return l.startswith("[") and "](" in l and not re.sub(r"\[[^\]]*\]\([^)]*\)|·|\s", "", l)


def cellules(l):
    return [c.strip() for c in l.strip().strip("|").split("|")]


def tableau(lignes):
    entete, regle, corps = cellules(lignes[0]), cellules(lignes[1]), [cellules(l) for l in lignes[2:]]
    align = ["center" if r.startswith(":") and r.endswith(":") else "right" if r.endswith(":") else ""
             for r in regle]
    def td(tag, c, k):
        a = f' style="text-align:{align[k]}"' if k < len(align) and align[k] else ""
        return f"<{tag}{a}>{en_ligne(c)}</{tag}>"
    vide = all(not c for c in entete)
    h = "<table>"
    if not vide:
        h += "<thead><tr>" + "".join(td("th", c, k) for k, c in enumerate(entete)) + "</tr></thead>"
    h += "<tbody>" + "".join("<tr>" + "".join(td("td", c, k) for k, c in enumerate(r)) + "</tr>" for r in corps)
    return h + "</tbody></table>"


def liste(lignes):
    """Listes à puces ou numérotées, avec un niveau d'imbrication (indentation ≥ 2)."""
    h, pile = [], []
    for l in lignes:
        prof = 1 if len(l) - len(l.lstrip()) >= 2 else 0
        m = re.match(r"\s*(?:[-*]|(\d+)\.)\s+(.*)", l)
        tag = "ol" if m.group(1) else "ul"
        while len(pile) > prof + 1:
            h.append(f"</li></{pile.pop()}>")
        if len(pile) < prof + 1:
            h.append(f"<{tag}>")
            pile.append(tag)
        else:
            h.append("</li>")
        h.append("<li>" + en_ligne(m.group(2)))
    while pile:
        h.append(f"</li></{pile.pop()}>")
    return "".join(h)


def vers_html(md):
    lignes = [l for l in md.splitlines() if not est_navigation(l)]
    h, i = [], 0
    est_liste = lambda l: re.match(r"\s*(?:[-*]|\d+\.)\s+", l)
    while i < len(lignes):
        l = lignes[i]
        if not l.strip():
            i += 1
        elif l == "<!--mj-->":
            h.append('<div class="mj">'); i += 1
        elif l == "<!--/mj-->":
            h.append("</div>"); i += 1
        elif re.match(r"^-{3,}\s*$", l):
            h.append("<hr>"); i += 1
        elif m := re.match(r"^(#{1,4})\s+(.*)", l):
            n = len(m.group(1))
            h.append(f"<h{n}>{en_ligne(m.group(2))}</h{n}>"); i += 1
        elif l.startswith("|"):
            j = i
            while j < len(lignes) and lignes[j].startswith("|"):
                j += 1
            h.append(tableau(lignes[i:j])); i = j
        elif l.startswith(">"):
            j = i
            while j < len(lignes) and lignes[j].startswith(">"):
                j += 1
            h.append("<blockquote>" + vers_html("\n".join(x[1:].lstrip() for x in lignes[i:j])) + "</blockquote>")
            i = j
        elif est_liste(l):
            j = i
            while j < len(lignes) and (est_liste(lignes[j]) or (lignes[j].startswith("  ") and lignes[j].strip())):
                j += 1
            h.append(liste(lignes[i:j])); i = j
        else:
            j = i
            while (j < len(lignes) and lignes[j].strip() and not lignes[j].startswith(("#", "|", ">", "<!--"))
                   and not est_liste(lignes[j]) and not re.match(r"^-{3,}\s*$", lignes[j])):
                j += 1
            h.append("<p>" + "<br>".join(en_ligne(x) for x in lignes[i:j]) + "</p>"); i = j
    return "\n".join(h)


# --- Mise en page ------------------------------------------------------------------------

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&display=swap');
@page { size: A4; margin: 15mm 14mm 16mm; }
:root { --encre: #1d1a16; --rouge: #7a1616; --or: #8a6d22; --filet: #c9bfae; --fond-mj: #f6efe6; }
* { box-sizing: border-box; }
body { font-family: 'Libre Baskerville', Georgia, serif; font-size: 9.4pt; line-height: 1.42;
       color: var(--encre); margin: 0; }
h1, h2, h3, h4 { font-family: 'Cinzel', Georgia, serif; color: var(--rouge); line-height: 1.2;
                 break-after: avoid; page-break-after: avoid; }
h1 { font-size: 20pt; text-align: center; margin: 0 0 4pt; letter-spacing: .04em; }
h1 + p { text-align: center; color: #5a5148; }
h2 { font-size: 13pt; margin: 14pt 0 5pt; border-bottom: 1.2pt solid var(--or); padding-bottom: 2pt; }
h3 { font-size: 11pt; margin: 10pt 0 4pt; }
h4 { font-size: 10pt; margin: 8pt 0 3pt; color: var(--encre); }
p { margin: 0 0 5pt; }
hr { border: none; border-top: .6pt solid var(--filet); margin: 9pt 0; }
ul, ol { margin: 0 0 5pt; padding-left: 15pt; }
li { margin-bottom: 1.5pt; }
table { width: 100%; border-collapse: collapse; margin: 4pt 0 8pt; break-inside: avoid; font-size: 8.8pt; }
th, td { border: .6pt solid var(--filet); padding: 2.5pt 4pt; vertical-align: top; text-align: left; }
th { background: #efe8dc; font-weight: 700; }
blockquote { margin: 5pt 0 7pt; padding: 4pt 9pt; border-left: 2.5pt solid var(--or); background: #faf7f1;
             font-style: italic; }
blockquote p:last-child { margin-bottom: 0; }
code { font-family: Consolas, monospace; font-size: 8.5pt; }
.mj { border: 1pt solid var(--rouge); background: var(--fond-mj); padding: 5pt 8pt; margin: 6pt 0; }
.mj::before { content: "Réservé au MJ"; display: block; font-family: 'Cinzel', serif; font-weight: 700;
              color: var(--rouge); font-size: 8pt; letter-spacing: .08em; margin-bottom: 2pt; }
section { break-before: page; page-break-before: always; }
section:first-of-type { break-before: auto; page-break-before: auto; }
/* La fiche : de la place pour écrire */
section.fiche { font-size: 9.6pt; }
section.fiche h1 + p { display: none; }
section.fiche h2 { margin-top: 8pt; }
section.fiche td { height: 7.5mm; }
section.fiche td:first-child { width: 38%; }
section.fiche table:nth-of-type(4) td, section.fiche table:nth-of-type(5) td { height: 9mm; }
section.fiche table:nth-of-type(6) td { height: 16mm; }
section.fiche table:nth-of-type(9) td { height: 18mm; }
section.fiche table:last-of-type td { height: 22mm; }
section.fiche ol li { height: 10mm; border-bottom: .6pt dotted var(--filet); }
/* L'aide de jeu tient en deux pages */
section.aide { font-size: 8.9pt; }
.couverture { height: 260mm; display: flex; flex-direction: column; justify-content: center; text-align: center; }
.couverture .titre { font-family: 'Cinzel', serif; font-size: 34pt; color: var(--rouge); letter-spacing: .06em; }
.couverture .sous { font-family: 'Cinzel', serif; font-size: 14pt; margin-top: 6pt; }
.couverture .note { margin-top: 30pt; font-style: italic; color: #5a5148; }
.couverture ol { text-align: left; display: inline-block; margin: 18pt auto 0; font-size: 10.5pt; }
"""


def page(titre, sous_titre, note, parties, garder_mj):
    sommaire = "".join(f"<li>{html.escape(t)}</li>" for t, _, _ in parties)
    corps = "".join(
        f'<section class="{classe}">{vers_html(filtrer_blocs(md, garder_mj))}</section>'
        for _, md, classe in parties)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>{html.escape(titre)} — {html.escape(sous_titre)}</title>
<style>{CSS}</style></head><body>
<section class="couverture"><div class="titre">{html.escape(titre)}</div>
<div class="sous">{html.escape(sous_titre)}</div><div><ol>{sommaire}</ol></div>
<div class="note">{html.escape(note)}</div></section>
{corps}
</body></html>"""


def pdf(source, cible):
    nav = next((p for p in NAVIGATEURS if p.exists()), None) or shutil.which("chrome") or shutil.which("msedge")
    if not nav:
        print("Ni Chrome ni Edge trouvé : ouvrez le HTML et imprimez-le en PDF.")
        return False
    subprocess.run([str(nav), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=8000", f"--print-to-pdf={cible}", source.as_uri()],
                   check=True, capture_output=True)
    return cible.exists()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archetype", help="n'imprimer qu'un archétype (ex. runiste, barde, landsknecht)")
    ap.add_argument("--html", action="store_true", help="ne pas produire de PDF")
    args = ap.parse_args()

    SORTIE.mkdir(parents=True, exist_ok=True)
    suffixe = f"-{sans_accents(args.archetype)}" if args.archetype else ""
    livrets = [
        (f"kit-joueur{suffixe}", page("Königsfell", "Kit de premier jeu — Joueur",
                                      "Règles en test. Notez ce qui accroche : c'est le but de la partie.",
                                      livret_joueur(args.archetype), garder_mj=False)),
        ("kit-mj", page("Königsfell", "Kit de premier jeu — Maître du jeu",
                        "La porte de Grell : un joueur, trente minutes, création non comprise.",
                        feuillet_mj(), garder_mj=True)),
    ]
    for nom, contenu in livrets:
        source = SORTIE / f"{nom}.html"
        source.write_text(contenu, encoding="utf-8")
        print(source.relative_to(RACINE))
        if not args.html and pdf(source, SORTIE / f"{nom}.pdf"):
            print((SORTIE / f"{nom}.pdf").relative_to(RACINE))


if __name__ == "__main__":
    main()
