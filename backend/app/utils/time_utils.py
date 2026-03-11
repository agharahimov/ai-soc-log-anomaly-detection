from datetime import datetime

def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError, OverflowError):
        try:
            from dateutil import parser

            return parser.parse(value)
        except (ImportError, ValueError, TypeError, OverflowError):
            return None
