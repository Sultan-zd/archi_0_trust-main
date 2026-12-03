# Résultats de l'évaluation

10000 demandes par mode (5200 normales, 4800 attaques), 100 comptes par mode, graine 42, durée 3321 s, 2026-12-02T18:13:22+00:00.

## Indicateurs globaux (article, section 4.5)

| Indicateur | Avec IA | Sans IA |
|---|---|---|
| Exactitude | 84,3 % | 81,7 % |
| FAR (attaques acceptées) | 18,9 % | 37,5 % |
| FRR (demandes normales refusées) | 12,8 % | 0,6 % |
| Demandes normales avec MFA (gêne) | 11,3 % | 12,3 % |
| ADR (part de DENY) | 42,1 % | 25,8 % |
| Attaques arrêtées par DENY | 73,8 % | 53,2 % |
| Attaques arrêtées par la MFA seulement | 7,3 % | 9,3 % |
| Ratio de sessions valides | 85,5 % | 85,5 % |
| Risque moyen : normal / attaque | 29.4 / 63.6 | 18.7 / 44.2 |
| Pénalité moyenne d'historique (demandes normales) | +18.88 | +18.09 |

## Attaques bloquées, par type

| Type d'attaque | Avec IA | Sans IA |
|---|---|---|
| Rejeu | 100,0 % | 100,0 % |
| Usurpation d'appareil | 60,6 % | 53,4 % |
| Élévation de privilège | 100,0 % | 100,0 % |
| Géolocalisation | 100,0 % | 100,0 % |
| Heures inhabituelles | 25,9 % | 16,0 % |
| Attaque réseau (DoS, scan) | 100,0 % | 5,9 % |

## Par rôle

| Rôle | Normales acceptées (avec / sans IA) | Attaques acceptées (avec / sans IA) |
|---|---|---|
| Admin | 86,0 % / 96,4 % | 14,5 % / 27,7 % |
| Fleet | 87,9 % / 100,0 % | 11,8 % / 32,3 % |
| User | 87,3 % / 100,0 % | 21,2 % / 40,3 % |

## Temps de réponse

| Mesure | Avec IA (moyenne / 95e centile) | Sans IA (moyenne / 95e centile) |
|---|---|---|
| Décision complète (latence) | 139 ms / 196 ms | 125 ms / 180 ms |
| Calcul de l'IA | 13 ms / 19 ms | 0 ms / 0 ms |
| Évaluation de la politique (PET) | 12 ms / 17 ms | 12 ms / 18 ms |
| Écriture sur la blockchain | 37 ms / 50 ms | 37 ms / 51 ms |

## Ce que l'IA change

- Fréquence de correction par l'IA : **16,4 %** des demandes ont une décision différente.
- Décisions rendues justes par l'IA : **890** ; rendues fausses : **637**.

## Graphiques

![Indicateurs](1_indicateurs.png)
![Attaques bloquées](2_attaques.png)
![Scores de risque](3_risque.png)
![Temps de réponse](4_latence.png)
![Exactitude au fil des sessions](5_exactitude.png)

## Comment lire ces chiffres (à reprendre dans le rapport)

- Une attaque est « bloquée » par un DENY **ou une MFA** (l'attaquant n'a pas le téléphone) ; une demande normale n'est « refusée » que par un DENY.
- L'IA analyse 75 flux réseau réels distincts (CICEVSE2024), réutilisés d'une demande à l'autre : ses résultats sur le trafic ne valent que pour ces flux.
- Les demandes sont générées par script : ce n'est pas du trafic d'utilisateurs réels.
- La latence est mesurée sur la route de décision, sans la vérification du jeton Keycloak ni le backend Java.
