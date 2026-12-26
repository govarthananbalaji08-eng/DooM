from textual.screen import ModalScreen
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Static, Input, Footer, RichLog, ListView, ListItem, Button
from textual import work

from app.core.agent import DoomAgent

class DeleteConfirmScreen(ModalScreen[bool]):

    CSS = """
    DeleteConfirmScreen {
        align: center middle;
    }

    #delete-dialog {
        width: 54;
        height: auto;
        padding: 1 2;
        border: round #ff334f;
        background: #101522;
    }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="delete-dialog"):
            yield Static(
                "[bold #ff334f]DELETE CONVERSATION?[/bold #ff334f]\n\n"
                "This conversation and its messages will be deleted.\n"
                "This action cannot be undone."
            )

            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Delete", id="confirm", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "confirm")

    def action_cancel(self) -> None:
        self.dismiss(False)

    BINDINGS = [
        ("escape", "cancel", "Cancel")
    ]
class DoomTUI(App):    
    TITLE = "DOOM | Personal Intelligence"
    
    def on_button_pressed(self, event: Button.Pressed) -> None:

        if event.button.id == "new-chat":
           self.session_id = self.agent.memory.create_session()

           chat = self.query_one("#chat", RichLog)
           chat.clear()

           self.query_one("#composer", Input).focus()

           self.run_worker(
               self.refresh_sessions(),
               name="refresh-sessions"
        ) 

        elif event.button.id == "delete-chat":
            if not self.session_id:
                return

            self.session_to_delete = self.session_id

            self.push_screen(
                DeleteConfirmScreen(),
                self.handle_delete_confirmation
        )
    def handle_delete_confirmation(self, confirmed: bool) -> None:

        session_id = self.session_to_delete
        self.session_to_delete = None

        if not confirmed or not session_id:
            return

        self.agent.memory.delete_session(session_id)

        self.session_id = self.agent.memory.create_session()

        self.query_one("#chat", RichLog).clear()
        self.query_one("#composer", Input).focus()

        self.run_worker(
            self.refresh_sessions(),
            name="refresh-sessions"
    )    
    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if not event.item.id or not event.item.id.startswith("session-"):
            return

        session_id = event.item.id.removeprefix("session-")
        self.session_id = session_id

        chat = self.query_one("#chat", RichLog)
        chat.clear()

        history = self.agent.memory.get_history(session_id)

        for item in history:
            if item["role"] == "user":
                chat.write(f"[bold cyan]YOU[/bold cyan]  {item['content']}")
            else:
                chat.write(f"[bold red]DOOM[/bold red]  {item['content']}")
    def __init__(self):
        super().__init__()
        self.agent = DoomAgent()
        self.session_id = None
        self.session_to_delete = None
    async def on_mount(self) -> None:
        self.session_id = self.agent.memory.create_session()
        await self.refresh_sessions()

    async def refresh_sessions(self) -> None:
        conversation_list = self.query_one("#conversation-list", ListView)

        await conversation_list.clear()

        sessions = self.agent.memory.list_sessions()

        items = [
            ListItem(
                Static(title),
                id=f"session-{session_id}"
        )
        for session_id, title, _, _ in sessions[:8]
    ]

        await conversation_list.extend(items)    
    CSS = """
    Screen {
        background: #080d18;
        color: #dce5f5;
    }

    #topbar {
        width: 1fr;
        height: 5;
        background: #111c30;
        color: #e6edf7;
        padding: 1 2;
        border: round #344968;
        text-style: bold;
    }
    #layout {
        height: 1fr;
    }

    #sidebar {
        width: 24;
        background: #0b1220;
        border-right: solid #26344b;
        padding: 1;
    }

    #sidebar-title {
        color: #ff4545;
        text-style: bold;
        padding: 1;
    }

    #sidebar-info {
        color: #8493aa;
        padding: 1;
    }

    #workspace {
        width: 1fr;
        padding: 1 2;
    }

    #welcome {
        height: 8;
        color: #dce5f5;
        text-style: bold;
        content-align: center middle;
        background: #0b1424;
        border: round #263b5a;
        margin-bottom: 1;
    }

    #chat {
        height: 1fr;
        border: round #344968;
        padding: 2;
        background: #0b1424;
        scrollbar-color: #344968;
    }    

    #composer {
        height: 3;
        margin-top: 1;
        border: round #526b91;
        background: #101b2c;
        padding: 0 1;
    }    

    #status {
        height: 2;
        color: #8493aa;
        padding: 0 1;
    }

    Input {
        border: none;
        background: #101b2c;
    }

    Footer {
        background: #0d1422;
        color: #8493aa;
    }
    """

    BINDINGS = [
        ("ctrl+c", "quit", "Exit DOOM"),
    ]
    def compose(self) -> ComposeResult:
        yield Static(
        "[bold #ff334f]◢█ DOOM █◣[/bold #ff334f]  "
        "[#8da9d8]PERSONAL INTELLIGENCE[/#8da9d8]   "
        "[bold #6ee7b7]● SYSTEM ONLINE[/bold #6ee7b7]",
        id="topbar"
)
        with Horizontal(id="layout"):
            with Vertical(id="sidebar"):
                yield Static(
                    "◈  DOOM NAVIGATION",
                    id="sidebar-title"
                )

                yield Button("＋ NEW CONVERSATION", id="new-chat")
                yield Static(
                    "[#8da9d8]CONVERSATIONS[/#8da9d8]",
                    id="sidebar-info"
                )
                yield ListView(id="conversation-list")
                yield Button(
                    "DELETE SELECTED",
                    id="delete-chat",
                    variant="error"
                ) 
                yield Static(
                    "[#8da9d8]SYSTEM[/#8da9d8]\n\n"
                    "  ◈  AI Chat\n"
                    "  ◈  Intelligence\n"
                    "  ◈  Tasks\n"
                    "  ◈  Workspace\n"
                    "  ◈  Settings",
                    id="sidebar-nav"
                )

                        
            with Vertical(id="workspace"):

                yield Static(
                    "\n"
                    "[bold #ff334f]◢█ D O O M █◣[/bold #ff334f]\n"
                    "[#8da9d8]YOUR PERSONAL INTELLIGENCE SYSTEM[/#8da9d8]\n"
                    "[dim]Think. Build. Discover.[/dim]",
                    id="welcome"
                )

                yield RichLog(
                    id="chat",
                    wrap=True,
                    markup=True
                )

                yield Input(
                    placeholder="Message DOOM... (Enter to send)",
                    id="composer"
                )

                yield Static(
                    "QWEN 2.5:3B  |  OLLAMA LOCAL  |  "
                    "SPACE MINIMAL THEME",
                    id="status"
                )

        yield Footer()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        message = event.value.strip()

        if not message:
            return

        chat = self.query_one("#chat", RichLog)

        chat.write(f"[bold cyan]YOU[/bold cyan]  {message}")
        chat.write("[bold red]DOOM[/bold red]  [dim]Thinking...[/dim]")

        event.input.value = ""

        self.process_message(message, self.session_id)


    @work(thread=True)
    def process_message(self, message: str, session_id: str) -> None:
        try:
            response = self.agent.chat(message, session_id)
        except Exception as exc:
            response = f"DOOM encountered an error: {exc}"

        self.call_from_thread(self.display_response, response)


    def display_response(self, response: str) -> None:
        chat = self.query_one("#chat", RichLog)
        chat.write(f"[bold red]DOOM[/bold red]  {response}")

        self.run_worker(
            self.refresh_sessions(),
            name="refresh-sessions"
    )
if __name__ == "__main__":
    DoomTUI().run()
