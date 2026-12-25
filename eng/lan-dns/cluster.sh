#!/bin/bash
# Capture twice and compare privately. No new pods or configuration changes.
set -euo pipefail
test "$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')" = https://192.168.1.30:6443
cluster() { kubectl --request-timeout=10s -n kube-system "$@"; }
pod=${1:?pass the same existing kube-system pod name on every run}
test "$(cluster get pod "$pod" -o jsonpath='{.spec.dnsPolicy}')" = ClusterFirst
test "$(cluster get node node1 -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')" = True
localdns=$(cluster get cm nodelocaldns -o jsonpath='{.data.Corefile}')
core=$(cluster get svc coredns -o jsonpath='{.spec.clusterIP}')
grep -Fq "forward . $core" <<<"$localdns"
grep -Fq 'force_tcp' <<<"$localdns"
cluster get pod "$pod" -o jsonpath='{.metadata.uid}{"\n"}'
printf '%s\n' "$localdns" | sha256sum
cluster get cm coredns -o jsonpath='{.data.Corefile}' | sha256sum
resolver=$(cluster exec "$pod" -- cat /etc/resolv.conf)
test "$(awk '/^nameserver /{print $2}' <<<"$resolver")" = 169.254.25.10
printf '%s\n' "$resolver" | sha256sum
expected=$(kubectl -n default get svc kubernetes -o jsonpath='{.spec.clusterIP}')
result=$(cluster exec "$pod" -- nslookup kubernetes.default.svc.cluster.local.)
grep -Fq '169.254.25.10' <<<"$result"
grep -Eq "^Address:[[:space:]]+${expected//./\\.}[[:space:]]*$" <<<"$result"
printf 'Pod via NodeLocal to %s, kubernetes service %s, native API OK\n' "$core" "$expected"
