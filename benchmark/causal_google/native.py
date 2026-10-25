"""Exact prior native parser; only the declared curve schedule is newly supplied."""
import csv
import io
import math
import re
from pathlib import Path
import importlib.util
LIBRARY = Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/current_complexity/analyze_complexity.py')
spec = importlib.util.spec_from_file_location('causal_google_library_schema', LIBRARY)
library = importlib.util.module_from_spec(spec)
spec.loader.exec_module(library)
require, parse_json = library.require, library.parse_json
FIELDS, TEXT_FIELDS, SPEC_FIELDS, CERT_FIELDS = library.FIELDS, library.TEXT_FIELDS, library.SPEC_FIELDS, library.CERT_FIELDS
SIZES = library.SIZES

def schedule():
    return [dict(family=f, algorithm='kkt', graph_seed=g, sampling_seed=3001, size_order=o)
            for f in ('leaf_hierarchy4','leaf_shuffled4','gnm_random')
            for g in (19000013,19000043) for o in ('ascending','descending')]

def sizes_for(spec):
    return SIZES if spec["size_order"] == "ascending" else SIZES[::-1]

def integer(value, name, maximum=(1 << 64) - 1):
    require(type(value) is int and 0 <= value <= maximum, "invalid integer: " + name)
    return value

def clock_flags(row, previous):
    wall, cpu = row["elapsed_ns"], row["process_cpu_elapsed_ns"]
    utc = row["utc_end_ns"] - row["utc_start_ns"]
    threshold = max(2_000_000_000, cpu)
    flags = []
    if utc < 0:
        flags.append("realtime_reversed_within_call")
    if previous is not None and row["utc_start_ns"] < previous["utc_end_ns"]:
        flags.append("realtime_reversed_between_calls")
    if 4 * (wall - cpu) > threshold:
        flags.append("steady_exceeds_process_cpu")
    if 4 * (cpu - wall) > threshold:
        flags.append("process_cpu_exceeds_steady")
    if 4 * abs(utc - wall) > threshold:
        flags.append("utc_steady_duration_disagreement")
    return flags

def validate_native(text, log, spec):
    require(spec in schedule() and set(spec) == set(SPEC_FIELDS), "undeclared curve specification")
    require(all(type(spec[key]) is (int if key.endswith("_seed") else str) for key in SPEC_FIELDS), "curve specification type mismatch")
    reader = csv.DictReader(io.StringIO(text))
    require(tuple(reader.fieldnames or ()) == FIELDS, "native CSV header mismatch")
    raw = list(reader)
    require(len(raw) == 99, "native curve must contain 99 rows")
    expected = [(n, invocation, phase, iteration) for n in sizes_for(spec)
                for invocation in range(3) for phase, iteration in (("warmup", 0), ("timed", 0), ("timed", 1))]
    rows, flags, fingerprints = [], [], {}
    previous = None
    for index, (source, identity) in enumerate(zip(raw, expected)):
        require(set(source) == set(FIELDS) and None not in source.values(), "malformed CSV row")
        row = {}
        for key, value in source.items():
            if key in TEXT_FIELDS:
                row[key] = value
            else:
                require(isinstance(value, str) and re.fullmatch(r"0|[1-9][0-9]*", value), "noncanonical integer: " + key)
                row[key] = integer(int(value), key, (1 << 63) - 1 if key.endswith("_ns") else (1 << 64) - 1)
        require(all(row[key] == value for key, value in spec.items()), "native curve identity mismatch")
        require((row["n"], row["invocation"], row["phase"], row["iteration"]) == identity, "native ordered call identity mismatch")
        n = row["n"]
        require(row["m"] == n * (16 if spec["family"] == "gnm_random" else 32), "native edge count mismatch")
        require(row["N"] == n + row["m"], "complexity N must be n+m")
        require(row["validation"] == "pass", "native validation failed")
        require(row["elapsed_ns"] > 0 and row["process_cpu_elapsed_ns"] > 0, "nonpositive native duration")
        require(row["utc_start_ns"] > 0 and row["utc_end_ns"] > 0, "invalid UTC endpoint")
        require(row["process_cpu_end_ns"] - row["process_cpu_start_ns"] == row["process_cpu_elapsed_ns"], "CPU endpoint mismatch")
        require(previous is None or row["process_cpu_start_ns"] >= previous["process_cpu_end_ns"], "overlapping/reversed process CPU calls")
        fingerprint = (row["input_fingerprint"], row["topology_fingerprint"])
        require(n not in fingerprints or fingerprints[n] == fingerprint, "fingerprint changed within curve")
        fingerprints[n] = fingerprint
        for flag in clock_flags(row, previous):
            flags.append(dict(spec, row_index=index, n=n, invocation=row["invocation"], phase=row["phase"], iteration=row["iteration"], flag=flag))
        previous = row
        rows.append(row)
    certificates = []
    prefix = "complexity_certificate_v1 "
    for line in log.splitlines():
        if "complexity_certificate" in line:
            require(line.startswith(prefix), "malformed certificate marker")
            certificates.append(parse_json(line[len(prefix):]))
    require(len(certificates) == 33, "certificate count mismatch")
    for cert, row in zip(certificates, rows[::3]):
        require(type(cert) is dict and set(cert) == set(CERT_FIELDS), "certificate field mismatch")
        for key in CERT_FIELDS:
            require(type(cert[key]) is type(row[key]) and cert[key] == row[key], "certificate identity/value mismatch: " + key)
    return rows, flags

