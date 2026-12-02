import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import web_app
import main


class WebAppTests(unittest.TestCase):
    def setUp(self):
        web_app.app.config["TESTING"] = True
        self.client = web_app.app.test_client()

    def test_main_opens_browser_and_serves_web_app(self):
        with (
            patch.object(main, "make_server") as make_server,
            patch.object(main.webbrowser, "open_new_tab", return_value=True) as open_browser
        ):
            main.main()

        open_browser.assert_called_once_with("http://127.0.0.1:5000/")
        make_server.assert_called_once_with(
            "127.0.0.1", 5000, web_app.app, threaded=True
        )
        make_server.return_value.serve_forever.assert_called_once_with()
        make_server.return_value.server_close.assert_called_once_with()

    def test_selected_codes_must_belong_to_selected_plant(self):
        mappings = [{
            "lumax_plant_id": 42,
            "mantra_company_code": 900
        }]

        with patch.object(
            web_app.PlantMappingDataAccessObject,
            "get_mappings_for_plant",
            return_value=mappings
        ):
            response = self.client.post("/generate", data={
                "plant_code": "PLANT-A",
                "from_date": "2026-10-26",
                "to_date": "2026-11-25",
                "company_code": "901",
                "plant_id": "42"
            })

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            b"do not match this plant code",
            response.get_json()["error"].encode()
        )

    def test_valid_selection_returns_excel_download(self):
        mappings = [{
            "lumax_plant_id": 42,
            "mantra_company_code": 900
        }]

        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "Attendance_Report.xlsx"
            report_path.write_bytes(b"test workbook")

            with (
                patch.object(
                    web_app.PlantMappingDataAccessObject,
                    "get_mappings_for_plant",
                    return_value=mappings
                ),
                patch.object(
                    web_app.ComparisonService,
                    "get_mantra_records",
                    return_value=[]
                ) as get_mantra_records,
                patch.object(
                    web_app.ComparisonService,
                    "get_lumax_records",
                    return_value=[]
                ) as get_lumax_records,
                patch.object(
                    web_app.ExcelReport,
                    "generate_excel",
                    return_value=report_path
                )
            ):
                response = self.client.post("/generate", data={
                    "plant_code": "PLANT-A",
                    "from_date": "2026-10-26",
                    "to_date": "2026-11-25",
                    "company_code": "900",
                    "plant_id": "42"
                })
                try:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(
                        response.mimetype,
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    )
                    self.assertIn(
                        "attachment",
                        response.headers["Content-Disposition"]
                    )
                    get_mantra_records.assert_called_once_with(
                        date(2026, 10, 26), date(2026, 11, 25), 900
                    )
                    get_lumax_records.assert_called_once_with(
                        date(2026, 10, 26), date(2026, 11, 25), 42
                    )
                finally:
                    response.close()

    def test_reversed_date_range_is_rejected(self):
        response = self.client.post("/generate", data={
            "plant_code": "PLANT-A",
            "from_date": "2026-11-25",
            "to_date": "2026-10-26",
            "company_code": "900",
            "plant_id": "42"
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "To Date cannot be earlier than From Date."
        )


if __name__ == "__main__":
    unittest.main()
