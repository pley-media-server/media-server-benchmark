"""What a run leaves beside its measurements: a page, a table and a summary."""

import csv
import json

from .page import page
from .results import Results


def write(folder):
    """Writes summary.json, results.csv and report.html, and gives the page's path."""
    results = Results(folder)
    summary = results.summary()
    with open(f"{folder}/summary.json", "w") as file:
        json.dump(summary, file, indent=2)
    with open(f"{folder}/results.csv", "w", newline="") as file:
        rows = csv.writer(file, lineterminator="\n")
        rows.writerow(["measure", "title", "unit", "server", "median", "lowest", "highest", "times"])
        for name, said in summary["measures"].items():
            for server, values in said["servers"].items():
                rows.writerow([name, said["title"], said["unit"], server,
                               *(values[key] for key in ("median", "lowest", "highest", "times"))])
    path = f"{folder}/report.html"
    with open(path, "w") as file:
        file.write(page(results))
    return path
