# -*- coding: utf-8 -*-
"""
⚽ Kamusona SmartProno — par Coach Kamusona
Grilles du jour façon Loto Foot : le robot coche les équipes gagnantes.
Kamusona : en hommage à mon père.
"""
from __future__ import annotations

import datetime as dt
import difflib
import html
import io
import json
import math
import random
import re
import unicodedata
import uuid
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

# --------------------------------------------------------------------------- #
#  Réglages généraux
# --------------------------------------------------------------------------- #
APP_NOM = "Kamusona SmartProno"
SIGNATURE = "Coach Kamusona"
TZ = ZoneInfo("Europe/Paris")
DOSSIER = Path(__file__).resolve().parent
FICHIER_DONNEES = DOSSIER / "kamusona_smartprono_donnees.json"
FICHIER_HISTO = DOSSIER / "kamusona_smartprono_historique.csv"

BLEU, ROUGE, VERT = "#1565C0", "#D62828", "#0E8A4F"
ORANGE, VIOLET, ROSE, NUIT = "#EF6C00", "#6A1B9A", "#C2185B", "#1A237E"

ISSUES = ["1", "N", "2"]
BUDGETS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48]

STRATEGIES = {
    "logique": {"nom": "👍 Logique", "couleur": BLEU, "ex": "Les favoris, les doubles sur les matchs serrés."},
    "equilibre": {"nom": "⚖️ Équilibrée", "couleur": VERT, "ex": "Les favoris + 1 coup malin sur un outsider."},
    "surprises": {"nom": "😲 Surprises", "couleur": ROUGE, "ex": "Plusieurs outsiders sous-estimés : plus gros gains."},
    "hasard": {"nom": "🎲 Hasard pondéré", "couleur": VIOLET, "ex": "Tirage au sort guidé par les probabilités."},
}

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
MOIS_NORM = {"janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
             "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12}

# --------------------------------------------------------------------------- #
#  Niveau de base des équipes (repère quand il n'y a ni cotes ni consensus).
#  Les cotes collées et le consensus passent toujours AVANT ce tableau.
# --------------------------------------------------------------------------- #
NIVEAUX = {
    # France — Ligue 1
    "psg": 1920, "paris sg": 1920, "paris saint germain": 1920, "marseille": 1780, "om": 1780,
    "olympique marseille": 1780, "monaco": 1760, "lille": 1750, "losc": 1750, "lyon": 1750, "ol": 1750,
    "olympique lyonnais": 1750, "lens": 1740, "nice": 1700, "rennes": 1700, "stade rennais": 1700,
    "strasbourg": 1710, "toulouse": 1680, "brest": 1660, "stade brestois": 1660, "nantes": 1640,
    "lorient": 1630, "paris": 1650, "paris fc": 1650, "auxerre": 1630, "angers": 1630, "le havre": 1620,
    "havre": 1620, "metz": 1610,
    # France — Ligue 2 / National / amateurs
    "saint etienne": 1600, "st etienne": 1600, "asse": 1600, "reims": 1600, "montpellier": 1580,
    "clermont": 1550, "red star": 1540, "guingamp": 1550, "troyes": 1560, "estac": 1560, "pau": 1530,
    "grenoble": 1530, "bastia": 1520, "amiens": 1530, "annecy": 1530, "laval": 1520, "dunkerque": 1540,
    "rodez": 1530, "boulogne": 1500, "nancy": 1520, "le mans": 1520, "caen": 1500, "sochaux": 1480,
    "rouen": 1470, "nimes": 1430, "versailles": 1460, "valenciennes": 1460, "orleans": 1450,
    "dijon": 1470, "quevilly": 1460, "bourg": 1450, "concarneau": 1440, "chateauroux": 1430,
    "cannes": 1400, "bayonne": 1370, "pontarlier": 1360,
    # Angleterre
    "manchester city": 1880, "man city": 1880, "arsenal": 1900, "liverpool": 1880, "chelsea": 1820,
    "manchester united": 1750, "man united": 1750, "man utd": 1750, "tottenham": 1740, "spurs": 1740,
    "newcastle": 1770, "aston villa": 1760, "brighton": 1720, "bournemouth": 1700, "crystal palace": 1710,
    "fulham": 1680, "brentford": 1680, "nottingham": 1690, "nottingham forest": 1690, "everton": 1670,
    "west ham": 1650, "wolves": 1630, "wolverhampton": 1630, "leeds": 1640, "sunderland": 1640,
    "burnley": 1610, "hull": 1560, "hull city": 1560, "leicester": 1600, "southampton": 1600, "ipswich": 1600,
    # Espagne
    "real madrid": 1900, "r madrid": 1900, "barcelone": 1910, "barcelona": 1910, "barca": 1910,
    "atletico madrid": 1820, "atletico": 1820, "athletic bilbao": 1740, "athletic": 1740, "villarreal": 1750,
    "real sociedad": 1700, "betis": 1710, "real betis": 1710, "seville": 1660, "sevilla": 1660,
    "valence": 1660, "valencia": 1660, "girona": 1650, "celta": 1670, "celta vigo": 1670, "osasuna": 1650,
    "majorque": 1640, "mallorca": 1640, "getafe": 1640, "rayo vallecano": 1650, "espanyol": 1650,
    "alaves": 1630, "elche": 1610, "levante": 1600, "oviedo": 1590, "deportivo": 1560,
    "deportivo la corogne": 1560, "la corogne": 1560,
    # Italie
    "inter": 1880, "inter milan": 1880, "naples": 1820, "napoli": 1820, "milan": 1800, "ac milan": 1800,
    "juventus": 1800, "juve": 1800, "atalanta": 1780, "roma": 1770, "as rome": 1770, "rome": 1770,
    "lazio": 1720, "lazio rome": 1720, "como": 1730, "bologne": 1730, "bologna": 1730,
    "fiorentina": 1690, "torino": 1660, "udinese": 1650, "genoa": 1640, "sassuolo": 1640,
    "cagliari": 1630, "lecce": 1610, "parme": 1620, "parma": 1620, "verone": 1610, "verona": 1610,
    "cremonese": 1600, "pise": 1600, "pisa": 1600, "frosinone": 1580,
    # Allemagne
    "bayern": 1920, "bayern munich": 1920, "leverkusen": 1790, "dortmund": 1800, "borussia dortmund": 1800,
    "leipzig": 1770, "stuttgart": 1740, "francfort": 1740, "frankfurt": 1740, "fribourg": 1700,
    "freiburg": 1700, "hoffenheim": 1700, "mayence": 1670, "mainz": 1670, "wolfsburg": 1660,
    "gladbach": 1660, "monchengladbach": 1660, "union berlin": 1660, "werder": 1660, "werder breme": 1660,
    "augsbourg": 1640, "augsburg": 1640, "cologne": 1640, "koln": 1640, "hambourg": 1630, "hamburg": 1630,
    "heidenheim": 1610, "st pauli": 1620,
    # Portugal, Turquie, Pays-Bas, Belgique, Écosse
    "benfica": 1800, "porto": 1800, "sporting": 1810, "sporting cp": 1810, "braga": 1720,
    "guimaraes": 1660, "tondela": 1480, "vianense": 1350, "mafra": 1400,
    "galatasaray": 1780, "fenerbahce": 1760, "besiktas": 1700, "trabzonspor": 1680, "kasimpasa": 1580,
    "alanyaspor": 1580, "basaksehir": 1640, "psv": 1770, "ajax": 1720, "feyenoord": 1740, "az alkmaar": 1700,
    "club brugge": 1730, "bruges": 1730, "union saint gilloise": 1720, "anderlecht": 1680,
    "celtic": 1720, "rangers": 1670,
}
MOTS_VIDES = {"fc", "cf", "ac", "as", "ca", "sc", "ogc", "rc", "afc", "ssc", "us", "sco", "aj", "club",
              "sl", "cd", "ud", "sv", "vfb", "vfl", "tsg", "fk", "sk", "ss", "rcd", "stade", "de", "du", "la", "le",
              "olympique", "sporting club", "cs", "esa", "ea", "ec", "ff", "sas"}
# « la », « le », « de » sont retirés seulement s'ils ne font pas partie d'un nom connu (géré plus bas).

# --------------------------------------------------------------------------- #
#  Outils texte
# --------------------------------------------------------------------------- #
def sans_accents(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s or ""))
    return "".join(c for c in s if not unicodedata.combining(c))


def norm(s: str) -> str:
    s = sans_accents(s).lower().replace("-", " ").replace("'", " ").replace(".", " ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def niveau_equipe(nom: str) -> tuple[int, bool]:
    """Retourne (niveau, trouvé ?). Cherche le plus long morceau de nom connu."""
    n = norm(nom)
    if n in NIVEAUX:
        return NIVEAUX[n], True
    mots = [m for m in n.split() if not m.isdigit()]
    for taille in range(len(mots), 0, -1):
        for i in range(0, len(mots) - taille + 1):
            cle = " ".join(mots[i:i + taille])
            if cle in NIVEAUX:
                return NIVEAUX[cle], True
    utiles = [m for m in mots if m not in MOTS_VIDES]
    cle = " ".join(utiles)
    if cle in NIVEAUX:
        return NIVEAUX[cle], True
    return 1500, False


def fr(x: float, d: int = 1) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def lire_nombre(s: str):
    try:
        return float(str(s).replace(",", "."))
    except ValueError:
        return None


def esc(s) -> str:
    return html.escape(str(s))


def maintenant() -> dt.datetime:
    return dt.datetime.now(TZ)


# --------------------------------------------------------------------------- #
#  Lecture des textes collés (Pronosoft, FDJ, Winamax, Parions Sport, texte libre)
# --------------------------------------------------------------------------- #
RE_HEURE_DEBUT = re.compile(r"^(\d{1,2})\s*[h:]\s*(\d{2})\s+")
RE_SEP = re.compile(r"\s+(?:-|–|—|vs\.?|v|contre|/)\s+", re.I)
RE_COTE = re.compile(r"(?<![\d.,])(\d{1,3}[.,]\d{1,2})(?![\d.,%])")
RE_POURCENT = re.compile(r"(\d{1,3}(?:[.,]\d+)?)\s*%")
RE_SCORE_FIN = re.compile(r"\s(\d{1,2})\s*[-:]\s*(\d{1,2})\s*(?:[12NnXx])?\s*$")
RE_SCORE_SEUL = re.compile(r"^(\d{1,2})\s*[-:]\s*(\d{1,2})(?:\s+[12NnXx])?$")
RE_CHOIX_FIN = re.compile(r"(?:\s*[:;=>→]\s*|\s+)([12NnXx]{1,3})\s*$")
RE_FORME = re.compile(r"^(.+?)\s*[:;=]?\s+([VNDGPvndgp]{3,6})$")
RE_COMPET = re.compile(
    r"^(ligue 1|ligue 2|coupe de france|premier league|laliga|la liga|liga|serie a|serie b|bundesliga|"
    r"s[uü]per lig|champions league|ligue des champions|europa league|conference league|national|"
    r"liga portugal|eredivisie|championship|coupe de la ligue|fa cup|copa del rey|coupe d.italie)\b", re.I)
MOTS_INTERDITS = ("validation", "résultat", "resultat", "double chance", "buteur", "nombre de buts",
                  "simples", "doubles", "triples", "coût", "cout", "estimation", "préparer", "preparer",
                  "n°", "1n2", "équipes marquent", "equipes marquent", "score exact", "mi-temps")
JOURS_REL = {"demain": 1, "aujourd'hui": 0, "aujourdhui": 0, "ce soir": 0}
JOURS_COURTS = {"lun": 0, "mar": 1, "mer": 2, "jeu": 3, "ven": 4, "sam": 5, "dim": 6}


def nettoyer_equipe(s: str) -> str:
    s = re.sub(r"\s*\+\d+\s*$", "", s)          # « +231 » de Pronosoft
    s = re.sub(r"^\d{1,2}\s*[.)]\s*", "", s)     # « 1. » numéro de ligne
    s = re.sub(r"^\d{1,2}\s+(?=[A-Za-zÀ-ÿ])", "", s)
    return s.strip(" -–—:;,|\t")


def equipe_valide(s: str) -> bool:
    if not s or len(s) > 40 or len(re.findall(r"[A-Za-zÀ-ÿ]", s)) < 2:
        return False
    b = s.lower()
    if any(m in b for m in MOTS_INTERDITS):
        return False
    return not re.fullmatch(r"[12nNxX]{1,3}", s.strip())


def decomposer_ligne(ligne: str) -> dict | None:
    """Analyse une ligne « Équipe A - Équipe B … ». Renvoie None si ce n'est pas un match."""
    s = ligne.strip()
    if not s or any(m in s.lower() for m in ("validation", "loto foot", "double chance")):
        return None
    info = {"heure": None, "cotes": None, "repartition": None, "score": None, "choix": None}
    m = RE_HEURE_DEBUT.match(s)
    if m:
        info["heure"] = (int(m.group(1)), int(m.group(2)))
        s = s[m.end():]
    s = re.sub(r"^\d{1,2}\s*[.)]\s+", "", s)
    pct = RE_POURCENT.findall(s)
    if len(pct) >= 3:
        info["repartition"] = [lire_nombre(x) for x in pct[:3]]
        s = RE_POURCENT.sub(" ", s)
    # Format « Nice 2-1 Toulouse »
    m = re.match(r"^(.+?[A-Za-zÀ-ÿ.)])\s+(\d{1,2})\s*-\s*(\d{1,2})\s+([A-Za-zÀ-ÿ].+)$", s)
    if m and equipe_valide(nettoyer_equipe(m.group(1))) and equipe_valide(nettoyer_equipe(m.group(4))):
        info.update(dom=nettoyer_equipe(m.group(1)), ext=nettoyer_equipe(m.group(4)),
                    score=(int(m.group(2)), int(m.group(3))))
        return info
    m = RE_SCORE_FIN.search(s)
    if m:
        info["score"] = (int(m.group(1)), int(m.group(2)))
        s = s[:m.start()]
    s = re.sub(r"\s\+\d+\b", " ", s)
    cotes = [lire_nombre(x) for x in RE_COTE.findall(s)]
    cotes = [c for c in cotes if c and c > 1.0]
    if len(cotes) >= 3:
        info["cotes"] = cotes[:3]
        s = RE_COTE.sub(" ", s)
    s = s.replace(";", " ").replace("|", " ").replace("\t", " ")
    s = re.sub(r"\s+", " ", s).strip()
    m = RE_CHOIX_FIN.search(s)
    if m and RE_SEP.search(s[:m.start()]):
        info["choix"] = m.group(1).upper().replace("X", "N")
        s = s[:m.start()]
    # Format grille sur une ligne : « 1 Nice 1 N 2 Toulouse »
    m = re.match(r"^(?:\d{1,2}\s+)?(.+?)\s+1\s+N\s+2\s+(.+)$", s, re.I)
    if m:
        parts = [m.group(1), m.group(2)]
    else:
        parts = RE_SEP.split(s, maxsplit=1)
    if len(parts) != 2:
        return None
    dom, ext = nettoyer_equipe(parts[0]), nettoyer_equipe(parts[1])
    if not (equipe_valide(dom) and equipe_valide(ext)):
        return None
    info.update(dom=dom, ext=ext)
    return info


def lire_date_limite(texte: str, ref: dt.datetime) -> dt.datetime | None:
    t = sans_accents(texte).lower()
    m = re.search(r"(\d{1,2})\s+(janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|"
                  r"decembre)(?:\s+(\d{4}))?(?:\s*a)?\s*(\d{1,2})\s*[h:]\s*(\d{2})?", t)
    if not m:
        return None
    jour, mois = int(m.group(1)), MOIS_NORM[m.group(2)]
    an = int(m.group(3)) if m.group(3) else ref.year
    h, mi = int(m.group(4)), int(m.group(5) or 0)
    try:
        d = dt.datetime(an, mois, jour, h, mi, tzinfo=TZ)
    except ValueError:
        return None
    if not m.group(3) and d < ref - dt.timedelta(days=180):
        d = d.replace(year=an + 1)
    return d


def lire_nom_grille(texte: str) -> tuple[str | None, str | None]:
    m = re.search(r"loto\s*foot\s*(7|8|12|15)(?:\s*(?:n°|no|n|#)\s*(\d+))?", texte, re.I)
    if not m:
        return None, None
    nom = f"Loto Foot {m.group(1)}" + (f" n°{m.group(2)}" if m.group(2) else "")
    return nom, f"LF{m.group(1)}"


def jour_relatif(ligne: str, ref: dt.datetime) -> dt.date | None:
    b = sans_accents(ligne).lower().strip(" .")
    if b in JOURS_REL:
        return (ref + dt.timedelta(days=JOURS_REL[b])).date()
    if b[:3] in JOURS_COURTS and len(b) <= 9:
        ecart = (JOURS_COURTS[b[:3]] - ref.weekday()) % 7
        return (ref + dt.timedelta(days=ecart)).date()
    return None


def extraire_matchs(texte: str, ref: dt.datetime | None = None) -> list[dict]:
    """Trouve les matchs dans un texte collé, avec heure, cotes, compétition si présents."""
    ref = ref or maintenant()
    lignes = [l.strip() for l in texte.replace("\r", "").split("\n")]
    lignes = [l for l in lignes if l]
    matchs, compet, i = [], None, 0
    jour_courant = ref.date()
    while i < len(lignes):
        l = lignes[i]
        # En-tête de jour type Pronosoft : « Vendredi 18 décembre (50) »
        m_j = re.match(r"^(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\s+\d{1,2}\s+[a-zéû]+",
                       sans_accents(l).lower())
        if m_j and not RE_SEP.search(l):
            d = lire_date_limite(re.sub(r"\(.*?\)", " ", l) + " 0h00", ref)
            if d:
                jour_courant = d.date()
            i += 1
            continue
        m_c = RE_COMPET.match(sans_accents(l).lower().replace("•", " "))
        if m_c and not RE_SEP.search(l):
            compet = l.split("•")[0].strip()
            i += 1
            continue
        bas = [x.upper() for x in lignes[i + 1:i + 4]]
        # Grille Loto Foot copiée sur plusieurs lignes : Équipe / 1 / N / 2 / Équipe
        if bas == ["1", "N", "2"] and i + 4 < len(lignes) and equipe_valide(l) and equipe_valide(lignes[i + 4]) \
                and not l.isdigit():
            matchs.append({"dom": nettoyer_equipe(l), "ext": nettoyer_equipe(lignes[i + 4]), "comp": compet})
            i += 5
            continue
        # Format Winamax : Équipe / Demain / 21:00 / Équipe
        if i + 3 < len(lignes) and equipe_valide(l) and not RE_SEP.search(l):
            jr = jour_relatif(lignes[i + 1], ref)
            mh = re.fullmatch(r"(\d{1,2})[:h](\d{2})", lignes[i + 2])
            if jr and mh and equipe_valide(lignes[i + 3]):
                kick = dt.datetime.combine(jr, dt.time(int(mh.group(1)), int(mh.group(2))), tzinfo=TZ)
                matchs.append({"dom": nettoyer_equipe(l), "ext": nettoyer_equipe(lignes[i + 3]), "comp": compet,
                               "coup_envoi": kick.isoformat()})
                i += 4
                continue
        info = decomposer_ligne(l)
        if not info:
            i += 1
            continue
        match = {"dom": info["dom"], "ext": info["ext"], "comp": compet}
        if info["cotes"]:
            match["cotes"] = info["cotes"]
        if info["repartition"]:
            match["repartition"] = info["repartition"]
        if info["heure"]:
            kick = dt.datetime.combine(jour_courant, dt.time(*info["heure"]), tzinfo=TZ)
            match["coup_envoi"] = kick.isoformat()
        # Cotes et score écrits sur les lignes suivantes (copie Pronosoft / Parions Sport)
        j, cotes = i + 1, []
        while j < len(lignes) and j <= i + 12:
            lj = lignes[j]
            if decomposer_ligne(lj) or RE_COMPET.match(sans_accents(lj).lower()):
                break
            if re.fullmatch(r"\d{1,3}[.,]\d{1,2}", lj):
                v = lire_nombre(lj)
                if v and v > 1.0:
                    cotes.append(v)
            ms = RE_SCORE_SEUL.match(lj)
            if ms and "score" not in match:
                match["score"] = (int(ms.group(1)), int(ms.group(2)))
            j += 1
        if "cotes" not in match and len(cotes) >= 3:
            match["cotes"] = cotes[:3]
        if info["score"]:
            match["score"] = info["score"]
        if info["choix"]:
            match["choix"] = info["choix"]
        matchs.append(match)
        i = j if j > i + 1 else i + 1
    return matchs


def lignes_ordre(texte: str, n: int) -> list[list[str]]:
    """Lignes du type « 1 2 2 N 1 1N 2 1 » : un choix par match, dans l'ordre de la grille."""
    res = []
    for l in texte.splitlines():
        toks = re.split(r"[\s,;|/]+", l.strip().upper().replace("X", "N"))
        toks = [t for t in toks if t]
        if toks and len(toks) == n and all(re.fullmatch(r"[12N]{1,3}", t) for t in toks):
            res.append(toks)
        elif n and re.fullmatch(r"[12N]+", l.strip().upper().replace("X", "N")) and len(l.strip()) == n:
            res.append(list(l.strip().upper().replace("X", "N")))
    return res


# --------------------------------------------------------------------------- #
#  Données (grilles, consensus) — fichier JSON à côté de l'appli
# --------------------------------------------------------------------------- #
def grille_depart() -> dict:
    """Grille du moment (Loto Foot 8 n°176) pour que l'appli ne s'ouvre pas vide."""
    noms = [("Nice", "Toulouse"), ("Versailles 78", "Nantes"), ("Clermont", "Red Star"), ("Bayonne", "Angers"),
            ("CA Pontarlier", "St Etienne"), ("Reims", "Rouen"), ("Nîmes", "Cannes"), ("Frosinone", "Lazio Rome")]
    return nouvelle_grille("Loto Foot 8 n°176", "LF8", [{"dom": d, "ext": e} for d, e in noms],
                           dt.datetime(2026, 12, 18, 17, 55, tzinfo=TZ))


def nouvelle_grille(nom: str, type_: str, matchs: list[dict], limite: dt.datetime | None) -> dict:
    propres = []
    for m in matchs:
        propres.append({
            "dom": m["dom"], "ext": m["ext"], "comp": m.get("comp"),
            "coup_envoi": m.get("coup_envoi"), "cotes": m.get("cotes"),
            "repartition": m.get("repartition"), "votes": [0.0, 0.0, 0.0], "sources": 0,
            "forme_dom": None, "forme_ext": None,
        })
    if not limite:
        envois = [dt.datetime.fromisoformat(m["coup_envoi"]) for m in propres if m.get("coup_envoi")]
        limite = min(envois) if envois else None
    jour = (limite or maintenant()).date()
    return {"id": uuid.uuid4().hex[:8], "nom": nom, "type": type_, "limite": limite.isoformat() if limite else None,
            "jour": jour.isoformat(), "matchs": propres, "graine": random.randint(1, 10 ** 6),
            "resultats": None, "scores": None, "cree": maintenant().isoformat()}


def charger_donnees() -> dict:
    if FICHIER_DONNEES.exists():
        try:
            d = json.loads(FICHIER_DONNEES.read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("grilles"), list):
                return d
        except (OSError, json.JSONDecodeError):
            pass
    return {"grilles": [grille_depart()]}


def sauver_donnees() -> None:
    try:
        tmp = FICHIER_DONNEES.with_suffix(".tmp")
        tmp.write_text(json.dumps(st.session_state.donnees, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(FICHIER_DONNEES)
    except OSError:
        pass


def charger_historique() -> pd.DataFrame:
    if FICHIER_HISTO.exists():
        try:
            return pd.read_csv(FICHIER_HISTO, sep=";", dtype=str)
        except Exception:
            pass
    return pd.DataFrame(columns=COLONNES_HISTO)


COLONNES_HISTO = ["date", "grille_id", "grille", "type", "strategie", "budget", "cout", "num", "match",
                  "choix", "score", "resultat", "juste"]


def sauver_historique() -> None:
    try:
        st.session_state.historique.to_csv(FICHIER_HISTO, sep=";", index=False)
    except OSError:
        pass


def grille_par_id(gid: str | None) -> dict | None:
    for g in st.session_state.donnees["grilles"]:
        if g["id"] == gid:
            return g
    return None


# --------------------------------------------------------------------------- #
#  Le cerveau : probabilités de chaque match
# --------------------------------------------------------------------------- #
def points_forme(forme: str | None) -> float | None:
    if not forme:
        return None
    pts = {"V": 3, "G": 3, "N": 1, "D": 0, "P": 0}
    v = [pts[c] for c in forme.upper() if c in pts]
    return sum(v) / len(v) if v else None


def proba_niveau(m: dict) -> tuple[list[float], bool]:
    rd, ok_d = niveau_equipe(m["dom"])
    re_, ok_e = niveau_equipe(m["ext"])
    for cle, signe in (("forme_dom", 1), ("forme_ext", -1)):
        p = points_forme(m.get(cle))
        if p is not None:
            if signe > 0:
                rd += (p - 1.4) * 35
            else:
                re_ += (p - 1.4) * 35
    ecart = rd + 55 - re_
    e = 1 / (1 + 10 ** (-ecart / 400))
    pn = max(0.12, 0.27 - 0.20 * abs(e - 0.5))
    return [e * (1 - pn), pn, (1 - e) * (1 - pn)], (ok_d or ok_e)


def normaliser(v: list[float]) -> list[float]:
    s = sum(v)
    return [x / s for x in v] if s > 0 else [1 / 3] * 3


def probas_match(m: dict, poids_cotes: float) -> dict:
    sources, poids, vecteurs = [], [], []
    p_niv, connu = proba_niveau(m)
    p_cotes = normaliser([1 / c for c in m["cotes"]]) if m.get("cotes") and len(m["cotes"]) == 3 else None
    if p_cotes:
        vecteurs.append(p_cotes); poids.append(poids_cotes); sources.append("cotes")
    vecteurs.append(p_niv)
    poids.append(0.15 if p_cotes else (0.55 if connu else 0.25))
    sources.append("forme" if (m.get("forme_dom") or m.get("forme_ext")) else "niveau")
    votes = m.get("votes") or [0, 0, 0]
    nb_avis = m.get("sources", 0)
    if sum(votes) > 0:
        vecteurs.append(normaliser([v + 0.4 for v in votes]))
        poids.append(0.30 * min(1.0, nb_avis / 3) + 0.05)
        sources.append(f"consensus ({nb_avis})")
    p_rep = normaliser(m["repartition"]) if m.get("repartition") else None
    if p_rep:
        vecteurs.append(p_rep); poids.append(0.10); sources.append("répartition")
    total = sum(poids)
    p = [sum(w * v[k] for w, v in zip(poids, vecteurs)) / total for k in range(3)]
    p = normaliser(p)
    pop = p_rep or p_cotes or p
    return {"p": p, "pop": pop, "sources": sources, "connu": connu or bool(p_cotes) or sum(votes) > 0}


# --------------------------------------------------------------------------- #
#  Construction des grilles (stratégies + budget)
# --------------------------------------------------------------------------- #
def construire(grille: dict, strategie: str, budget: float, prix: float, poids_cotes: float) -> dict:
    P = [probas_match(m, poids_cotes) for m in grille["matchs"]]
    n = len(P)
    probs = [x["p"] for x in P]
    base = [max(range(3), key=lambda k: (p[k], -k)) for p in probs]
    surprise = [False] * n

    if strategie in ("equilibre", "surprises") and n:
        nb = 1 if strategie == "equilibre" else max(2, round(n / 4))
        candidats = []
        for i, x in enumerate(P):
            ordre = sorted(range(3), key=lambda k: -x["p"][k])
            sec = ordre[1]
            p_sec = x["p"][sec]
            if p_sec < 0.24:
                continue
            valeur = p_sec / max(x["pop"][sec], 0.05)
            candidats.append((p_sec * valeur, i, sec))
        for _, i, sec in sorted(candidats, reverse=True)[:nb]:
            base[i], surprise[i] = sec, True
    elif strategie == "hasard":
        rng = random.Random(grille.get("graine", 1))
        for i, p in enumerate(probs):
            w = [x ** 1.3 for x in p]
            base[i] = rng.choices(range(3), weights=w)[0]
            surprise[i] = base[i] != max(range(3), key=lambda k: p[k])

    choix = [[b] for b in base]
    max_comb = max(1, int(budget / prix + 1e-9)) if prix > 0 else 1
    couv = lambda i: sum(probs[i][k] for k in choix[i])
    nb_comb = lambda: math.prod(len(c) for c in choix)
    while True:
        courant, meilleur = nb_comb(), None
        for i, c in enumerate(choix):
            t = len(c)
            if t == 3 or courant // t * (t + 1) > max_comb:
                continue
            reste = sorted((k for k in range(3) if k not in c), key=lambda k: -probs[i][k])
            ajout = reste[0]
            avant = couv(i)
            gain = math.log((avant + probs[i][ajout]) / avant) / math.log((t + 1) / t)
            if meilleur is None or gain > meilleur[0]:
                meilleur = (gain, i, ajout)
        if meilleur is None:
            break
        choix[meilleur[1]].append(meilleur[2])

    nbc = nb_comb()
    chance = math.prod(couv(i) for i in range(n)) if n else 0.0
    tailles = [len(c) for c in choix]
    textes = ["".join(ISSUES[k] for k in sorted(c)) for c in choix]
    return {"P": P, "base": base, "surprise": surprise, "choix": choix, "textes": textes,
            "nb": nbc, "cout": nbc * prix, "chance": chance,
            "simples": tailles.count(1), "doubles": tailles.count(2), "triples": tailles.count(3)}


def chance_txt(c: float) -> str:
    if c <= 0:
        return "—"
    sur = 1 / c
    if sur < 1000:
        return f"1 chance sur {int(round(sur))}"
    return f"1 chance sur {int(round(sur)):,}".replace(",", " ")


def verdict(p: list[float]) -> tuple[str, str]:
    ordre = sorted(range(3), key=lambda k: -p[k])
    a, b = ordre[0], ordre[1]
    if p[a] >= 0.60:
        return f"Favori net : {ISSUES[a]}", VERT
    if p[a] >= 0.45:
        return f"Favori : {ISSUES[a]} (prudence)", ORANGE
    return f"Match ouvert : double {''.join(ISSUES[k] for k in sorted([a, b]))}", ROUGE


# --------------------------------------------------------------------------- #
#  Habillage (CSS + morceaux HTML)
# --------------------------------------------------------------------------- #
CSS = f"""
<style>
.block-container {{ padding-top: 3.2rem; padding-bottom: 2rem; max-width: 1100px; }}
.hero {{ background: linear-gradient(120deg, #0D1B3E 0%, {BLEU} 55%, {VERT} 100%); border-bottom: 5px solid {ROUGE};
  border-radius: 16px; padding: 16px 20px; color: #fff; margin-bottom: 8px; display: flex;
  justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }}
.hero h1 {{ font-size: 1.65rem; margin: 0; padding: 0; color: #fff; font-weight: 800; }}
.hero p {{ margin: 2px 0 0; opacity: .92; font-size: .9rem; color: #fff; }}
.ia-pill {{ background: #fff; color: {BLEU}; font-weight: 800; border-radius: 999px; padding: 6px 14px; font-size: .85rem; }}
.date-band {{ background: #2E3A4B; color: #fff; text-align: center; border-radius: 10px; padding: 9px 8px;
  font-weight: 800; letter-spacing: .04em; text-transform: uppercase; margin-bottom: 8px; font-size: .95rem; }}
.etq {{ border-radius: 999px; padding: 2px 10px; margin-left: 8px; font-size: .72rem; color: #fff; white-space: nowrap; }}
.sec {{ display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 1.05rem; margin: 10px 0 6px; flex-wrap: wrap; }}
.sec .par {{ background: linear-gradient(90deg, {BLEU}, {VERT}); color: #fff; border-radius: 999px; padding: 2px 10px;
  font-size: .68rem; font-weight: 700; }}
.lf {{ background: #fff; border-radius: 14px; overflow: hidden; border: 1px solid #d5dbe3; margin: 4px 0 6px;
  box-shadow: 0 2px 8px rgba(0,0,0,.08); }}
.lf-head {{ background: #1b2430; color: #fff; text-align: center; font-weight: 800; font-size: 1.15rem; padding: 10px; }}
.lf-sub {{ text-align: center; color: #222; padding: 6px 8px 4px; font-size: .9rem; display: flex;
  justify-content: center; gap: 6px 12px; flex-wrap: wrap; }}
.lf-sub b {{ color: {ROUGE}; }}
.lf-row {{ display: grid; grid-template-columns: 30px minmax(0,1fr) 46px 46px 46px minmax(0,1fr); gap: 5px;
  align-items: center; padding: 3px 8px; }}
.lf-num {{ background: #e3e6ea; color: #333; text-align: center; border-radius: 4px; padding: 7px 0; font-weight: 600; }}
.lf-team {{ background: #eceef1; padding: 9px 8px; font-weight: 700; color: #111; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; font-size: .98rem; }}
.lf-team.d {{ text-align: right; }}
.bx {{ border: 2px solid #2f6a8f; border-radius: 7px; height: 46px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; color: #2f6a8f; font-weight: 800; font-size: 1.1rem; line-height: 1;
  background: #fff; }}
.bx small {{ font-size: .6rem; font-weight: 600; margin-top: 3px; opacity: .85; }}
.bx.on {{ background: {BLEU}; border-color: {BLEU}; color: #fff; }}
.bx.surp {{ background: {ROUGE}; border-color: {ROUGE}; color: #fff; }}
.bx.add {{ background: {VERT}; border-color: {VERT}; color: #fff; }}
.bx.ok {{ outline: 3px solid #FFC107; outline-offset: 1px; }}
.lf-foot {{ display: flex; justify-content: space-between; padding: 8px 12px 6px; font-size: .95rem; color: #222; }}
.lf-cost {{ background: #263a4d; color: #fff; padding: 8px 14px; display: flex; justify-content: space-between;
  font-weight: 700; flex-wrap: wrap; gap: 4px; }}
.lf-leg {{ display: flex; gap: 10px; flex-wrap: wrap; font-size: .72rem; color: #555; padding: 0 12px 6px; }}
.lf-leg span::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 3px;
  margin-right: 4px; vertical-align: -1px; background: var(--c); }}
.tk-wrap {{ display: flex; flex-wrap: wrap; gap: 12px; margin: 4px 0 8px; }}
.tk {{ flex: 1 1 260px; border-radius: 16px; padding: 14px; color: #fff; box-shadow: 0 3px 10px rgba(0,0,0,.15); }}
.tk h4 {{ margin: 0; padding: 0; font-size: 1.05rem; color: #fff; font-weight: 800; }}
.tk .ex {{ font-size: .8rem; opacity: .92; margin: 2px 0 10px; }}
.pills {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.pl {{ background: #fff; color: #111; border-radius: 999px; min-width: 44px; height: 44px; display: inline-flex;
  flex-direction: column; align-items: center; justify-content: center; font-weight: 800; font-size: .98rem; padding: 0 7px; }}
.pl small {{ font-size: .56rem; color: #777; font-weight: 700; line-height: 1; margin-bottom: 1px; }}
.pl.s {{ box-shadow: inset 0 0 0 3px #FFC107; }}
.tk .ft {{ margin-top: 10px; font-size: .84rem; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px;
  font-weight: 700; }}
.kpi-wrap {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 4px 0 8px; }}
.kpi {{ flex: 1 1 150px; border-radius: 14px; padding: 12px; color: #fff; text-align: center; }}
.kpi .v {{ font-size: 1.6rem; font-weight: 800; line-height: 1.1; }}
.kpi .l {{ font-size: .78rem; opacity: .92; }}
.cd {{ display: inline-block; background: {ROUGE}; color: #fff; border-radius: 999px; padding: 2px 10px; font-weight: 700;
  font-size: .82rem; }}
.cd.ferme {{ background: #555; }}
.ia-box {{ border: 2px solid {BLEU}; border-radius: 14px; padding: 10px; margin: 6px 0; background: #f5f9ff; }}
.ia-row {{ display: grid; grid-template-columns: 26px minmax(0,1.4fr) repeat(3, 52px) minmax(0,1.3fr); gap: 5px;
  align-items: center; padding: 4px 0; border-bottom: 1px solid #dde5f0; font-size: .86rem; color: #111; }}
.ia-row:last-child {{ border-bottom: none; }}
.ia-p {{ text-align: center; font-weight: 800; border-radius: 6px; padding: 4px 0; background: #e8eef7; }}
.ia-p.top {{ background: {BLEU}; color: #fff; }}
.ia-v {{ font-weight: 700; font-size: .78rem; }}
.ia-src {{ font-size: .68rem; color: #666; }}
.foot {{ text-align: center; color: #777; font-size: .82rem; margin-top: 24px; padding-top: 10px; border-top: 1px solid #ddd; }}
div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] {{
  background: {ROUGE}; border-color: {ROUGE}; color: #fff; padding: .2rem .8rem; min-height: 0; font-size: .88rem; }}
div.stButton > button[kind="secondary"] {{ padding: .15rem .7rem; min-height: 0; font-size: .85rem; }}
@media (max-width: 520px) {{
  .hero h1 {{ font-size: 1.3rem; }}
  .lf-row {{ grid-template-columns: 22px minmax(0,1fr) 38px 38px 38px minmax(0,1fr); gap: 3px; padding: 3px 4px; }}
  .lf-team {{ font-size: .84rem; padding: 8px 4px; }}
  .bx {{ height: 42px; font-size: .98rem; }}
  .ia-row {{ grid-template-columns: 20px minmax(0,1fr) repeat(3, 40px); }}
  .ia-row .ia-v {{ grid-column: 2 / -1; }}
}}
</style>
"""


def section(titre: str) -> None:
    st.markdown(f'<div class="sec">{titre}<span class="par">par l\'IA Kamusona</span></div>', unsafe_allow_html=True)


def bandeau_date(jour: dt.date) -> None:
    auj = maintenant().date()
    texte = f"📅 {JOURS[jour.weekday()]} {jour.day} {MOIS[jour.month - 1]} {jour.year}"
    if jour == auj:
        etq = f'<span class="etq" style="background:{VERT}">AUJOURD\'HUI</span>'
    elif jour < auj:
        etq = f'<span class="etq" style="background:{ROUGE}">JOUR PASSÉ</span>'
    else:
        etq = f'<span class="etq" style="background:{BLEU}">À VENIR</span>'
    st.markdown(f'<div class="date-band">{esc(texte)}{etq}</div>', unsafe_allow_html=True)


def compte_a_rebours(limite_iso: str | None) -> str:
    if not limite_iso:
        return ""
    limite = dt.datetime.fromisoformat(limite_iso)
    reste = limite - maintenant()
    if reste.total_seconds() <= 0:
        return '<span class="cd ferme">🔒 Validation fermée</span>'
    h, r = divmod(int(reste.total_seconds()), 3600)
    j, h = divmod(h, 24)
    mn = r // 60
    txt = (f"{j} j {h} h" if j else f"{h} h {mn:02d} min") if (j or h) else f"{mn} min"
    return f'<span class="cd">⏳ {txt}</span>'


def date_limite_txt(limite_iso: str | None) -> str:
    if not limite_iso:
        return "Date limite non indiquée"
    d = dt.datetime.fromisoformat(limite_iso)
    return f"Validation avant {JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]} {d.hour}h{d.minute:02d}"


def html_grille(g: dict, res: dict, resultats: list | None = None) -> str:
    lignes = []
    for i, m in enumerate(g["matchs"]):
        p = res["P"][i]["p"]
        cases = []
        for k in range(3):
            cls = "bx"
            if k in res["choix"][i]:
                if k == res["base"][i]:
                    cls += " surp" if res["surprise"][i] else " on"
                else:
                    cls += " add"
            if resultats and resultats[i] == ISSUES[k]:
                cls += " ok"
            cases.append(f'<div class="{cls}">{ISSUES[k]}<small>{round(p[k] * 100)}%</small></div>')
        lignes.append(f'<div class="lf-row"><div class="lf-num">{i + 1}</div>'
                      f'<div class="lf-team d" title="{esc(m["dom"])}">{esc(m["dom"])}</div>{"".join(cases)}'
                      f'<div class="lf-team" title="{esc(m["ext"])}">{esc(m["ext"])}</div></div>')
    leg = (f'<div class="lf-leg"><span style="--c:{BLEU}">Choix du robot</span>'
           f'<span style="--c:{ROUGE}">Outsider</span><span style="--c:{VERT}">Double / triple</span>'
           + ('<span style="--c:#FFC107">Résultat réel</span>' if resultats else "") + "</div>")
    return (f'<div class="lf"><div class="lf-head">{esc(g["nom"])}</div>'
            f'<div class="lf-sub">{esc(date_limite_txt(g.get("limite")))} {compte_a_rebours(g.get("limite"))}</div>'
            f'{"".join(lignes)}'
            f'<div class="lf-foot"><span>Simples : {res["simples"]}</span><span>Doubles : {res["doubles"]}</span>'
            f'<span>Triples : {res["triples"]}</span></div>{leg}'
            f'<div class="lf-cost"><span>Coût : {fr(res["cout"], 2).replace(",00", "")} €</span>'
            f'<span>{res["nb"]} combinaison(s) • {chance_txt(res["chance"])}</span></div></div>')


def html_ticket(cle: str, g: dict, res: dict) -> str:
    s = STRATEGIES[cle]
    pills = "".join(
        f'<span class="pl{" s" if res["surprise"][i] else ""}"><small>{i + 1}</small>{t}</span>'
        for i, t in enumerate(res["textes"]))
    return (f'<div class="tk" style="background:{s["couleur"]}"><h4>{s["nom"]}</h4><div class="ex">{s["ex"]}</div>'
            f'<div class="pills">{pills}</div><div class="ft"><span>💶 {fr(res["cout"], 2).replace(",00", "")} € '
            f'• {res["nb"]} comb.</span><span>🎯 {fr(res["chance"] * 100, 2)} %</span></div></div>')


def html_kpis(items: list[tuple[str, str, str]]) -> str:
    return '<div class="kpi-wrap">' + "".join(
        f'<div class="kpi" style="background:{c}"><div class="v">{esc(v)}</div><div class="l">{esc(l)}</div></div>'
        for v, l, c in items) + "</div>"


def html_ia(g: dict, res: dict) -> str:
    lignes = []
    for i, m in enumerate(g["matchs"]):
        x = res["P"][i]
        p = x["p"]
        top = max(range(3), key=lambda k: p[k])
        v, coul = verdict(p)
        cells = "".join(f'<div class="ia-p{" top" if k == top else ""}">{round(p[k] * 100)}%</div>' for k in range(3))
        src = " • ".join(x["sources"])
        lignes.append(f'<div class="ia-row"><div><b>{i + 1}</b></div><div>{esc(m["dom"])} – {esc(m["ext"])}'
                      f'<div class="ia-src">{esc(src)}</div></div>{cells}'
                      f'<div class="ia-v" style="color:{coul}">{esc(v)}</div></div>')
    entete = ('<div class="ia-row" style="font-weight:800"><div>#</div><div>Match</div>'
              '<div style="text-align:center">1</div><div style="text-align:center">N</div>'
              '<div style="text-align:center">2</div><div>Avis IA</div></div>')
    return f'<div class="ia-box">{entete}{"".join(lignes)}</div>'


# --------------------------------------------------------------------------- #
#  Fusion des informations collées dans l'onglet Consensus
# --------------------------------------------------------------------------- #
def score_nom(a: str, b: str) -> float:
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    r = difflib.SequenceMatcher(None, na, nb).ratio()
    ta = {t for t in na.split() if t not in MOTS_VIDES and not t.isdigit()}
    tb = {t for t in nb.split() if t not in MOTS_VIDES and not t.isdigit()}
    if ta & tb:
        r = max(r, 0.85)
    return r


def retrouver_match(g: dict, dom: str, ext: str | None = None) -> int | None:
    meilleur, idx = 0.0, None
    for i, m in enumerate(g["matchs"]):
        if ext:
            s = score_nom(dom, m["dom"]) + score_nom(ext, m["ext"])
            s = max(s, score_nom(dom, m["ext"]) + score_nom(ext, m["dom"]) - 0.3)
            seuil = 1.3
        else:
            s = max(score_nom(dom, m["dom"]), score_nom(dom, m["ext"]))
            seuil = 0.8
        if s > meilleur and s >= seuil:
            meilleur, idx = s, i
    return idx


def inverse_si_besoin(g: dict, i: int, dom: str) -> bool:
    m = g["matchs"][i]
    return score_nom(dom, m["ext"]) > score_nom(dom, m["dom"])


def ajouter_vote(m: dict, choix: str) -> None:
    lettres = [c for c in choix.upper().replace("X", "N") if c in ISSUES]
    if not lettres:
        return
    for c in set(lettres):
        m["votes"][ISSUES.index(c)] += 1 / len(set(lettres))


def integrer_consensus(g: dict, texte: str) -> dict:
    bilan = {"votes": 0, "cotes": 0, "repartitions": 0, "formes": 0, "grilles": 0, "inconnus": 0}
    n = len(g["matchs"])
    touches = set()
    for ordre in lignes_ordre(texte, n):
        for i, c in enumerate(ordre):
            ajouter_vote(g["matchs"][i], c)
            touches.add(i)
        bilan["grilles"] += 1
    for l in texte.splitlines():
        l = l.strip()
        mf = RE_FORME.match(l)
        if mf and not RE_SEP.search(mf.group(1)):
            i = retrouver_match(g, mf.group(1))
            if i is not None:
                cle = "forme_ext" if inverse_si_besoin(g, i, mf.group(1)) else "forme_dom"
                g["matchs"][i][cle] = mf.group(2).upper()
                bilan["formes"] += 1
            continue
    for x in extraire_matchs(texte):
        i = retrouver_match(g, x["dom"], x["ext"])
        if i is None:
            bilan["inconnus"] += 1
            continue
        m = g["matchs"][i]
        inv = score_nom(x["dom"], m["ext"]) + score_nom(x["ext"], m["dom"]) > \
            score_nom(x["dom"], m["dom"]) + score_nom(x["ext"], m["ext"])
        if x.get("cotes"):
            c = x["cotes"]
            m["cotes"] = [c[2], c[1], c[0]] if inv else c
            bilan["cotes"] += 1
        if x.get("repartition"):
            r = x["repartition"]
            m["repartition"] = [r[2], r[1], r[0]] if inv else r
            bilan["repartitions"] += 1
        if x.get("choix"):
            ch = x["choix"]
            if inv:
                ch = ch.replace("1", "#").replace("2", "1").replace("#", "2")
            ajouter_vote(m, ch)
            touches.add(i)
            bilan["votes"] += 1
    for i in touches:
        g["matchs"][i]["sources"] = g["matchs"][i].get("sources", 0) + 1
    return bilan


def lire_resultats(g: dict, texte: str) -> tuple[list, list, int]:
    n = len(g["matchs"])
    res = list(g.get("resultats") or [None] * n)
    scores = list(g.get("scores") or [None] * n)
    trouves = 0
    ordres = [o for o in lignes_ordre(texte, n) if all(len(t) == 1 for t in o)]
    if ordres:
        res = ordres[-1]
        trouves = n
    for x in extraire_matchs(texte):
        if not x.get("score"):
            continue
        i = retrouver_match(g, x["dom"], x["ext"])
        if i is None:
            continue
        a, b = x["score"]
        if inverse_si_besoin(g, i, x["dom"]):
            a, b = b, a
        scores[i] = f"{a}-{b}"
        res[i] = "1" if a > b else ("N" if a == b else "2")
        trouves += 1
    return res, scores, trouves


# --------------------------------------------------------------------------- #
#  Application
# --------------------------------------------------------------------------- #
st.set_page_config(page_title=f"{APP_NOM} — {SIGNATURE}", page_icon="⚽", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

if "donnees" not in st.session_state:
    st.session_state.donnees = charger_donnees()
if "historique" not in st.session_state:
    st.session_state.historique = charger_historique()
ss = st.session_state
ss.setdefault("budget", 2)
ss.setdefault("prix", 1.0)
ss.setdefault("poids_cotes", 0.60)
if "grille_choisie" not in ss or not grille_par_id(ss.get("grille_choisie")):
    grilles = ss.donnees["grilles"]
    ss.grille_choisie = grilles[0]["id"] if grilles else None

# ----- Menu de gauche -----
with st.sidebar:
    jour = st.date_input("📅 Date", value=maintenant().date(), format="DD/MM/YYYY")
    if st.button("🔄 Actualiser les données", type="primary", width="stretch"):
        ss.donnees = charger_donnees()
        ss.historique = charger_historique()
        st.rerun()
    with st.expander("⚙️ Réglages — clique pour voir", expanded=False):
        ss.prix = st.number_input("Prix d'une combinaison (€)", 0.1, 10.0, float(ss.prix), 0.1)
        ss.poids_cotes = st.slider("Poids des cotes dans le calcul", 0.2, 0.9, float(ss.poids_cotes), 0.05,
                                   help="Plus haut = le robot suit davantage les bookmakers.")
        noms = {g["id"]: f'{g["nom"]} ({g["jour"]})' for g in ss.donnees["grilles"]}
        if noms:
            a_suppr = st.selectbox("Supprimer une grille", list(noms), format_func=lambda k: noms[k])
            if st.button("🗑️ Supprimer cette grille"):
                ss.donnees["grilles"] = [g for g in ss.donnees["grilles"] if g["id"] != a_suppr]
                sauver_donnees()
                st.rerun()
        st.caption("Joueurs Info Service : 09 74 75 13 13")

# ----- Hero + bandeau date -----
st.markdown(f'<div class="hero"><div><h1>⚽ Kamusona SmartProno</h1>'
            f'<p>Grilles du jour • le robot coche les gagnants • {SIGNATURE}</p></div>'
            f'<span class="ia-pill">🤖 IA incluse</span></div>', unsafe_allow_html=True)
bandeau_date(jour)

onglets = st.tabs(["⚽ Grilles du jour", "🎟️ Tickets suggérés", "🧠 Consensus", "🏁 Résultats", "📊 Bilan"])

# =========================== Onglet 1 : Grilles du jour =========================== #
with onglets[0]:
    grilles = ss.donnees["grilles"]
    with st.expander("📋 Coller une nouvelle grille — clique pour ouvrir", expanded=not grilles):
        texte = st.text_area("Colle ici la grille (Pronosoft, FDJ, Winamax, Parions Sport…)", height=150,
                             key="txt_grille", placeholder="Loto Foot 8 n°177\nNice - Toulouse\nReims - Rouen\n…")
        nom_libre = st.text_input("Nom (facultatif)", key="nom_grille", placeholder="ex : Ma grille du samedi")
        if st.button("➕ Créer la grille", type="primary"):
            matchs = extraire_matchs(texte)
            if not matchs:
                st.error("Je n'ai trouvé aucun match. Exemple de ligne : Nice - Toulouse")
            else:
                nom, type_ = lire_nom_grille(texte)
                if not type_:
                    type_ = f"LF{len(matchs)}" if len(matchs) in (7, 8, 12, 15) else "Perso"
                limite = lire_date_limite(texte, maintenant())
                g = nouvelle_grille(nom_libre.strip() or nom or "", type_, matchs, limite)
                if not g["limite"]:
                    g["jour"] = jour.isoformat()
                if not g["nom"]:
                    jg = dt.date.fromisoformat(g["jour"])
                    g["nom"] = f"Grille du {jg.strftime('%d/%m')} ({len(matchs)} matchs)"
                nom = g["nom"]
                ss.donnees["grilles"].insert(0, g)
                ss.grille_choisie = g["id"]
                sauver_donnees()
                st.success(f"✅ {len(matchs)} matchs ajoutés dans « {nom} ».")
                st.rerun()

    c1, c2 = st.columns([1, 1])
    with c1:
        types = sorted({g["type"] for g in grilles})
        filtre = st.multiselect("Type de grille", types, default=[], placeholder="Toutes les grilles")
    with c2:
        recherche = st.text_input("🔎 Rechercher une équipe", placeholder="ex : Nice")

    def visible(g: dict) -> bool:
        if filtre and g["type"] not in filtre:
            return False
        if recherche:
            r = norm(recherche)
            return any(r in norm(m["dom"]) or r in norm(m["ext"]) for m in g["matchs"])
        return True

    du_jour = [g for g in grilles if g["jour"] == jour.isoformat() and visible(g)]
    a_venir = sorted([g for g in grilles if g["jour"] > jour.isoformat() and visible(g)], key=lambda g: g["jour"])
    if du_jour:
        a_montrer, titre = du_jour, "Grilles du jour"
    else:
        a_montrer, titre = a_venir[:4], "Prochaines grilles"
    section(f"⚽ {titre}")
    if not a_montrer:
        st.info("Aucune grille pour cette date. Colle une grille juste au-dessus 👆")

    for g in a_montrer:
        cle_s = f"strat_{g['id']}"
        ss.setdefault(cle_s, "logique")
        strat = st.radio("Stratégie", list(STRATEGIES), horizontal=True, key=cle_s,
                         format_func=lambda k: STRATEGIES[k]["nom"], label_visibility="collapsed")
        res = construire(g, strat, ss.budget, ss.prix, ss.poids_cotes)
        st.markdown(html_grille(g, res), unsafe_allow_html=True)
        b1, b2, b3 = st.columns([1.2, 1.4, 1])
        with b1:
            choisie = ss.grille_choisie == g["id"]
            if st.button("✅ Grille choisie" if choisie else "🎯 Choisir cette grille", key=f"ch_{g['id']}",
                         type="primary", disabled=choisie):
                ss.grille_choisie = g["id"]
                st.rerun()
        with b2:
            cle_ia = f"ia_{g['id']}"
            if st.button("🤖 Pronostic IA Kamusona", key=f"bia_{g['id']}"):
                ss[cle_ia] = not ss.get(cle_ia, False)
                st.rerun()
        with b3:
            if strat == "hasard" and st.button("🎲 Relancer", key=f"rl_{g['id']}"):
                g["graine"] = random.randint(1, 10 ** 6)
                sauver_donnees()
                st.rerun()
        if ss.get(f"ia_{g['id']}"):
            st.markdown(html_ia(g, res), unsafe_allow_html=True)
            if st.button("✖ Fermer", key=f"fia_{g['id']}"):
                ss[f"ia_{g['id']}"] = False
                st.rerun()
        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    autres = [g for g in grilles if g not in a_montrer]
    if autres:
        with st.expander(f"🗂️ Autres grilles ({len(autres)}) — clique pour voir"):
            for g in autres:
                c_a, c_b = st.columns([3, 1])
                c_a.write(f"**{g['nom']}** — {g['jour']} — {len(g['matchs'])} matchs")
                if c_b.button("🎯 Choisir", key=f"cha_{g['id']}"):
                    ss.grille_choisie = g["id"]
                    st.rerun()

    with st.expander("📖 Mode d'emploi — clique pour lire"):
        st.markdown(
            "- **Coller une grille** : sur Pronosoft ou FDJ, sélectionne la grille (ou les matchs), copie, colle, clique.\n"
            "- Lignes acceptées : `Nice - Toulouse`, `Nice vs Toulouse 1,85 3,40 4,20`, `21h00 Reims - Rouen`.\n"
            "- **Bleu** = choix du robot, **rouge** = outsider, **vert** = double/triple ajouté par le budget.\n"
            "- Le petit % sous chaque case = probabilité calculée par le robot.\n"
            "- Ajoute des cotes, des pronostics ou la forme dans l'onglet 🧠 Consensus : le robot devient plus précis.")

# =========================== Onglet 2 : Tickets suggérés =========================== #
with onglets[1]:
    st.caption("Pour mettre à jour les tickets suggérés, choisis ta grille dans l'onglet 1.")
    g = grille_par_id(ss.grille_choisie)
    if not g:
        st.info("Aucune grille choisie.")
    else:
        section(f"🎟️ {esc(g['nom'])}")
        if ss.budget not in BUDGETS:
            ss.budget = 2
        st.radio("💶 Mon budget", BUDGETS, key="budget", horizontal=True, format_func=lambda b: f"{b} €")
        tous = {k: construire(g, k, ss.budget, ss.prix, ss.poids_cotes) for k in STRATEGIES}
        st.markdown('<div class="tk-wrap">' + "".join(html_ticket(k, g, r) for k, r in tous.items()) + "</div>",
                    unsafe_allow_html=True)
        st.markdown(html_kpis([
            (compte_a_rebours(g.get("limite")) and re.sub("<[^>]+>", "", compte_a_rebours(g.get("limite"))) or "—",
             "avant validation", NUIT),
            (str(len(g["matchs"])), "matchs", BLEU),
            (f"{ss.budget} €", "budget", ORANGE),
        ]), unsafe_allow_html=True)
        section("🧾 Grille à recopier")
        choix_s = st.radio("Quelle grille ?", list(STRATEGIES), horizontal=True, key="strat_ticket",
                           format_func=lambda k: STRATEGIES[k]["nom"], label_visibility="collapsed")
        st.markdown(html_grille(g, tous[choix_s]), unsafe_allow_html=True)
        with st.expander("📋 Texte à recopier au tabac — clique pour voir"):
            texte_t = "\n".join(f"{i + 1}. {m['dom']} - {m['ext']} : {t}"
                                for i, (m, t) in enumerate(zip(g["matchs"], tous[choix_s]["textes"])))
            st.code(f"{g['nom']} — {STRATEGIES[choix_s]['nom']}\n{texte_t}\nCoût : "
                    f"{fr(tous[choix_s]['cout'], 2)} €", language=None)

# =========================== Onglet 3 : Consensus =========================== #
with onglets[2]:
    g = grille_par_id(ss.grille_choisie)
    if not g:
        st.info("Choisis d'abord une grille dans l'onglet 1.")
    else:
        section(f"🧠 Consensus — {esc(g['nom'])}")
        txt = st.text_area("Colle ici : pronostics d'autres sites, cotes, répartition, forme des équipes…",
                           height=140, key="txt_consensus",
                           placeholder="Nice - Toulouse : 1N\nNice - Toulouse 1,85 3,40 4,20\nNice : VVNDV\n1 2 2 2 2 1 1 2")
        cc1, cc2 = st.columns([1, 1])
        if cc1.button("🧠 Ajouter au consensus", type="primary"):
            b = integrer_consensus(g, txt)
            sauver_donnees()
            morceaux = [f"{v} {k}" for k, v in b.items() if v and k != "inconnus"]
            if morceaux:
                st.success("✅ Ajouté : " + ", ".join(morceaux))
            else:
                st.warning("Rien reconnu. Regarde les exemples dans « Ce que tu peux coller ».")
            if b["inconnus"]:
                st.caption(f"{b['inconnus']} match(s) collé(s) ne sont pas dans cette grille.")
        if cc2.button("♻️ Vider le consensus"):
            for m in g["matchs"]:
                m.update(votes=[0.0, 0.0, 0.0], sources=0, repartition=None, forme_dom=None, forme_ext=None)
            sauver_donnees()
            st.rerun()

        lignes = []
        for i, m in enumerate(g["matchs"]):
            v = m.get("votes") or [0, 0, 0]
            tot = sum(v)
            barres = "".join(
                f'<div class="ia-p{" top" if tot and v[k] == max(v) else ""}">{fr(v[k], 1).replace(",0", "")}</div>'
                for k in range(3))
            infos = []
            if m.get("cotes"):
                infos.append("cotes " + " / ".join(fr(c, 2) for c in m["cotes"]))
            if m.get("repartition"):
                infos.append("répartition " + " / ".join(f"{round(r)}%" for r in m["repartition"]))
            if m.get("forme_dom") or m.get("forme_ext"):
                infos.append(f"forme {m.get('forme_dom') or '?'} / {m.get('forme_ext') or '?'}")
            lignes.append(f'<div class="ia-row"><div><b>{i + 1}</b></div><div>{esc(m["dom"])} – {esc(m["ext"])}'
                          f'<div class="ia-src">{esc(" • ".join(infos) or "aucune info")}</div></div>{barres}'
                          f'<div class="ia-v">{m.get("sources", 0)} avis</div></div>')
        entete = ('<div class="ia-row" style="font-weight:800"><div>#</div><div>Match</div>'
                  '<div style="text-align:center">1</div><div style="text-align:center">N</div>'
                  '<div style="text-align:center">2</div><div>Avis</div></div>')
        st.markdown(f'<div class="ia-box">{entete}{"".join(lignes)}</div>', unsafe_allow_html=True)

        with st.expander("📖 Ce que tu peux coller — clique pour lire"):
            st.markdown(
                "- **Un pronostic** : `Nice - Toulouse : 1N` ou `Reims - Rouen 1`\n"
                "- **Une grille complète d'un pronostiqueur** (dans l'ordre) : `1 2 2 2 2 1 1 2`\n"
                "- **Des cotes** : `Nice - Toulouse 1,85 3,40 4,20` (ou la page Pronosoft/Parions Sport copiée)\n"
                "- **La répartition des joueurs** : `Nice - Toulouse 52% 27% 21%`\n"
                "- **La forme** (5 derniers matchs) : `Nice : VVNDV` (V = victoire, N = nul, D = défaite)\n"
                "- Tu peux tout coller d'un coup, plusieurs fois : chaque collage compte comme un avis de plus.")

# =========================== Onglet 4 : Résultats =========================== #
with onglets[3]:
    g = grille_par_id(ss.grille_choisie)
    if not g:
        st.info("Choisis d'abord une grille dans l'onglet 1.")
    else:
        section(f"🏁 Résultats — {esc(g['nom'])}")
        txt_r = st.text_area("Colle les scores (page Résultats Pronosoft, ou « Nice - Toulouse 2-1 », "
                             "ou l'ordre « 1 N 2 2 1 1 2 N »)", height=120, key="txt_res")
        if st.button("🔎 Comparer avec mes grilles", type="primary"):
            r, sc, nb = lire_resultats(g, txt_r)
            if nb:
                g["resultats"], g["scores"] = r, sc
                sauver_donnees()
                st.success(f"✅ {nb} résultat(s) lus.")
            else:
                st.warning("Aucun score reconnu. Exemple : Nice - Toulouse 2-1")
        resultats = g.get("resultats")
        if resultats and any(resultats):
            tous = {k: construire(g, k, ss.budget, ss.prix, ss.poids_cotes) for k in STRATEGIES}
            kpis = []
            for k, r in tous.items():
                justes = sum(1 for i, t in enumerate(r["textes"]) if resultats[i] and resultats[i] in t)
                connus = sum(1 for x in resultats if x)
                kpis.append((f"{justes}/{connus}", STRATEGIES[k]["nom"], STRATEGIES[k]["couleur"]))
            st.markdown(html_kpis(kpis), unsafe_allow_html=True)
            voir = st.radio("Voir", list(STRATEGIES), horizontal=True, key="strat_res",
                            format_func=lambda k: STRATEGIES[k]["nom"], label_visibility="collapsed")
            st.markdown(html_grille(g, tous[voir], resultats), unsafe_allow_html=True)
            if st.button("💾 Enregistrer", type="primary"):
                h = ss.historique
                h = h[h["grille_id"] != g["id"]] if len(h) else h
                lignes_h = []
                for k, r in tous.items():
                    for i, m in enumerate(g["matchs"]):
                        if not resultats[i]:
                            continue
                        lignes_h.append({
                            "date": g["jour"], "grille_id": g["id"], "grille": g["nom"], "type": g["type"],
                            "strategie": k, "budget": ss.budget, "cout": fr(r["cout"], 2), "num": i + 1,
                            "match": f'{m["dom"]} - {m["ext"]}', "choix": r["textes"][i],
                            "score": (g.get("scores") or [None] * len(g["matchs"]))[i] or "",
                            "resultat": resultats[i], "juste": int(resultats[i] in r["textes"][i])})
                ss.historique = pd.concat([h, pd.DataFrame(lignes_h, dtype=str)], ignore_index=True)
                sauver_historique()
                st.success("💾 Enregistré dans ton historique. Pense à le télécharger !")
        h = ss.historique
        st.download_button("⬇️ Télécharger mon historique (.csv)", h.to_csv(sep=";", index=False).encode("utf-8-sig"),
                           file_name="kamusona_smartprono_historique.csv", mime="text/csv", type="primary")
        with st.expander("📂 Recharger mon historique — clique pour ouvrir"):
            f = st.file_uploader("Fichier .csv téléchargé avant", type=["csv"])
            if f is not None and st.button("📥 Recharger ce fichier"):
                try:
                    brut = f.getvalue().decode("utf-8-sig")
                    nouv = pd.read_csv(io.StringIO(brut), sep=";", dtype=str)
                    tout = pd.concat([ss.historique, nouv], ignore_index=True)
                    ss.historique = tout.drop_duplicates(subset=["grille_id", "strategie", "num"], keep="last")
                    sauver_historique()
                    st.success(f"✅ Historique rechargé ({len(ss.historique)} lignes).")
                except Exception:
                    st.error("Fichier illisible : prends bien le .csv téléchargé depuis l'appli.")
        if len(h):
            with st.expander(f"📜 Historique détaillé ({len(h)} lignes) — clique pour voir"):
                st.dataframe(h, width="stretch", hide_index=True)

# =========================== Onglet 5 : Bilan =========================== #
with onglets[4]:
    section("📊 Bilan de réussite")
    h = ss.historique
    if not len(h):
        st.info("Pas encore de résultats enregistrés. Va dans l'onglet 🏁 Résultats puis clique 💾 Enregistrer.")
    else:
        h = h.copy()
        h["juste"] = pd.to_numeric(h["juste"], errors="coerce").fillna(0).astype(int)
        nb_grilles = h["grille_id"].nunique()
        st.markdown(html_kpis([(str(nb_grilles), "grilles suivies", NUIT),
                               (str(h[h["strategie"] == "logique"].shape[0]), "matchs comptés", BLEU)]),
                    unsafe_allow_html=True)
        kp = []
        for k, s in STRATEGIES.items():
            d = h[h["strategie"] == k]
            if not len(d):
                continue
            taux = d["juste"].mean() * 100
            par_g = d.groupby("grille_id")["juste"].agg(["sum", "count"])
            parfaites = int((par_g["sum"] == par_g["count"]).sum())
            kp.append((f"{fr(taux, 0)} %", f"{s['nom']} • matchs justes", s["couleur"]))
            kp.append((str(parfaites), f"{s['nom']} • grilles 100 % justes", s["couleur"]))
        st.markdown(html_kpis(kp), unsafe_allow_html=True)
        with st.expander("📋 Détail par grille — clique pour voir"):
            t = h.groupby(["date", "grille", "strategie"])["juste"].agg(["sum", "count"]).reset_index()
            t["score"] = t["sum"].astype(str) + "/" + t["count"].astype(str)
            t["strategie"] = t["strategie"].map(lambda k: STRATEGIES.get(k, {"nom": k})["nom"])
            st.dataframe(t[["date", "grille", "strategie", "score"]], width="stretch", hide_index=True)

st.markdown(f'<div class="foot">© 2026 {SIGNATURE} — Tous droits réservés.</div>', unsafe_allow_html=True)
