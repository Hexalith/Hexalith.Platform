# Story 4.28 stage 03 body. Render the exact container ID before binding the bytes.
set -eu
export LC_ALL=C
unset ENV BASH_ENV CDPATH CONTAINER_RUNTIME_ENDPOINT IMAGE_SERVICE_ENDPOINT CRI_CONFIG_FILE
cid='BOUND_CONTAINER_ID'
[ "${#cid}" -eq 64 ] || exit 1
case "$cid" in *[!a-f0-9]*) exit 1 ;; esac

(
    /usr/bin/crictl --config /dev/null --runtime-endpoint unix:///run/containerd/containerd.sock --timeout 2s inspect -o json "$cid" </dev/null &&
        printf '%s\n' '__S428_CRI_SOURCE_OK__'
) | (
    # This recognizes the pinned tool's indented status/info envelope, not arbitrary JSON.
    # Only the required scalar tokens cross SSH. The controller strictly decodes and checks them.
    part=open
    subsection=
    bytes=0
    id= state= name= pod_uid= pod_name= pod_ns= container_name= pid=
    while IFS= read -r line; do
        bytes=$((bytes + ${#line} + 1))
        [ "$bytes" -le 1048576 ] || exit 1
        case "$part:$line" in
            'open:{') part=status-open; continue ;;
            'status-open:  "status": {') part=status; continue ;;
            'status:  },') [ -z "$subsection" ] || exit 1; part=info-open; continue ;;
            'info-open:  "info": {') part=info; continue ;;
            'info:  }') part=close; continue ;;
            'close:}') part=source; continue ;;
            'source:__S428_CRI_SOURCE_OK__') part=done; continue ;;
            status:*|info:*) ;;
            *) exit 1 ;;
        esac

        # A key at columns 1-4 or a second object at that level is outside the envelope above.
        case "$line" in [!\ ]*|' '[!\ ]*|'  '[!\ ]*|'   '[!\ ]*) exit 1 ;; esac
        slot=
        case "$part:$subsection:$line" in
            'status::    "metadata": {') [ -z "$name" ] || exit 1; subsection=metadata ;;
            'status::    "labels": {')
                [ -z "$pod_uid$pod_name$pod_ns$container_name" ] || exit 1
                subsection=labels ;;
            'status:metadata:    }'|'status:metadata:    },')
                [ -n "$name" ] || exit 1; subsection= ;;
            'status:labels:    }'|'status:labels:    },')
                [ -n "$pod_uid" ] && [ -n "$pod_name" ] && [ -n "$pod_ns" ] &&
                    [ -n "$container_name" ] || exit 1
                subsection= ;;
            'status::    "id": '*) slot=id ;;
            'status::    "state": '*) slot=state ;;
            'status:metadata:      "name": '*) slot=name ;;
            'status:labels:      "io.kubernetes.pod.uid": '*) slot=pod_uid ;;
            'status:labels:      "io.kubernetes.pod.name": '*) slot=pod_name ;;
            'status:labels:      "io.kubernetes.pod.namespace": '*) slot=pod_ns ;;
            'status:labels:      "io.kubernetes.container.name": '*) slot=container_name ;;
            'info::    "pid": '*) slot=pid ;;
            'status::    "metadata": '*|'status::    "labels": '*) exit 1 ;;
            'status:metadata:    '[!\ ]*|'status:labels:    '[!\ ]*) exit 1 ;;
        esac
        [ -n "$slot" ] || continue
        token=${line#*: }
        token=${token%,}
        [ "${#token}" -le 256 ] || exit 1
        if [ "$slot" = pid ]; then
            case "$token" in ''|0*|*[!0-9]*) exit 1 ;; esac
        else
            case "$token" in
                \"*\")
                    inner=${token#\"}
                    inner=${inner%\"}
                    case "$inner" in *\"*|*\\*) exit 1 ;; esac
                    ;;
                *) exit 1 ;;
            esac
        fi
        case "$slot" in
            id) [ -z "$id" ] || exit 1; id=$token ;;
            state) [ -z "$state" ] || exit 1; state=$token ;;
            name) [ -z "$name" ] || exit 1; name=$token ;;
            pod_uid) [ -z "$pod_uid" ] || exit 1; pod_uid=$token ;;
            pod_name) [ -z "$pod_name" ] || exit 1; pod_name=$token ;;
            pod_ns) [ -z "$pod_ns" ] || exit 1; pod_ns=$token ;;
            container_name) [ -z "$container_name" ] || exit 1; container_name=$token ;;
            pid) [ -z "$pid" ] || exit 1; pid=$token ;;
        esac
    done
    [ "$part" = done ] && [ -n "$id" ] && [ -n "$state" ] && [ -n "$name" ] &&
        [ -n "$pod_uid" ] && [ -n "$pod_name" ] && [ -n "$pod_ns" ] && [ -n "$container_name" ] &&
        [ -n "$pid" ] || exit 1
    printf '{"status":{"id":%s,"state":%s,"metadata":{"name":%s},"labels":{"io.kubernetes.pod.uid":%s,"io.kubernetes.pod.name":%s,"io.kubernetes.pod.namespace":%s,"io.kubernetes.container.name":%s}},"info":{"pid":%s}}\n' \
        "$id" "$state" "$name" "$pod_uid" "$pod_name" "$pod_ns" "$container_name" "$pid"
)
printf '%s\n' '__S428_CRI_OK__'
