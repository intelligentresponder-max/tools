#!/usr/bin/env python3
"""Rundflug: prüft lokale Kopien von Git-Repos, nur lesend. Nur Python-Standard.
Gibt Geheimnisse nie aus, nur Datei, Zeile und Art."""
import argparse
import datetime
import json
import posixpath
import re
import subprocess
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

STUFEN = ["kritisch", "hoch", "mittel", "niedrig", "info"]
GEHEIM = {
    "Stripe-Schlüssel": r"\b(?:sk|rk)_(?:live|test)_[0-9A-Za-z]{16,}",
    "Stripe-Webhook": r"\bwhsec_[0-9A-Za-z]{16,}",
    "GitHub-Token": r"\b(?:ghp|gho|ghs)_[0-9A-Za-z]{30,}|github_pat_\w{40,}",
    "KI-Schlüssel": r"\bsk-(?:ant-|proj-)?[\w-]{30,}",
    "Telegram-Bot": r"\b\d{8,10}:AA[\w-]{32,}",
    "Privater Schlüssel": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Passwort im Code": r"(?i)\b(?:passwor[dt]|passwd|api_?key|secret|token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s<>{}$]{6,}[\"']",
}
GOOGLE = r"\bAIza[\w-]{35}"
HARMLOS = re.compile(r"(?i)example|beispiel|your|dein|xxx|changeme|placeholder|process\.env|getenv")
PLATZ = re.compile(r"\[(?:#?\w[\w\-/ äöüÄÖÜß,.]{2,45})\](?!\()|\bMusterstra(?:ß|ss)e\b|\bPlatzhalter\b", re.I)
RECHT = re.compile(r"(?i)impressum|datenschutz|kontakt|imprint|privacy")
ARCHIV = re.compile(r"(?i)(^|/)(archiv|archive|backup)(/|$)")
NICHT = ["Aussehen am Handy", "Formulare", "Bezahlwege", "externe Links", "Inhalt von PDFs und Bildern",
         "ältere Stände im Git-Verlauf", "Datenbankregeln", "Rechtsfragen"]


def git(ordner, *a):
    r = subprocess.run(["git", "-C", str(ordner), *a], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip() if r.returncode == 0 else None


def abruf(url, daten=False):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "repo-rundflug"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return (r.status, json.load(r)) if daten else r.status
    except urllib.error.HTTPError as e:
        return (e.code, {}) if daten else e.code
    except (OSError, ValueError):
        return (None, {}) if daten else None


class Seite(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.leer, self.h1, self.ohne_alt = [], [], 0, 0
        self.titel, self.im_titel = "", False
        self.beschreibung = self.noindex = self.weiter = self.recht = False

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        zeile = self.getpos()[0]
        if tag == "title":
            self.im_titel = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "img":
            self.ohne_alt += "alt" not in a
            self.links.append((a.get("src", ""), zeile))
        elif tag == "a" and "href" in a:
            ziel = a["href"].strip()
            if RECHT.search(ziel) and not re.search("(?i)kontakt", ziel):
                self.recht = True
            if ziel in ("", "#"):
                if not any(k.startswith("on") or k.startswith("data-") or k in ("id", "role") for k in a):
                    self.leer.append(zeile)
            else:
                self.links.append((ziel, zeile))
        elif tag in ("link", "script") and a.get("rel") != "canonical":
            self.links.append((a.get("href") or a.get("src") or "", zeile))
        elif tag == "meta":
            name = a.get("name", "").lower()
            self.beschreibung |= name == "description" and bool(a.get("content"))
            self.noindex |= name == "robots" and "noindex" in a.get("content", "").lower()
            self.weiter |= a.get("http-equiv", "").lower() == "refresh"

    def handle_endtag(self, tag):
        if tag == "title":
            self.im_titel = False

    def handle_data(self, d):
        if self.im_titel:
            self.titel += d


def ziel_fehlt(link, datei, dateien, ordner, repo, pages):
    u = urlparse(link)
    if u.scheme or u.netloc or not u.path or re.search(r"[{}$%+]|^#", u.path.replace("%20", "")):
        return False
    weg = unquote(u.path)
    if weg.startswith("/"):
        if not pages:
            return False  # eigener Server, Pfad von hier aus nicht prüfbar
        if not weg.startswith(f"/{repo}/") and weg != f"/{repo}":
            return True  # auf GitHub Pages zeigt das neben das Projekt
        weg = weg[len(repo) + 2:]
    else:
        weg = posixpath.normpath(posixpath.join(posixpath.dirname(datei), weg))
    weg = weg.strip("/")
    return not (weg in ("", ".") or weg in dateien or weg in ordner or weg + ".html" in dateien)


def pruefen(ordner, konto, netz):
    url = git(ordner, "remote", "get-url", "origin") or ""
    m = re.search(r"[/:]([^/:]+)/([^/]+?)(?:\.git)?/?$", url)
    besitzer, name = m.groups() if m else ("", Path(ordner).resolve().name)
    r = {"repo": name, "besitzer": besitzer, "sichtbarkeit": "unbekannt", "online": None, "seite": None,
         "nicht_anfassen": bool(konto and besitzer.lower() != konto.lower()), "befunde": [], "nicht_geprueft": list(NICHT)}

    def neu(stufe, art, text, datei="", zeile=0, schritt=""):
        r["befunde"].append({"stufe": stufe, "art": art, "text": text, "datei": datei, "zeile": zeile, "naechster_schritt": schritt})

    liste = git(ordner, "ls-files", "-z")
    if liste is None:
        neu("hoch", "Technik", "kein lesbares Git-Repo")
        return r
    dateien = {f for f in liste.split("\0") if f}
    verz = {str(p) for f in dateien for p in map(posixpath.dirname, [f]) if p}
    verz |= {"/".join(v.split("/")[:i]) for v in list(verz) for i in range(1, v.count("/") + 1)}
    r["dateien"] = len(dateien)
    if netz and besitzer:
        code, info = abruf(f"https://api.github.com/repos/{besitzer}/{name}", daten=True)
        # 404 heißt ohne Anmeldung: privat oder gelöscht
        r["sichtbarkeit"] = "privat" if code == 404 or info.get("private") else "öffentlich" if code == 200 else "unbekannt"
        name = r["repo"] = info.get("name", name)  # richtige Groß- und Kleinschreibung
        if "index.html" in dateien and r["sichtbarkeit"] != "privat":
            r["seite"] = f"https://{besitzer}.github.io/{name}/"
            code = abruf(r["seite"])
            r["online"] = None if code is None else code == 200
    else:
        r["nicht_geprueft"] += ["Sichtbarkeit", "ob die Seite online ist"]
    offen, privat = r["sichtbarkeit"] != "privat", r["sichtbarkeit"] == "privat"
    recht = False
    for f in sorted(dateien):
        p, alt = Path(ordner) / f, bool(ARCHIV.search(f))
        if offen and re.search(r"(?i)(^|/)\.env($|\.(?!example|sample))|\.(pem|p12|key|sqlite|db)$", f):
            neu("kritisch", "Sicherheit", "vertrauliche Datei liegt im Repo", f, 0, "Inhalt als bekannt behandeln und Schlüssel wechseln")
        if offen and re.search(r"(?i)\.(bak|old|orig)$", f):
            neu("niedrig", "Technik", "Sicherungskopie liegt öffentlich", f)
        if not p.is_file() or p.stat().st_size > 3_000_000:
            continue
        try:
            s = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for art, x in GEHEIM.items():
            for t in re.finditer(x, s):
                if not HARMLOS.search(t.group(0)):
                    neu("mittel" if privat else "kritisch", "Sicherheit", art, f, s.count("\n", 0, t.start()) + 1,
                        "wechseln; der alte Wert bleibt im Verlauf sichtbar")
        for t in re.finditer(GOOGLE, s):
            neu("info", "Sicherheit", "Google-Schlüssel, bei Firebase normal", f, s.count("\n", 0, t.start()) + 1, "Datenbankregeln prüfen")
        if p.suffix.lower() not in (".html", ".htm") or re.match(r"google[0-9a-f]+\.html$", p.name):
            continue
        h = Seite()
        h.feed(s)
        recht |= h.recht or bool(re.search(r"(?i)impressum", p.name))
        if RECHT.search(p.name):
            text = re.sub(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->", lambda t: "\n" * t.group(0).count("\n"), s, flags=re.S | re.I)
            text = re.sub(r"<[^>]+>", lambda t: "\n" * t.group(0).count("\n"), text)
            z = [text.count("\n", 0, t.start()) + 1 for t in PLATZ.finditer(text)]
            if z:
                neu("info" if alt or privat else "hoch", "Rechtstext", f"{len(z)} Platzhalter", f, z[0], "echte Angaben eintragen")
        tot = sorted({(l, n) for l, n in h.links if ziel_fehlt(l, f, dateien, verz, name, bool(r["online"]))}, key=lambda t: t[1])
        if tot:
            neu("info" if alt else "mittel", "Links", f"{len(tot)} tote Links, z. B. {tot[0][0]}", f, tot[0][1])
        if alt or h.weiter:
            continue
        if h.leer:
            neu("niedrig", "Links", f"{len(h.leer)} leere Links", f, h.leer[0])
        if not h.noindex:
            fehlt = [t for t, weg in (("Titel", not h.titel.strip()), ("Google-Beschreibung", not h.beschreibung),
                                      ("genau eine Hauptüberschrift", h.h1 != 1), ("Bildbeschreibung", h.ohne_alt)) if weg]
            if fehlt:
                neu("niedrig", "Google", "fehlt: " + ", ".join(fehlt), f)
    if r["online"] and not recht:
        neu("mittel", "Rechtstext", "kein Impressum-Link gefunden", "", 0, "klären lassen, ob eines nötig ist")
    r["befunde"].sort(key=lambda b: (STUFEN.index(b["stufe"]), b["datei"], b["zeile"]))
    return r


def schluessel(repo, b):
    return "|".join((repo, b["stufe"], b["art"], b["datei"], b["text"]))


def bericht(daten, vorher):
    jetzt = {schluessel(r["repo"], b) for r in daten for b in r["befunde"]}
    z = [f"# Rundflug {datetime.date.today():%d.%m.%Y}", "", "Privat. Nicht in ein öffentliches Repo legen.", ""]
    if vorher is not None:
        repos = {r["repo"] for r in daten}
        frueher = {schluessel(r["repo"], b) for r in vorher if r["repo"] in repos for b in r["befunde"]}
        z += [f"Seit dem letzten Lauf: {len(jetzt - frueher)} neu, {len(frueher - jetzt)} erledigt.", ""]
        z += [f"- NEU: {k.replace('|', ' · ')}" for k in sorted(jetzt - frueher)] + [f"- ERLEDIGT: {k.replace('|', ' · ')}" for k in sorted(frueher - jetzt)] + [""]
    for stufe in STUFEN:
        treffer = [(r, b) for r in daten for b in r["befunde"] if b["stufe"] == stufe]
        if treffer:
            z += [f"## {stufe.capitalize()} ({len(treffer)})", ""]
            for r, b in treffer:
                ort = b["datei"] + (f", Zeile {b['zeile']}" if b["zeile"] else "")
                z.append(f"- **{r['repo']}**: {b['text']}" + (f" (`{ort}`)" if ort else "") + (f". {b['naechster_schritt']}" if b["naechster_schritt"] else ""))
            z.append("")
    z += ["## Nicht geprüft", ""] + [f"- {n}" for n in sorted({n for r in daten for n in r["nicht_geprueft"]})]
    return "\n".join(z) + "\n"


def main():
    for kanal in (sys.stdout, sys.stderr):
        kanal.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repos", nargs="+", help="Ordner der lokalen Repos")
    p.add_argument("--ziel", required=True, help="Ordner für den Bericht, außerhalb jedes Repos")
    p.add_argument("--konto", default="", help="eigenes GitHub-Konto; Repos anderer werden als nicht anfassen markiert")
    p.add_argument("--ohne-netz", action="store_true")
    a = p.parse_args()
    ziel = Path(a.ziel).resolve()
    ort = next(q for q in (ziel, *ziel.parents) if q.exists())
    if git(ort, "rev-parse", "--show-toplevel"):
        sys.exit("FEHLER: Der Zielordner liegt in einem Git-Repo. Der Bericht nennt Schwachstellen, bitte einen anderen Ordner nehmen.")
    ziel.mkdir(parents=True, exist_ok=True)
    datei = ziel / "rundflug.json"
    vorher = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else None
    daten = []
    for ordner in a.repos:
        r = pruefen(ordner, a.konto, not a.ohne_netz)
        daten.append(r)
        zahl = [sum(b["stufe"] == s for b in r["befunde"]) for s in STUFEN]
        print(f"{r['repo']}: {r['sichtbarkeit']}, online={r['online']}, " + ", ".join(f"{n} {s}" for n, s in zip(zahl, STUFEN) if n))
    (ziel / "rundflug.md").write_text(bericht(daten, vorher), encoding="utf-8")
    datei.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Bericht: {ziel / 'rundflug.md'}")


if __name__ == "__main__":
    main()
