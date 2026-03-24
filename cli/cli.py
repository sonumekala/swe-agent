#!/usr/bin/env python3
"""
Chase Dev Associate — CLI Interface
A rich terminal chat client for the APEX software engineer agent.

Usage:
  python cli.py                    # interactive chat
  python cli.py "build me a..."   # single prompt
  python cli.py --url http://...  # point to remote server
"""

import sys
import json
import click
import requests
from pathlib import Path
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich import box
from rich.syntax import Syntax
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory

console = Console()

BANNER = """
[bold cyan]╔═══════════════════════════════════════════════════════╗[/]
[bold cyan]║[/]  [bold white]APEX[/] [dim]— AI Software Engineer Agent[/]                  [bold cyan]║[/]
[bold cyan]║[/]  [dim]Java · Spring Boot · Python · AWS · Confluence · Bitbucket[/] [bold cyan]║[/]
[bold cyan]╚═══════════════════════════════════════════════════════╝[/]

[dim]Commands:  /clear — new session   /files — list generated files
           /read <path> — view a file   /exit — quit[/]
"""

def call_agent(base_url: str, message: str, session_id: str) -> dict:
    resp = requests.post(
        f"{base_url}/chat",
        json={"message": message, "session_id": session_id},
        timeout=300,
    )
    resp.raise_for_status()
    return resp.json()


def stream_agent(base_url: str, message: str, session_id: str):
    """Stream SSE events from the agent, yield (type, data) tuples."""
    with requests.post(
        f"{base_url}/chat/stream",
        json={"message": message, "session_id": session_id},
        stream=True,
        timeout=300,
    ) as resp:
        resp.raise_for_status()
        for raw_line in resp.iter_lines():
            if not raw_line:
                continue
            line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
            if line.startswith("data: "):
                try:
                    payload = json.loads(line[6:])
                    yield payload["type"], payload["data"]
                except Exception:
                    pass


def show_files(base_url: str):
    resp = requests.get(f"{base_url}/files", timeout=10)
    data = resp.json()
    files = data.get("files", [])
    if not files:
        console.print("[dim]No files generated yet.[/]")
        return
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
    table.add_column("File", style="white")
    table.add_column("Size", style="dim", justify="right")
    for f in files:
        table.add_row(f["path"], f"{f['size']:,} B")
    console.print(Panel(table, title=f"[cyan]Generated Files[/]  [dim]{data.get('output_dir','')}[/]"))


def show_file(base_url: str, path: str):
    resp = requests.get(f"{base_url}/files/read", params={"path": path}, timeout=10)
    if resp.status_code == 404:
        console.print(f"[red]File not found:[/] {path}")
        return
    data = resp.json()
    content = data["content"]
    # pick lexer from extension
    ext = Path(path).suffix.lstrip(".")
    lexer_map = {"java": "java", "py": "python", "yml": "yaml", "yaml": "yaml",
                 "xml": "xml", "json": "json", "sh": "bash", "md": "markdown"}
    lexer = lexer_map.get(ext, "text")
    console.print(Panel(
        Syntax(content, lexer, theme="monokai", line_numbers=True),
        title=f"[cyan]{path}[/]",
    ))


@click.command()
@click.argument("prompt", required=False)
@click.option("--url", default="http://localhost:8000", help="APEX server URL")
@click.option("--session", default="cli-default", help="Session ID for memory")
@click.option("--no-stream", is_flag=True, help="Disable streaming (use sync endpoint)")
def main(prompt, url, session, no_stream):
    """Chase Dev Associate — AI Software Engineer Agent CLI."""

    # Health check
    try:
        r = requests.get(f"{url}/health", timeout=5)
        r.raise_for_status()
    except Exception:
        console.print(f"[red]Cannot reach APEX server at {url}[/]")
        console.print("[dim]Start it with:  cd backend && python server.py[/]")
        sys.exit(1)

    # Single-prompt mode
    if prompt:
        console.print(f"[bold cyan]You:[/] {prompt}\n")
        if no_stream:
            with console.status("[cyan]APEX is thinking...[/]"):
                result = call_agent(url, prompt, session)
            console.print(Markdown(result["output"]))
        else:
            _stream_and_print(url, prompt, session)
        return

    # Interactive mode
    console.print(BANNER)
    history_file = Path.home() / ".apex_history"
    ps = PromptSession(
        history=FileHistory(str(history_file)),
        auto_suggest=AutoSuggestFromHistory(),
    )

    while True:
        try:
            user_input = ps.prompt("\n[APEX] > ", multiline=False).strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye.[/]")
            break

        if not user_input:
            continue

        # Built-in commands
        if user_input.lower() in ("/exit", "/quit", "exit", "quit"):
            console.print("[dim]Goodbye.[/]")
            break
        elif user_input.lower() == "/clear":
            requests.post(f"{url}/clear", json={"session_id": session})
            console.print("[green]✓ Session cleared.[/]")
            continue
        elif user_input.lower() == "/files":
            show_files(url)
            continue
        elif user_input.lower().startswith("/read "):
            path = user_input[6:].strip()
            show_file(url, path)
            continue
        elif user_input.lower() in ("/help", "?"):
            console.print(Markdown(
                "**Commands:**\n"
                "- `/clear` — start a new conversation\n"
                "- `/files` — list all generated code files\n"
                "- `/read <path>` — view a generated file\n"
                "- `/exit` — quit\n\n"
                "**Example prompts:**\n"
                "- `Read the Confluence page at pageId=123456 and implement the service`\n"
                "- `Search Confluence for 'Payment API spec' and build a Spring Boot service`\n"
                "- `Browse the payment-service repo in Bitbucket and add a Kafka consumer`\n"
            ))
            continue

        # Send to agent
        console.print(f"[bold cyan]You:[/] {user_input}")
        if no_stream:
            with console.status("[cyan]APEX is thinking...[/]"):
                result = call_agent(url, user_input, session)
            console.print(f"\n[bold green]APEX:[/]")
            console.print(Markdown(result["output"]))
            if result.get("tool_calls"):
                console.print(f"[dim]Tools used: {len(result['tool_calls'])}[/]")
        else:
            _stream_and_print(url, user_input, session)


def _stream_and_print(url: str, message: str, session: str):
    """Stream agent response with live display."""
    tool_lines = []
    response_chunks = []

    console.print(f"\n[bold green]APEX:[/]")

    for event_type, data in stream_agent(url, message, session):
        if event_type == "tool":
            tool_lines.append(data)
            console.print(f"  [dim]{data}[/]")
        elif event_type == "token":
            response_chunks.append(data)
            print(data, end="", flush=True)
        elif event_type == "done":
            print()   # newline after streaming
        elif event_type == "error":
            console.print(f"\n[red]Error: {data}[/]")


if __name__ == "__main__":
    main()
