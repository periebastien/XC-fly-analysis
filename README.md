# Thermal Drift

Projet de recherche sur les ascendances en parapente à partir de traces IGC et GPX. L’objectif est de séparer la dérive au cours du temps du décalage dû au temps nécessaire pour gagner de la hauteur. Analyse après vol uniquement.

## Licences / Licensing

© 2026 Bastien Périé, dans la mesure des droits qu'il détient / to the extent of the rights held.

| Périmètre / Scope | Licence |
|---|---|
| Code source, scripts, tests et exemples logiciels originaux / Original source code, scripts, tests and software examples | [PolyForm Noncommercial 1.0.0](LICENSE) |
| Rapports de recherche originaux (PDF et Markdown) et leurs graphiques originaux dans `docs/` / Original research reports (PDF and Markdown) and their original figures in `docs/` | [CC BY-NC 4.0 International](docs/LICENSE) |

Le code peut être étudié, modifié et redistribué selon les conditions de la licence PolyForm. Les rapports peuvent être partagés et adaptés à des fins non commerciales avec attribution à Bastien Périé, mention de la licence et indication des modifications. Pour tout usage commercial nécessitant une autorisation supplémentaire, contacter le titulaire via GitHub.

The code is source-available under the PolyForm Noncommercial license; the research reports are licensed separately under CC BY-NC 4.0. For commercial permissions beyond the applicable license, contact the rights holder via GitHub.

**Exclusions / Exclusions:** ces licences n'accordent aucun droit sur les traces IGC/GPX de tiers, les données XContest ou Airtribune, les cartes, fonds cartographiques, dépendances ou autres contenus appartenant à des tiers. Leurs propres conditions restent applicables. Les fichiers de données et tableaux CSV distincts des rapports ne sont pas inclus dans la licence des rapports, sauf indication expresse. Les faits et résultats numériques ne deviennent pas protégés par le droit d'auteur du seul fait de ces mentions. / Neither license grants rights in third-party material, including flight tracks, provider data, maps and dependencies. Separate datasets and CSV files are not included in the report license unless expressly indicated.

Le projet est destiné à la recherche et à l'analyse après vol, non à la navigation ou à des décisions de sécurité en vol. / This project is intended for research and post-flight analysis, not for navigation or in-flight safety decisions.

## Chelan — V2 : profil du vent par tour

[Protocole, résultats et limites V2](docs/chelan-v2.md) · [Données agrégées V2](resultats/derive-v2/)

Même corpus de 3 255 traces (26 journées) ; vent recalculé par tour, dans des couches de 100 m, fenêtres adaptées de ±1 à ±5 min, interpolation des composantes vectorielles et exclusion du vol cible. Sur 20 599 séquences comparables, 976 paires donnent une dérive de 3,11 m/s dans les deux classes de montée (1,40 contre 2,81 m/s) et un décalage de 285 contre 122 m par 100 m gagnés (−57 %). La pente ajustée de la dérive est de +0,059 [−0,004 ; +0,124] m/s par m/s de montée ; la comparaison à échantillon commun et la validation 2026 ne démontrent pas un ralentissement propre aux ascendances puissantes. Les résultats V1 ci-dessous restent accessibles.

## Chelan 2024–2026

[Rapport en français](docs/derive-chelan.pdf) · [English research summary](docs/chelan-drift-en.md) · [Résultats par journée](resultats/derive/journees.csv) · [Méthode](docs/methode.md)

Sur les 3 255 enregistrements IGC de 26 journées de compétition à Chelan, 22 073 séquences de montée disposent de mesures comparables. La montée moyenne journalière des pilotes sur ces séquences varie de 1,28 à 2,52 m/s.

| Moyennes sur 1 147 paires de groupes de spirales | Montées plus faibles | Montées plus fortes |
|---|---:|---:|
| Vent local estimé | 3,67 m/s | 3,67 m/s |
| Montée nette du pilote | 1,45 m/s | 2,89 m/s |
| Déplacement des centres dans le sens du vent | 3,12 m/s | 3,17 m/s |
| Décalage par 100 m gagnés | 276 m | 122 m |

À gain d’altitude égal, le décalage moyen diminue de **56 %**. Une montée rapide raccourcit le temps de dérive. Les distances sont calculées pour chaque séquence avant la mise en moyenne. La comparaison par paires donne le même poids à chaque journée.

L’analyse ajustée sur les 26 journées estime une variation de **−0,006 m/s** de dérive pour +1 m/s de montée, avec un intervalle à 95 % de −0,065 à +0,059 m/s. Les données ne permettent donc pas de conclure que les ascendances fortes se déplacent plus lentement. Les centres des spirales suivent les pilotes et le vent de référence provient d’autres pilotes en virage. La position du noyau et le vent hors ascendance restent à mesurer indépendamment.

La [validation sur 2026](resultats/derive/prediction-2026.csv) donne une erreur absolue moyenne de 0,9121 m/s avec le modèle de référence et 0,9114 m/s en ajoutant la montée. Pour une future carte, il est justifié de modéliser le temps de montée. Un facteur de ralentissement supplémentaire lié à la puissance demande d’autres observations. Le relief et les déclencheurs au sol restent à étudier.

## Essai initial

Le prototype détecte les spirales, estime le vent et simule des départs de thermiques lorsque des dalles de relief sont disponibles. L’essai initial porte sur 510 traces de six journées de 2025, incluses dans l’étude élargie. Sur 540 montées de 207 vols, la correction du vent ramène de 197 m à 87 m l’erreur médiane sur la position d’un tour antérieur, pour un dénivelé médian de 174 m. Ce test ne mesure pas l’erreur de localisation au sol.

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

Le [protocole initial](docs/protocole.md) et l’[inventaire](inventaire-chelan.csv) donnent le cadre de l’étude. La [méthode de calcul et les commandes de reproduction](docs/methode.md) détaillent le filtrage, les comparaisons par journée et la validation temporelle. Les tests incluent un cas simulé où le déplacement par seconde reste identique alors que le décalage par 100 m gagnés diminue.
