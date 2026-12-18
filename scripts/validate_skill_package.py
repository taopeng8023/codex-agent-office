#!/usr/bin/env python3
"""Validate a skill package without third-party runtime dependencies.

The checks are intentionally small and deterministic. They cover the package
properties that are easy to regress when a skill is edited or exported.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

FRONTMATTER_RE = re.compile(r"\A---\n(?P<body>.*?)\n---(?:\n|\Z)", re.DOTALL)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
SECRET_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{20,})"
)
PUBLIC_PATH_RE = re.compile(
    r"(?:/Users/|/private/|/home/|(?<![A-Za-z0-9])[A-Za-z]:[\\/])"
)


def parse_frontmatter(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError("missing YAML frontmatter")
    values: dict[str, str] = {}
    for line in match.group("body").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, value = line.partition(":")
        if separator and key.strip() in {"name", "description"}:
            values[key.strip()] = value.strip().strip("'\"")
    return values, text[match.end() :]


def slug(value: str) -> str:
    value = re.sub(r"[`*_~]", "", value.strip().lower())
    value = re.sub(r"[^\w\-\u0080-\uffff ]+", "", value)
    return re.sub(r"\s+", "-", value).strip("-")


def headings(path: Path) -> set[str]:
    result: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HEADING_RE.match(line)
        if match:
            result.add(slug(match.group(1)))
    return result


def check_eval_cases(root: Path) -> list[str]:
    path = root / "evals" / "evals.json"
    if not path.exists():
        return []
    errors: list[str] = []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{path}: invalid JSON ({exc})"]
    cases = payload.get("cases") if isinstance(payload, dict) else None
    if not isinstance(cases, list) or not cases:
        return [f"{path}: cases must be a non-empty array"]
    seen: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            errors.append(f"{path}: case {index} must be an object")
            continue
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip():
            errors.append(f"{path}: case {index} has no id")
        elif case_id in seen:
            errors.append(f"{path}: duplicate case id {case_id}")
        else:
            seen.add(case_id)
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            errors.append(f"{path}: case {index} has no prompt")
        if not isinstance(case.get("should_trigger"), bool):
            errors.append(f"{path}: case {index} should_trigger must be boolean")

    behavior_cases = payload.get("behavior_cases", [])
    if not isinstance(behavior_cases, list):
        errors.append(f"{path}: behavior_cases must be an array when present")
        return errors
    behavior_ids: set[str] = set()
    for index, case in enumerate(behavior_cases):
        if not isinstance(case, dict):
            errors.append(f"{path}: behavior case {index} must be an object")
            continue
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip():
            errors.append(f"{path}: behavior case {index} has no id")
        elif case_id in behavior_ids:
            errors.append(f"{path}: duplicate behavior case id {case_id}")
        else:
            behavior_ids.add(case_id)
        if not isinstance(case.get("scenario"), str) or not case["scenario"].strip():
            errors.append(f"{path}: behavior case {index} has no scenario")
        if case.get("expected_decision") not in {"pass", "revise", "incomplete", "blocked"}:
            errors.append(f"{path}: behavior case {index} has invalid expected_decision")
        evidence = case.get("required_evidence")
        if not isinstance(evidence, list) or not evidence or not all(
            isinstance(item, str) and item.strip() for item in evidence
        ):
            errors.append(f"{path}: behavior case {index} requires non-empty required_evidence")
    return errors


def check_links(root: Path) -> list[str]:
    errors: list[str] = []
    for source in sorted(root.rglob("*.md")):
        text = source.read_text(encoding="utf-8")
        for raw_target in LINK_RE.findall(text):
            target = raw_target.strip().strip("<>")
            if target.startswith(("http://", "https://", "mailto:", "#")):
                if target.startswith("#") and slug(target[1:]) not in headings(source):
                    errors.append(f"{source}: missing heading anchor {target}")
                continue
            target_path, _, anchor = target.partition("#")
            destination = (source.parent / unquote(target_path)).resolve()
            try:
                destination.relative_to(root.resolve())
            except ValueError:
                errors.append(f"{source}: link escapes package {target}")
                continue
            if not destination.exists():
                errors.append(f"{source}: missing link target {target}")
            elif anchor and slug(anchor) not in headings(destination):
                errors.append(f"{source}: missing heading anchor {target}")
    return errors


def check_files(root: Path, public: bool, expected_name: str | None = None) -> list[str]:
    errors: list[str] = []
    skill = root / "SKILL.md"
    if not skill.exists():
        return [f"{root}: SKILL.md is missing"]

    try:
        frontmatter, _ = parse_frontmatter(skill)
    except (OSError, ValueError) as exc:
        return [f"{skill}: {exc}"]

    expected_name = expected_name or root.name
    if frontmatter.get("name") != expected_name:
        errors.append(
            f"{skill}: name {frontmatter.get('name')!r} does not match {expected_name!r}"
        )
    if not frontmatter.get("description"):
        errors.append(f"{skill}: description is missing")

    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append(f"{path}: symlinks are not allowed in an exported package")
            continue
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if SECRET_RE.search(text):
            errors.append(f"{path}: secret-shaped value found")
        # The validator contains the patterns it scans for. Keep that source
        # file inspectable without treating its own rule strings as a finding.
        if path.name == "validate_skill_package.py" and path.parent.name == "scripts":
            continue
        if public and PUBLIC_PATH_RE.search(text):
            errors.append(f"{path}: internal path or private environment marker found")
    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", type=Path, help="skill package directory")
    parser.add_argument(
        "--public",
        action="store_true",
        help="apply the public-export scan for local paths and internal markers",
    )
    parser.add_argument(
        "--package-name",
        default=None,
        help="expected frontmatter name when the directory is an export wrapper",
    )
    args = parser.parse_args(argv)
    root = args.skill.resolve()
    errors = check_files(root, args.public, args.package_name) + check_eval_cases(root) + check_links(root)
    if errors:
        print("FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"PASSED {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
