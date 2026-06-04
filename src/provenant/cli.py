"""The ``provenant`` command: run a headless demo audit, or serve the API."""

from __future__ import annotations

import argparse
import secrets
import sys

from provenant.core.display_contract import VerifiedFigure
from provenant.extract.synthetic import demo_bill
from provenant.runtime import build_runtime


def _demo() -> int:
    runtime = build_runtime()
    bill = demo_bill()
    thread_id = secrets.token_hex(8)
    state = runtime.start(
        thread_id=thread_id,
        case_id="cli-demo",
        upload=bill.upload,
        provider_name=str(bill.upload.get("provider", "the provider")),
    )
    print(f"\nProvenant demo audit — status: {state.status}\n")
    for event in state.events:
        print(f"  [{event.node:<9}] {event.summary}")

    if state.findings is not None:
        book = state.rebuild_book(runtime.engine.signer)
        total = state.findings.present_total(book)
        if isinstance(total, VerifiedFigure):
            print(f"\n  Provable total overcharge: {total.display}  (receipt {total.receipt_id})")

    final = runtime.resume(thread_id, approved=True)
    print(f"\n  Final status: {final.status}")
    print(f"  Cost: ${final.cost.get('spent_usd', '0')} / ${final.cost.get('max_cost_usd', '?')}")
    print(f"  Audit ledger head: {final.ledger_head[:16]}…\n")
    return 0


def _serve(host: str, port: int) -> int:
    try:
        import uvicorn
    except ImportError:  # pragma: no cover
        print("uvicorn is required to serve. `uv sync` installs it.", file=sys.stderr)
        return 1
    uvicorn.run("provenant.api.app:app", host=host, port=port)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="provenant", description="Provenant CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run a headless demo audit and print the result")
    serve = sub.add_parser("serve", help="run the FastAPI app with uvicorn")
    serve.add_argument("--host", default="0.0.0.0")
    serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    if args.command == "demo":
        return _demo()
    if args.command == "serve":
        return _serve(args.host, args.port)
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
