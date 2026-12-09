"""Central configuration for DataDoctor."""
from pathlib import Path

APP_NAME = "DataDoctor"
APP_TAGLINE = "AI-Powered Data Analytics Studio"
VERSION = "1.0.0"
BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "sample_data"
PROJECT_DIR = BASE_DIR / "projects"
MAX_UPLOAD_MB = 100
ALLOWED_EXTENSIONS = ("csv", "xlsx", "xls", "json")
ENCODINGS = ("utf-8", "utf-8-sig", "latin-1", "cp1252")
MAX_PREVIEW_ROWS = 500
SAMPLES = {
    "Sales Analysis": "sales.csv",
    "Customer Analysis": "customers.csv",
    "Employee Attendance": "attendance.csv",
    "E-commerce Orders": "ecommerce_orders.csv",
    "Manufacturing Production": "manufacturing.csv",
    "Customer Churn": "churn.csv",
}
THEMES = {
    "Light": {"bg": "#F6F8FB", "card": "#FFFFFF", "text": "#1B2430", "muted": "#6B7785",
              "accent": "#4F46E5", "side": "#101828", "border": "#E3E8EF"},
    "Dark": {"bg": "#0B1220", "card": "#131C2E", "text": "#E6EBF2", "muted": "#8FA0B6",
             "accent": "#818CF8", "side": "#070C16", "border": "#22304A"},
}
