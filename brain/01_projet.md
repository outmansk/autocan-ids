# 01 — Le projet

## En une phrase

Repérer automatiquement les faux messages qu'un pirate envoie sur le réseau interne d'une voiture (le
bus CAN).

## Le problème

Le bus CAN relie les calculateurs de la voiture (freins, moteur, boîte de vitesses…). Il n'a ni
authentification ni chiffrement : quelqu'un qui y accède (prise de diagnostic OBD-II, télématique) peut
envoyer de faux messages, par exemple pour changer le régime moteur affiché ou la vitesse engagée.

## Ce que fait le système

- **Entrée** : un enregistrement CAN (fichier `.csv` du jeu HCRL, ou `.txt` de trafic normal).
- **Traitement** : deux détecteurs (forêt aléatoire + LOF), décision par fenêtre de 100 ms
  (détails dans [`04_modele.md`](04_modele.md)).
- **Sortie** : les moments d'attaque, regroupés en épisodes, avec leur type ; une chronologie ; des
  indicateurs de performance si le fichier contient les étiquettes ; des exports CSV.
- **Hors ligne** : le système analyse des enregistrements. Il n'est pas branché sur une vraie voiture
  et ne tourne pas en temps réel.

## Contexte

- Projet académique du cours « IA pour les secteurs intelligents » (5e année).
- Binôme : **Outman Skikin** et **Oussama Zouini**.
- Encadrante : une professeure du cours. Elle demande un **rapport hebdomadaire d'avancement** (modèle
  Word fourni) et a donné une **grille en deux parties** (ci-dessous).
- **Échéance** : moins d'une semaine au 2026-12-24 (date exacte du rendu ou de la soutenance à noter
  ici dès qu'elle est connue).
- Dépôt public : `github.com/outmansk/autocan-ids`.

## La grille de l'encadrante (le cahier des charges)

**Plan d'évaluation**
1. Choisir la métrique principale adaptée au déséquilibre (sensibilité, précision, AUC-PR, coût
   attendu) et expliquer pourquoi l'exactitude seule ne convient pas.
2. Estimer le coût de chaque type d'erreur (hypothèses explicites, même fictives) et en déduire le
   principe de choix du seuil.
3. Choisir la validation ; expliquer pourquoi une séparation aléatoire des lignes serait trompeuse.
4. Fixer la référence simple à battre.
5. Prévoir les analyses par sous-groupe qui seront rapportées.
6. Décider à l'avance du jeu de test, utilisé une seule fois.

Questions : Que se passe-t-il pour l'utilisateur si le modèle a raison à 90 % mais rate les cas
critiques ? Le résultat sera-t-il le même sur une période ou une voiture jamais vues ? Quel résultat
ferait abandonner le modèle ?

**Prototype minimal**
1. Préparer les données en respectant la séparation prévue (séparer avant de normaliser ou de
   sélectionner des variables).
2. Mettre en œuvre la référence simple, puis un modèle simple (régression logistique, arbre, forêt
   aléatoire ou détecteur d'anomalies).
3. Évaluer selon le plan : métrique principale, courbe précision-rappel, choix du seuil sur la
   validation, résultat final sur le test une seule fois.
4. Présenter les résultats par sous-groupe.
5. Analyser cinq erreurs (faux positifs et faux négatifs) et ce qu'elles révèlent sur les données.
6. Noter ce qui a été essayé, y compris ce qui n'a pas marché (nombre d'essais).

Questions : Le modèle bat-il la référence ? De combien, avec quelle incertitude ? Que contiennent les
erreurs : un problème de modèle, d'étiquette ou de données ? Les résultats se maintiennent-ils sur
chaque sous-groupe ?

L'état de chaque point est suivi dans [`07_etat_et_priorites.md`](07_etat_et_priorites.md).

## Hors périmètre

- Temps réel embarqué dans une voiture.
- Autres véhicules ou autres jeux de données (aucun disponible pour l'instant).
- Réentraînement depuis l'app : l'entraînement se fait dans les notebooks Colab.
