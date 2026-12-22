# Converting Units of Measure for Gas

An interactive industrial gas quantity converter. Enter an amount in any field to update all seven equivalents across gas volume, liquid volume, and mass. Copy the current measurements or download them as a PDF. Changing gas preserves the last amount and unit edited. Expand **Show conversion reference tables** to see all eight units by default, or choose a group to narrow the view. Each row shows the equivalents for one of its starting unit. Select a row to use it in the editable calculator.

## Use the calculator

1. In the Tech Pudding Labs beta, sign in with your existing calculator access code and open **Converting Units of Measure for Gas**. For local use, start the app below.
2. Select nitrogen, oxygen, argon, carbon dioxide, helium, or hydrogen.
3. Type a quantity into whichever field matches your paperwork. The other seven fields update automatically. For example, enter **500** under **U.S. gallons** with nitrogen selected to see **46,555 SCF**.
4. Choose **Copy results** or **Download PDF** to keep the measurements and reference conditions. **Clear** starts a new calculation.
5. Expand **Show conversion reference tables** for the equivalents of one of each unit. It starts with all eight units. Change the gas or filter by Gas volume, Liquid volume, or Weight to look up another reference. Click a row to use it as the starting point above.

The gallon and liter fields describe liquid gas. SCF and Nm³ describe gas volume at the temperature and pressure shown. Compare your supplier's reference conditions before relying on an equivalent value.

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

## Host for the beta

Import this repository into Vercel as a separate FastAPI project. Set the Production
secret `GAS_UNIT_CONVERTER_API_KEY` before deploying. In hosted mode, `/health`
is public, and the two calculation routes require that value in `X-API-Key`.
The local preview page is available when running locally without the key.

Set `GAS_UNIT_CONVERTER_API_URL` and `GAS_UNIT_CONVERTER_API_KEY` in the
Tech Pudding Labs site project. Use the public production origin and the same
service key. The beta access code for visitors stays in the existing site configuration.

## License

MIT. Copyright © 2026 Tech Pudding Labs / John Jordan II. See [LICENSE](LICENSE).
