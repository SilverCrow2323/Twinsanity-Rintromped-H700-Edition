#!/usr/bin/env python3
"""Validate a Twinsanity host or physical-device evidence report without conflating them."""
from __future__ import annotations

import argparse
import json
import re
import stat
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath


RESULTS = {"passed", "failed", "blocked"}
TEST_CLASSES = {"automated_host", "physical_device"}
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
MAX_REPORT_BYTES = 256 * 1024
MAX_EVIDENCE_FILES = 128
MAX_EVIDENCE_PATH_BYTES = 240


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _has_symlink_component(path: Path) -> bool:
    absolute = path.absolute()
    return any(part.is_symlink() for part in reversed((absolute, *absolute.parents)))


def _non_empty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def validate_report(report_path: Path) -> list[str]:
    errors: list[str] = []
    if _has_symlink_component(report_path):
        return ["report path must not contain symlink components"]
    try:
        report_stat = report_path.lstat()
    except OSError as exc:
        return [f"cannot inspect evidence report: {exc}"]
    if not stat.S_ISREG(report_stat.st_mode):
        return ["evidence report must be a regular file"]
    if report_stat.st_size > MAX_REPORT_BYTES:
        return [f"evidence report exceeds {MAX_REPORT_BYTES}-byte limit"]
    try:
        with report_path.open("rb") as stream:
            payload = stream.read(MAX_REPORT_BYTES + 1)
    except OSError as exc:
        return [f"cannot read evidence report: {exc}"]
    if len(payload) > MAX_REPORT_BYTES:
        return [f"evidence report exceeds {MAX_REPORT_BYTES}-byte limit"]
    try:
        data = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_json_object)
    except (UnicodeError, ValueError) as exc:
        return [f"cannot decode evidence report: {exc}"]
    if not isinstance(data, dict):
        return ["report root must be an object"]

    if type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    test_class = data.get("test_class")
    if not isinstance(test_class, str) or test_class not in TEST_CLASSES:
        errors.append("test_class must be automated_host or physical_device")
    result = data.get("result")
    if not isinstance(result, str) or result not in RESULTS:
        errors.append("result must be passed, failed or blocked")
    if not _non_empty_text(data.get("target")):
        errors.append("target must be a non-empty string")
    commit = data.get("commit")
    if not isinstance(commit, str) or not COMMIT_RE.fullmatch(commit):
        errors.append("commit must be a full 40-character lowercase Git SHA")
    tested_at = data.get("tested_at_utc")
    if not _non_empty_text(tested_at):
        errors.append("tested_at_utc must be an ISO-8601 timestamp")
    else:
        try:
            parsed = datetime.fromisoformat(tested_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("timezone missing")
            if parsed.utcoffset() != timedelta(0):
                raise ValueError("timestamp is not UTC")
        except ValueError as exc:
            if str(exc) == "timestamp is not UTC":
                errors.append("tested_at_utc must be UTC (use Z or a +00:00 offset)")
            else:
                errors.append("tested_at_utc must include a valid UTC offset or Z suffix")

    tests = data.get("tests")
    test_results = []
    if not isinstance(tests, list) or not tests:
        errors.append("tests must be a non-empty array")
    else:
        seen = set()
        for index, item in enumerate(tests):
            if not isinstance(item, dict):
                errors.append(f"tests[{index}] must be an object")
                continue
            test_id = item.get("id")
            if not _non_empty_text(test_id):
                errors.append(f"tests[{index}].id must be a non-empty string")
            elif test_id in seen:
                errors.append(f"tests[{index}].id is duplicated: {test_id}")
            else:
                seen.add(test_id)
            item_result = item.get("result")
            if not isinstance(item_result, str) or item_result not in RESULTS:
                errors.append(f"tests[{index}].result must be passed, failed or blocked")
            else:
                test_results.append(item_result)

    if result == "passed" and any(item != "passed" for item in test_results):
        errors.append("overall passed result cannot contain failed or blocked tests")
    elif result == "failed" and "failed" not in test_results:
        errors.append("overall failed result requires at least one failed test")
    elif result == "blocked" and "blocked" not in test_results:
        errors.append("overall blocked result requires at least one blocked test")

    evidence = data.get("evidence", [])
    if not isinstance(evidence, list):
        errors.append("evidence must be an array")
        evidence = []
    elif len(evidence) > MAX_EVIDENCE_FILES:
        errors.append(f"evidence exceeds {MAX_EVIDENCE_FILES} files")
    if test_class == "automated_host":
        if not _non_empty_text(data.get("runner")):
            errors.append("automated_host reports must identify the runner")
        if data.get("device_model") or data.get("firmware") or data.get("os_build"):
            errors.append("automated_host reports must not claim physical-device identity")
    elif test_class == "physical_device":
        for field in ("device_model", "firmware", "os_build"):
            if not _non_empty_text(data.get(field)):
                errors.append(f"physical_device reports must identify {field}")
        if result == "passed" and not evidence:
            errors.append("a passed physical_device report requires evidence files")

    root = report_path.parent.absolute()
    for index, relative in enumerate(evidence):
        if not isinstance(relative, str) or not relative or "\\" in relative:
            errors.append(f"evidence[{index}] must be a safe relative path")
            continue
        try:
            path_bytes = len(relative.encode("utf-8"))
        except UnicodeEncodeError:
            errors.append(f"evidence[{index}] must be valid UTF-8")
            continue
        if path_bytes > MAX_EVIDENCE_PATH_BYTES:
            errors.append(f"evidence[{index}] exceeds the {MAX_EVIDENCE_PATH_BYTES}-byte path limit")
            continue
        rel = PurePosixPath(relative)
        if rel.is_absolute() or any(part in {"", ".", ".."} for part in relative.split("/")):
            errors.append(f"evidence[{index}] escapes or ambiguously names the report directory")
            continue
        candidate = root.joinpath(*rel.parts)
        if _has_symlink_component(candidate):
            errors.append(f"evidence[{index}] must not traverse symlink components")
            continue
        if not candidate.is_file():
            errors.append(f"evidence[{index}] is missing or not a regular file")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="JSON evidence report")
    args = parser.parse_args(argv)
    errors = validate_report(args.report)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK: {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
