"""Clean, chat-first DOOM terminal interface."""

import os
import re
from typing import Optional

from rich.markdown import Markdown
from rich.table import Table
from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, RichLog, Select, Static

from app.core.agent import DoomAgent


def clean_markdown_response(content: str) -> str:
    """Remove an unnecessary outer ```markdown fence without touching inner code."""
    text = content.strip()
    lines = text.splitlines()
    if (
        len(lines) >= 3
        and re.fullmatch(r"```(?:markdown|md)\s*", lines[0].strip(), re.IGNORECASE)
        and lines[-1].strip() == "```"
    ):
        return "\n".join(lines[1:-1]).strip()
    return content


class DeleteConfirmScreen(ModalScreen[bool]):
    """Small confirmation dialog used by the /delete command."""

    CSS = """
    DeleteConfirmScreen {
        align: center middle;
        background: $background 75%;
    }

    #delete-dialog {
        width: 56;
        height: auto;
        padding: 1 2;
        border: round #ff465d;
        background: #101827;
    }

    #delete-dialog Button {
        width: 1fr;
        margin: 1 1 0 0;
    }

    #confirm-delete {
        background: #5f2638;
        border: round #ff465d;
    }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="delete-dialog"):
            yield Static(
                "[bold #ff465d]DELETE CONVERSATION?[/bold #ff465d]\n\n"
                "This removes the selected conversation and its messages.\n"
                "This action cannot be undone."
            )
            with Horizontal():
                yield Button("Cancel", id="cancel-delete")
                yield Button("Delete", id="confirm-delete", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "confirm-delete")

    def action_cancel(self) -> None:
        self.dismiss(False)

    BINDINGS = [("escape", "cancel", "Cancel")]


class DoomTUI(App):
    TITLE = "DOOM | Personal Intelligence"
    HORIZONTAL_BREAKPOINTS = [
        (0, "-normal"),
        (90, "-wide"),
        (125, "-very-wide"),
    ]

    MODULES = {
        "intelligence": ("Intelligence", "Research and analysis tools will appear here."),
        "tasks": ("Tasks", "Task planning and tracking will appear here."),
        "workspace": ("Workspace", "Your project and file workspace will appear here."),
        "settings": ("Settings", "DOOM preferences and privacy controls will appear here."),
    }

    CSS = """
    Screen { background: #1f222b; color: #d5d8e0; padding: 1 2 0 2; }
    #topbar { height: 4; }
    #logo { width: 13; }
    #identity { width: 1fr; }
    #module-select { width: 24; background: #2a2e39; }
    #main { height: 1fr; }
    #welcome { height: auto; border: round #a9a4e8; padding: 0 2; margin-top: 1; }
    #chat { height: 1fr; margin-top: 1; background: #1f222b; scrollbar-size-vertical: 1; scrollbar-background: #1f222b; scrollbar-color: #3a3f4d; }
    #spacer { height: 1fr; }
    #hint { width: 100%; text-align: right; color: #8b91a3; }
    #statusline { height: 2; border-top: solid #3a3f4d; color: #8b91a3; }
    #activity { width: 1fr; }
    #count { width: auto; }
    #inputbar { height: 3; padding: 1 1; background: #2a2e39; }
    #inputbar:focus-within { background: #333847; }
    #prompt { width: 2; color: #ff5c70; }
    #composer, #composer:focus { width: 1fr; height: 1; border: none; padding: 0; background: transparent; }
    #composer:disabled { opacity: 60%; }
    #footer { height: 3; margin-top: 1; }
    """

    BINDINGS = [
        ("ctrl+c", "quit", "Exit DOOM"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.agent = DoomAgent()
        # None means an unsaved draft; SQLite is touched only on first send.
        self.session_id: Optional[str] = None
        self.pending_delete_session_id: Optional[str] = None
        self.current_module = "chat"
        self.is_processing = False
        self.command_view_active = False

    def compose(self) -> ComposeResult:
        with Horizontal(id="topbar"):
            yield Static(
                "[#ff8a7a]    ▄█▄[/]\n[#ff6b6b]   ▄▀ ▀▄[/]\n"
                "[#ff5c70]  ▄▀ ▲ ▀▄[/]\n[#c52849] ▀▀▀▀▀▀▀▀▀[/]",
                id="logo",
            )
            with Vertical(id="identity"):
                yield Static("[bold]DOOM[/] [#8b91a3]Personal assistant · dev/v0.3[/]", id="brand")
                yield Static("[#31c77b]●[/] Running locally · Qwen 2.5 3B", id="top-status")
                yield Select(
                    [("AI Chat", "chat")] + [(title, key) for key, (title, _) in self.MODULES.items()],
                    value="chat", allow_blank=False, id="module-select", compact=True,
                )
        with Vertical(id="main"):
            yield Static(
                "[bold #a9a4e8]How can I help today?[/]\n"
                "Type a message to start. A conversation is saved after your first send.\n"
                "Commands: /new  /history  /open 1  /delete 1  /help  /exit",
                id="welcome",
            )
            yield RichLog(id="chat", wrap=True, markup=False, highlight=False)
            yield Static("", id="spacer")
            yield Static("/new  /history  /help", id="hint")
            with Horizontal(id="statusline"):
                yield Static("Enter to send", id="activity")
                yield Static("", id="count")
            with Horizontal(id="inputbar"):
                yield Static(">", id="prompt")
                yield Input(placeholder="Message DOOM, or type /help", id="composer")
            yield Static("", id="footer")

    def on_mount(self) -> None:
        self.query_one("#chat", RichLog).display = False
        self.query_one("#composer", Input).focus()
        self.refresh_status()

    def refresh_status(self) -> None:
        # The chat log takes the free space once it is visible.
        self.query_one("#spacer").display = not self.query_one("#chat").display
        saved = len(self.agent.memory.list_sessions())
        self.query_one("#count", Static).update(f"{saved} saved conversation(s)")
        folder = os.getcwd().replace(os.path.expanduser("~"), "~", 1)
        grid = Table.grid(expand=True, padding=(0, 2))
        for justify in ("left", "left", "left", "right"):
            grid.add_column(justify=justify, ratio=1, no_wrap=True, overflow="ellipsis")
        grid.add_row(*(Text(t, style="#8b91a3") for t in ("mode", "workspace", "/model", "session")))
        grid.add_row(
            Text("[CHAT]", style="#a9a4e8"), Text(folder), Text("qwen2.5:3b"),
            Text("saved" if self.session_id else "draft"),
        )
        self.query_one("#footer", Static).update(grid)

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id != "module-select":
            return
        self.current_module = str(event.value)
        composer = self.query_one("#composer", Input)
        if self.current_module == "chat":
            composer.disabled = self.is_processing
            self.render_current_chat()
            return

        composer.disabled = True
        self.call_after_refresh(self.refresh_status)
        self.query_one("#welcome", Static).display = False
        chat = self.query_one("#chat", RichLog)
        chat.clear()
        chat.display = True
        title, description = self.MODULES[self.current_module]
        chat.write(Text(title.upper(), style="bold #ff465d"))
        chat.write(Markdown(description + "\n\nReturn to **AI Chat** from the top menu to continue your conversation."))

    def render_current_chat(self) -> None:
        welcome = self.query_one("#welcome", Static)
        chat = self.query_one("#chat", RichLog)
        chat.clear()
        if not self.session_id:
            welcome.display = True
            chat.display = False
            self.refresh_status()
            return

        history = self.agent.memory.get_history(self.session_id)
        welcome.display = False
        chat.display = True
        for item in history:
            if item["role"] == "user":
                chat.write(Text("YOU", style="bold #8da9d8"))
                chat.write(Text(item["content"]))
            else:
                chat.write(Text("◢ DOOM", style="bold #ff465d"))
                chat.write(Markdown(clean_markdown_response(item["content"])))
        self.refresh_status()

    def show_history(self) -> None:
        self.call_after_refresh(self.refresh_status)
        self.command_view_active = True
        sessions = self.agent.memory.list_sessions()
        welcome = self.query_one("#welcome", Static)
        chat = self.query_one("#chat", RichLog)
        welcome.display = False
        chat.display = True
        chat.clear()

        if not sessions:
            chat.write(Text("NO SAVED CONVERSATIONS", style="bold #8da9d8"))
            chat.write(Text("Your conversations will appear here after you send a message."))
            return

        table = Table(title="SAVED CONVERSATIONS", expand=True, border_style="#344968")
        table.add_column("#", style="#ff465d", justify="right", width=4)
        table.add_column("Conversation", style="#e6edf7")
        table.add_column("Last activity", style="dim", width=22)
        for index, (_, title, created_at, last_message) in enumerate(sessions, start=1):
            table.add_row(str(index), title, str(last_message or created_at or "")[:19])
        chat.write(table)
        chat.write(Text("Open one with /open 1  ·  Delete one with /delete 1", style="dim"))

    def show_help(self) -> None:
        self.call_after_refresh(self.refresh_status)
        self.command_view_active = True
        help_text = """# DOOM commands

- `/new` — start a fresh, unsaved conversation draft.
- `/history` — show saved conversations.
- `/open 1` — open a conversation by its number in the history list.
- `/delete 1` — delete a saved conversation after confirmation.
- `/help` — show this help.
- `/exit` or `/quit` — close DOOM.

A conversation is saved only after you send its first message. Typing and then leaving a draft does not create a database entry."""
        self.query_one("#welcome", Static).display = False
        chat = self.query_one("#chat", RichLog)
        chat.clear()
        chat.display = True
        chat.write(Markdown(help_text))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        message = event.value.strip()
        if not message or self.is_processing:
            return
        event.input.value = ""

        if message.startswith("/"):
            self.handle_command(message)
            return
        if self.current_module != "chat":
            self.query_one("#activity", Static).update("Select AI Chat to send a message to DOOM.")
            self.query_one("#activity", Static).display = True
            return

        self.submit_message(message)

    def handle_command(self, command_text: str) -> None:
        parts = command_text.strip().split(maxsplit=1)
        command = parts[0].lower()
        argument = parts[1].strip() if len(parts) > 1 else ""

        if command in {"/exit", "/quit"}:
            self.exit()
        elif command == "/new":
            self.session_id = None
            self.command_view_active = False
            self.render_current_chat()
            self.query_one("#activity", Static).update("New temporary chat · not saved yet")
            self.query_one("#activity", Static).display = True
        elif command == "/history":
            self.show_history()
        elif command == "/help":
            self.show_help()
        elif command == "/open":
            self.open_conversation(argument)
        elif command == "/delete":
            self.confirm_delete_conversation(argument)
        else:
            self.query_one("#activity", Static).update(f"Unknown command: {command}. Type /help for available commands.")
            self.query_one("#activity", Static).display = True

    def open_conversation(self, argument: str) -> None:
        try:
            index = int(argument) - 1
            sessions = self.agent.memory.list_sessions()
            if index < 0 or index >= len(sessions):
                raise IndexError
        except (ValueError, IndexError):
            self.query_one("#activity", Static).update("Use /history, then /open 1 (enter a valid conversation number).")
            self.query_one("#activity", Static).display = True
            return

        self.session_id = sessions[index][0]
        self.command_view_active = False
        self.render_current_chat()
        self.query_one("#activity", Static).update(f"Opened: {sessions[index][1]}")
        self.query_one("#activity", Static).display = True
        self.query_one("#composer", Input).focus()

    def confirm_delete_conversation(self, argument: str) -> None:
        try:
            index = int(argument) - 1
            sessions = self.agent.memory.list_sessions()
            if index < 0 or index >= len(sessions):
                raise IndexError
        except (ValueError, IndexError):
            self.query_one("#activity", Static).update("Use /history, then /delete 1 (enter a valid conversation number).")
            self.query_one("#activity", Static).display = True
            return

        self.pending_delete_session_id = sessions[index][0]
        self.push_screen(DeleteConfirmScreen(), self.handle_delete_confirmation)

    def handle_delete_confirmation(self, confirmed: bool) -> None:
        session_id = self.pending_delete_session_id
        self.pending_delete_session_id = None
        if not confirmed or not session_id:
            self.query_one("#composer", Input).focus()
            return

        deleted = self.agent.memory.delete_session(session_id)
        if deleted and self.session_id == session_id:
            self.session_id = None
            self.render_current_chat()
        self.query_one("#activity", Static).update(
            "Conversation deleted." if deleted else "Conversation was not found."
        )
        self.refresh_status()
        self.query_one("#activity", Static).display = True
        self.query_one("#composer", Input).focus()

    def submit_message(self, message: str) -> None:
        if self.command_view_active:
            self.render_current_chat()
            self.command_view_active = False
        self.query_one("#welcome", Static).display = False
        chat = self.query_one("#chat", RichLog)
        chat.display = True
        self.query_one("#spacer").display = False
        chat.write(Text("YOU", style="bold #8da9d8"))
        chat.write(Text(message))

        self.is_processing = True
        composer = self.query_one("#composer", Input)
        composer.disabled = True
        activity = self.query_one("#activity", Static)
        activity.update("DOOM is thinking...")
        activity.display = True
        self.process_message(message, self.session_id)

    @work(thread=True, group="chat", exclusive=True)
    def process_message(self, message: str, session_id: Optional[str]) -> None:
        try:
            actual_session_id, response = self.agent.chat_with_session(message, session_id)
        except Exception as error:  # Keep the UI responsive and report the failure.
            self.call_from_thread(self.display_error, str(error))
            return
        self.call_from_thread(self.display_response, response, actual_session_id)

    def display_response(self, response: str, session_id: str) -> None:
        self.session_id = session_id
        chat = self.query_one("#chat", RichLog)
        chat.write(Text("◢ DOOM", style="bold #ff465d"))
        chat.write(Markdown(clean_markdown_response(response)))
        self.finish_processing()
        self.refresh_status()

    def display_error(self, error: str) -> None:
        chat = self.query_one("#chat", RichLog)
        chat.write(Text("DOOM could not complete that request.", style="bold #ff8796"))
        chat.write(Text(error, style="dim"))
        self.finish_processing()

    def finish_processing(self) -> None:
        self.is_processing = False
        self.query_one("#activity", Static).update("Enter to send")
        composer = self.query_one("#composer", Input)
        composer.disabled = self.current_module != "chat"
        composer.focus()


if __name__ == "__main__":
    DoomTUI().run()
