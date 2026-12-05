# Défi Green IT · votre version, en Python
# Ce programme donne des résultats corrects, mais il est inutilement lent :
# il fait des opérations qui ne servent à rien, refait plusieurs fois le même calcul,
# et garde en mémoire plus que nécessaire.
# Votre mission : le rendre plus rapide, sans changer les 4 lignes qu'il affiche.
# Seule la bibliothèque standard de Python est permise (pas de pip install).
#
# Lancement : bouton Run de PyCharm ou VS Code (ou python python/defi.py). Le fichier de test est trouvé tout seul.
import re
import sys

from pathlib import Path


def fichier_de_test():
    # Sans argument, le programme cherche son fichier de test en remontant les dossiers :
    # le gros fichier créé par la mesure (.mesure/releves.csv, 20 000 lignes) s'il existe, sinon data/exemple.csv.
    ici = Path(__file__).resolve().parent
    for dossier in [ici, *ici.parents]:
        for f in (dossier / ".mesure" / "releves.csv", dossier / "data" / "exemple.csv"):
            if f.exists():
                return str(f)
    return "data/exemple.csv"


chemin = sys.argv[1] if len(sys.argv) > 1 else fichier_de_test()


def nombre(texte):
    # Convertit "123,4" en nombre décimal.
    morceaux = re.split(",", texte)
    if len(morceaux) == 1:
        return float(morceaux[0])
    return float(morceaux[0] + "." + morceaux[1])


# 1. On lit tout le fichier d'un coup, puis on le découpe en lignes.
with open(chemin, encoding="utf-8") as f:
    texte = f.read()
brut = texte.split("\n")

# 2. On garde toutes les lignes utiles dans une liste, sans doublon.
lignes = []
for ligne in brut[1:]:
    ligne = ligne.strip()
    if ligne != "" and ligne not in lignes:
        lignes.append(ligne)

# 3. Le nombre de relevés.
releves = len(lignes)

# 4. La puissance maximale : on trie toutes les lignes, de la plus grande à la plus petite.
valides = []
for ligne in lignes:
    colonnes = re.split(";", ligne)
    try:
        nombre(colonnes[2])
        valides.append(ligne)
    except ValueError:
        pass  # valeur manquante (ND) : on ignore la ligne
triees = sorted(valides, key=lambda l: nombre(re.split(";", l)[2]), reverse=True)
meilleure = re.split(";", triees[0])
maxi = nombre(meilleure[2])
quand = meilleure[0] + " " + meilleure[1]

# 5. L'énergie totale (chaque relevé vaut une heure) : on additionne tout.
total = 0
for ligne in valides:
    total = total + nombre(re.split(";", ligne)[2])

# 6. La moyenne : on additionne tout une deuxième fois.
somme = 0
nb = 0
for ligne in valides:
    somme = somme + nombre(re.split(";", ligne)[2])
    nb = nb + 1

# Ne changez pas l'affichage : le classement le vérifie ligne par ligne.
print("releves=" + str(releves))
print("max=" + format(maxi, ".1f") + " a " + quand)
print("energie_kwh=" + format(total / 1000, ".3f"))
print("moyenne_w=" + format(somme / nb, ".1f"))
