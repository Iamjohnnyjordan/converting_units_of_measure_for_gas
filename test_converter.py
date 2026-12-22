# Run from this project folder: python3 -B -m unittest -v test_converter
import unittest

from fastapi.testclient import TestClient

from main import app


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def convert(self, gas, unit, amount):
        result = self.client.post("/v1/convert", json={"gas": gas, "unit": unit, "amount": amount})
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()

    def test_reference_examples_for_each_gas(self):
        examples = {
            "nitrogen": (46555, 3372.5),
            "oxygen": (57550, 4763.5),
            "argon": (56240, 5815),
            "co2": (37019.5, 4235),
            "helium": (50401.5, 521.15),
            "hydrogen": (56690.5, 295.3),
        }
        for gas, (scf, lb) in examples.items():
            with self.subTest(gas=gas):
                readings = self.convert(gas, "gal", 500)["values"]
                self.assertAlmostEqual(readings["scf"], scf)
                self.assertAlmostEqual(readings["lb"], lb)
                self.assertAlmostEqual(readings["l"], 1892.705892)

    def test_each_unit_can_be_used_as_input(self):
        for gas in ("nitrogen", "oxygen", "argon", "co2", "helium", "hydrogen"):
            expected = self.convert(gas, "gal", 500)["values"]
            for unit, amount in expected.items():
                with self.subTest(gas=gas, unit=unit):
                    readings = self.convert(gas, unit, amount)["values"]
                    self.assertEqual(readings[unit], amount)
                    for target, value in expected.items():
                        self.assertAlmostEqual(readings[target], value, places=8)

    def test_zero_and_reference_conditions(self):
        result = self.convert("co2", "kg", 0)
        self.assertTrue(all(amount == 0 for amount in result["values"].values()))
        self.assertIn("21.42 atm", result["conditions"]["liquid"])
        self.assertIn("70°F", result["conditions"]["scf"])

    def test_invalid_and_out_of_range_values(self):
        valid = {"gas": "nitrogen", "unit": "gal", "amount": 500}
        for invalid in ({"amount": -1}, {"amount": "NaN"}, {"amount": "Infinity"},
                        {"amount": 1e16}, {"unit": "SCFH"}, {"gas": "natural-gas"}):
            with self.subTest(invalid=invalid):
                result = self.client.post("/v1/convert", json={**valid, **invalid})
                self.assertEqual(result.status_code, 422)

    def test_landing_page(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Enter an amount in any field", page.text)
        self.assertIn("Copy results", page.text)
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_reference_table_matches_all_editable_inputs(self):
        for gas in ("nitrogen", "oxygen", "argon", "co2", "helium", "hydrogen"):
            result = self.client.get(f"/v1/conversion-table/{gas}")
            self.assertEqual(result.status_code, 200)
            table = result.json()
            self.assertEqual(len(table["rows"]), 8)
            for unit, row in table["rows"].items():
                with self.subTest(gas=gas, unit=unit):
                    self.assertEqual(len(row), 8)
                    self.assertEqual(row[unit], 1)
                    self.assertEqual(row, self.convert(gas, unit, 1)["values"])
        self.assertEqual(self.client.get("/v1/conversion-table/air").status_code, 422)

    def test_supplier_factors_against_independent_nist_values(self):
        # Derived from NIST fluid densities at the stated gas and liquid conditions.
        # Tuple order: SCF, Nm³, pounds per U.S. liquid gallon.
        references = {
            "nitrogen": (92.86108, 2.44034, 6.72710),
            "oxygen": (115.03515, 3.02289, 9.52355),
            "argon": (112.67561, 2.96092, 11.64514),
            "co2": (74.18572, 1.94711, 8.48576),
            "helium": (100.58860, 2.64411, 1.04042),
            "hydrogen": (113.51253, 2.98379, 0.59126),
        }
        for gas, expected in references.items():
            result = self.convert(gas, "gal", 1)
            self.assertEqual(result["source"], "https://webbook.nist.gov/chemistry/fluid/")
            for unit, nist_value in zip(("scf", "nm3", "lb"), expected):
                with self.subTest(gas=gas, unit=unit):
                    relative_difference = abs(result["values"][unit] / nist_value - 1)
                    self.assertLess(relative_difference, 0.0028)

    def test_hosted_api_requires_key_for_calculation_and_reference(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"VERCEL": "1", "GAS_UNIT_CONVERTER_API_KEY": ""}):
            self.assertEqual(self.client.get("/v1/conversion-table/nitrogen").status_code, 503)
        with patch.dict("os.environ", {"GAS_UNIT_CONVERTER_API_KEY": "test-service-key"}):
            body = {"gas": "nitrogen", "unit": "gal", "amount": 500}
            self.assertEqual(self.client.get("/").status_code, 404)
            self.assertEqual(self.client.get("/health").status_code, 200)
            self.assertEqual(self.client.post("/v1/convert", json=body).status_code, 401)
            self.assertEqual(self.client.get("/v1/conversion-table/nitrogen").status_code, 401)
            headers = {"X-API-Key": "test-service-key"}
            self.assertEqual(self.client.post("/v1/convert", json=body, headers=headers).json()["values"]["scf"], 46555)
            self.assertEqual(self.client.get("/v1/conversion-table/nitrogen", headers=headers).status_code, 200)
