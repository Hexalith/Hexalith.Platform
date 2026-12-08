#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
readonly root="$TMPDIR"
job_id=${TMPDIR##*.}
readonly name="hx414-${job_id,,}"
readonly node="$name-control-plane" net="$name-net"
readonly node_image=hexalith-local/414-rehearsal-node-no-egress:v1.36.7
readonly stage_base=/mnt/hx414-lab/staging control_base=/mnt/hx414-lab/control
readonly ext4="$root/fallback.ext4" image="$root/staging.luks" key="$root/rehearsal.key"
readonly crypt_name="$name-crypt"
readonly provsrc=docker.io/openebs/provisioner-localpv@sha256:99f5116f5cb83fb9d046ef5ff5b8ea98da90e7da5250d7b101bd650662238a0a
readonly helpersrc=docker.io/openebs/linux-utils@sha256:e90916c22a077e5f983afaa67f3f085e08575efb7f9828db3bb9dd53671c947f
readonly smokersrc=docker.io/library/busybox@sha256:f6a95d611e0a8780fabdb2aec43e31275b2720dfefa3e41b16835bfc42454478
export KUBECONFIG="$root/kubeconfig" KIND_EXPERIMENTAL_DOCKER_NETWORK="$net"
guard_loop="" stage_loop="" created_net=0 opened=0 started_kind=0

log(){ printf '%s\n' "$*"; }
k(){ docker exec -i "$node" kubectl --kubeconfig=/etc/kubernetes/admin.conf "$@"; }
n(){ docker exec "$node" "$@"; }
cleanup(){
  local code=$? fault=0
  set +e
  if (( started_kind )); then kind delete cluster --name "$name" >&2 || fault=1; fi
  if docker container inspect "$node" >/dev/null 2>&1; then log 'owned-node-still-present'; fault=1; fi
  if (( opened )); then sudo -n cryptsetup close "$crypt_name" || fault=1; fi
  if [[ -n "$stage_loop" ]]; then sudo -n losetup --detach "$stage_loop" || fault=1; fi
  if [[ -n "$guard_loop" ]]; then sudo -n losetup --detach "$guard_loop" || fault=1; fi
  if (( created_net )); then docker network rm "$net" >/dev/null || fault=1; fi
  for image_tag in "$name-provisioner:4.6.0" "$name-helper:4.5.0" "$name-smoke:1"; do
    if docker image inspect "$image_tag" >/dev/null 2>&1; then docker image rm "$image_tag" >/dev/null || fault=1; fi
  done
  (( fault == 0 )) || { log 'cleanup=failed'; exit 1; }
  log 'cleanup=complete'
  exit "$code"
}
trap cleanup EXIT
[[ "$name" =~ ^hx414-[a-zA-Z0-9]+$ ]]
[[ -d "$root" && ! -L "$root" && ! -e "$ext4" && ! -e "$image" ]]
[[ ! -e "/dev/mapper/$crypt_name" ]]
if docker container inspect "$node" >/dev/null 2>&1 || docker network inspect "$net" >/dev/null 2>&1; then exit 2; fi
for item in "$provsrc $name-provisioner:4.6.0" "$helpersrc $name-helper:4.5.0" "$smokersrc $name-smoke:1"; do
  read -r src tag <<<"$item"
  docker pull "$src" >"$root/pull-$tag.log" 2>&1 || { tail -20 "$root/pull-$tag.log"; exit 1; }
  docker image tag "$src" "$tag"
done
curl -fsSL --max-time 20 https://raw.githubusercontent.com/openebs/dynamic-localpv-provisioner/v4.6.0/deploy/kubectl/hostpath-operator.yaml -o "$root/operator-upstream.yaml"
sha256sum "$root/operator-upstream.yaml" | awk '{print "openebs_upstream_sha256=" $1}'
python3 -B - "$root/operator-upstream.yaml" "$root/operator.json" "$name" <<'PY'
import json, sys, yaml
src, out, name = sys.argv[1:]
docs = list(yaml.safe_load_all(open(src)))
docs = [doc for doc in docs if doc]
deploy, = [doc for doc in docs if doc["kind"] == "Deployment"]
assert {doc["kind"] for doc in docs} == {"Namespace", "ServiceAccount", "ClusterRole", "ClusterRoleBinding", "Deployment"}
container, = deploy["spec"]["template"]["spec"]["containers"]
container["image"] = name + "-provisioner:4.6.0"
container["imagePullPolicy"] = "Never"
helper, = [var for var in container["env"] if var["name"] == "OPENEBS_IO_HELPER_IMAGE"]
helper["value"] = name + "-helper:4.5.0"
container["env"] = [var for var in container["env"] if var["name"] != "OPENEBS_IO_ENABLE_ANALYTICS"]
container["env"].append({"name": "OPENEBS_IO_ENABLE_ANALYTICS", "value": "false"})
container["env"].append({"name": "OPENEBS_IO_HELPER_IMAGE_PULL_POLICY", "value": "Never"})
with open(out, "w") as f:
    json.dump({"apiVersion":"v1","kind":"List","items":docs}, f)
PY
docker network create --internal --label hexalith.rehearsal=4.14 "$net" >/dev/null
created_net=1
[[ $(docker network inspect --format '{{.Internal}}' "$net") == true ]]
started_kind=1
kind create cluster --name "$name" --image "$node_image" --kubeconfig "$KUBECONFIG" --retain --wait 0s >"$root/kind.log" 2>&1 &
kind_pid=$!
deadline=$((SECONDS + 180))
while (( SECONDS < deadline )); do
  if rg -q 'Installing StorageClass 💾' "$root/kind.log" &&
    [[ $(k --request-timeout=3s get node "$node" -o 'jsonpath={.status.conditions[?(@.type=="Ready")].status}' 2>/dev/null || true) == True ]]; then
    break
  fi
  if ! kill -0 "$kind_pid" 2>/dev/null; then break; fi
  sleep 2
done
if kill -0 "$kind_pid" 2>/dev/null; then kill -TERM "$kind_pid"; fi
wait "$kind_pid" 2>/dev/null || true
# The internal network publishes no API port. The kind CLI cannot export a usable
# host kubeconfig, so all subsequent requests use the disposable node's local API.
[[ $(k --request-timeout=4s get node "$node" -o 'jsonpath={.status.conditions[?(@.type=="Ready")].status}' 2>/dev/null || true) == True ]] || { tail -30 "$root/kind.log"; exit 1; }
tail -6 "$root/kind.log"
[[ $(n cat /proc/sys/kernel/random/boot_id) == "$(cat /proc/sys/kernel/random/boot_id)" ]]
[[ $(docker inspect --format '{{range $key,$value := .NetworkSettings.Networks}}{{$key}} {{end}}' "$node") == "$net " ]]
[[ -z $(docker port "$node" 2>/dev/null || true) ]]
k wait --for=condition=Ready node/"$node" --timeout=90s
[[ $(k get nodes -o jsonpath='{.items[0].status.nodeInfo.kubeletVersion}') == v1.36.7 ]]
[[ $(k version -o json | jq -r .serverVersion.gitVersion) == v1.36.7 ]]
log 'isolation=internal-network,no-published-api,one-disposable-node kubelet=v1.36.7 api=v1.36.7'
for image_tag in "$name-provisioner:4.6.0" "$name-helper:4.5.0" "$name-smoke:1"; do
  docker image save --platform linux/amd64 "$image_tag" | docker exec --privileged -i "$node" ctr --namespace=k8s.io images import --platform linux/amd64 --digests - >"$root/load.log" 2>&1 || { cat "$root/load.log"; exit 1; }
  log "imported=$image_tag platform=linux/amd64"
done

truncate -s 256M "$ext4"
truncate -s 512M "$image"
chmod 600 "$image" "$ext4"
(umask 077; dd if=/dev/urandom of="$key" bs=64 count=1 status=none)
guard_loop=$(sudo -n losetup --find --show --nooverlap "$ext4")
stage_loop=$(sudo -n losetup --find --show --nooverlap "$image")
for pair in "$guard_loop $ext4" "$stage_loop $image"; do
  read -r device backing <<<"$pair"
  [[ "$device" =~ ^/dev/loop[0-9]+$ ]]
  [[ $(sudo -n losetup --noheadings --output BACK-FILE "$device") == "$backing" ]]
done
sudo -n mkfs.ext4 -q -F "$guard_loop"
sudo -n cryptsetup luksFormat --type luks2 --batch-mode --key-file "$key" "$stage_loop"
sudo -n cryptsetup open --type luks2 --key-file "$key" "$stage_loop" "$crypt_name"
opened=1
mapped="/dev/mapper/$crypt_name"
sudo -n cryptsetup status "$crypt_name" | awk -v expected="$stage_loop" '$1=="device:" && $2==expected {ok=1} END{exit !ok}'
sudo -n mkfs.xfs -q -K -L HX414LAB "$mapped"
stage_uuid=$(sudo -n blkid -p -s UUID -o value "$mapped")
sudo -n cryptsetup close "$crypt_name"
opened=0

map_into_node(){
  local hostdev=$1 nodepath=$2 majhex minhex
  [[ "$nodepath" =~ ^/dev/hx414-lab-(fallback|encrypted)$ ]]
  read -r majhex minhex < <(stat -Lc '%t %T' "$hostdev")
  n mknod "$nodepath" b "$((16#$majhex))" "$((16#$minhex))"
  [[ $(n blkid -p -s UUID -o value "$nodepath") == "$(sudo -n blkid -p -s UUID -o value "$hostdev")" ]]
}
map_into_node "$guard_loop" /dev/hx414-lab-fallback
n mkdir -p /mnt/hx414-lab
n mount -t ext4 -o nodev,nosuid /dev/hx414-lab-fallback /mnt/hx414-lab
n mkdir "$stage_base" "$control_base"
n chattr +i "$stage_base"
n lsattr -d "$stage_base" | awk 'index($1,"i") {ok=1} END{exit !ok}'
n sh -ec 'test -z "$(find "$1" -mindepth 1 -maxdepth 1 -print -quit)"' sh "$stage_base"

k apply -f - <"$root/operator.json"
k -n openebs rollout status deploy/openebs-localpv-provisioner --timeout=90s
make_manifest(){
  local suffix=$1 class=$2 base=$3 quota=$4 include_class=$5
  python3 -B - "$suffix" "$class" "$base" "$quota" "$include_class" "$name-smoke:1" <<'PY'
import json, sys
suffix, cls, base, quota, include_class, image = sys.argv[1:]
docs=[]
if include_class=="yes":
    cfg="- name: StorageType\n  value: hostpath\n- name: BasePath\n  value: "+base+"\n"
    if quota=="yes":
        cfg+='- name: XFSQuota\n  enabled: "true"\n  data:\n    softLimitGrace: "0%"\n    hardLimitGrace: "0%"\n'
    docs.append({"apiVersion":"storage.k8s.io/v1","kind":"StorageClass","metadata":{
        "name":cls,"annotations":{"openebs.io/cas-type":"local","cas.openebs.io/config":cfg}},
        "provisioner":"openebs.io/local","reclaimPolicy":"Retain","volumeBindingMode":"WaitForFirstConsumer"})
docs.extend([
    {"apiVersion":"v1","kind":"PersistentVolumeClaim","metadata":{"name":suffix},
     "spec":{"storageClassName":cls,"accessModes":["ReadWriteOnce"],"resources":{"requests":{"storage":"64Mi"}}}},
    {"apiVersion":"v1","kind":"Pod","metadata":{"name":suffix},"spec":{"containers":[{
        "name":"read-write","image":image,"imagePullPolicy":"Never",
        "command":["sh","-ec","printf rehearsal >/data/hx414-receipt; test \"$(cat /data/hx414-receipt)\" = rehearsal; exec sleep 600"],
        "volumeMounts":[{"name":"data","mountPath":"/data"}]}],
     "volumes":[{"name":"data","persistentVolumeClaim":{"claimName":suffix}}]}}])
print(json.dumps({"apiVersion":"v1","kind":"List","items":docs}))
PY
}
make_manifest control-before hx414-control "$control_base" no yes | k apply -f -
make_manifest staging hx414-encrypted "$stage_base" yes yes | k apply -f -
k wait --for=condition=Ready pod/control-before --timeout=100s
[[ $(k exec control-before -- cat /data/hx414-receipt) == rehearsal ]]
[[ $(k get pvc/control-before -o jsonpath='{.status.phase}') == Bound ]]
stage_uid=$(k get pvc/staging -o jsonpath='{.metadata.uid}')
deadline=$((SECONDS + 80))
while (( SECONDS < deadline )); do
  if k get events --field-selector "involvedObject.uid=$stage_uid" -o json | jq -e 'any(.items[]; .reason == "ProvisioningFailed")' >/dev/null; then break; fi
  sleep 2
done
(( SECONDS < deadline ))
[[ $(k get pvc/staging -o jsonpath='{.status.phase}') == Pending ]]
[[ -z $(k get pvc/staging -o jsonpath='{.spec.volumeName}') ]]
n sh -ec 'test -z "$(find "$1" -mindepth 1 -maxdepth 1 -print -quit)"' sh "$stage_base"
log 'phase=locked staging=ProvisioningFailed,Pending,no-PV,fallback-empty control=Bound,write-read-ok'
k get events --field-selector "involvedObject.uid=$stage_uid" -o json | jq -c '[.items[] | select(.reason=="ProvisioningFailed") | {reason,message}]'

sudo -n cryptsetup open --type luks2 --key-file "$key" "$stage_loop" "$crypt_name"
opened=1
map_into_node "$mapped" /dev/hx414-lab-encrypted
[[ $(n blkid -p -s UUID -o value /dev/hx414-lab-encrypted) == "$stage_uuid" ]]
n mount -t xfs -o prjquota,nosuid,nodev /dev/hx414-lab-encrypted "$stage_base"
n findmnt --mountpoint "$stage_base" -n -o FSTYPE,OPTIONS
make_manifest staging-after hx414-encrypted "$stage_base" yes no | k apply -f -
if ! k wait --for=condition=Ready pod/staging-after --timeout=120s; then
  k get event --field-selector involvedObject.name=staging-after -o 'custom-columns=REASON:.reason,MESSAGE:.message'
  exit 1
fi
[[ $(k exec staging-after -- cat /data/hx414-receipt) == rehearsal ]]
stage_uid=$(k get pvc/staging-after -o jsonpath='{.metadata.uid}')
bind=$(k get pvc/staging-after -o jsonpath='{.spec.volumeName}')
[[ $(k get pv "$bind" -o jsonpath='{.spec.claimRef.uid}') == "$stage_uid" ]]
pvpath=$(k get pv "$bind" -o jsonpath='{.spec.local.path}')
[[ "$pvpath" == "$stage_base/"* ]]
[[ $(n findmnt -rn --target "$pvpath" -o FSTYPE) == xfs ]]
reclaim=$(k get pv "$bind" -o jsonpath='{.spec.persistentVolumeReclaimPolicy}')
[[ "$reclaim" == Retain ]]
make_manifest control-after hx414-control "$control_base" no no | k apply -f -
k wait --for=condition=Ready pod/control-after --timeout=90s
[[ $(k exec control-after -- cat /data/hx414-receipt) == rehearsal ]]
[[ $(k get pvc/control-after -o jsonpath='{.status.phase}') == Bound ]]
log 'phase=unlocked staging=Bound,claim-UID-linked,Retain,XFS-path,write-read-ok control=Bound,write-read-ok'
log 'qualification=disposable-kind-only; no-live-boot-or-custody-acceptance'
