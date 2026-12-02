# Attendance Comparison – Python Conversion

This project converts the uploaded Java attendance comparison program into Python.

## Java-to-Python mapping

| Java source | Python replacement |
|---|---|
| `Attendance.java` | `attendance.py` |
| `DBConnection.java` | `db_connection.py` |
| `MantraDataAccessObject.java` | `mantra_data_access_object.py` |
| `LumaxDataAccessObject.java` | `lumax_data_access_object.py` |
| `ComparisonService.java` | `comparison_service.py` |
| `ExcelReport.java` (including `EmployeePunches`) | `excel_report.py` |
| Java `main()` | `main.py` |

## 1. Requirements

- Python 3.10+
- Network access from the machine running Python to both database servers
- SQL Server ODBC driver installed (ODBC Driver 18 for SQL Server is the default)
- Database accounts with permission to read the queried tables

Install dependencies:

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

## 2. Configure database credentials

Copy `.env.example` to `.env` and fill in the actual usernames/passwords.

The program intentionally does not hard-code database passwords. The Java source contained credentials; because source code can be shared or committed, rotate those database passwords if they are real and keep the replacements only in `.env` or environment variables.

Both `main.py` and `web_app.py` load `.env` automatically.

Or export the variables in your operating system before running the program.

## 3. Run

### Web UI

Start the browser-based interface and open it automatically in your default browser:

```bash
python main.py
```

The page is served at `http://127.0.0.1:5000`. Stop the local server with
`Ctrl+C`. To start the server without automatically opening a browser, run
`python web_app.py`.

The plant dropdown is loaded from the active
Lumax `plant_plant` records. For each plant, `plant_plant.id` supplies the
Lumax plant ID and `plant_plant.mons_code` supplies the Mantra company code.
The selected pair is checked against that plant before report generation.
Choose the date range and select **Download Excel report**.

### Optional command-line interface

```bash
python cli_main.py
```

The generated Excel file is saved under `reports/` by default.

## 4. Preserved business logic

- Fetches Mantra data from `TblBkpDmpTerminalData` using `EmpID`, `In_out_time`, `mode`, and `CompLocation`.
- Fetches Lumax data from `hr_attendance` joined to `hr_employee`, filtered by plant ID.
- Applies the same 5 hours 30 minutes adjustment to Lumax timestamps and date boundaries as the Java SQL.
- Creates a date block for every date in the requested range, including dates with no attendance records.
- Uses the union of employee IDs for every date block, sorted by employee ID.
- Writes six report columns per date plus one narrow blank separator column.
- Keeps all punch times in a single employee/date row, comma-separated.
- Applies the original DEF rule: when DEF rows exist for an employee/date, normal Mantra IN/OUT values are replaced by alternating DEF values (first IN, second OUT).
- Compares complete Lumax and Mantra punch lists. Both empty means no fill; equal non-empty values are green; otherwise both cells are red.
- Freezes the worksheet above the data rows.

## 5. Important notes

- The Python DAOs re-raise database errors rather than silently returning an empty list. This prevents a failed database connection from looking like a successful report with zero rows.
- The Lumax SQL retains the original timezone offset logic from the Java source. Confirm that the stored PostgreSQL timestamps are in the timezone expected by that query before production use.
- Test first with a small date range and verify a few employee records against the original Java report.
