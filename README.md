# Carbon Footprint Awareness Platform

A lightweight, high-performance web application designed to evaluate and contextualize an individual's carbon footprint. 

This project was built under strict constraints: keeping the total repository size under 10MB, ensuring dynamic scalability on Google Cloud Run, and providing resilient AI-driven insights with robust fallback mechanisms.

## Architecture

- **Backend**: Python with `FastAPI`, offering asynchronous endpoint handling.
- **Frontend**: Vanilla HTML5, modern ES6+ JS, styled with Tailwind CSS (CDN) and visualised with Chart.js (CDN). This "framework-less" approach ensures a near-zero initial footprint.
- **AI Integration**: Powered by Google's Gemini models via the official `google-genai` SDK.

## Features

1. **Comprehensive Carbon Calculation**: Evaluates private/public transit, flights, electricity, heating gas, and dietary choices.
2. **Real-time UX**: Client-side reactive rendering updates charts and triggers contextual nudges instantaneously as you adjust your metrics.
3. **Structured AI Personas**: Dynamically generated, hyper-personalized "Personas" and mitigation recommendations enforced via strict JSON schema outputs.
4. **Dual-Engine Fallback**: In case of AI API failure (or quota issues), a built-in deterministic rule-engine guarantees a seamless experience with pre-configured personas without throwing raw errors to the user.

## Security & Cloud Strategy

- **Zero-Key Architecture**: No API keys are hardcoded or passed via `.env` for the core AI SDK. It seamlessly authenticates via Google Application Default Credentials (ADC).
- **Dynamic Port Binding**: Specifically engineered to respect Cloud Run's dynamic `$PORT` assignment.
- **Accessibility (A11y)**: Fully keyboard navigable, screen-reader ready aria labels, and high-contrast color systems.

## Local Setup & Testing

### Prerequisites
- Python 3.11+
- Google Cloud SDK (for ADC)

### Installation
```bash
python -m venv venv
source venv/bin/activate  # Or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
```

### Authentication
To use the Gemini AI features locally, ensure you are authenticated:
```bash
gcloud auth application-default login
```

### Running the App
```bash
uvicorn main:app --reload
```
Navigate to `http://localhost:8000`.

### Running Tests
A comprehensive test suite verifies core logic and explicit fallback capabilities:
```bash
pytest test_main.py
```
