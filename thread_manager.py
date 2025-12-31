"""Thread management for conversation threads."""
import json
import os
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime
import uuid


class ThreadManager:
    """Manages conversation threads."""
    
    def __init__(self, threads_dir: str = "threads"):
        """Initialize thread manager.
        
        Args:
            threads_dir: Directory to store thread files
        """
        self.threads_dir = Path(threads_dir)
        self.threads_dir.mkdir(exist_ok=True)
    
    def _get_thread_path(self, thread_id: str) -> Path:
        """Get file path for a thread.
        
        Args:
            thread_id: Thread UUID
            
        Returns:
            Path to thread file
        """
        return self.threads_dir / f"{thread_id}.json"
    
    def _generate_thread_name(self, first_message: str) -> str:
        """Generate a thread name from the first message.
        
        Args:
            first_message: First user message in the thread
            
        Returns:
            Generated thread name
        """
        # Take first 50 characters of first message
        name = first_message.strip()[:50]
        if len(first_message) > 50:
            name += "..."
        return name or "New Thread"
    
    def create_thread(self, model: str, name: Optional[str] = None) -> str:
        """Create a new conversation thread.
        
        Args:
            model: Model name to use for this thread
            name: Optional thread name (auto-generated if not provided)
            
        Returns:
            Thread ID (UUID)
        """
        thread_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        thread_data = {
            "thread_id": thread_id,
            "name": name or "New Thread",
            "model": model,
            "created_at": now,
            "updated_at": now,
            "messages": []
        }
        
        self._save_thread(thread_id, thread_data)
        return thread_id
    
    def get_thread(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a thread by ID.
        
        Args:
            thread_id: Thread UUID
            
        Returns:
            Thread data dictionary or None if not found
        """
        thread_path = self._get_thread_path(thread_id)
        if not thread_path.exists():
            return None
        
        try:
            with open(thread_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading thread {thread_id}: {e}")
            return None
    
    def list_threads(self) -> List[Dict[str, Any]]:
        """List all threads.
        
        Returns:
            List of thread dictionaries (without full message history)
        """
        threads = []
        
        for thread_file in self.threads_dir.glob("*.json"):
            try:
                with open(thread_file, 'r', encoding='utf-8') as f:
                    thread_data = json.load(f)
                    # Return summary without full messages
                    thread_summary = {
                        "thread_id": thread_data.get("thread_id"),
                        "name": thread_data.get("name", "Unnamed"),
                        "model": thread_data.get("model"),
                        "created_at": thread_data.get("created_at"),
                        "updated_at": thread_data.get("updated_at"),
                        "message_count": len(thread_data.get("messages", []))
                    }
                    threads.append(thread_summary)
            except (json.JSONDecodeError, IOError):
                continue
        
        # Sort by updated_at (most recent first)
        threads.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return threads
    
    def add_message(
        self,
        thread_id: str,
        role: str,
        content: str
    ) -> bool:
        """Add a message to a thread.
        
        Args:
            thread_id: Thread UUID
            role: Message role ('user' or 'assistant')
            content: Message content
            
        Returns:
            True if successful, False otherwise
        """
        thread_data = self.get_thread(thread_id)
        if not thread_data:
            return False
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        thread_data["messages"].append(message)
        thread_data["updated_at"] = datetime.utcnow().isoformat()
        
        # Auto-generate name from first user message if still default
        if thread_data["name"] == "New Thread" and role == "user":
            thread_data["name"] = self._generate_thread_name(content)
        
        return self._save_thread(thread_id, thread_data)
    
    def update_thread_name(self, thread_id: str, name: str) -> bool:
        """Update thread name.
        
        Args:
            thread_id: Thread UUID
            name: New thread name
            
        Returns:
            True if successful, False otherwise
        """
        thread_data = self.get_thread(thread_id)
        if not thread_data:
            return False
        
        thread_data["name"] = name
        thread_data["updated_at"] = datetime.utcnow().isoformat()
        return self._save_thread(thread_id, thread_data)
    
    def delete_thread(self, thread_id: str) -> bool:
        """Delete a thread.
        
        Args:
            thread_id: Thread UUID
            
        Returns:
            True if successful, False otherwise
        """
        thread_path = self._get_thread_path(thread_id)
        if thread_path.exists():
            try:
                thread_path.unlink()
                return True
            except IOError:
                return False
        return False
    
    def get_messages(self, thread_id: str) -> List[Dict[str, str]]:
        """Get all messages from a thread in Ollama API format.
        
        Args:
            thread_id: Thread UUID
            
        Returns:
            List of message dictionaries with 'role' and 'content' keys
        """
        thread_data = self.get_thread(thread_id)
        if not thread_data:
            return []
        
        messages = []
        for msg in thread_data.get("messages", []):
            # Validate message format
            if not isinstance(msg, dict):
                continue
            
            role = msg.get("role")
            content = msg.get("content")
            
            # Only include valid messages with both role and content
            if role and content is not None:
                # Ensure content is a string
                content_str = str(content) if content else ""
                messages.append({
                    "role": str(role),
                    "content": content_str
                })
        
        return messages
    
    def _save_thread(self, thread_id: str, thread_data: Dict[str, Any]) -> bool:
        """Save thread data to file.
        
        Args:
            thread_id: Thread UUID
            thread_data: Thread data dictionary
            
        Returns:
            True if successful, False otherwise
        """
        thread_path = self._get_thread_path(thread_id)
        try:
            with open(thread_path, 'w', encoding='utf-8') as f:
                json.dump(thread_data, f, indent=2)
            return True
        except IOError as e:
            print(f"Error saving thread {thread_id}: {e}")
            return False

