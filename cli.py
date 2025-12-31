"""CLI interface using Textual for Ollama client."""
from textual.app import App, ComposeResult
from textual.screen import Screen
from textual.containers import Container, Vertical, Horizontal, ScrollableContainer
from textual.widgets import (
    Header, Footer, Button, Input, Select, Static, ListView, ListItem, Label
)
from textual.binding import Binding
from textual import events
from textual.events import Click
from typing import Optional
import asyncio
import concurrent.futures
from ollama_client import OllamaClient
from thread_manager import ThreadManager
from config import Config


class ClickableMessage(Static):
    """A clickable Static widget that copies its content to clipboard when clicked."""
    
    def __init__(self, content: str, role: str = "assistant", **kwargs):
        if role == "assistant":
            text = f"[bold green]Assistant:[/bold green] {content}"
        else:
            text = f"[bold blue]You:[/bold blue] {content}"
        super().__init__(text, **kwargs)
        # Store plain text content (without Rich markup)
        self._message_content = self._strip_rich_markup(content) if content else ""
        self._role = role
        if role == "assistant":
            self.can_focus = True
    
    def _strip_rich_markup(self, text: str) -> str:
        """Strip Rich markup tags from text."""
        import re
        # Remove Rich markup tags like [bold], [green], etc.
        text = re.sub(r'\[/?[^\]]+\]', '', text)
        return text
    
    def on_click(self, event: Click) -> None:
        """Handle clicks to copy message content."""
        if self._role == "assistant" and hasattr(self, '_message_content'):
            content = self._message_content
            # Ensure content is plain text string
            if not isinstance(content, str):
                content = str(content)
            
            # Copy to clipboard with proper UTF-8 encoding
            # Try pyperclip first (handles UTF-8 correctly on all platforms)
            try:
                import pyperclip
                # Ensure content is properly encoded as UTF-8 string
                pyperclip.copy(content)
                self.app.notify("Message copied to clipboard!", severity="success")
            except ImportError:
                # Fallback to system clipboard commands
                try:
                    import subprocess
                    import sys
                    if sys.platform == "win32":
                        # On Windows, use PowerShell Set-Clipboard for UTF-8 support
                        # Escape single quotes for PowerShell
                        escaped_content = content.replace("'", "''")
                        ps_command = f"Set-Clipboard -Value @'\n{escaped_content}\n'@"
                        subprocess.run(
                            ["powershell", "-Command", ps_command],
                            check=True,
                            timeout=5
                        )
                    elif sys.platform == "darwin":
                        subprocess.run(
                            ["pbcopy"],
                            input=content.encode('utf-8'),
                            check=True
                        )
                    else:
                        subprocess.run(
                            ["xclip", "-selection", "clipboard"],
                            input=content.encode('utf-8'),
                            check=True
                        )
                    self.app.notify("Message copied to clipboard!", severity="success")
                except Exception as e:
                    self.app.notify(f"Failed to copy: {str(e)}", severity="error")


class ModelSelectScreen(Screen):
    """Screen for selecting a model."""
    
    def __init__(self, client: OllamaClient, **kwargs):
        super().__init__(**kwargs)
        self.client = client
        self.selected_model = None
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Static("Select a Model", classes="title"),
            Select(id="model_select", prompt="Loading models...", options=[("Loading...", None)]),
            Horizontal(
                Button("Select", id="select_btn", variant="primary"),
                Button("Cancel", id="cancel_btn", variant="default"),
            ),
            classes="centered"
        )
        yield Footer()
    
    def on_mount(self) -> None:
        """Load models when screen mounts."""
        self.load_models()
    
    def load_models(self) -> None:
        """Load available models from server."""
        try:
            models = self.client.list_models()
            model_options = [(m.get("name", "unknown"), m.get("name")) for m in models]
            if model_options:
                self.query_one("#model_select", Select).set_options(model_options)
            else:
                self.query_one("#model_select", Select).set_options([("No models available", None)])
        except Exception as e:
            self.query_one("#model_select", Select).set_options([(f"Error: {str(e)}", None)])
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "select_btn":
            select_widget = self.query_one("#model_select", Select)
            if select_widget.value != Select.BLANK:
                self.selected_model = select_widget.value
                self.dismiss(self.selected_model)
        elif event.button.id == "cancel_btn":
            self.dismiss(None)


class ServerSelectScreen(Screen):
    """Screen for selecting or entering server URL."""
    
    def __init__(self, current_url: str, **kwargs):
        super().__init__(**kwargs)
        self.current_url = current_url
        self.selected_url = None
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Static("Configure Ollama Server", classes="title"),
            Static("Server URL:", classes="label"),
            Input(id="server_input", value=self.current_url, placeholder="http://localhost:11434"),
            Horizontal(
                Button("Connect", id="connect_btn", variant="primary"),
                Button("Cancel", id="cancel_btn", variant="default"),
            ),
            classes="centered"
        )
        yield Footer()
    
    def on_mount(self) -> None:
        """Focus the input when screen mounts."""
        self.query_one("#server_input", Input).focus()
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "connect_btn":
            input_widget = self.query_one("#server_input", Input)
            url = input_widget.value.strip()
            if url:
                self.selected_url = url
                self._dismiss_value = url
                self.dismiss(url)
            else:
                self.notify("Please enter a valid URL", severity="warning")
        elif event.button.id == "cancel_btn":
            self._dismiss_value = None
            self.dismiss(None)


class ThreadSelectScreen(Screen):
    """Screen for selecting or creating a thread."""
    
    def __init__(self, thread_manager: ThreadManager, **kwargs):
        super().__init__(**kwargs)
        self.thread_manager = thread_manager
        self.selected_thread = None
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Static("Select a Thread", classes="title"),
            ListView(id="thread_list"),
            Horizontal(
                Button("New Thread", id="new_btn", variant="primary"),
                Button("Select", id="select_btn", variant="primary"),
                Button("Delete", id="delete_btn", variant="error"),
                Button("Cancel", id="cancel_btn", variant="default"),
            ),
            classes="centered"
        )
        yield Footer()
    
    def on_mount(self) -> None:
        """Load threads when screen mounts."""
        self.load_threads()
    
    def load_threads(self) -> None:
        """Load available threads."""
        threads = self.thread_manager.list_threads()
        list_view = self.query_one("#thread_list", ListView)
        list_view.clear()
        
        # Store thread_id mapping since UUIDs can't be used as IDs
        if not hasattr(self, '_thread_id_map'):
            self._thread_id_map = {}
        
        for idx, thread in enumerate(threads):
            name = thread.get("name", "Unnamed")
            model = thread.get("model", "unknown")
            msg_count = thread.get("message_count", 0)
            display_text = f"{name} ({model}) - {msg_count} messages"
            thread_id = thread.get("thread_id")
            # Use index as ID (valid identifier) and store mapping
            item_id = f"thread_{idx}"
            self._thread_id_map[item_id] = thread_id
            list_view.append(ListItem(Label(display_text), id=item_id))
    
    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle thread selection."""
        # Get the actual thread_id from the mapping
        item_id = event.item.id
        if hasattr(self, '_thread_id_map') and item_id in self._thread_id_map:
            self.selected_thread = self._thread_id_map[item_id]
        else:
            self.selected_thread = None
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "new_btn":
            self.dismiss("new")
        elif event.button.id == "select_btn":
            if self.selected_thread:
                self.dismiss(self.selected_thread)
            else:
                self.notify("Please select a thread first", severity="warning")
        elif event.button.id == "delete_btn":
            if self.selected_thread:
                thread = self.thread_manager.get_thread(self.selected_thread)
                thread_name = thread.get("name", "Unnamed") if thread else "this thread"
                # For CLI, we'll use a simple confirmation dialog
                # In Textual, we can use a modal dialog, but for simplicity, just delete
                if self.thread_manager.delete_thread(self.selected_thread):
                    self.notify(f"Thread '{thread_name}' deleted", severity="success")
                    self.selected_thread = None
                    self.load_threads()
                else:
                    self.notify("Failed to delete thread", severity="error")
            else:
                self.notify("Please select a thread to delete", severity="warning")
        elif event.button.id == "cancel_btn":
            self.dismiss(None)


class ChatScreen(App):
    """Main chat interface."""
    
    CSS_PATH = "chat.css"
    
    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit"),
        Binding("ctrl+n", "new_thread", "New Thread"),
        Binding("ctrl+t", "threads", "Threads"),
        Binding("f2", "model", "Model (F2)"),
        Binding("ctrl+s", "server", "Server"),
        Binding("ctrl+d", "delete_thread", "Delete Thread"),
    ]
    
    def __init__(self, client: OllamaClient, thread_manager: ThreadManager, config: Config, **kwargs):
        super().__init__(**kwargs)
        self.client = client
        self.thread_manager = thread_manager
        self.config = config
        self.current_thread_id: Optional[str] = None
        self.current_model: Optional[str] = None
        self.is_streaming = False
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Vertical(
            Static(id="status", classes="status"),
            ScrollableContainer(id="chat_area", classes="chat-area"),
            id="main_container"
        )
        yield Horizontal(
            Input(id="message_input", placeholder="Type your message... (Ctrl+Enter to send, /help for commands)"),
            Button("Send", id="send_btn", variant="primary"),
            id="input_container"
        )
        yield Footer()
    
    def on_mount(self) -> None:
        """Initialize chat screen."""
        server_status = f"Server: {self.client.base_url}"
        if self.current_model:
            self.update_status(f"{server_status} | Model: {self.current_model} | Select a thread to start.")
        else:
            self.update_status(f"{server_status} | Not connected. Select a model and thread to start.")
        self.query_one("#message_input", Input).focus()
    
    def update_status(self, message: str) -> None:
        """Update status bar."""
        status = self.query_one("#status", Static)
        status.update(message)
    
    async def action_new_thread(self) -> None:
        """Create a new thread."""
        if not self.current_model:
            self.notify("Please select a model first", severity="warning")
            return
        
        thread_id = self.thread_manager.create_thread(self.current_model)
        await self.load_thread(thread_id)
        self.notify("New thread created", severity="success")
    
    async def action_threads(self) -> None:
        """Show thread selection screen."""
        screen = ThreadSelectScreen(self.thread_manager)
        
        # Store callback in screen to be called on dismiss
        async def handle_result(result):
            if result == "new":
                if not self.current_model:
                    self.notify("Please select a model first", severity="warning")
                    return
                thread_id = self.thread_manager.create_thread(self.current_model)
                await self.load_thread(thread_id)
            elif result:
                await self.load_thread(result)
        
        screen._result_handler = handle_result
        
        # Override dismiss to call handler
        original_dismiss = screen.dismiss
        def dismiss_with_handler(result=None):
            # Call handler in async context
            if hasattr(screen, '_result_handler'):
                asyncio.create_task(screen._result_handler(result))
            return original_dismiss(result)
        screen.dismiss = dismiss_with_handler
        
        # Push screen
        await self.push_screen(screen)
    
    async def action_delete_thread(self) -> None:
        """Delete the current thread."""
        if not self.current_thread_id:
            self.notify("No thread selected", severity="warning")
            return
        
        thread = self.thread_manager.get_thread(self.current_thread_id)
        thread_name = thread.get("name", "Unnamed") if thread else "this thread"
        
        if self.thread_manager.delete_thread(self.current_thread_id):
            self.notify(f"Thread '{thread_name}' deleted", severity="success")
            self.current_thread_id = None
            # Clear chat area
            from textual.containers import ScrollableContainer
            chat_area = self.query_one("#chat_area", ScrollableContainer)
            chat_area.remove_children()
            # Update status
            server_status = f"Server: {self.client.base_url}"
            if self.current_model:
                self.update_status(f"{server_status} | Model: {self.current_model} | No thread selected")
            else:
                self.update_status(f"{server_status} | Select a model and thread to start")
        else:
            self.notify("Failed to delete thread", severity="error")
    
    async def action_model(self) -> None:
        """Show model selection screen."""
        try:
            # Debug: notify that action was called
            self.notify("Opening model selection...", severity="information")
            
            screen = ModelSelectScreen(self.client)
            
            # Store callback to handle result
            def handle_result(result):
                if result:
                    self.current_model = result
                    self.config.default_model = result
                    server_status = f"Server: {self.client.base_url}"
                    self.update_status(f"{server_status} | Model: {result}")
                    self.notify(f"Model set to {result}", severity="success")
            
            # Override dismiss to call our handler
            original_dismiss = screen.dismiss
            def dismiss_with_handler(result=None):
                handle_result(result)
                return original_dismiss(result)
            screen.dismiss = dismiss_with_handler
            
            # Push screen - don't wait, let it handle dismissal
            await self.push_screen(screen)
            self.notify("Model screen pushed", severity="information")
        except Exception as e:
            self.notify(f"Error opening model selection: {str(e)}", severity="error")
            import traceback
            traceback.print_exc()
    
    async def action_server(self) -> None:
        """Show server URL configuration screen."""
        screen = ServerSelectScreen(self.client.base_url)
        
        # Store callback to handle result
        def handle_result(result):
            if result:
                # Update config
                self.config.server_url = result
                
                # Reinitialize client
                self.client = OllamaClient(result)
                
                # Test connection
                if self.client.test_connection():
                    self.notify(f"Connected to {result}", severity="success")
                else:
                    self.notify(f"Could not connect to {result}", severity="warning")
                
                # Update status
                server_status = f"Server: {result}"
                if self.current_model:
                    self.update_status(f"{server_status} | Model: {self.current_model}")
                else:
                    self.update_status(f"{server_status} | Select a model to start")
                
                # Reload models
                try:
                    models = self.client.list_models()
                    if models:
                        self.notify(f"Found {len(models)} model(s)", severity="information")
                except Exception as e:
                    self.notify(f"Error loading models: {str(e)}", severity="error")
        
        # Override dismiss to call our handler
        original_dismiss = screen.dismiss
        def dismiss_with_handler(result=None):
            handle_result(result)
            return original_dismiss(result)
        screen.dismiss = dismiss_with_handler
        
        # Just push the screen - don't wait, let it handle dismissal
        await self.push_screen(screen)
    
    async def load_thread(self, thread_id: str) -> None:
        """Load a thread and display its messages."""
        thread = self.thread_manager.get_thread(thread_id)
        if not thread:
            self.notify("Thread not found", severity="error")
            return
        
        self.current_thread_id = thread_id
        self.current_model = thread.get("model")
        self.config.default_model = self.current_model
        
        # Update status
        thread_name = thread.get("name", "Unnamed")
        server_status = f"Server: {self.client.base_url}"
        self.update_status(f"{server_status} | Thread: {thread_name} | Model: {self.current_model}")
        
        # Clear and load messages
        from textual.containers import ScrollableContainer
        chat_area = self.query_one("#chat_area", ScrollableContainer)
        chat_area.remove_children()
        
        messages = thread.get("messages", [])
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            self.add_message_to_chat(role, content)
    
    def add_message_to_chat(self, role: str, content: str) -> None:
        """Add a message to the chat area."""
        from textual.containers import ScrollableContainer
        chat_area = self.query_one("#chat_area", ScrollableContainer)
        
        # Use ClickableMessage widget for both user and assistant messages
        widget = ClickableMessage(content, role=role, classes=f"message {role}-message")
        
        chat_area.mount(widget)
        chat_area.scroll_end()
    
    async def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle message input submission."""
        if event.input.id == "message_input":
            message = event.input.value.strip()
            if not message:
                return
            
            # Handle commands
            if message.startswith("/"):
                await self.handle_command(message)
                event.input.value = ""
                return
            
            if not self.current_thread_id or not self.current_model:
                self.notify("Please select a model and thread first", severity="warning")
                return
            
            if self.is_streaming:
                self.notify("Please wait for current response to finish", severity="warning")
                return
            
            # Add user message
            self.add_message_to_chat("user", message)
            # Save user message first (before getting response to ensure it's in history)
            if not self.thread_manager.add_message(self.current_thread_id, "user", message):
                self.notify("Failed to save message to thread", severity="error")
                return
            event.input.value = ""
            
            # Get response
            await self.send_message(message)
    
    async def handle_command(self, command: str) -> None:
        """Handle chat commands."""
        parts = command.split()
        cmd = parts[0].lower()
        
        if cmd == "/help":
            help_text = """
Commands:
  /new - Create new thread
  /threads - Show thread list (Ctrl+T)
  /delete - Delete current thread (Ctrl+D)
  /model - Select model (F2)
  /server - Configure server URL (Ctrl+S)
  /exit - Exit application (Ctrl+Q)

Keyboard Shortcuts:
  F2 - Select model
  Ctrl+T - Threads
  Ctrl+N - New thread
  Ctrl+S - Server
  Ctrl+D - Delete thread
  Ctrl+Q - Quit
            """
            self.notify(help_text, severity="information", timeout=5)
        elif cmd == "/new":
            await self.action_new_thread()
        elif cmd == "/threads":
            await self.action_threads()
        elif cmd == "/delete":
            await self.action_delete_thread()
        elif cmd == "/model" or cmd == "/m":
            await self.action_model()
        elif cmd == "/server":
            await self.action_server()
        elif cmd == "/exit":
            await self.action_quit()
        else:
            self.notify(f"Unknown command: {cmd}. Type /help for help.", severity="warning")
    
    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "send_btn":
            input_widget = self.query_one("#message_input", Input)
            input_widget.post_message(Input.Submitted(input_widget))
    
    async def send_message(self, user_message: str) -> None:
        """Send message to Ollama and stream response."""
        if not self.current_thread_id or not self.current_model:
            return
        
        self.is_streaming = True
        
        try:
            # Validate thread and model
            if not self.current_thread_id or not self.current_model:
                raise ValueError("Thread or model not set")
            
            # Get conversation history - ensure we have the latest messages
            messages = self.thread_manager.get_messages(self.current_thread_id)
            
            # Validate messages format
            if not messages:
                raise ValueError("No messages found in thread")
            
            # Ensure messages are in correct format for Ollama API
            formatted_messages = []
            for msg in messages:
                if not isinstance(msg, dict):
                    continue
                role = msg.get("role")
                content = msg.get("content")
                if role and content:
                    formatted_messages.append({"role": role, "content": str(content)})
            
            if not formatted_messages:
                raise ValueError("No valid messages found in thread")
            
            # Create streaming response widget
            from textual.containers import ScrollableContainer
            chat_area = self.query_one("#chat_area", ScrollableContainer)
            response_widget = ClickableMessage("", role="assistant", classes="message assistant-message")
            chat_area.mount(response_widget)
            chat_area.scroll_end()
            
            # Stream response
            full_response = ""
            async for chunk in self.stream_chat(formatted_messages):
                if "error" in chunk:
                    raise Exception(chunk["error"])
                if "message" in chunk and "content" in chunk["message"]:
                    content = chunk["message"]["content"]
                    full_response += content
                    # Update widget with new content
                    response_widget.update(f"[bold green]Assistant:[/bold green] {full_response}")
                    # Update stored content for copying
                    response_widget._message_content = full_response
                    chat_area.scroll_end()
                    await asyncio.sleep(0)  # Yield to event loop
            
            # Save assistant response
            if full_response:
                self.thread_manager.add_message(self.current_thread_id, "assistant", full_response)
        
        except Exception as e:
            self.notify(f"Error: {str(e)}", severity="error")
            from textual.containers import ScrollableContainer
            chat_area = self.query_one("#chat_area", ScrollableContainer)
            error_widget = Static(f"[red]Error: {str(e)}[/red]", classes="message")
            chat_area.mount(error_widget)
        
        finally:
            self.is_streaming = False
    
    async def stream_chat(self, messages: list):
        """Stream chat response from Ollama."""
        import concurrent.futures
        import queue
        
        # Use a queue to pass chunks from background thread to async generator
        chunk_queue = queue.Queue()
        
        def _stream():
            try:
                # Ensure we have a valid model
                if not self.current_model:
                    chunk_queue.put({"error": "No model selected"})
                    return
                
                # Ensure messages are properly formatted
                if not messages or not isinstance(messages, list):
                    chunk_queue.put({"error": "Invalid messages format"})
                    return
                
                for chunk in self.client.chat(self.current_model, messages, stream=True):
                    chunk_queue.put(chunk)
            except Exception as e:
                # Put error in queue
                chunk_queue.put({"error": str(e)})
            finally:
                # Signal end of stream
                chunk_queue.put(None)
        
        # Run streaming in executor
        loop = asyncio.get_event_loop()
        executor = concurrent.futures.ThreadPoolExecutor()
        future = loop.run_in_executor(executor, _stream)
        
        # Yield chunks as they arrive
        while True:
            # Check if future is done
            if future.done():
                # Get any remaining chunks
                while not chunk_queue.empty():
                    chunk = chunk_queue.get_nowait()
                    if chunk is None:
                        break
                    yield chunk
                break
            
            # Try to get a chunk (non-blocking)
            try:
                chunk = chunk_queue.get_nowait()
                if chunk is None:
                    # End of stream
                    break
                yield chunk
            except queue.Empty:
                # No chunk yet, yield control and check again
                await asyncio.sleep(0.01)
        
        # Clean up
        executor.shutdown(wait=False)
    
    async def action_quit(self) -> None:
        """Quit the application."""
        self.exit()


def run_cli(server_url: Optional[str] = None, model: Optional[str] = None):
    """Run the CLI interface.
    
    Args:
        server_url: Optional Ollama server URL
        model: Optional default model name
    """
    try:
        config = Config()
        
        if server_url:
            config.server_url = server_url
        
        if model:
            config.default_model = model
        
        client = OllamaClient(config.server_url)
        thread_manager = ThreadManager()
        
        # Test connection
        if not client.test_connection():
            print(f"Warning: Could not connect to Ollama server at {config.server_url}")
            print("You can still proceed, but connection will be tested when needed.")
        
        app = ChatScreen(client, thread_manager, config)
        
        # Set default model if provided (will be used in on_mount)
        if config.default_model:
            app.current_model = config.default_model
        
        app.run()
    except KeyboardInterrupt:
        print("\nExiting...")
    except Exception as e:
        print(f"Error launching CLI: {e}")
        import traceback
        traceback.print_exc()
        raise

