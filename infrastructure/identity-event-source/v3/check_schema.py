"""Exercise the actual enrollment and receipt SQL without a Java runtime."""

import secrets
import signal
import subprocess

from .fixture import (
    CONNECTION_CHECK, PG, PG_OPTIONS, ROOT, docker, remove_owned, require, wait_for, workspace,
)

# Minimal relations for attaching the same triggers as the Keycloak fixture.
SETUP = """
create role witness;
create table admin_event_entity(id text, realm_id text);
create table event_entity(id text, realm_id text);
create table user_entity(id text, realm_id text);
create table user_group_membership(user_id text, group_id text);
create table offline_user_session(user_session_id text, user_id text, realm_id text, offline_flag text);
"""

CHECK = """
insert into hx_fence values('fixture','epoch',1);
select hx_enter('get','login','fixture',null);
update hx_request set released=true where ticket='get';
begin;
select hx_receipt('get','request');
update hx_request set binding='browser' where ticket='get';
insert into hx_continuation(op,binding,generation,started,issued)
    select op,'browser',generation,started,txid_current() from hx_op;
commit;
update hx_fence set generation=2;
create function expect_refusal(route text, proof text) returns void language plpgsql as $$
begin
  perform hx_enter('invalid', route, 'fixture', proof);
  raise exception 'unexpected-continuation';
exception when no_data_found then return;
end $$;
select expect_refusal('login-post',null);
select expect_refusal('login-post','wrong');
select expect_refusal('logout-post','browser');
update hx_continuation set started=started+1;
select expect_refusal('login-post','browser');
update hx_continuation set started=started-1;
update hx_continuation set issued=issued+1;
select expect_refusal('login-post','browser');
update hx_continuation set issued=issued-1;
update hx_request set current_gen=2 where ticket='get';
select expect_refusal('login-post','browser');
update hx_request set current_gen=1 where ticket='get';
update hx_continuation set generation=generation+1;
select expect_refusal('login-post','browser');
select 1 / (count(*)=1)::int from hx_continuation where binding='browser' and spent is null;
update hx_continuation set generation=generation-1;
do $$
begin
  perform hx_enter('bad-realm','login-post','other','browser');
  raise exception 'unexpected-realm';
exception
  when no_data_found then raise exception 'wrong-sqlstate';
  when raise_exception then
    if sqlerrm <> 'unknown-realm' then raise; end if;
end $$;
select hx_enter('post','login-post','fixture','browser');
select expect_refusal('login-post','browser');
update hx_request set released=true where ticket='post';
begin;
select hx_receipt('post','request'),hx_receipt('post','event');
insert into offline_user_session values('session','subject','fixture','0');
rollback;
select hx_enter('remove','removal','fixture',null);
update hx_request set released=true where ticket='remove';
insert into hx_scope values('route','subject','ordinary');
insert into user_group_membership values('subject','ordinary');
begin;
select hx_receipt('remove','request');
delete from user_group_membership;
insert into hx_retry values('remove','{"id":"retry"}',txid_current(),null);
commit;
insert into hx_fault values('o2','pause');
"""

# Keep the advisory lock on a dedicated psql connection until the same
# delivery xid has aborted. Kill only the child client inside this fixture.
INTERRUPT = r"""
psql_cmd=(psql -XAtq -v ON_ERROR_STOP=1 -U postgres)
coproc holder { "${psql_cmd[@]}"; }
holder_pid=$holder_PID
echo "select pg_advisory_lock(431);" >&"${holder[1]}"
read -r -t 5 <&"${holder[0]}"

"${psql_cmd[@]}" -h 127.0.0.1 -w -c "
    begin;
    set local lock_timeout='30s';
    select hx_receipt('remove','delivery');
    insert into admin_event_entity values('retry','fixture');
    insert into hx_join values('retry','o2',txid_current(),'fixture','admin');
    update hx_retry set delivered=txid_current() where ticket='remove';
    commit;" &
worker=$!
trap 'kill -KILL "$worker" 2>/dev/null || true; wait "$worker" || true' EXIT
deadline=$((SECONDS + 8))
while true; do
    xid=$("${psql_cmd[@]}" -c "
        select r.tx from hx_receipts r
        join pg_locks x on x.transactionid::text::bigint=r.tx
        join pg_locks a using(pid)
        where r.phase='delivery' and r.status='in progress'
          and x.locktype='transactionid' and x.granted
          and a.locktype='advisory' and a.objid=431 and not a.granted")
    if [[ $xid =~ ^[0-9]+$ ]]; then break; fi
    (( SECONDS < deadline )) || exit 1
    sleep 0.1
done
kill -KILL "$worker"
trap - EXIT
wait "$worker" || test "$?" -eq 137
deadline=$((SECONDS + 8))
until [[ $("${psql_cmd[@]}" -c "select pg_xact_status('$xid'::xid8)") = aborted ]]; do
    (( SECONDS < deadline )) || exit 1
    sleep 0.1
done
echo '\q' >&"${holder[1]}"
wait "$holder_pid"
"""

RETRY = """
set role witness;
select 1 / (count(*)=1)::int from hx_receipts r join hx_op o using(op)
    join hx_continuation c using(op)
    where r.path='login-post' and r.entered=c.spent and r.current_gen=2
      and o.generation=c.generation and o.generation=1 and o.started=c.started and r.phase='request';
select 1 / (count(*)=2 and count(distinct tx)=1)::int from hx_receipts
    where path='login-post' and status='aborted' and phase in ('request','event');
select 1 / (count(*)=0)::int from hx_change where category='session';
select 1 / (count(*)=1)::int from hx_pending p join hx_change c on c.tx=p.created
    join hx_receipts r using(op)
    where c.verb='DELETE' and r.phase='delivery' and r.status='aborted' and p.delivered is null;
select 1 / (count(*)=0)::int from admin_event_entity;
select 1 / (count(*)=0)::int from hx_join;
reset role;
begin;
select hx_receipt('remove','retry');
insert into admin_event_entity values('retry','fixture');
insert into hx_join values('retry','o2',txid_current(),'fixture','admin');
update hx_retry set delivered=txid_current() where ticket='remove';
commit;
set role witness;
select 1 / (count(*)=1)::int from hx_pending p join hx_receipts r using(op)
    join hx_join j using(op) join admin_event_entity e on e.id=j.native
    where r.phase='retry' and r.status='committed' and p.delivered=r.tx
      and p.native=j.native and r.tx=j.tx and j.tx=e.hx_insert_tx and r.tx>p.created;
"""


def check_schema():
    workspace()
    label = "hexalith.identity-source.owner=" + secrets.token_hex(16)
    try:
        pg = docker(
            "create",
            "--pull=never",
            "--network",
            "none",
            "--label",
            label,
            "--env-file",
            "/dev/stdin",
            PG,
            *PG_OPTIONS,
            data=f"POSTGRES_PASSWORD={secrets.token_hex(24)}\n".encode(),
        )
        docker("start", pg)

        def sql(statement):
            return docker(
                "exec",
                "-i",
                pg,
                "psql",
                "-XAtq",
                "-v",
                "ON_ERROR_STOP=1",
                "-U",
                "postgres",
                data=statement.encode(),
            )

        # The entrypoint runs a separate temporary server during initialization.
        wait_for(
            lambda: (
                docker("exec", pg, "cat", "/proc/1/comm") == "postgres"
                and sql("show server_version_num") == "150015"
            ),
            60,
            (subprocess.CalledProcessError,),
        )
        require(sql("show client_connection_check_interval") == CONNECTION_CHECK, "connection-check")
        sql(SETUP + (ROOT / "schema.sql").read_text() + CHECK)
        docker("exec", pg, "bash", "-eu", "-c", INTERRUPT)
        result = sql(RETRY)
        require(result.splitlines()[-1] == "1", "schema-check")
    finally:
        remove_owned(label)


def main():
    def cancel(*_):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        raise SystemExit(143)

    previous = signal.signal(signal.SIGTERM, cancel)
    try:
        check_schema()
    finally:
        signal.signal(signal.SIGTERM, previous)
    print("Verified PostgreSQL enrollment, refusal, rollback, disconnect and retry in isolation.")


if __name__ == "__main__":
    main()
