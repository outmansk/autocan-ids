# 5 erreurs réelles sur le jeu de test (lignes 1 600 000 → 2 000 000)

Généré par `scripts/erreurs_test.py`. Réglages figés : k = 6, seuil LOF = 13,42, fenêtre 100 ms.
Erreurs au total sur le test : 3 fausses alertes et 49 fenêtres d'attaque manquées (4 fichiers).

## 1. Fausse alerte — fichier DoS, t = 227.9 s après le début du test

- Messages dans la fenêtre : 157 (dont 0 étiquetés attaque « T »)
- Messages jugés suspects par la forêt : 2 (alerte forêt si ≥ 6)
- Score LOF : 63.09 (alerte LOF si > 13.42)
- IDs différents : 24, IDs inconnus : 0, messages en avance : 6%, DLC anormaux : 0, plus petit rapport à la période : 0.08

| ligne CSV | horodatage | ID | DLC | données | étiquette | forêt | Δt même ID (ms) |
|---:|---:|:---:|:---:|:---|:---:|:---:|---:|
| 1,866,317 | 1478199974.803372 | 0130 | 8 | 0e 80 08 ff 07 80 0e 9f | R | Normal | 49.79 |
| 1,866,318 | 1478199974.808844 | 05f0 | 2 | 01 00 | R | Normal | 3665.14 |
| 1,866,319 | 1478199974.809092 | 0690 | 8 | 00 00 00 00 a0 22 00 00 | R | Normal | 3664.89 |
| 1,866,320 | 1478199974.811162 | 02c0 | 8 | 14 00 00 00 00 00 00 00 | R | Normal | 39.78 |
| 1,866,321 | 1478199974.812492 | 0316 | 8 | 05 26 38 0a 26 22 00 6f | R | Normal | 59.90 |
| 1,866,322 | 1478199974.812733 | 018f | 8 | fe 56 00 00 00 41 00 00 | R | Normal | 30.08 |
| 1,866,323 | 1478199974.812964 | 0260 | 8 | 1c 26 26 30 08 8f 73 27 | R | Normal | 107.20 |
| 1,866,324 | 1478199974.813202 | 0130 | 8 | 11 80 08 ff 09 80 00 d5 | R | Normal | 9.83 |
| 1,866,325 | 1478199974.813444 | 0131 | 8 | 0e 80 00 00 22 7f 00 10 | R | Normal | 24.40 |
| 1,866,326 | 1478199974.813691 | 0140 | 8 | 50 00 00 00 18 00 20 fe | R | Normal | 23.17 |
| 1,866,327 | 1478199974.813923 | 02a0 | 8 | 44 00 9a 1d 97 02 bd 00 | R | Normal | 67.76 |
| 1,866,328 | 1478199974.814155 | 0329 | 8 | 86 b9 7f 14 11 20 00 14 | R | Normal | 106.43 |
| 1,866,330 | 1478199974.816999 | 0690 | 8 | 00 00 00 00 a0 22 00 00 | R | Fuzzy | 7.91 |
| 1,866,347 | 1478199974.826982 | 04f0 | 8 | 00 00 00 80 00 69 d1 13 | R | Fuzzy | 3695.03 |

## 2. Fausse alerte — fichier DoS, t = 86.1 s après le début du test

- Messages dans la fenêtre : 180 (dont 0 étiquetés attaque « T »)
- Messages jugés suspects par la forêt : 2 (alerte forêt si ≥ 6)
- Score LOF : 22.16 (alerte LOF si > 13.42)
- IDs différents : 23, IDs inconnus : 0, messages en avance : 0%, DLC anormaux : 0, plus petit rapport à la période : 0.68

| ligne CSV | horodatage | ID | DLC | données | étiquette | forêt | Δt même ID (ms) |
|---:|---:|:---:|:---:|:---|:---:|:---:|---:|
| 1,712,361 | 1478199833.000146 | 043f | 8 | 00 40 60 ff 7e 89 09 00 | R | Normal | 9.98 |
| 1,712,362 | 1478199833.000391 | 0370 | 8 | 00 20 00 00 00 00 00 00 | R | Normal | 18.57 |
| 1,712,363 | 1478199833.000623 | 0316 | 8 | 05 22 24 0a 22 1e 00 6f | R | Normal | 19.53 |
| 1,712,364 | 1478199833.000865 | 018f | 8 | fe 58 00 00 00 41 00 00 | R | Normal | 10.46 |
| 1,712,365 | 1478199833.001095 | 0260 | 8 | 18 22 22 30 08 8f 71 14 | R | Normal | 10.45 |
| 1,712,366 | 1478199833.001329 | 02a0 | 8 | 24 00 9a 1d 97 02 bd 00 | R | Normal | 9.25 |
| 1,712,367 | 1478199833.001565 | 0329 | 8 | 0c b4 7f 14 11 20 00 14 | R | Normal | 20.24 |
| 1,712,368 | 1478199833.001804 | 0350 | 8 | 05 20 14 68 74 00 00 2d | R | Normal | 20.24 |
| 1,712,369 | 1478199833.002057 | 0430 | 8 | 00 00 00 00 00 00 00 00 | R | Normal | 19.99 |
| 1,712,370 | 1478199833.002298 | 0440 | 8 | ff 00 00 00 ff 89 09 00 | R | Normal | 9.01 |
| 1,712,371 | 1478199833.002530 | 04b1 | 8 | 29 27 27 23 00 00 00 9a | R | Normal | 19.99 |
| 1,712,372 | 1478199833.002779 | 01f1 | 8 | 08 00 00 00 00 00 00 00 | R | Normal | 19.99 |
| 1,712,432 | 1478199833.040185 | 043f | 8 | 00 40 60 ff 7e 88 09 00 | R | Gear | 7.12 |
| 1,712,468 | 1478199833.060198 | 043f | 8 | 00 40 60 ff 7e 8a 09 00 | R | Gear | 7.20 |

## 3. Attaque manquée — fichier Fuzzy, t = 215.6 s après le début du test

- Messages dans la fenêtre : 19 (dont 7 étiquetés attaque « T »)
- Messages jugés suspects par la forêt : 5 (alerte forêt si ≥ 6)
- Score LOF : 4.45 (alerte LOF si > 13.42)
- IDs différents : 15, IDs inconnus : 7, messages en avance : 0%, DLC anormaux : 0, plus petit rapport à la période : 1.01

| ligne CSV | horodatage | ID | DLC | données | étiquette | forêt | Δt même ID (ms) |
|---:|---:|:---:|:---:|:---|:---:|:---:|---:|
| 1,838,219 | 1478197102.611124 | 043f | 8 | 00 40 60 ff 7e ca 08 00 | R | Normal | 59.78 |
| 1,838,220 | 1478197102.616899 | 0316 | 8 | 05 21 70 09 21 20 00 6f | R | Normal | 60.03 |
| 1,838,221 | 1478197102.622221 | 0440 | 8 | ff 00 00 00 ff cb 08 00 | R | Normal | 130.64 |
| 1,838,222 | 1478197102.627441 | 0026 | 8 | a0 a0 0c 0a 23 86 78 10 | T | Fuzzy | 23885.94 |
| 1,838,223 | 1478197102.633178 | 0328 | 8 | ae 58 7c 53 e2 c5 fb 45 | T | Fuzzy | 58877.74 |
| 1,838,224 | 1478197102.634050 | 0461 | 8 | ce 1f a6 fb 99 95 f7 e5 | T | Fuzzy | 2840.78 |
| 1,838,225 | 1478197102.634437 | 0350 | 8 | 05 20 74 68 75 00 00 4c | R | Normal | 109.95 |
| 1,838,226 | 1478197102.638800 | 01f1 | 8 | 08 00 00 00 00 00 00 00 | R | Normal | 119.97 |
| 1,838,227 | 1478197102.644566 | 0350 | 8 | 05 20 84 68 75 00 00 bc | R | Normal | 10.13 |
| 1,838,228 | 1478197102.649614 | 0140 | 8 | 00 00 00 00 0a 21 27 e8 | R | Normal | 119.94 |
| 1,838,230 | 1478197102.666143 | 018e | 8 | 3b 99 a0 26 0b f5 90 e5 | T | Normal | 239.85 |
| 1,838,233 | 1478197102.682125 | 05e0 | 8 | 29 8c 21 96 af 8d ff 07 | T | Fuzzy | 1829.15 |
| 1,838,235 | 1478197102.693278 | 05e0 | 8 | 45 95 c3 5d 5f 94 c0 7d | T | Normal | 11.15 |
| 1,838,237 | 1478197102.704151 | 0713 | 8 | 07 63 0f a5 56 af 84 99 | T | Fuzzy | 17350.23 |

## 4. Attaque manquée — fichier DoS, t = 67.7 s après le début du test

- Messages dans la fenêtre : 17 (dont 5 étiquetés attaque « T »)
- Messages jugés suspects par la forêt : 5 (alerte forêt si ≥ 6)
- Score LOF : 5.90 (alerte LOF si > 13.42)
- IDs différents : 10, IDs inconnus : 5, messages en avance : 0%, DLC anormaux : 0, plus petit rapport à la période : 0.85

| ligne CSV | horodatage | ID | DLC | données | étiquette | forêt | Δt même ID (ms) |
|---:|---:|:---:|:---:|:---|:---:|:---:|---:|
| 1,694,409 | 1478199814.603903 | 0000 | 8 | 00 00 00 00 00 00 00 00 | T | DoS | 5.46 |
| 1,694,410 | 1478199814.609569 | 0350 | 8 | 05 20 14 68 74 00 00 2d | R | Normal | 79.97 |
| 1,694,411 | 1478199814.614946 | 0000 | 8 | 00 00 00 00 00 00 00 00 | T | DoS | 11.04 |
| 1,694,412 | 1478199814.620604 | 0440 | 8 | ff 00 00 00 ff cb 08 00 | R | Normal | 109.67 |
| 1,694,413 | 1478199814.625974 | 0131 | 8 | fb 7f 00 00 52 7f 00 cc | R | Normal | 33.01 |
| 1,694,414 | 1478199814.631406 | 04f0 | 8 | 00 00 00 80 00 69 d1 13 | R | Normal | 222.94 |
| 1,694,415 | 1478199814.637338 | 0329 | 8 | 86 b7 7f 14 11 20 00 14 | R | Normal | 108.23 |
| 1,694,416 | 1478199814.642728 | 0000 | 8 | 00 00 00 00 00 00 00 00 | T | DoS | 27.78 |
| 1,694,417 | 1478199814.648402 | 04f0 | 8 | 00 00 00 80 00 69 d1 13 | R | Normal | 17.00 |
| 1,694,418 | 1478199814.653667 | 0000 | 8 | 00 00 00 00 00 00 00 00 | T | DoS | 10.94 |
| 1,694,419 | 1478199814.659320 | 0350 | 8 | 05 20 64 68 74 00 00 5d | R | Normal | 49.75 |
| 1,694,420 | 1478199814.665128 | 0131 | 8 | 05 80 00 00 53 7f 04 96 | R | Normal | 39.15 |
| 1,694,421 | 1478199814.670539 | 043f | 8 | 00 40 60 ff 7e cc 08 00 | R | Normal | 139.94 |
| 1,694,425 | 1478199814.697896 | 0000 | 8 | 00 00 00 00 00 00 00 00 | T | DoS | 44.23 |

## 5. Attaque manquée — fichier Gear, t = 9.9 s après le début du test

- Messages dans la fenêtre : 187 (dont 1 étiquetés attaque « T »)
- Messages jugés suspects par la forêt : 1 (alerte forêt si ≥ 6)
- Score LOF : 12.75 (alerte LOF si > 13.42)
- IDs différents : 24, IDs inconnus : 0, messages en avance : 1%, DLC anormaux : 0, plus petit rapport à la période : 0.02

| ligne CSV | horodatage | ID | DLC | données | étiquette | forêt | Δt même ID (ms) |
|---:|---:|:---:|:---:|:---|:---:|:---:|---:|
| 1,622,054 | 1478194104.945690 | 043f | 8 | 10 40 60 ff 7b 95 0b 00 | R | Normal | 0.24 |
| 1,622,055 | 1478194104.945926 | 043f | 8 | 01 45 60 ff 6b 00 00 00 | T | Gear | 0.24 |
| 1,622,056 | 1478194104.946179 | 0440 | 8 | ff 00 00 00 ff 95 0b 00 | R | Normal | 9.60 |
| 1,622,057 | 1478194104.946421 | 04f0 | 8 | 00 00 00 80 00 67 d1 13 | R | Normal | 19.94 |
| 1,622,058 | 1478194104.946659 | 0545 | 8 | d8 6a 00 8b 00 00 00 00 | R | Normal | 10.56 |
| 1,622,059 | 1478194104.948464 | 02c0 | 8 | 15 00 00 00 00 00 00 00 | R | Normal | 9.99 |
| 1,622,060 | 1478194104.948692 | 0350 | 8 | 05 20 b4 68 72 00 00 8b | R | Normal | 9.99 |
| 1,622,061 | 1478194104.950436 | 0430 | 8 | 00 00 00 00 00 00 00 00 | R | Normal | 19.96 |
| 1,622,062 | 1478194104.950679 | 04b1 | 8 | 00 00 00 00 00 00 00 00 | R | Normal | 19.96 |
| 1,622,063 | 1478194104.950926 | 01f1 | 8 | 08 00 00 00 00 00 00 00 | R | Normal | 19.96 |
| 1,622,064 | 1478194104.951165 | 0153 | 8 | 00 21 10 ff 00 ff 00 00 | R | Normal | 10.48 |
| 1,622,065 | 1478194104.951414 | 0002 | 8 | 00 00 00 00 00 00 00 0a | R | Normal | 10.99 |
| 1,622,066 | 1478194104.952497 | 0130 | 8 | 11 80 00 ff 09 80 00 a2 | R | Normal | 11.01 |
| 1,622,067 | 1478194104.952728 | 0131 | 8 | e9 7f 00 00 27 7f 00 0e | R | Normal | 11.01 |
