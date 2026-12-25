# AutoCAN IDS — Explication complète du projet

> Le document à lire pour **comprendre** le projet : le problème, l'idée, les deux moteurs de détection,
> les données, les résultats, le code, l'utilisation de l'application et les limites.
> Point d'entrée court : [CONTEXT.md](CONTEXT.md).

---

## 1. En une phrase

AutoCAN IDS est un **détecteur d'intrusions pour voiture** : il lit un enregistrement des messages
échangés à l'intérieur d'un véhicule et signale les moments où quelqu'un a injecté de faux messages,
en disant de quelle attaque il s'agit.

---

## 2. Le problème

Une voiture moderne contient des dizaines de petits ordinateurs, les **calculateurs (ECU)** : moteur,
freins, boîte de vitesses, tableau de bord… Ils communiquent tous sur un même réseau, le **bus CAN**.

Ce réseau date des années 80, quand personne ne pensait au piratage :

- **Pas d'authentification** : n'importe quel appareil branché peut envoyer un message, et tous les
  calculateurs le croient.
- **Pas de chiffrement** : tout circule en clair.

Un attaquant qui se branche sur la **prise OBD-II** (prise diagnostic sous le volant), ou qui passe à
distance par la télématique, le Bluetooth ou le Wi-Fi, peut inonder le réseau pour le paralyser, ou
envoyer un faux régime moteur ou un faux rapport de boîte.

**Le rôle du projet** : jouer l'« alarme ». On ne peut pas corriger le protocole CAN, mais on peut
détecter ses abus et prévenir l'ingénieur.

---

## 3. À quoi ressemble une donnée CAN

Une ligne d'un fichier HCRL (ex. `gear_dataset.csv`) :

```
1478198376.389427, 0316, 8, 05,21,68,09,21,21,00,6f, R
   horodatage       ID  DLC        8 octets de données   étiquette
```

| Champ | Signification |
|---|---|
| **Horodatage** | Instant exact du message (en secondes) |
| **ID CAN** | Qui parle / de quoi (ex. `0316` = une info moteur). Plus l'ID est petit, plus il est prioritaire |
| **DLC** | Nombre d'octets de données (0 à 8) |
| **Octets** | Le contenu (vitesse, régime…) |
| **R / T** | Étiquette (vérité terrain) : R = normal, T = message injecté |

**Observation clé** : dans une voiture saine, chaque ID est envoyé **à un rythme très régulier**
(par exemple toutes les 10 ms). Une attaque **casse ce rythme** : des messages arrivent trop tôt, trop
souvent, ou avec des IDs inconnus.

---

## 4. Les 4 attaques du jeu de données

| Attaque | Ce que fait l'attaquant | Ce qu'on voit dans le trafic |
|---|---|---|
| **DoS** (déni de service) | Inonde le bus de messages d'ID `0x000` (le plus prioritaire) | Le nombre de messages explose, les vrais messages sont retardés |
| **Fuzzy** | Envoie des IDs et des données **aléatoires** | Des IDs jamais vus, des DLC anormaux |
| **Gear spoofing** | Injecte de faux messages « rapport de boîte » sur un ID existant | Cet ID arrive beaucoup plus souvent que sa période normale |
| **RPM spoofing** | Pareil avec le régime moteur | Idem, sur un autre ID |

---

## 5. L'idée principale : surveiller le rythme, pas le contenu

Le projet ne lit **pas** les octets de données. Il regarde surtout **le timing**, avec deux
caractéristiques calculées pour chaque message (`add_time_features` dans `autocan_core.py`) :

- **`dt_same_id`** : temps écoulé depuis le dernier message **du même ID**. Si l'ID 0316 arrive
  normalement toutes les 10 ms et qu'on mesure 0,5 ms, c'est suspect.
- **`dt_prev`** : temps écoulé depuis le message précédent, tous IDs confondus. Il devient minuscule
  pendant un DoS.

Pourquoi ignorer les octets ? Le notebook 02 montre qu'on garde d'excellents résultats sans eux
(jeu de caractéristiques « B_sans_octets ») : le modèle est plus léger, environ deux fois plus rapide
(0,82 µs par message) et moins dépendant d'un modèle de voiture précis.

---

## 6. La détection : deux moteurs

```
Trames CAN ─► calcul des intervalles de temps
                 │
                 ├─► MOTEUR 1 : forêt aléatoire (message par message)
                 │       → « ce message ressemble à du DoS / Fuzzy / Gear / RPM / Normal »
                 │       → alerte si au moins k = 6 messages suspects dans une fenêtre de 100 ms
                 │
                 └─► MOTEUR 2 : LOF (fenêtre par fenêtre de 100 ms)
                         → « cette fenêtre ne ressemble pas à du trafic normal »
                         → alerte si score > 13,4
                 │
          Alerte = moteur 1 OU moteur 2
                 │
          Regroupement en épisodes d'attaque
```

### Moteur 1 — Forêt aléatoire (attaques connues)

- **C'est quoi** : 50 arbres de décision qui votent. On lui a montré des millions de messages
  étiquetés, elle a appris à reconnaître chaque attaque (apprentissage **supervisé**).
- **Entrées** (4 par message) : `can_id`, `dlc`, `dt_same_id`, `dt_prev`.
- **Sortie** : une des 5 classes (Normal, DoS, Fuzzy, Gear, RPM).
- **Seuil de persistance k = 6** : un seul message suspect n'est pas fiable (22 fausses alertes par
  minute avec k = 1). On découpe le temps en **fenêtres de 100 ms** et on ne déclenche l'alerte que si
  **au moins 6 messages** de la fenêtre sont suspects. Une vraie attaque dure, une erreur isolée non.
- **Pourquoi 6** : choisi sur la validation (notebook 03).

| k | Fausses alertes / min | Rappel moyen |
|:---:|:---:|:---:|
| 1 | 22,3 | 100 % |
| 5 | 0,11 | 99,6 % |
| **6** | **0,0** | **99,3 %** |
| 7 | 0,0 | 98,9 % |
| 10 | 0,0 | 96,5 % |

### Moteur 2 — LOF (attaques inconnues, « zero-day »)

- **Le problème** : la forêt ne reconnaît que ce qu'elle a déjà vu. Face à une attaque nouvelle, elle
  peut être aveugle.
- **La solution** : le **LOF (Local Outlier Factor)**, 30 voisins, entraîné **uniquement sur du trafic
  sain** (apprentissage **non supervisé**). Il apprend à quoi ressemble la normalité et signale ce qui
  s'en éloigne trop.
- **Entrées** : 6 statistiques par fenêtre de 100 ms (`window_features`) :

| Caractéristique | Signification |
|---|---|
| `n_msgs` | Nombre de messages dans la fenêtre |
| `n_ids` | Nombre d'IDs différents |
| `n_unknown` | Messages avec un ID absent du véhicule sain (27 IDs connus) |
| `frac_early` | Part des messages arrivés à moins de la moitié de leur période normale |
| `n_dlc_bad` | Messages dont le DLC ne correspond pas à l'habitude de cet ID |
| `min_ratio` | Le message le plus « en avance » par rapport à sa période normale |

- **Sortie** : un **score d'anomalie**. Au-dessus de **13,42** (seuil calibré sur la validation pour
  rester sous 0,1 fausse alerte par minute), la fenêtre est déclarée « Inconnue (anomalie) ».
  Les scores normaux ont une médiane d'environ −0,5, ceux des attaques d'environ 19–20.

**La preuve que le LOF est utile (notebook 04)** : on retire une attaque de l'apprentissage de la
forêt pour simuler une attaque jamais vue.

| Attaque inconnue | Forêt seule | LOF seul | Hybride |
|---|:---:|:---:|:---:|
| Fuzzy — épisodes détectés | **0 / 48** | **48 / 48** | **48 / 48** |
| Fuzzy — fenêtres détectées | 0 % | 67,4 % | 67,4 % |
| DoS — épisodes détectés | 45 / 45 | 45 / 45 | 45 / 45 |
| DoS — fenêtres détectées | 59,4 % | 83,0 % | 86,0 % |
| Gear — épisodes détectés | 33 / 33 | 33 / 33 | 33 / 33 |
| RPM — épisodes détectés | 31 / 31 | 31 / 31 | 31 / 31 |

> Les deux niveaux ne se contredisent pas : le LOF ne marque pas **chaque** fenêtre d'une attaque
> Fuzzy (67 %), mais il en marque assez pour que **chaque attaque** (épisode) soit signalée, avec un
> délai médian de 0 ms. À titre de comparaison, Isolation Forest ne détecte que 10,8 % des fenêtres
> Fuzzy : c'est pourquoi le LOF a été retenu.
>
> Pour Gear et RPM inconnues, la forêt sonne quand même, mais elle les appelle « Fuzzy » : elle détecte
> l'injection sans donner le bon nom. Fuzzy inconnu est le seul cas où la forêt ne voit rien.

### Fusion et épisodes

- Une fenêtre est **en alerte** si la forêt **ou** le LOF le dit. La colonne « Détecté par » indique
  lequel : Forêt, LOF ou Forêt + LOF.
- Les fenêtres en alerte proches (au plus 2 fenêtres d'écart) sont regroupées en **épisodes**
  (`alert_episodes`) : un épisode = une attaque, avec début, fin, type et score.

---

## 7. Données et entraînement

- **Jeu de données** : HCRL *Car-Hacking Dataset* (laboratoire coréen) : de vrais enregistrements d'une
  voiture avec des attaques injectées et étiquetées R/T. 4 fichiers de 190 à 240 Mo (dans `../data`).
- **Volume** : les 2 premiers millions de lignes de chaque fichier (plus de 8 millions de trames).
- **Découpage chronologique, jamais aléatoire** :
  - lignes 0 → 1 200 000 : **entraînement** (60 %)
  - lignes 1 200 000 → 1 600 000 : **validation** (20 %), pour choisir k et le seuil LOF
  - lignes 1 600 000 → 2 000 000 : **test** (20 %), jamais vu pendant l'entraînement

  Pourquoi chronologique : des messages voisins dans le temps se ressemblent énormément. Les mélanger
  au hasard reviendrait à « tricher » (le modèle verrait presque les réponses du test).
- **Entraînement** : dans 4 notebooks Google Colab (`notebooks/`) :

| Notebook | Rôle |
|---|---|
| 01 | Charger les données, calculer `dt_same_id` et `dt_prev`, explorer |
| 02 | Comparer référence naïve / arbre / forêt avec 3 jeux de caractéristiques → forêt sans les octets |
| 03 | Passer à 5 classes, fenêtres de 100 ms, choix de k = 6 |
| 04 | LOF contre Isolation Forest (le LOF gagne), puis enregistrement du modèle final |

- **Résultat** : un seul fichier, `models/autocan_ids.joblib` (7,7 Mo), qui contient la forêt, le LOF
  et sa normalisation, k, le seuil LOF, la taille de fenêtre, la période normale et le DLC habituel des
  27 IDs, et les noms des classes.

**L'application n'entraîne rien** : elle charge ce fichier et applique le modèle (inférence).

---

## 8. Résultats sur la partie test

**Forêt seule** (notebook 03, k = 6) :

| Attaque | Rappel (fenêtres) | Fausses alertes / min | Type correct |
|---|:---:|:---:|:---:|
| DoS | 99,4 % | 0,00 | 100 % |
| Fuzzy | 98,3 % | 0,16 | 100 % |
| Gear | 99,7 % | 0,00 | 100 % |
| RPM | 99,7 % | 0,00 | 100 % |

**Système complet** (forêt OU LOF, ce que fait l'app) :

| Attaque | Rappel (fenêtres) | Fausses alertes / min | Épisodes détectés |
|---|:---:|:---:|:---:|
| DoS | 99,56 % | 0,36 | 45 / 45 |
| Fuzzy | 98,50 % | 0,16 | 48 / 48 |
| Gear | 99,82 % | 0 | 33 / 33 |
| RPM | 99,91 % | 0 | 31 / 31 |

- **Rappel** : sur 100 fenêtres réellement attaquées, combien ont déclenché une alerte.
  Objectif de la fiche de cadrage ≥ 90 % : **atteint**.
- **Fausses alertes par minute** : combien de fois par minute le système crie « attaque » à tort.
  Objectif ≤ 0,05 : **atteint pour Gear et RPM**. Il est dépassé pour Fuzzy (0,16), et pour DoS (0,36)
  dès qu'on ajoute le LOF : 2 fenêtres normales jugées bizarres. À dire honnêtement.
- **Type correct** : quand il y a une alerte, le bon nom d'attaque est donné.

---

## 9. Organisation du code

```
autocan_app/
├── app.py                     ← interface web Streamlit
├── autocan_core.py            ← cœur : lecture, caractéristiques, détection
├── models/autocan_ids.joblib  ← modèle entraîné
├── notebooks/                 ← les 4 notebooks d'entraînement (Colab)
├── docs/                      ← documentation
├── .streamlit/config.toml     ← thème clair/sombre + limite d'upload
├── requirements.txt           ← dépendances (scikit-learn fixé à 1.6.1)
└── lancer_app.bat             ← lancement en un double-clic
```

`autocan_core.py`, fonction par fonction :

| Fonction | Rôle |
|---|---|
| `read_can` | Lit un `.csv` HCRL ou un `.txt` et détecte si le fichier a des étiquettes R/T |
| `add_time_features` | Calcule `dt_same_id` et `dt_prev` |
| `window_features` | Calcule les 6 statistiques par fenêtre de 100 ms pour le LOF |
| `analyse` | Forêt + LOF, applique k et le seuil, décide pour chaque fenêtre |
| `alert_episodes` | Regroupe les fenêtres en épisodes |
| `evaluate` | Rappel et fausses alertes si le fichier a des étiquettes |

`app.py` affiche le tout : barre latérale, verdict, indicateurs, onglets et exports.

⚠️ **scikit-learn doit rester en 1.6.1** : le modèle a été enregistré avec cette version.

---

## 10. Utiliser l'application

1. **Lancer** : double-clic sur `lancer_app.bat`, ou
   `.venv\Scripts\python.exe -m streamlit run app.py` (ouvre http://localhost:8501).
2. **Choisir les données** dans la barre latérale : « Jeu HCRL local » (ex. `gear_dataset.csv`) ou
   « Importer » un fichier.
3. **Plage de lecture** : garder **ligne de départ = 1 600 000** et **400 000 messages**, soit
   exactement la partie test. En partant de la ligne 0, on analyse des données d'entraînement et les
   résultats sont trop beaux.
4. **Sensibilité** : « Équilibré » (k = 6) est le réglage validé. « Sensible » (k = 3) donne plus
   d'alertes, « Prudent » (k = 10) moins de fausses alertes mais plus d'attaques ratées.
5. **Analyser** (quelques secondes).
6. **Lire les résultats** :
   - **Bandeau rouge ou vert** : verdict, type dominant, heure de la première alerte.
   - **Indicateurs** : messages, durée, IDs inconnus (signe fort de Fuzzy), rappel si étiquettes.
   - **Chronologie** : courbe grise = messages par fenêtre ; bandes colorées = épisodes (rouge DoS,
     orange Fuzzy, jaune Gear, rose RPM, violet anomalie LOF) ; en dessous, le score LOF et la ligne
     du seuil. Molette pour zoomer.
   - **Tableau des épisodes** : cocher une ligne cadre la chronologie dessus.
   - **Onglet Fenêtres** : les 6 statistiques fenêtre par fenêtre.
   - **Onglet Évaluation** : rappel, fausses alertes, matrice de confusion (si étiquettes R/T).
   - **Onglet Exports** : alertes et fenêtres en CSV, rapport d'exécution en JSON (traçabilité).

---

## 11. Limites

- **Analyse hors ligne** : on analyse un fichier enregistré, pas la voiture en direct (prototype académique).
- **Un seul véhicule** : les 27 IDs et leurs périodes sont ceux de la voiture HCRL ; une autre voiture
  demanderait de réapprendre le profil normal.
- **Attaques simples** : les attaques du jeu sont « bruyantes ». Un attaquant qui respecte parfaitement
  le rythme normal serait plus difficile à repérer.
- **Fausses alertes** : Fuzzy (0,16 / min) et DoS avec le LOF (0,36 / min) dépassent l'objectif de 0,05.
- **Aide à la décision** : l'alerte attire l'attention, l'ingénieur conclut.

---

## 12. Glossaire

- **IDS** (Intrusion Detection System) : système qui détecte les attaques (sans les bloquer).
- **ECU** : calculateur électronique du véhicule.
- **Bus CAN** : réseau qui relie les ECU.
- **OBD-II** : prise diagnostic de la voiture.
- **Forêt aléatoire** : modèle supervisé, apprend à partir d'exemples étiquetés.
- **LOF** : détecteur d'anomalies non supervisé, n'apprend que la normalité.
- **Zero-day** : attaque jamais vue auparavant.
- **Fenêtre** : tranche de 100 ms du trafic.
- **Épisode** : suite de fenêtres en alerte = une attaque.
- **Rappel** : part des attaques réelles qui sont détectées.
- **Fausse alerte (faux positif)** : alerte alors qu'il n'y a pas d'attaque.

---

## 13. Résumé à dire en 30 secondes

> « Le bus CAN des voitures n'a aucune sécurité : n'importe qui peut y injecter des messages.
> AutoCAN IDS détecte ces injections en surveillant le **rythme** des messages. Une forêt aléatoire
> reconnaît les 4 attaques connues (DoS, Fuzzy, Gear, RPM) et un LOF, entraîné seulement sur du trafic
> sain, repère les attaques inconnues. Sur la partie test du jeu HCRL, on détecte plus de 98 % des
> attaques avec quasiment zéro fausse alerte, et le LOF rattrape une attaque que la forêt n'avait
> jamais vue. Une interface Streamlit permet de charger un enregistrement et d'obtenir le verdict,
> la chronologie et les exports. »
