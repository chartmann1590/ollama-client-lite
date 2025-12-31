"""GUI interface using CustomTkinter for Ollama client."""
import customtkinter as ctk
from tkinter import scrolledtext, messagebox
import threading
from typing import Optional
from ollama_client import OllamaClient
from thread_manager import ThreadManager
from config import Config


class ChatGUI:
    """Main GUI application."""
    
    def __init__(self, server_url: Optional[str] = None, model: Optional[str] = None):
        """Initialize GUI.
        
        Args:
            server_url: Optional Ollama server URL
            model: Optional default model name
        """
        self.config = Config()
        
        if server_url:
            self.config.server_url = server_url
        
        if model:
            self.config.default_model = model
        
        # Set appearance mode and color theme
        ctk.set_appearance_mode(self.config.theme)
        ctk.set_default_color_theme("blue")
        
        # Initialize components
        self.client = OllamaClient(self.config.server_url)
        self.thread_manager = ThreadManager()
        
        self.current_thread_id: Optional[str] = None
        self.current_model: Optional[str] = None
        self.is_streaming = False
        self.response_start_mark = None
        
        # Create main window
        self.root = ctk.CTk()
        self.root.title("Ollama Client")
        self.root.geometry(f"{self.config.gui_width}x{self.config.gui_height}")
        
        self.setup_ui()
        self.load_threads_list()
        
        # Set default model if provided
        if self.config.default_model:
            self.current_model = self.config.default_model
            self.model_var.set(self.config.default_model)
            self.update_status(f"Model: {self.config.default_model}")
        
        # Test connection
        self.test_connection()
    
    def setup_ui(self):
        """Set up the user interface."""
        # Main container
        main_container = ctk.CTkFrame(self.root)
        main_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left sidebar for threads
        sidebar = ctk.CTkFrame(main_container, width=250)
        sidebar.pack(side="left", fill="y", padx=(0, 10))
        sidebar.pack_propagate(False)
        
        # Thread list header
        thread_header = ctk.CTkLabel(sidebar, text="Threads", font=ctk.CTkFont(size=16, weight="bold"))
        thread_header.pack(pady=(10, 5))
        
        # New thread button
        new_thread_btn = ctk.CTkButton(
            sidebar,
            text="+ New Thread",
            command=self.create_new_thread,
            width=200
        )
        new_thread_btn.pack(pady=5)
        
        # Thread list
        self.thread_listbox = ctk.CTkScrollableFrame(sidebar)
        self.thread_listbox.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Right side - main content
        right_side = ctk.CTkFrame(main_container)
        right_side.pack(side="right", fill="both", expand=True)
        
        # Top bar - server URL, model selector and status
        top_bar = ctk.CTkFrame(right_side)
        top_bar.pack(fill="x", padx=10, pady=(10, 5))
        
        # Server URL section
        server_label = ctk.CTkLabel(top_bar, text="Server:")
        server_label.pack(side="left", padx=5)
        
        self.server_url_var = ctk.StringVar(value=self.config.server_url)
        self.server_url_entry = ctk.CTkEntry(
            top_bar,
            textvariable=self.server_url_var,
            width=200
        )
        self.server_url_entry.pack(side="left", padx=5)
        
        # Connect/Update server button
        connect_btn = ctk.CTkButton(
            top_bar,
            text="Connect",
            command=self.update_server_url,
            width=80
        )
        connect_btn.pack(side="left", padx=5)
        
        # Model selector
        model_label = ctk.CTkLabel(top_bar, text="Model:")
        model_label.pack(side="left", padx=5)
        
        self.model_var = ctk.StringVar(value="Select model...")
        self.model_select = ctk.CTkComboBox(
            top_bar,
            variable=self.model_var,
            command=self.on_model_selected,
            width=200
        )
        self.model_select.pack(side="left", padx=5)
        
        # Refresh models button
        refresh_btn = ctk.CTkButton(
            top_bar,
            text="Refresh",
            command=self.load_models,
            width=80
        )
        refresh_btn.pack(side="left", padx=5)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            top_bar,
            text="Not connected",
            anchor="w"
        )
        self.status_label.pack(side="right", padx=10, fill="x", expand=True)
        
        # Chat area
        chat_frame = ctk.CTkFrame(right_side)
        chat_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap="word",
            state="disabled",
            font=("Consolas", 11),
            bg="#2b2b2b" if self.config.theme == "dark" else "#ffffff",
            fg="#ffffff" if self.config.theme == "dark" else "#000000",
            insertbackground="#ffffff" if self.config.theme == "dark" else "#000000"
        )
        self.chat_display.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Input area
        input_frame = ctk.CTkFrame(right_side)
        input_frame.pack(fill="x", padx=10, pady=(5, 10))
        
        self.message_input = ctk.CTkTextbox(
            input_frame,
            height=80,
            wrap="word"
        )
        self.message_input.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        send_btn = ctk.CTkButton(
            input_frame,
            text="Send",
            command=self.send_message,
            width=100
        )
        send_btn.pack(side="right")
        
        # Bind Enter key (Ctrl+Enter to send)
        self.message_input.bind("<Control-Return>", lambda e: self.send_message())
        self.message_input.bind("<Return>", lambda e: "break")  # Prevent newline on Enter
    
    def update_server_url(self):
        """Update the Ollama server URL and reconnect."""
        new_url = self.server_url_var.get().strip()
        if not new_url:
            messagebox.showwarning("Invalid URL", "Please enter a valid server URL")
            return
        
        # Update config
        self.config.server_url = new_url
        
        # Reinitialize client
        self.client = OllamaClient(new_url)
        
        # Test connection
        self.test_connection()
        
        # Reload models
        self.load_models()
        
        messagebox.showinfo("Server Updated", f"Server URL updated to: {new_url}")
    
    def test_connection(self):
        """Test connection to Ollama server."""
        def test():
            if self.client.test_connection():
                self.root.after(0, lambda: self.update_status(f"Connected to {self.config.server_url}"))
            else:
                self.root.after(0, lambda: self.update_status(f"Not connected to {self.config.server_url}"))
        
        threading.Thread(target=test, daemon=True).start()
    
    def update_status(self, message: str):
        """Update status label."""
        self.status_label.configure(text=message)
    
    def load_models(self):
        """Load available models from server."""
        def load():
            try:
                models = self.client.list_models()
                model_names = [m.get("name", "unknown") for m in models]
                
                self.root.after(0, lambda: self.model_select.configure(values=model_names))
                
                if model_names and not self.current_model:
                    self.root.after(0, lambda: self.model_select.set(model_names[0]))
                    self.root.after(0, lambda: self.on_model_selected(model_names[0]))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to load models: {str(e)}"))
        
        threading.Thread(target=load, daemon=True).start()
    
    def on_model_selected(self, model_name: str):
        """Handle model selection."""
        self.current_model = model_name
        self.config.default_model = model_name
        self.update_status(f"Model: {model_name}")
    
    def load_threads_list(self):
        """Load and display thread list."""
        # Clear existing threads
        for widget in self.thread_listbox.winfo_children():
            widget.destroy()
        
        threads = self.thread_manager.list_threads()
        
        for thread in threads:
            thread_id = thread.get("thread_id")
            name = thread.get("name", "Unnamed")
            model = thread.get("model", "unknown")
            msg_count = thread.get("message_count", 0)
            
            # Create a frame for each thread with button and delete button
            thread_frame = ctk.CTkFrame(self.thread_listbox)
            thread_frame.pack(fill="x", pady=2, padx=2)
            
            # Truncate thread name if too long to make room for delete button
            display_name = name[:25] + "..." if len(name) > 25 else name
            display_text = f"{display_name}\n({model}) - {msg_count} msgs"
            
            # Delete button first (right side) - fixed width
            delete_btn = ctk.CTkButton(
                thread_frame,
                text="×",
                command=lambda tid=thread_id: self.delete_thread(tid),
                width=30,
                height=50,
                fg_color="#d32f2f",
                hover_color="#b71c1c",
                font=ctk.CTkFont(size=18, weight="bold")
            )
            delete_btn.pack(side="right", padx=(2, 0))
            
            # Thread button (left side) - takes remaining space
            thread_btn = ctk.CTkButton(
                thread_frame,
                text=display_text,
                command=lambda tid=thread_id: self.load_thread(tid),
                anchor="w",
                height=50,
                fg_color="transparent",
                hover_color=("gray70", "gray30")
            )
            thread_btn.pack(side="left", fill="both", expand=True, padx=(0, 2))
    
    def delete_thread(self, thread_id: str):
        """Delete a thread."""
        if not thread_id:
            return
        
        # Confirm deletion
        thread = self.thread_manager.get_thread(thread_id)
        thread_name = thread.get("name", "Unnamed") if thread else "this thread"
        
        if not messagebox.askyesno("Delete Thread", f"Are you sure you want to delete '{thread_name}'?"):
            return
        
        # Delete the thread
        if self.thread_manager.delete_thread(thread_id):
            # If we deleted the current thread, clear the chat
            if self.current_thread_id == thread_id:
                self.current_thread_id = None
                self.chat_display.config(state="normal")
                self.chat_display.delete("1.0", "end")
                self.chat_display.config(state="disabled")
                self.update_status("No thread selected")
            
            # Reload thread list
            self.load_threads_list()
            messagebox.showinfo("Success", "Thread deleted successfully")
        else:
            messagebox.showerror("Error", "Failed to delete thread")
    
    def create_new_thread(self):
        """Create a new conversation thread."""
        if not self.current_model:
            messagebox.showwarning("No Model", "Please select a model first")
            return
        
        thread_id = self.thread_manager.create_thread(self.current_model)
        self.load_thread(thread_id)
        self.load_threads_list()
    
    def load_thread(self, thread_id: str):
        """Load a thread and display its messages."""
        thread = self.thread_manager.get_thread(thread_id)
        if not thread:
            messagebox.showerror("Error", "Thread not found")
            return
        
        self.current_thread_id = thread_id
        self.current_model = thread.get("model")
        self.config.default_model = self.current_model
        
        # Update UI
        thread_name = thread.get("name", "Unnamed")
        self.update_status(f"Thread: {thread_name} | Model: {self.current_model}")
        self.model_var.set(self.current_model)
        
        # Clear and load messages
        self.chat_display.config(state="normal")
        self.chat_display.delete("1.0", "end")
        
        messages = thread.get("messages", [])
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "user":
                self.chat_display.insert("end", "You: ", "user_tag")
                self.chat_display.insert("end", f"{content}\n\n")
            else:
                self.chat_display.insert("end", "Assistant: ", "assistant_tag")
                self.chat_display.insert("end", f"{content}\n\n")
        
        # Configure tags for styling
        self.chat_display.tag_config("user_tag", foreground="#4A9EFF")
        self.chat_display.tag_config("assistant_tag", foreground="#4ECDC4")
        self.chat_display.tag_config("error_tag", foreground="#FF6B6B")
        
        self.chat_display.config(state="disabled")
        self.chat_display.see("end")
    
    def send_message(self):
        """Send message to Ollama."""
        message = self.message_input.get("1.0", "end-1c").strip()
        if not message:
            return
        
        if not self.current_thread_id or not self.current_model:
            messagebox.showwarning("Not Ready", "Please select a model and thread first")
            return
        
        if self.is_streaming:
            messagebox.showwarning("Wait", "Please wait for current response to finish")
            return
        
        # Clear input
        self.message_input.delete("1.0", "end")
        
        # Add user message to display
        self.chat_display.config(state="normal")
        self.chat_display.insert("end", "You: ", "user_tag")
        self.chat_display.insert("end", f"{message}\n\n")
        self.chat_display.config(state="disabled")
        self.chat_display.see("end")
        
        # Save user message first (before getting response to ensure it's in history)
        if not self.thread_manager.add_message(self.current_thread_id, "user", message):
            messagebox.showerror("Error", "Failed to save message to thread")
            return
        
        # Get response in background thread
        threading.Thread(target=self.get_response, daemon=True).start()
    
    def get_response(self):
        """Get response from Ollama (runs in background thread)."""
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
            
            # Use a list to store response (allows proper closure capture)
            response_text = [""]
            
            # Add assistant message placeholder and create a mark for the response start
            def add_placeholder():
                self.chat_display.config(state="normal")
                self.chat_display.insert("end", "Assistant: ", "assistant_tag")
                # Create a mark at the start of the response content (after "Assistant: ")
                self.response_start_mark = self.chat_display.index("end-1c")
                self.chat_display.config(state="disabled")
            
            self.root.after(0, add_placeholder)
            
            # Small delay to ensure GUI updates and mark is set
            import time
            time.sleep(0.1)
            
            # Stream response
            full_response = ""
            
            for chunk in self.client.chat(self.current_model, formatted_messages, stream=True):
                if "message" in chunk and "content" in chunk["message"]:
                    content = chunk["message"]["content"]
                    full_response += content
                    response_text[0] = full_response  # Update shared list
                    
                    # Update display with full accumulated response
                    # The closure will read from response_text[0] which is always current
                    def update_display():
                        if self.response_start_mark and response_text[0]:
                            self.chat_display.config(state="normal")
                            # Delete from response start mark to end
                            current_end = self.chat_display.index("end-1c")
                            if self.chat_display.compare(self.response_start_mark, "<=", current_end):
                                self.chat_display.delete(self.response_start_mark, "end")
                            # Insert full accumulated response from the list
                            self.chat_display.insert(self.response_start_mark, response_text[0], "assistant_tag")
                            self.chat_display.config(state="disabled")
                            self.chat_display.see("end")
                    
                    self.root.after(0, update_display)
            
            # Save assistant response
            if full_response:
                self.thread_manager.add_message(self.current_thread_id, "assistant", full_response)
                self.root.after(0, lambda: self.load_threads_list())
            
            # Add newline after response
            def finish_response():
                self.chat_display.config(state="normal")
                self.chat_display.insert("end", "\n")
                self.chat_display.config(state="disabled")
                self.chat_display.see("end")
                self.response_start_mark = None  # Clear the mark
            
            self.root.after(0, finish_response)
        
        except Exception as e:
            # Capture error message string for proper closure
            error_msg = str(e)
            self.root.after(0, lambda msg=error_msg: messagebox.showerror("Error", f"Failed to get response: {msg}"))
            def show_error(msg=error_msg):
                self.chat_display.config(state="normal")
                self.chat_display.insert("end", f"Error: {msg}\n\n", "error_tag")
                self.chat_display.config(state="disabled")
                self.response_start_mark = None
            self.root.after(0, show_error)
        
        finally:
            self.is_streaming = False
    
    def run(self):
        """Start the GUI application."""
        # Load models on startup
        self.load_models()
        self.root.mainloop()


def run_gui(server_url: Optional[str] = None, model: Optional[str] = None):
    """Run the GUI interface.
    
    Args:
        server_url: Optional Ollama server URL
        model: Optional default model name
    """
    app = ChatGUI(server_url, model)
    app.run()

