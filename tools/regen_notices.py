#!/usr/bin/env python3
"""
Régénère NOTICES.md au root du repo à partir du venv actuel.

Logique :
    1. Lit les deps runtime depuis `src/pyproject.toml` (clé `dependencies`
       + extra `pdf`). C'est la source de vérité de "ce qui ship en prod".
    2. Résout la clôture transitive via pipdeptree (ex: weasyprint tire
       cssselect2, cffi, etc. — tous partie du runtime).
    3. Tout ce qui est installé en plus = dev / tooling.
    4. Appelle `pip-licenses` deux fois (une par groupe) pour produire une
       page NOTICES.md en deux sections clairement séparées.

Objectif : le script est idempotent, se re-run à chaque release, et la
classification runtime/dev bouge **automatiquement** quand le pyproject.toml
évolue (pas de liste hardcodée dans un bash à maintenir à la main).

Usage (depuis la racine vatseal-app/) :
    python -m tools.regen_notices

Prérequis (installés via `pip install -e .[dev]`) :
    - pipdeptree : résolution des dépendances transitives
    - pip-licenses : génération des tableaux + textes de licences

Sortie : écrase `NOTICES.md` à la racine du repo.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = ROOT / "src" / "pyproject.toml"
NOTICES = ROOT / "NOTICES.md"


# Nom canonique pipdeptree pour un package donné = lower + `_` → `-`.
# On normalise explicitement pour que le matching depuis pyproject.toml marche
# même si l'utilisateur écrit `python-dotenv` vs `python_dotenv`, etc.
def _canon(name: str) -> str:
    return name.lower().replace("_", "-")


def parse_runtime_roots(pyproject_path: Path) -> list[str]:
    """Extrait les deps runtime racines (core + extra pdf) du pyproject.toml.

    Nettoie au passage :
      - les markers d'extras type `psycopg[binary]` → `psycopg`
      - les pins de version `foo>=1.2` → `foo`
    """
    data = tomllib.loads(pyproject_path.read_text())
    deps = list(data["project"].get("dependencies", []))
    deps.extend(data["project"].get("optional-dependencies", {}).get("pdf", []))

    out: set[str] = set()
    for spec in deps:
        name = spec
        for sep in ("[", ">=", "<=", "==", ">", "<", "~", ";", " "):
            name = name.split(sep)[0]
        out.add(_canon(name.strip()))
    return sorted(out)


def load_pipdeptree() -> dict[str, dict]:
    """Retourne l'arbre installé keyé par nom canonique."""
    raw = subprocess.check_output(["pipdeptree", "--json"])
    tree = json.loads(raw)
    return {pkg["package"]["key"]: pkg for pkg in tree}


def resolve_closure(roots: list[str], tree: dict[str, dict]) -> set[str]:
    """Clôture transitive : pour chaque root, descend récursivement les deps
    listées par pipdeptree. Silencieux si un root n'est pas installé (cas
    normal quand le venv n'a pas encore `pip install -e .[pdf]`)."""
    closure: set[str] = set()

    def walk(name: str) -> None:
        key = _canon(name)
        if key in closure or key not in tree:
            return
        closure.add(key)
        for dep in tree[key].get("dependencies", []):
            walk(dep["key"])

    for r in roots:
        walk(r)
    return closure


def pl_markdown_table(packages: list[str]) -> str:
    """Tableau résumé via pip-licenses. Retourne une section vide formatée
    si aucun package (évite une markdown invalide)."""
    if not packages:
        return "_(aucun package dans cette section)_\n"
    return subprocess.check_output([
        "pip-licenses",
        "--packages", *packages,
        "--format=markdown",
        "--with-urls",
    ]).decode()


def pl_full_texts(packages: list[str]) -> str:
    """Textes complets des licences via pip-licenses plain-vertical."""
    if not packages:
        return "_(aucun package dans cette section)_\n"
    # `--with-license-file` émet un warning sur stderr suggérant --format=json,
    # acceptable — on capture stdout uniquement.
    return subprocess.check_output([
        "pip-licenses",
        "--packages", *packages,
        "--format=plain-vertical",
        "--with-urls",
        "--with-license-file",
    ]).decode()


HEADER_TMPL = """\
# NOTICES — open-source dependencies

VATSeal embarque les dépendances Python listées ci-dessous.

**Fichier régénéré automatiquement** par `python -m tools.regen_notices` —
ne pas éditer à la main. Régénéré le **{date}** depuis le venv actuel.

Deux sections :

- **Runtime** : libs utilisées par le service de production (pipeline
  PDF/A-2b + app Flask + signature PAdES). Listes résolues depuis
  `src/pyproject.toml` (`dependencies` + `optional-dependencies.pdf`) via
  clôture transitive.
- **Dev / tooling** : outils de développement installés dans le venv local.
  Jamais déployés en prod.

Aucune de ces licences n'impose d'obligation côté SaaS pur (pas de
distribution de binaire au client). Ce fichier existe pour la due diligence
investisseur/acheteur et par courtoisie envers les mainteneurs upstream.
Cf. la section « Analyse des licences » dans
[src/test/pdf_build/README.md](src/test/pdf_build/README.md) pour le raisonnement.

Note : `pip-licenses` auto-ignore ses propres packages (`pip`, `pip-licenses`,
`prettytable`, `wcwidth`) — intentionnel, c'est du meta-tooling qui génère
ce NOTICES, pas une dépendance du produit.

---
"""


def build_notices(runtime_pkgs: list[str], dev_pkgs: list[str]) -> str:
    """Assemble le markdown complet. Sections ordonnées, résumé avant texte
    complet dans chaque section pour qu'un relecteur rapide ait tout en tête
    du fichier et décide s'il a besoin d'aller chercher le texte de licence."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    parts = [HEADER_TMPL.format(date=today)]

    parts.append("\n## 1. Runtime dependencies\n")
    parts.append(
        f"\nRésolu depuis `src/pyproject.toml` : **{len(runtime_pkgs)} packages** "
        "dans la clôture transitive (roots + deps de deps).\n"
    )
    parts.append("\n### Résumé\n\n")
    parts.append(pl_markdown_table(runtime_pkgs))
    parts.append("\n### Textes de licence complets\n\n")
    parts.append(pl_full_texts(runtime_pkgs))

    parts.append("\n---\n")
    parts.append("\n## 2. Dev / tooling dependencies\n")
    parts.append(
        f"\nInstallés dans le venv de dev, hors clôture runtime : "
        f"**{len(dev_pkgs)} package(s)**. Jamais déployés en prod.\n"
    )
    parts.append("\n### Résumé\n\n")
    parts.append(pl_markdown_table(dev_pkgs))
    parts.append("\n### Textes de licence complets\n\n")
    parts.append(pl_full_texts(dev_pkgs))

    return "".join(parts)


def main() -> int:
    if not PYPROJECT.is_file():
        print(f"erreur : {PYPROJECT} introuvable", file=sys.stderr)
        return 2

    roots = parse_runtime_roots(PYPROJECT)
    print(f"[1/4] runtime roots depuis pyproject.toml : {len(roots)} packages")

    tree = load_pipdeptree()
    print(f"[2/4] pipdeptree : {len(tree)} packages installés au total")

    runtime = resolve_closure(roots, tree)
    dev = set(tree.keys()) - runtime
    print(f"[3/4] split : runtime={len(runtime)} / dev={len(dev)}")
    missing = set(roots) - runtime
    if missing:
        print(f"       ⚠ roots non installés (ignorés) : {sorted(missing)}")

    content = build_notices(sorted(runtime), sorted(dev))
    NOTICES.write_text(content)
    print(f"[4/4] écrit : {NOTICES} ({len(content):,} bytes, "
          f"{content.count(chr(10))} lignes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
