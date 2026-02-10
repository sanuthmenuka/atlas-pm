from __future__ import annotations

import argparse
import json
import sys
from typing import Optional

from .app import build_orchestrator
from .errors import ConfirmRequiredError


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="atlaspm")
    parser.add_argument("--config", help="Path to config.yaml", default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)

    pulse = sub.add_parser("pulse")
    pulse.add_argument("--project", required=True)
    pulse.add_argument("--json", action="store_true")

    triage = sub.add_parser("triage")
    triage.add_argument("--project", required=True)
    triage.add_argument("--confirm", action="store_true")
    triage.add_argument("--post-nudges", action="store_true")
    triage.add_argument("--json", action="store_true")

    release = sub.add_parser("release-check")
    release.add_argument("--service", required=True)
    release.add_argument("--env", required=True)
    release.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    orch = build_orchestrator(args.config)

    try:
        if args.cmd == "pulse":
            report = orch.pulse(project_key=args.project, actor="cli")
        elif args.cmd == "triage":
            report = orch.triage(
                project_key=args.project,
                actor="cli",
                confirm=args.confirm,
                post_nudges=args.post_nudges,
            )
        else:
            report = orch.release_check(service=args.service, env=args.env, actor="cli")
    except ConfirmRequiredError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    wants_json = getattr(args, "json", False)
    if wants_json:
        print(json.dumps(report.to_json(), indent=2))
    else:
        print(report.to_markdown())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
