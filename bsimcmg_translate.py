#!/usr/bin/env python3

import sys
import re
from pathlib import Path

DROP_PARAMS = {
    "LEVEL", "VERSION", "LMIN", "LMAX", "NSEG", "COREMOD", "CAPMOD"
}

PARAM_RE = re.compile(r"([A-Za-z0-9_]+)\s*=\s*([^\s+]+)")

def extract_models(text):
    models = []
    current = []
    for line in text.splitlines():
        if line.lower().startswith(".model"):
            if current:
                models.append("\n".join(current))
            current = [line]
        elif current and (line.strip().startswith("+") or line.strip().startswith("*") or line.strip() == ""):
            current.append(line)
        elif current:
            models.append("\n".join(current))
            current = []
    if current:
        models.append("\n".join(current))
    return models

def parse_params(model_text):
    params = {}

    # Parse .model line
    first = model_text.splitlines()[0]
    for k, v in PARAM_RE.findall(first):
        params[k.upper()] = v

    # Parse continuation lines
    for line in model_text.splitlines()[1:]:
        if not line.lstrip().startswith("+"):
            continue
        for k, v in PARAM_RE.findall(line):
            params[k.upper()] = v

    return params

def detect_type(model_text, params):
    if re.search(r"\bpmos\b", model_text, re.I):
        return 0
    if re.search(r"\bnmos\b", model_text, re.I):
        return 1
    return int(params.get("TYPE", "1"))

def translate_model(model_text):
    params = parse_params(model_text)
    dev_type = detect_type(model_text, params)

    out = {}
    dropped = {}

    out["TYPE"] = dev_type

    for k, v in params.items():
        if k in DROP_PARAMS:
            dropped[k] = v
            continue
        out[k] = v

    return dev_type, out, dropped

def write_model(name, params, dropped):
    lines = [f".model {name} bsimcmg_va"]
    for k in sorted(params):
        lines.append(f"+ {k} = {params[k]}")
    if dropped:
        lines.append("*")
        lines.append("* Dropped HSPICE-only params:")
        for k in sorted(dropped):
            lines.append(f"*   {k} = {dropped[k]}")
    return "\n".join(lines)

def main():
    if len(sys.argv) != 2:
        print("usage: bsimcmg_translate.py <path-to-.lib-file>")
        sys.exit(1)

    lib_path = Path(sys.argv[1]).resolve()
    text = lib_path.read_text()

    nmos_models = []
    pmos_models = []

    for m in extract_models(text):
        if "level" not in m.lower() or "72" not in m:
            continue

        dev_type, params, dropped = translate_model(m)
        name = "nmos" if dev_type == 1 else "pmos"

        model_text = write_model(name, params, dropped)

        if dev_type == 1:
            nmos_models.append(model_text)
        else:
            pmos_models.append(model_text)

    if nmos_models:
        out = lib_path.with_suffix(".nmos")
        out.write_text("\n\n".join(nmos_models))
        print(f"wrote {out}")

    if pmos_models:
        out = lib_path.with_suffix(".pmos")
        out.write_text("\n\n".join(pmos_models))
        print(f"wrote {out}")

if __name__ == "__main__":
    main()