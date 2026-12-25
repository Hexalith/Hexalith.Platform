---
title: "Serve 46 private LAN names on node1 within 32 MiB RSS"
ticket: 1
interactive: false
review: "medium"
status: blocked
baseline_revision: "673c7d4d2ec6a5a3de28a47273b5c0a42676b716"
blocked_at: "2026-12-25"
blocked_reason: "Bascule autorisée après les deux pilotes. Le droit de modification des réglages manque dans la session Freebox OS."
---

# DNS privé sur node1 — vérification du 25 décembre 2026

L’Administrateur a approuvé la story, SmartDNS, le démarrage, la plage du LAN
principal et le commit local sur main. Le suivi est passé par `ready-for-dev`
puis `in-progress`.

**Installation validée le 25 décembre 2026.** Après examen des résultats,
l’Administrateur a confirmé la validation de l’installation de SmartDNS sur
node1 avant le test Linux. Les contrôles directs répétés
sur node1 et Windows ont chacun donné 92 réponses A et 184 réponses vides
conformes. Les comparaisons avec la Freebox ont réussi.

**Bascule autorisée le 25 décembre 2026.** L’Administrateur a confirmé que
le poste Linux distinct avait réussi les trois contrôles avant son accord.
Il a autorisé l’appairage temporaire Freebox OS et les adaptations réversibles
des profils DNS de node1 et du pilote Windows, avec sauvegarde et retour
arrière en cas d’échec. Conserver IPv6 et les règles NRPT.

[Installation, pilotes et retour arrière](../../eng/lan-dns/README.md) · [Story](story-serve-private-lan-dns-on-node1.md)

## Vérification préalable et périmètre

- Node1 sous Ubuntu 24.04.3 amd64, systemd 255. Le paquet local proposé est
  SmartDNS 45. Le comparatif privé et les essais sur la cible utilisent
  46.1+dfsg-1build1. Le binaire issu de l’archive Ubuntu a la même empreinte
  avant et après installation. Suivre ses mises à jour manuellement.
- Ruling: extraire uniquement le binaire et sa notice - conserver la version
  qualifiée sans lancer les réglages par défaut du paquet - requalifier
  manuellement les futures mises à jour.
- L’inventaire contient 46 noms uniques. Les octets correspondent à l’empreinte
  de la story. Les plages, noms et relevés des clients restent hors Git.
  Le LAN confirmé est directement connecté. Les règles Calico, NodeLocal,
  libvirt et nftables existantes ne redirigent pas le port demandé.
- La Freebox répond en UDP et TCP alors que le service est absent. Aucun retour
  vers le port 53 de node1 pendant les sondes fraîches. L’ACL exclut aussi
  l’adresse de l’amont. Pas de modification du pare-feu, de systemd-resolved,
  de Kubernetes, du DHCP, des fichiers hosts ou des règles des postes.
- Deux sauvegardes privées correspondent à l’installation de répétition et à
  l’installation finale. Le fichier root `/opt/hexalith-lan-dns/baseline`
  indique la sauvegarde active. Les preuves réseau détaillées sont privées.

## Verification & AC Proof

Chemins relatifs à [eng/lan-dns](../../eng/lan-dns/). « Isolé » désigne
une exécution du vrai binaire dans un espace réseau local avec amont simulé.
« Cible contrôlée » désigne une instance sur la boucle locale de node1.
« Service » désigne l’unité systemd de node1 et la vraie Freebox.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| REQ-01 | smartdns.conf.in:1, manage.py:99 | Service, `manage.py verify`, `ss -lnutp` avant et après reprise | Conforme. Seules les deux écoutes SmartDNS UDP et TCP sur 192.168.1.30:53. Démarrage automatique et Restart=on-failure. |
| REQ-02 | lan_dns.py:30, probe.py:58 | Windows direct, source exclue sur node1, observation de l’amont, qualify.py:61 | Conforme aux sources testées. Réponses au pilote. Refus ou silence sur les deux transports pour la source exclue, aucune des questions exclues observée vers la Freebox. |
| REQ-03 | lan_dns.py:44, probe.py:49 | Service et Windows, 46 noms en UDP et TCP avec casse et point final | 92/92 réponses A contiennent seulement 192.168.1.30. |
| REQ-04 | lan_dns.py:44, probe.py:40 | Même passe sur le service et Windows | 184/184 réponses AAAA et HTTPS en NOERROR sans réponse. |
| REQ-05 | qualify.py:61 | Amont contrôlé puis déconnecté, capture côté Freebox sur le service | Les 276 réponses restent conformes en isolation. Zéro question locale vue par l’amont contrôlé. Aucun nom privé dans la capture ciblée du service. |
| REQ-06 | smartdns.conf.in:3, qualify.py:116 | Configuration réellement déployée comparée par empreinte, trace réseau, coupure, cache | Amont unique vérifié. Échec sur nouveau nom après coupure. Seul l’amont contrôlé reçoit les requêtes. Deux lectures Internet UDP et TCP sur le service, une seule requête correspondante vue vers la Freebox. |
| REQ-07 | qualify.py:32, probe.py:102 | 147 témoins à froid puis répétés, comparaison directe Freebox depuis node1 et Windows | Codes et enregistrements identiques hors TTL. MX, TXT, descendants des deux zones, plusieurs A, AAAA, indices HTTPS, PTR, nom interne, NXDOMAIN. |
| REQ-08 | qualify.py:56 | Cible contrôlée, 1 000 A positifs distincts UDP séquentiels, smaps_rollup à +250 ms | Sur node1 avec le binaire installé, 7 708 Kio au repos puis 9 072 Kio (8,86 Mio). En laboratoire local, 9 168 puis 10 384 Kio. Seuil de 32 768 Kio respecté. Sur le service réel, 8 580 Kio hors charge contrôlée. |
| REQ-09 | lan_dns.py:55, qualify.py:142 | Conflits réels de sockets isolés, test_lan_dns.py:76 | Les deux conflits sont refusés. Les propriétaires conservent leurs sockets. Aucun service réel déplacé. |
| REQ-10 | lan_dns.py:14, test_lan_dns.py:52 | Tests de l’entrée de l’installateur avec digest de fixture, puis inventaire réel sur node1 | Refus avant écriture pour manque, ajout, changement d’adresse, substitution à effectif constant, casse et fins de ligne. |
| REQ-11 | cluster.sh:16 | Même pod existant avant, après restart, après retrait et après réinstallation | Sorties identiques, même UID et résolveur, mêmes empreintes des deux Corefiles, même service via NodeLocal et CoreDNS. API native prête. |
| REQ-12 | manage.py:135, service_lab.py:14 | Service, deuxième passage sans réinstallation, restart, uninstall, comparaison et réinstallation. Arrêt forcé en isolation uniquement | Retrait réel réussi avant pilotes. Sockets libérés, résolveur et écouteurs préservés, accès natif indépendant disponible. Reprise automatique testée en laboratoire. Aucun redémarrage de l’hôte. |
| REQ-13 | README.md:180, probe.py:102 | Windows observé et Linux attesté par l’Administrateur | Accord après les deux succès. Chacun a obtenu 92 réponses A et 184 réponses vides conformes et réussi la comparaison avec la Freebox. Le détail des réglages Linux reste à vérifier avec l’opérateur. |
| REQ-14 | README.md:190 | Appairage, lecture HTTPS du DHCP et des réservations, sauvegarde et comparaison | Sauvegarde vérifiée, réservation de node1 confirmée. Diffusion de SmartDNS NOT VERIFIED. Seule la Freebox figure encore dans la liste DNS DHCP. |
| REQ-15 | probe.py:69, README.md:197 | État préalable Windows et annonce IPv6 réellement observée sur le LAN | NOT VERIFIED après bail. Le DNS IPv6 annoncé répond effectivement en UDP et TCP. Le chemin normal doit rester à qualifier. |
| REQ-16 | README.md:202 | Copie privée du fichier hosts Windows et vérification de la proposition hors ligne | 47 associations pour 46 noms, dont un doublon. Aucune suppression active. NOT VERIFIED après bascule. |
| REQ-17 | README.md:219 | Exercice sur table de la procédure sur échec de bail ou de résolution IPv6 | Ordre vérifié sur table. DNS DHCP précédent, restauration hosts, renouvellement et vérification, drainage puis retrait du service. Retour réseau réel NOT VERIFIED. |

## Décision de bascule

- Le pilote Windows réussit les requêtes directes répétées. Les correspondances
  hosts et les règles NRPT masquent potentiellement le chemin normal. Des DNS
  manuels restent en place. Ne pas les modifier sans arbitrage.
- WSL sur le même poste a présenté des délais intermittents pendant des passes
  supplémentaires. Cause indéterminée. Le client natif Windows a ensuite réussi
  trois passes consécutives. WSL ne vaut pas second pilote.
- Le LAN annonce un autre résolveur IPv6 pendant 86 400 secondes. Sa joignabilité
  a été confirmée depuis Windows avec un nom Internet. Cela établit une voie
  de contournement possible. Le futur bail DHCP de node1 pourrait aussi
  changer son résolveur, car son profil accepte le DNS automatique.
- L’API Freebox OS a permis la lecture du DHCP et des réservations. Les sessions
  ouvertes après appairage ne disposent pas du droit `settings`. Aucun essai
  d’écriture DHCP. La répétition hors ligne a restauré la liste originale.
  Les profils réseau actifs et les baux restent inchangés.
- Le contrôle HTTPS des métadonnées publiques de Keycloak depuis le poste
  Windows renvoie HTTP 200 avec l’émetteur attendu. Aucune session ouverte.

## Review

Revue medium en deux passes par deux relecteurs indépendants sur les douze
fichiers du répertoire DNS. Six points retenus et corrigés. Vérification du
digest de configuration, comparaison stable des écouteurs, protection contre
l’arrêt d’une unité tierce, retour arrière à tout échec, séparation des
requêtes explicites et du chemin natif et contrôle de l’adresse et du port
amont en IPv4 et des tentatives IPv6. Aucun constat rejeté.

Dix tests unitaires réussis. `run-with-temp eng/lan-dns/lab.sh "$INV"`
valide le vrai démon, les sockets, la reprise systemd manuelle et automatique
et le retrait isolé. Les contrôles de la cible et les limites sont distingués
dans le tableau. La qualification des postes après bascule et la restauration
du DHCP réel en cas d’échec sont désormais autorisées.
