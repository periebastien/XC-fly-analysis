# Thermiques en parapente · prototype Python 0.1

Outil d’analyse après vol. Les sorties représentent des hypothèses à tester. Elles ne doivent pas servir à la navigation ou à une décision de sécurité.

## Démarrer sous Windows

Avec Python 3.11 ou 3.12 installé, ouvrir PowerShell dans le dossier décompressé. Les calculs restent locaux.

```powershell
py -m pip install -r requirements.txt
py -m unittest -v
py thermiques.py simulation.gpx --sol-plat 400 --sortie essai
py carte.py essai/thermiques.geojson --extrapolation-max 100
```

Sous Linux ou macOS, utiliser python3 dans un environnement virtuel. Le dossier exemple contient les sorties de cette simulation. Elle suppose une altitude initiale de 1 000 m, une montée pilote de 1,8 m/s, un vent d’ouest de 3 m/s et un sol uniforme à 400 m. La valeur de 100 % autorise exceptionnellement toutes les extrapolations pour cette démonstration.

## Analyser un secteur réel

Créer un dossier vols avec des fichiers .igc et/ou .gpx. Privilégier un point par seconde. Les GPX doivent avoir une altitude et une date avec fuseau pour chaque point. Les IGC doivent avoir une date et des enregistrements B valides avec altitude GPS. Les extensions subsecondes ne sont pas interprétées. Travailler avec un seul bassin ou versant par lot. Les commandes réécrivent les résultats du même nom.

```powershell
py thermiques.py vols --sortie analyse
```

Sans relief, cette commande produit uniquement les observations et estimations en vol. Pour le calcul au sol, placer les dalles SRTM décompressées du secteur et des alentours dans un dossier relief. Format HGT de 1 degré, 1 201 ou 3 601 points par côté, par exemple N45E011.hgt pour Bassano. Les dalles ne sont pas fournies. Vérifier le référentiel vertical du GPS et celui du relief. Le paramètre --calage ajoute une correction en mètres à chaque altitude du lot. Traiter séparément les instruments nécessitant des corrections différentes.

```powershell
py thermiques.py vols --hgt relief --chute 1.2 --sortie analyse
py carte.py analyse/thermiques.geojson --maille 100 --minutes 60
```

- **vent.csv** contient une ligne par tour retenu, ascendant ou non. Les composantes u et v indiquent le déplacement de l’air vers l’est et le nord en m/s. Le champ vient_de_deg donne la provenance météorologique depuis le nord, vide par vent très faible. Le résidu en m/s décrit l’ajustement du cercle des vitesses. Un faible résidu ne garantit pas la justesse du vent.
- **thermiques.geojson** regroupe quatre types de géométries identifiés par couche. Les points centre_bas représentent le tour retenu le plus bas et les lignes centres relient les centres successifs. Avec le relief, depart_modele est le scénario central et sensibilite contient les points issus des scénarios qui ont touché le terrain. Un départ absent signifie que le calcul n’a pas abouti ou que le terrain manque.
- **carte.geojson** est une grille de fréquence. Dans QGIS, filtrer par mois, debut_solaire et secteur_vent_bas, puis choisir une symbologie graduée sur jours. Exemple de filtre QGIS `"mois" = 7 AND "debut_solaire" = '13:00' AND "secteur_vent_bas" = 'SO'`. Le secteur indique le vent au tour bas. Une journée UTC compte au plus une fois par cellule et créneau. La grille peut être vide si le relief est absent ou si trop de vent est extrapolé. Les 100 m désignent la taille d’affichage, sans garantie de précision.

## Hypothèses et limites

1. Les interruptions de plus de cinq secondes et les sauts importants séparent les fragments. Les positions sont interpolées à une seconde puis lissées. Lorsque l’altitude pression paraît exploitable, elle est décalée de l’écart médian au GPS. Ce calage ne résout pas un éventuel décalage entre géoïde et ellipsoïde.
2. Les rotations persistantes donnent une première segmentation. Le centre du cercle ajusté aux couples de vitesses est et nord fournit le vent sous hypothèse de vitesse air à peu près constante. Les tours incomplets ou irréguliers peuvent être rejetés ou biaisés. Une rotation très déformée par le vent peut échapper au filtre. Les centres des trajectoires sont estimés séparément. La dérive entre le premier et le dernier centre est un contrôle de cohérence.
3. Une ascension candidate demande au moins deux tours, 15 m de gain et 0,35 m/s en moyenne. Un tour faible encadré par deux tours positifs est toléré. Les seuils restent à calibrer. Le soaring en huit et les lignes droites sont généralement exclus. Un pilote peut tout de même spiraler dans du dynamique.
4. Le vent est interpolé par proximité en position, altitude et temps. Les échelles sont de 1 km, 200 m et 400 s avec coupure à 1,6 en distance normalisée et au plus 30 tours. Aucune barrière topographique n’est encore appliquée entre vallées. Si aucune observation n’est assez proche, le dernier vent est prolongé. Le pourcentage de dénivelé ainsi extrapolé est indiqué. L’interpolation proche reste elle aussi incertaine.
5. Le calcul repart du centre bas, remonte le vent par pas verticaux de 10 m et recule l’heure jusqu’à la première intersection avec le relief. La vitesse verticale supposée de l’air est la montée moyenne du pilote plus sa chute propre en virage, fixée par défaut à 1,2 m/s. Cette approximation de la vitesse de transport d’une bulle peut être inadaptée, notamment pour une colonne alimentée en continu ou un cheminement le long d’une pente. Le calcul s’arrête après 5 000 m verticaux ou à la sortie du relief disponible.
6. Les 15 scénarios combinent trois vitesses verticales (75, 100, 125 %) et cinq variantes du vent (inchangé ou ±1 m/s sur un axe). Le nuage décrit une sensibilité aux hypothèses. Il ne constitue pas un intervalle de confiance calibré. L’heure solaire moyenne utilise la longitude. Elle ignore l’équation du temps, les masques et l’ensoleillement réel. La grille ne retient que le scénario central avec au maximum 50 % d’extrapolation par défaut.
7. Le volume de vols influence la carte. Pour estimer une probabilité de rencontre, projeter les sources à la hauteur des pilotes, dénombrer les passages comparables avec et sans montée, et séparer les journées d’entraînement des journées de test. Un passage sans spirale est une information faible. Il peut aussi s’agir d’un pilote qui a choisi de poursuivre sa transition.

## Vérifications

Huit tests portent sur des cas contrôlés, dont le vent, les deux sens de rotation, le passage de minuit, les coupures, les faux positifs en descente ou en ligne droite, une dalle HGT artificielle, la pente et le décompte journalier. Les trois essais supplémentaires ont utilisé les champs de date et les 35 caractères de base des points B de traces publiques du [dépôt igc-xc-score](https://github.com/mmomtchev/igc-xc-score/tree/77bb5a50af3d3058cb84abb4262ab79b9af74699/test). Les originaux ne sont pas redistribués.

| Fichier | Tours retenus | Ascensions candidates |
|---|---:|---:|
| flat-xcontest-8.01.igc | 10 | 1 |
| flat-ffvl-26.37.igc | 63 | 9 |
| freeflight-xcontest-66.46.igc | 86 | 14 |

Ces essais confirment l’exécution sur des vols enregistrés. Le vent réel et les déclencheurs ne sont pas annotés. Aucune précision géographique n’a été mesurée sur ces trois vols.

## Références utiles

- [Michael von Känel, ParaglidingNet, 2010, sections 3.5 et 3.6](https://www.voloavela.it/attachments/article/535/A_Sensor_Network_for_Thermal_Research.pdf)
- [FAQ XContest sur les fichiers IGC](https://www.xcontest.org/world/en/faq/)
- [Données SRTM et téléchargement EarthExplorer](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm)
- [Jörg Korner, reconstruction 3D à partir de vols de compétition, prépublication](https://eartharxiv.org/repository/view/16853/)
