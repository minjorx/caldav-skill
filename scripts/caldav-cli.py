#!/usr/bin/env python3
"""
CalDAV CLI — manage calendar events on any RFC 4791-compliant CalDAV server.

Credentials are read from ~/.config/caldav/credentials.toml
"""

import argparse
import sys
import textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import caldav
except ImportError:
    print("Error: 'caldav' library not installed. Run: uv pip install caldav", file=sys.stderr)
    sys.exit(1)


TZ_UTC = timezone.utc
CREDENTIALS_PATH = Path.home() / ".config" / "caldav" / "credentials.toml"


def load_credentials():
    """Load credentials from ~/.config/caldav/credentials.toml"""
    if not CREDENTIALS_PATH.exists():
        print(
            f"Error: Credentials file not found at {CREDENTIALS_PATH}\n"
            "Create it with:\n"
            "  mkdir -p ~/.config/caldav\n"
            "  # then add url, username, password\n"
            "  chmod 600 ~/.config/caldav/credentials.toml",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        import tomllib
    except ImportError:
        try:
            import tomli as tomllib
        except ImportError:
            print("Error: tomllib/tomli required. Run: uv pip install tomli", file=sys.stderr)
            sys.exit(1)

    with open(CREDENTIALS_PATH, "rb") as f:
        data = tomllib.load(f)
    section = data.get("caldav", data)
    return section["url"], section["username"], section["password"]


def parse_datetime(value: str) -> datetime:
    """Parse datetime from string: '2026-04-20 14:00' or ISO format"""
    value = value.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=TZ_UTC)
        except ValueError:
            pass
    raise ValueError(f"Cannot parse datetime: {value!r}")


def fmt_datetime(dt: datetime) -> str:
    """Format datetime for display."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ_UTC)
    return dt.strftime("%Y-%m-%d %H:%M")


def calendar_name(cal) -> str:
    """Get a calendar's display name."""
    # Try get_display_name() first (new API)
    try:
        dn = cal.get_display_name()
        if dn:
            return dn
    except (AttributeError, TypeError):
        pass
    # Fall back to URL path
    return cal.url.path.rstrip("/").split("/")[-1]


def connect(url: str, username: str, password: str):
    return caldav.DAVClient(url=url, username=username, password=password)


def get_calendars(principal) -> list:
    """Get list of calendars from a principal."""
    cals = principal.calendars()
    return list(cals) if cals else []


def extract_ics_field(ics_data: str, field: str) -> str | None:
    """Extract a field value from iCalendar data."""
    prefix = field + ":"
    for line in ics_data.split("\n"):
        if line.startswith(prefix):
            return line.split(":", 1)[1].strip()
    return None


def extract_ics_dt(ics_data: str, field: str) -> datetime | None:
    """Extract a datetime field from iCalendar data."""
    prefix = field + ":"
    for line in ics_data.split("\n"):
        if line.startswith(prefix):
            val = line.split(":", 1)[1].strip()
            try:
                if "T" in val:
                    return datetime.strptime(val, "%Y%m%dT%H%M%SZ").replace(tzinfo=TZ_UTC)
                else:
                    return datetime.strptime(val[:8], "%Y%m%d").replace(tzinfo=TZ_UTC)
            except ValueError:
                pass
    return None


def cmd_calendars(_args):
    """List all calendars."""
    url, username, password = load_credentials()
    client = connect(url, username, password)
    principal = client.principal()
    calendars = get_calendars(principal)

    if not calendars:
        print("No calendars found.")
        return

    print(f"Found {len(calendars)} calendar(s):\n")
    for cal in calendars:
        print(f"  - {calendar_name(cal)}")
        print(f"    URL: {cal.url}")
        print()


def cmd_list(args):
    """List events."""
    url, username, password = load_credentials()
    client = connect(url, username, password)
    principal = client.principal()
    calendars = get_calendars(principal)

    if not calendars:
        print("No calendars found.", file=sys.stderr)
        sys.exit(1)

    # Date range
    if args.range == "today":
        start = datetime.now(TZ_UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
    elif args.range == "week":
        today = datetime.now(TZ_UTC).date()
        start = datetime.combine(today - timedelta(days=today.weekday()), datetime.min.time()).replace(tzinfo=TZ_UTC)
        end = start + timedelta(days=7)
    else:
        start = args.from_date
        end = args.to_date

    # Pick calendar
    target_cal = None
    if args.calendar:
        for cal in calendars:
            if args.calendar.lower() in calendar_name(cal).lower():
                target_cal = cal
                break
        if not target_cal:
            print(f"Calendar '{args.calendar}' not found. Available:", file=sys.stderr)
            for cal in calendars:
                print(f"  - {calendar_name(cal)}", file=sys.stderr)
            sys.exit(1)
    else:
        target_cal = calendars[0]

    # Fetch
    try:
        events = target_cal.search(start=start, end=end, event=True)
    except Exception as e:
        print(f"Error fetching events: {e}", file=sys.stderr)
        sys.exit(1)

    if not events:
        print(f"No events from {fmt_datetime(start)} to {fmt_datetime(end)}")
        return

    print(f"Events from {fmt_datetime(start)} to {fmt_datetime(end)}:\n")
    for ev in events:
        ics_data = ev.data if hasattr(ev, "data") else str(ev)
        summary = extract_ics_field(ics_data, "SUMMARY") or "(no title)"
        dtstart = extract_ics_dt(ics_data, "DTSTART")
        dtend = extract_ics_dt(ics_data, "DTEND")
        uid = extract_ics_field(ics_data, "UID") or "unknown"
        print(f"  [{uid}]")
        print(f"  Summary: {summary}")
        if dtstart:
            print(f"  Start:   {fmt_datetime(dtstart)}")
        if dtend:
            print(f"  End:     {fmt_datetime(dtend)}")
        print()


def cmd_create(args):
    """Create a new event."""
    url, username, password = load_credentials()
    client = connect(url, username, password)
    principal = client.principal()
    calendars = get_calendars(principal)

    if not calendars:
        print("No calendars found.", file=sys.stderr)
        sys.exit(1)

    target_cal = calendars[0]
    if args.calendar:
        for cal in calendars:
            if args.calendar.lower() in calendar_name(cal).lower():
                target_cal = cal
                break
        else:
            print(f"Calendar '{args.calendar}' not found.", file=sys.stderr)
            sys.exit(1)

    start_dt = parse_datetime(args.start)
    end_dt = parse_datetime(args.end)
    uid = f"{datetime.now(TZ_UTC).strftime('%Y%m%dT%H%M%SZ')}-{hash(args.title) % 100000:05d}@caldav-cli"

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CalDAV CLI//EN",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTART:{start_dt.strftime('%Y%m%dT%H%M%SZ')}",
        f"DTEND:{end_dt.strftime('%Y%m%dT%H%M%SZ')}",
        f"SUMMARY:{args.title}",
    ]
    if args.description:
        lines.append(f"DESCRIPTION:{args.description}")
    if args.location:
        lines.append(f"LOCATION:{args.location}")
    lines.extend([
        f"DTSTAMP:{datetime.now(TZ_UTC).strftime('%Y%m%dT%H%M%SZ')}",
        "END:VEVENT",
        "END:VCALENDAR",
    ])
    ics = "\r\n".join(lines) + "\r\n"

    try:
        target_cal.save_event(ics)
        print(f"Event created successfully.")
        print(f"  UID:    {uid}")
        print(f"  Title:  {args.title}")
        print(f"  Start:  {fmt_datetime(start_dt)}")
        print(f"  End:    {fmt_datetime(end_dt)}")
    except Exception as e:
        print(f"Error creating event: {e}", file=sys.stderr)
        sys.exit(1)


def find_event_by_uid(principal, uid: str):
    """Search all calendars for an event by UID."""
    calendars = get_calendars(principal)
    for cal in calendars:
        try:
            events = cal.search(start=datetime(1970, 1, 1, tzinfo=TZ_UTC),
                                end=datetime(2100, 1, 1, tzinfo=TZ_UTC),
                                event=True)
            for ev in events:
                ics_data = ev.data if hasattr(ev, "data") else ""
                if uid in (extract_ics_field(ics_data, "UID") or ""):
                    return ev, cal
        except Exception:
            continue
    return None, None


def cmd_update(args):
    """Update an existing event."""
    url, username, password = load_credentials()
    client = connect(url, username, password)
    principal = client.principal()

    ev, cal = find_event_by_uid(principal, args.uid)
    if ev is None:
        print(f"Event with UID '{args.uid}' not found.", file=sys.stderr)
        sys.exit(1)

    ics_data = ev.data if hasattr(ev, "data") else ""

    lines = []
    for line in ics_data.split("\n"):
        if line.startswith("SUMMARY:") and args.title:
            lines.append(f"SUMMARY:{args.title}")
        elif line.startswith("DTSTART") and args.start:
            dt = parse_datetime(args.start)
            lines.append(f"DTSTART:{dt.strftime('%Y%m%dT%H%M%SZ')}")
        elif line.startswith("DTEND") and args.end:
            dt = parse_datetime(args.end)
            lines.append(f"DTEND:{dt.strftime('%Y%m%dT%H%M%SZ')}")
        else:
            lines.append(line.rstrip("\r"))

    new_ics = "\r\n".join(lines) + "\r\n"
    ev.delete()
    cal.save_event(new_ics)
    print(f"Event {args.uid} updated successfully.")


def cmd_delete(args):
    """Delete an event."""
    url, username, password = load_credentials()
    client = connect(url, username, password)
    principal = client.principal()

    ev, _ = find_event_by_uid(principal, args.uid)
    if ev is None:
        print(f"Event with UID '{args.uid}' not found.", file=sys.stderr)
        sys.exit(1)

    try:
        ev.delete()
        print(f"Event {args.uid} deleted successfully.")
    except Exception as e:
        print(f"Error deleting event: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_search(args):
    """Search events by summary text."""
    url, username, password = load_credentials()
    client = connect(url, username, password)
    principal = client.principal()
    calendars = get_calendars(principal)

    query = args.query.lower()
    found = []

    for cal in calendars:
        try:
            events = cal.search(start=datetime(1970, 1, 1, tzinfo=TZ_UTC),
                                end=datetime(2100, 1, 1, tzinfo=TZ_UTC),
                                event=True)
            for ev in events:
                ics_data = ev.data if hasattr(ev, "data") else ""
                summary = extract_ics_field(ics_data, "SUMMARY") or ""
                if query in summary.lower():
                    dtstart = extract_ics_dt(ics_data, "DTSTART")
                    uid = extract_ics_field(ics_data, "UID") or "unknown"
                    found.append({
                        "uid": uid,
                        "summary": summary,
                        "start": fmt_datetime(dtstart) if dtstart else "unknown",
                    })
        except Exception:
            continue

    if not found:
        print(f"No events matching '{args.query}'")
        return

    print(f"Found {len(found)} event(s) matching '{args.query}':\n")
    for ev in found:
        print(f"  [{ev['uid']}]")
        print(f"  Summary: {ev['summary']}")
        print(f"  Start:   {ev['start']}")
        print()


def main():
    parser = argparse.ArgumentParser(description="CalDAV CLI — manage calendar events")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("calendars", help="List all calendars")

    list_p = sub.add_parser("list", help="List events")
    list_p.add_argument("--from", dest="from_date", type=lambda s: parse_datetime(s))
    list_p.add_argument("--to", dest="to_date", type=lambda s: parse_datetime(s))
    list_p.add_argument("--range", choices=["today", "week"], default="today")
    list_p.add_argument("--calendar", default=None)

    create_p = sub.add_parser("create", help="Create an event")
    create_p.add_argument("--title", required=True)
    create_p.add_argument("--start", required=True)
    create_p.add_argument("--end", required=True)
    create_p.add_argument("--description", default=None)
    create_p.add_argument("--location", default=None)
    create_p.add_argument("--calendar", default=None)

    update_p = sub.add_parser("update", help="Update an event")
    update_p.add_argument("uid")
    update_p.add_argument("--title", default=None)
    update_p.add_argument("--start", default=None)
    update_p.add_argument("--end", default=None)

    sub.add_parser("delete", help="Delete an event").add_argument("uid")

    search_p = sub.add_parser("search", help="Search events")
    search_p.add_argument("query")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "calendars":
        cmd_calendars(args)
    elif args.command == "list":
        if args.from_date is None:
            now = datetime.now(TZ_UTC)
            if args.range == "today":
                args.from_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
                args.to_date = args.from_date + timedelta(days=1)
            elif args.range == "week":
                today = now.date()
                args.from_date = datetime.combine(today - timedelta(days=today.weekday()), datetime.min.time()).replace(tzinfo=TZ_UTC)
                args.to_date = args.from_date + timedelta(days=7)
        cmd_list(args)
    elif args.command == "create":
        cmd_create(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "delete":
        cmd_delete(args)
    elif args.command == "search":
        cmd_search(args)


if __name__ == "__main__":
    main()
