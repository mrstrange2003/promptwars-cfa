import pytest
from fastapi.testclient import TestClient
from main import app, FALLBACK_RESPONSES
from unittest.mock import patch, MagicMock

client = TestClient(app)

def test_read_index():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Carbon Footprint Awareness" in response.text

@patch("main.genai.Client")
def test_calculate_footprint_gemini_success(mock_client_class):
    # Mock Gemini Client and its methods
    mock_client_instance = MagicMock()
    mock_client_class.return_value = mock_client_instance
    mock_models = MagicMock()
    mock_client_instance.models = mock_models
    
    mock_response = MagicMock()
    mock_response.text = '{"persona": "Mock AI Persona", "summary": "Mock summary.", "recommendations": [{"category": "Energy", "action": "Turn off lights.", "estimated_saving_kg": 50}]}'
    mock_models.generate_content.return_value = mock_response

    payload = {
        "private_km": 100,
        "vehicle_type": "petrol",
        "public_km": 50,
        "short_flights": 2,
        "long_flights": 0,
        "electricity": 200,
        "gas": 30,
        "diet": 3
    }
    
    response = client.post("/api/calculate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["persona"] == "Mock AI Persona"
    assert data["summary"] == "Mock summary."
    assert len(data["recommendations"]) == 1
    assert data["recommendations"][0]["action"] == "Turn off lights."

@patch("main.genai.Client")
def test_calculate_footprint_gemini_failure_fallback(mock_client_class):
    # Simulate Gemini API failure
    mock_client_class.side_effect = Exception("API Quota Exceeded")

    payload = {
        "private_km": 1000, # High mobility
        "vehicle_type": "petrol",
        "public_km": 50,
        "short_flights": 20,
        "long_flights": 10,
        "electricity": 200,
        "gas": 30,
        "diet": 3
    }
    
    response = client.post("/api/calculate", json=payload)
    assert response.status_code == 200
    data = response.json()
    
    # Assert that the high mobility fallback was triggered
    assert data["persona"] == FALLBACK_RESPONSES["high_mobility"].persona
    assert data["summary"] == FALLBACK_RESPONSES["high_mobility"].summary
    assert len(data["recommendations"]) > 0

@patch("main.genai.Client")
def test_calculate_footprint_high_energy_fallback(mock_client_class):
    mock_client_class.side_effect = Exception("API Failed")

    payload = {
        "private_km": 10,
        "vehicle_type": "ev",
        "public_km": 10,
        "short_flights": 0,
        "long_flights": 0,
        "electricity": 3000, # High energy
        "gas": 300,
        "diet": 2
    }
    
    response = client.post("/api/calculate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["persona"] == FALLBACK_RESPONSES["high_energy"].persona
