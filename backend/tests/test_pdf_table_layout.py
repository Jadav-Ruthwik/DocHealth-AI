"""Regression test for PDF tables whose text cells are separate PyMuPDF lines."""
import unittest

import pymupdf

from app.services.medical_extractor import extract_medical_results
from app.services.ocr_service import extract_text_with_ocr
from app.services.medical_validator import validate_medical_document


class TestTableLayout(unittest.TestCase):
    def test_layout_table_with_independent_cells(self):
        document = pymupdf.open()
        page = document.new_page(width=595, height=842)
        page.insert_text((40, 60), "SYNTHETIC DIAGNOSTIC LABORATORY REPORT")
        page.insert_text((40, 125), "Test")
        page.insert_text((250, 125), "Result")
        page.insert_text((315, 125), "Unit")
        page.insert_text((405, 125), "Reference interval")
        rows = [
            ("Hemoglobin", "13.5", "g/dL", "12.0 - 16.0"),
            ("White Blood Cell Count (WBC)", "7.0", "10^3/uL", "4.0 - 11.0"),
            ("Platelet Count", "250", "10^3/uL", "150 - 400"),
            ("Hematocrit", "40", "%", "36 - 46"),
            ("Fasting Glucose", "125", "mg/dL", "70 - 100"),
            ("Total Cholesterol", "180", "mg/dL", "Below 200"),
            ("HDL Cholesterol", "48", "mg/dL", "40 - 60"),
            ("LDL Cholesterol", "110", "mg/dL", "Below 130"),
            ("Triglycerides", "140", "mg/dL", "Below 150"),
            ("TSH", "2.4", "uIU/mL", "0.4 - 4.0"),
            ("Free T4", "1.2", "ng/dL", "0.8 - 1.8"),
        ]
        for idx, values in enumerate(rows):
            y = 155 + idx * 30
            for x, value in zip((40, 250, 315, 405), values):
                page.insert_text((x, y), value, fontsize=9)
        pdf_bytes = document.tobytes()
        document.close()

        text, used_ocr = extract_text_with_ocr(pdf_bytes)
        self.assertFalse(used_ocr)
        self.assertIn("White Blood Cell Count (WBC) 7.0 10^3/uL", text)
        results = extract_medical_results(text)
        self.assertEqual(len(results), 11, results)
        by_name = {r["test_name"]: r for r in results}
        self.assertEqual(by_name["Fasting Glucose"]["status"], "Above reference range")
        self.assertEqual(by_name["White Blood Cell Count (WBC)"]["value"], 7.0) if "White Blood Cell Count (WBC)" in by_name else self.assertEqual(by_name["Total WBC Count"]["value"], 7.0)
        self.assertTrue(validate_medical_document(text, results)["valid"])


    def test_pdf_table_unfamiliar_tests(self):
        """Report rows do not need to be in the hardcoded assay list."""
        document = pymupdf.open()
        page = document.new_page(width=680, height=500)
        page.insert_text((35, 40), "SYNTHETIC LABORATORY REPORT")
        for x, text in ((35, "Test"), (300, "Result"), (380, "Unit"), (480, "Reference Range")):
            page.insert_text((x, 80), text, fontsize=9)
        rows = [
            ("Vitamin B12", "450", "pg/mL", "200 - 900"),
            ("Sodium", "141", "mmol/L", "135 - 145"),
            ("Ferritin", "48", "ng/mL", ""),
            ("C-Reactive Protein", "3.2", "mg/L", "Below 5"),
        ]
        for idx, values in enumerate(rows):
            y = 110 + 35 * idx
            for x, val in zip((35, 300, 380, 480), values):
                if val:
                    page.insert_text((x, y), val, fontsize=9)
        data = document.tobytes()
        document.close()
        text, ocr = extract_text_with_ocr(data)
        self.assertFalse(ocr)
        results = extract_medical_results(text)
        by_name = {result["test_name"]: result for result in results}
        self.assertEqual(len(results), 4, results)
        self.assertEqual(by_name["Sodium"]["reference_max"], 145)
        self.assertEqual(by_name["Ferritin"]["status"], "Reference range not stated")


if __name__ == "__main__":
    unittest.main()
