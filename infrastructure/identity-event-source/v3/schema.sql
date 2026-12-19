-- A single disposable database. Only Keycloak calls hx_enter. Neither a
-- request header nor the driver selects an operation or its generation.
create table hx_fence(realm text primary key, epoch text not null, generation int not null default 1);
create unique index one_fence on hx_fence ((true));
create sequence hx_number;
create table hx_op(op text primary key, path text not null, generation int not null,
                   started bigint not null, tx bigint not null unique);
create table hx_request(ticket text primary key, op text not null references hx_op, path text not null,
  entered bigint not null unique, current_gen int not null, binding text,
  released boolean not null default false, unique(op,path));
create table hx_continuation(op text primary key references hx_op, binding text not null unique,
  generation int not null, started bigint not null, issued bigint not null, spent bigint unique);
create table hx_permit(secret text primary key, verb text not null);
create table hx_fault(op text primary key references hx_op, mode text not null);
create table hx_refusal(tx bigint primary key);
-- These slots are allocated before the request is released. setval is
-- nontransactional even on rollback. Execute it on the target connection so
-- recording a receipt cannot consume the next session transaction's xid.
create table hx_slot(ticket text references hx_request, phase text not null,
  slot regclass primary key);
create function hx_receipt(key text, kind text) returns bigint language plpgsql as $$
declare target regclass;
begin
  select slot into strict target from hx_slot
    where ticket=key and phase=kind and pg_sequence_last_value(slot) is null;
  return setval(target,txid_current());
end $$;
create table hx_retry(ticket text primary key references hx_request, payload text not null,
  created bigint not null, delivered bigint);
create table hx_join(native text not null, op text not null references hx_op, tx bigint not null,
                     realm text not null references hx_fence, stream text not null check(stream in ('admin','user')),
                     primary key(realm,stream,native));
alter table admin_event_entity add column hx_insert_tx bigint not null default txid_current();
alter table event_entity add column hx_insert_tx bigint not null default txid_current();

create function hx_enter(key text, route text, expected_realm text, proof text) returns text
language plpgsql as $$
declare phase text; seq text; gen int; operation text; started_ms bigint;
begin
  select generation into gen from hx_fence where realm=expected_realm for no key update;
  if not found then
    raise exception 'unknown-realm';
  end if;
  if route in ('login-post','logout-post') then
    update hx_continuation c set spent=txid_current() from hx_op o
    where c.binding=proof and c.spent is null and c.op=o.op and o.path||'-post'=route
      and o.generation=c.generation and o.started=c.started and gen>=o.generation
      and exists(select from hx_receipts q where q.op=o.op and q.path=o.path
                 and q.released and q.entered=o.tx and q.binding=proof
                 and q.current_gen=o.generation and q.phase='request'
                 and q.status='committed' and q.tx=c.issued and q.tx>q.entered)
    returning o.op into strict operation;
  else
    if route not in ('login','logout','removal','witnessed-re-add') or proof is not null then
      raise exception 'unknown-entry';
    end if;
    operation := 'o'||nextval('hx_number');
    started_ms := floor(extract(epoch from clock_timestamp())*1000);
    insert into hx_op values(operation,route,gen,started_ms,txid_current());
  end if;
  insert into hx_request(ticket,op,path,entered,current_gen,binding)
    values(key,operation,route,txid_current(),gen,proof);
  foreach phase in array array['request','event','delivery','retry'] loop
    seq := 'hx_'||phase||'_'||txid_current();
    execute format('create sequence %I',seq);
    execute format('grant select on sequence %I to witness',seq);
    insert into hx_slot values(key,phase,seq::regclass);
  end loop;
  return operation;
end $$;

-- Pending payload and membership share one commit. A separate worker blocks
-- at durable event commit. Aborts are observed through pg_xact_status.
create function hx_commit() returns trigger language plpgsql as $$
declare fault text;
begin
  select mode into fault from hx_join join hx_fault using(op)
    where native=new.id and stream=tg_argv[0] and realm=new.realm_id;
  if fault='pause' then perform pg_advisory_xact_lock(431); end if;
  if fault='abort' then raise exception 'fixture-rollback'; end if;
  return null;
end $$;
create constraint trigger delay after insert on admin_event_entity
  deferrable initially deferred for each row execute function hx_commit('admin');
create constraint trigger delay after insert on event_entity
  deferrable initially deferred for each row execute function hx_commit('user');
grant select on hx_fence,hx_op,hx_join,admin_event_entity,event_entity,
    user_group_membership,offline_user_session,hx_refusal,hx_continuation to witness;
create view hx_receipts as
  select r.op,r.path,entered,current_gen,binding,released,a.phase,a.tx,
         pg_xact_status(a.tx::text::xid8) as status
  from hx_request r left join (
    select ticket,phase,pg_sequence_last_value(slot) as tx from hx_slot
    where pg_sequence_last_value(slot) is not null
  ) a using(ticket);
create view hx_pending as
  select r.op,created,delivered,encode(sha256(convert_to(payload,'UTF8')),'hex') as digest,
         payload::jsonb->>'id' as native
  from hx_request r join hx_retry using(ticket);
grant select on hx_receipts,hx_pending to witness;
create table hx_scope(route text primary key, subject text not null, group_id text not null);
create unique index one_scope on hx_scope ((true));
create table hx_change(id serial primary key, verb text not null, category text not null, subject text not null, target text not null, tx bigint not null);
create function hx_audit() returns trigger language plpgsql as $$
begin
  if tg_op='TRUNCATE' then raise exception 'truncate-refused'; end if;
  if tg_table_name='user_group_membership' then
    if exists(select from hx_scope where subject in (old.user_id,new.user_id))
       or exists(select from user_entity u join hx_fence f on u.realm_id=f.realm
              where u.id in (old.user_id,new.user_id)) then
      insert into hx_change(verb,category,subject,target,tx) values
        (tg_op,'membership',coalesce(new.user_id,old.user_id),coalesce(new.group_id,old.group_id),txid_current());
    end if;
  elsif exists(select from hx_fence where (new.realm_id=realm and new.offline_flag='0')
                                      or (old.realm_id=realm and old.offline_flag='0')) then
    if tg_op='UPDATE' and (to_jsonb(old) - 'last_session_refresh' - 'version')
       is distinct from (to_jsonb(new) - 'last_session_refresh' - 'version') then
      raise exception 'session-change';
    end if;
    insert into hx_change(verb,category,subject,target,tx) values
      (case when tg_op='UPDATE' then 'REFRESH' else tg_op end,'session',coalesce(new.user_id,old.user_id),coalesce(new.user_session_id,old.user_session_id),txid_current());
  end if;
  return null;
end $$;
create trigger watch_membership after insert or delete or update on user_group_membership
  for each row execute function hx_audit();
create trigger watch_session after insert or delete or update on offline_user_session
  for each row execute function hx_audit();
create trigger protect_membership before truncate on user_group_membership
  for each statement execute function hx_audit();
create trigger protect_session before truncate on offline_user_session
  for each statement execute function hx_audit();
grant select on hx_change to witness;
