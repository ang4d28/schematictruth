"""Tests for clients.py."""

from schematictruth.clients import MockClient, load_client


def test_mock_client_exact_match():
    """Test mock client with exact match."""
    responses = {
        "prompt1": "response1",
        "prompt2": "response2"
    }
    
    client = MockClient(responses)
    
    assert client.complete(None, "prompt1") == "response1"
    assert client.complete(None, "prompt2") == "response2"


def test_mock_client_prefix_match():
    """Test mock client with prefix matching."""
    responses = {
        "What type": "ANSWER: Resistor"
    }
    
    client = MockClient(responses)
    
    result = client.complete(None, "What type is component A?")
    assert result == "ANSWER: Resistor"


def test_mock_client_default():
    """Test mock client default response."""
    client = MockClient()
    
    result = client.complete(None, "Any prompt")
    assert "ANSWER:" in result


def test_mock_client_call_count():
    """Test mock client tracks calls."""
    client = MockClient()
    
    assert client.call_count == 0
    
    client.complete(None, "prompt1")
    assert client.call_count == 1
    
    client.complete(None, "prompt2")
    assert client.call_count == 2


def test_load_client_mock():
    """Test loading mock client from config."""
    client = load_client("mock")
    
    assert isinstance(client, MockClient)


def test_mock_client_with_image():
    """Test mock client handles image bytes."""
    client = MockClient({"prompt": "ANSWER: Yes"})
    
    result = client.complete(b"fake_image", "prompt")
    assert result == "ANSWER: Yes"
