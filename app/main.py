
from app.core.agent import DoomAgent
from rich.console import Console
from rich.panel import Panel

console = Console()

def main():

    doom = DoomAgent()

    console.print(
        Panel(
            "[bold red]DOOM AI AGENT[/bold red]\n"
            "[white]Personal Intelligence System[/white]",
            border_style="red"
        )
    )

    while True:

        try:
            message = console.input("\n[bold cyan]YOU > [/bold cyan]")

            if message.lower() in ["/exit", "/quit"]:
                console.print("[bold red]DOOM shutting down...[/bold red]")
                break

            if not message.strip():
                continue

            response = doom.chat(message)

            console.print(
                Panel(response, title="DOOM", border_style="red")
            )

        except KeyboardInterrupt:
            console.print("\nDOOM shutting down...")
            break


if __name__ == "__main__":
    main()
