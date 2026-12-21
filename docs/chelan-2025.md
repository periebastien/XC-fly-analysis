# Étude pilote de Chelan · juin 2025

Ce dossier rassemble le code de calcul local et les statistiques agrégées. Aucun fichier IGC, nom de pilote ou itinéraire individuel n’est fourni. Aucun accès à XContest n’est requis. Les statistiques concernent un seul événement et ne sont pas validées pour la navigation.

## Échantillon

[Manifeste public Outclimb](https://github.com/BarlowR/igc-comp-analysis-web/blob/07b2319741488b37aec524799429277b432e2ebe/src/archive-manifest.json) du dépôt BarlowR/igc-comp-analysis-web. Compétition chelan-us-open-2025. Les 737 entrées du manifeste couvrent six dates. Pour chaque journée de N entrées, la sélection prend les indices entiers floor(k × N / 85), de k = 0 à 84, en commençant par l’indice 0. Le choix systématique dépend de l’ordre des fichiers. Les dates 1 à 6 désignent les 22, 23, 24, 25, 26 et 28 juin. Le dernier jour correspond à la manche officielle 7.

Nous avons utilisé les 35 premiers caractères des enregistrements B valides, avec la date de la journée du manifeste. L’heure de départ UTC a été vérifiée pour la cohérence avec la journée. Les fichiers d’origine peuvent contenir des extensions non utilisées. Les doublons stricts sont recherchés sur le temps et les positions. Un fichier représente un vol enregistré. Un même pilote peut apparaître plusieurs jours. Les enregistrements peuvent inclure des périodes au sol.

## Lecture des résultats

- resultats/synthese.csv donne le nombre de fichiers, points, heures enregistrées, tours, épisodes candidats et tests n. Un épisode reste un segment de trajectoire. Les 14 034 segments ne représentent pas autant de thermiques distincts.
- flights_with_tests dénombre les fichiers qui contribuent au moins un test. median_dz donne le dénivelé médian en mètres. baseline et wind_model sont les médianes des erreurs horizontales en mètres pour chaque méthode. p90 est le 90e centile du modèle corrigé. Les colonnes baseline100 et model100 sont les pourcentages à 100 m ou moins. improved est le pourcentage de cas où la correction réduit la distance.
- resultats/voisins.json résume les tests avec trois autres traces au minimum. Les valeurs base, model et nearby représentent les trois erreurs médianes en mètres sur ce sous-ensemble. delta_wind mesure en m/s l’écart vectoriel médian entre les deux estimations de vent. n_peers est le nombre médian d’autres traces. within compte les réussites à 100 m sur tous les tests.

## Protocole

Le détecteur Python repère les rotations, ajuste un cercle dans le plan des vitesses GPS horizontales sous hypothèse de vitesse air approximativement constante et estime le centre de trajectoire par tour. Il retient les séquences d’au moins deux tours avec 15 m de gain et 0,35 m/s de montée moyenne. La segmentation s’effectue sur la trace complète. Elle risque de fractionner un même thermique, d’omettre des tours ou de retenir du dynamique. Certains instruments répètent le même horodatage, ce qui coupe les segments dans cette version.

Une seule comparaison par épisode admissible. La cible est le premier centre retenu. Le premier tour situé au moins 150 m plus haut doit rester dans la limite de 250 m et être suivi de deux tours dans le même épisode. Le vent est la médiane des deux composantes sur ces trois tours hauts. La vitesse verticale du pilote sur ces tours doit être positive. L’estimation de la vitesse verticale de l’air ajoute 1,2 m/s, hypothèse fixe de chute propre. On retranche au centre haut le vecteur vent multiplié par le dénivelé connu et divisé par cette vitesse verticale estimée. Le témoin sans correction conserve les coordonnées horizontales du tour haut.

Pour la variante collective, chaque autre trace contribue au maximum une fois, par la médiane de ses mesures de vent dans un rayon horizontal de 1 km, avec des écarts maximum de 200 m en altitude et 120 secondes en temps par rapport au centre haut. Le vent de groupe est la médiane par composante de ces médianes. Les autres paramètres viennent de la trace cible. Le calcul est rétrospectif et inclut des observations postérieures au tour de référence.

Ce protocole teste la reconstitution de la position d’un pilote. L’altitude cible est fournie et la sélection utilise la trajectoire complète. Les centres des tours ne mesurent directement ni le cœur de l’ascendance, ni le vent extérieur, ni un déclencheur au sol. Plusieurs concurrents enroulent les mêmes ascendances et les échantillons sont corrélés. Près de 61 % des cas viennent d’une même journée. Une comparaison future devrait séparer les journées et massifs, tenir compte des regroupements de pilotes et évaluer des alternatives avec vent variable et une dérive extrapolée des centres.

## Refaire les calculs sur des traces locales autorisées

Avec Python 3.11 ou 3.12, décompresser dans un répertoire de travail privé. Placer les IGC dans un sous-dossier par date, par exemple vols/2025-06-22 et vols/2025-06-23. Sous Windows, lancer dans le répertoire du code les commandes suivantes.

```powershell
py -m pip install -r requirements.txt
py extrait.py vols --processus 4
py voisins.py
```

Sous Linux, remplacer py par python3. Le script extrait.py a été adapté pour des fichiers IGC locaux complets qui contiennent une date valide. Il ne faut pas mélanger différentes dates dans un même sous-dossier. Les résultats personnels sont enregistrés à côté des scripts dans synthese.csv et voisins.json. Le sous-dossier observations contient des positions et heures précises à traiter comme des données sensibles. Le garder privé et le déplacer avant un autre essai. Les fichiers d’exemple agrégés du dossier resultats restent intacts. Pour les petits échantillons, les résultats peuvent être absents si aucune montée ne satisfait les critères.
