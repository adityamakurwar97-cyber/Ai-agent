"""ResourceHunter Phase 1 command-line entry point."""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console
from rich.table import Table
from rich.text import Text

from agent.llm import Rating, assess, expand
from agent.ranking import rank, total
from agent.search import Hit, SearchError, search, unique


def display(hits: list[Hit], rows: list[Rating]) -> None:
    """Render provider titles, original URLs, summaries, and component scores."""
    table = Table(title="ResourceHunter", caption="C = credibility · R = recency · Rel = relevance")
    for name in ("Title", "Link", "Type", "Level", "Summary", "Score"):
        table.add_column(name, overflow="fold", ratio=2 if name in {"Summary", "Link"} else 1)
    for row in rows:
        hit = hits[row.id]
        score = f"{total(row)}/30\nC {row.credibility}\nR {row.recency}\nRel {row.relevance}"
        table.add_row(Text(hit.title), Text(hit.url), row.type, row.level, Text(row.summary), score)
    Console().print(table)


def main() -> int:
    """Run a search, returning an exit status suitable for shell scripts."""
    parser = argparse.ArgumentParser(description="Find and rank learning resources for a topic.")
    parser.add_argument("topic", help="Learning topic (quote multi-word topics)")
    topic = parser.parse_args().topic.strip()
    if not topic:
        parser.error("Enter a nonempty topic.")
    load_dotenv(Path(__file__).with_name(".env"))
    errors = Console(stderr=True)
    needed = ("GEMINI_API_KEY", "TAVILY_API_KEY")
    missing = [name for name in needed if not os.getenv(name, "").strip()]
    if missing:
        errors.print("Set these keys in .env: " + ", ".join(missing))
        return 2
    hits: list[Hit] = []
    try:
        with OpenAI(
            api_key=os.environ["GEMINI_API_KEY"].strip(),
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            timeout=45, max_retries=0,
        ) as client:
            for query in expand(client, topic):
                hits.extend(search(os.environ["TAVILY_API_KEY"], query))
            hits = unique(hits)
            if not hits:
                print("No usable results across the four searches.")
                return 0
            rows = rank(assess(client, topic, hits))
    except (SearchError, RuntimeError) as exc:
        errors.print(Text(str(exc), style="red"))
        return 1
    if rows:
        display(hits, rows)
    else:
        print("No resources passed the quality thresholds.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
