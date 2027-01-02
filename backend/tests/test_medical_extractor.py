import unittest
from app.services.medical_extractor import extract_medical_results

CBC_OCR = """Hemoglobin 13.8 g/dL 12.0 - 16.0
Total WBC Count 7.2 10*3/uL 4.0-11.0
Platelet Count 245 10*3/uL 150 - 450
RBC Count 4.65 10*6/uL 4.0-5.5
Hematocrit 41.2% 36 - 46
MCV 88.6 fL 80 - 100
MCH 29.7 pg 27 - 33
"""

BIOCHEMISTRY_OCR = """Fasting Glucose 96 mg/dL 70 - 99
Blood Urea 28 mg/dL 15 - 40
Serum Creatinine 0.9 mg/dL 0.6 - 1.2
Total Cholesterol 182 mg/dL Below 200
HDL Cholesterol 52 mg/dL Above 40
Triglycerides 128 mg/dL Below 150
Uric Acid 5.1 mg/dL 3.5 - 7.2
"""


class TestMedicalExtractor(unittest.TestCase):
    def test_cbc_ocr(self):
        results = extract_medical_results(CBC_OCR)
        by_name = {r["test_name"]: r for r in results}
        self.assertEqual(len(results), 7)
        self.assertEqual(by_name["Total WBC Count"]["value"], 7.2)
        self.assertEqual(by_name["RBC Count"]["unit"], "10^6/uL")
        self.assertEqual(by_name["Hematocrit"]["value"], 41.2)

    def test_scanned_pdf_ocr_unit_confusions(self):
        """Real Tesseract output from a synthetic image-only laboratory PDF."""
        text = """SYNTHETIC LABORATORY REPORT
Hemoglobin 13.5 g/dL 12.0 - 16.0
White Blood Cell Count 7.0 10’3/uL 4.0- 11.0
Platelet Count 250 1043/uL 150 - 400
Hematocrit 40.0 % 36.0 - 46.0
Fasting Glucose 95 mg/dL 70 - 100
Total Cholesterol 180 mg/dL Below 200
HDL Cholesterol 48 mg/dL 40 - 60
LDL Cholesterol 110 mg/dL Below 130
Triglycerides 140 mg/dL Below 150
TSH 2.4 ulU/mL 0.4 - 4.0
Free T4 1.2 ng/dL 0.8 - 1.8
"""
        results = extract_medical_results(text)
        by_name = {item["test_name"]: item for item in results}
        self.assertEqual(len(results), 11, results)
        self.assertEqual(by_name["Total WBC Count"]["value"], 7.0)
        self.assertEqual(by_name["Total WBC Count"]["unit"], "10^3/uL")
        self.assertEqual(by_name["Platelet Count"]["value"], 250.0)
        self.assertEqual(by_name["Platelet Count"]["unit"], "10^3/uL")
        self.assertEqual(by_name["TSH"]["value"], 2.4)
        self.assertEqual(by_name["TSH"]["unit"], "uIU/mL")

    def test_biochemistry_one_sided_limits(self):
        results = extract_medical_results(BIOCHEMISTRY_OCR)
        by_name = {r["test_name"]: r for r in results}
        self.assertEqual(len(results), 7)
        self.assertIsNone(by_name["Total Cholesterol"]["reference_min"])
        self.assertEqual(by_name["HDL Cholesterol"]["reference_min"], 40)
        self.assertIsNone(by_name["HDL Cholesterol"]["reference_max"])
        self.assertEqual(by_name["HDL Cholesterol"]["status"], "Within stated limit")


if __name__ == "__main__":
    unittest.main()
