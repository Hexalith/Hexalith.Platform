# Fiche d’observation · 4.35

**Exercice local uniquement · Vierge · À conserver hors Git une fois remplie**

Décision et périmètre ______   Date ______   Début et fin autorisés en UTC ______

Administrateur ______   Observateur ______   Dépositaire ______   Confinement ______

Références du laboratoire, des images, du JAR et du lecteur validé __________________

Empreintes TLS A et B, contrôle des deux membres et de PostgreSQL __________________

Audit protégé, état initial, droits effectifs et canal de garde ________________________

### Journal de séance

Une ligne par action. Avant chaque envoi, consigner sur le registre privé l’UTC, l’acteur, la méthode, le chemin, l’empreinte du corps, la cible, la fenêtre, le détenteur, l’époque simulée et le contrôle d’exclusivité. Reporter ci-dessous le statut réel, les références des deux lectures et le visa ou l’arrêt de l’observateur. Une preuve absente reste **non vérifiée**.

| Geste et résultat attendu | UTC | Statut réel | Preuves A / B | Visa ou arrêt |
| --- | --- | --- | --- | --- |
| 0 · Absence certaine, droits et état initial | ____ | ______ | ______ / ______ | ______ |
| 1 · Création unique 201, lecture désactivée 200 | ____ | ______ | ______ / ______ | ______ |
| 1a · Delta master 20 + 1, aucun droit direct ajouté | ____ | ______ | ______ / ______ | ______ |
| 2 · Gestionnaire 201, garde protégée | ____ | ______ | ______ / ______ | ______ |
| 3 · Portée client 204, quatre rôles | ____ | ______ | ______ / ______ | ______ |
| 4 · Compte 204, quatre rôles et héritage contrôlé | ____ | ______ | ______ / ______ | ______ |
| 4a · Gestionnaire refusé 403 avant activation | ____ | ______ | ______ / ______ | ______ |
| 5 · Activation du seul realm 204, refus applicatifs | ____ | ______ | ______ / ______ | ______ |
| 5a · Lecture 200 du même UUID, état vide | ____ | ______ | ______ / ______ | ______ |
| 6 · Rotation 200, ancienne valeur refusée | ____ | ______ | ______ / ______ | ______ |
| 6a · Jetons expirés ou révoqués, requêtes terminées | ____ | ______ | ______ / ______ | ______ |
| 6b · Même état après rotation, dernier accès retiré | ____ | ______ | ______ / ______ | ______ |
| Fin · Audit, fermeture des sessions et destruction | ____ | ______ | ______ / ______ | ______ |

### Rapprochement et décision

Références privées des UUID du realm, de M, S, C et du tableau de rôles ______________

Références des empreintes de paramètres A et B avant et après rotation ______________

Comparaison des témoins, refus observés et fin des accès _________________________

Scénarios sur table, écarts, dernier geste certain, décision et responsable ____________

Fin UTC ______   Nettoyage vérifié par ______   Référence du dossier privé __________

**Verdict local**  ☐ Non joué   ☐ Interrompu   ☐ Incomplet   ☐ Réussi et vérifié

Visa de l’Administrateur ______   Visa de l’observateur indépendant ______

Le verdict concerne exclusivement le laboratoire. Il ne constitue pas un reçu d’exécution hébergée, une approbation 4.38 ou une qualification 4.19.
