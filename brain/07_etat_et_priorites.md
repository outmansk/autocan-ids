# 07 — État et priorités

État au **2026-12-29**. Échéance : moins d'une semaine au 2026-12-24. Avancement global estimé par l'équipe : 75 %
(rapport hebdomadaire du 2026-12-16).

## État par point de la grille de l'encadrante

✅ fait et vérifié · ⚠️ fait mais à corriger ou à intégrer dans les rendus · ❌ pas fait

**Plan d'évaluation**

| Point | État | Où |
|---|---|---|
| 1. Métrique principale | ✅ rappel (fenêtres et épisodes) + fausses alertes / min ; ⚠️ ajouter l'AUC-PR comme métrique secondaire (0,9999, base 0,60) | `docs/Feuille_Reponses_Evaluation.pdf`, `05_resultats.md` D |
| 2. Coût des erreurs → seuil | ✅ hypothèse 100 contre 1, seuil réglé sur la validation | feuille de réponses |
| 3. Validation | ✅ chronologique 60 / 20 / 20 | `03_donnees.md` |
| 4. Référence simple | ✅ « toujours normal » ; ⚠️ intégrer le compteur X = 198 dans les rendus | `05_resultats.md` E |
| 5. Sous-groupes | ✅ par attaque + 4 attaques inconnues (feuille complétée le 2026-12-24) | `05_resultats.md` A, C |
| 6. Test décidé à l'avance | ✅ lignes 1 600 000 → 2 000 000, utilisé une fois | `03_donnees.md` |
| 3 questions | ✅ répondues (fausses alertes corrigées le 2026-12-24) | feuille de réponses |

**Prototype minimal**

| Point | État | Où |
|---|---|---|
| 1. Données séparées avant d'apprendre | ✅ | `03_donnees.md` |
| 2. Référence puis modèle simple | ✅ Dummy, arbre, forêt, LOF, compteur | `05_resultats.md` E, H |
| 3. Courbe précision-rappel, seuil sur validation, test une fois | ✅ dans `scripts/` et `resultats/` ; ⚠️ à intégrer dans les rendus | `05_resultats.md` D |
| 4. Résultats par sous-groupe | ✅ | `05_resultats.md` A, C |
| 5. Cinq erreurs analysées | ✅ `resultats/erreurs_test.md` ; ⚠️ à intégrer dans les rendus | `05_resultats.md` G |
| 6. Journal des essais | ✅ `06_decisions.md`, `10_journal.md` ; ⚠️ à résumer dans les rendus | — |
| 3 questions | ✅ référence battue (99,3 % contre 22 %), IC 95 % ≥ 97,7 % par épisode, erreurs surtout de fenêtrage et de LOF | `05_resultats.md` E, F, G |

**Application** : environ 85 % selon l'équipe (2026-12-28). Courbe précision-rappel ajoutée dans l'onglet
Évaluation, vérifiée dans un navigateur le 2026-12-25 (fichier DoS : 99,6 % des fenêtres, 0,36 fausse
alerte / min, 45 / 45 épisodes, AUC-PR du fichier 0,9997). L'indicateur de l'écran d'accueil est
corrigé le 2026-12-25 (« 0 à 0,36 » fausse alerte / min au lieu de « ≤ 0,16 »).

Tableau de bord, 2026-12-29 (branche `claude/dashboard-dfd267`, **commité**, ni fusionné dans `main`
ni poussé). 5 améliorations proposées après un tour complet ; l'utilisateur a choisi la
4, la 1 et la 3, plus une animation 3D :
- ✅ Accueil : voiture 3D animée (bus CAN, faux message entré par la prise OBD-II et repéré), maquettée
  d'abord dans Claude Design (maquette privée, lien donné à l'utilisateur), puis intégrée (`composants/`).
  Enrichie le même jour : intro, sol, phares, onde d'alerte, bande « fenêtres de 100 ms », rotation à
  la souris, noms des calculateurs au survol.
- ✅ (1) Chaque épisode est marqué « vraie attaque » ou « fausse alerte » (fichiers étiquetés) ; le
  verdict donne les deux nombres ; ▼ sur le graphique ; vue « Erreurs seulement » dans Fenêtres.
- ✅ (3) Bilan détaillé de la partie test sur l'accueil : tableau par fichier, référence battue,
  incertitude, Fuzzy inconnue. Chiffres lus dans `resultats/`.
- ✅ (4) Nombres au format français, chronologie qui tient dans son cadre, sélection remise à zéro à
  chaque analyse, barre latérale plus large (les 3 sensibilités sur une ligne), « Deploy » masqué,
  courbe de référence en deux couleurs, « Rappel moyen » renommé « Rappel global », avertissement de
  la console supprimé.
- ⏳ Proposées mais pas choisies : (2) fiche « Que s'est-il passé ? » au clic sur un épisode ;
  (5) mots techniques expliqués à l'écran. Autres idées : démo en un clic, mise à jour des résultats
  dès qu'on change la sensibilité, exports CSV pour Excel en français.

## Branches et copies de travail (2026-12-25)

| Branche | Contenu | État |
|---|---|---|
| `main` | tout le travail : nouvelle interface, onglet Évaluation, `scripts/`, `resultats/`, docs et 2 PDF corrigés, **ce second brain** | fusionné et poussé sur GitHub le 2026-12-25 |
| `claude/fervent-joliot-9129fe` | la branche de développement | fusionnée dans `main` le 2026-12-25 ; sa copie de travail peut être supprimée |
| `claude/amazing-boyd-71ba59` | README réécrit en français simple | **non commité** ; contient encore la phrase fausse sur Gear et RPM ; sa session attend la confirmation de l'utilisateur |
| `claude/busy-golick-5087ed`, `claude/quirky-rhodes-885556` | rien | copies vides, à supprimer |
| `claude/dashboard-dfd267` | tableau de bord : animation 3D de l'accueil, vraie / fausse alerte, bilan détaillé, corrections d'affichage (2026-12-29) | **commité le 2026-12-29**, pas encore fusionné dans `main` ni poussé ; config `autocan-dashboard` (port 8767) dans son `.claude/launch.json` |

Le dossier principal contient aussi `docs/verification_autocan_v1.csv`, non suivi par git : la
vérification des chiffres de l'app, dont le second test RPM.

## Priorités (échéance à moins d'une semaine)

**P0 — Corriger ce qui est faux (jour 1)** — fait le 2026-12-24, sauf deux points
- ✅ Les deux erreurs (Gear et RPM « non testées » ; « 0 fausse alerte » sur DoS) sont corrigées dans
  les 2 PDF de `docs/`, les docs `.md`, le rapport (nouvelle version, hors dépôt), le texte oral et les
  brouillons de mails.
- ⏳ README : correction demandée à sa session (branche `claude/amazing-boyd-71ba59`), à vérifier.
- ⏳ **Mail de correction à l'encadrante** : brouillon prêt (« Mail 3 »), avec le rapport corrigé en
  pièce jointe. C'est l'équipe qui l'envoie.

**P1 — Valider et rassembler (jours 1-2)**
3. ✅ Onglet Évaluation vérifié dans un navigateur (2026-12-25).
4. ✅ Branche `claude/fervent-joliot-9129fe` commitée, fusionnée dans `main` et poussée (2026-12-25).
   ⏳ Le README corrigé reste à faire (branche `claude/amazing-boyd-71ba59`).
5. Supprimer les copies de travail vides, et celle de `claude/fervent-joliot-9129fe` maintenant fusionnée.

**P2 — Mettre à jour les rendus (jours 2-4)**
6. Refaire la feuille de réponses (2 pages) avec les nouveaux chiffres : courbe précision-rappel et
   AUC-PR, compteur X = 198, intervalles de confiance, 5 erreurs, Gear et RPM inconnues.
7. Préparer la soutenance : quelques diapositives simples (problème, données, deux détecteurs,
   résultats, limites, démonstration) et le texte oral.

**P3 — Si le temps le permet**
8. Corriger la fausse alerte de démarrage (voir `08_pieges.md`), en mesurant l'effet sur la validation.
9. Fixer une version minimale de Streamlit dans `requirements.txt` : l'app utilise des fonctions récentes
   (`st.space`, `st.badge`, conteneurs horizontaux, et depuis le 2026-12-29 `st.components.v2`, une
   largeur de barre latérale en pixels, `st.table(hide_index=…)`). Testé avec Streamlit 1.67.0.
10. Mettre l'app en ligne (Streamlit Community Cloud) pour une démonstration. Seul le mode « Importer »
    marchera, car les CSV ne sont pas dans le dépôt.

**Après l'échéance**
- Réduire les fausses alertes du LOF (DoS : 0,36 / min).
- Tester sur une autre voiture si un jeu de données existe.
- Ajouter des tests automatiques (`pytest`) pour `autocan_core.py`.
- Ajouter un fichier `LICENSE` : l'ancien README annonce la licence MIT, mais il n'y a pas de fichier.

## Questions ouvertes

- Date exacte du rendu ou de la soutenance ?
- Le mail de correction sur Gear et RPM a-t-il été envoyé ?
- Avis de l'encadrante sur la métrique principale et sur la mesure de l'incertitude (demandé dans le
  rapport du 2026-12-16) ?
- Que manque-t-il à l'interface selon l'équipe ? En partie répondu le 2026-12-28 (5 propositions, 3 faites
  le 2026-12-29) : reste-t-il autre chose avant la soutenance ?
- Fusionner la branche `claude/dashboard-dfd267` dans `main` et la pousser sur GitHub ? (à la demande
  de l'utilisateur seulement)
