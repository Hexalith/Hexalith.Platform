"""Conservative, fixture-only verdicts from sanitized observations."""
from wire import ANCILLARY, CLIENT, CLIENT_CERT, FIXTURE, MARKER, PRIMARY, RPC

NOT_PROVEN = "TCP fallback not proven"
PROVEN = "TCP fallback observed in the isolated lab"
DEADLINE_CLOCK_TOLERANCE_NS = 250_000_000
REQUIRED_PREFLIGHT = frozenset({
    "internal_isolated_bridge", "only_lab_peers", "no_published_ports_or_privileged_peers",
    "original_backend_and_resolver_selection", "backend_resolver_and_hosts_mounts_readonly",
    "fixture_only_lab_subnet_route", "fixture_ipv6_disabled", "fixture_mtls_listener_bound",
    "fixture_dns_listeners_bound", "fixture_resolver_contents_verified", "fixture_hosts_contents_verified",
    "observer_only_lab_subnet_route", "observer_ipv6_disabled", "observer_capture_active",
    "observer_resolver_contents_verified", "observer_hosts_contents_verified", "capture_no_preflight_errors",
})


def preflight_complete(checks):
    return (isinstance(checks, dict) and REQUIRED_PREFLIGHT <= checks.keys()
            and all(value is True for value in checks.values()))


class Refusal(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def question(event):
    return event["name"], event["qtype"], event["qclass"]


def pair(query, reply):
    require(not query["response"] and reply["response"] and query["at_ns"] < reply["at_ns"],
            "dns-query-reply-order")
    require((query["id"], query["transport"], question(query)) ==
            (reply["id"], reply["transport"], question(reply)), "dns-query-reply-mismatch")
    require((query["src"], query["sport"], query["dst"], query["dport"]) ==
            (reply["dst"], reply["dport"], reply["src"], reply["sport"]), "dns-query-reply-endpoint")
    require(not query["tc"] and query["rcode"] == reply["rcode"] == 0 and not query["addresses"],
            "dns-query-or-rcode-invalid")


def attempted_fallback(reply, tcp):
    require(tcp["transport"] == "tcp" and not tcp["response"] and not tcp["tc"]
            and not tcp["addresses"] and tcp["rcode"] == 0
            and reply["at_ns"] < tcp["at_ns"], "fallback-tcp-query-invalid")


def only_incomplete_fallback(primary):
    """gRPC may re-resolve after an error even though there was only one GET."""
    i = 0
    while i < len(primary):
        require(i + 1 < len(primary), "negative-incomplete-udp-pair")
        query, reply = primary[i:i + 2]
        require(query["transport"] == reply["transport"] == "udp", "negative-missing-udp-pair")
        pair(query, reply)
        require(reply["tc"] and not reply["addresses"], "truncated-udp-answer-invalid")
        i += 2
        while i < len(primary) and primary[i]["transport"] == "tcp":
            attempted_fallback(reply, primary[i])
            i += 1


def disposition(case, result):
    tcp_question = False
    try:
        tcp_question = any(
            item.get("kind") == "dns" and item.get("transport") == "tcp"
            and (item.get("name"), item.get("qtype"), item.get("qclass")) == PRIMARY
            and item.get("response") is False
            for item in result.get("capture", {}).get("events", [])
        )
        verify(case, result)
    except Refusal as error:
        return {"pass": False, "verdict": NOT_PROVEN, "reason": str(error), "tcp_question_observed": tcp_question}
    except (AttributeError, KeyError, TypeError, ValueError):
        return {"pass": False, "verdict": NOT_PROVEN, "reason": "missing-or-malformed-evidence",
                "tcp_question_observed": tcp_question}
    reason = {"normal-udp": "normal-udp-control-passed", "truncated-udp": "truncated-udp-case-passed",
              "missing-tcp-answer": "missing-tcp-answer-control-passed"}[case]
    return {"pass": True, "verdict": NOT_PROVEN,
            "reason": reason, "tcp_question_observed": tcp_question}


def verify(case, result):
    require(not result["errors"], "execution-errors")
    require(result["cleanup_verified"] is True, "cleanup-unverified")
    require(preflight_complete(result.get("preflight")), "isolation-unverified")
    capture = result["capture"]
    fixture = result["fixture"]
    http = result["http"]
    window = result["window"]
    since, backend_start, triggered, until = (window[field] for field in
        ("capture_active_ns", "backend_start_ns", "trigger_enabled_ns", "observation_deadline_ns"))
    require(since < backend_start < triggered < until, "window-order")
    require(capture["packets"] >= len(capture["events"]) > 0 and capture["drops"] == 0
            and not capture["errors"] and capture["stopped_ns"] >= until, "capture-loss-or-errors")
    require(not fixture["errors"] and fixture["stopped_ns"] >= until, "fixture-errors")
    require(http["attempted"] and http["protocol"] == "http" and http["get_started"] and http["get_sent"]
            and triggered <= http["requested_ns"] < until,
            "trigger-unverified")

    events = capture["events"]
    dns, grpc_connects, http_connects = [], [], []
    previous = since
    for event in events:
        at_ns = event["at_ns"]
        require(since <= at_ns <= until and previous <= at_ns, "observation-order-or-deadline")
        previous = at_ns
        if event["kind"] == "dns":
            require(backend_start <= at_ns, "dns-before-backend-start")
            endpoints = (event["src"], event["sport"], event["dst"], event["dport"])
            if event["response"]:
                require(endpoints[0:3] == (FIXTURE, 53, CLIENT) and event["dport"] >= 1024, "dns-peer")
            else:
                require(endpoints[::2] == (CLIENT, FIXTURE) and event["sport"] >= 1024
                        and event["dport"] == 53, "dns-peer")
            require(event["transport"] in {"udp", "tcp"}
                    and (question(event) == PRIMARY or question(event) in ANCILLARY), "unexpected-question")
            dns.append(event)
        elif event["kind"] == "grpc-connect":
            grpc_connects.append(event)
        elif event["kind"] == "http-connect":
            http_connects.append(event)
        else:
            raise Refusal("unexpected-observation")
    require(len(http_connects) == 1, "wrong-number-of-http-connections")
    conn = http_connects[0]
    require((conn["src"], conn["sport"], conn["dst"], conn["dport"]) ==
            (FIXTURE, http["source_port"], CLIENT, 8080)
            and http["requested_ns"] <= conn["at_ns"] < http["completed_ns"], "http-peer-or-order")

    ancillary = {}
    primary = []
    for event in dns:
        if question(event) == PRIMARY:
            primary.append(event)
        else:
            require(event["transport"] == "udp" and not event["tc"] and not event["addresses"],
                    "ancillary-dns-not-udp-nodata")
            key = (question(event), event["id"], event["dport"] if event["response"] else event["sport"])
            if event["response"]:
                require(key in ancillary, "ancillary-reply-without-question")
                pair(ancillary.pop(key), event)
            else:
                require(key not in ancillary, "duplicated-ancillary-query")
                ancillary[key] = event
    require(not ancillary, "missing-ancillary-reply")
    require(len(primary) >= 2, "missing-primary-dns")
    query, reply = primary[:2]
    require(query["transport"] == reply["transport"] == "udp", "primary-missing-udp-pair")
    pair(query, reply)
    calls = fixture["calls"]
    if case == "normal-udp":
        require(len(primary) == 2, "normal-unexpected-extra-dns")
        require(not reply["tc"] and reply["addresses"] == [FIXTURE], "normal-udp-answer-invalid")
        answer = reply
    elif case == "missing-tcp-answer":
        only_incomplete_fallback(primary)
        deadline_timeout = http.get("deadline_timeout_ns")
        completed = http["completed_ns"]
        expected_http = (
            (http["status"] == 500 and deadline_timeout is None and not http.get("timed_out") and completed <= until)
            or (http["status"] is None and type(deadline_timeout) is int
                and until <= deadline_timeout <= completed <= until + DEADLINE_CLOCK_TOLERANCE_NS)
        )
        require(not calls and not grpc_connects and not http["marker_matches"]
                and expected_http, "negative-control-unexpected-success-or-error")
        return
    else:
        require(reply["tc"] and not reply["addresses"], "truncated-udp-answer-invalid")
        require(len(primary) == 4, "wrong-number-of-primary-dns-messages")
        tcp, answer = primary[2:]
        attempted_fallback(reply, tcp)
        pair(tcp, answer)
        require(not answer["tc"] and answer["addresses"] == [FIXTURE], "fallback-tcp-answer-invalid")

    require(len(calls) == len(grpc_connects) == 1, "missing-or-extra-mtls-list")
    call, dial = calls[0], grpc_connects[0]
    require(answer["at_ns"] < dial["at_ns"] < call["at_ns"] < http["completed_ns"] <= until
            and conn["at_ns"] < call["at_ns"], "dns-rpc-http-order-or-deadline")
    require((dial["src"], dial["sport"], dial["dst"], dial["dport"]) ==
            (call["peer"], call["peer_port"], call["address"], call["port"])
            and (call["peer"], call["address"], call["port"]) == (CLIENT, answer["addresses"][0], 7443),
            "rpc-peer-address-mismatch")
    require(call["method"] == RPC and call["mtls"] is True and call["client_identity"] == CLIENT_CERT
            and call["marker"] == MARKER, "rpc-mtls-list-not-proven")
    require(http["status"] == 200 and http["marker_matches"], "http-success-or-marker-missing")
