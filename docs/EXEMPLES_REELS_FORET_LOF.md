# Exemples réels : quand la forêt aléatoire travaille, quand le LOF travaille

Ces exemples viennent d'une vraie exécution du modèle final (`models/autocan_ids.joblib`) sur la
partie test des fichiers HCRL (lignes 1 600 000 → 2 000 000). Les messages montrés sont de vrais
messages du fichier. Une fenêtre = 100 millisecondes de trafic.

Rappel des deux règles d'alarme :
- **Forêt aléatoire** : elle juge chaque message. Elle sonne si elle trouve **au moins 6 messages
  suspects** dans la fenêtre.
- **LOF** : il juge la fenêtre entière et lui donne une note de bizarrerie. Il sonne si la note
  dépasse **13,42**.
- Le système sonne si **l'un des deux** sonne.

Une fenêtre normale contient en général **185 messages** venant de **24 identifiants** (envoyeurs),
sans identifiant inconnu.

---

## Exemple 1 — La forêt travaille seule (attaque DoS)

Fichier DoS, à 68,8 secondes du début de la partie test.

| Identifiant | Données | Temps depuis le même identifiant | Avis de la forêt |
|---|---|---|---|
| 0x000 | 00 00 00 00 00 00 00 00 | 0,38 ms | DoS (suspect) |
| 0x000 | 00 00 00 00 00 00 00 00 | 0,33 ms | DoS (suspect) |
| 0x430 | 00 00 00 00 00 00 00 00 | 140 ms | Normal |
| 0x000 | 00 00 00 00 00 00 00 00 | 0,51 ms | DoS (suspect) |
| 0x2C0 | 14 00 00 00 00 00 00 00 | 29 ms | Normal |

Ce qui se passe : le pirate inonde le réseau avec l'identifiant **0x000** (que des zéros),
toutes les 0,3 à 0,5 millisecondes.

- **Forêt** : elle a appris à reconnaître ce message pendant l'entraînement. Elle trouve
  **20 messages suspects** (≥ 6) → **elle sonne : « DoS »**.
- **LOF** : la fenêtre ne contient que 44 messages et 20 identifiants inconnus, mais sa note est
  **11,03**, sous le seuil de 13,42 → il ne sonne pas.

**Conclusion : ici, c'est la forêt qui attrape l'attaque**, parce qu'elle la connaît déjà.

---

## Exemple 2 — Le LOF travaille seul (début d'une attaque RPM)

Fichier RPM, à 5,9 secondes du début de la partie test.

| Identifiant | Données | Temps depuis le même identifiant | Avis de la forêt |
|---|---|---|---|
| 0x316 | 45 29 24 FF 29 24 00 FF | 9,2 ms | RPM (suspect) |
| 0x316 | 45 29 24 FF 29 24 00 FF | 1,0 ms | RPM (suspect) |
| 0x316 | 45 29 24 FF 29 24 00 FF | 1,2 ms | RPM (suspect) |
| 0x350 | 05 20 C4 68 74 00 00 FD | 20 ms | Normal |
| 0x2C0 | 15 00 00 00 00 00 00 00 | 20 ms | Normal |

Ce qui se passe : le pirate envoie un faux message de **régime moteur** (identifiant **0x316**),
toujours le même, environ toutes les millisecondes. C'est jusqu'à **10 fois plus vite** que le
rythme normal.

- **Forêt** : elle trouve seulement **5 messages suspects**, il en faut 6 → **elle ne sonne pas**.
- **LOF** : il voit que le rythme de la fenêtre est anormal. Sa note est **24,90**, bien au-dessus
  de 13,42 → **il sonne : « Inconnue (anomalie) »**.

**Conclusion : ici, c'est le LOF qui sauve la situation**, au tout début de l'attaque, quand la
forêt n'a pas encore assez de preuves.

---

## Combien de fois chacun travaille (partie test, modèle final)

| Fichier | Fenêtres d'attaque | Forêt + LOF ensemble | Forêt seule | LOF seul | Ratées |
|---|---|---|---|---|---|
| DoS | 2 058 | 1 706 | 340 | 3 | 9 |
| Fuzzy | 2 465 | 1 658 | 766 | 4 | 37 |
| Gear | 1 140 | 1 136 | 1 | 1 | 2 |
| RPM | 1 111 | 1 108 | 0 | 2 | 1 |

Sur les attaques **connues**, la forêt fait presque tout le travail ; le LOF rattrape quelques
fenêtres, surtout au début des attaques.

## Le vrai rôle du LOF : les attaques jamais vues

Le modèle final connaît les 4 attaques, donc la forêt suffit presque toujours. Le LOF devient
indispensable quand l'attaque est **nouvelle**. Expérience du notebook 04 : la forêt est
entraînée **sans Fuzzy**, puis testée sur Fuzzy.

| Détecteur | Attaques Fuzzy détectées (sur 48) |
|---|---|
| Forêt seule | **0** |
| LOF | **48** |

**En une phrase : la forêt reconnaît ce qu'elle connaît, le LOF repère ce qui sort de
l'ordinaire.**
