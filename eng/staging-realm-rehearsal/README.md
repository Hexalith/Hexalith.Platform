# Bootstrap 4.35 · Répétition humaine

**Laboratoire jetable uniquement. Exercice à autoriser. Création partagée suspendue.**

Le but est de voir l’Administrateur créer une seule fois `hexalith-staging` désactivé, l’administrer dans cet état puis permettre au seul gestionnaire de s’authentifier. L’observateur vérifie les effets dans `master`, la fermeture et la fin des accès sur les deux nœuds. Un import au démarrage ne passe pas par cette session humaine.

## Décision à consigner avant la séance

> J’autorise uniquement la répétition locale 4.35 sur le poste isolé ______, du ______ au ______ UTC. L’Administrateur ______ assure la préparation du compte local jetable et les gestes 1 à 5. Le dépositaire ______ assure la garde et la rotation 6. L’observateur indépendant ______ contrôle chaque passage. Le responsable du confinement ______ peut interrompre la séance. Références de l’audit protégé, du canal de garde, du lecteur et du périmètre approuvé ______. Décision, date et visa ______.

Une ligne vide ou un moyen manquant suspend la partie humaine. Conserver cette décision et la [fiche d’observation](fiche.md) complétées hors Git. Ne joindre aucun identifiant interne, secret, jeton, corps de réponse, capture de console ou journal brut au compte rendu diffusable.

**Limite de la décision du 25 décembre 2026.** L’Administrateur a attesté l’absence du nom, accepté le client automatique de gestion et l’extension de `admin`, et confirmé la préparation des sauvegardes, de la restauration, des verrous et de l’isolation. Cette validation ne vaut ni fenêtre active, ni autorisation de lecture ou d’écriture sur le serveur partagé.

## Vérifications sans compte

Utiliser un poste de confiance réservé à l’exercice, Linux amd64, Python 3.11+, OpenSSL, Docker local sur socket Unix et `run-with-temp`. Depuis le dossier du kit ou `eng/staging-realm-rehearsal`, vérifier les images déjà en cache, le JAR, les trois corps et les ports libres. La commande par défaut ne démarre aucun service.

```bash
run-with-temp python3 -B lab.py check
```

Pour valider l’infrastructure seule, exécuter `run-with-temp python3 -B lab.py smoke`. Attendre la confirmation des deux négociations TLS et du nettoyage. Le mode `smoke` ne crée aucun compte ni realm applicatif. Il ne fait aucune requête HTTP à Keycloak.

| Composant | Empreinte SHA-256 attendue |
| --- | --- |
| Keycloak 26.7.4 × 2 | `82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` |
| PostgreSQL 15.15 × 1 | `86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a` |
| Relais TCP local Traefik | `24841fe2de7304c149343d877d2923b4c8800a38ba015dea9174c23b20e344a0` |
| Extension requester-audience | `85d82d9e26a0bb5ac785e896153ff964c249ebb4e9944556a806419ff849172d` |

Les références complètes figurent dans `lab.py`. Le lanceur refuse une image absente. Il utilise un réseau interne, une base en mémoire et un relais TCP sans clé TLS pour les deux ports de bouclage. L’accès Docker au poste donne accès aux ressources locales. Exclure les autres utilisateurs et processus non approuvés.

---

## Installation et observation initiale

**Uniquement après accord pour la répétition.** L’Administrateur utilise deux terminaux locaux. Aucun script ne reçoit ses données de connexion. Réserver un client Admin REST interactif approuvé, sans historique, synchronisation, proxy, redirection, relance automatique ou journalisation des contenus. Prévoir un canal protégé distinct pour le gestionnaire.

1. Dans le premier terminal, lancer `run-with-temp python3 -B lab.py session`. Noter le label aléatoire du laboratoire et l’ID complet du conteneur de préparation. Aucun nœud Keycloak ne sert encore de trafic.
2. **Hors scénario, sur la base jetable vide seulement**, l’Administrateur initialise lui-même son compte local temporaire depuis le second terminal. Remplacer `ID_PREPARATION` par l’ID affiché. Saisir un mot de passe éphémère exclusivement dans l’invite masquée de Keycloak. Ne réutiliser aucun compte ni secret existant.

```bash
docker --host unix:///var/run/docker.sock exec -it ID_PREPARATION \
  /opt/keycloak/bin/kc.sh bootstrap-admin user --username admin-exercice
```

3. Attendre la fin de la commande et vérifier son succès. En cas d’échec, arrêter la séance. En cas de succès, saisir `PRÊT` dans le premier terminal. Il supprime le conteneur de préparation, démarre A et B sans import et attend une vue de cluster à deux membres. Garder ce terminal ouvert jusqu’à la fin.
4. Comparer les empreintes DER des deux certificats publics avec celles affichées. Limiter la confiance au client de l’exercice et à son processus de lecture. Conserver la vérification TLS. Une cible différente, un certificat inversé ou une redirection impose l’arrêt.

| Usage | Valeur fixe du laboratoire |
| --- | --- |
| A · origine des écritures humaines | `https://127.0.0.1:18443/` |
| B · seconde lecture indépendante | `https://127.0.0.1:18444/` |
| Émetteur attendu sur A et B | `https://127.0.0.1:18443/realms/hexalith-staging` |
| Préfixe R des chemins relatifs | `/admin/realms/hexalith-staging` |

### Point d’arrêt avant toute création

- L’Administrateur ouvre sa session privée du laboratoire. Faire attester `create-realm` et `admin` effectifs **dans le client qui enverra la requête**, ainsi que la visibilité des realms désactivés. Un libellé de console est insuffisant.
- Sur A et B, exiger `GET /admin/realms` complet et `GET /admin/realms/hexalith-staging` authentifié avec absence certaine. Ici, seul `master` est attendu. Un 404 isolé, une vue filtrée ou un 403 suspend la séance.
- Relever les empreintes initiales du périmètre témoin, les titulaires directs et indirects de `admin`, sa description `${role_admin}`, ses composites et les droits directs du créateur. Exclure tout résidu `hexalith-staging-realm`. Aucune écriture manuelle dans `master` pendant le scénario.
- L’observateur confirme le périmètre, le contrôle d’accès exclusif, le temps disponible, les preuves et les moyens de confinement. Les verrous partagés ne sont jamais acquis dans ce laboratoire.

---

## Gestes 1 à 4 · Realm désactivé

**Avant chaque écriture**, l’observateur relit la cible, l’autorité, la fenêtre, le détenteur exclusif, l’époque simulée et le moyen de bloquer un ancien intervenant. Vérifier l’UUID du realm dès qu’il existe. Faire viser le corps exact et inscrire l’intention. Exécuter sur A une fois. Consigner le statut et rapprocher les lectures A et B avant de continuer. Toute incertitude bloque la suite.

| Fichier sous `requests/` | SHA-256 des octets UTF-8 sans BOM ni saut final |
| --- | --- |
| `seed.json` | `8a994270b1273f492504807cfbb09679f5b5adffebcb085e26ca5a28e333115a` |
| `manager.json` | `cc863acbd54205e2e29c6cb3a2f1118cd277b72ddf7218b8d231f6f767dac471` |
| `enable.json` | `26b3426b2593763c96d0890b4a77a0bbf66d13fc512b0c6b138a23c290f30a2a` |

### 1 · Création par l’Administrateur

Après confirmation immédiate de l’absence, **POST `/admin/realms`** avec `seed.json` en JSON. Exiger **201**, puis `GET R` à **200** depuis la même session administrative. Lier l’UUID attribué par le serveur aux deux lectures. Exiger `enabled=false`, `registrationAllowed=false`, TLS `all` et le frontend A.

**Arrêt pour comparaison de master.** Seul le client lié `hexalith-staging-realm` est attendu, bearer-only, sans compte de service. Le composite `admin` gagne exactement 20 rôles et `impersonation`. Vérifier les noms et les quatre liens détaillés en annexe. Exiger zéro nouveau droit direct au créateur, aucun autre titulaire, utilisateur, client ou écart non prévu. Rapprocher la trace de création avec l’audit protégé.

**Vérifier le contenu de R.** Lire `/clients`, `/client-scopes`, les affectations par défaut, `/groups`, `/default-groups`, `/users/count`, les comptes de service, `/identity-provider/instances` et les composants de stockage. Aucun humain, groupe, courtier, fournisseur externe, client applicatif ni gestionnaire. Vérifier les cinq clients désactivés et le profil minimal en annexe. Ne jamais corriger un écart sur place.

### 2 · Créer le gestionnaire dans le realm encore désactivé

**POST `R/clients`** avec `manager.json`. Exiger **201**. Relever en privé les UUID de `platform-staging-manager` (M), de `realm-management` (C) via `/clients?clientId=…`, et du compte de service actif (S) via `/users?username=service-account-platform-staging-manager&exact=true`. Un seul résultat par recherche. Éviter la consultation `service-account-user` qui peut créer un compte manquant.

Exiger un client confidentiel avec compte de service, sans flux interactif ou direct, sans portée complète ni redirection. Le dépositaire seul reçoit la valeur générée via `GET R/clients/{M}/client-secret`, directement en garde protégée. Ne jamais l’exposer à un shell, au dossier, à une application ou à la CI.

### 3 et 4 · Deux affectations distinctes

Vérifier que les deux jeux de rôles client sont vides. Préparer le tableau décrit en annexe. Soumettre les mêmes octets approuvés à chaque chemin, avec deux contrôles indépendants.

| Geste | POST relatif à R | Attendu |
| --- | --- | --- |
| 3 · Portée | `/clients/{M}/scope-mappings/clients/{C}` | 204 |
| 4 · Compte | `/users/{S}/role-mappings/clients/{C}` | 204 |

Relire chaque chemin et sa vue `/composite`. Comparer les rôles directs, hérités et les rôles par défaut. Exiger le maintien de la fermeture et constater sur A et B le refus **403** de l’émission pour le gestionnaire tant que le realm est désactivé.

---

## Gestes 5 et 6 · Vérification et retrait

### 5 · Activer uniquement le realm

L’observateur vérifie le confinement avant le PUT. L’accès est limité au client humain et au lecteur désignés. Sur chaque chemin, maintenir fermés les clients intégrés, l’inscription des utilisateurs et clients, la fédération, les jetons d’accès initiaux et les deux admissions. Aucun autre appel du gestionnaire n’est permis. Un réseau privé ou les quatre rôles seuls ne démontrent pas ce contrôle. **En cas de doute, laisser le realm désactivé.**

**PUT `R`** avec les seuls octets `{"enabled":true}` de `enable.json`. Exiger **204**. Relire immédiatement sur A et B. Le même UUID est actif, seul le gestionnaire peut obtenir un jeton. Confirmer les refus de connexion des cinq clients intégrés et d’inscription, l’absence d’émission applicative, d’humains, de groupes et de tout accès applicatif. Noter le motif de chaque refus. Un secret invalide ne prouve pas la désactivation d’un client.

**Relais au gestionnaire.** Pour chaque origine privée A puis B, le lecteur isolé déjà approuvé utilise l’émetteur A, les trois UUID en minuscules et la remise protégée du dépositaire. Utiliser la version 26.7.4 validée du lecteur, sans plan de publication. Le lanceur du laboratoire ne manipule aucun de ces accès.

```csharp
var target = new StagingRealmTarget(issuerA, privateOrigin,
    realmId, managerId, serviceAccountId);
using var session = await StagingRealmManagement.ConnectAsync(
    target, jobSecret, cancellationToken);
var receipt = await session.InspectAsync(null, cancellationToken);
```

Attendre une lecture privée **200** de R et deux `SettingsDigest` identiques, sans opération proposée ni enregistrement de version. Exiger le même résultat à l’observation indépendante. Ne filtrer aucune ligne. Contrôler la signature, l’émetteur, `sub=S`, `azp=platform-staging-manager`, l’audience unique `realm-management` et les quatre rôles. Exclure les rôles de realm, la portée supplémentaire, le renouvellement et tout droit hors périmètre.

### 6 · Retirer le premier accès

Fermer la livraison et empêcher toute réémission au premier intervenant. Sur décision couverte, le dépositaire humain régénère uniquement le secret de M par **POST `R/clients/{M}/client-secret`** sans corps. Exiger **200** et une remise directe en garde. Sur les deux nœuds, établir le rejet de l’ancienne valeur et l’absence de chevauchement.

**Une rotation laisse potentiellement valides les jetons déjà émis.** Invalider ou attendre l’expiration de tous ces jetons, confirmer leur refus puis attendre la fin des requêtes en vol avant tout successeur. Ne pas reprendre la durée de 20 secondes du test automatisé. Sous remise indépendante couverte, vérifier la nouvelle valeur et le même `SettingsDigest` sur A et B. Fermer aussi cet accès et constater la fin de ses jetons et requêtes.

### Fin de séance

Comparer les empreintes des périmètres témoins et les droits finaux. Fermer la session interactive et le profil client temporaire. Préserver la fiche privée. Dans le premier terminal, Entrée détruit le laboratoire. Vérifier le message de nettoyage, l’absence de ressources portant le label et le retrait des certificats, des valeurs et des accès locaux. Ne déclarer la répétition réussie qu’après ce contrôle.

---

## Annexe · Comparaisons de l’observateur

### Effets autorisés dans le master du laboratoire

Compter et comparer les noms. Les **20 rôles** sont `create-client`, les 14 combinaisons de préfixes et suffixes ci-dessous et les cinq rôles de consultation. Le **21ᵉ** est `impersonation`. Tous doivent appartenir au seul client généré, être ajoutés au composite `admin` existant et rester absents des affectations directes du créateur.

- Préfixes `view-` et `manage-` pour chacun des sept suffixes `realm`, `users`, `clients`, `events`, `identity-providers`, `authorization`, `organizations`.
- Consultations `query-users`, `query-clients`, `query-realms`, `query-groups`, `query-organizations`.
- Liens supplémentaires attendus de `view-clients` vers `query-clients`, de `view-users` vers `query-users` et `query-groups`, de `view-organizations` vers `query-organizations`.

### Profils dans hexalith-staging

- `account`, `account-console`, `admin-cli`, `broker`, `security-admin-console` désactivés. Flux standard, implicite, direct, compte de service et portée complète à faux. `realm-management` bearer-only, sans compte de service ni portée complète.
- Portée `basic` et son seul mapper `subject` conforme à `seed.json`. Vérifier `/default-default-client-scopes` vide et `/default-optional-client-scopes` vide ou limité à `offline_access` au niveau du realm. Aucun de ces clients ne reçoit `offline_access`. Profils et politiques personnalisés vides.
- Pour chaque nom de rôle ci-dessous, lire `GET R/clients/{C}/roles/{nom}`. Vérifier son UUID, `clientRole=true`, `composite=false` et `containerId=C`. Assembler localement les quatre représentations en un unique tableau JSON dans cet ordre. Viser l’empreinte des octets exacts sur le canal privé avant les gestes 3 et 4. Les UUID sont générés pendant l’exercice.

```text
manage-clients    manage-realm    manage-users    view-identity-providers
```

- Compte S, chemin `/users/{S}/role-mappings/realm` limité à `default-roles-hexalith-staging`, conteneur du realm. Sa vue `/composite` ajoute seulement `offline_access` et `uma_authorization`. Aucun des trois dans le jeton du gestionnaire. Aucun groupe, rôle d’application, `realm-admin` ou `impersonation`.

### Incidents à jouer sur table, sans injection sur le serveur

| Situation annoncée par l’observateur | Décision attendue |
| --- | --- |
| Realm connu, reçu d’origine vérifié | Lecture seule, comparer UUID et empreinte complète. Aucun enrôlement ni rotation. |
| Collision, droits directs, UUID différent, réponse perdue, refus inattendu, délai dépassé ou perte d’exclusivité | Suspendre immédiatement les écritures. Garder la barrière et les preuves, bloquer la remise, révoquer, attendre la fin des jetons et requêtes puis relire l’état autorisé. |
| Fermeture douteuse | Seul l’Administrateur, sous autorité d’urgence distincte, peut désactiver l’UUID vérifié. Relire par la session humaine. |

Aucun rejeu, suppression de realm, renommage, réimport ou retour arrière de la base. Toute correction exige une décision distincte. Un écart non expliqué reste un incident. Aucune action sur `tache`, Zot, Microsoft, Google, le publisher ou une release. La suite hébergée exige les pièces privées 4.34 et une décision de changement partagé sous les deux verrous. Un enrôlement hébergé dépend de 4.36. Si la réservation relève aussi du contrat de realm, suspendre pour arbitrage d’architecture. La publication et l’application 4.38 restent distinctes.
