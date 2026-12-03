from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CUSTOMERS = DATA / "customers"
SCENARIOS = DATA / "scenarios"
RUNS = ROOT / "runs"
SLUGS = ["home-services", "specialty-pharmacy", "freight-dispatch"]
