#!/usr/bin/env python3
"""Static checks for the Victoria 3 1.15 port. This does not run Victoria 3.

Usage: python3 tools/check_mod.py [--mod PATH] [--vanilla GAME_PATH] [--json]
The optional vanilla path adds exact relative-path/object collision reporting.
No files in either input tree are changed.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from paradox_script import Node, ParseError, object_key, read, walk


LOCALIZATION_LINE = re.compile(r'^\s*([^\s:#]+):\d*\s+"(?:\\.|[^"\\])*"\s*(?:#.*)?$')
EVENT_ID = re.compile(r"^[A-Za-z_][\w]*\.\d+$")
LEGACY_JE = {"complete", "on_complete", "fail", "on_fail", "invalid", "on_invalid", "on_timeout",
             "event_outcome_complete_desc", "event_outcome_complete_effect_desc",
             "event_outcome_fail_desc", "event_outcome_fail_effect_desc"}


def audit(mod: Path, vanilla: Path | None = None) -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []
    files: dict[str, list[Node]] = {}
    definitions: dict[str, dict[str, tuple[str, Node]]] = defaultdict(dict)
    loc: dict[str, dict[str, tuple[str, int]]] = defaultdict(dict)

    def issue(code: str, path: str, line: int, message: str, warning: bool = False) -> None:
        (warnings if warning else errors).append(dict(code=code, path=path, line=line, message=message))

    for base in (mod / "common", mod / "events"):
        for path in sorted(base.rglob("*.txt")):
            relative = path.relative_to(mod).as_posix()
            try:
                nodes = read(path)
            except (ParseError, UnicodeError) as exc:
                issue("SCRIPT_PARSE", relative, 0, str(exc))
                continue
            files[relative] = nodes
            category = "events" if relative.startswith("events/") else "/".join(relative.split("/")[:2])
            for node in nodes:
                if node.key is None or not node.is_block:
                    continue
                key = object_key(node.key)
                # History files merge containers such as GLOBAL/CHARACTERS; they are not databases.
                if category != "common/history" and key in definitions[category]:
                    issue("DUPLICATE_OBJECT", relative, node.line, f"{key} also defined in {definitions[category][key][0]}")
                definitions[category][key] = relative, node

    for path in sorted((mod / "localization").rglob("*.yml")):
        relative = path.relative_to(mod).as_posix()
        raw = path.read_bytes()
        if not raw.startswith(b"\xef\xbb\xbf"):
            issue("LOCALIZATION_BOM", relative, 1, "Expected UTF-8 BOM")
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeError as exc:
            issue("LOCALIZATION_ENCODING", relative, 0, str(exc))
            continue
        language = None
        for line_no, line in enumerate(text.splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            header = re.fullmatch(r"l_(\w+):\s*", line)
            if header:
                language = header.group(1)
                continue
            match = LOCALIZATION_LINE.fullmatch(line)
            if not match:
                issue("LOCALIZATION_SYNTAX", relative, line_no, "Expected key:version followed by one escaped, quoted string")
                continue
            if language is None:
                issue("LOCALIZATION_HEADER", relative, line_no, "Missing language header before entries")
                continue
            key = match.group(1)
            if key in loc[language]:
                issue("DUPLICATE_LOCALIZATION", relative, line_no, f"{key} also defined at {loc[language][key]}")
            loc[language][key] = relative, line_no

    try:
        metadata = json.loads((mod / ".metadata/metadata.json").read_text(encoding="utf-8-sig"))
        if metadata.get("supported_game_version") != "1.15.*":
            issue("METADATA_VERSION", ".metadata/metadata.json", 0, "Expected declared target 1.15.*")
        if not isinstance(metadata.get("id"), str):
            issue("METADATA_ID", ".metadata/metadata.json", 0, "Expected an ID string (the upstream beta uses an empty string)")
    except (OSError, ValueError) as exc:
        issue("METADATA", ".metadata/metadata.json", 0, str(exc))

    event_defs = definitions["events"]
    namespaces = {key.rsplit(".", 1)[0] for key in event_defs if EVENT_ID.fullmatch(key)}
    used_bars: set[str] = set()
    for relative, nodes in files.items():
        for node in walk(nodes):
            for expression in (node.key or "", node.scalar or ""):
                for bar_key in re.findall(r"scripted_bar_progress\(([^)]+)\)", expression):
                    used_bars.add(bar_key)
                    if bar_key not in definitions["common/scripted_progress_bars"]:
                        issue("MISSING_PROGRESS_BAR", relative, node.line, bar_key)
            if node.scalar and EVENT_ID.fullmatch(node.scalar):
                namespace = node.scalar.rsplit(".", 1)[0]
                if namespace in namespaces and node.scalar not in event_defs:
                    issue("MISSING_LOCAL_EVENT", relative, node.line, node.scalar)
            if node.key == "add_journal_entry" and node.get("type"):
                key = node.get("type")
                if key not in definitions["common/journal_entries"]:
                    issue("EXTERNAL_JE", relative, node.line, f"{key} needs vanilla/DLC verification", True)
            if node.key == "scripted_progress_bar" and node.scalar:
                used_bars.add(node.scalar)
                if node.scalar not in definitions["common/scripted_progress_bars"]:
                    issue("MISSING_PROGRESS_BAR", relative, node.line, node.scalar)
            if node.key == "scripted_button" and node.scalar not in definitions["common/scripted_buttons"]:
                issue("EXTERNAL_BUTTON", relative, node.line, str(node.scalar), True)
            if node.key == "add_progress" and node.get("name"):
                key = node.get("name")
                used_bars.add(key)
                if key not in definitions["common/scripted_progress_bars"]:
                    issue("MISSING_PROGRESS_BAR", relative, node.line, str(key))

    outcome_count = 0
    for key, (relative, entry) in definitions["common/journal_entries"].items():
        for field in entry.children:
            if field.key in LEGACY_JE:
                issue("LEGACY_JE_FIELD", relative, field.line, f"{key}: {field.key}")
        # Context is explicit or inherited from a locally resolved group. Never
        # infer it from a group name or from country-looking activation triggers.
        context_node = entry.first("context")
        group_key = entry.get("group")
        group_definition = definitions.get("common/journal_entry_groups", {}).get(group_key)
        context = (context_node.scalar if context_node is not None else
                   group_definition[1].get("context") if group_definition else None)
        outcomes = entry.all("outcome")
        outcome_count += len(outcomes)
        timeouts = 0
        invalids = 0
        for outcome in outcomes:
            effect = outcome.first("effect")
            # Immediate children only: nested selectors/saved scopes may change
            # the recipient. These warnings request source review, not a claim
            # that the engine rejects or fails to dispatch the event.
            if effect is not None and context in (None, "country"):
                for call in effect.all("trigger_event"):
                    event_id = call.get("id") if call.is_block else call.scalar
                    target = event_defs.get(event_id)
                    if target is None or target[1].get("type") != "state_event":
                        continue
                    if context == "country":
                        issue("JE_COUNTRY_STATE_EVENT_REVIEW", relative, call.line,
                              f"Source review: {key} directly calls {event_id} (state_event) from "
                              "resolved country context; verify recipient/type behavior in-game", True)
                    else:
                        issue("JE_EVENT_CONTEXT_REVIEW", relative, call.line,
                              f"Source review: {key} directly calls {event_id} (state_event), but "
                              f"journal/group context is unresolved locally (group={group_key!r}); "
                              "verify context before changing the call or event type", True)
            flag_node = outcome.first("flags")
            flags = {n.scalar for n in flag_node.children} if flag_node else set()
            timeouts += "timeout" in flags
            invalids += "invalid_outcome" in flags
            required = {"conclusion_desc"} | (set() if "hidden" in flags else {"header", "effect_header"})
            for field in required:
                if not outcome.get(field):
                    issue("OUTCOME_PRESENTATION", relative, outcome.line, f"{key}: missing {field}")
            if "timeout" in flags and outcome.first("trigger"):
                issue("OUTCOME_TIMEOUT_TRIGGER", relative, outcome.line, f"{key}: timeout must not have a trigger")
            if "timeout" not in flags and not outcome.first("trigger"):
                issue("OUTCOME_TRIGGER", relative, outcome.line, f"{key}: non-timeout requires trigger")
            if "invalid_outcome" in flags and "hidden" not in flags:
                issue("OUTCOME_INVALID_VISIBLE", relative, outcome.line, key)
            for field in ("conclusion_desc", "header", "effect_header"):
                value = outcome.get(field)
                if value and value.startswith("ttb_port_") and value not in loc["english"]:
                    issue("MISSING_PORT_LOCALIZATION", relative, outcome.line, value)
        has_timeout = entry.get("timeout") not in (None, "0")
        if (has_timeout and timeouts != 1) or (not has_timeout and timeouts):
            issue("OUTCOME_TIMEOUT_COUNT", relative, entry.line, f"{key}: timeout={entry.get('timeout')}, outcomes={timeouts}")
        if invalids > 1:
            issue("OUTCOME_INVALID_COUNT", relative, entry.line, key)

    for key, (relative, bar) in definitions["common/scripted_progress_bars"].items():
        for old in ("double_sided_bad", "double_sided_good", "double_sided"):
            if bar.first(old):
                issue("LEGACY_BAR_STYLE", relative, bar.line, key)

    for key, (relative, event) in event_defs.items():
        options = event.all("option")
        defaults = [option for option in options if option.get("default_option") == "yes"]
        if len(defaults) > 1:
            issue("MULTIPLE_EVENT_DEFAULTS", relative, event.line, key)
        for field in ("title", "desc", "flavor"):
            value = event.get(field)
            if value and value not in loc["english"]:
                issue("EXTERNAL_EVENT_LOCALIZATION", relative, event.line, f"{key}: {value}", True)
        for option in options:
            value = option.get("name")
            if value and value not in loc["english"]:
                issue("EXTERNAL_OPTION_LOCALIZATION", relative, option.line, f"{key}: {value}", True)

    collisions: dict = {"checked": False, "status": "not_run", "same_relative_path": [], "same_object_key": [], "parse_warnings": []}
    if vanilla is not None:
        if not (vanilla / "common").is_dir():
            issue("VANILLA_PATH", str(vanilla), 0, "Expected the game directory containing common/")
        else:
            collisions["checked"] = True
            collisions["status"] = "complete"
            collisions["same_relative_path"] = [p for p in files if (vanilla / p).is_file()]
            for category, entries in definitions.items():
                if category in ("common/history", "events"):
                    continue
                for path in sorted((vanilla / category).rglob("*.txt")):
                    try:
                        vanilla_nodes = read(path)
                    except (ParseError, UnicodeError) as exc:
                        collisions["parse_warnings"].append({"path": str(path), "error": str(exc)})
                        collisions["status"] = "partial"
                        issue("VANILLA_PARSE", str(path), 0, f"Collision inventory incomplete: {exc}", True)
                        continue
                    for node in vanilla_nodes:
                        if node.key and node.is_block and object_key(node.key) in entries:
                            key = object_key(node.key)
                            collisions["same_object_key"].append({"key": key, "mod": entries[key][0],
                                                                  "vanilla": path.relative_to(vanilla).as_posix()})

    return {
        "status": "fail" if errors else "pass",
        "scope": "Static source checks only; no engine execution, gameplay, scope or full vanilla/DLC validation.",
        "inventory": {"script_files": len(files), "journal_entries": len(definitions["common/journal_entries"]),
                      "outcomes": outcome_count, "events": len(event_defs),
                      "decisions": len(definitions["common/decisions"]),
                      "companies": len(definitions["common/company_types"]),
                      "character_templates": len(definitions["common/character_templates"]),
                      "progress_bars": len(definitions["common/scripted_progress_bars"]),
                      "localization_keys": {language: len(keys) for language, keys in sorted(loc.items())}},
        "errors": errors, "warnings": warnings, "vanilla_collisions": collisions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mod", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--vanilla", type=Path)
    parser.add_argument("--json", action="store_true", help="Write machine-readable results to stdout")
    args = parser.parse_args()
    result = audit(args.mod.resolve(), args.vanilla.resolve() if args.vanilla else None)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(result["scope"])
        print(json.dumps(result["inventory"], indent=2))
        for severity in ("errors", "warnings"):
            for item in result[severity]:
                print(f"{severity.upper()}: {item['path']}:{item['line']} [{item['code']}] {item['message']}")
        print(f"{result['status'].upper()}: {len(result['errors'])} error(s), {len(result['warnings'])} warning(s)")
        vanilla_status = result["vanilla_collisions"]["status"]
        print("Vanilla collision inventory: " + {
            "not_run": "NOT RUN",
            "complete": "completed; inspect --json for collision details",
            "partial": "PARTIAL — vanilla parse warnings prevented a complete inventory",
        }[vanilla_status])
    return bool(result["errors"])


if __name__ == "__main__":
    raise SystemExit(main())
