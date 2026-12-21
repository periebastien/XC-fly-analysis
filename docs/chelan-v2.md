# Chelan 2024–2026 — V2 : vent par tour

## Protocole et reproductibilité

Les 3 255 enregistrements (26 journées) et le détecteur V1 sont inchangés : 12 doublons stricts, 445 454 tours détectés, 38 304 séquences éligibles de quatre tours ou plus (280 987 tours dans ces séquences). Aucun relief n'est utilisé. Aucun enregistrement individuel ni centre GPS n'est publié.

Pour chaque tour éligible, le secteur est un disque de rayon 1 km centré sur le tour. Le profil de vent est calculé dans les deux couches de 100 m d'épaisseur encadrant l'altitude GPS du tour par leurs centres. Les fenêtres temporelles sont ±60, ±120, ±180, ±240 puis ±300 secondes ; on préfère la première fenêtre où les deux couches sont renseignées. Dans chaque couche, il faut au moins trois autres enregistrements : on exclut le vol cible, pondère les observations en distance (gaussienne, échelle 500 m) et en temps (gaussienne, échelle moitié de la fenêtre), normalise par enregistrement, puis prend la médiane des composantes entre enregistrements. Les deux vecteurs sont interpolés linéairement en altitude. Si une seule couche, la plus proche, est disponible, on conserve sa première estimation (sans interpolation verticale).

Les composantes est et nord sont en m/s ; la direction météorologique d'où vient le vent est atan2(-u,-v) en degrés, modulo 360. On n'interpole jamais directement les angles. Les changements rapides sont signalés si les estimations avant/après diffèrent de plus de 2 m/s, lorsqu'elles sont toutes deux calculables (ce signal exploratoire peut mêler cisaillement et évolution temporelle). Indicateur de confiance strict : deux couches interpolées, au moins cinq enregistrements par couche, fenêtre ≤120 s, diagnostic avant/après disponible et différence ≤2 m/s. Le seuil et le choix spatial sont des décisions méthodologiques, non des seuils physiques validés.

Pour conserver l'indicateur V1, la V2 résume le champ calculé tour par tour par son vecteur moyen pondéré par le temps entre centres (poids trapézoïdaux). Elle projette la pente robuste des centres sur ce vecteur, comme V1. Il ne s'agit pas encore d'une intégration de trajectoire remontant à la source au sol. Les tours sans référence restent manquants ; le seuil de couverture est 80 % du temps ; leur poids est exclu de la moyenne et aucun vent fictif n'est imputé. On présente aussi une sensibilité à 100 % de couverture et une sensibilité de confiance (au moins 50 % du temps avec le critère strict parmi les tours renseignés). La sensibilité hors 250 m exclut les tours de référence proches du centre. Le seuil principal de norme du vent reste 2 m/s.

Les statistiques reprennent les blocs de V1 (groupes spatio-temporels, poids égal par journée, régression ajustée, bootstrap à deux niveaux). Les mêmes 19 journées 2024–2025 ajustent les coefficients de prédiction et les 7 de 2026 les évaluent. Les données 2026 sont déjà connues depuis la V1 : ce n'est pas une nouvelle validation indépendante de tous les choix V2. Une comparaison à échantillon commun est ajoutée pour distinguer l'effet du profil de celui de la sélection.

```bash
python extraire_derive.py vols --sortie observations --processus 6
python derive.py observations --sortie data/episodes-v1 --annees 2024 2025 2026
python derive_v2.py observations --sortie data/episodes-v2 --processus 8
python statistiques.py data/episodes-v2 --sortie resultats/derive-v2 --validation
python compare_v2.py data/episodes-v1 data/episodes-v2 resultats/derive-v2
python -m unittest -v
```

Utiliser des dossiers intermédiaires neufs à chaque changement de méthode ; les fichiers journaliers déjà calculés sont repris. Seules les sorties agrégées de statistiques.py et compare_v2.py doivent être mises dans Git. Ce calcul V2 reprend le retrait des doublons stricts, pas le contrôle exploratoire supplémentaire des doublons partiels de V1.

## Résultats

213 532 des 280 987 tours éligibles ont une estimation locale (76,0 %). 28 766 séquences ont une couverture d'au moins 80 % ; 26 944 une couverture complète. Après seuil de vent 2 m/s, 20 599 séquences restent dans le test principal. La moyenne journalière des fenêtres retenues est ±92 s. La médiane journalière moyenne du changement de direction entre premier et dernier tour renseignés est 13,8° ; en moyenne par jour, 22,6 % des séquences couvertes ont une variation d'au moins 30°. Ce diagnostic concerne le vent estimé, pas une mesure indépendante du cisaillement.

| Statistique | V1 | V2 |
|---|---:|---:|
| Séquences principales | 22 073 | 20 599 |
| Dérive / vent (moyenne des rapports) | 85,2 % | 87,0 % |
| Paires | 1 147 | 976 |
| Montée faible / forte (m/s) | 1,45 / 2,89 | 1,40 / 2,81 |
| Vent faible / fort (m/s) | 3,67 / 3,67 | 3,53 / 3,52 |
| Dérive faible / forte (m/s) | 3,12 / 3,17 | 3,11 / 3,11 |
| Distance par 100 m faible / forte (m) | 276 / 122 | 285 / 122 |
| Réduction relative de distance | 55,7 % | 57,1 % |
| Pente ajustée (m/s de dérive par m/s de montée) | −0,006 | +0,059 |
| IC descriptif 95 % | [−0,065 ; +0,059] | [−0,004 ; +0,124] |

À population commune (18 962 séquences), la pente V1 est +0,018 [−0,049 ; +0,091] et celle de V2 +0,057 [−0,010 ; +0,124]. On n'observe pas de preuve robuste du ralentissement intrinsèque. Avec couverture complète, pente +0,055 [−0,006 ; +0,115] ; avec confiance élevée, +0,083 [−0,0003 ; +0,168]. En excluant les références à moins de 250 m, V2 donne −0,017 [−0,097 ; +0,070]. Ces analyses de sensibilité ne permettent pas d'écarter un petit effet, ni d'en établir le signe de façon robuste.

Validation 2026 : V2, pente +0,012 [−0,084 ; +0,106]. Erreur absolue moyenne par jour du modèle de base 0,862 m/s et 0,863 m/s avec montée. Sur les 5 636 séquences communes de 2026, modèles de base V1 0,894 et V2 0,850 m/s. Attention : les projections de la variable cible changent avec la méthode de référence, donc cette dernière comparaison est descriptive, pas une validation externe de la précision du vent. La montée n'améliore pas le modèle principal sur 2026.

**Conclusion.** La réduction du déplacement horizontal par 100 m de montée est robuste à la V2. Son mécanisme est compatible avec le gain d'altitude plus rapide, sans nécessité d'un facteur supplémentaire ralentissant la vitesse horizontale de déplacement. Les centres des spirales suivent les pilotes ; on n'a pas mesuré les noyaux ni le vent extérieur aux thermiques indépendamment. La dérive n'est donc pas une mesure directe de l'inclinaison physique du noyau ; le rapport de 87 % n'est pas une constante universelle. La localisation d'un déclencheur au sol reste à valider.

## Tables agrégées

- [Journées](../resultats/derive-v2/journees.csv), [paires](../resultats/derive-v2/paires.csv), [effets](../resultats/derive-v2/effets.csv).
- [Profils](../resultats/derive-v2/profil-vent.csv), [comparaison à population commune](../resultats/derive-v2/comparaison-effets.csv), [paires comparées](../resultats/derive-v2/comparaison-paires.csv), [prédictions comparées](../resultats/derive-v2/comparaison-prediction.csv).
