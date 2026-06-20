import os
import logging
from typing import List
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google import genai
from google.genai import types

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Carbon Footprint Awareness Platform")

# Mount static files
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Models for Request
class FootprintInput(BaseModel):
    private_km: float
    vehicle_type: str  # 'petrol', 'diesel', 'ev', 'cng'
    public_km: float
    short_flights: float
    long_flights: float
    electricity: float
    gas: float
    diet: int  # 1: Vegan, 2: Vegetarian, 3: Balanced, 4: Heavy Meat

# Models for Response
class Recommendation(BaseModel):
    category: str
    action: str
    estimated_saving_kg: int

class FootprintResponse(BaseModel):
    persona: str
    summary: str
    recommendations: List[Recommendation]

# Fallback mechanism
FALLBACK_RESPONSES = {
    "high_mobility": FootprintResponse(
        persona="The Frequent Flyer / Commuter",
        summary="A significant portion of your carbon footprint comes from travel. Optimizing your mobility can lead to massive reductions.",
        recommendations=[
            Recommendation(category="Mobility", action="Replace 20km of driving per week with public transit.", estimated_saving_kg=200),
            Recommendation(category="Mobility", action="Opt for direct flights or train travel for short distances.", estimated_saving_kg=400),
            Recommendation(category="Energy", action="Ensure your home is energy efficient to offset travel emissions.", estimated_saving_kg=150)
        ]
    ),
    "high_energy": FootprintResponse(
        persona="The Grid Drainer",
        summary="Your home energy consumption is the largest contributor to your footprint. Efficiency is key.",
        recommendations=[
            Recommendation(category="Energy", action="Switch to LED bulbs and smart thermostats.", estimated_saving_kg=300),
            Recommendation(category="Energy", action="Reduce heating/cooling by 1 degree.", estimated_saving_kg=250),
            Recommendation(category="Diet", action="Try incorporating more plant-based meals to offset energy use.", estimated_saving_kg=100)
        ]
    ),
    "high_diet": FootprintResponse(
        persona="The Meat Enthusiast",
        summary="Your dietary choices significantly impact your overall emissions. Small shifts can help.",
        recommendations=[
            Recommendation(category="Diet", action="Adopt 'Meatless Mondays' every week.", estimated_saving_kg=250),
            Recommendation(category="Diet", action="Source local produce to reduce transportation emissions.", estimated_saving_kg=100),
            Recommendation(category="Mobility", action="Combine errands to reduce driving trips.", estimated_saving_kg=150)
        ]
    ),
    "balanced": FootprintResponse(
        persona="The Eco-Minimalist",
        summary="You have a relatively balanced and conscious lifestyle. Keep up the good work and push for marginal gains.",
        recommendations=[
            Recommendation(category="Energy", action="Look into renewable energy providers for your home.", estimated_saving_kg=400),
            Recommendation(category="Diet", action="Compost organic waste to reduce landfill methane.", estimated_saving_kg=50),
            Recommendation(category="Mobility", action="Maintain proper tire pressure to improve vehicle efficiency.", estimated_saving_kg=80)
        ]
    )
}

# Emission Coefficients (kg CO2e)
VEHICLE_COEFFS = {
    "petrol": 0.171,
    "diesel": 0.176,
    "ev": 0.057,
    "cng": 0.142
}
PUBLIC_TRANSIT_COEFF = 0.04
SHORT_FLIGHT_COEFF = 230  # per hour (takeoff/landing overhead)
LONG_FLIGHT_COEFF = 150  # per hour (cruise efficiency over distance)
ELEC_COEFF = 0.75  # per kWh
GAS_COEFF = 2.1  # per unit
DIET_BASE = {
    1: 1100,
    2: 1500,
    3: 2400,
    4: 3100
}

@app.get("/", response_class=HTMLResponse)
async def read_index():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/calculate", response_model=FootprintResponse)
async def calculate_footprint(data: FootprintInput):
    # Calculate emissions
    annual_private_emissions = data.private_km * 52 * VEHICLE_COEFFS.get(data.vehicle_type, 0.192)
    annual_public_emissions = data.public_km * 52 * PUBLIC_TRANSIT_COEFF
    annual_flight_emissions = (data.short_flights * SHORT_FLIGHT_COEFF) + (data.long_flights * LONG_FLIGHT_COEFF)
    mobility_total = annual_private_emissions + annual_public_emissions + annual_flight_emissions

    annual_elec_emissions = data.electricity * 12 * ELEC_COEFF
    annual_gas_emissions = data.gas * 12 * GAS_COEFF
    energy_total = annual_elec_emissions + annual_gas_emissions

    diet_total = DIET_BASE.get(data.diet, 2500)

    total_emissions = mobility_total + energy_total + diet_total

    # Try calling Gemini for personalized insights
    try:
        # Initialize client with Application Default Credentials
        # The SDK automatically discovers ADC when no api_key is passed.
        client = genai.Client()
        
        prompt = f"""
        Analyze the following annual carbon footprint data (in kg CO2e) for an individual:
        - Mobility Emissions: {mobility_total:.2f}
        - Energy Emissions: {energy_total:.2f}
        - Diet Emissions: {diet_total:.2f}
        - Total Emissions: {total_emissions:.2f}

        Based on this, create a unique and creative "Persona" for the user. Provide a 1-sentence summary of their lifestyle impact.
        Then, provide 3 highly specific, realistic mitigation recommendations, categorizing each as "Mobility", "Energy", or "Diet".
        For each recommendation, estimate the annual CO2e saved in kg.
        """
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=FootprintResponse,
                temperature=0.7,
            ),
        )
        
        # Pydantic will parse this string back into our model below, but we can just use model_validate_json
        return FootprintResponse.model_validate_json(response.text)

    except Exception as e:
        logger.error(f"Gemini API failed: {e}. Falling back to rule-based engine.")
        # Rule-based fallback
        total_calculated = mobility_total + energy_total + diet_total

        # If the user's footprint is incredibly optimized across the board, give them the Eco-Minimalist persona
        if total_calculated < 4000:
            return FALLBACK_RESPONSES["balanced"]
        elif mobility_total >= energy_total and mobility_total >= diet_total:
            return FALLBACK_RESPONSES["high_mobility"]
        elif energy_total >= mobility_total and energy_total >= diet_total:
            return FALLBACK_RESPONSES["high_energy"]
        else:
            return FALLBACK_RESPONSES["high_diet"]

if __name__ == "__main__":
    import uvicorn
    # Dynamic port binding for Cloud Run
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port, log_level="info")
