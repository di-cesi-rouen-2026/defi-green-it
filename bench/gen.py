"""Génère un fichier de relevés aléatoire et calcule les résultats attendus.
Usage : python3 gen.py <sortie.csv> <nb_lignes> <graine>  -> affiche le JSON des résultats attendus"""
import sys, random, json, datetime
out, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rnd = random.Random(seed)
USAGES = [("Veille", 30, 45), ("Bureautique", 55, 95), ("Visio", 70, 110), ("Vidéo", 70, 120),
          ("Streaming", 150, 260), ("Jeu léger", 110, 180), ("Jeu", 250, 420)]
t = datetime.datetime(2026, 1, 1)
tot = 0; nb = 0; mx = -1; quand = ""
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("date;heure;watts;usage\n")
    for i in range(n):
        u, a, b = USAGES[rnd.randrange(len(USAGES))]
        d, h = t.strftime("%Y-%m-%d"), t.strftime("%H:00")
        if rnd.random() < 0.01:
            f.write(f"{d};{h};ND;{u}\n")
        else:
            w10 = rnd.randint(a * 10, b * 10)          # dixièmes de watt, valeurs exactes
            f.write(f"{d};{h};{w10 // 10},{w10 % 10};{u}\n")
            tot += w10; nb += 1
            if w10 > mx: mx, quand = w10, f"{d} {h}"
        t += datetime.timedelta(hours=1)
print(json.dumps({"releves": n, "max": f"{mx / 10:.1f} a {quand}",
                  "energie_kwh": tot / 10000, "moyenne_w": tot / 10 / nb}))
