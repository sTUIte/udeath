from database import UDeathDatabase
from pathlib import Path
import shutil, argparse, dateparser, tzlocal 
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from unicodedata import combining, east_asian_width
import sys
from listing import list_deadlines

user_tz = tzlocal.get_localzone()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="udeath - sTUIte deadline tracker app")

    parser.add_argument("--stuite-manifest", action="store_true", help="used by sTUIte-mcp to get specifications for AI/LLM integration")
    parser.add_argument("--stuite-call", action="store_true", help="used by sTUIte-mcp to run an action thru json-rpc for AI/LLM")

    action_subparser = parser.add_subparsers(
        dest="action", required=False, help="action to execute"
    )

    
    add_action = action_subparser.add_parser("add", aliases=['a'], help="add a deadline")
    add_action.add_argument("title", help="title of deadline")
    add_action.add_argument("deadline", help="date of deadline, can be written in natural language")
    add_action.add_argument("description", nargs="?", default="", help="description of deadline")


    remove_action = action_subparser.add_parser("remove", aliases=['r'], help="remove a deadline")
    remove_action.add_argument("target", nargs="+", help="(in order of) id and/or title of deadline")


    list_action = action_subparser.add_parser("list", aliases=['l'], help="list deadlines")
    list_action.add_argument(
        "mode", nargs="?", default="all",
        choices=["a", "all", "p", "pending", "c", "completed", "o", "overdue", "t", "today"],
        help="listing mode"
    )
    list_action.add_argument(
        "sort", nargs="?", default="nearest",
        choices=['nearest', 'furthest', 'newest', 'oldest', 'alphabetical', 'reverse-alpha'],
        help="sort mode"
    )
    list_action.add_argument("--before", type=str, required=False, help="specify the date to filter out deadlines before that date")
    list_action.add_argument("--after", type=str, required=False, help="specify the date to filter out deadlines before that date")
    list_action.add_argument("--search", type=str, required=False, help="fuzzily search the deadlines")
    list_action.add_argument("--today", action="store_true", required=False, help="output only deadlines due today")
    list_action.add_argument("--week", action="store_true", required=False, help="output only deadlines due within 7 days")
    list_action.add_argument("--month", action="store_true", required=False, help="output only deadlines due within 30 days")


    complete_action = action_subparser.add_parser("complete", aliases=['c'], help="mark a deadline as completed")
    complete_action.add_argument("id", help="id of deadline to mark as completed")

    
    args = parser.parse_args()
    

    ### 

    sz = shutil.get_terminal_size()
    width = sz.columns
    height = sz.lines

    db_path = Path("~/.config/stuite/udeath.db").expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = UDeathDatabase(str(db_path))
    db.initialize()

    
    ### post-database initalization, now to doing user's request 

    aliases = {
        "a": "add",
        "r": "remove",
        "l": "list",
        "c": "complete"
    }

    action = aliases.get(args.action, args.action)
    
    match action:
        case "add":
            dl = dateparser.parse(
                args.deadline,
                settings={
                    "TIMEZONE": str(user_tz),
                    "RETURN_AS_TIMEZONE_AWARE": True,
                }
            )

            if dl is None:
                print("panic: can't parse deadline date!")
                sys.exit(-1)

            db.add_deadline(dl, args.title, args.description)

        case "remove":
            if len(args.target) > 2: parser.error("too many target arguments.")
            try: dl_id = int(args.target[0])
            except ValueError: 
                parser.error("invalid id (first argument).")

            db.remove_deadline(id=dl_id, title=args.target[1] if len(args.target)==2 else "")

        case "list":
            try: list_deadlines(db, args, width, user_tz)
            except ValueError as e: 
                parser.error(str(e))

        case "complete":
            db.complete_deadline(int(args.id))

        case _:
            print("no such action.")
            sys.exit(-1)

    
