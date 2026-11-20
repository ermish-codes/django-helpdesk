#!/usr/bin/env python3
"""
Test Data Generator for django-helpdesk REST API.
Reads constraints from OpenAPI specification and derives Equivalence Partitions (EP)
and Boundary Value Analysis (BVA) test datasets for priority, title, and status.
"""

import json
from pathlib import Path
import yaml


def load_openapi_constraints(openapi_file: Path) -> dict:
    with open(openapi_file, "r", encoding="utf-8") as f:
        spec = yaml.safe_load(f)
    properties = spec["components"]["schemas"]["Ticket"]["properties"]
    return {
        "priority": properties["priority"],
        "title": properties["title"],
        "status": properties["status"],
    }


def generate_priority_data(priority_schema: dict) -> dict:
    p_min = priority_schema["minimum"]
    p_max = priority_schema["maximum"]

    ep = {
        "valid_in_range": {
            "description": f"Valid integer between {p_min} and {p_max}",
            "sample": (p_min + p_max) // 2,
            "valid": True,
        },
        "invalid_below_min": {
            "description": f"Invalid integer strictly less than {p_min}",
            "sample": p_min - 1,
            "valid": False,
        },
        "invalid_above_max": {
            "description": f"Invalid integer strictly greater than {p_max}",
            "sample": p_max + 1,
            "valid": False,
        },
        "invalid_non_integer": {
            "description": "Invalid non-integer data type",
            "sample": "not-an-int",
            "valid": False,
        },
    }

    # 3-point boundary values around min and max:
    # just below min, at min, just above min, just below max, at max, just above max
    bva = [
        p_min - 1,
        p_min,
        p_min + 1,
        p_max - 1,
        p_max,
        p_max + 1,
    ]

    return {"ep": ep, "bva": bva}


def generate_title_data(title_schema: dict) -> dict:
    min_len = title_schema["minLength"]
    max_len = title_schema["maxLength"]

    ep = {
        "valid_length": {
            "description": f"Valid string with length between {min_len} and {max_len}",
            "sample": "A" * ((min_len + max_len) // 2),
            "valid": True,
        },
        "invalid_empty": {
            "description": f"Invalid string shorter than {min_len} characters",
            "sample": "",
            "valid": False,
        },
        "invalid_exceeds_max": {
            "description": f"Invalid string longer than {max_len} characters",
            "sample": "A" * (max_len + 1),
            "valid": False,
        },
        "invalid_non_string": {
            "description": "Invalid non-string data type",
            "sample": 12345,
            "valid": False,
        },
    }

    # 3-point boundary values:
    # empty (""), min length, just above min, just below max, max length, just above max
    bva = [
        "",
        "A" * min_len,
        "A" * (min_len + 1),
        "A" * (max_len - 1),
        "A" * max_len,
        "A" * (max_len + 1),
    ]

    return {"ep": ep, "bva": bva}


def generate_status_data(status_schema: dict) -> dict:
    enum_vals = sorted(status_schema["enum"])
    min_enum = min(enum_vals)
    max_enum = max(enum_vals)

    ep = {
        "valid_enum_values": {
            "description": f"Valid status choices in enum {enum_vals}",
            "sample": enum_vals[0],
            "valid": True,
        },
        "invalid_below_min_enum": {
            "description": f"Invalid integer strictly less than min enum {min_enum}",
            "sample": min_enum - 1,
            "valid": False,
        },
        "invalid_above_max_enum": {
            "description": f"Invalid integer strictly greater than max enum {max_enum}",
            "sample": max_enum + 1,
            "valid": False,
        },
        "invalid_non_integer": {
            "description": "Invalid non-integer status data type",
            "sample": "open",
            "valid": False,
        },
    }

    # 3-point boundary values around enum extremes:
    # just below min enum, min enum, max enum, just above max enum
    bva = [
        min_enum - 1,
        min_enum,
        max_enum,
        max_enum + 1,
    ]

    return {"ep": ep, "bva": bva}


def main():
    script_dir = Path(__file__).resolve().parent
    openapi_file = script_dir.parent / "openapi.yaml"
    output_file = script_dir / "generated_data.json"

    constraints = load_openapi_constraints(openapi_file)

    dataset = {
        "priority": generate_priority_data(constraints["priority"]),
        "title": generate_title_data(constraints["title"]),
        "status": generate_status_data(constraints["status"]),
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(dataset, f, indent=2)

    for field, data in dataset.items():
        ep_count = len(data["ep"])
        bva_count = len(data["bva"])
        print(f"Field '{field}': {ep_count} EP classes, {bva_count} BVA values")


if __name__ == "__main__":
    main()
