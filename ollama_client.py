"""Ollama API client for interacting with remote Ollama server."""
import requests
from typing import List, Dict, Optional, Iterator, Any
import json


class OllamaClient:
    """Client for interacting with Ollama API."""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        """Initialize Ollama client.
        
        Args:
            base_url: Base URL of the Ollama server (e.g., http://localhost:11434)
        """
        self.base_url = base_url.rstrip('/')
        self.api_url = f"{self.base_url}/api"
        self.timeout = 300  # 5 minutes timeout for long-running requests
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """Make HTTP request to Ollama API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (without /api prefix)
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object
            
        Raises:
            requests.RequestException: If request fails
        """
        url = f"{self.api_url}/{endpoint}"
        try:
            response = requests.request(
                method,
                url,
                timeout=self.timeout,
                **kwargs
            )
            response.raise_for_status()
            return response
        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"Could not connect to Ollama server at {self.base_url}")
        except requests.exceptions.Timeout:
            raise TimeoutError(f"Request to Ollama server timed out")
        except requests.exceptions.HTTPError as e:
            raise ValueError(f"Ollama API error: {e}")
    
    def test_connection(self) -> bool:
        """Test connection to Ollama server.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            response = self._make_request("GET", "tags")
            return response.status_code == 200
        except Exception:
            return False
    
    def list_models(self) -> List[Dict[str, Any]]:
        """List available models on the server.
        
        Returns:
            List of model dictionaries with 'name' and 'model' keys
        """
        try:
            response = self._make_request("GET", "tags")
            data = response.json()
            models = data.get("models", [])
            return models
        except Exception as e:
            raise RuntimeError(f"Failed to list models: {e}")
    
    def get_model_info(self, model_name: str) -> Dict[str, Any]:
        """Get information about a specific model.
        
        Args:
            model_name: Name of the model
            
        Returns:
            Model information dictionary
        """
        try:
            response = self._make_request("POST", "show", json={"name": model_name})
            return response.json()
        except Exception as e:
            raise RuntimeError(f"Failed to get model info: {e}")
    
    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        stream: bool = True
    ) -> Iterator[Dict[str, Any]]:
        """Chat with a model using the chat API.
        
        Args:
            model: Name of the model to use
            messages: List of message dictionaries with 'role' and 'content' keys
            stream: Whether to stream the response
            
        Yields:
            Response chunks as dictionaries
        """
        payload = {
            "model": model,
            "messages": messages,
            "stream": stream
        }
        
        try:
            if stream:
                response = self._make_request(
                    "POST",
                    "chat",
                    json=payload,
                    stream=True
                )
                
                for line in response.iter_lines():
                    if line:
                        try:
                            chunk = json.loads(line.decode('utf-8'))
                            yield chunk
                        except json.JSONDecodeError:
                            continue
            else:
                response = self._make_request("POST", "chat", json=payload)
                yield response.json()
        except Exception as e:
            raise RuntimeError(f"Chat request failed: {e}")
    
    def generate(
        self,
        model: str,
        prompt: str,
        stream: bool = True
    ) -> Iterator[Dict[str, Any]]:
        """Generate text using the generate API (for reference, but we use chat).
        
        Args:
            model: Name of the model to use
            prompt: Text prompt
            stream: Whether to stream the response
            
        Yields:
            Response chunks as dictionaries
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": stream
        }
        
        try:
            if stream:
                response = self._make_request(
                    "POST",
                    "generate",
                    json=payload,
                    stream=True
                )
                
                for line in response.iter_lines():
                    if line:
                        try:
                            chunk = json.loads(line.decode('utf-8'))
                            yield chunk
                        except json.JSONDecodeError:
                            continue
            else:
                response = self._make_request("POST", "generate", json=payload)
                yield response.json()
        except Exception as e:
            raise RuntimeError(f"Generate request failed: {e}")

