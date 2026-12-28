"""Simple fallback CLI for DOOM (the primary TUI is app.cli.tui)."""

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from app.core.agent import DoomAgent

console = Console()


def main():
    doom = DoomAgent()
    session_id = None

    console.print(
        Panel(
            "[bold red]◢ DOOM[/bold red]\n"
            "[white]Your personal intelligence system[/white]",
            border_style="red",
        )
    )
    console.print("[dim]Use /new, /history, /help or /exit.[/dim]")

    while True:
        try:
            message = console.input("\n[bold cyan]YOU > [/bold cyan]").strip()
            if not message:
                continue
            command = message.lower()
            if command in {"/exit", "/quit"}:
                console.print("[bold red]DOOM shutting down...[/bold red]")
                break
            if command == "/new":
                session_id = None
                console.print("[dim]New temporary conversation. It will be saved after your first message.[/dim]")
                continue
            if command == "/history":
                sessions = doom.memory.list_sessions()
                if not sessions:
                    console.print("[dim]No saved conversations yet.[/dim]")
                else:
                    for index, session in enumerate(sessions, start=1):
                        console.print(f"[cyan]{index}.[/cyan] {session[1]}")
                continue
            if command == "/help":
                console.print("/new  /history  /open N  /delete N  /help  /exit")
                continue
            if command.startswith("/open "):
                parts = message.split(maxsplit=1)
                sessions = doom.memory.list_sessions()
                try:
                    index = int(parts[1]) - 1
                    session_id = sessions[index][0]
                    console.print(f"[dim]Opened: {sessions[index][1]}[/dim]")
                    for item in doom.memory.get_history(session_id):
                        label = "YOU" if item["role"] == "user" else "DOOM"
                        console.print(f"[bold]{label}[/bold]")
                        console.print(Markdown(item["content"]) if label == "DOOM" else item["content"])
                except (ValueError, IndexError):
                    console.print("[red]Invalid conversation number. Use /history first.[/red]")
                continue

            session_id, response = doom.chat_with_session(message, session_id)
            console.print(Panel(Markdown(response), title="[bold red]DOOM[/bold red]", border_style="red"))

        except KeyboardInterrupt:
            console.print("\n[bold red]DOOM shutting down...[/bold red]")
            break


if __name__ == "__main__":
    main()
