---
name: caldav
description: Manage calendar events via CalDAV (RFC 4791) — list, create, update, delete events on any standards-compliant CalDAV server (Nextcloud, Radicale, iCloud, Zimbra, etc.). Credentials are stored securely in ~/.config/caldav/credentials.toml (never hardcoded).
version: 1.0.0
author: Hermes Agent Community
license: MIT
metadata:
  hermes:
    tags: [Calendar, CalDAV, RFC4791, Events, Scheduling]
    related_skills: [google-workspace]
prerequisites:
  commands: [python3]
  python_packages: [caldav]
---

# CalDAV Calendar Skill

Interact with any CalDAV-compliant calendar server to read and manage calendar events.

## Overview

CalDAV (RFC 4791) is a standard protocol for accessing and managing calendar events on remote servers. This skill wraps the `caldav` Python library with a CLI interface, supporting:

- List events (today, week, date range)
- Create events with title, start/end times, description, location
- Update existing events
- Delete events
- List available calendars

**Supported servers**: Nextcloud, Radicale, OwnCloud, iCloud, Zimbra, SOGo, and any other RFC 4791-compliant CalDAV server.

## Setup

### 1. Install the Python caldav library

```bash
pip3 install caldav
```

### 2. Configure credentials

Create `~/.config/caldav/credentials.toml` with your CalDAV server details:

```toml
[caldav]
url      = "https://caldav.mxhichina.com/principals/users/minjor@minjor.com/events/"
username = "minjor@minjor.com"
password = "YOUR_PASSWORD_HERE"   # ← Store securely; do not commit this file
```

**Security note**: This file contains sensitive credentials. Ensure it has restrictive permissions:

```bash
chmod 600 ~/.config/caldav/credentials.toml
```

### 3. Install the caldav Python library

The skill requires the `caldav` and `tomli` Python packages. If running via Hermes's bundled Python environment:

```bash
uv pip install caldav tomli -p ~/.hermes/.venv/bin/python3
```

Or if your system Python has caldav installed:

```bash
pip3 install caldav tomli
```

### 4. Verify connectivity

```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py calendars
```

## CLI Usage

All commands read credentials from `~/.config/caldav/credentials.toml`.

### List calendars

```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py calendars
```

### List events

Today (default):
```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py list
```

This week:
```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py list --range week
```

Date range (ISO format):
```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py list --from 2026-04-01 --to 2026-04-30
```

Specific calendar:
```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py list --calendar "Personal"
```

### Create event

```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py create \
  --title "Team Meeting" \
  --start "2026-04-20 14:00" \
  --end "2026-04-20 15:00" \
  --description "Weekly sync" \
  --location "Conference Room A"
```

Or with a specific calendar:
```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py create \
  --title "Lunch" \
  --start "2026-04-20 12:00" \
  --end "2026-04-20 13:00" \
  --calendar "Work"
```

### Update event

```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py update <uid> \
  --title "New Title" \
  --start "2026-04-21 10:00" \
  --end "2026-04-21 11:00"
```

### Delete event

```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py delete <uid>
```

### Search events

```bash
python3 ~/.hermes/skills/calendar/caldav/scripts/caldav-cli.py search "meeting"
```

## Script Reference

The CLI script is at: `scripts/caldav-cli.py`

It supports the following subcommands:

| Subcommand | Description |
|------------|-------------|
| `calendars` | List all available calendars |
| `list` | List events (with `--from`, `--to`, `--range`, `--calendar`) |
| `create` | Create a new event |
| `update <uid>` | Update an existing event |
| `delete <uid>` | Delete an event |
| `search <query>` | Search event summaries |

## Error Handling

- Missing credentials file → error with setup instructions
- Authentication failure → check username/password
- Calendar not found → list available calendars with `calendars` command
- Network errors → verify server URL is reachable

## Pitfalls（踩坑记录）

> 以下问题通过试错发现，代码中已处理，请勿随意修改。

### 1. `Event.update()` 不存在
caldav 库的 `Event.update()` 方法在阿里云等某些服务器上不存在（`AttributeError`）。**update 必须用"删掉重建"方式**：
```python
# 错误 ❌
ev.data = new_ics
ev.save()  # 服务器报错

# 正确 ✅
ev.delete()
cal.save_event(new_ics)
```

### 2. `principal.calendars` 是方法，需加括号
```python
# 错误 ❌
for cal in principal.calendars:

# 正确 ✅
for cal in principal.calendars():
```

### 3. date-only 解析时区问题
`datetime.strptime("2026-04-20", "%Y-%m-%d")` 产生无时区 datetime，与搜索条件的 UTC 时间比较时会出错（end < start）。脚本中已修正为显式构造带 `tzinfo=TZ_UTC` 的 datetime。

## File Structure

```
calendar/caldav/
├── SKILL.md
├── references/
│   └── caldav-protocol.md    # RFC 4791 key concepts
└── scripts/
    └── caldav-cli.py         # Main CLI wrapper
```
