"""The user's time zone: it decides which day today is."""
import datetime as dt
import re
import zoneinfo

OFFSET = re.compile(r"([+-])(\d\d):(\d\d)")
MACHINE_ZONES = ("localtime", "Factory")  # in some databases they stand for the machine or for no zone


def parse_zone(name):
    """The tzinfo of "timezone": an IANA name or a fixed offset. The zone of the machine is never used.

    Raises ValueError with the message for the user when name cannot be used.
    """
    if name == "UTC":
        return dt.timezone.utc
    usage = 'use an IANA name such as "America/Santiago" or an offset such as "-03:00"'
    if not isinstance(name, str):
        raise ValueError(f"timezone: {name!r} is not a text; {usage}.")
    offset = OFFSET.fullmatch(name)
    if offset:
        sign, hours, minutes = offset.groups()
        delta = dt.timedelta(hours=int(hours), minutes=int(minutes))
        if int(minutes) > 59 or delta > dt.timedelta(hours=14):
            raise ValueError(f"timezone: {name!r} is out of range; offsets go from -14:00 to +14:00.")
        return dt.timezone(-delta if sign == "-" else delta)
    unknown = f"timezone: unknown {name!r}; {usage}."
    if not name or name[0] in "+-" or name in MACHINE_ZONES:
        raise ValueError(unknown)
    names = zoneinfo.available_timezones()
    if not names:
        raise ValueError(f"timezone: this Python has no time zone data, so {name!r} cannot be read (usual on Windows). "
                 'Write a fixed offset such as "-03:00" in data/profile.json, or run `pip install tzdata`.')
    if name not in names:
        raise ValueError(unknown)
    return zoneinfo.ZoneInfo(name)
