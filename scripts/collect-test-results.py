"""Collect actual Maven Surefire results after mvn verify."""
import datetime as dt
import json
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
suites = []
for path in sorted(root.glob("*/target/surefire-reports/TEST-*.xml")):
    tree = ET.parse(path).getroot()
    suites.append({"suite": tree.attrib["name"], "tests": int(tree.attrib["tests"]),
                   "failures": int(tree.attrib["failures"]), "errors": int(tree.attrib["errors"]),
                   "skipped": int(tree.attrib.get("skipped",0)),
                   "cases": [item.attrib["name"] for item in tree.findall("testcase")]})
if not suites:
    raise SystemExit("No Surefire reports found: run mvn verify first.")
result = {"collectedAtUtc": dt.datetime.now(dt.timezone.utc).isoformat(), "command": "mvn -q verify",
          "tests": sum(s["tests"] for s in suites), "failures": sum(s["failures"] for s in suites),
          "errors": sum(s["errors"] for s in suites), "suites": suites}
(root / "docs" / "unit-test-results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"{result['tests']} tests, {result['failures']} failures, {result['errors']} errors")
if result["failures"] or result["errors"]:
    raise SystemExit(1)
