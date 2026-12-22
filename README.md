# Converting Units of Measure for Gas

An interactive industrial gas quantity converter. Enter an amount in any field to update all seven equivalents across gas volume, liquid volume, and mass. Copy the current measurements or download them as a PDF. Changing gas preserves the last amount and unit edited. Expand **Show conversion reference tables** to see all eight units by default, or choose a group to narrow the view. Each row shows the equivalents for one of its starting unit. Select a row to use it in the editable calculator.

## Run locally

```bash
cd ~/Projects/converting_units_of_measure_for_gas
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8001
```

Open http://127.0.0.1:8001. The API is documented at `/docs`. Conversion factors are stored on the server in `main.py`; the browser sends only the selected gas, amount, and unit.

`POST /v1/convert` takes JSON such as `{"gas":"nitrogen","unit":"gal","amount":500}`. It returns all eight unit values along with the reference conditions. `GET /v1/conversion-table/{gas}` returns the eight reference rows for the selected gas. Published tables may differ slightly because each printed value is rounded independently.

## Reference basis

The converter uses published supplier factors for one U.S. liquid gallon of each gas. An independent [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/fluid/) check compared SCF, Nm³, and pounds for one liquid gallon of all six gases at the same reference conditions. The largest observed difference was about 0.273%, below 0.28%. This comparison does not set an allowable tolerance. Gas volume uses 70°F and 1 atm for SCF and 0°C and 1 atm for Nm³. Liquid volume uses the normal boiling point for each gas except CO₂, which uses 1.7°F at 21.42 atm absolute. These are reference-condition equivalents. Actual liquid volume varies with temperature and pressure.

## Verify

```bash
python -m pip install -r requirements-dev.txt
python -B -m unittest -v test_converter
```
