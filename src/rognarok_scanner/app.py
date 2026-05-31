"""Unified entry point for GUI and CLI modes."""

from __future__ import annotations

import sys

from rognarok_scanner.cli.main import cli
from rognarok_scanner.gui.app import main as gui_main
from rognarok_scanner.tui.app import main as tui_main


def main() -> int:
    """Start GUI by default, or route known CLI commands to click."""

    args = sys.argv[1:]
    if args and args[0] == "tui":
        return tui_main()

    if not args or args[0] == "gui":
        if args and args[0] == "gui":
            sys.argv = [sys.argv[0], *args[1:]]
        return gui_main()

    if args[0] in {"ping", "traceroute", "--help", "-h"}:
        cli.main(args=args, prog_name="rognarok-scanner", standalone_mode=True)
        return 0

    print("Unknown mode. Use: rognarok-scanner gui | tui | ping | traceroute | --help")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
