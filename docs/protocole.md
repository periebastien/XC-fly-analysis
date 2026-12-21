# Hypothèse de dérive · protocole proposé avant analyse

## Question

À vitesse de vent comparable, les pilotes qui exploitent une ascendance plus forte se décalent-ils moins sous le vent **par seconde** ? Un second indicateur mesure le décalage **par 100 m gagnés**. Une montée rapide réduit déjà le temps disponible pour dériver. Le premier indicateur permet de rechercher un effet supplémentaire.

Les traces mesurent les mouvements des parapentes. Pour distinguer déplacement du pilote, inclinaison de la colonne et mouvement du noyau à altitude constante, il faudra des pilotes étagés dans la même ascendance et des observations indépendantes de la masse d’air.

## Données et contrôle qualité

Le [manifeste Outclimb](https://github.com/BarlowR/igc-comp-analysis-web/blob/07b2319741488b37aec524799429277b432e2ebe/src/archive-manifest.json) contient 3 255 entrées sur 26 dates. Contrôler dates UTC, journées locales, enregistrements incomplets, doublons, fréquences et qualité des altitudes avant tout calcul. Les 510 fichiers de l’essai de 2025 sont déjà compris dans l’inventaire. Vérifier les doublons temporels et les fix répétés à la seconde, qui peuvent couper les spirales. Publier le nombre de cas exclus pour chaque motif.

| Rôle proposé | Année | Journées | Fichiers inscrits |
|---|---:|---:|---:|
| Mise au point | 2024 | 9 | 1 129 |
| Mise au point | 2025 | 10 | 1 259 |
| Validation tenue à part | 2026 | 7 | 867 |

## Mesures

1. Repérer des séquences d’au moins quatre tours cohérents. Estimer la vitesse verticale nette du pilote en m/s, puis étudier la sensibilité à une correction de chute propre. Documenter les tours exclus par vent fort, les changements de sens et le recentrage.
2. Ajuster les déplacements est et nord des centres en fonction du temps par régression robuste. Estimer le vent de référence à partir d’autres vols proches, à altitude et heure comparables. Écarter la trace cible. Dans une analyse distincte, retirer aussi les pilotes du même noyau. Signaler les cas sans référence suffisamment indépendante.
3. Projeter la vitesse de dérive sur le vecteur du vent unitaire. Évaluer le rapport signé k = (dérive · vent) / |vent|², sans le borner artificiellement. Exclure les vents inférieurs à 2 m/s du rapport principal et tester la sensibilité à ce seuil. Conserver une mesure perpendiculaire pour détecter les décalages latéraux.
4. Regrouper les vols simultanés d’un même thermique pour limiter le poids des grappes. Comparer les ascensions au sein de chaque journée, à vent, altitude, secteur et tranche horaire comparables. Puis comparer les journées en attribuant à chacune le même poids. Pour chaque jour, présenter effectifs, moyenne, médiane et dispersion des montées, vent et dérive. Quantifier l’incertitude par rééchantillonnage de journées et d’événements.
5. Figer les choix avant le bilan de 2026. Vérifier si l’ajout de la puissance à un modèle de référence fondé sur le vent, l’altitude et l’heure réduit l’erreur sur les journées réservées. Rapporter l’effet, son signe, sa variabilité et les cas indéterminés. Une corrélation entre moyennes journalières ne démontre pas à elle seule une causalité.

## Relief en deuxième phase

L’étude initiale utilise l’altitude absolue. La hauteur au-dessus du sol et le versant peuvent modifier la relation observée. La seconde phase envisagera le [MNT USGS 3DEP](https://www.usgs.gov/faqs/what-types-elevation-datasets-are-available-what-formats-do-they-come-and-where-can-i-download) au pas de 1/3 de seconde d’arc, environ 10 m. Prévoir un lecteur GeoTIFF, ou une conversion contrôlée, et harmoniser les références verticales. Le prototype lit actuellement les dalles HGT. Évaluer ensuite les sources au sol avec un modèle d’incertitude et des témoins indépendants.
