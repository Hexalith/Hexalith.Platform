"""Read current Platform staging story status from BMad Method v7 inputs."""

from pathlib import Path
import re
import tomllib


EPIC = Path("_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment")
BREAKDOWN = EPIC / "tickets/tickets.toml"
STATUSES = {"draft", "ready-for-dev", "in-progress", "in-review", "built", "done", "blocked", "dropped"}


def ticket_id(value):
    text = str(value)
    if type(value) not in (int, str) or not re.fullmatch(r"[A-Za-z0-9]+", text) or text in {"true", "false"}:
        raise ValueError("invalid-ticket-id")
    return str(int(text)) if text.isdigit() else text


def plan_paths(root):
    folder = root / BREAKDOWN.parent
    if any((root / part).is_symlink() for part in (BREAKDOWN.parent, *BREAKDOWN.parent.parents)):
        raise ValueError("linked-ticket-directory")
    return tuple(path.relative_to(root) for path in sorted(folder.glob("*-plan.md")))


def plan_status(raw):
    lines = raw.decode("utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("missing-ticket-plan-frontmatter")
    fields = {}
    for line in lines[1:lines.index("---", 1)]:
        match = re.match(r"^(ticket|status)[ \t]*:[ \t]*(.*)$", line)
        if not match:
            continue
        name, raw_value = match.groups()
        value = re.fullmatch(r'''(?:"([A-Za-z0-9-]+)"|'([A-Za-z0-9-]+)'|([A-Za-z0-9-]+))[ \t]*(?:#.*)?''', raw_value)
        if name in fields or value is None:
            raise ValueError("invalid-ticket-plan-field")
        fields[name] = next(v for v in value.groups() if v is not None)
    if fields.get("status") not in STATUSES:
        raise ValueError("invalid-ticket-plan-status")
    return ticket_id(fields.get("ticket")), fields["status"]


def story_statuses(breakdown, plans):
    entries = tomllib.loads(breakdown.decode("utf-8")).get("entry")
    if not isinstance(entries, list):
        raise ValueError("missing-ticket-entries")
    keys, ids = {}, set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("invalid-ticket-entry")
        ident, key = ticket_id(entry.get("id")), entry.get("v6_key")
        if ident in ids:
            raise ValueError("duplicate-ticket-entry-id")
        ids.add(ident)
        if key is not None:
            if not isinstance(key, str) or key in keys:
                raise ValueError("ambiguous-ticket-entry-key")
            keys[key] = ident
    states = {}
    for raw in plans:
        ident, status = plan_status(raw)
        if ident not in ids or ident in states:
            raise ValueError("ambiguous-ticket-plan")
        states[ident] = status
    return {key: states.get(ident, "backlog") for key, ident in keys.items()}
