"""Récupère la dernière version du code de chaque groupe (lecture seule), sans garder d'identifiants.
Usage : TOKEN=... python3 fetch.py <groupes.json> <dossier_sources>"""
import json, os, shutil, subprocess, sys
cfg = json.load(open(sys.argv[1], encoding="utf-8")); dst = sys.argv[2]
tok = os.environ.get("TOKEN", "")
os.makedirs(dst, exist_ok=True)
for g in cfg["groupes"]:
    d = os.path.join(dst, g)
    url = f"https://x-access-token:{tok}@github.com/{cfg['organisation']}/{g}.git" if tok else f"https://github.com/{cfg['organisation']}/{g}.git"
    r = subprocess.run(["git", "clone", "--depth", "1", "-q", url, d], capture_output=True, text=True)
    if r.returncode != 0:
        print(g, ": dépôt inaccessible ou vide"); os.makedirs(d, exist_ok=True); open(os.path.join(d, ".inaccessible"), "w").close(); continue
    sha = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    shutil.rmtree(os.path.join(d, ".git"))          # plus aucune trace du jeton
    open(os.path.join(d, ".sha"), "w").write(sha)
    print(g, ":", sha[:7])
