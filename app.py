# -*- coding: utf-8 -*-
"""
⚽ Kamusona SmartProno — par Coach Kamusona
Grilles du jour façon Loto Foot : le robot coche les équipes gagnantes.
Kamusona : en hommage à mon père.
"""
from __future__ import annotations

import datetime as dt
import difflib
import hashlib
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
import requests
import streamlit as st
from bs4 import BeautifulSoup

# --------------------------------------------------------------------------- #
#  Réglages généraux
# --------------------------------------------------------------------------- #
APP_NOM = "Kamusona SmartProno V2 PRO"
VERSION_MOTEUR = "v2.0-p0"
SIGNATURE = "Coach Kamusona"
TZ = ZoneInfo("Europe/Paris")
DOSSIER = Path(__file__).resolve().parent
FICHIER_DONNEES = DOSSIER / "kamusona_smartprono_donnees.json"
FICHIER_HISTO = DOSSIER / "kamusona_smartprono_historique.csv"      # ancien format V1 (lecture seule)
FICHIER_TICKETS = DOSSIER / "kamusona_smartprono_tickets.csv"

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
    "cannes": 1400, "bayonne": 1370, "pontarlier": 1360, "bourgenbresse": 1450, "bourg en bresse": 1450,
    "racing cf": 1380, "racing club de france": 1380, "limonest": 1360, "chambly": 1380, "epinal": 1380,
    "fleury": 1400, "besancon": 1380, "endoume": 1340, "saint omer": 1330, "st omer": 1330, "bressuire": 1330,
    "genets anglet": 1330, "anglet": 1330, "milizac": 1300, "castanet": 1300, "sthilaire": 1300,
    "st hilaire": 1300, "saint hilaire": 1300, "thaon": 1300, "chateaubriant": 1340, "quevilly rouen": 1460,
    "lincoln": 1500, "panathinaikos": 1650, "etoile rouge": 1680, "lugano": 1620, "saint trond": 1560,
    "st trond": 1560, "egnatia": 1450, "mjallby": 1550, "craiova": 1600, "copenhague": 1680,
    "la gantoise": 1620, "gent": 1620, "brann": 1600, "cska sofia": 1580, "thun": 1550, "pafos": 1580,
    "hearts": 1580, "midtjylland": 1680, "hajduk split": 1600, "venezia": 1580, "monza": 1580,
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
    "inter": 1880, "inter milan": 1880, "internazionale": 1880, "ac milan": 1800, "naples": 1820, "napoli": 1820, "milan": 1800, "ac milan": 1800,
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
    return 1500, False   # inconnue : neutre, et signalée comme non identifiée (P0-10)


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


def decouper_grilles(texte: str) -> list[str]:
    """Une page Pronosoft contient plusieurs grilles : on coupe à chaque « Loto Foot X n°Y »."""
    lignes = texte.replace("\r", "").split("\n")
    debuts = [i for i, l in enumerate(lignes) if re.search(r"loto\s*foot\s*(7|8|12|15)\b", l, re.I)]
    if not debuts:
        return [texte]
    morceaux = []
    if any(l.strip() for l in lignes[:debuts[0]]) and extraire_matchs("\n".join(lignes[:debuts[0]])):
        morceaux.append("\n".join(lignes[:debuts[0]]))
    for k, d in enumerate(debuts):
        fin = debuts[k + 1] if k + 1 < len(debuts) else len(lignes)
        morceaux.append("\n".join(lignes[d:fin]))
    return morceaux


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
#  Récupération automatique des grilles officielles (site FDJ Parions Sport point de vente)
# --------------------------------------------------------------------------- #
PAGES_FDJ = [
    "https://www.pointdevente.parionssport.fdj.fr/grilles/ouvertes/loto-foot",
    "https://www.pointdevente.parionssport.fdj.fr/grilles/prochaines",
]
ENTETES_HTTP = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/131.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
}
RE_TETE_FDJ = re.compile(r"(?:\bLF|Loto\s*Foot)\s*(7|8|12|15)\s*N\s*°\s*(\d+)", re.I)
RE_LIMITE_FDJ = re.compile(r"(fin de valid\w*|validation avant|jouable à partir du)\.?\s*:?\s*"
                           r"(?:[a-zéû]+\s+)?(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\s*(?:à\s*)?(\d{1,2})\s*h\s*(\d{2})?", re.I)
RE_MATCH_FDJ = re.compile(r"(?:(?<![\d%])\d{1,2}\s+)?(\S.*?)\s+1\s+N\s+2\s+(\S.*?)"
                          r"(?:\s+(\d{1,3})\s*%\s*(\d{1,3})\s*%\s*(\d{1,3})\s*%)", re.I)


def page_en_texte(html_brut: str) -> str:
    soup = BeautifulSoup(html_brut, "html.parser")
    for t in soup(["script", "style", "noscript", "svg"]):
        t.decompose()
    return soup.get_text("\n")


def date_fdj(jour: int, mois: int, an: str | None, h: int, mi: int, ref: dt.datetime) -> dt.datetime | None:
    annee = int(an) + (2000 if an and len(an) == 2 else 0) if an else ref.year
    try:
        d = dt.datetime(annee, mois, jour, h, mi, tzinfo=TZ)
    except ValueError:
        return None
    if not an and d < ref - dt.timedelta(days=180):
        d = d.replace(year=annee + 1)
    return d


def lire_grilles_fdj(texte: str, ref: dt.datetime | None = None) -> list[dict]:
    """Lit les grilles Loto Foot dans le texte d'une page FDJ (titre « LF 8 N°176 fin de valid. 18/12 17h55 »)."""
    ref = ref or maintenant()
    plat = re.sub(r"\s+", " ", texte)
    tetes = list(RE_TETE_FDJ.finditer(plat))
    grilles = []
    for k, t in enumerate(tetes):
        fin = tetes[k + 1].start() if k + 1 < len(tetes) else len(plat)
        bloc = plat[t.end():fin]
        n, num = int(t.group(1)), t.group(2)
        limite, ouverte_le = None, None
        ml = RE_LIMITE_FDJ.search(bloc[:160])
        if ml:
            d = date_fdj(int(ml.group(2)), int(ml.group(3)), ml.group(4), int(ml.group(5)), int(ml.group(6) or 0), ref)
            if "jouable" in ml.group(1).lower():
                ouverte_le = d
            else:
                limite = d
            bloc = bloc[ml.end():]
        matchs = []
        for m in RE_MATCH_FDJ.finditer(bloc):
            dom = nettoyer_equipe(m.group(1))
            ext = nettoyer_equipe(m.group(2))
            if not (equipe_valide(dom) and equipe_valide(ext)):
                continue
            rep = [float(m.group(i)) for i in (3, 4, 5)]
            matchs.append({"dom": dom, "ext": ext, "repartition": rep if sum(rep) > 0 else None})
            if len(matchs) == n:
                break
        if len(matchs) == n:
            grilles.append({"nom": f"Loto Foot {n} n°{num}", "type": str(n), "limite": limite,
                            "ouverte_le": ouverte_le, "matchs": matchs})
    return grilles


@st.cache_data(ttl=1800, show_spinner=False)
def telecharger_pages_fdj() -> tuple[list[str], list[str], str]:
    textes, erreurs = [], []
    for url in PAGES_FDJ:
        try:
            r = requests.get(url, headers=ENTETES_HTTP, timeout=12)
            r.raise_for_status()
            textes.append(page_en_texte(r.text))
        except Exception as e:  # le site peut refuser ou être en panne : l'appli continue
            code = getattr(getattr(e, "response", None), "status_code", None)
            erreurs.append(f"{url.rsplit('/', 1)[-1]} : {code or type(e).__name__}")
    return textes, erreurs, maintenant().strftime("%Hh%M")


def synchroniser_fdj(donnees: dict) -> dict:
    textes, erreurs, heure = telecharger_pages_fdj()
    trouvees: dict[str, dict] = {}
    for t in textes:
        for x in lire_grilles_fdj(t):
            # la page « grilles ouvertes » (avec date limite) passe avant « prochaines grilles »
            if x["nom"] not in trouvees or (x["limite"] and not trouvees[x["nom"]]["limite"]):
                trouvees[x["nom"]] = x
    ajout = maj = 0
    for x in trouvees.values():
        g = next((g for g in donnees["grilles"] if g.get("nom") == x["nom"]), None)
        if g is None:
            g = nouvelle_grille(x["nom"], x["type"], x["matchs"], x["limite"])
            if not x["limite"] and x["ouverte_le"]:
                g["jour"] = x["ouverte_le"].date().isoformat()
            g["source"] = "FDJ"
            donnees["grilles"].insert(0, g)
            ajout += 1
            continue
        identiques = len(g["matchs"]) == len(x["matchs"]) and all(
            score_nom(m["dom"], nm["dom"]) >= 0.8 and score_nom(m["ext"], nm["ext"]) >= 0.8
            for m, nm in zip(g["matchs"], x["matchs"]))
        if identiques:
            for m, nm in zip(g["matchs"], x["matchs"]):
                if nm.get("repartition"):
                    m["repartition"] = nm["repartition"]
            g.pop("alerte", None)
        else:   # ordre ou équipes différents : on ne décale rien, on signale (P0-05)
            g["alerte"] = "La FDJ a modifié cette grille (ordre ou équipes) : données non transférées, à vérifier."
        if x["limite"]:
            g["limite"] = x["limite"].isoformat()
            g["jour"] = x["limite"].date().isoformat()
        maj += 1
    return {"ajout": ajout, "maj": maj, "vu": len(trouvees), "erreurs": erreurs, "heure": heure,
            "pages": len(textes), "apercu": (textes[0][:3000] if textes else "")}


PAGE_MATCHS_FDJ = "https://www.pointdevente.parionssport.fdj.fr/football"
RE_COTES_FDJ = re.compile(r"^1\s*(\d{1,3},\d{2})\s*N\s*(\d{1,3},\d{2})\s*2\s*(\d{1,3},\d{2})")
RE_DATE_HEURE = re.compile(r"(\d{1,2})/(\d{1,2})(?:/\d{2,4})?(?:\s*(?:à|-)?\s*(\d{1,2})\s*h\s*(\d{2}))?")
RE_HEURE_SEULE = re.compile(r"^(\d{1,2})\s*[h:]\s*(\d{2})$")
PAYS = {
    "France": "🇫🇷", "Angleterre": "🏴", "Espagne": "🇪🇸", "Italie": "🇮🇹", "Allemagne": "🇩🇪", "Portugal": "🇵🇹",
    "Belgique": "🇧🇪", "Pays-Bas": "🇳🇱", "Écosse": "🏴", "Ecosse": "🏴", "Turquie": "🇹🇷", "Suisse": "🇨🇭",
    "Autriche": "🇦🇹", "Grèce": "🇬🇷", "Grece": "🇬🇷", "Croatie": "🇭🇷", "Serbie": "🇷🇸", "Roumanie": "🇷🇴",
    "Bulgarie": "🇧🇬", "Chypre": "🇨🇾", "Danemark": "🇩🇰", "Suède": "🇸🇪", "Norvège": "🇳🇴", "Pologne": "🇵🇱",
    "Rép. Tchèque": "🇨🇿", "Tchéquie": "🇨🇿", "Slovaquie": "🇸🇰", "Hongrie": "🇭🇺", "Russie": "🇷🇺", "Ukraine": "🇺🇦",
    "Australie": "🇦🇺", "Japon": "🇯🇵", "Corée du Sud": "🇰🇷", "Chine": "🇨🇳", "Arabie Saoudite": "🇸🇦",
    "Qatar": "🇶🇦", "Emirats": "🇦🇪", "Israël": "🇮🇱", "Israel": "🇮🇱", "Maroc": "🇲🇦", "Algérie": "🇩🇿",
    "Tunisie": "🇹🇳", "Egypte": "🇪🇬", "Égypte": "🇪🇬", "Afrique du Sud": "🇿🇦", "Brésil": "🇧🇷",
    "Argentine": "🇦🇷", "Mexique": "🇲🇽", "Etats-Unis": "🇺🇸", "États-Unis": "🇺🇸", "USA": "🇺🇸",
    "Azerbaïdjan": "🇦🇿", "Bosnie-Herzégovine": "🇧🇦", "Pays de Galles": "🏴", "Irlande": "🇮🇪",
    "Europe": "🇪🇺", "Monde": "🌍", "Afrique": "🌍",
}
LIGUES_PAYS = {
    "premier league": "Angleterre", "championship": "Angleterre", "fa cup": "Angleterre", "league cup": "Angleterre",
    "liga": "Espagne", "copa del rey": "Espagne", "serie a": "Italie", "serie b": "Italie", "coupe d'italie": "Italie",
    "bundesliga": "Allemagne", "ligue 1": "France", "ligue 2": "France", "national": "France",
    "coupe de france": "France", "eredivisie": "Pays-Bas", "jupiler": "Belgique", "super lig": "Turquie",
    "süper lig": "Turquie", "ligue des champions": "Europe", "champions league": "Europe",
    "europa league": "Europe", "conference league": "Europe", "ligue europa": "Europe", "mls": "Etats-Unis",
    "a-league": "Australie", "can": "Afrique", "coupe d'afrique": "Afrique", "coupe du monde": "Monde",
}


def drapeau(pays: str) -> str:
    return PAYS.get(pays, "⚽")


def pays_de(comp: str) -> str:
    c = comp.strip()
    m = re.match(r"^D\d+\s+(.+)$", c)
    if m:
        return m.group(1).strip()
    for p in sorted(PAYS, key=len, reverse=True):
        if p.lower() in c.lower():
            return p
    for cle, p in LIGUES_PAYS.items():
        if cle in c.lower():
            return p
    return "Autres"


def ressemble_compet(l: str) -> bool:
    if len(l) > 45 or RE_SEP.search(l) or RE_DATE_HEURE.search(l) or not re.search(r"[A-Za-zÀ-ÿ]{2}", l):
        return False
    b = l.lower()
    return bool(re.match(r"^d\d+\s", b)) or pays_de(l) != "Autres" or any(
        k in b for k in ("coupe", "ligue", "liga", "league", "cup", "serie", "division", "championnat"))


def separer_equipes(l: str) -> tuple[str, str] | None:
    """« Istra 1961-NK Osijek » ou « Nice - Toulouse » → (dom, ext)."""
    if not l or "%" in l or "n°" in l.lower() or ":" in l or len(l) > 70:
        return None
    if RE_COTE.search(l) or RE_DATE_HEURE.search(l):
        return None
    parts = RE_SEP.split(l, maxsplit=1)
    if len(parts) == 2:
        d, e = nettoyer_equipe(parts[0]), nettoyer_equipe(parts[1])
        return (d, e) if equipe_valide(d) and equipe_valide(e) else None
    tirets = [i for i, c in enumerate(l) if c in "-–"]
    meilleurs = []
    for i in tirets:
        d, e = l[:i].strip(), l[i + 1:].strip()
        if not (equipe_valide(d) and equipe_valide(e)) or len(d) < 2 or len(e) < 2:
            continue
        connus = niveau_equipe(d)[1] + niveau_equipe(e)[1]
        meilleurs.append((connus, -abs(len(d) - len(e)), d, e))
    if not meilleurs:
        return None
    _, _, d, e = max(meilleurs)
    return d, e


def lire_matchs_fdj(texte: str, ref: dt.datetime | None = None) -> list[dict]:
    """Page football FDJ : « Equipe A-Equipe B / D1 Croatie / N°395 1/N/2 I Fin de valid. 18/12 17h55 /
    Afficher / 1 / 1,88 / N / 3,35 / 2 / 3,05 / 75% / 19% / 6% »."""
    ref = ref or maintenant()
    lignes = [re.sub(r"\s+", " ", l).strip() for l in texte.split("\n")]
    lignes = [l for l in lignes if l]
    matchs, vus = [], set()
    i = 0
    while i < len(lignes):
        fenetre = " ".join(lignes[i:i + 6])
        mc = RE_COTES_FDJ.match(fenetre)
        if not mc:
            i += 1
            continue
        cotes = [lire_nombre(x) for x in mc.groups()]
        dom = ext = comp = None
        jour_m, heure = None, None
        for j in range(i - 1, max(-1, i - 10), -1):
            l = lignes[j]
            if RE_COTES_FDJ.match(" ".join(lignes[j:j + 6])):
                break
            if dom is None:
                eq = separer_equipes(l)
                if eq:
                    dom, ext = eq
                    continue
            mdh = RE_DATE_HEURE.search(l)
            if mdh and jour_m is None and "/" in l:
                try:
                    jour_m = dt.date(ref.year, int(mdh.group(2)), int(mdh.group(1)))
                    if jour_m < ref.date() - dt.timedelta(days=180):
                        jour_m = jour_m.replace(year=ref.year + 1)
                except ValueError:
                    jour_m = None
                if mdh.group(3):
                    heure = (int(mdh.group(3)), int(mdh.group(4)))
                avant = l[:mdh.start()].strip(" -•|")
                if comp is None and avant and ressemble_compet(avant):
                    comp = avant
                continue
            if comp is None and ressemble_compet(l):
                comp = l.split("•")[0].strip()
        # long de la zone des cotes, puis répartition « 75% 19% 6% »
        long, k = 0, i
        while k < len(lignes) and long < mc.end():
            long += len(lignes[k]) + 1
            k += 1
        rep = []
        while k < len(lignes) and len(rep) < 3 and re.fullmatch(r"\d{1,3}\s*%", lignes[k]):
            rep.append(float(lignes[k].rstrip("% ")))
            k += 1
        if dom and all(c and c > 1.0 for c in cotes):
            comp = comp or "Autres compétitions"
            jour_m = jour_m or ref.date()
            cle = (norm(dom), norm(ext), jour_m.isoformat())
            if cle not in vus:
                vus.add(cle)
                matchs.append({"dom": dom, "ext": ext, "comp": comp, "pays": pays_de(comp), "cotes": cotes,
                               "repartition": rep if len(rep) == 3 and sum(rep) > 0 else None,
                               "date": jour_m.isoformat(), "source": "FDJ",
                               "heure": f"avant {heure[0]}h{heure[1]:02d}" if heure else None})
        i = max(k, i + 1)
    return matchs


# Grands championnats (calendrier public ESPN) : code ESPN → (nom affiché, pays)
GRANDS_CHAMPIONNATS = {
    "uefa.champions": ("Ligue des champions", "Europe"),
    "fra.1": ("Ligue 1", "France"),
    "esp.1": ("Liga", "Espagne"),
    "eng.1": ("Premier League", "Angleterre"),
    "ita.1": ("Serie A", "Italie"),
    "ger.1": ("Bundesliga", "Allemagne"),
    "uefa.europa": ("Europa League", "Europe"),
    "uefa.europa.conf": ("Conference League", "Europe"),
    "fra.coupe_de_france": ("Coupe de France", "France"),
    "fra.2": ("Ligue 2", "France"),
    "por.1": ("Liga Portugal", "Portugal"),
    "ned.1": ("Eredivisie", "Pays-Bas"),
    "esp.copa_del_rey": ("Copa del Rey", "Espagne"),
    "eng.fa": ("FA Cup", "Angleterre"),
    "eng.league_cup": ("Coupe de la Ligue anglaise", "Angleterre"),
    "ita.coppa_italia": ("Coupe d'Italie", "Italie"),
}
URL_CALENDRIER = "https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard?dates={debut}-{fin}"


def calendrier_espn(code: str, debut: dt.date, fin: dt.date) -> list[dict]:
    nom, pays = GRANDS_CHAMPIONNATS[code]
    try:
        r = requests.get(URL_CALENDRIER.format(code=code, debut=debut.strftime("%Y%m%d"), fin=fin.strftime("%Y%m%d")),
                         headers=ENTETES_HTTP, timeout=12)
        r.raise_for_status()
        events = r.json().get("events", [])
    except Exception:
        return []
    out = []
    for ev in events:
        try:
            comp = ev["competitions"][0]
            eq = {c["homeAway"]: c for c in comp["competitors"]}
            quand = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(TZ)
            out.append({"dom": eq["home"]["team"].get("shortDisplayName") or eq["home"]["team"]["displayName"],
                        "ext": eq["away"]["team"].get("shortDisplayName") or eq["away"]["team"]["displayName"],
                        "comp": nom, "pays": pays, "cotes": None, "repartition": None, "grand": True,
                        "date": quand.date().isoformat(), "heure": quand.strftime("%Hh%M"), "source": "ESPN"})
        except (KeyError, IndexError, ValueError, TypeError):
            continue
    return out


@st.cache_data(ttl=1800, show_spinner=False)
def recuperer_matchs_fdj() -> dict:
    heure = maintenant().strftime("%Hh%M")
    erreurs, apercu, fdj = [], "", []
    try:
        r = requests.get(PAGE_MATCHS_FDJ, headers=ENTETES_HTTP, timeout=12)
        r.raise_for_status()
        texte = page_en_texte(r.text)
        apercu = texte[:3000]
        fdj = lire_matchs_fdj(texte)
    except Exception as e:
        code = getattr(getattr(e, "response", None), "status_code", None)
        erreurs.append(f"FDJ : {code or type(e).__name__}")
    debut = maintenant().date()
    fin = debut + dt.timedelta(days=7)
    grands = []
    for code in GRANDS_CHAMPIONNATS:
        grands += calendrier_espn(code, debut, fin)
    # Les cotes FDJ viennent compléter les grands matchs quand la FDJ les propose
    restants = []
    for m in fdj:
        cible = meilleur_unique([(ressemblance(m["dom"], gm["dom"]) + ressemblance(m["ext"], gm["ext"]), gm)
                                 for gm in grands if gm["date"] == m["date"]], 1.6)
        if cible:
            cible["cotes"], cible["repartition"] = m["cotes"], m.get("repartition")
        else:
            restants.append(m)
    if not grands:
        erreurs.append("calendrier des grands championnats indisponible")
    return {"matchs": grands + restants, "erreurs": erreurs if not (grands or fdj) else [], "heure": heure,
            "apercu": apercu, "nb_fdj": len(fdj), "nb_grands": len(grands)}


def html_match(m: dict) -> str:
    x = probas_match({"dom": m["dom"], "ext": m["ext"], "cotes": cotes_valides(m.get("cotes")),
                      "repartition": m.get("repartition")}, st.session_state.poids_cotes)
    p = x["p"]
    ordre = sorted(range(3), key=lambda k: -p[k])
    top, sec = ordre[0], ordre[1]
    double = p[top] < 0.45 and p[sec] >= 0.28
    cases = []
    for k in range(3):
        cls = "bx"
        if k == top:
            cls += " nul" if k == 1 else " on"
        elif double and k == sec:
            cls += " add"
        cote = fr(m["cotes"][k], 2) if m.get("cotes") else ""
        cases.append(f'<div class="{cls} mt-bx">{ISSUES[k]} <b>{cote}</b><small>{round(p[k] * 100)}%</small></div>')
    noms = [m["dom"], "Match nul", m["ext"]]
    conseil = noms[top] if top != 1 else "Match nul"
    if double:
        paire = "".join(ISSUES[k] for k in sorted([top, sec]))
        conseil = f"Double chance {paire}"
    return (f'<div class="mt"><div class="mt-h"><span>{esc(m["comp"])}</span><span>⏰ {esc(m.get("heure") or "—")}</span></div>'
            f'<div class="mt-eq"><span>{esc(m["dom"])}</span><i>vs</i><span>{esc(m["ext"])}</span></div>'
            f'<div class="mt-c">{"".join(cases)}</div>'
            f'<div class="mt-ia">🤖 Kamusona : <b>{esc(conseil)}</b> ({round(p[top] * 100)} %) '
            f'<span style="opacity:.7">• fiabilité {x["fiab"]}/100</span></div></div>')


# --------------------------------------------------------------------------- #
#  Résultats automatiques : scores (tableau public ESPN) + rapports Loto Foot (FDJ)
# --------------------------------------------------------------------------- #
URL_SCORES = "https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={jour}"
PAGE_RAPPORTS_FDJ = "https://www.pointdevente.parionssport.fdj.fr/grilles/resultats/loto-foot"
ALIAS_EQUIPES = {
    "paris sg": "paris saint germain", "psg": "paris saint germain", "naples": "napoli", "valence": "valencia",
    "cf valence": "valencia", "gerone": "girona", "la corogne": "deportivo la coruna", "seville": "sevilla",
    "bologne": "bologna", "as rome": "roma", "rome": "roma", "juventus turin": "juventus",
    "man united": "manchester united", "man city": "manchester city", "atl madrid": "atletico madrid",
    "nottingham f": "nottingham forest", "etoile rouge": "red star belgrade", "mayence": "mainz",
    "fribourg": "freiburg", "cologne": "koln", "francfort": "frankfurt", "inter": "internazionale",
    "inter milan": "internazionale", "lazio rome": "lazio", "milan ac": "ac milan", "brighton hove": "brighton",
    "bayern munich": "bayern munich", "majorque": "mallorca", "verone": "verona", "parme": "parma",
    "pise": "pisa", "barcelone": "barcelona", "fc barcelone": "barcelona", "st etienne": "saint etienne",
    "copenhague": "copenhagen", "la gantoise": "gent", "lisbonne": "lisbon", "glasgow rangers": "rangers",
    "augsbourg": "augsburg", "hambourg": "hamburg", "werder breme": "werder bremen", "sporting": "sporting cp",
}


def cle_equipe(nom: str) -> str:
    n = norm(nom)
    return ALIAS_EQUIPES.get(n, n)


def ressemblance(a: str, b: str) -> float:
    return score_nom(cle_equipe(a), cle_equipe(b))


@st.cache_data(ttl=600, show_spinner=False)
def scores_du_jour(jour_iso: str) -> list[dict]:
    """Tous les matchs de foot d'une date (score, état) depuis le tableau public ESPN."""
    try:
        r = requests.get(URL_SCORES.format(jour=jour_iso.replace("-", "")), headers=ENTETES_HTTP, timeout=15)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return []
    res = []
    for ev in data.get("events", []):
        try:
            comp = ev["competitions"][0]
            eq = {c["homeAway"]: c for c in comp["competitors"]}
            statut = ev.get("status", {}).get("type", {})
            res.append({
                "dom": [eq["home"]["team"].get("displayName", ""), eq["home"]["team"].get("shortDisplayName", "")],
                "ext": [eq["away"]["team"].get("displayName", ""), eq["away"]["team"].get("shortDisplayName", "")],
                "bd": int(eq["home"].get("score") or 0), "be": int(eq["away"].get("score") or 0),
                "fini": bool(statut.get("completed")), "etat": statut.get("state", ""),
                "detail": statut.get("shortDetail") or statut.get("detail") or "",
                "description": statut.get("description", ""),
                "date": ev.get("date", ""),
            })
        except (KeyError, IndexError, ValueError, TypeError):
            continue
    return res


def trouver_score(dom: str, ext: str, jours: list[str]) -> dict | None:
    cands = []
    for j in jours:
        for ev in scores_du_jour(j):
            sd = max(ressemblance(dom, x) for x in ev["dom"] if x)
            se = max(ressemblance(ext, x) for x in ev["ext"] if x)
            if min(sd, se) >= 0.6:
                cands.append((sd + se, ev))
    # le même match peut apparaître sur deux jours (fuseaux) : dédoublonner par équipes
    vus, uniques = set(), []
    for sc, ev in sorted(cands, key=lambda x: -x[0]):
        cle = (ev["dom"][0], ev["ext"][0])
        if cle not in vus:
            vus.add(cle)
            uniques.append((sc, ev))
    return meilleur_unique(uniques, 1.45)


def lire_score(ev: dict | None) -> dict:
    """Score + résultat Loto Foot (temps réglementaire : prolongation ou tirs au but = N)."""
    if not ev:
        return {"etat": "inconnu", "score": None, "res": None, "txt": "Score introuvable"}
    det = (ev["detail"] + " " + ev["description"]).lower()
    if "postpon" in det or "cancel" in det or "report" in det:
        return {"etat": "reporte", "score": None, "res": None,
                "txt": "Match reporté ou annulé : règlement officiel FDJ à vérifier"}
    score = f'{ev["bd"]}-{ev["be"]}'
    if ev["fini"]:
        if any(k in det for k in ("aet", "pen", "extra")):
            return {"etat": "fini", "score": score, "res": "N", "txt": f"Terminé après prolongation ({score}) : N à 90 min"}
        res = "1" if ev["bd"] > ev["be"] else ("N" if ev["bd"] == ev["be"] else "2")
        return {"etat": "fini", "score": score, "res": res, "txt": "Terminé"}
    if ev["etat"] == "in":
        return {"etat": "en_cours", "score": score, "res": None, "txt": f"En cours ({ev['detail']})"}
    return {"etat": "a_venir", "score": None, "res": None, "txt": "Pas encore joué"}


def jours_grille(g: dict) -> list[str]:
    base = dt.date.fromisoformat(g["jour"])
    return [(base + dt.timedelta(days=k)).isoformat() for k in range(-1, 5)
            if base + dt.timedelta(days=k) <= maintenant().date()]


def maj_resultats_auto(g: dict) -> int:
    """Remplit les résultats manquants d'une grille. Renvoie le nombre de matchs terminés."""
    n = len(g["matchs"])
    res = list(g.get("resultats") or [None] * n)
    scores = list(g.get("scores") or [None] * n)
    jours = jours_grille(g)
    if not jours:
        return sum(1 for x in res if x)
    for i, m in enumerate(g["matchs"]):
        if res[i]:
            continue
        info = lire_score(trouver_score(m["dom"], m["ext"], jours))
        if info["res"]:
            res[i], scores[i] = info["res"], info["score"]
    if res != (g.get("resultats") or [None] * n):
        g["resultats"], g["scores"] = res, scores
        sauver_donnees()
    return sum(1 for x in res if x)


@st.cache_data(ttl=1800, show_spinner=False)
def rapports_fdj() -> dict:
    """{'Loto Foot 8 n°175': {'montant_c': 6100, 'gagnants': 1110, 'texte': '8/8 : 61,00 € (1110 gagnants)'}}."""
    try:
        r = requests.get(PAGE_RAPPORTS_FDJ, headers=ENTETES_HTTP, timeout=12)
        r.raise_for_status()
        plat = re.sub(r"\s+", " ", page_en_texte(r.text))
    except Exception:
        return {}
    out = {}
    for m in re.finditer(r"LF\s*(7|8|12|15)\s*N\s*°\s*(\d+).{0,80}?Rang 1\s*\(\s*([\d\s]+?)\s*gagnants?"
                         r"\s*:?\s*([\d\s]+,\d{2})?\s*€?", plat):
        n, num, nb, montant = m.groups()
        nb = int(nb.replace(" ", ""))
        montant_c = int(montant.replace(" ", "").replace(",", "")) if montant else (0 if nb == 0 else None)
        texte = (f"{n}/{n} : {fr(montant_c / 100, 2)} € ({nb} gagnant{'s' if nb > 1 else ''})" if montant_c
                 else f"{n}/{n} : aucun gagnant")
        out[f"Loto Foot {n} n°{num}"] = {"montant_c": montant_c, "gagnants": nb, "texte": texte, "rang": 1,
                                         "lu_le": maintenant().isoformat()}
    return out


def enrichir_grilles(grilles: list[dict], matchs: list[dict]) -> int:
    """Copie les cotes FDJ des matchs du jour vers les grilles ouvertes, seulement si l'association est sûre."""
    avec_cotes = [x for x in matchs if cotes_valides(x.get("cotes"))]
    n = 0
    for g in grilles:
        if grille_fermee(g):
            continue
        base = dt.date.fromisoformat(g["jour"])
        for m in g["matchs"]:
            cands = []
            for x in avec_cotes:
                d = dt.date.fromisoformat(x["date"])
                if -1 <= (d - base).days <= 4:
                    cands.append((ressemblance(m["dom"], x["dom"]) + ressemblance(m["ext"], x["ext"]), x))
            x = meilleur_unique(cands, 1.6)
            if x and m.get("cotes_fdj") != x["cotes"]:
                m["cotes_fdj"], m["cotes_lu_le"] = x["cotes"], maintenant().isoformat()
                n += 1
    return n


def choix_robot(m: dict) -> str:
    """Choix « Logique » du robot pour un match seul (avec double si serré)."""
    p = probas_match(m, st.session_state.poids_cotes)["p"]
    ordre = sorted(range(3), key=lambda k: -p[k])
    if p[ordre[0]] < 0.45 and p[ordre[1]] >= 0.28:
        return "".join(ISSUES[k] for k in sorted(ordre[:2]))
    return ISSUES[ordre[0]]


def html_resultat_match(m: dict, info: dict, choix: str) -> str:
    coul_res = {"1": BLEU, "N": ORANGE, "2": VIOLET}
    if info["res"]:
        gagne = info["res"] in choix
        verdict_txt = "✅ Gagné" if gagne else "❌ Perdu"
        coul_v = VERT if gagne else ROUGE
        badge = f'<span class="rm-res" style="background:{coul_res[info["res"]]}">{info["res"]}</span>'
    else:
        verdict_txt, coul_v, badge = "⏳ En attente", "#607080", '<span class="rm-res" style="background:#607080">?</span>'
    score = info["score"] or "– –"
    return (f'<div class="rm"><div class="rm-h">{esc(m.get("comp") or "")}</div>'
            f'<div class="rm-eq"><span>{esc(m["dom"])}</span><b>{esc(score)}</b><span>{esc(m["ext"])}</span></div>'
            f'<div class="rm-st">{esc(info["txt"])}</div>'
            f'<div class="rm-bas"><span>Résultat {badge}</span><span>🤖 Kamusona : <b>{esc(choix)}</b></span>'
            f'<span class="rm-v" style="background:{coul_v}">{verdict_txt}</span></div></div>')


# --------------------------------------------------------------------------- #
#  Données (grilles, consensus) — fichier JSON à côté de l'appli
# --------------------------------------------------------------------------- #
def grille_depart() -> dict:
    """Grille du vendredi 18 décembre, pour que l'appli ne s'ouvre pas vide."""
    noms = [("Nice", "Toulouse"), ("Versailles 78", "Nantes"), ("Clermont", "Red Star"), ("Bayonne", "Angers"),
            ("CA Pontarlier", "St Etienne"), ("Reims", "Rouen"), ("Nîmes", "Cannes"), ("Frosinone", "Lazio Rome")]
    return nouvelle_grille("Loto Foot 8 n°176", "8", [{"dom": d, "ext": e} for d, e in noms],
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
                d.setdefault("reglages", {})
                return d
        except (OSError, json.JSONDecodeError):
            # P0-14 : fichier abîmé → copie de secours, jamais d'effacement silencieux
            try:
                FICHIER_DONNEES.replace(FICHIER_DONNEES.with_suffix(f".abime-{maintenant():%Y%m%d%H%M%S}.json"))
            except OSError:
                pass
            st.session_state["erreur_stockage"] = "Le fichier de données était abîmé : une copie a été mise de côté."
    return {"grilles": [], "reglages": {}}


def ecrire_atomique(chemin: Path, contenu: str, enc: str = "utf-8") -> bool:
    """Écriture sûre (fichier temporaire puis remplacement). En cas d'échec : message visible (P0-14)."""
    try:
        tmp = chemin.with_suffix(chemin.suffix + ".tmp")
        tmp.write_text(contenu, encoding=enc)
        tmp.replace(chemin)
        return True
    except OSError as e:
        st.session_state["erreur_stockage"] = f"Impossible d'enregistrer {chemin.name} ({e}). Télécharge ton historique."
        return False


def sauver_donnees() -> bool:
    return ecrire_atomique(FICHIER_DONNEES, json.dumps(st.session_state.donnees, ensure_ascii=False, indent=1))


def charger_historique() -> pd.DataFrame:
    """Ancien historique V1 : conservé en lecture seule, marqué « non vérifiable » (MIG-02)."""
    if FICHIER_HISTO.exists():
        try:
            return pd.read_csv(FICHIER_HISTO, sep=";", dtype=str)
        except Exception:
            pass
    return pd.DataFrame()


# ----------------------------- Tickets réellement joués ----------------------------- #
COLONNES_TICKETS = ["ticket_id", "cree", "grille_id", "grille_officielle", "grille", "type", "strategie",
                    "selections", "nb_comb", "prix_c", "mise_c", "snapshot_version", "gain_c", "gain_source"]
COLONNES_ENTIERES = ["nb_comb", "prix_c", "mise_c"]


def neutraliser_csv(v) -> str:
    """Empêche l'injection de formules dans Excel (P0-15)."""
    v = "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def charger_tickets() -> pd.DataFrame:
    if FICHIER_TICKETS.exists():
        try:
            df = pd.read_csv(FICHIER_TICKETS, sep=";", dtype=str, keep_default_na=False)
            if set(COLONNES_TICKETS) <= set(df.columns):
                return df[COLONNES_TICKETS]
        except Exception:
            st.session_state["erreur_stockage"] = "Fichier des tickets illisible : recharge ta sauvegarde .csv."
    return pd.DataFrame(columns=COLONNES_TICKETS)


def tickets_csv(df: pd.DataFrame) -> str:
    propre = df[COLONNES_TICKETS].copy()
    for c in propre.columns:
        propre[c] = propre[c].map(neutraliser_csv)
    return propre.to_csv(sep=";", index=False)


def sauver_tickets() -> bool:
    return ecrire_atomique(FICHIER_TICKETS, tickets_csv(st.session_state.tickets))


def importer_tickets(brut: str) -> dict:
    """Import contrôlé et idempotent : un ticket déjà présent (même ID) n'est jamais dupliqué (P0-15, T15)."""
    try:
        df = pd.read_csv(io.StringIO(brut), sep=";", dtype=str, keep_default_na=False)
    except Exception:
        return {"ok": 0, "rejet": 0, "doublon": 0, "erreur": "fichier illisible"}
    if not set(COLONNES_TICKETS) <= set(df.columns):
        return {"ok": 0, "rejet": 0, "doublon": 0, "erreur": "colonnes manquantes (ce n'est pas un export tickets V2)"}
    existants = set(st.session_state.tickets["ticket_id"])
    bons, rejet, doublon = [], 0, 0
    for _, r in df[COLONNES_TICKETS].iterrows():
        r = {k: str(v).lstrip("'") for k, v in r.items()}
        try:
            assert re.fullmatch(r"[0-9a-f]{6,32}", r["ticket_id"])
            for c in COLONNES_ENTIERES:
                assert int(r[c]) >= 0
            sels = r["selections"].split("|")
            assert sels and all(re.fullmatch(r"(1?N?2?)", x) and x for x in sels)
            assert int(r["nb_comb"]) == math.prod(len(x) for x in sels)
            dt.datetime.fromisoformat(r["cree"])
            if r["gain_c"]:
                assert int(r["gain_c"]) >= 0
        except (AssertionError, ValueError, KeyError):
            rejet += 1
            continue
        if r["ticket_id"] in existants:
            doublon += 1
            continue
        existants.add(r["ticket_id"])
        bons.append(r)
    if bons:
        st.session_state.tickets = pd.concat([st.session_state.tickets, pd.DataFrame(bons, dtype=str)],
                                             ignore_index=True)
        sauver_tickets()
    return {"ok": len(bons), "rejet": rejet, "doublon": doublon, "erreur": ""}


# ----------------------------- Plafonds de dépenses (P0) ----------------------------- #
def reglages() -> dict:
    r = st.session_state.donnees.setdefault("reglages", {})
    for cle in ("plafond_jour_c", "plafond_semaine_c", "plafond_mois_c"):
        r.setdefault(cle, 0)
    r.setdefault("pause", False)
    r.setdefault("en_attente", {})
    # hausse demandée il y a plus de 24 h → appliquée
    for cle, (val, effet) in list(r["en_attente"].items()):
        if maintenant() >= dt.datetime.fromisoformat(effet):
            r[cle] = val
            del r["en_attente"][cle]
    return r


def modifier_plafond(cle: str, nouveau_c: int) -> str:
    r = reglages()
    if nouveau_c <= r[cle]:
        r[cle] = nouveau_c
        r["en_attente"].pop(cle, None)
        return "appliqué tout de suite"
    effet = maintenant() + dt.timedelta(hours=24)
    r["en_attente"][cle] = (nouveau_c, effet.isoformat())
    return f"hausse appliquée dans 24 h (le {effet:%d/%m à %Hh%M}) — temps de réflexion"


def depenses_c() -> dict:
    t = st.session_state.tickets
    if not len(t):
        return {"jour": 0, "semaine": 0, "mois": 0}
    auj = maintenant()
    out = {"jour": 0, "semaine": 0, "mois": 0}
    for _, r in t.iterrows():
        d = dt.datetime.fromisoformat(r["cree"])
        m = int(r["mise_c"])
        if d.date() == auj.date():
            out["jour"] += m
        if d.isocalendar()[:2] == auj.isocalendar()[:2]:
            out["semaine"] += m
        if (d.year, d.month) == (auj.year, auj.month):
            out["mois"] += m
    return out


def controle_ticket(mise_c: int) -> str | None:
    """Renvoie la raison du refus, ou None si le ticket réel peut être confirmé."""
    r = reglages()
    if r["pause"]:
        return "Mode pause activé (⚙️ Réglages)."
    if not (r["plafond_jour_c"] and r["plafond_semaine_c"] and r["plafond_mois_c"]):
        return "Pour suivre tes vrais tickets, règle d'abord tes plafonds jour / semaine / mois dans ⚙️ Réglages."
    if mise_c <= 0:
        return "Budget inférieur au prix d'une combinaison."
    dep = depenses_c()
    for per, cle in (("jour", "plafond_jour_c"), ("semaine", "plafond_semaine_c"), ("mois", "plafond_mois_c")):
        if dep[per] + mise_c > r[cle]:
            return f"Plafond du {per} atteint ({fr(dep[per] / 100, 2)} € déjà joués sur {fr(r[cle] / 100, 2)} €)."
    return None


# ----------------------------- Snapshots des pronostics (P0-01) ----------------------------- #
def figer_pronostics(g: dict, budget: float, prix: float, poids_cotes: float) -> bool:
    """Avant la clôture, enregistre les probabilités et les choix de chaque stratégie.
    Après la clôture, plus rien ne bouge : Résultats et Bilan lisent ce snapshot."""
    if not g.get("limite") or maintenant() >= dt.datetime.fromisoformat(g["limite"]):
        return False
    strat, P = {}, None
    for k in STRATEGIES:
        r = construire(g, k, budget, prix, poids_cotes)
        P = r["P"]
        strat[k] = {"textes": r["textes"], "nb": r["nb"], "cout_c": r["cout_c"], "impossible": r["impossible"],
                    "base": r["base"], "surprise": r["surprise"], "chance": round(r["chance"], 8)}
    contenu = {"strategies": strat, "p": [[round(x, 4) for x in X["p"]] for X in P],
               "fiab": [X["fiab"] for X in P], "budget": budget, "prix": prix}
    h = hashlib.sha1(json.dumps(contenu, sort_keys=True).encode()).hexdigest()[:12]
    ancien = g.get("snapshot") or {}
    if ancien.get("hash") == h:
        return False
    g["snapshot"] = {**contenu, "hash": h, "cree": maintenant().isoformat(),
                     "version": int(ancien.get("version", 0)) + 1, "moteur": VERSION_MOTEUR}
    return True


def res_depuis_snapshot(g: dict, k: str) -> dict | None:
    """Reconstruit l'affichage d'une stratégie à partir du snapshot figé (aucun recalcul du moteur)."""
    snap = g.get("snapshot")
    if not snap or k not in snap.get("strategies", {}) or len(snap.get("p", [])) != len(g["matchs"]):
        return None
    st_ = snap["strategies"][k]
    choix = [[ISSUES.index(c) for c in t] for t in st_["textes"]]
    tailles = [len(c) for c in choix]
    return {"P": [{"p": p} for p in snap["p"]], "choix": choix, "textes": st_["textes"],
            "base": st_.get("base") or [c[0] for c in choix],
            "surprise": st_.get("surprise") or [False] * len(choix), "nb": st_["nb"],
            "cout": st_["cout_c"] / 100, "cout_c": st_["cout_c"], "chance": st_.get("chance", 0.0),
            "simples": tailles.count(1), "doubles": tailles.count(2), "triples": tailles.count(3),
            "impossible": st_.get("impossible", False)}


def grille_fermee(g: dict) -> bool:
    return bool(g.get("limite")) and maintenant() >= dt.datetime.fromisoformat(g["limite"])


# ----------------------------- Règlement d'un ticket ----------------------------- #
def regler_ticket(t: dict, g: dict | None, rapports: dict) -> dict:
    sels = t["selections"].split("|")
    n = len(sels)
    res = (g or {}).get("resultats") or [None] * n
    if len(res) != n:
        res = [None] * n
    regles = sum(1 for x in res if x)
    justes = sum(1 for i, x in enumerate(res) if x and x in sels[i])
    complet = regles == n
    parfait = complet and justes == n   # P0-02 : parfaite seulement si TOUT est réglé et juste
    gain_c = int(t["gain_c"]) if str(t.get("gain_c", "")).strip() else None
    source = t.get("gain_source", "")
    if gain_c is None and parfait:
        rap = rapports.get(t.get("grille_officielle", ""))
        if rap and rap.get("montant_c") is not None:
            gain_c = rap["montant_c"] * int(t["prix_c"]) // 100   # 1 combinaison gagnante au rang 1
            source = "Rapport FDJ rang 1"
    if not complet:
        statut = "en cours"
    elif gain_c is not None:
        statut = "gagné" if gain_c > 0 else "perdu"
    elif parfait:
        statut = "parfait — gain à confirmer"
    else:
        statut = "à régler"
    return {"regles": regles, "justes": justes, "n": n, "complet": complet, "parfait": parfait,
            "gain_c": gain_c, "source": source, "statut": statut}


def titre_grille(g: dict) -> str:
    """Nom affiché : ton nom perso s'il existe, sinon la date de la grille."""
    if g.get("nom_perso"):
        return g["nom_perso"]
    d = dt.date.fromisoformat(g["jour"])
    if not g.get("limite") and g.get("source") == "FDJ":
        return f"🔜 Grille à venir — ouverte {JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]}"
    return f"Grille du {JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]}"


def nb_matchs_txt(g: dict) -> str:
    return f"{len(g['matchs'])} matchs"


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


def cotes_valides(c) -> list[float] | None:
    """3 cotes décimales finies et strictement supérieures à 1, sinon None (P0-04)."""
    if not isinstance(c, (list, tuple)) or len(c) != 3:
        return None
    try:
        v = [float(x) for x in c]
    except (TypeError, ValueError):
        return None
    return v if all(math.isfinite(x) and x > 1.0 for x in v) else None


def proportions_valides(r) -> list[float] | None:
    if not isinstance(r, (list, tuple)) or len(r) != 3:
        return None
    try:
        v = [float(x) for x in r]
    except (TypeError, ValueError):
        return None
    return normaliser(v) if all(math.isfinite(x) and x >= 0 for x in v) and sum(v) > 0 else None


def proba_marche(c: list[float]) -> list[float]:
    """q = 1/c ; p = q / somme(q) : retire la marge proportionnellement (≠ probabilité vraie)."""
    q = [1 / x for x in c]
    return [x / sum(q) for x in q]


PRIOR_LIGUE = [0.45, 0.27, 0.28]   # repère moyen 1/N/2 quand aucune donnée : affiché comme « prior »


def probas_match(m: dict, poids_cotes: float) -> dict:
    """Probabilités sportives 1/N/2. La répartition des joueurs n'entre PAS dans le calcul (P0-08) :
    elle sert seulement à mesurer la popularité (stratégie Surprises)."""
    vecteurs: dict[str, list[float]] = {}
    poids: dict[str, float] = {}
    c = cotes_valides(m.get("cotes_fdj")) or cotes_valides(m.get("cotes"))
    p_marche = proba_marche(c) if c else None
    if p_marche:
        vecteurs["Marché (cotes)"], poids["Marché (cotes)"] = p_marche, poids_cotes
    _, ok_d = niveau_equipe(m["dom"])
    _, ok_e = niveau_equipe(m["ext"])
    p_niv, _ = proba_niveau(m)
    nb_connus = int(ok_d) + int(ok_e)
    if nb_connus:
        cle = "Niveau + forme" if (m.get("forme_dom") or m.get("forme_ext")) else "Niveau des équipes"
        vecteurs[cle] = p_niv
        poids[cle] = (0.25 if nb_connus == 2 else 0.10) if p_marche else (1.0 if nb_connus == 2 else 0.6)
    votes = m.get("votes") or [0, 0, 0]
    nb_avis = int(m.get("sources", 0) or 0)
    if sum(votes) > 0 and nb_avis:
        vecteurs["Consensus"] = normaliser([v + 0.4 for v in votes])
        poids["Consensus"] = min(0.15, 0.05 * nb_avis)
    prior = not vecteurs
    if prior:
        vecteurs["Prior moyen (aucune donnée)"], poids["Prior moyen (aucune donnée)"] = PRIOR_LIGUE, 1.0
    total = sum(poids.values())
    poids_eff = {k: w / total for k, w in poids.items()}
    p = normaliser([sum(poids_eff[k] * vecteurs[k][i] for k in vecteurs) for i in range(3)])
    # popularité (joueurs FDJ, sinon marché, sinon le robot lui-même)
    pop = proportions_valides(m.get("repartition")) or proportions_valides(m.get("repartition_cons")) \
        or p_marche or p
    # Fiabilité (≠ chance) : couverture, fraîcheur, concordance, identification
    couverture = (0.6 if p_marche else 0) + (0.25 if nb_connus == 2 else 0.1 * nb_connus) + (0.15 if "Consensus" in poids else 0)
    fraicheur = 1.0 if p_marche else 0.5
    if p_marche and nb_connus:
        concordance = max(0.0, 1 - 2 * max(abs(a - b) for a, b in zip(p_marche, p_niv)))
    else:
        concordance = 0.5
    identification = nb_connus / 2
    fiab = round(100 * (0.40 * min(1, couverture) + 0.25 * fraicheur + 0.20 * concordance + 0.15 * identification))
    if prior:
        fiab = min(fiab, 20)
    return {"p": p, "pop": pop, "sources": list(poids_eff), "poids": poids_eff, "connu": not prior,
            "fiab": fiab, "prior": prior}


def fiab_txt(f: int) -> str:
    return "bonne" if f >= 80 else ("limitée" if f >= 50 else "insuffisante")


# --------------------------------------------------------------------------- #
#  Construction des grilles (stratégies + budget)
# --------------------------------------------------------------------------- #
def centimes(x: float) -> int:
    return int(round(float(x) * 100))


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
    prix_c, budget_c = centimes(prix), centimes(budget)
    max_comb = budget_c // prix_c if prix_c > 0 else 0
    if max_comb < 1:   # P0-03 : budget inférieur au prix d'une combinaison → aucune grille possible
        return {"P": P, "base": base, "surprise": surprise, "choix": choix,
                "textes": ["".join(ISSUES[k] for k in c) for c in choix], "nb": 0, "cout": 0.0, "cout_c": 0,
                "chance": 0.0, "simples": 0, "doubles": 0, "triples": 0, "impossible": True}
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
            "nb": nbc, "cout": nbc * prix_c / 100, "cout_c": nbc * prix_c, "chance": chance,
            "simples": tailles.count(1), "doubles": tailles.count(2), "triples": tailles.count(3), "impossible": False}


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
.lf-mur {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 10px; margin: 4px 0 8px; align-items: start; }}
.lf {{ background: #fff; border-radius: 10px; overflow: hidden; border: 1px solid #d5dbe3; margin: 2px 0 4px;
  box-shadow: 0 1px 5px rgba(0,0,0,.08); }}
.lf.lf-sel {{ border: 2px solid {ROUGE}; }}
.lf-head {{ background: #1b2430; color: #fff; text-align: center; font-weight: 800; font-size: .95rem; padding: 6px; }}
.lf-sub {{ text-align: center; color: #333; padding: 3px 6px; font-size: .74rem; display: flex;
  justify-content: center; align-items: center; gap: 4px 10px; flex-wrap: wrap; }}
.lf-row {{ display: grid; grid-template-columns: 20px minmax(0,1fr) 32px 32px 32px minmax(0,1fr); gap: 3px;
  align-items: center; padding: 2px 6px; }}
.lf-num {{ background: #e3e6ea; color: #333; text-align: center; border-radius: 3px; padding: 4px 0; font-weight: 600;
  font-size: .72rem; }}
.lf-team {{ background: #eceef1; padding: 5px 5px; font-weight: 700; color: #111; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; font-size: .8rem; }}
.lf-team.d {{ text-align: right; }}
.lf-team.gagne {{ background: {VERT}; color: #fff; }}
.lf-team.perd {{ background: {ROUGE}; color: #fff; }}
.lf-team.egal {{ background: {ORANGE}; color: #fff; }}
.lf-team.attente {{ background: #eceef1; color: #777; }}
.lf-team .sc {{ background: rgba(0,0,0,.25); border-radius: 4px; padding: 0 5px; margin: 0 2px; }}
.bx {{ border: 1.5px solid #2f6a8f; border-radius: 5px; height: 30px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; color: #2f6a8f; font-weight: 800; font-size: .85rem; line-height: 1;
  background: #fff; }}
.bx small {{ font-size: .5rem; font-weight: 600; margin-top: 1px; opacity: .8; }}
.bx.on {{ background: {BLEU}; border-color: {BLEU}; color: #fff; }}
.bx.surp {{ background: {ROUGE}; border-color: {ROUGE}; color: #fff; }}
.bx.add {{ background: {VERT}; border-color: {VERT}; color: #fff; }}
.bx.ok {{ outline: 3px solid #FFC107; outline-offset: 1px; box-shadow: 0 0 6px #FFC107; }}
.lf-alerte {{ background: #FFF3CD; color: #7a5200; font-size: .72rem; padding: 4px 8px; text-align: center; }}
.lf-cost {{ background: #263a4d; color: #fff; padding: 5px 10px; display: flex; justify-content: space-between;
  font-weight: 700; flex-wrap: wrap; gap: 2px 8px; font-size: .74rem; margin-top: 3px; }}
.lf-leg {{ display: flex; gap: 10px; flex-wrap: wrap; font-size: .72rem; color: #555; margin: 0 0 4px; }}
.lf-leg span::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 3px;
  margin-right: 4px; vertical-align: -1px; background: var(--c); }}
.bx.nul {{ background: {ORANGE}; border-color: {ORANGE}; color: #fff; }}
.mt-jour {{ font-weight: 800; font-size: .9rem; margin: 10px 0 4px; color: #2E3A4B; }}
.mt-mur {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 8px; align-items: start; }}
.mt {{ background: #1b2430; border-radius: 12px; padding: 8px 10px; color: #fff; }}
.mt-h {{ display: flex; justify-content: space-between; font-size: .7rem; color: #9fb0c4; margin-bottom: 4px; gap: 6px; }}
.mt-h span:first-child {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.mt-eq {{ display: grid; grid-template-columns: minmax(0,1fr) auto minmax(0,1fr); gap: 6px; align-items: center;
  font-weight: 800; font-size: .88rem; margin-bottom: 6px; }}
.mt-eq span {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.mt-eq span:last-child {{ text-align: right; }}
.mt-eq i {{ font-size: .65rem; color: #9fb0c4; font-style: normal; }}
.mt-c {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px; }}
.mt-bx {{ height: 38px; flex-direction: row; gap: 4px; flex-wrap: wrap; align-content: center; font-size: .78rem; }}
.mt-bx b {{ font-size: .85rem; }}
.mt-bx small {{ width: 100%; text-align: center; margin-top: 0; }}
.mt-ia {{ font-size: .74rem; margin-top: 6px; color: #dfe8f3; }}
.mt-ia b {{ color: #FFD54F; }}
.rm {{ background: #1b2430; border-radius: 14px; padding: 12px; color: #fff; max-width: 520px; }}
.rm-h {{ font-size: .72rem; color: #9fb0c4; margin-bottom: 4px; }}
.rm-eq {{ display: grid; grid-template-columns: minmax(0,1fr) auto minmax(0,1fr); gap: 10px; align-items: center;
  font-weight: 800; font-size: 1rem; }}
.rm-eq span {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.rm-eq span:last-child {{ text-align: right; }}
.rm-eq b {{ font-size: 1.7rem; background: #0d141c; border-radius: 10px; padding: 2px 12px; color: #FFD54F; }}
.rm-st {{ text-align: center; font-size: .75rem; color: #9fb0c4; margin: 4px 0 8px; }}
.rm-bas {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; font-size: .82rem; }}
.rm-res {{ display: inline-block; border-radius: 6px; padding: 1px 9px; font-weight: 800; margin-left: 4px; }}
.rm-v {{ border-radius: 999px; padding: 3px 12px; font-weight: 800; }}
.sg-pt {{ border-left: 4px solid #dfe5ee; padding: 6px 10px; margin: 6px 0; background: #f7f9fc; border-radius: 6px; }}
.sg-h {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; color: #111; }}
.sg-badge {{ color: #fff; border-radius: 999px; padding: 1px 9px; font-size: .7rem; font-weight: 700; white-space: nowrap; }}
.sg-x {{ font-size: .82rem; color: #444; margin-top: 3px; }}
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
.kpi-wrap {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 4px 0 8px; align-items: start; }}
.kpi {{ flex: 1 1 150px; border-radius: 14px; padding: 12px; color: #fff; text-align: center; }}
.kpi .v {{ font-size: 1.6rem; font-weight: 800; line-height: 1.1; }}
.kpi .l {{ font-size: .78rem; opacity: .92; }}
.cd {{ display: inline-block; background: {ROUGE}; color: #fff; border-radius: 999px; padding: 1px 8px; font-weight: 700;
  font-size: .72rem; }}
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
  .hero {{ padding: 10px 14px; border-radius: 12px; border-bottom-width: 4px; }}
  .hero h1 {{ font-size: 1.15rem; }}
  .hero p {{ font-size: .74rem; }}
  .ia-pill {{ padding: 3px 10px; font-size: .72rem; }}
  .date-band {{ font-size: .78rem; padding: 6px; }}
  .lf-mur {{ grid-template-columns: 1fr; }}
  .lf-team {{ font-size: .76rem; padding: 5px 3px; }}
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


def html_grille(g: dict, res: dict, resultats: list | None = None, choisie: bool = False) -> str:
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
            cases.append(f'<div class="{cls}">{ISSUES[k]}<small>{round(p[k] * 100)}</small></div>')
        cd = ce = ""
        bd = be = ""
        if resultats is not None:
            r_i = resultats[i]
            sc = (g.get("scores") or [None] * len(g["matchs"]))[i]
            if sc and "-" in sc:
                a, b = sc.split("-", 1)
                bd, be = f' <b class="sc">{esc(a)}</b>', f'<b class="sc">{esc(b)}</b> '
            if r_i == "1":
                cd, ce = " gagne", " perd"
            elif r_i == "2":
                cd, ce = " perd", " gagne"
            elif r_i == "N":
                cd = ce = " egal"
            else:
                cd = ce = " attente"
        lignes.append(f'<div class="lf-row"><div class="lf-num">{i + 1}</div>'
                      f'<div class="lf-team d{cd}" title="{esc(m["dom"])}">{esc(m["dom"])}{bd}</div>{"".join(cases)}'
                      f'<div class="lf-team{ce}" title="{esc(m["ext"])}">{be}{esc(m["ext"])}</div></div>')
    heure = ""
    if g.get("limite"):
        d = dt.datetime.fromisoformat(g["limite"])
        heure = f"⏰ avant {d.hour}h{d.minute:02d}"
    cout = fr(res["cout"], 2).replace(",00", "")
    return (f'<div class="lf{" lf-sel" if choisie else ""}"><div class="lf-head">'
            f'{"🎯 " if choisie else ""}{esc(titre_grille(g))}</div>'
            f'<div class="lf-sub"><span>{esc(nb_matchs_txt(g))}</span><span>{heure}</span>'
            f'{compte_a_rebours(g.get("limite"))}</div>'
            + (f'<div class="lf-alerte">⚠️ {esc(g["alerte"])}</div>' if g.get("alerte") else "")
            + f'{"".join(lignes)}'
            f'<div class="lf-cost"><span>{res["simples"]} S • {res["doubles"]} D • {res["triples"]} T</span>'
            + (f'<span>⛔ Budget inférieur au prix d\'une combinaison</span>' if res.get("impossible") else
               f'<span title="Estimation en supposant les matchs indépendants">💶 {cout} € • ≈ {chance_txt(res["chance"])}</span>')
            + '</div></div>')


def html_ticket(cle: str, g: dict, res: dict) -> str:
    s = STRATEGIES[cle]
    pills = "".join(
        f'<span class="pl{" s" if res["surprise"][i] else ""}"><small>{i + 1}</small>{t}</span>'
        for i, t in enumerate(res["textes"]))
    return (f'<div class="tk" style="background:{s["couleur"]}"><h4>{s["nom"]}</h4><div class="ex">{s["ex"]}</div>'
            f'<div class="pills">{pills}</div><div class="ft">'
            + ('<span>⛔ Budget trop petit</span>' if res.get("impossible") else
               f'<span>💶 {fr(res["cout"], 2).replace(",00", "")} € • {res["nb"]} comb.</span>'
               f'<span title="Estimation sous indépendance des matchs">🎯 ≈ {fr(res["chance"] * 100, 2)} %</span>')
            + '</div></div>')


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
        src = " • ".join(f"{k} {round(w * 100)} %" for k, w in x["poids"].items())
        fb = f"Fiabilité des données {x['fiab']}/100 ({fiab_txt(x['fiab'])})"
        lignes.append(f'<div class="ia-row"><div><b>{i + 1}</b></div><div>{esc(m["dom"])} – {esc(m["ext"])}'
                      f'<div class="ia-src">{esc(src)}</div><div class="ia-src">{esc(fb)}</div></div>{cells}'
                      f'<div class="ia-v" style="color:{coul}">{esc(v)}</div></div>')
    entete = ('<div class="ia-row" style="font-weight:800"><div>#</div><div>Match</div>'
              '<div style="text-align:center">1</div><div style="text-align:center">N</div>'
              '<div style="text-align:center">2</div><div>Avis IA</div></div>')
    note = ('<div class="ia-src" style="margin-top:6px">Les % sont des estimations, jamais des certitudes. '
            'La fiabilité mesure la qualité des données, pas la chance de gagner. '
            'La répartition des joueurs FDJ n\'entre pas dans le calcul (elle sert seulement aux Surprises).</div>')
    return f'<div class="ia-box">{entete}{"".join(lignes)}{note}</div>'


# --------------------------------------------------------------------------- #
#  Fusion des informations collées dans l'onglet Consensus
# --------------------------------------------------------------------------- #
MARQUEURS_CATEGORIE = ("women", "woman", "feminin", "fem", "ladies", "u17", "u18", "u19", "u20", "u21", "u23",
                      "reserve", "reserves", "ii", "b", "youth", "jeunes")


def categorie(nom: str) -> str:
    """Équipe première, féminine ou réserve/jeunes : deux catégories différentes ne se mélangent jamais."""
    t = set(norm(nom).split())
    if t & {"women", "woman", "feminin", "feminines", "fem", "ladies", "w"}:
        return "fem"
    if t & {"u17", "u18", "u19", "u20", "u21", "u23", "reserve", "reserves", "ii", "youth", "jeunes"}:
        return "jeunes"
    return "pro"


def score_nom(a: str, b: str) -> float:
    """Ressemblance entre deux noms d'équipe (0 à 1). Prudente : « Manchester City » ≠ « Manchester United »."""
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    if categorie(a) != categorie(b):
        return 0.0
    if na == nb:
        return 1.0
    ta = {t for t in na.split() if t not in MOTS_VIDES and not t.isdigit()}
    tb = {t for t in nb.split() if t not in MOTS_VIDES and not t.isdigit()}
    if not ta or not tb:
        return difflib.SequenceMatcher(None, na, nb).ratio() * 0.8
    commun = ta & tb
    if commun:
        if ta <= tb or tb <= ta:          # « Nice » / « OGC Nice », « Mamelodi » / « Mamelodi Sundowns »
            return 0.9
        return 0.55                       # mot commun mais mots différents des deux côtés : ambigu
    if any(len(x) >= 5 and len(y) >= 5 and x[:5] == y[:5] for x in ta for y in tb):
        return 0.8                        # « Bayonne » / « Aviron Bayonnais »
    r = difflib.SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio()
    return r if r >= 0.85 else r * 0.6    # fautes d'orthographe seulement


def meilleur_unique(scores: list[tuple[float, object]], seuil: float, marge: float = 0.25):
    """Renvoie l'objet du meilleur score seulement s'il dépasse le seuil ET distance nettement le 2e."""
    scores = sorted(scores, key=lambda x: -x[0])
    if not scores or scores[0][0] < seuil:
        return None
    if len(scores) > 1 and scores[0][0] - scores[1][0] < marge:
        return None                       # ambigu : on ne transfère rien automatiquement
    return scores[0][1]


def retrouver_match(g: dict, dom: str, ext: str | None = None) -> int | None:
    cands = []
    for i, m in enumerate(g["matchs"]):
        if ext:
            s = score_nom(dom, m["dom"]) + score_nom(ext, m["ext"])
            s = max(s, score_nom(dom, m["ext"]) + score_nom(ext, m["dom"]) - 0.3)
        else:
            s = max(score_nom(dom, m["dom"]), score_nom(dom, m["ext"]))
        cands.append((s, i))
    return meilleur_unique(cands, 1.5 if ext else 0.8)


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
    bilan = {"votes": 0, "cotes": 0, "repartitions": 0, "formes": 0, "grilles": 0, "inconnus": 0, "deja": 0}
    empreinte = hashlib.sha1(re.sub(r"\s+", " ", texte.strip().lower()).encode()).hexdigest()[:16]
    deja = g.setdefault("empreintes_consensus", [])
    if not texte.strip() or empreinte in deja:
        bilan["deja"] = 1 if texte.strip() else 0
        return bilan                     # même collage une 2e fois : aucun effet (T01)
    deja.append(empreinte)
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
            m["repartition_cons"] = [r[2], r[1], r[0]] if inv else r   # popularité, hors calcul sportif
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
#  Stratégie du moteur Kamusona SmartProno (affichée dans l'onglet 🧭 Stratégie)
#  Statuts : actif = en service • partiel = en partie / manuel • prevu = feuille de route • non = pas utilisé
#  ⚠️ À METTRE À JOUR À CHAQUE VERSION DU MOTEUR.
# --------------------------------------------------------------------------- #
STATUTS = {
    "actif": ("✅ Actif", VERT), "partiel": ("🟡 Partiel", ORANGE),
    "prevu": ("🔜 Prévu", BLEU), "non": ("⛔ Non utilisé", "#7a8696"),
}
STRATEGIE_MOTEUR = [
    ("🎯 Le principe du robot", [
        ("actif", "Des % pour chaque issue 1 / N / 2",
         "Pour chaque match, le robot donne une chance en % à la victoire à domicile (1), au nul (N) et à la "
         "victoire à l'extérieur (2). Le total fait toujours 100 %."),
        ("actif", "Un mélange de plusieurs sources",
         "Le robot ne croit pas une seule source : il mélange les cotes, le niveau des équipes et le consensus, "
         "avec des poids affichés dans le bouton 🤖 Pronostic IA."),
        ("actif", "Une note de fiabilité sur 100",
         "Elle mesure la qualité des données (cotes présentes ? équipes reconnues ? sources d'accord ?), "
         "pas la chance de gagner. Moins de 50 = données insuffisantes."),
        ("actif", "Jamais de certitude",
         "Un % reste une estimation. Les doubles et triples augmentent la couverture, sans rendre la grille sûre."),
    ]),
    ("📥 Les sources de données", [
        ("actif", "Grilles Loto Foot officielles (FDJ)",
         "Récupérées automatiquement : numéro, matchs, heure limite. Les grilles à venir apparaissent « 🔜 »."),
        ("actif", "Matchs du jour et cotes (FDJ Parions Sport)",
         "Les cotes 1/N/2 officielles et la répartition des joueurs, lues sur le site point de vente FDJ."),
        ("actif", "Calendrier et scores (ESPN, public et gratuit)",
         "Les grands championnats sur 7 jours et les scores pour remplir les résultats tout seuls."),
        ("actif", "Rapports officiels Loto Foot (FDJ)",
         "Le gain du rang 1 pour régler tes tickets parfaits."),
        ("actif", "Consensus (ce que tu colles)",
         "Pronostics d'autres sites, cotes, forme, répartition : chaque texte ne compte qu'une fois."),
        ("prevu", "Classements et derniers résultats automatiques",
         "Lot B : récupérer tout seul la forme et le classement de chaque équipe (ESPN)."),
        ("non", "Compositions et stats des joueurs",
         "Données payantes : pas utilisées directement. Elles sont prises en compte indirectement à travers "
         "les cotes des bookmakers, qui les intègrent déjà."),
    ]),
    ("🧮 Le calcul des %", [
        ("actif", "Marché : les cotes sans la marge",
         "q = 1 / cote, puis chaque q est divisé par leur somme. Exemple 1,50 / 4,00 / 6,00 → 61,5 % / 23,1 % / "
         "15,4 %. C'est la source la plus forte quand elle existe (réglable dans ⚙️ Réglages)."),
        ("actif", "Niveau des équipes",
         "Un tableau d'environ 300 clubs, du PSG aux clubs amateurs, transformé en % (méthode type Elo). "
         "Pèse 25 % avec cotes, et devient la base quand il n'y a pas de cote."),
        ("actif", "Avantage du terrain (domicile)",
         "Bonus fixe de 55 points de niveau pour l'équipe qui reçoit."),
        ("partiel", "Forme récente (5 derniers matchs)",
         "Prise en compte si tu la colles dans 🧠 Consensus (ex. Nice : VVNDV). Automatique au Lot B."),
        ("actif", "Consensus",
         "Les avis collés pèsent au maximum 15 %, plus il y a d'avis, plus ils comptent."),
        ("actif", "Répartition des joueurs : HORS calcul",
         "Ce que jouent les autres parieurs n'est pas une probabilité : elle sert seulement à repérer les "
         "outsiders peu joués (stratégie Surprises)."),
        ("actif", "Équipe inconnue = signalée",
         "Une équipe absente du tableau n'est plus traitée comme un club amateur : elle est signalée et la "
         "fiabilité baisse. Sans aucune donnée, le robot affiche un « prior moyen » (45 / 27 / 28)."),
        ("prevu", "Elo dynamique",
         "Lot C : le niveau de chaque équipe bouge après chaque match (victoire, nul, défaite)."),
        ("prevu", "Poisson / Dixon-Coles",
         "Lot C : calcul des buts attendus et des scores exacts les plus probables."),
        ("prevu", "Calibration",
         "Lot D : vérifier que « 60 % » arrive vraiment environ 6 fois sur 10, et corriger sinon."),
    ]),
    ("⚽ Le contexte du match", [
        ("actif", "Domicile / extérieur", "Bonus domicile fixe (voir ci-dessus)."),
        ("prevu", "Terrain neutre", "Annuler le bonus domicile quand le match se joue sur terrain neutre."),
        ("partiel", "Dernier match / forme", "Manuelle aujourd'hui (Consensus), automatique au Lot B."),
        ("prevu", "Déplacement / distance", "Seulement si une donnée fiable existe ; jamais devinée."),
        ("prevu", "Fatigue / calendrier", "Jours de repos, nombre de matchs sur 7 et 14 jours (alerte si repos ≤ 3 jours)."),
        ("partiel", "Championnat / niveau de la compétition",
         "Le niveau du club reflète sa division ; les règles par championnat viendront au Lot C."),
        ("prevu", "Enjeu, intensité, finale, maintien, qualification",
         "Uniquement des faits vérifiables (classement, phase de coupe), séparés des suppositions de motivation."),
        ("partiel", "Blessés, suspendus, compos probables",
         "Inclus seulement à travers les cotes. Pas de bonus/malus inventé."),
        ("prevu", "Derby / rivalité", "Signal affiché pour information, sans coefficient arbitraire."),
        ("prevu", "Confrontations directes (H2H)", "Poids très faible : les anciennes rencontres prédisent peu."),
        ("non", "Météo / tactique", "Option future (P2), seulement avec une source fiable et datée."),
        ("prevu", "Détecteur de matchs pièges",
         "Alertes : favori fragile à l'extérieur, rotation confirmée, repos court, sources en désaccord. "
         "C'est un détecteur d'incertitude, pas une boule de cristal."),
    ]),
    ("🎟️ Les stratégies de grille", [
        ("actif", "👍 Logique", "Sur chaque match, l'issue la plus probable."),
        ("actif", "⚖️ Équilibrée", "Logique + 1 outsider sous-estimé (plus probable que ce que jouent les gens)."),
        ("actif", "😲 Surprises", "Plusieurs outsiders sous-estimés : moins de chances, mais gains partagés "
                                  "avec moins de joueurs si ça passe. Pas une promesse de rendement."),
        ("actif", "🎲 Hasard pondéré", "Tirage guidé par les %, toujours reproductible (graine enregistrée)."),
        ("actif", "Budget, doubles et triples",
         "Nombre de combinaisons = produit des choix (2 doubles + 1 triple = 12). Coût = prix × combinaisons, "
         "calculé en centimes. Chaque euro de plus va là où il ajoute le plus de chances."),
        ("prevu", "Statistique", "Grille tirée du modèle Poisson (Lot C)."),
        ("prevu", "Dynamique", "Grille tirée de l'Elo et de la forme (Lot C)."),
        ("prevu", "Hybride", "Fusion calibrée de tous les modèles : future référence principale."),
        ("prevu", "Prudence", "Montre les incertitudes, peut conseiller de ne pas jouer un match trop flou."),
        ("prevu", "Auto-adaptatif", "Choisit la meilleure méthode par championnat, selon les résultats passés."),
    ]),
    ("🔒 Contrôle et honnêteté", [
        ("actif", "Pronostics figés avant la clôture",
         "Juste avant l'heure limite, les choix sont figés. Les résultats sont comparés à ce qui était prévu, "
         "jamais à un calcul refait après coup."),
        ("actif", "Résultat à 90 minutes", "Prolongation ou tirs au but = N. Match reporté = non résolu."),
        ("actif", "Noms d'équipes prudents", "Manchester City ≠ Manchester United ; féminines et réserves séparées. "
                                              "En cas de doute, rien n'est transféré."),
        ("actif", "Gains jamais inventés", "Un gain inconnu reste « à régler », jamais compté 0 €."),
        ("actif", "Plafonds de dépenses", "Jour / semaine / mois ; baisse immédiate, hausse après 24 h ; mode pause."),
        ("actif", "Pas de rattrapage des pertes", "Le robot ne conseille jamais d'augmenter les mises."),
    ]),
    ("📊 Mesurer si le robot est bon", [
        ("actif", "Simulations figées", "% de matchs justes et grilles parfaites, par stratégie (onglet Bilan)."),
        ("actif", "Score de Brier", "Mesure la qualité des % : plus bas = mieux (hasard ≈ 0,667)."),
        ("prevu", "Backtest sur l'historique", "Lot D : rejouer le robot sur les saisons passées, sans tricher "
                                                "avec des infos connues après les matchs."),
        ("prevu", "Courbe de calibration", "Lot D : comparer les % annoncés aux fréquences réelles."),
    ]),
]
FEUILLE_DE_ROUTE = [
    ("✅ Lot A — Corrections P0", "Fait le 18/12/2026 (V2 PRO v2.0-p0)."),
    ("🔜 Lot B — Données automatiques", "Forme, classement, domicile/extérieur, dates réelles des matchs."),
    ("🔜 Lot C — Nouveaux modèles", "Elo dynamique, Poisson / Dixon-Coles, fusion, stratégies Statistique/Dynamique/Hybride."),
    ("🔜 Lot D — Vérification", "Backtest, calibration, Centre PRO."),
    ("🔜 Lot E — Contexte enrichi", "Fatigue, enjeux, matchs pièges, Monte-Carlo, apprentissage automatique."),
]
JOURNAL_VERSIONS = [
    ("V1 — 17/12/2026", "Grilles façon Pronosoft, 4 stratégies, matchs du jour, résultats automatiques."),
    ("V2 PRO v2.0-p0 — 18/12/2026", "Pronostics figés, budget en centimes, noms prudents, répartition hors calcul, "
                                    "fiabilité, tickets réels, plafonds, bilan réel / simulé."),
    ("V2 PRO — 18/12/2026", "Onglet 🧭 Stratégie (cette page)."),
    ("V2 PRO — 18/12/2026 (nettoyage)", "Onglet 1 épuré : les grilles directement, une stratégie sous chaque grille ; "
                                        "période, filtres, source FDJ et collage déplacés dans 🧠 Consensus."),
]


def html_points(points: list[tuple]) -> str:
    lignes = []
    for statut, nom, expl in points:
        lib, coul = STATUTS[statut]
        lignes.append(f'<div class="sg-pt"><div class="sg-h"><b>{esc(nom)}</b>'
                      f'<span class="sg-badge" style="background:{coul}">{lib}</span></div>'
                      f'<div class="sg-x">{esc(expl)}</div></div>')
    return "".join(lignes)


# --------------------------------------------------------------------------- #
#  Application
# --------------------------------------------------------------------------- #
st.set_page_config(page_title=f"{APP_NOM} — {SIGNATURE}", page_icon="⚽", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

if "donnees" not in st.session_state:
    st.session_state.donnees = charger_donnees()
if "historique" not in st.session_state:
    st.session_state.historique = charger_historique()
if "tickets" not in st.session_state:
    st.session_state.tickets = charger_tickets()
ss = st.session_state
ss.setdefault("budget", 2)
ss.setdefault("prix", 1.0)
ss.setdefault("poids_cotes", 0.60)
if "synchro" not in ss:
    with st.spinner("Récupération des grilles FDJ…"):
        ss.synchro = synchroniser_fdj(ss.donnees)
    sauver_donnees()
if "matchs_fdj" not in ss:
    with st.spinner("Récupération des matchs du jour…"):
        ss.matchs_fdj = recuperer_matchs_fdj()
    if enrichir_grilles(ss.donnees["grilles"], ss.matchs_fdj.get("matchs", [])):
        sauver_donnees()
# Pronostics figés avant la clôture de chaque grille (P0-01)
if any([figer_pronostics(g, ss.budget, ss.prix, ss.poids_cotes) for g in ss.donnees["grilles"]]):
    sauver_donnees()
if "grille_choisie" not in ss or not grille_par_id(ss.get("grille_choisie")):
    grilles = ss.donnees["grilles"]
    ss.grille_choisie = grilles[0]["id"] if grilles else None

# ----- Menu de gauche -----
with st.sidebar:
    jour = st.date_input("📅 Date", value=maintenant().date(), format="DD/MM/YYYY")
    if st.button("🔄 Actualiser les données", type="primary", width="stretch"):
        telecharger_pages_fdj.clear()
        recuperer_matchs_fdj.clear()
        scores_du_jour.clear()
        rapports_fdj.clear()
        ss.pop("matchs_fdj", None)
        ss.donnees = charger_donnees()
        ss.historique = charger_historique()
        ss.tickets = charger_tickets()
        ss.pop("synchro", None)
        st.rerun()
    with st.expander("⚙️ Réglages — clique pour voir", expanded=False):
        ss.prix = st.number_input("Prix d'une combinaison (€)", 0.1, 10.0, float(ss.prix), 0.1)
        ss.poids_cotes = st.slider("Poids des cotes dans le calcul", 0.2, 0.9, float(ss.poids_cotes), 0.05,
                                   help="Plus haut = le robot suit davantage les bookmakers.")
        st.markdown("**💶 Mes plafonds (suivi de mes vrais tickets)**")
        rg = reglages()
        dep = depenses_c()
        for per, cle in (("jour", "plafond_jour_c"), ("semaine", "plafond_semaine_c"), ("mois", "plafond_mois_c")):
            val = st.number_input(f"Plafond par {per} (€)", 0, 10000, int(rg[cle] // 100), 1, key=f"pl_{per}",
                                  help="0 = suivi réel désactivé. Baisse : immédiate. Hausse : après 24 h.")
            cible, attente = centimes(val), rg["en_attente"].get(cle)
            if cible != rg[cle] and not (attente and attente[0] == cible):
                ss[f"msg_pl_{per}"] = modifier_plafond(cle, cible)
                sauver_donnees()
            elif cible == rg[cle] and attente:
                rg["en_attente"].pop(cle, None)
                sauver_donnees()
            if ss.get(f"msg_pl_{per}"):
                st.caption("➡️ " + ss.pop(f"msg_pl_{per}"))
            st.caption(f"Joué ce {per} : {fr(dep[per] / 100, 2)} € / {fr(rg[cle] / 100, 2)} €"
                       + (f" • hausse en attente : {fr(rg['en_attente'][cle][0] / 100, 2)} €" if cle in rg["en_attente"] else ""))
        pause = st.toggle("⏸️ Mode pause (aucun ticket réel)", value=bool(rg["pause"]))
        if pause != rg["pause"]:
            rg["pause"] = pause
            sauver_donnees()
        st.divider()
        noms = {g["id"]: f'{titre_grille(g)} ({nb_matchs_txt(g)})' for g in ss.donnees["grilles"]}
        if noms:
            a_suppr = st.selectbox("Supprimer une grille", list(noms), format_func=lambda k: noms[k])
            sur = st.checkbox("Je confirme la suppression", key="conf_suppr")
            if st.button("🗑️ Supprimer cette grille", disabled=not sur):
                ss.donnees["grilles"] = [g for g in ss.donnees["grilles"] if g["id"] != a_suppr]
                sauver_donnees()
                st.rerun()
        st.caption("Joueurs Info Service : 09 74 75 13 13")

# ----- Hero + bandeau date -----
st.markdown(f'<div class="hero"><div><h1>⚽ Kamusona SmartProno <span style="font-size:.6em;opacity:.85">V2 PRO</span></h1>'
            f'<p>Grilles du jour • le robot coche les gagnants • {SIGNATURE}</p></div>'
            f'<span class="ia-pill">🤖 IA incluse</span></div>', unsafe_allow_html=True)
bandeau_date(jour)
if ss.get("erreur_stockage"):
    st.error("💾 " + ss["erreur_stockage"])

onglets = st.tabs(["⚽ Grilles du jour", "🏟️ Matchs du jour", "🧠 Consensus", "🏁 Résultats", "🧭 Stratégie",
                   "📊 Bilan"])

# =========================== Onglet 1 : Grilles du jour =========================== #
# Période et filtres : réglés dans l'onglet 🧠 Consensus (l'onglet 1 ne montre que les grilles)
lundi = jour - dt.timedelta(days=jour.weekday())
PERIODES = {
    "jour": ("Ce jour", jour, jour),
    "semaine": ("Cette semaine", lundi, lundi + dt.timedelta(days=6)),
    "suivante": ("Semaine prochaine", lundi + dt.timedelta(days=7), lundi + dt.timedelta(days=13)),
    "tout": ("Tout à venir", jour, dt.date(2100, 1, 1)),
}
ss.setdefault("periode", "semaine")
ss.setdefault("filtre_nb", [])
ss.setdefault("recherche_g", "")


def visible(g: dict) -> bool:
    _, d1, d2 = PERIODES[ss.periode]
    if not (d1.isoformat() <= g["jour"] <= d2.isoformat()):
        return False
    if ss.filtre_nb and nb_matchs_txt(g) not in ss.filtre_nb:
        return False
    if ss.recherche_g:
        r = norm(ss.recherche_g)
        return any(r in norm(m["dom"]) or r in norm(m["ext"]) for m in g["matchs"])
    return True


with onglets[0]:
    grilles = ss.donnees["grilles"]
    if ss.get("msg_creation"):
        st.success(ss.pop("msg_creation"))
    a_montrer = sorted([g for g in grilles if visible(g)], key=lambda g: (g.get("limite") or g["jour"]))
    section(f"⚽ {PERIODES[ss.periode][0]} — {len(a_montrer)} grille(s)")
    if not a_montrer:
        st.info("Aucune grille sur cette période pour l'instant. Reviens un peu plus tard, "
                "ou change la période dans 🧠 Consensus.")
    else:
        st.markdown(f'<div class="lf-leg"><span style="--c:{BLEU}">Choix du robot</span>'
                    f'<span style="--c:{ROUGE}">Outsider</span><span style="--c:{VERT}">Double / triple</span>'
                    f'<span style="--c:#999">petit chiffre = % de chance</span></div>', unsafe_allow_html=True)
        for k0 in range(0, len(a_montrer), 2):
            colonnes = st.columns(2)
            for col, g in zip(colonnes, a_montrer[k0:k0 + 2]):
                with col:
                    cle_s = f"strat_{g['id']}"
                    ss.setdefault(cle_s, "logique")
                    res = construire(g, ss[cle_s], ss.budget, ss.prix, ss.poids_cotes)
                    st.markdown(html_grille(g, res, choisie=(g["id"] == ss.grille_choisie)), unsafe_allow_html=True)
                    st.radio("Stratégie", list(STRATEGIES), horizontal=True, key=cle_s,
                             format_func=lambda k: STRATEGIES[k]["nom"], label_visibility="collapsed")
        strat = None   # chaque grille a sa propre stratégie (voir plus bas)

        # ----- Grille choisie + Pronostic IA -----
        ids = [g["id"] for g in a_montrer]
        if ss.grille_choisie not in ids:
            ss.grille_choisie = ids[0]
        etiquettes = {g["id"]: f"{titre_grille(g)} • {nb_matchs_txt(g)}" + (
            f" • {dt.datetime.fromisoformat(g['limite']).strftime('%Hh%M')}" if g.get("limite") else "")
            for g in a_montrer}
        choix_g = st.selectbox("🎯 Ma grille choisie (reprise dans les autres onglets)", ids,
                               index=ids.index(ss.grille_choisie), format_func=lambda k: etiquettes[k])
        if choix_g != ss.grille_choisie:
            ss.grille_choisie = choix_g
            st.rerun()
        g = grille_par_id(ss.grille_choisie)
        strat = ss.get(f"strat_{g['id']}", "logique")
        b1, b2 = st.columns([1.3, 1])
        cle_ia = f"ia_{g['id']}"
        if b1.button("🤖 Pronostic IA Kamusona", type="primary"):
            ss[cle_ia] = not ss.get(cle_ia, False)
            st.rerun()
        if strat == "hasard" and b2.button("🎲 Relancer le hasard"):
            g["graine"] = random.randint(1, 10 ** 6)
            sauver_donnees()
            st.rerun()
        if ss.get(cle_ia):
            res = construire(g, strat, ss.budget, ss.prix, ss.poids_cotes)
            st.markdown(html_ia(g, res), unsafe_allow_html=True)
            if st.button("✖ Fermer"):
                ss[cle_ia] = False
                st.rerun()

        # ----- Tickets pour la grille choisie -----
        section(f"🎟️ Mes tickets — {esc(titre_grille(g))}")
        if ss.budget not in BUDGETS:
            ss.budget = 2
        st.radio("💶 Mon budget", BUDGETS, key="budget", horizontal=True, format_func=lambda b: f"{b} €")
        tous = {k: construire(g, k, ss.budget, ss.prix, ss.poids_cotes) for k in STRATEGIES}
        st.markdown('<div class="tk-wrap">' + "".join(html_ticket(k, g, r) for k, r in tous.items()) + "</div>",
                    unsafe_allow_html=True)
        with st.expander("📋 Texte à recopier au tabac — clique pour voir"):
            choix_s = st.radio("Quelle grille ?", list(STRATEGIES), horizontal=True, key="strat_ticket",
                               format_func=lambda k: STRATEGIES[k]["nom"])
            texte_t = "\n".join(f"{i + 1}. {m['dom']} - {m['ext']} : {t}"
                                for i, (m, t) in enumerate(zip(g["matchs"], tous[choix_s]["textes"])))
            st.code(f"{titre_grille(g)} — {STRATEGIES[choix_s]['nom']}\n{texte_t}\nCoût : "
                    f"{fr(tous[choix_s]['cout'], 2)} €", language=None)

        # ----- Ticket réellement joué (saisie manuelle, jamais de mise automatique) -----
        st.markdown("**✅ J'ai joué un de ces tickets au tabac**")
        joue_s = st.radio("Ticket joué", list(STRATEGIES), horizontal=True, key="strat_joue",
                          format_func=lambda k: STRATEGIES[k]["nom"], label_visibility="collapsed")
        rj = tous[joue_s]
        raison = controle_ticket(rj["cout_c"])
        if grille_fermee(g):
            raison = "La validation de cette grille est fermée."
        elif not g.get("limite"):
            raison = "Cette grille n'a pas encore d'heure limite officielle."
        deja_t = ss.tickets[ss.tickets["grille_id"] == g["id"]] if len(ss.tickets) else ss.tickets
        if st.button(f"✅ J'ai joué ce ticket — {fr(rj['cout'], 2)} €", type="primary", disabled=raison is not None,
                     key="btn_joue"):
            ligne = {"ticket_id": uuid.uuid4().hex[:12], "cree": maintenant().isoformat(), "grille_id": g["id"],
                     "grille_officielle": g.get("nom", ""), "grille": titre_grille(g), "type": nb_matchs_txt(g),
                     "strategie": joue_s, "selections": "|".join(rj["textes"]), "nb_comb": str(rj["nb"]),
                     "prix_c": str(centimes(ss.prix)), "mise_c": str(rj["cout_c"]),
                     "snapshot_version": str((g.get("snapshot") or {}).get("version", "")),
                     "gain_c": "", "gain_source": ""}
            ss.tickets = pd.concat([ss.tickets, pd.DataFrame([ligne], dtype=str)], ignore_index=True)
            if sauver_tickets():
                ss["msg_ticket"] = f"✅ Ticket enregistré ({fr(rj['cout'], 2)} €). Pense à télécharger ton historique."
            st.rerun()
        if raison:
            st.caption(f"ℹ️ {raison}")
        if ss.get("msg_ticket"):
            st.success(ss.pop("msg_ticket"))
        if len(deja_t):
            st.caption(f"🎟️ {len(deja_t)} ticket(s) déjà enregistré(s) sur cette grille, "
                       f"{fr(deja_t['mise_c'].astype(int).sum() / 100, 2)} € au total.")

# =========================== Onglet 2 : Matchs du jour =========================== #
with onglets[1]:
    mj = ss.get("matchs_fdj") or {}
    tous_m = mj.get("matchs", [])
    if not tous_m:
        st.warning("⚠️ Matchs indisponibles pour l'instant"
                   + (f" ({', '.join(mj.get('erreurs', []))})" if mj.get("erreurs") else "")
                   + ". Clique 🔄 Actualiser les données plus tard.")
        if mj.get("apercu"):
            with st.expander("🛠️ Ce que l'appli a reçu (à m'envoyer en photo) — clique pour voir"):
                st.text(mj["apercu"])
    else:
        st.caption(f"🔄 Mis à jour à {mj.get('heure', '?')} • {mj.get('nb_grands', 0)} grands matchs (7 jours) "
                   f"• {mj.get('nb_fdj', 0)} matchs FDJ avec cotes.")
        quand = {"jour": "Ce jour", "demain": "Demain", "7j": "7 prochains jours"}
        ss.setdefault("quand_m", "7j")
        q = st.radio("Quand", list(quand), key="quand_m", horizontal=True, format_func=lambda k: quand[k],
                     label_visibility="collapsed")
        d0 = jour
        d1 = jour if q == "jour" else (jour + dt.timedelta(days=1) if q == "demain" else jour + dt.timedelta(days=7))
        if q == "demain":
            d0 = d1
        periode_m = [m for m in tous_m if d0.isoformat() <= m["date"] <= d1.isoformat()]
        # Liste des championnats : les grands d'abord (⭐), puis les autres
        ordre_grands = [v[0] for v in GRANDS_CHAMPIONNATS.values()]
        champs = {}
        for m in periode_m:
            champs.setdefault(m["comp"], []).append(m)
        cles = sorted(champs, key=lambda c: (c not in ordre_grands,
                                             ordre_grands.index(c) if c in ordre_grands else 0, c))
        options = ["__grands__", "__tous__"] + cles
        nb_grands = sum(len(champs[c]) for c in cles if c in ordre_grands)

        def libelle_champ(c: str) -> str:
            if c == "__grands__":
                return f"⭐ Grandes affiches ({nb_grands})"
            if c == "__tous__":
                return f"🌍 Tous les matchs ({len(periode_m)})"
            pays = champs[c][0]["pays"]
            return f"{'⭐ ' if c in ordre_grands else ''}{drapeau(pays)} {c} ({len(champs[c])})"

        if ss.get("champ_m") not in options:
            ss.champ_m = "__grands__" if nb_grands else "__tous__"
        choix_c = st.selectbox("🏆 Championnat", options, key="champ_m", format_func=libelle_champ)
        if choix_c == "__grands__":
            liste = [m for m in periode_m if m["comp"] in ordre_grands]
        elif choix_c == "__tous__":
            liste = periode_m
        else:
            liste = champs.get(choix_c, [])
        section(f"🏟️ {libelle_champ(choix_c)}")
        st.markdown(f'<div class="lf-leg"><span style="--c:{BLEU}">Victoire conseillée</span>'
                    f'<span style="--c:{ORANGE}">Nul conseillé</span><span style="--c:{VERT}">Double chance</span>'
                    f'<span style="--c:#999">petit chiffre = % de chance</span></div>', unsafe_allow_html=True)
        if not liste:
            st.info("Aucun match sur cette période pour ce choix. Essaie « 7 prochains jours » ou un autre championnat.")
        par_jour: dict[str, list] = {}
        for m in sorted(liste, key=lambda x: (x["date"], (x.get("heure") or "").replace("avant ", ""))):
            par_jour.setdefault(m["date"], []).append(m)
        for jr, ms in par_jour.items():
            d = dt.date.fromisoformat(jr)
            st.markdown(f'<div class="mt-jour">📅 {JOURS[d.weekday()].capitalize()} {d.day} {MOIS[d.month - 1]}</div>',
                        unsafe_allow_html=True)
            st.markdown('<div class="mt-mur">' + "".join(html_match(m) for m in ms) + "</div>", unsafe_allow_html=True)

# =========================== Onglet 3 : Consensus =========================== #
with onglets[2]:
    # ----- Réglages d'affichage des grilles + sources (déplacés de l'onglet 1) -----
    section("⚙️ Affichage des grilles")
    st.radio("Période", list(PERIODES), key="periode", horizontal=True,
             format_func=lambda k: PERIODES[k][0], label_visibility="collapsed")
    with st.expander("🔎 Filtres des grilles — clique pour voir"):
        c1, c2 = st.columns([1, 1])
        types = sorted({nb_matchs_txt(g) for g in ss.donnees["grilles"]}, key=lambda t: int(t.split()[0]))
        ss.filtre_nb = [t for t in ss.filtre_nb if t in types]
        c1.multiselect("Nombre de matchs", types, key="filtre_nb", placeholder="Toutes les grilles")
        c2.text_input("Rechercher une équipe", key="recherche_g", placeholder="ex : Nice")
    with st.expander("🔄 Source des grilles — clique pour voir"):
        sy = ss.get("synchro") or {}
        if sy.get("vu"):
            st.caption(f"🔄 Grilles FDJ récupérées automatiquement à {sy['heure']} : {sy['vu']} grille(s)"
                       + (f", dont {sy['ajout']} nouvelle(s)" if sy.get("ajout") else "") + ".")
        else:
            st.warning("⚠️ Récupération automatique des grilles FDJ impossible pour l'instant"
                       + (f" ({', '.join(sy.get('erreurs', []))})" if sy.get("erreurs") else "")
                       + ". Clique 🔄 Actualiser plus tard, ou colle les grilles en secours ci-dessous.")
            if sy.get("apercu"):
                st.markdown("🛠️ **Ce que l'appli a reçu** (à m'envoyer en photo) :")
                st.text(sy["apercu"])
    with st.expander("📋 Coller des grilles (secours) — clique pour ouvrir", expanded=False):
        st.caption("Astuce : sur Pronosoft (Loto Foot → Pronostics), copie TOUTE la page : "
                   "toutes les grilles de la semaine arrivent d'un coup.")
        texte = st.text_area("Colle ici (Pronosoft, FDJ, Winamax, Parions Sport…)", height=150,
                             key="txt_grille", placeholder="Nice - Toulouse\nReims - Rouen\n…")
        nom_libre = st.text_input("Nom (facultatif, pour une seule grille)", key="nom_grille",
                                  placeholder="ex : Ma grille du samedi")
        if st.button("➕ Créer les grilles", type="primary"):
            morceaux = decouper_grilles(texte)
            crees, deja = [], 0
            for morceau in morceaux:
                matchs = extraire_matchs(morceau)
                if not matchs:
                    continue
                nom, type_ = lire_nom_grille(morceau)
                if nom and any(x.get("nom") == nom for x in ss.donnees["grilles"]):
                    deja += 1
                    continue
                if not type_:
                    type_ = str(len(matchs))
                limite = lire_date_limite(morceau, maintenant())
                g = nouvelle_grille(nom or "", type_, matchs, limite)
                g["nom_perso"] = (nom_libre.strip() or None) if len(morceaux) == 1 else None
                if not g["limite"]:
                    g["jour"] = jour.isoformat()
                ss.donnees["grilles"].insert(0, g)
                crees.append(g)
            if crees:
                ss.grille_choisie = crees[-1]["id"]
                sauver_donnees()
                ss["msg_creation"] = f"✅ {len(crees)} grille(s) ajoutée(s)" + (
                    f", {deja} déjà présente(s)" if deja else "") + "."
                st.rerun()
            elif deja:
                st.info(f"Ces {deja} grille(s) sont déjà dans l'appli.")
            else:
                st.error("Je n'ai trouvé aucun match. Exemple de ligne : Nice - Toulouse")
    with st.expander("📖 Mode d'emploi — clique pour lire"):
        st.markdown(
            "- **Toutes les grilles d'un coup** : sur Pronosoft, menu Loto Foot → Pronostics, copie toute la page, "
            "colle-la ici, clique. Chaque grille arrive avec sa date et son heure limite.\n"
            "- Lignes acceptées aussi : `Nice - Toulouse`, `Nice vs Toulouse 1,85 3,40 4,20`, `21h00 Reims - Rouen`.\n"
            "- **Bleu** = choix du robot, **rouge** = outsider, **vert** = double/triple ajouté par le budget.\n"
            "- Le petit chiffre sous chaque case = probabilité en %. Le budget se règle sous ta grille choisie.\n"
            "- Ajoute des cotes, des pronostics ou la forme dans 🧠 Consensus : le robot devient plus précis.")

    g = grille_par_id(ss.grille_choisie)
    if not g:
        st.info("Choisis d'abord une grille dans l'onglet 1.")
    else:
        section(f"🧠 Consensus — {esc(titre_grille(g))}")
        txt = st.text_area("Colle ici : pronostics d'autres sites, cotes, répartition, forme des équipes…",
                           height=140, key="txt_consensus",
                           placeholder="Nice - Toulouse : 1N\nNice - Toulouse 1,85 3,40 4,20\nNice : VVNDV\n1 2 2 2 2 1 1 2")
        cc1, cc2 = st.columns([1, 1])
        if cc1.button("🧠 Ajouter au consensus", type="primary"):
            b = integrer_consensus(g, txt)
            sauver_donnees()
            morceaux = [f"{v} {k}" for k, v in b.items() if v and k not in ("inconnus", "deja")]
            if morceaux:
                st.success("✅ Ajouté : " + ", ".join(morceaux))
            else:
                st.warning("Rien reconnu. Regarde les exemples dans « Ce que tu peux coller ».")
            if b["deja"]:
                st.info("Ce texte a déjà été ajouté : il n'est pas compté deux fois.")
            if b["inconnus"]:
                st.caption(f"{b['inconnus']} match(s) non reconnu(s) ou ambigu(s) : rien n'a été transféré pour eux.")
        if cc2.button("♻️ Vider le consensus"):
            for m in g["matchs"]:
                m.update(votes=[0.0, 0.0, 0.0], sources=0, repartition_cons=None, forme_dom=None, forme_ext=None,
                         cotes=None)       # les données FDJ (répartition, cotes FDJ) restent
            g["empreintes_consensus"] = []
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
    grilles = ss.donnees["grilles"]
    # Grille par défaut : la dernière dont la validation est fermée, sinon la grille choisie
    fermees = sorted([x for x in grilles if x.get("limite") and dt.datetime.fromisoformat(x["limite"]) < maintenant()],
                     key=lambda x: x["limite"], reverse=True)
    proposees = fermees + [x for x in grilles if x not in fermees]
    if not proposees:
        st.info("Aucune grille pour l'instant.")
    else:
        ids_r = [x["id"] for x in proposees]
        ss.setdefault("grille_res", ids_r[0])
        if ss.grille_res not in ids_r:
            ss.grille_res = ids_r[0]
        st.selectbox("Grille", ids_r, key="grille_res", label_visibility="collapsed",
                     format_func=lambda k: f"{titre_grille(grille_par_id(k))} • {nb_matchs_txt(grille_par_id(k))}")
        g = grille_par_id(ss.grille_res)

        # ----- 1re ligne : résultat de la grille du jour -----
        section(f"🏁 Résultat — {esc(titre_grille(g))}")
        with st.spinner("Recherche des scores…"):
            nb_finis = maj_resultats_auto(g)
        resultats = g.get("resultats") or [None] * len(g["matchs"])
        rapport = rapports_fdj().get(g.get("nom", ""))
        snap = g.get("snapshot")
        tous = {k: res_depuis_snapshot(g, k) for k in STRATEGIES}
        verifiable = all(tous.values())
        if not verifiable:
            tous = {k: construire(g, k, ss.budget, ss.prix, ss.poids_cotes) for k in STRATEGIES}
            st.warning("⚠️ Aucun pronostic n'a été figé avant la clôture de cette grille : la comparaison ci-dessous "
                       "est une simulation actuelle, **non vérifiable**, et n'est pas comptée dans le Bilan.")
        elif grille_fermee(g):
            d_snap = dt.datetime.fromisoformat(snap["cree"])
            st.caption(f"🔒 Pronostics figés le {d_snap:%d/%m à %Hh%M} (version {snap['version']}, budget "
                       f"{snap['budget']} €) : ce sont eux qui sont comparés aux résultats.")
        else:
            st.caption("⏳ Grille encore ouverte : les pronostics peuvent encore changer jusqu'à la clôture.")
        kpis = [(f"{nb_finis}/{len(g['matchs'])}", "matchs terminés", NUIT)]
        for k, r in tous.items():
            justes = sum(1 for i, t in enumerate(r["textes"]) if resultats[i] and resultats[i] in t)
            kpis.append((f"{justes}/{nb_finis}" if nb_finis else "—", STRATEGIES[k]["nom"], STRATEGIES[k]["couleur"]))
        if rapport:
            kpis.append((rapport["texte"].split(" : ", 1)[1].split(" (")[0],
                         f"Rapport FDJ rang 1 ({rapport['texte'].split(' : ')[0]})", ORANGE))
        st.markdown(html_kpis(kpis), unsafe_allow_html=True)
        voir = st.radio("Voir", list(STRATEGIES), horizontal=True, key="strat_res",
                        format_func=lambda k: STRATEGIES[k]["nom"], label_visibility="collapsed")
        st.markdown('<div class="lf-mur">' + html_grille(g, tous[voir], resultats) + '</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="lf-leg"><span style="--c:{VERT}">Équipe gagnante</span>'
                    f'<span style="--c:{ROUGE}">Équipe perdante</span><span style="--c:{ORANGE}">Match nul</span>'
                    f'<span style="--c:#ccc">Pas encore joué</span><span style="--c:#FFC107">Bon résultat</span></div>',
                    unsafe_allow_html=True)
        if nb_finis < len(g["matchs"]):
            st.caption(f"⏳ {len(g['matchs']) - nb_finis} match(s) pas encore joué(s) : la grille se complète toute "
                       "seule au fil des jours (clique 🔄 Actualiser). Une grille n'est « parfaite » que lorsque "
                       "tous ses matchs sont joués.")
        if g.get("resultats_source") == "manuel":
            st.caption("✍️ Certains résultats ont été saisis à la main (source : manuel).")

        # ----- 2e ligne : résultat d'un match -----
        section("⚽ Résultat d'un match")
        candidats = []
        for m in g["matchs"]:
            candidats.append(("g", m, jours_grille(g)))
        for m in (ss.get("matchs_fdj") or {}).get("matchs", []):
            candidats.append(("j", m, [m["date"]] if m["date"] <= maintenant().date().isoformat() else []))
        vus_c, uniques = set(), []
        for c in candidats:
            cle = (norm(c[1]["dom"]), norm(c[1]["ext"]))
            if cle not in vus_c:
                vus_c.add(cle)
                uniques.append(c)
        choix_m = st.selectbox("Choisis un match", list(range(len(uniques))), index=None,
                               placeholder="👉 Touche ici pour choisir un match",
                               format_func=lambda i: f'{uniques[i][1]["dom"]} – {uniques[i][1]["ext"]}',
                               key="match_res", label_visibility="collapsed")
        if choix_m is not None:
            source, m, jours_m = uniques[choix_m]
            if source == "g":
                i = g["matchs"].index(m)
                if resultats[i]:
                    info = {"etat": "fini", "score": (g.get("scores") or [None] * len(g["matchs"]))[i],
                            "res": resultats[i], "txt": "Terminé"}
                else:
                    info = lire_score(trouver_score(m["dom"], m["ext"], jours_m)) if jours_m else lire_score(None)
                choix_txt = tous["logique"]["textes"][i]
            else:
                info = lire_score(trouver_score(m["dom"], m["ext"], jours_m)) if jours_m else \
                    {"etat": "a_venir", "score": None, "res": None, "txt": f"Pas encore joué ({m.get('heure') or ''})"}
                choix_txt = choix_robot(m)
            if info["etat"] == "inconnu" and not jours_m:
                info["txt"] = "Pas encore joué"
            st.markdown(html_resultat_match(m, info, choix_txt), unsafe_allow_html=True)
            if st.button("✖ Fermer", key="fermer_res"):
                del ss["match_res"]
                st.rerun()

        # ----- Secours + historique -----
        with st.expander("✍️ Corriger ou coller des résultats (secours) — clique pour ouvrir"):
            txt_r = st.text_area("Scores : « Nice - Toulouse 2-1 » ou l'ordre « 1 N 2 2 1 1 2 N »", height=100,
                                 key="txt_res")
            if st.button("🔎 Comparer avec mes grilles"):
                r, sc, nb = lire_resultats(g, txt_r)
                if nb:
                    g["resultats"], g["scores"], g["resultats_source"] = r, sc, "manuel"
                    sauver_donnees()
                    st.success(f"✅ {nb} résultat(s) lus.")
                    st.rerun()
                else:
                    st.warning("Aucun score reconnu. Exemple : Nice - Toulouse 2-1")
        st.download_button("⬇️ Télécharger mon historique (.csv)", tickets_csv(ss.tickets).encode("utf-8-sig"),
                           file_name=f"kamusona_smartprono_tickets_{maintenant():%Y%m%d}.csv", mime="text/csv",
                           type="primary", key="dl_res")
        with st.expander("📂 Recharger mon historique — clique pour ouvrir"):
            f = st.file_uploader("Fichier .csv de tickets téléchargé avant", type=["csv"], key="up_res")
            if f is not None and st.button("📥 Recharger ce fichier"):
                rep = importer_tickets(f.getvalue().decode("utf-8-sig", errors="replace"))
                if rep["erreur"]:
                    st.error(f"Fichier refusé : {rep['erreur']}.")
                else:
                    st.success(f"✅ {rep['ok']} ticket(s) ajouté(s) • {rep['doublon']} déjà présent(s) • "
                               f"{rep['rejet']} ligne(s) rejetée(s).")

# =========================== Onglet 5 : Stratégie =========================== #
with onglets[4]:
    section("🧭 La stratégie du moteur Kamusona SmartProno")
    tous_pts = [pt for _, pts in STRATEGIE_MOTEUR for pt in pts]
    compte = {k: sum(1 for pt in tous_pts if pt[0] == k) for k in STATUTS}
    st.markdown(html_kpis([(str(compte["actif"]), "✅ actifs", VERT), (str(compte["partiel"]), "🟡 partiels", ORANGE),
                           (str(compte["prevu"]), "🔜 prévus", BLEU), (str(compte["non"]), "⛔ non utilisés", "#7a8696")]),
                unsafe_allow_html=True)
    st.caption(f"Version du moteur : {VERSION_MOTEUR} • chaque point dit s'il est vraiment en service.")
    for titre, pts in STRATEGIE_MOTEUR:
        actifs = sum(1 for pt in pts if pt[0] == "actif")
        with st.expander(f"{titre} ({actifs}/{len(pts)} actifs) — clique pour lire"):
            st.markdown(html_points(pts), unsafe_allow_html=True)

    with st.expander("⚖️ Les poids réels du moteur en ce moment — clique pour voir"):
        cas = [("Match avec cotes, 2 équipes connues, 2 avis collés",
                {"dom": "Nice", "ext": "Toulouse", "cotes": [2.0, 3.4, 3.6], "votes": [1, 0, 1], "sources": 2}),
               ("Match avec cotes, 2 équipes connues", {"dom": "Nice", "ext": "Toulouse", "cotes": [2.0, 3.4, 3.6]}),
               ("Sans cote, 2 équipes connues", {"dom": "Nice", "ext": "Toulouse"}),
               ("Aucune donnée", {"dom": "Équipe A inconnue", "ext": "Équipe B inconnue"})]
        lignes_p = []
        for nom, m in cas:
            x = probas_match(m, ss.poids_cotes)
            lignes_p.append({"Situation": nom,
                             "Poids": " • ".join(f"{k} {round(w * 100)} %" for k, w in x["poids"].items()),
                             "Fiabilité": f"{x['fiab']}/100"})
        st.dataframe(pd.DataFrame(lignes_p), width="stretch", hide_index=True)
        st.caption(f"Poids des cotes réglé à {round(ss.poids_cotes * 100)} % dans ⚙️ Réglages. "
                   "Les poids sont ensuite remis à l'échelle pour faire 100 %.")

    with st.expander("🗺️ Feuille de route — clique pour voir"):
        st.markdown(html_points([("actif" if t.startswith("✅") else "prevu", t[2:], d) for t, d in FEUILLE_DE_ROUTE]),
                    unsafe_allow_html=True)
    with st.expander("📝 Journal des versions — clique pour voir"):
        for v, d in JOURNAL_VERSIONS:
            st.markdown(f"**{v}** — {d}")

    with st.expander("💡 Mes idées de stratégie à ajouter — clique pour ouvrir"):
        idees = ss.donnees.setdefault("idees", [])
        nouvelle = st.text_area("Ton idée", key="txt_idee", height=90,
                                placeholder="ex : tenir compte des matchs de Coupe d'Europe en milieu de semaine")
        if st.button("💾 Enregistrer mon idée", type="primary") and nouvelle.strip():
            idees.insert(0, {"date": maintenant().strftime("%d/%m/%Y %Hh%M"), "texte": nouvelle.strip()})
            sauver_donnees()
            st.rerun()
        for i, idee in enumerate(idees):
            c1, c2 = st.columns([6, 1])
            c1.markdown(f"**{idee['date']}** — {esc(idee['texte'])}")
            if c2.button("🗑️", key=f"sup_idee_{i}"):
                idees.pop(i)
                sauver_donnees()
                st.rerun()
        if idees:
            st.download_button("⬇️ Télécharger mes idées (.txt)",
                               "\n\n".join(f"{x['date']} — {x['texte']}" for x in idees).encode("utf-8"),
                               file_name="kamusona_idees_strategie.txt", key="dl_idees")
            st.caption("Envoie-moi ce fichier quand tu veux qu'on ajoute une idée au robot.")

# =========================== Onglet 6 : Bilan =========================== #
def eur(c) -> str:
    return "—" if c is None else f"{fr(c / 100, 2)} €"


with onglets[5]:
    rapports = rapports_fdj()

    # ----------------------------- 1) Réel : tickets confirmés ----------------------------- #
    section("💶 Mes vrais tickets")
    t = ss.tickets
    if not len(t):
        st.info("Aucun ticket réel pour l'instant. Sous ta grille (onglet ⚽), clique « ✅ J'ai joué ce ticket ».")
    else:
        lignes_b = []
        for _, r in t.iterrows():
            rr = r.to_dict()
            reg = regler_ticket(rr, grille_par_id(rr["grille_id"]), rapports)
            lignes_b.append({"ticket_id": rr["ticket_id"], "date": rr["cree"][:10], "mois": rr["cree"][:7],
                             "grille": rr["grille"], "type": rr["type"],
                             "strategie": STRATEGIES.get(rr["strategie"], {"nom": rr["strategie"]})["nom"],
                             "mise_c": int(rr["mise_c"]), "gain_c": reg["gain_c"], "statut": reg["statut"],
                             "justes": f"{reg['justes']}/{reg['n']}" + ("" if reg["complet"] else f" ({reg['regles']} joués)"),
                             "source": reg["source"]})
        b = pd.DataFrame(lignes_b)
        regles_b = b[b["gain_c"].notna()].copy()
        mises_tot = int(b["mise_c"].sum())
        attente = int(b[b["gain_c"].isna()]["mise_c"].sum())
        mises_r = int(regles_b["mise_c"].sum()) if len(regles_b) else 0
        gains_r = int(regles_b["gain_c"].astype(int).sum()) if len(regles_b) else 0
        net = gains_r - mises_r
        roi = f"{'+' if net >= 0 else ''}{fr(100 * net / mises_r, 1)} %" if mises_r else "—"
        dd = 0
        if len(regles_b):
            regles_b = regles_b.sort_values("date")
            regles_b["net_c"] = regles_b["gain_c"].astype(int) - regles_b["mise_c"]
            cumul, haut = 0, 0
            for v in regles_b["net_c"]:
                cumul += v
                haut = max(haut, cumul)
                dd = max(dd, haut - cumul)
        st.markdown(html_kpis([
            (str(len(b)), "tickets joués", NUIT), (eur(mises_tot), "mises totales", BLEU),
            (eur(gains_r), "gains réglés", VERT), (eur(net), "bilan net (réglés)", VERT if net >= 0 else ROUGE),
            (roi, "ROI (tickets réglés)", ORANGE), (eur(dd), "plus forte baisse", VIOLET),
            (eur(attente), "mises en attente", "#607080"),
        ]), unsafe_allow_html=True)
        if len(regles_b):
            courbe = regles_b.groupby("date")["net_c"].sum().cumsum() / 100
            st.line_chart(courbe.rename("Bilan net cumulé (€)"), height=220)
        st.caption("Le ROI ne compte que les tickets dont le gain est connu. Un gain inconnu n'est jamais compté 0 €.")

        a_regler = b[b["statut"].isin(["à régler", "parfait — gain à confirmer"])]
        if len(a_regler):
            with st.expander(f"✍️ Tickets à régler ({len(a_regler)}) — clique pour ouvrir", expanded=True):
                for _, r in a_regler.iterrows():
                    st.markdown(f"**{r['grille']}** • {r['strategie']} • mise {eur(r['mise_c'])} • {r['justes']} justes")
                    c1, c2, c3 = st.columns([1.2, 1, 1])
                    gain = c1.number_input("Gain reçu (€)", 0.0, 1_000_000.0, 0.0, 0.5, key=f"g_{r['ticket_id']}",
                                           label_visibility="collapsed")
                    if c2.button("💶 Valider le gain", key=f"vg_{r['ticket_id']}"):
                        idx = ss.tickets.index[ss.tickets["ticket_id"] == r["ticket_id"]]
                        ss.tickets.loc[idx, ["gain_c", "gain_source"]] = [str(centimes(gain)), "saisi à la main"]
                        sauver_tickets()
                        st.rerun()
                    if c3.button("❌ Perdu (0 €)", key=f"p_{r['ticket_id']}"):
                        idx = ss.tickets.index[ss.tickets["ticket_id"] == r["ticket_id"]]
                        ss.tickets.loc[idx, ["gain_c", "gain_source"]] = ["0", "perdant (saisi)"]
                        sauver_tickets()
                        st.rerun()

        def tableau(par: str) -> pd.DataFrame:
            if not len(regles_b):
                return pd.DataFrame()
            gtab = regles_b.groupby(par).agg(tickets=("ticket_id", "count"), mises=("mise_c", "sum"),
                                             gains=("gain_c", lambda x: x.astype(int).sum()))
            gtab["net"] = gtab["gains"] - gtab["mises"]
            gtab["ROI %"] = (100 * gtab["net"] / gtab["mises"]).round(1)
            for c in ("mises", "gains", "net"):
                gtab[c] = (gtab[c] / 100).round(2)
            return gtab.reset_index()

        with st.expander("📅 Mensuel — clique pour voir"):
            st.dataframe(tableau("mois"), width="stretch", hide_index=True)
        with st.expander("🎯 Par stratégie — clique pour voir"):
            st.dataframe(tableau("strategie"), width="stretch", hide_index=True)
        with st.expander("🔢 Par type de grille — clique pour voir"):
            st.dataframe(tableau("type"), width="stretch", hide_index=True)
        with st.expander(f"📜 Tous mes tickets ({len(b)}) — clique pour voir"):
            vue = b[["date", "grille", "strategie", "justes", "statut", "mise_c", "gain_c", "source"]].copy()
            vue["mise"] = vue["mise_c"].map(eur)
            vue["gain"] = vue["gain_c"].map(lambda c: eur(None if pd.isna(c) else int(c)))
            st.dataframe(vue.drop(columns=["mise_c", "gain_c"]), width="stretch", hide_index=True)
    st.download_button("⬇️ Télécharger mon historique (.csv)", tickets_csv(ss.tickets).encode("utf-8-sig"),
                       file_name=f"kamusona_smartprono_tickets_{maintenant():%Y%m%d}.csv", mime="text/csv",
                       type="primary", key="dl_bilan")

    # ----------------------------- 2) Simulations du robot ----------------------------- #
    section("🧪 Simulations du robot (pronostics figés avant la clôture)")
    stats = {k: {"justes": 0, "regles": 0, "completes": 0, "parfaites": 0} for k in STRATEGIES}
    brier, top1, n_p = 0.0, 0, 0
    nb_grilles_s = 0
    for g in ss.donnees["grilles"]:
        snap = g.get("snapshot")
        res_g = g.get("resultats")
        if not (snap and res_g and grille_fermee(g)) or len(snap.get("p", [])) != len(g["matchs"]):
            continue
        if not any(res_g):
            continue
        nb_grilles_s += 1
        complet = all(res_g)
        for k in STRATEGIES:
            textes = snap["strategies"][k]["textes"]
            j = sum(1 for i, x in enumerate(res_g) if x and x in textes[i])
            stats[k]["justes"] += j
            stats[k]["regles"] += sum(1 for x in res_g if x)
            if complet:
                stats[k]["completes"] += 1
                stats[k]["parfaites"] += int(j == len(res_g))
        for i, x in enumerate(res_g):
            if not x:
                continue
            p = snap["p"][i]
            y = [1.0 if ISSUES[k] == x else 0.0 for k in range(3)]
            brier += sum((p[k] - y[k]) ** 2 for k in range(3))
            top1 += int(ISSUES[max(range(3), key=lambda k: (p[k], -k))] == x)
            n_p += 1
    if not nb_grilles_s:
        st.info("Pas encore de grille fermée avec des résultats. Les pronostics sont figés automatiquement avant "
                "chaque clôture, puis comparés ici aux vrais résultats.")
    else:
        kp = []
        for k, s_ in STRATEGIES.items():
            d = stats[k]
            taux = 100 * d["justes"] / d["regles"] if d["regles"] else 0
            kp.append((f"{fr(taux, 0)} %", f"{s_['nom']} • matchs justes ({d['regles']})", s_["couleur"]))
            kp.append((f"{d['parfaites']}/{d['completes']}", f"{s_['nom']} • grilles parfaites", s_["couleur"]))
        st.markdown(html_kpis(kp), unsafe_allow_html=True)
        st.markdown(html_kpis([
            (f"{fr(100 * top1 / n_p, 0)} %", f"issue la plus probable juste ({n_p} matchs)", NUIT),
            (fr(brier / n_p, 3), "score de Brier (plus bas = mieux, hasard ≈ 0,667)", BLEU),
        ]), unsafe_allow_html=True)
        if n_p < 30:
            st.caption(f"⚠️ Petit échantillon ({n_p} matchs) : ces chiffres peuvent beaucoup varier.")
        st.caption("Simulations = ce que le robot avait figé avant chaque clôture. Ce n'est pas de l'argent réel "
                   "et un bon taux passé ne garantit pas les résultats futurs.")

    if len(ss.historique):
        with st.expander("🗄️ Ancien historique V1 (non vérifiable) — clique pour voir"):
            st.caption("Enregistré sans pronostic figé avant les matchs : conservé pour mémoire, exclu des mesures.")
            st.dataframe(ss.historique, width="stretch", hide_index=True)

st.markdown(f'<div class="foot">© 2026 {SIGNATURE} — Tous droits réservés.</div>', unsafe_allow_html=True)
