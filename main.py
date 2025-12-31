"""Main entry point for Ollama Client."""
import sys
import argparse
from typing import Optional


def is_gui_available() -> bool:
    """Check if GUI mode is available (not in headless environment)."""
    try:
        import tkinter
        return True
    except ImportError:
        return False


def is_terminal() -> bool:
    """Check if running in a terminal."""
    # On Windows, check if stdout is a TTY
    if sys.platform == "win32":
        try:
            import msvcrt
            return hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()
        except ImportError:
            return False
    else:
        return hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Ollama Client - Lightweight client for remote Ollama installations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Auto-detect mode (GUI if available, else CLI)
  python main.py --gui              # Force GUI mode
  python main.py --cli              # Force CLI mode
  python main.py --server http://192.168.1.100:11434
  python main.py --model llama3
  python main.py --gui --server http://remote:11434 --model llama3
        """
    )
    
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Force GUI mode"
    )
    
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Force CLI mode"
    )
    
    parser.add_argument(
        "--server",
        type=str,
        help="Ollama server URL (e.g., http://localhost:11434)"
    )
    
    parser.add_argument(
        "--model",
        type=str,
        help="Default model to use"
    )
    
    args = parser.parse_args()
    
    # Determine mode
    use_gui = False
    
    if args.gui and args.cli:
        print("Error: Cannot specify both --gui and --cli")
        sys.exit(1)
    
    if args.gui:
        use_gui = True
        if not is_gui_available():
            print("Error: GUI mode requested but tkinter is not available")
            sys.exit(1)
    elif args.cli:
        use_gui = False
    else:
        # Auto-detect: prefer GUI if available and not in terminal
        if is_gui_available() and not is_terminal():
            use_gui = True
        else:
            use_gui = False
    
    # Launch appropriate interface
    if use_gui:
        try:
            from gui import run_gui
            run_gui(server_url=args.server, model=args.model)
        except ImportError as e:
            print(f"Error importing GUI module: {e}")
            print("Falling back to CLI mode...")
            from cli import run_cli
            run_cli(server_url=args.server, model=args.model)
    else:
        try:
            from cli import run_cli
            run_cli(server_url=args.server, model=args.model)
        except ImportError as e:
            print(f"Error importing CLI module: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()

