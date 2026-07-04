#!/usr/bin/env python3
"""
Client veraPDF REST — valide un PDF contre un profil PDF/A et imprime les findings.

Pipeline d'invocation :
    PDF → POST /api/validate/{profile} → JSON report → parsing humain

Le service est supposé tourner localement via `docker compose up -d` dans ce
dossier (cf. docker-compose.yml). Par défaut on tape sur http://localhost:8080.

Usage (depuis src/) :
    python -m test.pdf_build.verify <pdf>                  # défaut profil 2b
    python -m test.pdf_build.verify <pdf> --profile 2u
    python -m test.pdf_build.verify <pdf> --raw            # dump JSON brut
"""
import argparse
import json
import sys
from pathlib import Path

import requests


VERAPDF_URL = "http://localhost:8080"
DEFAULT_PROFILE = "2b"

# Chaînes qui ne doivent JAMAIS apparaître dans les octets bruts d'un PDF
# de prod (même en orphelin sous un byte range signé). Fuite = bug dans le
# pipeline ou régression d'un upgrade de lib (cf. VENDOR hack dans
# tsa_prototype.py qui peut re-casser si pyHanko refactore son module metadata).
FORBIDDEN_BINARY_PATTERNS = (
    b"Ghostscript",
    b"GPL Ghost",
    b"Artifex",
    b"WeasyPrint",
    b"pyHanko",
    b"pikepdf",
    b"fontTools",
    b"MuPDF",
)

# Profils utiles — ids tels qu'acceptés par /api/validate/{id}.
# Liste complète : GET /api/profiles/ids sur l'instance.
PROFILES_HINT = {
    "1a": "PDF/A-1a (accessible)",
    "1b": "PDF/A-1b (basic)",
    "2a": "PDF/A-2a (accessible)",
    "2b": "PDF/A-2b (basic) — cible VATSeal",
    "2u": "PDF/A-2u (unicode)",
    "3a": "PDF/A-3a",
    "3b": "PDF/A-3b",
    "3u": "PDF/A-3u (embed fichiers arbitraires)",
    "4":  "PDF/A-4",
    "ua1": "PDF/UA-1 (accessibilité)",
}


def scan_binary_leaks(
    pdf_path: Path,
    patterns: tuple[bytes, ...] = FORBIDDEN_BINARY_PATTERNS,
) -> dict[bytes, int]:
    """Scanne les octets bruts du PDF pour chaque pattern interdit.

    Retourne un dict {pattern: count} limité aux patterns effectivement
    trouvés (count > 0). Un résultat vide = PDF clean.

    Pourquoi pas juste lire /Info : les viewers lisent /Info mais les bytes
    de révisions PDF antérieures (incremental update, signature PAdES) ne
    peuvent pas être réécrits sans casser la signature. Un scan binaire est
    le seul moyen de détecter ce qui reste en orphelin dans le byte range
    signé.
    """
    data = pdf_path.read_bytes()
    return {p: data.count(p) for p in patterns if data.count(p) > 0}


def validate(pdf_path: Path, profile: str, base_url: str) -> dict:
    """POST le PDF vers veraPDF REST et retourne le JSON de validation.

    Lève requests.HTTPError si le service répond en 4xx/5xx — typiquement
    503 si veraPDF n'est pas encore prêt (start_period du healthcheck non
    écoulé), 400 si le profil est inconnu, 415 si le fichier n'est pas un PDF.
    """
    url = f"{base_url}/api/validate/{profile}"
    with open(pdf_path, "rb") as f:
        resp = requests.post(
            url,
            files={"file": (pdf_path.name, f, "application/pdf")},
            timeout=120,
        )
    resp.raise_for_status()
    return resp.json()


def summarize(report: dict) -> int:
    """Imprime un résumé humain et retourne 0 si conforme, 1 sinon.

    Structure veraPDF REST 1.28 :
        report.jobs[0].validationResult = [  # liste : 1 item par profil évalué
            {"details": {"passedRules", "failedRules", "passedChecks",
                         "failedChecks", "ruleSummaries": [...]},
             "profileDetails": {"name": "..."}, "compliant": bool, ...},
        ]
        Chaque ruleSummary : {clause, testNumber, description, failedChecks, ...}
    """
    jobs = report.get("report", {}).get("jobs") or []
    if not jobs:
        print("aucun job de validation dans le rapport", file=sys.stderr)
        return 2

    job = jobs[0]
    results = job.get("validationResult") or []
    if not results:
        print("aucun validationResult (profil inconnu ou fichier non-PDF ?)",
              file=sys.stderr)
        return 2

    vr = results[0]
    compliant = vr.get("compliant")
    profile = vr.get("profileName") or "?"
    details = vr.get("details", {})
    passed_rules = details.get("passedRules", "?")
    failed_rules = details.get("failedRules", "?")
    passed_checks = details.get("passedChecks", "?")
    failed_checks = details.get("failedChecks", "?")
    failures = [r for r in details.get("ruleSummaries", []) if r.get("failedChecks", 0) > 0]

    print(f"Profil      : {profile}")
    print(f"Conforme    : {compliant}")
    print(f"Rules       : {passed_rules} OK / {failed_rules} KO")
    print(f"Checks      : {passed_checks} OK / {failed_checks} KO")

    if not failures:
        print("\n✓ aucun finding")
        return 0 if compliant else 1

    print(f"\n{len(failures)} règle(s) en échec :\n")
    for i, rule in enumerate(failures, 1):
        clause = rule.get("clause") or "?"
        test_n = rule.get("testNumber") or "?"
        desc = (rule.get("description") or "").strip().replace("\n", " ")
        n_failed = rule.get("failedChecks", 0)
        print(f"  [{i}] clause {clause} test {test_n}  ({n_failed} checks KO)")
        print(f"      {desc[:220]}")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("pdf", help="chemin du PDF à valider")
    parser.add_argument(
        "--profile",
        default=DEFAULT_PROFILE,
        help=f"profil veraPDF (défaut: {DEFAULT_PROFILE}). "
             f"Exemples : {', '.join(PROFILES_HINT.keys())}",
    )
    parser.add_argument(
        "--url",
        default=VERAPDF_URL,
        help=f"URL du service veraPDF REST (défaut: {VERAPDF_URL})",
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="affiche le JSON brut au lieu du résumé humain",
    )
    args = parser.parse_args()

    pdf = Path(args.pdf).resolve()
    if not pdf.is_file():
        print(f"erreur : {pdf} introuvable", file=sys.stderr)
        return 2

    print(f"validation : {pdf.name} contre profil {args.profile}")
    try:
        report = validate(pdf, args.profile, args.url)
    except requests.ConnectionError:
        print(
            f"erreur : veraPDF injoignable sur {args.url}. "
            "Lance `docker compose up -d` dans src/test/pdf_build/.",
            file=sys.stderr,
        )
        return 2
    except requests.HTTPError as e:
        print(f"erreur HTTP : {e.response.status_code} {e.response.text[:200]}",
              file=sys.stderr)
        return 2

    if args.raw:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    rc = summarize(report)

    # Binary leak scan : pas dans le JSON veraPDF, on le fait en local.
    # Fail hard sur fuite, qu'elle soit isolée ou combinée à un finding PDF/A.
    leaks = scan_binary_leaks(pdf)
    print()
    if leaks:
        print("✗ fuite binaire détectée :")
        for pattern, count in leaks.items():
            print(f"    {pattern.decode():14} : {count} occurrence(s)")
        return max(rc, 1)
    print("✓ scan binaire clean (aucun pattern interdit)")
    return rc


if __name__ == "__main__":
    sys.exit(main())
