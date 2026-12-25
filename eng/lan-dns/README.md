# DNS privé de node1

Le service natif `hexalith-lan-dns.service` écoute sur `192.168.1.30:53` en UDP et TCP.
La Freebox reste le seul amont et le seul serveur DHCP. Aucun script ici ne modifie le
DHCP, le pare-feu, le résolveur de l’hôte, les postes ou les objets Kubernetes.

L’inventaire, les CIDR confirmés par l’Administrateur, les relevés des postes et les
sauvegardes restent privés et hors Git. Utiliser un répertoire privé de mode 0700,
des fichiers de mode 0600 et une session d’administration indépendante par IP.
Les sorties de diagnostic, de `dig` et de capture peuvent contenir des noms privés.

## Profil et maintenance

- Ubuntu 24.04 amd64 sur node1 propose la version 45. Pour reproduire le comparatif,
  [fetch.sh](fetch.sh) extrait le binaire 46.1+dfsg-1build1 de l’archive Ubuntu 26.04
  et sa notice après contrôle SHA-256 du paquet. Aucune source APT ajoutée, aucun
  script de paquet exécuté. L’installateur vérifie aussi le binaire. Les mises à jour
  sont manuelles. Pour chaque évolution, vérifier les empreintes avec un index Ubuntu
  signé, relancer les essais et prévoir une fenêtre de retrait après drainage des baux.
- [lan_dns.py](lan_dns.py) vérifie les octets de l’inventaire avant tout changement.
  Le [modèle](smartdns.conf.in) utilise la [syntaxe exacte](https://pymumu.github.io/smartdns/en/config/domain-address/)
  et les [directives SmartDNS](https://pymumu.github.io/smartdns/en/configuration/).
  Un groupe dédié écarte le nom interne de SmartDNS. Les deux règles par nom
  imposent A privé et NOERROR vide pour AAAA et HTTPS. Les autres types passent à
  l’amont, y compris les PTR privés. Les tests de vitesse, le préchargement, les
  réponses expirées et la persistance du cache sont désactivés.
- Seuls les préfixes IPv4 confirmés, inclus dans le réseau directement connecté,
  sont admis. Inclure node1 pour les contrôles. L’ACL soustrait la Freebox pour
  refuser les requêtes en retour. Aucun DNS secondaire. Un invité traduit vers
  une adresse autorisée serait indiscernable du LAN. Vérifier l’isolement invité.
- Le compte dynamique systemd reçoit la configuration par `LoadCredential`.
  La seule capacité ajoutée permet l’écoute sur un port privilégié. La limite
  de 32 Mio concerne la mesure RSS après la charge spécifiée. Elle ne constitue
  pas une garantie au pic de trafic.

## Essais reproductibles

Depuis la racine du dépôt sous Linux, définir `INV` avec le chemin absolu privé.
La suite isolée demande `uv`, Python 3.11+, curl, dpkg-deb, strace, iproute2,
util-linux, sudo et systemd. Elle télécharge les dépendances avant l’isolation,
crée uniquement un espace de noms réseau sans sortie et une unité transitoire
de test, puis les libère.

```bash
run-with-temp python3 -B -m unittest discover -s eng/lan-dns -v
sudo -v
run-with-temp eng/lan-dns/lab.sh "$INV"
```

[qualify.py](qualify.py) peut aussi tourner sans privilèges sur node1 avec
`uv run --script qualify.py pkg/smartdns "$INV"` ou avec Python et dnspython 2.8.0
déjà disponibles. Il utilise alors uniquement la boucle locale sur les ports
15553 et 15554. L’amont contrôlé répond positivement à 1 000 A distincts.
Le test lit la RSS du processus SmartDNS seul au repos et 250 ms après la
dernière réponse. Il vérifie le cache, les réponses à froid et répétées,
l’absence de fuite, la coupure de l’amont et les refus. Ce test n’atteste
pas la disponibilité du service LAN.

## Préparation et installation

Depuis le poste d’administration, choisir un pod existant dans kube-system
disposant de cat et nslookup. Conserver ce pod et le contexte natif pour tous les
contrôles. Enregistrer les sorties dans un répertoire privé hors dépôt.

```bash
umask 077
export POD=$(kubectl -n kube-system get pod -l app=localpv-provisioner -o jsonpath='{.items[0].metadata.name}')
eng/lan-dns/cluster.sh "$POD" > "$PRIVATE/cluster.before"
```

Sur node1, copier les scripts, le modèle, l’unité et l’inventaire par SSH
dans un répertoire privé, puis s’y placer. Vérifier l’identité de l’hôte,
l’adresse réservée, le réseau principal, les sources et l’absence de redirection
du port 53. Ne jamais déduire une autorisation du masque observé.
Définir `INV` et `LAN` avec le chemin privé et le CIDR confirmé.
Répéter `--lan` pour chaque plage si nécessaire.

```bash
umask 077
hostname
ip -4 addr
ip route get 192.168.1.254
resolvectl status
sudo ss -lnutp 'sport = :53'
sudo iptables-save
sudo nft list ruleset
./fetch.sh pkg  # une seule fois dans un nouveau répertoire
sudo python3 -B manage.py check "$INV" pkg --lan "$LAN"
```

Refuser tout conflit, DNAT inattendu, ouverture hors LAN, retour de requête
depuis la Freebox ou échec de la sonde. Le contrôle observe pendant deux
requêtes fraîches UDP et TCP les paquets entrants de la Freebox à destination
du port 53. Confirmer aussi l’amont de la Freebox dans son interface. Arrêter
si la politique de routage est ambiguë. Ne jamais vider une table du pare-feu.

```bash
sudo python3 -B manage.py install "$INV" pkg --lan "$LAN"
sudo systemctl restart hexalith-lan-dns.service
sudo python3 -B manage.py verify
sudo systemctl show hexalith-lan-dns.service -p MainPID -p Restart -p NRestarts
sudo journalctl -u hexalith-lan-dns.service --since today --no-pager
```

L’installation sauvegarde les états accessibles dans `/var/backups/lan-dns-*`
avant la première écriture sous `/opt` et `/etc/systemd/system`. Elle refuse
une unité étrangère et un contenu différent. Un second passage identique
contrôle le service sans redémarrage. Un échec d’activation déclenche le retrait
des fichiers créés. Conserver le répertoire de gestion privé pour le retrait.
Si le démarrage échoue, vérifier le bail, les conflits et le journal avant toute reprise.

Répéter `cluster.sh` vers un fichier distinct et comparer avec `cmp` après
installation, redémarrage et retrait. Vérifier aussi l’accès de gestion indépendant
et l’accès Keycloak habituel, sans changer le routage. Comparer les sockets
et le résolveur de l’hôte. Vérifier une source exclue sur node1 pendant une
observation limitée des requêtes vers la Freebox. Exiger refus ou silence en
UDP et TCP et aucune question correspondante vers l’amont.

```bash
uv run --script probe.py "$INV"
uv run --script probe.py "$INV" --excluded-source 127.0.0.1
```

## Deux postes pilotes distincts avant DHCP

Choisir un Windows et un Linux physiques ou virtuels distincts avec leur propre
bail sur le réseau principal. WSL sur le poste Windows ne compte pas comme
second poste. Depuis le répertoire des scripts, fournir l’inventaire privé
validé, Python 3.11+ et uv. Les requêtes directes de [probe.py](probe.py)
ignorent les fichiers hosts. Elles contrôlent les 46 noms, un voisin non listé,
un nom Internet et les MX/TXT de l’apex par comparaison avec la Freebox.
Un écart, même dû à une rotation de réponses, demande une vérification.

### Windows PowerShell

```powershell
$Inv = Read-Host "Chemin privé de l'inventaire"
Get-NetIPConfiguration
Get-DnsClientServerAddress
Get-DnsClientNrptPolicy -Effective
Get-DnsClientNrptRule
Get-NetIPInterface -AddressFamily IPv6
netsh interface ipv4 show dnsservers
netsh interface ipv6 show dnsservers
netsh interface ipv6 show interfaces
Get-Content "$env:windir\System32\drivers\etc\hosts"
ipconfig /all
uv run --script .\probe.py $Inv
if ($LASTEXITCODE) { throw "Échec pilote Windows" }
```

Comparer aussi les valeurs NameServer et DhcpNameServer des interfaces
Tcpip et Tcpip6 sous HKLM. Vérifier VPN, DNS chiffré et
[NRPT effective](https://learn.microsoft.com/en-us/powershell/module/dnsclient/get-dnsclientnrptpolicy).
Observer dans Wireshark sur l’interface LAN les annonces avec
`icmpv6.type == 134 || dhcpv6 || dhcp || dns` et relever RDNSS, option 23
DHCPv6, option 6 DHCPv4 et destinataire des requêtes. Préserver les règles.

### Linux

```bash
ip route get 192.168.1.30
ip -6 route
resolvectl status
cat /etc/resolv.conf /etc/hosts
grep '^hosts:' /etc/nsswitch.conf
nmcli device show "$IFACE"
nmcli -f ipv4.method,ipv4.dns,ipv4.ignore-auto-dns,ipv6.method,ipv6.dns,ipv6.ignore-auto-dns connection show "$CONNECTION"
uv run --script probe.py "$INV"
sudo tcpdump -pni "$IFACE" -vv 'icmp6 and ip6[40] == 134 or udp port 546 or udp port 67 or port 53'
```

Renseigner l’interface et la connexion actives. Adapter la lecture au gestionnaire
réseau installé. Observer un cycle d’annonces complet sur chaque poste. Relever
les [serveurs RDNSS](https://www.rfc-editor.org/rfc/rfc8106.html#section-5.1)
et leurs durées de vie. Une absence de capture ne prouve rien. Ne pas désactiver IPv6.
Conserver hors Git, pour chaque poste, son identifiant, la date, les paramètres,
les résultats, la provenance des réponses et les anomalies.

## Arrêt obligatoire

**Ne rien changer sur la Freebox.** Un pilote manquant, en échec ou un accord
postérieur aux deux succès manquant laisse le DHCP inchangé. Vérifier d’abord
que le futur bail de node1 ne remplacera pas le résolveur de l’hôte. Si node1
accepte automatiquement le DNS du DHCP, suspendre la bascule et faire arbitrer
ce conflit. Préserver les réglages manuels, les règles de résolution et IPv6.

## Après les deux succès et une nouvelle autorisation explicite seulement

1. Sauvegarder en privé la configuration DHCP, la liste DNS ordonnée, les baux,
   réservations et réglages de chaque pilote, y compris hosts avec attributs et
   permissions. Préparer les diffs. Conserver la Freebox comme DHCP et passerelle.
2. Modifier exclusivement la [liste DNS DHCPv4](https://dev.freebox.fr/sdk/os/dhcp/)
   du réseau principal pour distribuer uniquement `192.168.1.30`. Relire et comparer
   pool, passerelle, réservations, durée, options et réseau invité. Tout autre
   changement impose l’arrêt.
3. Depuis chaque console locale, renouveler seulement la carte choisie avec
   `ipconfig /renew "nom de carte"` ou `sudo networkctl renew "$IFACE"` pour
   systemd-networkd. Pour NetworkManager, réactiver le profil par
   `sudo nmcli connection up "$CONNECTION"` depuis la console, avec interruption
   possible. Contrôler le DHCP ACK, les serveurs effectifs et les annonces IPv6.
4. Un poste à la fois, retirer provisoirement dans une copie de travail de hosts
   uniquement les couples nom approuvé et adresse cible. Comparer en préservant
   alias, commentaires, format et autres lignes. Suspendre en cas de contournement.
   Purger le cache par `Clear-DnsClientCache` ou `resolvectl flush-caches`.
   Faire une capture distincte et ajouter `--normal` à la commande du pilote.
   Cette passe ne consulte pas explicitement la Freebox. Le résolveur système
   vérifie les adresses. Windows vérifie aussi le type 65 via
   [DnsQuery_W](https://learn.microsoft.com/en-us/windows/win32/api/windns/nf-windns-dnsquery_w).
   La sonde Windows lit les DNS des cartes actives via PowerShell. Le registre
   peut encore contenir des adresses de cartes déconnectées. La sonde écarte
   uniquement le trio `fec0:0:0:ffff::1` à `::3` quand il constitue toute la liste
   d’une carte virtuelle sans route par défaut. Toute autre adresse supplémentaire
   suspend la vérification. Vérifier aussi les annonces et les paquets sur le LAN.
   Sous Linux avec systemd-resolved, contrôler aussi le chemin natif pour HTTPS
   avec `while read -r ip name; do resolvectl query --type=65 "$name."; done < "$INV"`.
   Exiger dans la capture une réponse NOERROR vide pour chaque nom. Un message
   indiquant l’absence d’enregistrement seul ne suffit pas. Si le résolveur natif
   ne sait pas émettre la requête, garder la vérification ouverte.
   Vérifier par observation réseau les destinations de résolution privées et publiques,
   y compris derrière le stub local. Conserver le changement uniquement après
   succès. Ne toucher à aucun autre poste avant validation.

## Retour arrière

Au moindre échec après bascule (bail, DNS annoncé, délai, résolution privée
ou publique, IPv6, modification inattendue ou preuve insuffisante), remettre
**d’abord** la liste DNS DHCP précédente, restaurer les fichiers hosts modifiés,
renouveler les deux baux, purger les caches et vérifier le retour du chemin initial.
Attendre le renouvellement ou l’expiration de tous les baux qui désignent SmartDNS.
Avant bascule, vérifier également les dépendances manuelles et NRPT.
Ne retirer le service que quand plus aucun client n’en dépend.

```bash
sudo python3 -B manage.py uninstall --leases-clear
sudo ss -lnutp 'sport = :53'
resolvectl status
```

Comparer aux relevés privés. Vérifier de nouveau le pod, CoreDNS, NodeLocal,
l’API native et l’accès de gestion. En cas d’écart, garder les preuves et
diagnostiquer avant de restaurer un réglage. Ne jamais réinjecter aveuglément
une sauvegarde de règles Kubernetes ou écraser un changement concurrent.

## Exploitation après la bascule du 25 décembre 2026

L’Administrateur a décidé de maintenir la bascule DHCPv4 et de différer le
traitement IPv6. Conserver les fichiers `hosts` et les règles NRPT jusqu’à
la qualification du chemin normal, poste par poste. Un bail IPv4 conforme
ne prouve pas quel résolveur répond à une application.

- Sur node1, le profil Netplan du pont garde son adresse par DHCP et fixe
  le résolveur de l’hôte à la Freebox. Vérifier `resolvectl dns br0` et
  `resolvectl domain br0` après chaque renouvellement. Le complément
  `/etc/netplan/99-z-lan-dns.yaml` et la sauvegarde du profil initial sont
  distincts de l’unité SmartDNS. Ne pas supprimer le complément tant que
  le DHCP distribue SmartDNS.
- Sur Windows, contrôler séparément les paramètres actifs et persistants
  avec `netsh interface ipv6 show interface $index store=active` puis
  `store=persistent`. Vérifier les DNS IPv6 effectifs même si le réglage
  [rabaseddnsconfig](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/netsh-interface)
  paraît correct. Ne pas relancer la carte. Sur Linux, distinguer les DNS
  du bail de ceux que le résolveur utilise sur chaque lien.
- En cas de retour arrière, dans Freebox OS, rétablir uniquement les DNS
  DHCPv4 de la sauvegarde privée. Le seul DNS initial était la Freebox.
  Comparer les réglages et réservations. Restaurer les DNS manuels modifiés
  de la carte Windows depuis sa sauvegarde, renouveler les baux et vérifier
  la résolution sur les deux postes. L’accès temporaire a été révoqué.
- Pour revenir aussi au profil automatique de node1, vérifier d’abord que
  son bail annonce de nouveau la Freebox. Comparer le complément déployé à
  sa copie sous `/var/backups/lan-dns-br0-20261225/`. Si le profil et les
  autres sources Netplan sont inchangés, retirer uniquement ce complément,
  régénérer le profil avec `netplan generate` et le recharger dans
  NetworkManager. Réappliquer uniquement les valeurs DNS initiales au pont
  actif, sans déconnecter le lien. Vérifier le résolveur, le domaine de
  recherche et le pod avant tout retrait de SmartDNS après drainage des baux.
