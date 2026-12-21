"""Small console helpers: coloured messages and ASCII tables."""
import sys
from decimal import Decimal

_COLOR = sys.stdout.isatty()


def _c(code, text):
    return f"\033[{code}m{text}\033[0m" if _COLOR else text


def ok(msg):
    print(_c("32;1", "[OK]    ") + msg)


def error(msg):
    print(_c("31;1", "[ERROR] ") + msg)


def warn(msg):
    print(_c("33;1", "[WARN]  ") + msg)


def info(msg):
    print(_c("36", "[INFO]  ") + msg)


def heading(text):
    line = "=" * 70
    print("\n" + _c("1", f"{line}\n  {text}\n{line}"))


def money(value):
    if value is None:
        return "-"
    return f"INR {Decimal(str(value)):,.2f}"


def _fmt(value):
    if value is None:
        return "-"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def print_table(rows, columns, empty="(no records)"):
    """columns: list of (header, key_or_callable)."""
    if not rows:
        print(empty)
        return
    table = [[_fmt(col[1](r) if callable(col[1]) else r.get(col[1])) for col in columns]
             for r in rows]
    widths = [max(len(columns[i][0]), *(len(row[i]) for row in table)) for i in range(len(columns))]
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(sep)
    print("| " + " | ".join(columns[i][0].ljust(widths[i]) for i in range(len(columns))) + " |")
    print(sep)
    for row in table:
        print("| " + " | ".join(row[i].ljust(widths[i]) for i in range(len(columns))) + " |")
    print(sep)
