# Méthode de l’étude de dérive

Le protocole général a précédé la collecte. Les règles détaillées ci-dessous ont été définies en examinant les premières journées de 2024. Les coefficients du modèle prédictif sont ajustés sur 2024–2025. Les sept dates de 2026 servent à la vérification temporelle. Toutes les journées sont en juin, dans la région de Chelan.

## Mesures et sources d’erreur

Chaque ligne B valide d’une trace fournit le temps, la position et deux champs d’altitude. On retient la première position de chaque seconde si le temps se répète, puis on coupe sur les sauts, les inversions et les trous de plus de cinq secondes. Les doublons stricts d’heure et position sont recherchés par journée. Les vols ainsi traités sont des enregistrements, un même pilote peut revenir plusieurs jours.

Le détecteur du prototype recherche les rotations soutenues et ajuste un cercle dans le plan des vitesses GPS. La norme de la vitesse air est supposée à peu près constante sur un tour. Le centre de la trajectoire est calculé dans le repère transporté puis ramené à la date du milieu du tour. La sélection des tours peut favoriser les spirales régulières et écarter des tours sous vent fort.

L’unité d’observation est une séquence de quatre tours cohérents ou davantage, avec montée nette de 0,35 à 10 m/s. La montée est le gain cumulé divisé par la durée cumulée des tours. Le déplacement horizontal est estimé par la médiane des pentes entre toutes les paires de centres, séparément vers l’est et vers le nord. La projection locale du plan est centrée à 47,8° N, 120° O. Les distances sont approximatives aux extrémités de la région.

Le vent de référence provient des autres traces. Leurs tours doivent être à 1 km ou moins, ±200 m et ±120 s autour du milieu de la séquence. On calcule les médianes de chaque composante par trace, puis entre au moins trois autres traces. On projette la dérive sur la direction de ce vent. Le seuil principal de 2 m/s limite les divisions instables. Le test hors 250 m exclut les mesures les plus proches du centre. Il ne garantit pas l’indépendance des masses d’air observées.

| Variable | Sens |
|---|---|
| climb | Montée nette du pilote, m/s |
| wind | Norme du vent estimé par les autres vols, m/s |
| parallel | Vitesse de déplacement des centres dans le sens du vent, m/s |
| ratio | Vitesse précédente divisée par wind, sans écrêtage |
| horizontal100 | 100 × parallel / climb, en mètres pour 100 m gagnés |

Une correction identique de 1,2 m/s de chute propre pour tous les pilotes décalerait l’échelle de montée sans modifier les écarts de puissance ou les pentes avec constante. Les différences réelles de voile, de charge et d’inclinaison restent inconnues. Le rapport horizontal100 est lié mathématiquement à la montée par son dénominateur. Il ne permet pas à lui seul d’établir qu’un noyau se déplace moins vite.

## Pondération, effet ajusté et comparaisons

On relie deux séquences lorsque leurs milieux se situent à moins de 350 m horizontalement, 250 m verticalement et 120 s. Les composantes connexes forment des groupes approximatifs, qui peuvent fusionner ou fragmenter des ascendances. Chaque groupe contribue pour un poids total de un, réparti entre les séquences admissibles. Chaque journée a ensuite le même poids.

- L’effet principal est le changement de dérive parallèle en m/s par m/s supplémentaire de montée. Dans chaque journée, une régression pondérée ajuste sur la vitesse du vent et son carré, les deux composantes unitaires de direction, l’altitude absolue, l’heure et les coordonnées est et nord. La pente est estimée pour les jours comptant au moins 30 observations et 15 groupes. Les intervalles descriptifs à 95 % utilisent 2 000 rééchantillonnages des dates et des groupes par date. Le faible nombre de jours indépendants limite leur précision.
- La sortie effets.csv contient les pentes ajustées pour les trois indicateurs. Les variantes utilisent une exclusion des 250 premiers mètres, un seuil de vent à 1 ou 3 m/s, ou au moins six tours. Les colonnes d’intervalle sont laissées vides pour les trois dernières variantes.
- Le contrôle par paires compare deux groupes de la même journée, proches à 10 km, 90 minutes, 250 m d’altitude, 0,5 m/s de vent et 30° près. Leur montée moyenne doit différer d’au moins 1 m/s. On sélectionne les plus petites distances normalisées, sans réutiliser un groupe. Les colonnes weak et strong sont les moyennes des deux côtés des paires chaque jour. Les distances par 100 m sont calculées par segment avant agrégation.
- Les corrélations entre journées utilisent les rangs de Spearman. Une association entre les journées peut provenir de la météo, du site ou du parcours. Elle n’isole pas l’effet au sein d’une journée.
- Sur 2026, on compare les erreurs absolues moyennes de deux modèles linéaires prédisant parallel. Tous deux incluent le vent, son carré, la direction, l’altitude, l’heure et la position. Le second ajoute la montée et son interaction avec la vitesse du vent. La variable gain_ms est positive si l’ajout améliore la prévision. Il s’agit d’une reconstitution rétrospective avec vent voisin mesuré sur la journée évaluée.

## Relancer sur des fichiers locaux

Depuis la racine du dépôt, disposer les enregistrements autorisés dans vols en les nommant AAAA-MM-JJ_NNN.igc selon la date de la manche et l’indice dans le manifeste. Pour reproduire la collecte historique, conserver les 35 caractères de base des positions valides et la date de la manche. Ne pas versionner les données individuelles. Utiliser des dossiers observations et data neufs pour chaque version du détecteur.

```bash
python extraire_derive.py vols --sortie observations --processus 6
python derive.py observations --sortie data/episodes
python statistiques.py data/episodes --sortie data/calibration
python derive.py observations --sortie data/episodes --annees 2026
python statistiques.py data/episodes --sortie data/bilan --validation
```

Le contrôle d’inventaire exige le nombre de fichiers prévu pour chaque date. Avant toute diffusion, ne retenir que les tables agrégées. Les centres des tours restent des données de trajectoire. Les résultats servent à l’étude après vol.

## Contrôle exploratoire des enregistrements partiels

Après l’analyse principale, une seconde vérification a recherché des extraits de vol communs à plusieurs fichiers. Après retrait des doublons stricts, deux traces d’une même journée sont considérées comme suspectes si elles partagent au moins trois centres de tours aux mêmes instants, arrondis au dixième de seconde et à cinq décimales de degré. On conserve en priorité la trace qui contient le plus de tours. Ce filtre vise les répétitions de données, il ne permet pas de reconnaître toutes les traces d’un même pilote enregistrées avec deux appareils.

Pour les dates concernées, on recalcule entièrement les vents de référence et les groupes. La suppression supplémentaire de 37 fichiers ramène le nombre de séquences à 21 610. La pente passe de −0,006 à −0,003 m/s par m/s de montée. [Table de contrôle](../resultats/derive/doublons.csv).

```bash
python controle_doublons.py observations data/episodes data/bilan/doublons.csv
python tools/rapport_derive.py data/bilan generated/derive-chelan.pdf
```

Le rapport utilise les polices Lato indiquées dans le README. Les textes d’interprétation du rapport sont spécifiques aux trois saisons de Chelan. Pour une autre étude, vérifier leur validité avant diffusion.

## Interprétation et limites

Sur les 26 jours, la moyenne des rapports entre dérive et vent atteint 85,2 %. Il serait prématuré de transformer ce chiffre en constante physique. Les estimations de vent reposent elles-mêmes sur des pilotes en spirale. Leurs mesures peuvent être affectées par la même ascendance. Les passages rectilignes n’ont pas servi de référence indépendante. La montée nette dépend aussi de la voile, du pilotage et du centrage.

Avec des voisins situés entre 250 m et 1 km, la pente ajustée est de −0,040 sur 2024–2025 et −0,119 sur 2026. Pour l’ensemble des dates, la pente vaut −0,062 avec un intervalle à 95 % de −0,121 à +0,006. La sélection des séquences change aussi. Ce résultat secondaire mérite une réplication avec une mesure de vent extérieure aux ascendances. Les intervalles des variantes ne sont pas corrigés pour les comparaisons multiples.

Les données sont issues de six compétitions sur un seul site en juin. Le jeu retenu favorise les situations de vol en groupe et les vents mesurables. Le détecteur compte les segments retenus et les exclusions en aval. Il ne permet pas de compter les spirales réelles manquées sous vent fort, en changement de sens ou lors d’un recentrage. La séparation à 250 m ne garantit pas que les pilotes soient dans des noyaux différents. Aucun déclencheur au sol ni modèle de relief n’a été utilisé pour le bilan de 2024 à 2026.
