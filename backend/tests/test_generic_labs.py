"""Unfamiliar analytes should be extracted, without requiring regex names."""
import unittest

from app.services.medical_extractor import extract_medical_results


class GenericLabTests(unittest.TestCase):
    def test_unknown_labs_with_ranges_and_no_stated_range(self):
        text = """SYNTHETIC LABORATORY REPORT
Test Result Unit Reference Range
Hemoglobin 13.5 g/dL 12.0 - 16.0
Sodium 141 mmol/L 135 - 145
Potassium 4.2 mmol/L 3.5 - 5.1
Vitamin B12 450 pg/mL 200 - 900
Ferritin 48 ng/mL
C-Reactive Protein 3.2 mg/L Below 5
Creatine Kinase 108 U/L 25 - 190
HbA1c 5.4 % 4.0 - 5.6
Urine Protein Negative
Patient Name Alex Sample
Age 30 years
Report ID LAB-0001
"""
        result = extract_medical_results(text)
        by_name = {r["test_name"]: r for r in result}
        self.assertEqual(len(result), 9, result)
        self.assertEqual(by_name["Sodium"]["value"], 141.0)
        self.assertEqual(by_name["Sodium"]["status"], "Within reference range")
        self.assertEqual(by_name["Vitamin B12"]["value"], 450.0)
        self.assertEqual(by_name["Ferritin"]["status"], "Reference range not stated")
        self.assertEqual(by_name["Urine Protein"]["value"], "Negative")
        self.assertEqual(by_name["C-Reactive Protein"]["reference_max"], 5.0)
        self.assertNotIn("Age", by_name)

    def test_unknown_analyte_has_no_invented_limits(self):
        result = extract_medical_results("Experimental Marker ZX 2.7 arbitraryUnit")
        self.assertEqual(len(result), 1, result)
        self.assertIsNone(result[0]["reference_min"])
        self.assertIsNone(result[0]["reference_max"])
        self.assertEqual(result[0]["status"], "Reference range not stated")

    def test_skip_misleading_metadata(self):
        text = """SYNTHETIC LABORATORY REPORT
Age 30 years
Status Final
Page 1 of 2
Specimen Blood
Patient ID 12345
"""
        self.assertEqual(extract_medical_results(text), [])


if __name__ == "__main__":
    unittest.main()
