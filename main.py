import os
from secrets import compare_digest
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).parent
SOURCE = "https://webbook.nist.gov/chemistry/fluid/"
Gas = Literal["nitrogen", "oxygen", "argon", "co2", "helium", "hydrogen"]
Unit = Literal["scf", "nm3", "gal", "l", "lb", "kg", "short_ton", "metric_ton"]
LB_TO_KG = 0.45359237
US_GAL_TO_L = 3.785411784


@dataclass(frozen=True)
class Reference:
    name: str
    scf_per_gallon: float
    nm3_per_gallon: float
    pounds_per_gallon: float
    liquid_basis: str = "At the boiling point at 1 atm."

    def units_per_gallon(self) -> dict[str, float]:
        kg = self.pounds_per_gallon * LB_TO_KG
        return {
            "scf": self.scf_per_gallon,
            "nm3": self.nm3_per_gallon,
            "gal": 1,
            "l": US_GAL_TO_L,
            "lb": self.pounds_per_gallon,
            "kg": kg,
            "short_ton": self.pounds_per_gallon / 2000,
            "metric_ton": kg / 1000,
        }


# Published supplier factors (MCM-562), normalized to one U.S. liquid gallon per gas.
REFERENCES: dict[str, Reference] = {
    "nitrogen": Reference("Nitrogen (N₂)", 93.110, 2.4470, 6.7450),
    "oxygen": Reference("Oxygen (O₂)", 115.100, 3.0250, 9.5270),
    "argon": Reference("Argon (Ar)", 112.48, 2.9558, 11.630),
    "co2": Reference("Carbon dioxide (CO₂)", 74.039, 1.9463, 8.4700, "At 1.7°F and 21.42 atm absolute."),
    "helium": Reference("Helium (He)", 100.803, 2.64992, 1.04230),
    "hydrogen": Reference("Hydrogen (H₂)", 113.381, 2.98057, 0.59060),
}


class ConversionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gas: Gas
    unit: Unit
    amount: Annotated[float, Field(ge=0, le=1e15, allow_inf_nan=False)]


def hosted_mode() -> bool:
    return os.getenv("VERCEL") == "1" or bool(os.getenv("GAS_UNIT_CONVERTER_API_KEY"))


def require_service_key(x_api_key: Annotated[str | None, Header()] = None):
    if not hosted_mode():
        return
    key = os.getenv("GAS_UNIT_CONVERTER_API_KEY")
    if not key:
        raise HTTPException(503, "The converter service is not configured.")
    if not compare_digest((x_api_key or "").encode(), key.encode()):
        raise HTTPException(401, "Invalid API key.")


app = FastAPI(title="Converting Units of Measure for Gas", version="1.0.0")


@app.get("/", include_in_schema=False)
def page():
    if hosted_mode():
        raise HTTPException(404, "Open the converter through the beta portal.")
    return FileResponse(ROOT / "calculator.html")


@app.get("/health")
def health():
    return {"status": "ok"}


def convert_values(amount: float, unit: str, factors: dict[str, float]) -> dict[str, float]:
    equivalent_gallons = amount / factors[unit]
    values = {target: equivalent_gallons * factor for target, factor in factors.items()}
    values[unit] = amount
    return values


def reference_details(reference: Reference) -> dict:
    return {
        "gas": reference.name,
        "conditions": {"scf": "70°F at 1 atm.", "nm3": "0°C at 1 atm.", "liquid": reference.liquid_basis},
        "source": SOURCE,
    }


@app.post("/v1/convert", dependencies=[Depends(require_service_key)])
def convert(request: ConversionRequest):
    reference = REFERENCES[request.gas]
    return {
        **reference_details(reference),
        "values": convert_values(request.amount, request.unit, reference.units_per_gallon()),
    }


@app.get("/v1/conversion-table/{gas}", dependencies=[Depends(require_service_key)])
def conversion_table(gas: Gas):
    reference = REFERENCES[gas]
    factors = reference.units_per_gallon()
    return {
        **reference_details(reference),
        "rows": {unit: convert_values(1, unit, factors) for unit in factors},
    }
