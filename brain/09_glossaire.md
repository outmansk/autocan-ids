# 09 — Glossaire (en mots simples)

| Mot | Sens |
|---|---|
| **Bus CAN** | Le réseau interne de la voiture qui relie les calculateurs (freins, moteur, boîte…). |
| **Message / trame** | Une ligne du fichier : un calculateur envoie quelques octets à un instant donné. |
| **Identifiant (ID)** | « Qui parle » : chaque type de message a un numéro (ex. 0x316 = régime moteur). |
| **DLC** | Nombre d'octets de données du message (0 à 8). |
| **DoS** | Attaque par inondation : le pirate noie le réseau sous des messages (ID 0x000). |
| **Fuzzy** | Attaque au hasard : identifiants et données inventés. |
| **Gear / RPM** | Usurpation : faux messages de rapport de boîte (0x43F) ou de régime moteur (0x316). |
| **HCRL** | Le laboratoire coréen qui a publié le jeu de données Car-Hacking utilisé ici. |
| **Fenêtre** | Une tranche de 100 millisecondes de trafic. Le système décide fenêtre par fenêtre. |
| **Épisode** | Une attaque complète : des fenêtres d'attaque qui se suivent (au plus 2 fenêtres de trou). |
| **Forêt aléatoire** | 50 arbres de décision qui votent. Elle apprend sur des exemples étiquetés et reconnaît les attaques connues. |
| **LOF** | « Local Outlier Factor » : il apprend à quoi ressemble le trafic normal et signale ce qui s'en éloigne, même une attaque jamais vue. |
| **k = 6** | La forêt sonne si au moins 6 messages suspects arrivent dans une même fenêtre. |
| **Seuil 13,42** | Le LOF sonne si la note de bizarrerie d'une fenêtre dépasse 13,42. |
| **Entraînement / validation / test** | Le cours (on apprend), les exercices (on règle), l'examen (on mesure une seule fois). |
| **Rappel (sensibilité)** | Sur toutes les attaques, la part qu'on attrape. La métrique principale du projet. |
| **Précision** | Quand on sonne, la part de vraies attaques. |
| **Exactitude** | La part de bonnes réponses en tout. Trompeuse ici, car presque tout est normal. |
| **Fausse alerte / min** | Combien de fois par minute le système sonne pour rien. Objectif : au plus 0,05. |
| **Courbe précision-rappel** | Le compromis entre précision et rappel pour tous les réglages possibles. |
| **AUC-PR** | La surface sous cette courbe (de 0 à 1). Utile en cas de déséquilibre, à comparer à la base du hasard. |
| **Référence (baseline)** | Une méthode très simple que le modèle doit battre (« toujours normal », compteur de messages). |
| **Attaque inconnue (zero-day)** | Une attaque que le modèle n'a jamais vue pendant l'apprentissage. |
| **Bootstrap / IC 95 %** | On retire au hasard des épisodes pour mesurer la marge d'erreur d'un résultat. |
| **Second brain** | Ce dossier `brain/` : la mémoire écrite du projet, lisible par n'importe quel agent IA. |
