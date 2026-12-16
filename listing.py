from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from unicodedata import combining, east_asian_width
import dateparser

ESC = "\033"
def acs(text: str) -> str:
    return f"{ESC}(0{text}{ESC}(B"


#### [AI-GENERATED]

def display_width(s: str) -> int:
    return sum(
        0 if combining(c) else
        2 if east_asian_width(c) in ("W", "F") else 1
        for c in s
    )


def truncate(s: str, width: int) -> str:
    if display_width(s) <= width:
        return s

    result = ""
    used = 0

    for c in s:
        cw = display_width(c)
        if used + cw > width - 1:
            break
        result += c
        used += cw

    return result + "…"

def chunk_text(s: str, width: int) -> list[str]:
    return [s[i:i+width] for i in range(0, len(s), width)]

def pad(s: str, width: int) -> str:
    return s + " " * max(0, width - display_width(s))


def make_border(left, middle, right, widths):
    return (
        acs(left) +
        acs("q").join(acs("q") * (w + 2) for w in widths) +
        acs(right)
    )


def render_table(rows, terminal_width):
    if not rows:
        print("  no deadlines found.")
        return

    headers = ["id", "status", "deadline", "title", "desc"]
    available = max(20, terminal_width - 3)
    widths = [5, 9, 19, 25, 25]
    total = sum(widths)

    if total > available:
        excess = total - available
        for i in range(len(widths) - 1, -1, -1):
            reduction = min(excess, widths[i] - 4)
            widths[i] -= reduction
            excess -= reduction
            if excess <= 0:
                break

    def border(left, middle, right):
        segments = [
            acs("q" * (w + 2))
            for w in widths
        ]
    
        return (
            acs(left)
            + acs(middle).join(segments)
            + acs(right)
        )

    def line(values):
        result = acs("x")
        for value, width in zip(values, widths):
            result += " " + pad(value, width) + " " + acs("x")
        return result

    print(border("l", "w", "k"))
    print(line(headers))
    print(border("t", "n", "u"))
    
    for i, datarow in enumerate(rows):
        cols = [
            chunk_text(str(col), width)
            for col, width in zip(datarow, widths)
        ]
    
        max_rows = max(map(len, cols))
    
        for idx in range(max_rows):
            row = [
                col[idx] if idx < len(col) else ""
                for col in cols
            ]
            print(line(row)) 

        if i < len(rows)-1: print(border("t", "n", "u"))

    print(border("m", "v", "j"))


def list_deadlines(db, args, width, user_tz):
    now = datetime.now(user_tz)
    today = now.date()

    # select initial dataset
    mode = args.mode

    if mode in ("p", "pending", "o", "overdue", "t", "today"):
        records = db.get_pending()
    elif mode in ("c", "completed"):
        records = db.get_completed()
    else:
        records = db.get_pending() + db.get_completed()

    # convert timestamps to local datetime
    entries = []

    for record in records:
        id_, title, description, timestamp, completed = record
        deadline = datetime.fromtimestamp(timestamp, timezone.utc)
        deadline = deadline.astimezone(user_tz)

        entries.append({
            "id": id_,
            "title": title,
            "description": description or "",
            "deadline": deadline,
            "completed": bool(completed),
        })

    # mode filtering
    if mode in ("o", "overdue"):
        entries = [
            e for e in entries
            if e["deadline"] < now
        ]

    elif mode in ("t", "today"):
        entries = [
            e for e in entries
            if e["deadline"].date() == today
        ]

    # relative date filters
    if args.today:
        entries = [
            e for e in entries
            if e["deadline"].date() == today
        ]

    if args.week:
        entries = [
            e for e in entries
            if now <= e["deadline"] <= now + timedelta(days=7)
        ]

    if args.month:
        entries = [
            e for e in entries
            if now <= e["deadline"] <= now + timedelta(days=30)
        ]

    # explicit date boundaries
    def parse_boundary(value):
        if not value:
            return None

        dt = dateparser.parse(
            value,
            settings={
                "TIMEZONE": str(user_tz),
                "RETURN_AS_TIMEZONE_AWARE": True,
            }
        )

        if dt is None:
            raise ValueError(f"cannot parse date: {value}")

        return dt

    before = parse_boundary(args.before)
    after = parse_boundary(args.after)

    if before:
        entries = [e for e in entries if e["deadline"] <= before]

    if after:
        entries = [e for e in entries if e["deadline"] >= after]

    # fuzzy search
    if args.search:
        query = args.search.lower()

        def similarity(entry):
            text = (
                entry["title"] + " " + entry["description"]
            ).lower()

            if query in text:
                return 1.0

            return SequenceMatcher(None, query, text).ratio()

        entries = [
            e for e in entries
            if similarity(e) >= 0.35
        ]

        entries.sort(key=similarity, reverse=True)

    # sorting
    else:
        sorters = {
            "nearest": lambda e: e["deadline"],
            "furthest": lambda e: -e["deadline"].timestamp(),
            "newest": lambda e: -e["deadline"].timestamp(),
            "oldest": lambda e: e["deadline"].timestamp(),
            "alphabetical": lambda e: e["title"].lower(),
            "reverse-alpha": lambda e: e["title"].lower(),
        }

        entries.sort(key=sorters[args.sort])

        if args.sort == "reverse-alpha":
            entries.reverse()

    # formatting
    rows = []

    for e in entries:
        deadline = e["deadline"]

        if e["completed"]:
            status = "done"
        elif deadline < now:
            status = "overdue!"
        elif deadline.date() == today:
            status = "today"
        else:
            status = "pending"

        rows.append([
            e["id"],
            status,
            deadline.strftime("%Y-%m-%d %H:%M"),
            e["title"],
            e["description"],
        ])

    render_table(rows, width)

    print(f"\n  {len(entries)} deadline(s) found.")

#### end of [AI-GENERATED]
