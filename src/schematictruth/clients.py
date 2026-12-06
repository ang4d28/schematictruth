"""API clients for vision models."""

import os
from abc import ABC, abstractmethod
from typing import Optional

import yaml


class VisionClient(ABC):
    """Abstract base class for vision model clients."""
    
    @abstractmethod
    def complete(self, image_bytes: Optional[bytes], prompt: str) -> str:
        """
        Complete a prompt with optional image.
        
        Args:
            image_bytes: Image bytes (PNG) or None
            prompt: Text prompt
            
        Returns:
            Model's text response
        """
        pass


class MockClient(VisionClient):
    """Mock client for testing."""
    
    def __init__(self, responses: Optional[dict] = None):
        """
        Initialize mock client.
        
        Args:
            responses: Dict mapping prompts (or prompt prefixes) to responses
        """
        self.responses = responses or {}
        self.call_count = 0
    
    def complete(self, image_bytes: Optional[bytes], prompt: str) -> str:
        """Return mock response."""
        self.call_count += 1
        
        # Try exact match first
        if prompt in self.responses:
            return self.responses[prompt]
        
        # Try prefix match
        for key, response in self.responses.items():
            if prompt.startswith(key):
                return response
        
        # Default response
        return "ANSWER: Mock Answer"


class OpenAIClient(VisionClient):
    """OpenAI API client."""
    
    def __init__(self, model_id: str, api_key: str, max_tokens: int = 1000, temperature: float = 0):
        """Initialize OpenAI client."""
        from openai import OpenAI
        
        self.client = OpenAI(api_key=api_key)
        self.model_id = model_id
        self.max_tokens = max_tokens
        self.temperature = temperature
    
    def complete(self, image_bytes: Optional[bytes], prompt: str) -> str:
        """Call OpenAI API."""
        import base64
        
        messages = []
        
        if image_bytes:
            # Encode image as base64
            image_b64 = base64.b64encode(image_bytes).decode('utf-8')
            
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{image_b64}"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            })
        else:
            messages.append({
                "role": "user",
                "content": prompt
            })
        
        response = self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature
        )
        
        return response.choices[0].message.content


class GoogleClient(VisionClient):
    """Google Gemini API client."""
    
    def __init__(self, model_id: str, api_key: str, max_tokens: int = 1000, temperature: float = 0):
        """Initialize Google client."""
        from google import genai
        from google.genai import types
        
        self.client = genai.Client(api_key=api_key)
        self.model_id = model_id
        self.max_tokens = max_tokens
        self.temperature = temperature
    
    def complete(self, image_bytes: Optional[bytes], prompt: str) -> str:
        """Call Google Gemini API."""
        from google.genai import types
        
        contents = []
        
        if image_bytes:
            # Create multipart content
            contents.append(
                types.Part.from_bytes(data=image_bytes, mime_type="image/png")
            )
        
        contents.append(prompt)
        
        response = self.client.models.generate_content(
            model=self.model_id,
            contents=contents,
            config=types.GenerateContentConfig(
                temperature=self.temperature,
                max_output_tokens=self.max_tokens
            )
        )
        
        return response.text


def load_client(model_name: str, config_path: str = "configs/models.yaml") -> VisionClient:
    """
    Load a vision client from configuration.
    
    Args:
        model_name: Name of model from config
        config_path: Path to models.yaml
        
    Returns:
        Configured VisionClient instance
    """
    with open(config_path) as f:
        config = yaml.safe_load(f)
    
    if model_name not in config['models']:
        raise ValueError(f"Model {model_name} not found in config")
    
    model_config = config['models'][model_name]
    provider = model_config['provider']
    model_id = model_config['model_id']
    max_tokens = model_config.get('max_tokens', 1000)
    temperature = model_config.get('temperature', 0)
    
    if provider == 'mock':
        return MockClient()
    
    # Get API key from environment
    env_key = model_config.get('env_key')
    if not env_key:
        raise ValueError(f"No env_key specified for model {model_name}")
    
    api_key = os.environ.get(env_key)
    if not api_key:
        raise ValueError(f"Environment variable {env_key} not set")
    
    if provider == 'openai':
        return OpenAIClient(model_id, api_key, max_tokens, temperature)
    elif provider == 'google':
        return GoogleClient(model_id, api_key, max_tokens, temperature)
    else:
        raise ValueError(f"Unknown provider: {provider}")
