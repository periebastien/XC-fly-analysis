# Thermal Drift

Projet de recherche sur les ascendances en parapente à partir de traces IGC et GPX. L’objectif est de séparer la dérive au cours du temps du décalage dû au temps nécessaire pour gagner de la hauteur. Analyse après vol uniquement.

## État du projet

Le prototype détecte les spirales, estime le vent et simule des départs de thermiques lorsque des dalles de relief sont disponibles. L’essai de Chelan 2025 a traité 510 traces sur six journées. Sur 540 montées de 207 vols, la correction du vent ramène de 197 m à 87 m l’erreur médiane sur la position d’un tour antérieur, pour un dénivelé médian de 174 m. Le déclencheur au sol et l’effet propre de la puissance restent à évaluer.

Le [protocole proposé](docs/protocole.md) et l’[inventaire des 26 journées](inventaire-chelan.csv) préparent l’étude des saisons 2024 à 2026. Aucun résultat de cette étude élargie n’est présenté ici.

## Exécuter le prototype

Python 3.11 ou 3.12. Depuis la racine du dépôt, dans un environnement virtuel, utiliser les commandes suivantes. Sous Windows, remplacer python par py si nécessaire.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python thermiques.py simulation.gpx --sol-plat 400 --sortie essai
python carte.py essai/thermiques.geojson --extrapolation-max 100
```

La simulation utilise un relief fictif. Le dossier [exemple](exemple/) conserve les résultats de référence. Pour des IGC autorisés répartis dans un sous-dossier par journée, utiliser les commandes suivantes dans une copie de travail privée.

```bash
python extrait.py vols --processus 4
python voisins.py
```

Les observations individuelles restent locales. Les indices journaliers suivent l’ordre des dossiers. Pour les données de compétition, le dépôt ne conserve que des statistiques agrégées. Les traces originales, les noms et les points GPS des pilotes sont exclus.

## Documents et résultats

- [Mode d’emploi et hypothèses du prototype](docs/prototype.md)
- [Étude de Chelan 2025 en français](docs/chelan-2025.md) et [fiche en anglais](docs/Chelan-thermal-drift.pdf)
- [Mesures par journée](resultats/synthese.csv) et [comparaison avec les pilotes voisins](resultats/voisins.json)
- [Illustration de Bassano](docs/spirales-bassano.png) et [chronométrages](benchmarks/mesures.txt)

Les scripts facultatifs de restitution utilisent requirements-tools.txt. Le script tools/rapport.py lit les résultats agrégés et attend les polices Lato_400Regular.ttf et Lato_700Bold.ttf dans le dossier indiqué par LATO_DIR. Le script tools/bassano.py attend en argument le fichier de référence flat-xcontest-8.01.igc mentionné dans la documentation du prototype. Les sorties vont dans generated/.

Pour reproduire les mesures de performance sous Linux, lancer `OPENBLAS_NUM_THREADS=1 python benchmarks/bench.py vols-test` avec les trois IGC de référence. Les tests répètent ces fichiers avec et sans terrain artificiel. Sur huit processus, le temps moyen ramené à une trace était de 0,0265 s sans relief et 0,1662 s pour 15 scénarios. Un essai séparé avec un scénario donnait 0,0357 s. Ces débits excluent les transferts, la base de données et les comparaisons entre pilotes.

## Étude de dérive sur trois saisons

La [méthode de calcul et les commandes de reproduction](docs/methode.md) détaillent le filtrage, les comparaisons par journée et la validation temporelle. Les tests incluent un cas simulé où le déplacement par seconde reste identique alors que le décalage par 100 m gagnés diminue.
