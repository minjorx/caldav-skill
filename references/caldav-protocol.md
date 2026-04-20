# CalDAV Protocol Reference (RFC 4791)

## What is CalDAV?

CalDAV (Calendaring Extensions to WebDAV, RFC 4791) is a protocol defined as an extension of WebDAV (RFC 2518) that allows clients to access and manage calendar data on remote servers.

## Key Concepts

### URL Structure

A typical CalDAV principal URL pattern:
```
https://server.example.com/principals/users/username@domain.com/events/
```

The server hosts multiple calendars under a user's principal. The `/events/` path component is the calendar home-set.

### HTTP Methods Used

CalDAV uses standard HTTP methods:
- `OPTIONS` — discover server capabilities
- `GET` — retrieve calendar resource (iCalendar format)
- `PUT` — create/update calendar events
- `DELETE` — delete calendar events
- `PROPFIND` — query calendar properties (list calendars)
- `REPORT` — query calendar events (date-range queries)

### iCalendar Format (RFC 5545)

Events are stored and transferred in iCalendar format:

```
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Example Corp//EN
BEGIN:VEVENT
UID:unique-id@example.com
DTSTART:20260420T140000Z
DTEND:20260420T150000Z
SUMMARY:Team Meeting
DESCRIPTION:Weekly sync
LOCATION:Conference Room
DTSTAMP:20260420T120000Z
END:VEVENT
END:VCALENDAR
```

### Key iCalendar Properties

| Property | Description |
|----------|-------------|
| `UID` | Globally unique event identifier |
| `DTSTART` | Event start time (UTC or local with TZID) |
| `DTEND` | Event end time |
| `SUMMARY` | Event title/summary |
| `DESCRIPTION` | Event description |
| `LOCATION` | Event location |
| `DTSTAMP` | Timestamp of event creation/modification |

### Authentication

Most CalDAV servers use HTTP Basic Auth or Digest Auth over HTTPS. The `caldav` Python library handles authentication via the DAVClient.

### Principal URL

The principal URL identifies a user on the CalDAV server. From the principal, clients discover:
- Calendar home-set (where calendars are stored)
- Scheduled calendars
- Free-busy URL

### Calendar Home-Set

A collection of all calendars belonging to a user, typically at:
```
/principals/users/username@domain.com/
```

### Common Server Paths

| Server | Calendar URL Pattern |
|--------|---------------------|
| Nextcloud | `/remote.php/dav/calendars/username/` |
| Radicale | `/{username}/` |
| iCloud | `/principal/users/username/` |
| Zimbra | `/home/username/` |
| SOGo | `/SOGo/dav/username/` |

## Python `caldav` Library

### Connection

```python
import caldav

client = caldav.DAVClient(url="https://example.com/principals/users/user/", 
                           username="user", 
                           password="pass")
principal = client.principal()
calendars = principal.calendars()
```

### Key Objects

- `DAVClient` — connection to the server
- `Principal` — represents the authenticated user
- `Calendar` — a calendar collection
- `Event` — an individual calendar event

### Common Operations

```python
# List calendars
for cal in calendars:
    print(cal.url, cal.name)

# Fetch events by date range
events = calendar.date_search(start, end)

# Create event (iCalendar string)
calendar.save_event(ics_data)

# Update event
event.update(ics_data)

# Delete event
event.delete()
```

## References

- [RFC 4791 - CalDAV](https://www.rfc-editor.org/rfc/rfc4791)
- [RFC 5545 - iCalendar](https://www.rfc-editor.org/rfc/rfc5545)
- [RFC 6638 - CalDAV Scheduling](https://www.rfc-editor.org/rfc/rfc6638)
- [Python caldav library](https://github.com/python-caldav/python-caldav)
