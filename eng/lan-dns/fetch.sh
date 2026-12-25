#!/bin/bash
# Extract only the tested executable and licensing notice, without maintainer scripts.
set -euo pipefail
umask 077
dest=${1:?supply a new private destination}
mkdir -m 700 -- "$dest"
cd "$dest"
curl -fsS --max-time 60 https://archive.ubuntu.com/ubuntu/pool/universe/s/smartdns/smartdns_46.1+dfsg-1build1_amd64.deb -o smartdns.deb
echo '7b9b7fdcac27588cb3f0938d700113e43004656b1530d72ea2d80284b775790b  smartdns.deb' | sha256sum -c -
dpkg-deb -x smartdns.deb extracted
install -m 755 extracted/usr/sbin/smartdns smartdns
install -m 644 extracted/usr/share/doc/smartdns/copyright copyright
rm -r extracted smartdns.deb
