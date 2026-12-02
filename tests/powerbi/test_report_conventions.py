"""Conventions of the Power BI reports, checked on the PBIR JSON (ADR-012).

Runs offline in CI. Fab Inspector (semantic/powerbi/run_inspector.py, `ci-semantic`) checks the
report design rules (alt text, titles, theme colours, page size, overlaps). These tests check
what needs the semantic model or the docs: every field a visual uses exists in the TMDL, the
Content report stays usable for the Content Analyst role, the theme meets the contrast
targets, and every business question points at a visual that exists.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
POWERBI = ROOT / "semantic" / "powerbi"
DEFINITION = POWERBI / "StreamPulse.SemanticModel" / "definition"
QUESTIONS = ROOT / "docs" / "guides" / "business-questions.md"
REPORTS = {
    "StreamPulse Executive.Report": "StreamPulse Executive",
    "StreamPulse Content.Report": "StreamPulse Content",
}
CONTENT_REPORT = "StreamPulse Content.Report"
THEME = Path("StaticResources") / "RegisteredResources" / "StreamPulse.json"
NAME = re.compile(r"^[a-z][a-z0-9_]*$")
HEX = re.compile(r"#[0-9a-fA-F]{6}\b")


# ---------------------------------------------------------------- semantic model


def unquote(name: str) -> str:
    name = name.strip()
    if name.startswith("'") and name.endswith("'"):
        return name[1:-1].replace("''", "'")
    return name


@dataclass
class ModelObject:
    table: str
    kind: str
    name: str
    hidden: bool = False
    expression: str = ""
    # The hidden "Fields" column of a field parameter: Desktop binds it next to the visible one.
    parameter_fields: bool = False


def parse_model() -> dict[tuple[str, str], ModelObject]:
    """Columns and measures per (table, name), with measure expressions and the hidden flag."""
    objects: dict[tuple[str, str], ModelObject] = {}
    for path in sorted((DEFINITION / "tables").glob("*.tmdl")):
        table, current = None, None
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.startswith("table "):
                table = unquote(line[len("table ") :])
            elif found := re.match(
                r"^\t(column|measure) ('(?:[^']|'')*'|[^=]+?)\s*(?:=\s*(.*))?$", line
            ):
                kind, name, expression = found.groups()
                current = ModelObject(
                    table, kind, unquote(name), expression=(expression or "").strip()
                )
                objects[(table, current.name)] = current
            elif current and line.startswith("\t\t\t") and current.kind == "measure":
                current.expression += "\n" + line.strip()
            elif current and line == "\t\tisHidden":
                current.hidden = True
            elif current and line.startswith("\t\textendedProperty ParameterMetadata"):
                current.parameter_fields = True
            elif line.strip() and not line.startswith("\t\t"):
                current = None
    return objects


def secured_columns() -> set[tuple[str, str]]:
    text = (DEFINITION / "roles" / "Content Analyst.tmdl").read_text(encoding="utf-8")
    secured, table = set(), None
    for line in text.split("\n"):
        if line.startswith("\ttablePermission "):
            table = unquote(line.split("tablePermission ", 1)[1].split(" = ")[0])
        elif line.startswith("\t\tcolumnPermission ") and line.endswith("= none"):
            secured.add((table, unquote(line.split("columnPermission ", 1)[1][: -len(" = none")])))
    return secured


def financial_measures(objects: dict[tuple[str, str], ModelObject]) -> set[str]:
    """Measures that read a column hidden from Content Analyst, directly or through measures."""
    secured = secured_columns()
    measures = {o.name: o for o in objects.values() if o.kind == "measure"}
    column_ref = re.compile(r"('(?:[^']|'')+'|[A-Za-z_][A-Za-z0-9_ ]*?)\s*\[([^\]]+)\]")
    measure_ref = re.compile(r"(?<![\w'\]])\[([^\]]+)\]")
    financial: set[str] = set()
    changed = True
    while changed:
        changed = False
        for name, measure in measures.items():
            if name in financial:
                continue
            columns = {(unquote(t), c) for t, c in column_ref.findall(measure.expression)}
            refs = set(measure_ref.findall(measure.expression))
            if columns & secured or refs & financial:
                financial.add(name)
                changed = True
    return financial


@pytest.fixture(scope="module")
def model() -> dict[tuple[str, str], ModelObject]:
    return parse_model()


# ---------------------------------------------------------------- reports


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class Visual:
    report: str
    page: str
    folder: str
    data: dict


def pages(report: str) -> list[Path]:
    return sorted((POWERBI / report / "definition" / "pages").glob("*/page.json"))


def visuals(report: str | None = None) -> Iterator[Visual]:
    for name in [report] if report else REPORTS:
        for page in pages(name):
            for path in sorted(page.parent.glob("visuals/*/visual.json")):
                yield Visual(name, page.parent.name, path.parent.name, load(path))


def field_refs(node: object) -> Iterator[tuple[str, str, str]]:
    """(kind, entity, property) of every Column or Measure that names its table."""
    if isinstance(node, dict):
        for kind in ("Column", "Measure"):
            ref = node.get(kind)
            if isinstance(ref, dict) and "Entity" in ref.get("Expression", {}).get("SourceRef", {}):
                yield kind, ref["Expression"]["SourceRef"]["Entity"], ref["Property"]
        for value in node.values():
            yield from field_refs(value)
    elif isinstance(node, list):
        for value in node:
            yield from field_refs(value)


def all_report_json() -> Iterator[tuple[str, Path, dict]]:
    for report in REPORTS:
        for path in sorted((POWERBI / report / "definition").rglob("*.json")):
            yield report, path, load(path)


def test_each_report_has_a_pbip_file_and_binds_the_model_by_path():
    for folder, display in REPORTS.items():
        pbip = load(POWERBI / f"{display}.pbip")
        assert pbip["artifacts"] == [{"report": {"path": folder}}]
        pbir = load(POWERBI / folder / "definition.pbir")
        assert pbir["datasetReference"] == {"byPath": {"path": "../StreamPulse.SemanticModel"}}
        platform = load(POWERBI / folder / ".platform")
        assert platform["metadata"] == {"type": "Report", "displayName": display}
    ids = [load(POWERBI / folder / ".platform")["config"]["logicalId"] for folder in REPORTS]
    assert len(set(ids)) == len(ids)
    assert sorted(p.name for p in POWERBI.glob("*.Report")) == sorted(REPORTS)


def test_every_field_exists_in_the_model_and_is_visible(model):
    missing, hidden = [], []
    for _report, path, data in all_report_json():
        for kind, entity, prop in field_refs(data):
            found = model.get((entity, prop))
            where = f"{path.relative_to(POWERBI)}: {entity}[{prop}]"
            if found is None or found.kind != kind.lower():
                missing.append(where)
            elif found.hidden and not found.parameter_fields:
                hidden.append(where)
    assert missing == []
    assert hidden == []


def test_filter_values_of_model_objects_exist():
    # Calculation items and field parameter entries are model metadata: a typo returns no data.
    text = {
        "Time Calculation": (DEFINITION / "tables" / "Time Intelligence.tmdl").read_text(
            encoding="utf-8"
        ),
        "KPI": (DEFINITION / "tables" / "KPI Selector.tmdl").read_text(encoding="utf-8"),
        "Dimension": (DEFINITION / "tables" / "Dimension Selector.tmdl").read_text(
            encoding="utf-8"
        ),
    }
    unknown = []
    for _, path, data in all_report_json():
        for condition in re.findall(r'"In": (\{.*?\]\]\})', json.dumps(data)):
            prop = re.search(r'"Property": "([^"]+)"', condition).group(1)
            for value in re.findall(r"\"Value\": \"'((?:[^']|'')*)'\"", condition):
                if prop in text and not re.search(
                    rf"(calculationItem '?|\(\"){re.escape(value)}", text[prop]
                ):
                    unknown.append(f"{path.relative_to(POWERBI)}: {prop} = {value}")
    assert unknown == []


def test_names_are_readable_and_match_their_folders():
    bad = []
    for report in REPORTS:
        meta = load(POWERBI / report / "definition" / "pages" / "pages.json")
        folders = [page.parent.name for page in pages(report)]
        assert sorted(meta["pageOrder"]) == sorted(folders), report
        assert meta["activePageName"] == meta["pageOrder"][0]
        for page in pages(report):
            data = load(page)
            if data["name"] != page.parent.name or not NAME.match(data["name"]):
                bad.append(str(page.relative_to(POWERBI)))
    for visual in visuals():
        if visual.data["name"] != visual.folder or not NAME.match(visual.folder):
            bad.append(f"{visual.report}/{visual.page}/{visual.folder}")
    assert bad == []


def object_names(data: dict) -> Iterator[tuple[str, str]]:
    """(kind, name) of a page or visual and of its filters, page binding, and binding parameters."""
    yield "object", data["name"]
    for container in (data, data.get("visual", {})):
        for f in container.get("filterConfig", {}).get("filters", []):
            yield "filter", f["name"]
    if binding := data.get("pageBinding"):
        yield "binding", binding["name"]
        for parameter in binding.get("parameters", []):
            yield "parameter", parameter["name"]


def test_names_fit_the_desktop_limits():
    # Desktop refuses to open a report with a name longer than 50 characters (a filter name
    # included); the published schema does not say so. Filter names are unique in a report.
    too_long, duplicates = [], []
    for report in REPORTS:
        filters: list[str] = []
        files = [load(page) for page in pages(report)] + [v.data for v in visuals(report)]
        for data in files:
            for kind, name in object_names(data):
                if not 1 <= len(name) <= 50:
                    too_long.append(f"{report}: {kind} {name} ({len(name)})")
                if kind == "filter":
                    filters.append(name)
        duplicates += [f"{report}: {name}" for name in set(filters) if filters.count(name) > 1]
    assert too_long == []
    assert duplicates == []


def test_content_report_uses_no_financial_measures(model):
    financial = financial_measures(model)
    assert {"MRR (EUR)", "ARPU (EUR)", "LTV (EUR)", "CAC (EUR)"} <= financial
    assert "Watch Hours per Subscriber" not in financial
    used = [
        f"{v.page}/{v.folder}: {prop}"
        for v in visuals(CONTENT_REPORT)
        for kind, _, prop in field_refs(v.data)
        if kind == "Measure" and prop in financial
    ]
    assert used == []


def test_trend_visuals_ignore_the_period_slicer():
    # Trends show the last 24 complete months; the period slicer only drives cards and breakdowns.
    wrong = []
    for report in REPORTS:
        for page in pages(report):
            data = load(page)
            names = {p.parent.name for p in page.parent.glob("visuals/*/visual.json")}
            if "period_slicer" not in names:
                continue
            ignoring = {
                i["target"]
                for i in data.get("visualInteractions", [])
                if i["source"] == "period_slicer" and i["type"] == "NoFilter"
            }
            for visual in visuals(report):
                filters = visual.data.get("filterConfig", {}).get("filters", [])
                is_trend = any(f["type"] == "RelativeDate" for f in filters)
                if visual.page == page.parent.name and is_trend and visual.folder not in ignoring:
                    wrong.append(f"{visual.page}/{visual.folder}")
    assert wrong == []


# Values Power BI Desktop accepts (its slicer formatting schema); an unknown value is shown as
# another period ('CalendarMonths' appeared as calendar years).
RELATIVE_RANGES = {"Last", "Next", "This"}
RELATIVE_PERIODS = {
    "None",
    "Days",
    "Weeks",
    "Calendar Weeks",
    "Months",
    "Calendar Months",
    "Years",
    "Calendar Years",
}


def literal(properties: dict, name: str) -> str:
    return properties[name]["expr"]["Literal"]["Value"].strip("'")


def test_period_slicers_default_to_the_last_complete_month():
    found = []
    for v in visuals():
        data = v.data["visual"].get("objects", {}).get("data", [{}])[0].get("properties", {})
        if v.data["visual"]["visualType"] != "slicer" or literal(data, "mode") != "Relative":
            continue
        found.append(v.folder)
        assert literal(data, "relativeRange") in RELATIVE_RANGES, v.page
        assert literal(data, "relativePeriod") in RELATIVE_PERIODS, v.page
        assert v.folder == "period_slicer", v.page
        assert (
            literal(data, "relativeRange"),
            literal(data, "relativeDuration"),
            literal(data, "relativePeriod"),
        ) == (
            "Last",
            "1D",
            "Calendar Months",
        ), v.page
        saved = v.data["visual"]["objects"]["general"][0]["properties"]["filter"]["filter"]
        between = saved["Where"][0]["Condition"]["Between"]
        for bound in ("LowerBound", "UpperBound"):  # the previous calendar month, both ends
            span = between[bound]["DateSpan"]
            assert span["TimeUnit"] == 2 and span["Expression"]["DateAdd"]["Amount"] == -1, v.page
    assert len(found) == 5  # every page with a period slicer


def reading_order(positions: dict[str, dict]) -> list[str]:
    """Rows from the top (a row takes every visual within 40 px of its top one), left to right."""
    rest = sorted(positions, key=lambda n: (positions[n]["y"], positions[n]["x"]))
    order: list[str] = []
    while rest:
        top = positions[rest[0]]["y"]
        row = [n for n in rest if positions[n]["y"] - top <= 40]
        order += sorted(row, key=lambda n: positions[n]["x"])
        rest = [n for n in rest if n not in row]
    return order


def test_tab_order_follows_the_reading_order():
    # Power BI Desktop tabs from the highest tabOrder down (checked in its Selection pane),
    # so the first visual in reading order has the highest number.
    wrong = []
    for report in REPORTS:
        for page in pages(report):
            positions = {
                v.folder: v.data["position"] for v in visuals(report) if v.page == page.parent.name
            }
            tabbing = sorted(positions, key=lambda n: -positions[n]["tabOrder"])
            if tabbing != reading_order(positions):
                wrong.append(f"{report}/{page.parent.name}: {tabbing}")
    assert wrong == []


def test_drillthrough_pages_show_what_they_were_opened_for():
    # A viewer who arrives by drillthrough sees which market or title the page is about.
    checked, missing = 0, []
    for report in REPORTS:
        for page in pages(report):
            binding = load(page).get("pageBinding", {})
            if binding.get("type") != "Drillthrough":
                continue
            shown = {
                (entity, prop)
                for v in visuals(report)
                if v.page == page.parent.name
                for _, entity, prop in field_refs(v.data["visual"].get("query", {}))
            }
            for parameter in binding["parameters"]:
                column = parameter["fieldExpr"]["Column"]
                field = (column["Expression"]["SourceRef"]["Entity"], column["Property"])
                checked += 1
                if field not in shown:
                    missing.append(f"{report}/{page.parent.name}: {field}")
    assert missing == []
    assert checked == 2  # Market Deep Dive, Title Detail


# ---------------------------------------------------------------- theme


def theme(report: str) -> dict:
    return load(POWERBI / report / THEME)


def luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    high, low = sorted([luminance(a), luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_reports_use_the_same_registered_theme():
    copies = {(POWERBI / report / THEME).read_bytes() for report in REPORTS}
    assert len(copies) == 1
    for report in REPORTS:
        data = load(POWERBI / report / "definition" / "report.json")
        assert data["themeCollection"]["customTheme"]["name"] == "StreamPulse.json"
        packages = {p["name"]: p for p in data["resourcePackages"]}
        assert [i["path"] for i in packages["RegisteredResources"]["items"]] == ["StreamPulse.json"]


def test_theme_colours_meet_the_contrast_targets():
    data = theme(CONTENT_REPORT)
    surface = data["background"]
    # WCAG 2.1: 3:1 for chart marks (1.4.11), 4.5:1 for text (1.4.3) on the visual and the canvas.
    marks = [*data["dataColors"], data["good"], data["bad"], data["neutral"]]
    assert {
        colour: round(contrast(colour, surface), 2)
        for colour in marks
        if contrast(colour, surface) < 3
    } == {}
    texts = [data["foreground"], data["foregroundNeutralSecondary"]] + [
        c["color"] for c in data["textClasses"].values()
    ]
    for background in (surface, data["backgroundLight"]):
        assert min(contrast(text, background) for text in texts) >= 4.5, background
    # Matrix values (foreground) sit on the conditional-formatting gradient in the heatmap.
    for cell in (data["minimum"], data["maximum"]):
        assert contrast(data["foreground"], cell) >= 4.5, cell
    assert len(data["dataColors"]) == len(set(data["dataColors"])) == 6


def test_visuals_use_no_colours_outside_the_theme():
    data = theme(CONTENT_REPORT)
    allowed = {
        data["minimum"].lower(),
        data["maximum"].lower(),
    }  # gradient ends, written by Desktop
    found = [
        f"{v.page}/{v.folder}: {colour}"
        for v in visuals()
        for colour in HEX.findall(json.dumps(v.data))
        if colour.lower() not in allowed
    ]
    assert found == []


DBT_MARTS = ROOT / "transform" / "dbt" / "models" / "marts" / "_marts__models.yml"
GENERATOR_CONFIG = ROOT / "data_generator" / "src" / "streampulse_generator" / "config.py"
LITERAL_VALUE = re.compile(r"\"Value\": \"'((?:[^']|'')*)'\"")


def accepted_values(column: str) -> set[str]:
    """The accepted_values test of a column in the dbt marts."""
    text = DBT_MARTS.read_text(encoding="utf-8")
    found = re.search(rf"- name: {column}\n(?:.*\n)*?\s+values: \[([^\]]*)\]", text)
    return set(re.findall(r"'([^']+)'", found.group(1)))


def series_values(visual: Visual, entity: str, prop: str) -> set[str]:
    """Every value that a series column can show in the visual."""
    if (entity, prop) == ("MRR Movements", "Movement Type"):
        return accepted_values("movement_type")
    if (entity, prop) == ("Plan", "Billing Period"):
        return accepted_values("billing_period")
    if (entity, prop) == ("Market", "Market"):
        config = GENERATOR_CONFIG.read_text(encoding="utf-8")
        markets = config.split("DEFAULT_MARKETS = (", 1)[1].split("\n)\n", 1)[0]
        return set(re.findall(r'^        name="([^"]+)",$', markets, re.MULTILINE))
    if (entity, prop) == ("Time Intelligence", "Time Calculation"):  # the items it filters to
        filters = visual.data.get("filterConfig", {}).get("filters", [])
        return {
            value
            for f in filters
            if f["field"].get("Column", {}).get("Property") == prop
            for value in LITERAL_VALUE.findall(json.dumps(f["filter"]))
        }
    raise AssertionError(f"{visual.page}/{visual.folder}: no list of values for {entity}[{prop}]")


def test_series_colours_are_fixed_in_theme_order():
    # Power BI gives series values their colours across the whole report, in the order a viewer
    # meets them, and past the theme's six colours it falls back to its default palette. So a
    # visual that splits by a column sets each value's colour as a theme colour reference
    # (ThemeDataColor; ColorId 2 is the first data colour), in the theme's order.
    data_colours = len(theme(CONTENT_REPORT)["dataColors"])
    checked, wrong = [], []
    for v in visuals():
        series = v.data["visual"].get("query", {}).get("queryState", {}).get("Series", {})
        if "fieldParameters" in series:  # follows a selector: accepted exception
            continue
        for projection in series.get("projections", []):
            column = projection["field"]["Column"]
            entity, prop = column["Expression"]["SourceRef"]["Entity"], column["Property"]
            values, colours = [], []
            for entry in v.data["visual"].get("objects", {}).get("dataPoint", []):
                comparison = entry["selector"]["data"][0]["scopeId"]["Comparison"]
                left = comparison["Left"]["Column"]
                assert (left["Expression"]["SourceRef"]["Entity"], left["Property"]) == (
                    entity,
                    prop,
                ), v.folder
                values.append(comparison["Right"]["Literal"]["Value"].strip("'"))
                fill = entry["properties"]["fill"]["solid"]["color"]["expr"]["ThemeDataColor"]
                colours.append((fill["ColorId"], fill["Percent"]))
            checked.append(v.folder)
            in_order = [(2 + i, 0) for i in range(len(values))]
            if (
                sorted(values) != sorted(series_values(v, entity, prop))
                or colours != in_order
                or len(values) > data_colours
            ):
                wrong.append(f"{v.page}/{v.folder}: {list(zip(values, colours, strict=True))}")
    assert wrong == []
    assert len(checked) == 5


# ---------------------------------------------------------------- business questions


def question_rows() -> dict[str, list[tuple[str, str]]]:
    rows = {}
    for line in QUESTIONS.read_text(encoding="utf-8").split("\n"):
        match = re.match(r"^\| ([A-Z]{2}-\d{2}) \|", line)
        if match:
            rows[match.group(1)] = re.findall(r"`([a-z0-9_]+)/([a-z0-9_]+)`", line)
    return rows


def test_every_business_question_names_a_visual_that_exists():
    rows = question_rows()
    assert len(rows) >= 30
    existing = {(v.page, v.folder) for v in visuals()}
    assert [qid for qid, refs in rows.items() if not refs] == []
    assert {
        f"{qid}: {p}/{v}" for qid, refs in rows.items() for p, v in refs if (p, v) not in existing
    } == set()


def test_every_data_visual_answers_a_question():
    used = {ref for refs in question_rows().values() for ref in refs}
    helpers = {"textbox", "slicer", "actionButton"}
    unused = [
        f"{v.page}/{v.folder}"
        for v in visuals()
        if v.data["visual"]["visualType"] not in helpers and (v.page, v.folder) not in used
    ]
    assert unused == []
