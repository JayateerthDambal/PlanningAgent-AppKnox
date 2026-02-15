from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from app.agent import PlanningAgent
from app.models import Plan, PlanDiff
from app.persistence import init_db, list_conversations

console = Console()

HELP_TEXT = """
[bold]Available commands:[/bold]
  [cyan]/show[/cyan]       Display the current plan as a table
  [cyan]/summary[/cyan]    Show a summary of the current plan
  [cyan]/versions[/cyan]   List all plan versions
  [cyan]/exec[/cyan]       Show an executive summary of the whole conversation
  [cyan]/history[/cyan]    Show recent message history
  [cyan]/help[/cyan]       Show this message
  [cyan]/exit[/cyan]       Quit
"""


def render_plan(plan: Plan) -> None:
    table = Table(title=f"{plan.title}  [dim](v{plan.version})[/dim]", show_lines=True)
    table.add_column("#", style="dim", width=3)
    table.add_column("Step", style="bold")
    table.add_column("Details")
    for i, step in enumerate(plan.steps, 1):
        table.add_row(str(i), step.title, step.description or "")
    console.print(table)


def render_diff(diff: PlanDiff) -> None:
    if diff.is_empty():
        return
    console.print(Panel("[bold]Plan Changes[/bold]", style="yellow"))
    for s in diff.added:
        console.print(f"  [green][+] {s.title}[/green]")
    for s in diff.removed:
        console.print(f"  [red][-] {s.title}[/red]")
    for s in diff.modified:
        console.print(f"  [yellow][~] {s.title}[/yellow]")


def render_response(agent_response, agent: PlanningAgent) -> None:
    console.print(Panel(agent_response.text, title="[bold cyan]Agent[/bold cyan]", border_style="cyan"))

    if agent_response.plan:
        render_plan(agent_response.plan)

    if agent_response.diff and not agent_response.diff.is_empty():
        render_diff(agent_response.diff)

    if agent_response.compressed:
        console.print("[dim][INFO] Context compressed to stay within token limit.[/dim]")

    tokens = agent.state.token_estimate
    if tokens:
        cfg_limit = 8000
        pct = min(100, int(tokens / cfg_limit * 100))
        bar_filled = int(pct / 5)
        bar = "█" * bar_filled + "░" * (20 - bar_filled)
        color = "green" if pct < 60 else ("yellow" if pct < 80 else "red")
        console.print(f"[dim]Tokens: [{color}]{bar}[/{color}] {tokens}/{cfg_limit} ({pct}%)[/dim]")


def run_cli(args: argparse.Namespace) -> None:
    init_db()

    if args.list_conversations:
        rows = list_conversations()
        if not rows:
            console.print("[yellow]No saved conversations found.[/yellow]")
            return
        t = Table(title="Saved Conversations")
        t.add_column("ID", style="cyan")
        t.add_column("Last Updated")
        t.add_column("Plan ID")
        for r in rows:
            t.add_row(r["id"][:8] + "...", r["updated_at"], r["current_plan_id"] or "-")
        console.print(t)
        return

    agent = PlanningAgent(
        conversation_id=args.conversation_id,
        mode=args.mode,
    )

    mode_label = type(agent._llm).__name__
    console.print(Panel(
        f"[bold green]Planning Agent[/bold green]  [dim]({mode_label})[/dim]\n"
        f"Conversation ID: [cyan]{agent.conversation_id}[/cyan]\n"
        "Type [bold]/help[/bold] for commands or just start chatting!",
        border_style="green",
    ))

    while True:
        try:
            user_input = console.input("[bold yellow]You:[/bold yellow] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Bye![/dim]")
            break

        if not user_input:
            continue

        # -- Built-in slash commands --
        if user_input == "/exit":
            console.print("[dim]Bye![/dim]")
            break

        if user_input == "/help":
            console.print(HELP_TEXT)
            continue

        if user_input == "/show":
            plan = agent._tools.current_plan()
            if plan:
                render_plan(plan)
            else:
                console.print("[yellow]No plan created yet.[/yellow]")
            continue

        if user_input == "/summary":
            plan = agent._tools.current_plan()
            if plan:
                lines = [f"**{plan.title}** (v{plan.version})\n"]
                for i, s in enumerate(plan.steps, 1):
                    lines.append(f"{i}. {s.title}")
                console.print(Panel("\n".join(lines), title="Plan Summary", border_style="blue"))
            else:
                console.print("[yellow]No plan yet.[/yellow]")
            continue

        if user_input == "/versions":
            versions = agent._tools.plan_versions()
            if not versions:
                console.print("[yellow]No plan versions found.[/yellow]")
                continue
            t = Table(title="Plan Versions")
            t.add_column("Version", style="cyan")
            t.add_column("Title")
            t.add_column("Steps")
            t.add_column("Updated")
            for v in versions:
                t.add_row(str(v.version), v.title, str(len(v.steps)), v.updated_at.strftime("%H:%M:%S"))
            console.print(t)
            continue

        if user_input == "/exec":
            summary = agent.executive_summary()
            console.print(Panel(summary, title="Executive Summary", border_style="magenta"))
            continue

        if user_input == "/history":
            for msg in agent.state.messages[-10:]:
                role_color = "yellow" if msg.role == "user" else "cyan"
                console.print(f"[{role_color}]{msg.role.upper()}:[/{role_color}] {msg.content[:200]}")
            continue

        # -- Normal chat turn --
        response = agent.chat(user_input)
        render_response(response, agent)


def main() -> None:
    parser = argparse.ArgumentParser(description="Conversational Planning Agent")
    parser.add_argument("--mode", choices=["auto", "openai", "rule"], default="auto",
                        help="LLM mode: auto (default), openai, or rule (offline)")
    parser.add_argument("--conversation-id", default=None,
                        help="Resume an existing conversation by ID")
    parser.add_argument("--list-conversations", action="store_true",
                        help="List saved conversations and exit")
    args = parser.parse_args()
    run_cli(args)


if __name__ == "__main__":
    main()
