"""Configuration management for Ollama Client."""
import json
import os
from pathlib import Path
from typing import Optional, Dict, Any


class Config:
    """Manages application configuration."""
    
    def __init__(self, config_file: str = "config.json"):
        """Initialize configuration manager.
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = Path(config_file)
        self.default_config = {
            "server_url": "http://localhost:11434",
            "default_model": None,
            "theme": "dark",
            "gui_width": 1200,
            "gui_height": 800
        }
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    merged = self.default_config.copy()
                    merged.update(config)
                    return merged
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading config: {e}. Using defaults.")
                return self.default_config.copy()
        else:
            return self.default_config.copy()
    
    def _save_config(self):
        """Save configuration to file."""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2)
        except IOError as e:
            print(f"Error saving config: {e}")
    
    @property
    def server_url(self) -> str:
        """Get Ollama server URL."""
        return self._config.get("server_url", "http://localhost:11434")
    
    @server_url.setter
    def server_url(self, value: str):
        """Set Ollama server URL."""
        self._config["server_url"] = value
        self._save_config()
    
    @property
    def default_model(self) -> Optional[str]:
        """Get default model name."""
        return self._config.get("default_model")
    
    @default_model.setter
    def default_model(self, value: Optional[str]):
        """Set default model name."""
        self._config["default_model"] = value
        self._save_config()
    
    @property
    def theme(self) -> str:
        """Get UI theme (dark/light)."""
        return self._config.get("theme", "dark")
    
    @theme.setter
    def theme(self, value: str):
        """Set UI theme."""
        if value in ["dark", "light"]:
            self._config["theme"] = value
            self._save_config()
    
    @property
    def gui_width(self) -> int:
        """Get GUI window width."""
        return self._config.get("gui_width", 1200)
    
    @gui_width.setter
    def gui_width(self, value: int):
        """Set GUI window width."""
        self._config["gui_width"] = value
        self._save_config()
    
    @property
    def gui_height(self) -> int:
        """Get GUI window height."""
        return self._config.get("gui_height", 800)
    
    @gui_height.setter
    def gui_height(self, value: int):
        """Set GUI window height."""
        self._config["gui_height"] = value
        self._save_config()
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key."""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set configuration value by key."""
        self._config[key] = value
        self._save_config()

