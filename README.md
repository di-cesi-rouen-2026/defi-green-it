# Défi Green IT · classement

Ce dépôt mesure le code des groupes et publie le classement sur GitHub Pages. Les étudiants n'y ont pas accès en écriture.

- `groupes.json` : l'organisation et la liste des dépôts de groupes.
- `bench/` : génération des données (`gen.py`), récupération du code (`fetch.py`), mesure (`bench.py`), surveillance continue (`loop.py`), versions de référence (`depart/` en C#, `depart_py/` en Python) et versions d'origine données aux groupes (`origine/`, pour savoir quel langage un groupe a modifié).
- Deux classements : C# et Python. Chaque langage est comparé à sa propre version d'origine.
- `site-src/index.html` : la page du classement (lit `data.json`).
- `.github/workflows/classement.yml` : une manche toutes les 5 minutes (GitHub les espace souvent davantage), à chaque push, ou à la main (onglet Actions › Classement › Run workflow).

## Réglages (une fois)

1. Secret `GROUPES_TOKEN` : jeton GitHub à grain fin, en lecture seule sur le contenu des dépôts `green-it-groupe-*`.
2. Settings › Pages : déployer depuis la branche `gh-pages`, dossier racine.

## Sécurité

Le code des groupes est compilé et lancé dans un conteneur sans réseau, limité en mémoire et en temps, sans aucun jeton. Les données sont tirées au hasard à chaque manche. Le score d'un groupe compare son temps à celui de la version de départ, mesurée dans la même manche.

## Remettre à zéro

Supprimer la branche `gh-pages` (les scores repartent de zéro à la manche suivante).
