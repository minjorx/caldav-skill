# CalDAV Library — API Quirks & Lessons Learned

Documented through trial and error against a live CalDAV server (Zimbra/mxhichina.org).

## `principal.calendars` is a method, not a property

```python
# Wrong — TypeError: 'method' object is not iterable
calendars = list(principal.calendars)

# Correct — call it
calendars = principal.calendars()
calendars = list(calendars) if calendars else []
```

## `calendar.name` is deprecated

```python
# Deprecated — DeprecationWarning
name = cal.name

# Correct — use get_display_name()
name = cal.get_display_name()
if not name:  # returns None on some servers
    name = cal.url.path.rstrip("/").split("/")[-1]
```

## `calendar.search()` replaces `calendar.date_search()`

```python
# Deprecated
events = cal.date_search(start, end)
# DeprecationWarning: use calendar.search rather than calendar.date_search

# Correct
events = cal.search(start=start, end=end, event=True)
```

## iCalendar requires `\r\n` (CRLF) line endings

When creating or updating events, joining with `\n` alone causes silent failures on some servers:

```python
# Wrong — some servers reject this
ics = "\n".join(lines) + "\n"

# Correct — RFC 5545 requires CRLF
ics = "\r\n".join(lines) + "\r\n"
```

## `Path.home()` may not be what you expect

In WSL/容器 environments, `Path.home()` can return `/opt/data/home` rather than `/home/USER`. Always verify before writing credential files:

```python
from pathlib import Path
print(Path.home())  # → /opt/data/home in this environment
```

Credential path used: `~/.config/caldav/credentials.toml` → `/opt/data/home/.config/caldav/credentials.toml`

## Installation via `uv`

When `pip3` is not available in the container/WSL environment, use `uv`:

```bash
uv pip install caldav tomli -p /opt/hermes/.venv/bin/python3
```

Dependencies: `caldav`, `tomli` (for TOML parsing of credentials), plus ` recurring-ical-events`, `tzdata`, `urllib3-future` as caldav transitive deps.

## `Event.update()` does not exist on this server

RFC 4791 implies PUT should overwrite an existing event, but the Zimbra/mxhichina server does not support HTTP PUT on existing resources — `caldav.Event` objects have no `.update()` method.

**Workaround: delete and recreate**
```python
ev.delete()
new_ics = build_updated_ics(ev.data, new_title, new_start, new_end)
calendar.save_event(new_ics)
```

This is a common compatibility issue with RFC 4791 servers that don't fully implement WebDAV resource overwrite semantics.

## Live server details (mxhichina Zimbra)

- Calendar URL pattern: `https://caldav.mxhichina.com/principals/users/user@domain.com/events/`
- The `get_display_name()` returned `None`, falling back to URL path parsing
- Events created with CRLF line endings are accepted; LF-only may be silently rejected
- No free-busy endpoint visible; standard event CRUD works fine
- `Event.update()` is not supported — use delete-and-recreate
