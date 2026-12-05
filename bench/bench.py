"""Défi Green IT · une manche de mesure.

Pour chaque groupe (dossier sources/<id>/Defi) et pour la version de départ (bench/depart) :
compile dans un conteneur sans réseau, lance 3 fois sur un fichier tiré au hasard, vérifie les 4 résultats,
garde le temps médian. Le score d'un groupe = temps du départ / temps du groupe, mesurés dans la même manche.
Met à jour site/data.json (historique conservé) sans jamais effacer les anciens scores.

Usage : python3 bench.py <dossier_sources> <data.json> [--lignes N]
"""
import json, os, random, re, shutil, statistics, subprocess, sys, tempfile, time, datetime

SRC, DATA = sys.argv[1], sys.argv[2]
N = int(sys.argv[sys.argv.index("--lignes") + 1]) if "--lignes" in sys.argv else 30000
HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE = os.environ.get("DEFI_IMAGE", "mcr.microsoft.com/dotnet/sdk:10.0")
RUNS, TIMEOUT_RUN, TIMEOUT_BUILD = 3, int(os.environ.get("DEFI_TIMEOUT", "60")), 240
HIST = 60  # mesures gardées par groupe


def log(*a):
    print(*a, flush=True)


def docker(args, timeout):
    try:
        p = subprocess.run(["docker", "run", "--rm", "--network", "none", "--memory", "2g", "--cpus", "1",
                            "--pids-limit", "256", "-e", "DOTNET_CLI_TELEMETRY_OPTOUT=1", "-e", "DOTNET_NOLOGO=1",
                            "-e", "DOTNET_CLI_HOME=/tmp", "-e", "NUGET_PACKAGES=/tmp/nuget"] + args,
                           capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return None, "", "délai dépassé"


def build(src_dir, out_dir):
    work = tempfile.mkdtemp(prefix="src_")
    shutil.copytree(src_dir, work, dirs_exist_ok=True)
    for junk in ("bin", "obj"):
        shutil.rmtree(os.path.join(work, junk), ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    os.chmod(work, 0o777); os.chmod(out_dir, 0o777)
    rc, out, err = docker(["-v", f"{work}:/src", "-v", f"{out_dir}:/out", IMAGE,
                           "dotnet", "build", "/src/Defi.csproj", "-c", "Release", "-o", "/out", "-nologo", "-v", "q"],
                          TIMEOUT_BUILD)
    shutil.rmtree(work, ignore_errors=True)
    ok = rc == 0 and os.path.exists(os.path.join(out_dir, "Defi.dll"))
    return ok, (out + err)[-1500:]


def run_once(out_dir, data_dir):
    script = ('echo "@@T0 $(date +%s%N)"; timeout ' + str(TIMEOUT_RUN) +
              ' dotnet /app/Defi.dll /data/releves.csv; echo "@@RC $?"; echo "@@T1 $(date +%s%N)"')
    rc, out, err = docker(["-v", f"{out_dir}:/app:ro", "-v", f"{data_dir}:/data:ro", IMAGE, "sh", "-c", script],
                          TIMEOUT_RUN + 60)
    if rc is None:
        return None, "", "trop long"
    lines = out.strip().split("\n")
    m0 = re.fullmatch(r"@@T0 (\d+)", lines[0]) if lines else None
    m1 = re.fullmatch(r"@@T1 (\d+)", lines[-1]) if lines else None
    mrc = re.fullmatch(r"@@RC (\d+)", lines[-2]) if len(lines) > 1 else None
    if not (m0 and m1 and mrc):
        return None, "", "sortie illisible"
    if mrc.group(1) == "124":
        return None, "", "trop long"
    if mrc.group(1) != "0":
        return None, "\n".join(lines[1:-2]), "plantage : " + (err.strip().splitlines() or ["?"])[-1][:200]
    return (int(m1.group(1)) - int(m0.group(1))) / 1e9, "\n".join(lines[1:-2]), ""


def check(output, att):
    got = {}
    for l in output.strip().splitlines():
        if "=" in l:
            k, v = l.split("=", 1); got[k.strip()] = v.strip()
    try:
        if int(got.get("releves", "-1")) != att["releves"]:
            return "nombre de relevés faux"
        if got.get("max", "").replace(",", ".") != att["max"]:
            return "maximum faux"
        if abs(float(got.get("energie_kwh", "nan").replace(",", ".")) - att["energie_kwh"]) > 0.0015:
            return "énergie fausse"
        if abs(float(got.get("moyenne_w", "nan").replace(",", ".")) - att["moyenne_w"]) > 0.051:
            return "moyenne fausse"
    except ValueError:
        return "affichage illisible"
    return ""


def measure(out_dir, data_dir, att):
    times = []
    for _ in range(RUNS):
        t, output, err = run_once(out_dir, data_dir)
        if err:
            return None, err
        bad = check(output, att)
        if bad:
            return None, bad
        times.append(t)
    return statistics.median(times), ""


def main():
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    try:
        data = json.load(open(DATA, encoding="utf-8"))
    except Exception:
        data = {"groupes": {}, "manches": []}
    root = tempfile.mkdtemp(prefix="manche_")
    data_dir = os.path.join(root, "data"); os.makedirs(data_dir)
    seed = random.SystemRandom().randrange(10 ** 9)
    att = json.loads(subprocess.check_output([sys.executable, os.path.join(HERE, "gen.py"),
                                              os.path.join(data_dir, "releves.csv"), str(N), str(seed)]))
    os.chmod(data_dir, 0o755)
    log("Données :", N, "lignes, graine", seed)

    ok, msg = build(os.path.join(HERE, "depart"), os.path.join(root, "out", "_depart"))
    if not ok:
        log("La version de départ ne compile pas :", msg); sys.exit(1)
    t_ref, err = measure(os.path.join(root, "out", "_depart"), data_dir, att)
    if err:
        log("La version de départ échoue :", err); sys.exit(1)
    log(f"Départ : {t_ref:.3f} s")

    for gid in sorted(os.listdir(SRC)):
        proj = os.path.join(SRC, gid, "Defi")
        g = data["groupes"].setdefault(gid, {"nom": gid, "meilleur": None, "historique": []})
        try:
            nom = open(os.path.join(SRC, gid, "equipe.txt"), encoding="utf-8").read().strip().splitlines()[0]
            if not nom.lower().startswith("nom de votre"):
                g["nom"] = re.sub(r"[<>&\"']", "", nom)[:32] or gid
        except Exception:
            pass
        sha = ""
        try:
            sha = open(os.path.join(SRC, gid, ".sha")).read().strip()[:7]
        except Exception:
            pass
        last = g["historique"][-1] if g["historique"] else None
        entry = {"t": now, "sha": sha}
        if os.path.exists(os.path.join(SRC, gid, ".inaccessible")):
            entry.update(statut="absent", detail="Dépôt pas encore lisible par le classement")
        elif not os.path.exists(os.path.join(proj, "Defi.csproj")):
            entry.update(statut="absent", detail="Defi/Defi.csproj introuvable")
        if "statut" not in entry:
            out_dir = os.path.join(root, "out", gid)
            ok, msg = build(proj, out_dir)
            if not ok:
                entry.update(statut="compile", detail="Le code ne compile pas")
            else:
                t, err = measure(out_dir, data_dir, att)
                if err:
                    entry.update(statut="lent" if err == "trop long" else "faux" if ("faux" in err or "fausse" in err or "illisible" in err) else "erreur", detail=err)
                else:
                    sp = t_ref / t
                    entry.update(statut="ok", temps=round(t, 3), score=round(sp, 2))
                    if g["meilleur"] is None or sp > g["meilleur"]["score"]:
                        g["meilleur"] = {"score": round(sp, 2), "temps": round(t, 3), "t": now, "sha": sha}
        g["historique"] = (g["historique"] + [entry])[-HIST:]
        log(gid, entry)

    data["manches"] = (data.get("manches", []) + [{"t": now, "lignes": N, "depart": round(t_ref, 3)}])[-HIST:]
    data["maj"] = now
    tmp = DATA + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, DATA)
    shutil.rmtree(root, ignore_errors=True)


main()
