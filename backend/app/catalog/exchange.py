"""Bounded work exchange; reference UUIDs belong to the same catalog."""
import csv
import io
import json

from fastapi import HTTPException
from pydantic import ValidationError

from app.catalog.schemas import Batch, WorkInput

COLUMNS = list(WorkInput.model_fields)
LIST_FIELDS = {"people_ids", "tag_ids"}
REQUIRED = {"namespace", "identifier", "title"}


def parse_csv(raw: str) -> Batch:
    try:
        reader = csv.DictReader(io.StringIO(raw.lstrip("\ufeff")))
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or not REQUIRED.issubset(headers):
            raise ValueError("Invalid header")
        if not set(headers).issubset(COLUMNS):
            raise ValueError("Unknown columns")
        rows = []
        for row in reader:
            if len(rows) >= 500 or None in row or None in row.values():
                raise ValueError("Invalid row or more than 500 rows")
            values = {}
            for key, value in row.items():
                if value == "" and key not in REQUIRED:
                    continue
                if key in LIST_FIELDS:
                    values[key] = json.loads(value)
                else:
                    # Undo the protective prefix emitted by export.
                    if value.startswith("'"):
                        value = value[1:]
                    values[key] = value
            rows.append(values)
        return Batch.model_validate({"works": rows})
    except (ValueError, csv.Error, ValidationError) as exc:
        raise HTTPException(422, "Invalid CSV; check headers, values and row limit") from exc


def export_csv(rows):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=COLUMNS)
    writer.writeheader()
    for row in rows:
        data = row.model_dump(mode="json", include=set(COLUMNS))
        for key, value in data.items():
            if key in LIST_FIELDS:
                data[key] = json.dumps(value, ensure_ascii=False)
            elif isinstance(value, str) and (value.startswith("'") or
                    value.lstrip().startswith(("=", "+", "-", "@")) or
                    value.startswith(("\t", "\r", "\n"))):
                data[key] = "'" + value
        writer.writerow(data)
    return output.getvalue()
