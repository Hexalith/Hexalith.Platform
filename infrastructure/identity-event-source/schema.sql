-- One disposable realm per database. Rotation and enrollment lock the same singleton.
create table hx_fence(realm text primary key, epoch text not null, generation int default 1);
create table hx_op(op text primary key, path text not null, generation int not null,
                   started bigint not null, tx bigint not null);
create table hx_request(ticket text primary key, op text, path text,
                        entered bigint, request_tx bigint, released boolean default false, unique(op,path));
create table hx_join(native text primary key, op text references hx_op, tx bigint);
-- Capture the insert transaction on the retained row independently of the
-- provider's join. Preserve it when restoring a row between fault probes.
alter table admin_event_entity add column hx_insert_tx bigint not null default txid_current();
alter table event_entity add column hx_insert_tx bigint not null default txid_current();
create function hx_enter(key text, route text) returns void language plpgsql as $$
declare gen int; operation text;
begin
  select generation into strict gen from hx_fence for update;
  update hx_request set entered=txid_current()
    where ticket=key and path=route and entered is null returning op into strict operation;
  if route like '%-post' then
    perform 1 from hx_op where op=operation and path||'-post'=route;
    if not found then raise exception 'missing-continuation'; end if;
  else
    insert into hx_op values(operation,route,gen,
      floor(extract(epoch from clock_timestamp())*1000),txid_current());
  end if;
end $$;

-- Delay the actual database commit, after JPA flush. Synthetic clock ties are
-- injected only for designated operations and retain the original native IDs.
create table hx_fault(op text primary key, mode text, tie bigint);
create function hx_tie() returns trigger language plpgsql as $$
declare stamp bigint;
begin
  select tie into stamp from hx_join join hx_fault using(op) where native=new.id;
  if stamp is not null then
    if tg_table_name='event_entity' then new.event_time=stamp; else new.admin_event_time=stamp; end if;
  end if;
  return new;
end $$;
create trigger tie before insert on admin_event_entity for each row execute function hx_tie();
create trigger tie before insert on event_entity for each row execute function hx_tie();
create sequence hx_rollback;
grant select on hx_rollback to witness;
create function hx_commit() returns trigger language plpgsql as $$
declare fault text;
begin
  select mode into fault from hx_join join hx_fault using(op) where native=new.id;
  if fault='pause' then perform pg_advisory_xact_lock(431); end if;
  if fault='abort' then perform setval('hx_rollback',txid_current()); raise exception 'fixture-rollback'; end if;
  return null;
end $$;
create constraint trigger delay after insert on admin_event_entity
  deferrable initially deferred for each row execute function hx_commit();
grant select on hx_fence,hx_op,hx_join,admin_event_entity,event_entity,
    user_group_membership,offline_user_session to witness;
grant select(op,path,entered,released,request_tx) on hx_request to witness;
create table hx_scope(route text);
create table hx_change(id serial, verb text, category text, subject text, target text, tx bigint);
create function hx_audit() returns trigger language plpgsql as $$
begin
  if tg_table_name='user_group_membership' then
    insert into hx_change(verb,category,subject,target,tx) values
      (tg_op,'membership',coalesce(new.user_id,old.user_id),coalesce(new.group_id,old.group_id),txid_current());
  else
    insert into hx_change(verb,category,subject,target,tx) values
      (tg_op,'session',coalesce(new.user_id,old.user_id),coalesce(new.user_session_id,old.user_session_id),txid_current());
  end if;
  return null;
end $$;
create trigger watch_membership after insert or delete on user_group_membership
  for each row execute function hx_audit();
create trigger watch_session after insert or delete on offline_user_session
  for each row execute function hx_audit();
grant select on hx_change to witness;
create table hx_seal(generation int primary key, digest text);
grant select on hx_seal to witness;
