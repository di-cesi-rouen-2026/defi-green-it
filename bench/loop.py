"""Surveillance continue : toutes les 30 secondes, regarde si un groupe a poussé une nouvelle version.
Si oui, la récupère, la mesure (avec bench.py, contre la version de départ dans la même manche) et publie.
Publie aussi un « signe de vie » toutes les 5 minutes, pour que la page sache que la surveillance tourne.

Usage : TOKEN=... GH_TOKEN=... REPO=owner/defi-green-it python3 loop.py <groupes.json> <site_dir> <minutes>
"""
import datetime, json, os, shutil, subprocess, sys, tempfile, time

CFG, SITE, MINUTES = sys.argv[1], sys.argv[2], float(sys.argv[3])
HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(CFG, encoding="utf-8"))
TOKEN, GH_TOKEN, REPO = os.environ.get("TOKEN", ""), os.environ.get("GH_TOKEN", ""), os.environ.get("REPO", "")
DATA = os.path.join(SITE, "data.json")
POLL, HEARTBEAT = 30, 300


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def url(g):
    auth = f"x-access-token:{TOKEN}@" if TOKEN else ""
    return f"https://{auth}github.com/{cfg['organisation']}/{g}.git"


def head(g):
    r = subprocess.run(["git", "ls-remote", url(g), "HEAD"], capture_output=True, text=True, timeout=60)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.strip() else None


def last_sha(g):
    try:
        h = json.load(open(DATA, encoding="utf-8"))["groupes"][g]["historique"]
        return h[-1].get("sha", "") if h else ""
    except Exception:
        return ""


def publish(msg):
    if not REPO or not GH_TOKEN:
        print("(publication sautée : pas de jeton)"); return
    d = tempfile.mkdtemp(prefix="pub_")
    for f in ("index.html", "data.json"):
        shutil.copy(os.path.join(SITE, f), d)
    cmds = [["git", "init", "-q", "-b", "gh-pages"], ["git", "add", "index.html", "data.json"],
            ["git", "-c", "user.name=classement", "-c", "user.email=classement@users.noreply.github.com", "commit", "-q", "-m", msg],
            ["git", "push", "-q", "-f", f"https://x-access-token:{GH_TOKEN}@github.com/{REPO}.git", "gh-pages"]]
    for c in cmds:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True)
        if r.returncode != 0:
            print("Publication en échec :", c[1], r.stderr.replace(GH_TOKEN, "***")[-300:]); break
    shutil.rmtree(d, ignore_errors=True)


def mark_alive():
    try:
        data = json.load(open(DATA, encoding="utf-8"))
    except Exception:
        data = {"groupes": {}, "manches": []}
    data["veille"] = now()
    tmp = DATA + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, DATA)


end = time.time() + MINUTES * 60
last_beat = 0
first = True
while time.time() < end:
    changed = []
    for g in cfg["groupes"]:
        try:
            sha = head(g)
        except Exception:
            sha = None
        if sha is None:
            if first:
                changed.append(g)          # au premier tour, signale le dépôt illisible
            continue
        if sha[:7] != last_sha(g):
            changed.append(g)
    if changed:
        print(now(), "à mesurer :", ", ".join(changed), flush=True)
        src = tempfile.mkdtemp(prefix="src_")
        sub = dict(cfg, groupes=changed)
        sub_cfg = os.path.join(src, "_cfg.json"); json.dump(sub, open(sub_cfg, "w"))
        subprocess.run([sys.executable, os.path.join(HERE, "fetch.py"), sub_cfg, os.path.join(src, "g")], env=os.environ)
        r = subprocess.run([sys.executable, os.path.join(HERE, "bench.py"), os.path.join(src, "g"), DATA] + sys.argv[4:])
        shutil.rmtree(src, ignore_errors=True)
        mark_alive(); publish("Mesure " + ", ".join(changed)); last_beat = time.time()
    elif time.time() - last_beat > HEARTBEAT:
        mark_alive(); publish("Veille"); last_beat = time.time()
    first = False
    time.sleep(POLL)
mark_alive(); publish("Veille")
