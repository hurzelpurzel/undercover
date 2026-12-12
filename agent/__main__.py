"""Work the UnderCover claims queue."""

import argparse

from agent.main import result_line, run, waiting_claim_ids


def main(argv: list[str] | None = None) -> None:
    """Work one claim, or every waiting claim in queue order."""
    parser = argparse.ArgumentParser(description="Work the UnderCover claims queue.")
    parser.add_argument(
        "claim_id",
        nargs="?",
        help="Work one claim; omit to work every waiting claim.",
    )
    args = parser.parse_args(argv)
    claim_ids = [args.claim_id] if args.claim_id else waiting_claim_ids()
    for claim_id in claim_ids:
        run(claim_id, claim_id)
        print(result_line(claim_id))


if __name__ == "__main__":
    main()
