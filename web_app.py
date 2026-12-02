import logging
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_file

from comparison_service import ComparisonService
from excel_report import ExcelReport
from plant_mapping_data_access_object import PlantMappingDataAccessObject


load_dotenv()

app = Flask(__name__)
logger = logging.getLogger(__name__)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/api/plants", methods=["GET"])
def get_plants():
    try:
        plant_codes = PlantMappingDataAccessObject().get_plant_codes()
        return jsonify(plant_codes)
    except Exception:
        logger.exception("Could not load Lumax plant codes")
        return jsonify(error="Unable to load plant codes. Check the server logs."), 500


@app.route("/api/mappings", methods=["GET"])
def get_mappings():
    plant_code = request.args.get("plant_code", "").strip()
    if not plant_code:
        return jsonify(error="Select a plant code."), 400

    try:
        mappings = PlantMappingDataAccessObject().get_mappings_for_plant(plant_code)
        return jsonify(mappings)
    except Exception:
        logger.exception("Could not load plant mappings")
        return jsonify(error="Unable to load plant mappings. Check the server logs."), 500


@app.route("/generate", methods=["POST"])
def generate_report():
    plant_code = request.form.get("plant_code", "").strip()
    from_date_value = request.form.get("from_date", "").strip()
    to_date_value = request.form.get("to_date", "").strip()
    company_code_value = request.form.get("company_code", "").strip()
    plant_id_value = request.form.get("plant_id", "").strip()

    if not all((
        plant_code,
        from_date_value,
        to_date_value,
        company_code_value,
        plant_id_value
    )):
        return jsonify(error="Complete all fields before downloading the report."), 400

    try:
        from_date = datetime.strptime(from_date_value, "%Y-%m-%d").date()
        to_date = datetime.strptime(to_date_value, "%Y-%m-%d").date()
        company_code = int(company_code_value)
        plant_id = int(plant_id_value)
    except ValueError:
        return jsonify(error="Use valid dates in YYYY-MM-DD format and numeric plant IDs."), 400

    if to_date < from_date:
        return jsonify(error="To Date cannot be earlier than From Date."), 400

    try:
        mappings = PlantMappingDataAccessObject().get_mappings_for_plant(plant_code)
        valid_pair = any(
            mapping["mantra_company_code"] == company_code
            and mapping["lumax_plant_id"] == plant_id
            for mapping in mappings
        )
        if not valid_pair:
            return jsonify(
                error="The selected Mantra code and Lumax plant ID do not match this plant code."
            ), 400

        service = ComparisonService()
        mantra_records = service.get_mantra_records(
            from_date, to_date, company_code
        )
        lumax_records = service.get_lumax_records(
            from_date, to_date, plant_id
        )
        report_path = ExcelReport.generate_excel(
            from_date,
            to_date,
            plant_code,
            mantra_records,
            lumax_records
        )
        return send_file(
            report_path,
            as_attachment=True,
            download_name=report_path.name,
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )
    except Exception:
        logger.exception("Could not generate attendance comparison report")
        return jsonify(
            error="Unable to generate the report. Check the server logs."
        ), 500


if __name__ == "__main__":
    app.run(debug=False)
