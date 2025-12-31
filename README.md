# Ollama Client Lite

A lightweight Ollama client for Windows that connects to remote Ollama installations, manages models, and provides threaded chat conversations with both GUI and CLI interfaces.

## Features

- **Remote Connection**: Connect to any Ollama server (local or remote)
- **Model Management**: List and select from available models on your server
- **Threaded Conversations**: Create multiple conversation threads, each with its own history
- **Thread Management**: Create, switch, and delete conversation threads
- **Dual Interface**: Beautiful GUI (CustomTkinter) and CLI (Textual TUI) interfaces
- **Streaming Responses**: Real-time streaming of model responses
- **Click-to-Copy**: Click AI responses in CLI to copy them to clipboard (with proper UTF-8 encoding)
- **Persistent History**: All conversations are saved locally in JSON format
- **Auto-Detection**: Automatically chooses GUI or CLI mode based on environment
- **Extended Timeouts**: Configurable timeouts for long-running AI responses

## Installation

### Prerequisites

- Python 3.8 or higher
- Windows 10/11 (or any platform with Python support)
- An Ollama server (local or remote)

### Install Dependencies

```bash
pip install -r requirements.txt
```

Or install manually:

```bash
pip install requests customtkinter rich textual pyperclip
```

## Usage

### Basic Usage

Run the client without arguments to auto-detect the best interface:

```bash
python main.py
```

### Force GUI Mode

```bash
python main.py --gui
```

### Force CLI Mode

```bash
python main.py --cli
```

### Specify Server URL

```bash
python main.py --server http://192.168.1.100:11434
```

### Specify Default Model

```bash
python main.py --model llama3
```

### Combined Options

```bash
python main.py --gui --server http://remote:11434 --model llama3
```

## GUI Interface

The GUI provides a modern, user-friendly interface:

- **Left Sidebar**: List of all conversation threads
- **Top Bar**: Model selector dropdown and connection status
- **Chat Area**: Message history with color-coded user/assistant messages
- **Input Area**: Text input with Send button

### GUI Features

- Click "New Thread" to start a new conversation
- Click any thread in the sidebar to switch conversations
- Click the "×" button next to any thread to delete it
- Select a model from the dropdown (click "Refresh" to reload models)
- Type your message and press Ctrl+Enter or click Send
- Responses stream in real-time

## CLI Interface

The CLI provides a beautiful terminal interface using Textual:

### CLI Navigation

- **Ctrl+N**: Create new thread
- **Ctrl+T**: Show thread list
- **F2**: Select model
- **Ctrl+S**: Configure server URL
- **Ctrl+D**: Delete current thread
- **Ctrl+Q**: Quit application

### CLI Commands

While in chat mode, you can use these commands:

- `/new` - Create new thread
- `/threads` - Show thread list
- `/delete` - Delete current thread
- `/model` or `/m` - Select model
- `/server` - Configure server URL
- `/exit` - Exit application
- `/help` - Show help

### CLI Features

- Interactive menus for model and thread selection
- Color-coded messages (blue for user, green for assistant)
- **Click-to-Copy**: Click any AI response to copy it to clipboard with proper UTF-8 encoding
- Streaming responses with real-time updates
- Full conversation history per thread
- Scrollable chat area with input fixed at bottom
- Thread deletion with confirmation

## Configuration

Configuration is stored in `config.json` (created automatically):

```json
{
  "server_url": "http://localhost:11434",
  "default_model": "llama3",
  "theme": "dark",
  "gui_width": 1200,
  "gui_height": 800
}
```

### Configuration Options

- `server_url`: Default Ollama server URL
- `default_model`: Default model to use (optional)
- `theme`: UI theme - "dark" or "light"
- `gui_width`: GUI window width in pixels
- `gui_height`: GUI window height in pixels

## Thread Management

### Thread Storage

Threads are stored in the `threads/` directory as JSON files. Each thread contains:

- Thread ID (UUID)
- Thread name (auto-generated from first message)
- Model used
- Full message history
- Creation and update timestamps

### Thread Format

```json
{
  "thread_id": "uuid",
  "name": "Thread Name",
  "model": "llama3",
  "created_at": "2024-01-01T00:00:00",
  "updated_at": "2024-01-01T00:00:00",
  "messages": [
    {
      "role": "user",
      "content": "Hello",
      "timestamp": "2024-01-01T00:00:00"
    },
    {
      "role": "assistant",
      "content": "Hi there!",
      "timestamp": "2024-01-01T00:00:01"
    }
  ]
}
```

## API Integration

This client uses Ollama's Chat API (not the Generate API) for proper conversation context:

- **Endpoint**: `POST /api/chat`
- **Streaming**: Enabled by default for real-time responses
- **Message Format**: Standard Ollama message format with role and content

## Troubleshooting

### Connection Issues

If you can't connect to your Ollama server:

1. Verify the server URL is correct
2. Check that the Ollama server is running
3. Ensure network connectivity (for remote servers)
4. Check firewall settings

### Model Not Found

If a model doesn't appear in the list:

1. Click "Refresh" in GUI or reload models in CLI
2. Verify the model is installed on the server: `ollama list`
3. Check server logs for errors

### GUI Not Starting

If GUI mode fails:

1. Ensure tkinter is installed: `python -m tkinter`
2. Try CLI mode instead: `python main.py --cli`
3. Check Python version (3.8+ required)

## Project Structure

```
ollama-client-lite/
├── main.py                 # Entry point
├── ollama_client.py        # Ollama API wrapper
├── thread_manager.py       # Thread management
├── config.py              # Configuration management
├── gui.py                 # GUI interface
├── cli.py                 # CLI interface
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── config.json           # User configuration (generated)
└── threads/              # Thread storage directory
    └── *.json            # Individual thread files
```

## Development

### Running from Source

```bash
# Install dependencies
pip install -r requirements.txt

# Run in development mode
python main.py
```

### Dependencies

- `requests`: HTTP client for Ollama API
- `customtkinter`: Modern GUI framework
- `rich`: Beautiful terminal output
- `textual`: TUI framework for CLI
- `pyperclip`: Clipboard access for copy functionality

## License

This project is open source and available for personal use.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Notes

- This client uses Ollama's Chat API, not the Generate API, for proper conversation context
- All threads are stored locally in JSON format
- The client automatically detects whether to use GUI or CLI mode
- Streaming responses provide real-time feedback
- AI responses in CLI can be clicked to copy to clipboard (UTF-8 encoded)
- Threads can be deleted from both GUI (× button) and CLI (Ctrl+D or /delete command)
- Extended timeout (5 minutes) for long-running AI responses

