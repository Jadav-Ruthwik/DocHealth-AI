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


if __name__ == "__main__":
    unittest.main()
