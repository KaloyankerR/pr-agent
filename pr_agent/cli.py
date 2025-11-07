from __future__ import annotations

import argparse
import asyncio

from .agent.pr_agent import COMMANDS, PRAgent


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Minimal PR-Agent CLI")
    parser.add_argument("--pr-url", required=True, help="Pull request URL")
    parser.add_argument("command", choices=COMMANDS, help="Command to execute")
    parser.add_argument("rest", nargs=argparse.REMAINDER, help="Additional command arguments")
    parser.add_argument("--dry-run", action="store_true", help="Print output without publishing")
    return parser


async def _run_async(pr_url: str, command: str, rest: list[str], publish: bool) -> None:
    agent = PRAgent(publish=publish)
    success = await agent.handle_request(pr_url, [command, *rest])
    if not success:
        raise SystemExit(1)


def run() -> None:
    args = _parser().parse_args()
    asyncio.run(_run_async(args.pr_url, args.command, args.rest, publish=not args.dry_run))


if __name__ == "__main__":
    run()

