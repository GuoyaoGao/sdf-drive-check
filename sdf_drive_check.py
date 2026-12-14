"""Inspect Gazebo Sim DiffDrive plugins in a local SDF file."""

import argparse
from difflib import get_close_matches
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


DRIVER = "gz::sim::systems::DiffDrive"


def models(root):
    """Walk model scopes without treating plugin XML or saved state as models."""
    if root.tag == "model":
        yield root
    for child in root:
        if child.tag in {"world", "model"}:
            yield from models(child)


def check_driver(model, plugin):
    name = model.get("name", "").strip()
    issues = []
    if not name:
        issues.append("Missing model name")

    topic = plugin.findtext("topic")
    if topic is None:
        topic = f"/model/{name}/cmd_vel" if name else ""
    elif not topic.strip():
        issues.append("Empty <topic> override")

    joints = {j.get("name", "").strip() for j in model.findall("joint")} - {""}
    seen = set()
    for tag in ("left_joint", "right_joint"):
        refs = plugin.findall(tag)
        if not refs:
            issues.append(f"Missing <{tag}>")
        for ref in refs:
            joint = (ref.text or "").strip()
            if not joint:
                issues.append(f"Empty <{tag}>")
                continue
            if joint in seen:
                issues.append(f"Wheel joint {joint!r} is used more than once")
            seen.add(joint)
            if joint not in joints:
                near = get_close_matches(joint, sorted(joints), n=1, cutoff=0.7)
                hint = f" (did you mean {near[0]!r}?)" if near else ""
                issues.append(f"<{tag}> {joint!r} not found in this model{hint}")

    for tag in ("wheel_radius", "wheel_separation"):
        value = plugin.findtext(tag)
        if value is None:
            continue
        try:
            number = float(value)
        except ValueError:
            number = math.nan
        if not math.isfinite(number) or number <= 0:
            issues.append(f"<{tag}> must be a positive finite number")
    return topic.strip(), issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Local SDF model or world")
    args = parser.parse_args(argv)
    try:
        root = ET.parse(args.file).getroot()
    except (ET.ParseError, OSError, LookupError, ValueError) as error:
        print(f"Cannot read SDF: {error}", file=sys.stderr)
        return 2
    if root.tag not in {"sdf", "world", "model"}:
        print(f"Unexpected root <{root.tag}>", file=sys.stderr)
        return 2

    if root.find(".//include") is not None:
        print("Includes are not expanded. Check the resolved model too.", file=sys.stderr)

    count = 0
    failed = False
    for model in models(root):
        for plugin in model.findall("plugin"):
            if plugin.get("name") != DRIVER:
                continue
            count += 1
            topic, issues = check_driver(model, plugin)
            label = model.get("name") or "unnamed"
            print(f"[{label}] {topic or '(unknown topic)'}")
            for issue in issues:
                print(f"  - {issue}")
            failed = failed or bool(issues)
    if not count:
        print(f"No inline {DRIVER} plugin found.", file=sys.stderr)
        return 1
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
