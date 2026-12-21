"""Re-read every display value in claims.json from its source and check that each one appears in CLAIMS.md.

Exit 1 on any mismatch. Run from anywhere: python3 findings/check_claims.py
"""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve(ref):
    path, _, ptr = ref.partition("#")
    full = os.path.join(PKG, path)
    if not ptr:
        return open(full, encoding="utf-8").read()
    node = json.load(open(full))
    for part in ptr.strip("/").split("/"):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def recompute(check):
    src = resolve(check["from"])
    if "contains" in check:
        return check["value"] if check["contains"] in (src if isinstance(src, str) else json.dumps(src)) else None
    rule = check.get("rule")
    if rule == "sign_flips":
        pairs = src["0"]["pairs"]
        return str(sum((pairs[k]["gap"] > 0) != (src["1"]["pairs"][k]["gap"] > 0) for k in pairs))
    if rule == "count_keys":
        return str(len(src))
    if rule == "count_ok":
        return str(sum(c["ok"] for c in src)) if all(c["ok"] for c in src) else None
    if rule == "count_rejected":
        return str(sum(t["rejected"] for t in src)) if all(t["rejected"] for t in src) else None
    if rule == "points_inside_10_margin":
        return f"{(0.10 - float(src)) * 100:.1f}"
    if rule == "sim_hi_over_0.1":
        return str(sum(v["sim_hi"] > 0.10 for v in src.values()))
    value = float(src) * check["scale"]
    digits = check["digits"]
    return f"{value:,.{digits}f}" if digits == 0 and abs(value) >= 1000 else f"{value:.{digits}f}"


def main():
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    claims_md = open(os.path.join(PKG, "CLAIMS.md"), encoding="utf-8").read()
    bad, n = [], 0
    for c in claims:
        if c["display_values"] != [k["value"] for k in c["checks"]]:
            bad.append(f"{c['id']}: display_values differ from checks")
        if c["text"] not in claims_md:
            bad.append(f"{c['id']}: text not found verbatim in CLAIMS.md")
        for k in c["checks"]:
            n += 1
            got = recompute(k)
            if got != k["value"]:
                bad.append(f"{c['id']}: {k['value']} from {k['from']} recomputes as {got}")
            if k["value"].lstrip("-") not in c["text"]:
                bad.append(f"{c['id']}: {k['value']} is not in the claim text")
    print(f"{len(claims)} claims, {n} values checked, {len(bad)} problems")
    for b in bad:
        print("  " + b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
