#!/usr/bin/env python3
"""Refresh the Chesterfield County housing data behind /chesterfield/homes/.

Runs weekly in GitHub Actions (.github/workflows/chesterfield-data.yml) and by hand:
    python3 scripts/chesterfield-data/refresh.py

Standard library only. No API keys. Three public sources:
  1. Census Building Permits Survey, monthly county files (www2.census.gov/econ/bps/County/)
  2. Chesterfield County GIS, Planning_ProdA SubdivisionCases (18) and SitePlanCases (16)
  3. Census ACS 1-year table-based summary files (www2.census.gov/programs-surveys/acs/summary_file/)

Writes JSON to _data/chesterfield/. Adds a dated line to changes.json only when a
number really changed. Checks the data before writing; a failed check stops the run
so a bad pull never reaches the site.
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "_data", "chesterfield")
UA = {"User-Agent": "humaine-studio-data-refresh/1.0"}
TODAY = dt.date.today()

BPS = "https://www2.census.gov/econ/bps/County/co{yy:02d}{mm:02d}c.txt"
GIS = "https://services3.arcgis.com/TsynfzBSE6sXfoLq/arcgis/rest/services/Planning_ProdA/FeatureServer"
ACS = ("https://www2.census.gov/programs-surveys/acs/summary_file/{y}/table-based-SF/"
       "data/1YRData/acsdt1y{y}-{t}.dat")
GEOS = {"0500000US51041": "Chesterfield County", "0400000US51": "Virginia"}
FIRST_PERMIT_MONTH = (2015, 1)
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:  # network blips
            err = e
        import time
        time.sleep(2 ** i)
    raise RuntimeError(f"failed after {tries} tries: {url}: {err}")


def load(name, default):
    p = os.path.join(OUT, name)
    return json.load(open(p)) if os.path.exists(p) else default


def save(name, obj):
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(obj, f, indent=1, sort_keys=False)
        f.write("\n")


def month_name(key):
    y, m = key.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


# 1. Building permits ---------------------------------------------------------
def refresh_permits(old):
    """Homes permitted per month in Chesterfield (FIPS 51-041), by building size.

    Re-reads the last 24 months each run (the Census revises recent months) and keeps
    older months from the saved file.
    """
    have = {r["month"]: r for r in old.get("months", [])}
    y, m = FIRST_PERMIT_MONTH
    keys = []
    while (y, m) <= (TODAY.year, TODAY.month):
        keys.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    recent = set(keys[-24:])
    for y, m in keys:
        key = f"{y}-{m:02d}"
        if key in have and (y, m) not in recent:
            continue
        txt = get(BPS.format(yy=y % 100, mm=m))
        if txt is None:
            continue  # month not published yet
        for line in txt.splitlines():
            c = line.split(",")
            if len(c) > 18 and c[1] == "51" and c[2] == "041":
                one, two, three4, five = int(c[7]), int(c[10]), int(c[13]), int(c[16])
                have[key] = {"month": key, "single_family": one, "two_to_four": two + three4,
                             "five_plus": five, "total": one + two + three4 + five}
    months = sorted(have.values(), key=lambda r: r["month"])
    by_year = {}
    for r in months:
        yr = r["month"][:4]
        a = by_year.setdefault(yr, {"year": int(yr), "single_family": 0, "two_to_four": 0,
                                     "five_plus": 0, "total": 0, "months": 0})
        for k in ("single_family", "two_to_four", "five_plus", "total"):
            a[k] += r[k]
        a["months"] += 1
    return {"months": months, "years": sorted(by_year.values(), key=lambda r: r["year"])}


# 2. Home plans approved by the county ----------------------------------------
HOME_SUBDIV = {"SingleFamily": "Single-family", "Townhouse": "Townhouse"}
HOME_SITE = {"Multifamily": "Apartments", "Multi-Family": "Apartments",
             "Mixeduse": "Mixed use", "Mixed Use": "Mixed use", "Condominum": "Condos"}
STAGES = {"TS": "Preliminary plat", "CP": "Construction plan"}


def gis_query(layer, where, fields):
    feats, off = [], 0
    while True:
        q = urllib.parse.urlencode({"where": where, "outFields": fields, "returnGeometry": "false",
                                    "orderByFields": "OBJECTID", "resultOffset": off,
                                    "resultRecordCount": 2000, "f": "json"})
        d = json.loads(get(f"{GIS}/{layer}/query?{q}"))
        if "error" in d:
            raise RuntimeError(f"GIS layer {layer}: {d['error']}")
        fs = d.get("features", [])
        feats += [f["attributes"] for f in fs]
        if not fs or not d.get("exceededTransferLimit"):
            return feats
        off += len(fs)


def day(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date().isoformat()


def refresh_plans():
    where = "Status='Approved' AND FinalDate >= DATE '2015-01-01'"
    cases = []
    for a in gis_query(18, where, "CaseNum,CaseName,SubdivCaseType,ProjectType,FinalDate"):
        if a["SubdivCaseType"] in STAGES and a["ProjectType"] in HOME_SUBDIV and a["FinalDate"]:
            cases.append({"case": a["CaseNum"], "name": (a["CaseName"] or "").strip().title(),
                          "stage": STAGES[a["SubdivCaseType"]], "kind": HOME_SUBDIV[a["ProjectType"]],
                          "approved": day(a["FinalDate"])})
    for a in gis_query(16, where, "CaseNum,CaseName,SitePlanCaseType,ProjectType,FinalDate"):
        if a["SitePlanCaseType"] == "PR" and a["ProjectType"] in HOME_SITE and a["FinalDate"]:
            cases.append({"case": a["CaseNum"], "name": (a["CaseName"] or "").strip().title(),
                          "stage": "Site plan", "kind": HOME_SITE[a["ProjectType"]],
                          "approved": day(a["FinalDate"])})
    cases.sort(key=lambda c: (c["approved"], c["case"]), reverse=True)
    years = {}
    for c in cases:
        y = years.setdefault(int(c["approved"][:4]), {"year": int(c["approved"][:4]),
                                                       "Preliminary plat": 0, "Construction plan": 0,
                                                       "Site plan": 0, "total": 0})
        y[c["stage"]] += 1
        y["total"] += 1
    return {"cases": cases, "years": sorted(years.values(), key=lambda r: r["year"])}


# 3. Census ACS 1-year ----------------------------------------------------------
def acs_table(y, t):
    txt = get(ACS.format(y=y, t=t))
    if not txt:
        return None
    lines = txt.splitlines()
    hdr = lines[0].split("|")
    out = {}
    for ln in lines[1:]:
        v = ln.split("|")
        if v[0] in GEOS:
            out[GEOS[v[0]]] = dict(zip(hdr, v))
    return out


def num(d, k):
    try:
        x = float(d[k])
        return None if x < 0 else x  # Census uses negative codes for "not available"
    except (KeyError, ValueError, TypeError):
        return None


def acs_year(y):
    t = {n: acs_table(y, n) for n in ("b11001", "b25010", "b09021")}
    if any(v is None for v in t.values()):
        return None
    rows = []
    for g in GEOS.values():
        hh, pph, ya = t["b11001"][g], t["b25010"][g], t["b09021"][g]
        c, cm, d, dm = (num(ya, "B09021_E012"), num(ya, "B09021_M012"),
                        num(ya, "B09021_E008"), num(ya, "B09021_M008"))
        share = share_m = None
        if None not in (c, cm, d, dm) and d:
            share = c / d
            v = cm ** 2 - share ** 2 * dm ** 2
            share_m = math.sqrt(v if v >= 0 else cm ** 2 + share ** 2 * dm ** 2) / d
        rows.append({"year": y, "geography": g,
                     "households": num(hh, "B11001_E001"), "households_moe": num(hh, "B11001_M001"),
                     "pph": num(pph, "B25010_E001"), "pph_moe": num(pph, "B25010_M001"),
                     "young_adults_at_home": round(share, 4) if share is not None else None,
                     "young_adults_at_home_moe": round(share_m, 4) if share_m is not None else None})
    return rows


def refresh_acs(old):
    rows = old.get("rows", [])
    years = {r["year"] for r in rows}
    latest = max(years) if years else 2020
    # Re-check the latest year we have plus the next two (releases come each September).
    for y in range(max(2021, latest), TODAY.year + 1):
        if y == 2020:
            continue  # no standard 2020 ACS 1-year release
        new = acs_year(y)
        if new:
            rows = [r for r in rows if r["year"] != y] + new
    rows.sort(key=lambda r: (r["geography"], r["year"]))
    return {"rows": rows}


# Checks ------------------------------------------------------------------------
def check(permits, plans, acs):
    problems = []
    if len(permits["months"]) < 100:
        problems.append(f"only {len(permits['months'])} permit months")
    for r in permits["months"]:
        if not 0 <= r["total"] <= 3000:
            problems.append(f"odd permit total {r}")
    if len(plans["cases"]) < 300:
        problems.append(f"only {len(plans['cases'])} approved home plans since 2015")
    for r in acs["rows"]:
        if r["pph"] is not None and not 2.0 <= r["pph"] <= 3.2:
            problems.append(f"odd persons per household {r}")
    if problems:
        sys.exit("Data checks failed, nothing written:\n  " + "\n  ".join(problems))


# Change log ----------------------------------------------------------------------
def changes(old_p, new_p, old_pl, new_pl, old_a, new_a):
    lines = []
    old_months = {r["month"]: r for r in old_p.get("months", [])}
    for r in new_p["months"]:
        if r["month"] not in old_months and old_months:
            lines.append(f"Census added {month_name(r['month'])}: {r['total']:,} homes permitted "
                         f"({r['single_family']:,} single-family, {r['five_plus']:,} in buildings of five or more).")
    old_cases = {c["case"] for c in old_pl.get("cases", [])}
    fresh = [c for c in new_pl["cases"] if c["case"] not in old_cases]
    if old_cases and fresh:
        names = ", ".join(f"{c['name']} ({c['stage'].lower()})" for c in fresh[:6])
        more = f" and {len(fresh) - 6} more" if len(fresh) > 6 else ""
        lines.append(f"County approved {len(fresh)} home plan{'s' if len(fresh) != 1 else ''}: {names}{more}.")
    old_years = {r["year"] for r in old_a.get("rows", [])}
    for y in sorted({r["year"] for r in new_a["rows"]} - old_years):
        if not old_years:
            break
        c = [r for r in new_a["rows"] if r["year"] == y and r["geography"] == "Chesterfield County"]
        p = [r for r in new_a["rows"] if r["year"] == y - 1 and r["geography"] == "Chesterfield County"]
        if c:
            c = c[0]
            moved = ""
            if p and c["pph"] and p[0]["pph"]:
                diff = c["pph"] - p[0]["pph"]
                band = math.hypot(c["pph_moe"] or 0, p[0]["pph_moe"] or 0)
                moved = (" That is a real change from last year." if abs(diff) > band
                         else " That is within the survey's margin of error, so treat it as no change.")
            lines.append(f"Census released {y} survey data: {c['households']:,.0f} households, "
                         f"{c['pph']:.2f} people per home.{moved}")
    return lines


def main():
    os.makedirs(OUT, exist_ok=True)
    old_p, old_pl, old_a = load("permits.json", {}), load("plans.json", {}), load("acs.json", {})
    permits, plans, acs = refresh_permits(old_p), refresh_plans(), refresh_acs(old_a)
    check(permits, plans, acs)
    log = load("changes.json", {"entries": []})
    new_lines = changes(old_p, permits, old_pl, plans, old_a, acs)
    if new_lines:
        log["entries"].insert(0, {"date": TODAY.isoformat(), "lines": new_lines})
    status = {
        "checked": TODAY.isoformat(),
        "latest_permit_month": permits["months"][-1]["month"],
        "latest_permit_month_name": month_name(permits["months"][-1]["month"]),
        "latest_plan_approved": plans["cases"][0]["approved"] if plans["cases"] else None,
        "latest_acs_year": max(r["year"] for r in acs["rows"]),
    }
    for name, obj in (("permits.json", permits), ("plans.json", plans), ("acs.json", acs),
                      ("changes.json", log), ("status.json", status)):
        save(name, obj)
    print(json.dumps(status), f"{len(new_lines)} change lines")


if __name__ == "__main__":
    main()
