---
title: "Serve 46 private LAN names on node1 within 32 MiB RSS"
ticket: 1
interactive: false
review: "medium"
status: blocked
baseline_revision: "673c7d4d2ec6a5a3de28a47273b5c0a42676b716"
blocked_at: "2026-12-25"
blocked_reason: "DHCPv4 basculé et vérifié sur les deux pilotes. L’Administrateur reporte le traitement IPv6. REQ-15 et REQ-16 restent ouverts, les fichiers hosts sont conservés."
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

**Bascule DHCPv4 effective le 25 décembre 2026.** La Freebox distribue
uniquement `192.168.1.30` pour le DNS IPv4. Les deux pilotes ont renouvelé
leur bail. Après un premier retour arrière réel, l’Administrateur a demandé
de maintenir la bascule et de reporter IPv6, sans redémarrage de la carte
Windows. Le chemin de résolution normal reste à qualifier. Les entrées
`hosts` sont conservées. La story reste bloquée sur REQ-15 et REQ-16.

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
  l’adresse de l’amont. L’installation initiale a préservé le pare-feu,
  systemd-resolved, Kubernetes, le DHCP et les réglages des postes. Les
  changements ultérieurs de profils et du DHCP sont détaillés ci-dessous.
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
| REQ-02 | lan_dns.py:30, probe.py:60 | Windows direct, source exclue sur node1, observation de l’amont, qualify.py:61 | Conforme aux sources testées. Réponses au pilote. Refus ou silence sur les deux transports pour la source exclue, aucune des questions exclues observée vers la Freebox. |
| REQ-03 | lan_dns.py:44, probe.py:51 | Service et Windows, 46 noms en UDP et TCP avec casse et point final | 92/92 réponses A contiennent seulement 192.168.1.30. |
| REQ-04 | lan_dns.py:44, probe.py:42 | Même passe sur le service et Windows | 184/184 réponses AAAA et HTTPS en NOERROR sans réponse. |
| REQ-05 | qualify.py:61 | Amont contrôlé puis déconnecté, capture côté Freebox sur le service | Les 276 réponses restent conformes en isolation. Zéro question locale vue par l’amont contrôlé. Aucun nom privé dans la capture ciblée du service. |
| REQ-06 | smartdns.conf.in:3, qualify.py:116 | Configuration réellement déployée comparée par empreinte, trace réseau, coupure, cache | Amont unique vérifié. Échec sur nouveau nom après coupure. Seul l’amont contrôlé reçoit les requêtes. Deux lectures Internet UDP et TCP sur le service, une seule requête correspondante vue vers la Freebox. |
| REQ-07 | qualify.py:32, probe.py:132 | 147 témoins à froid puis répétés, comparaison directe Freebox depuis node1 et Windows | Codes et enregistrements identiques hors TTL. MX, TXT, descendants des deux zones, plusieurs A, AAAA, indices HTTPS, PTR, nom interne, NXDOMAIN. |
| REQ-08 | qualify.py:56 | Cible contrôlée, 1 000 A positifs distincts UDP séquentiels, smaps_rollup à +250 ms | Sur node1 avec le binaire installé, 7 708 Kio au repos puis 9 072 Kio (8,86 Mio). En laboratoire local, 9 168 puis 10 384 Kio. Seuil de 32 768 Kio respecté. Sur le service réel, 8 580 Kio hors charge contrôlée. |
| REQ-09 | lan_dns.py:55, qualify.py:142 | Conflits réels de sockets isolés, test_lan_dns.py:76 | Les deux conflits sont refusés. Les propriétaires conservent leurs sockets. Aucun service réel déplacé. |
| REQ-10 | lan_dns.py:14, test_lan_dns.py:52 | Tests de l’entrée de l’installateur avec digest de fixture, puis inventaire réel sur node1 | Refus avant écriture pour manque, ajout, changement d’adresse, substitution à effectif constant, casse et fins de ligne. |
| REQ-11 | cluster.sh:16 | Même pod existant avant, après restart, après retrait, après réinstallation et après bascule DHCP | Sorties identiques, même UID et résolveur, mêmes empreintes des deux Corefiles, même service via NodeLocal et CoreDNS. API native prête. |
| REQ-12 | manage.py:135, service_lab.py:14 | Service, deuxième passage sans réinstallation, restart, uninstall, comparaison et réinstallation. Arrêt forcé en isolation uniquement | Retrait réel réussi avant pilotes. Sockets libérés, résolveur et écouteurs préservés, accès natif indépendant disponible. Reprise automatique testée en laboratoire. Aucun redémarrage de l’hôte. |
| REQ-13 | README.md:180, probe.py:132 | Windows observé et Linux attesté par l’Administrateur | Accord après les deux succès. Chacun a obtenu 92 réponses A et 184 réponses vides conformes et réussi la comparaison avec la Freebox. Le détail des réglages Linux reste à vérifier avec l’opérateur. |
| REQ-14 | README.md:190 | Relecture Freebox OS avant et après, baux renouvelés Windows et Linux | Conforme. Seule la liste DNS DHCPv4 a changé. Les deux pilotes ont reçu 192.168.1.30 seul en IPv4. Vérifié sur Windows, attesté par l’Administrateur sur Linux. |
| REQ-15 | probe.py:71, probe.py:97, README.md:197 | Bail et DNS effectifs Windows, sonde directe des deux pilotes, contrôle `--normal` | Ouvert. IPv4 conforme. Un DNS IPv6 manuel reste actif sur Windows. La résolution normale sans entrées locales reste à vérifier sur les deux postes. IPv6 différé par décision de l’Administrateur. |
| REQ-16 | README.md:202 | Sauvegarde Windows et comparaison octet par octet après bascule | Retrait suspendu. Proposition privée limitée à 47 associations pour 46 noms, dont un doublon. Le fichier actif Windows est identique à sa sauvegarde. Aucun nettoyage demandé au pilote Linux. |
| REQ-17 | README.md:224 | Échec IPv6 réel après le premier renouvellement Windows, rétablissement du DHCP, des DNS manuels et du bail | Retour arrière exécuté dans l’ordre prévu. DHCP et réservations identiques à la sauvegarde, DNS et hosts Windows vérifiés. SmartDNS maintenu. Le pilote Linux n’avait pas encore renouvelé son bail pendant cet essai. Aucun retrait après drainage testé sur le LAN. |

## Décision de bascule

1. Avant toute écriture, sauvegarde privée et vérifiée des paramètres DHCP,
   des réservations, du profil de node1 et des réglages et fichiers Windows.
   Le profil du pont de node1 utilisait les DNS du DHCP. La comparaison de
   Netplan avant activation a limité les différences au serveur DNS, au
   domaine de recherche et à l’option ignorant les DNS automatiques. Le pont
   conserve son adressage DHCP. La relecture par `resolvectl` confirme la
   Freebox et le domaine initial. Le champ NetworkManager `IP4.DOMAIN` était
   vide après application, ce qui a interrompu le premier contrôle. Une
   nouvelle vérification du résolveur actif et du même pod a réussi.
2. La première bascule a modifié la seule liste DNS DHCPv4. Windows a
   obtenu la bonne adresse DNS mais conservait aussi un résolveur IPv6.
   La liste DHCP d’origine a été rétablie et relue avant la restauration
   du poste. La tentative de préparation locale suivante a également été
   annulée avant toute écriture sur la Freebox. Aucune carte redémarrée.
3. Sur instruction de l’Administrateur, la seconde bascule conserve le
   réglage DNS IPv6 initial du poste Windows et les règles NRPT. Seul le
   DNS IPv4 de sa carte LAN est devenu automatique. Le bail et les DNS
   effectifs IPv4 correspondent à SmartDNS. La Freebox reste serveur DHCP
   et passerelle. Tous les autres champs DHCP lus et les réservations sont
   identiques. Aucun changement de configuration du réseau invité.
4. Après bascule, 92 réponses A et 184 réponses vides conformes et
   comparaison Freebox réussie sur node1 et Windows. L’Administrateur
   atteste le renouvellement et la réussite de la sonde directe Linux.
   Le contrôle Windows `--normal` s’arrête comme prévu sur les entrées
   locales. La sonde détecte aussi un autre résolveur IPv6 sur le poste.
   Le LAN annonce aussi un résolveur IPv6 avec une durée de validité de
   86 400 secondes. Sa joignabilité a été vérifiée ponctuellement.
   Le risque de contournement reste ouvert. Aucune preuve de résolution
   normale exclusive par SmartDNS sur les deux postes.
5. Les métadonnées publiques de Keycloak répondent en HTTP 200 avec
   l’émetteur attendu depuis Windows. Accès natif au cluster et DNS du pod
   identiques à la référence. L’appairage temporaire Freebox OS et la
   demande expirée ont été révoqués. Le jeton local a été supprimé.
   Les sauvegardes restent privées hors dépôt.

WSL a présenté des délais intermittents. Les mesures Windows proviennent
du client natif. Le poste Linux distinct est attesté par l’Administrateur.

## Review

Revue medium en deux passes par deux relecteurs indépendants sur les douze
fichiers du répertoire DNS. Six points retenus et corrigés. Vérification du
digest de configuration, comparaison stable des écouteurs, protection contre
l’arrêt d’une unité tierce, retour arrière à tout échec, séparation des
requêtes explicites et du chemin natif et contrôle de l’adresse et du port
amont en IPv4 et des tentatives IPv6. Aucun constat rejeté.

Onze tests unitaires réussis, dont le contrôle de sélection des DNS Windows.
`run-with-temp eng/lan-dns/lab.sh "$INV"`
valide le vrai démon, les sockets, la reprise systemd manuelle et automatique
et le retrait isolé. Les contrôles de la cible et les limites sont distingués
dans le tableau. La sonde finale lit les cartes Windows actives au lieu de
reprendre les paramètres encore inscrits pour des cartes déconnectées.
Le test dédié couvre les DNS IPv6 et les cartes virtuelles.
