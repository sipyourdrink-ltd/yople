"""Independent offline checks for small, fictional CSVW data fixtures."""

import csv
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from io import StringIO
import re
from .core import json_equal


class Incomplete(ValueError):
    """A fixture prerequisite is absent or unsupported."""


def require(condition):
    if not condition:
        raise Incomplete


def guarded(fn):
    def check(data):
        try:
            return fn(data)
        except (Incomplete, ArithmeticError, ValueError, TypeError, KeyError, IndexError, csv.Error):
            return {"status": "hold"}
    return check


def strings(values):
    require(isinstance(values, list) and all(isinstance(v, str) for v in values))
    return values


def text(value):
    require(isinstance(value, str))
    return value


def integer(value):
    require(type(value) is int)
    return value


def compared(actual, claim, **evidence):
    return {"status": "match" if json_equal(actual, claim) else "review", **evidence}


def integer_cell(value):
    require(isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+", value) is not None)
    return int(value)


@guarded
def dialect_per_resource(data):
    items = data["tables"]
    require(isinstance(items, list) and len(items) > 1)
    rows = []
    for item in items:
        delimiter = text(item["delimiter"])
        quote = text(item["quote"])
        require(len(delimiter) == len(quote) == 1 and delimiter != quote)
        parsed = list(csv.reader(StringIO(text(item["record"])), delimiter=delimiter,
                                 quotechar=quote, strict=True))
        require(len(parsed) == 1)
        rows.append(parsed[0])
    require(isinstance(data["reported"], list))
    return compared(rows, data["reported"], records=rows)


@guarded
def quoted_multiline_value(data):
    require(data["dialect"] == "rfc4180")
    source = text(data["source"])
    rows = list(csv.reader(StringIO(source, newline=""), strict=True))
    require(rows and len(rows[0]) > 0 and all(len(row) == len(rows[0]) for row in rows))
    require(isinstance(data["reported"], list))
    return compared(rows, data["reported"], records=rows)


@guarded
def source_row_mapping(data):
    require(data["records_complete"] is True)
    kinds = strings(data["record_kinds"])
    skip = integer(data["skip_rows"])
    header = integer(data["header_rows"])
    require(0 <= skip and 0 <= header and skip+header <= len(kinds))
    require(type(data["skip_blank"]) is bool)
    require(all(kind in ("preamble", "header", "data", "blank") for kind in kinds))
    require(kinds[:skip] == ["preamble"]*skip and kinds[skip:skip+header] == ["header"]*header)
    numbers = [index+1 for index, kind in enumerate(kinds)
               if index >= skip+header and (kind == "data" or kind == "blank" and not data["skip_blank"])]
    require(isinstance(data["reported_source_numbers"], list))
    return compared(numbers, data["reported_source_numbers"], source_numbers=numbers)


@guarded
def header_precedence(data):
    header = data["header"]
    rows = data["headerRowCount"]
    records = data["records"]
    require(type(header) is bool and isinstance(records, list))
    require(data["metadata_complete"] is True)
    count = integer(rows)
    require(0 <= count <= len(records) and all(isinstance(row,list) for row in records))
    body = records[count:]
    return compared(body, data["reported_data_records"], data_records=body, header_rows=count)


@guarded
def trim_scope(data):
    require(data["dialect_complete"] is True)
    require(type(data["skipInitialSpace"]) is bool)
    mode = data["trim"]
    require(mode in ("start","end","true","false"))
    result = []
    for value in strings(data["decoded_cells"]):
        if mode in ("start","true"):
            value = value.lstrip()
        if mode in ("end","true"):
            value = value.rstrip()
        result.append(value)
    return compared(result, strings(data["reported"]), cells=result)


@guarded
def scalar_default(data):
    require(data["datatype"] == "integer")
    default = text(data["default"])
    nulls = strings(data["null_tokens"])
    out = []
    for raw in strings(data["raw_cells"]):
        value = " ".join(raw.split())
        if not value:
            value = default
        if value in nulls:
            out.append(None)
        else:
            out.append(integer_cell(value))
    return compared(out, data["reported"], values=out)


@guarded
def required_scalar(data):
    require(data["datatype"] == "string" and data["required"] is True)
    nulls = strings(data["null_tokens"])
    default = text(data["default"])
    failures = []
    for index, raw in enumerate(strings(data["raw_cells"]), 1):
        value = default if raw == "" else raw
        if value in nulls:
            failures.append(index)
    return compared(failures, [], required_errors=failures)


@guarded
def list_null_empty(data):
    require(data["datatype"] == "integer" and data["default"] == "")
    separator = text(data["separator"])
    require(len(separator) == 1)
    nulls = strings(data["null_tokens"])
    values = []
    for raw in strings(data["raw_cells"]):
        normal = " ".join(raw.split())
        if normal == "":
            values.append([])
        elif normal in nulls:
            values.append(None)
        else:
            vals = [None if item.strip() in nulls else integer_cell(item.strip())
                    for item in normal.split(separator)]
            values.append(vals)
    return compared(values, data["reported"], values=values)


@guarded
def inherited_null(data):
    require(data["chain_complete"] is True)
    actual = None
    for level in ("column","schema","table","group"):
        entry = data[level]
        require(isinstance(entry, dict))
        if "null" in entry and actual is None:
            actual = strings(entry["null"])
    require(actual is not None)
    return compared(actual, strings(data["reported_null_tokens"]), null_tokens=actual)


@guarded
def virtual_position(data):
    schema = data["columns"]
    require(isinstance(schema, list) and len(schema) > 0 and data["manifest_complete"] is True)
    require(all(isinstance(entry,dict) and type(entry["virtual"]) is bool for entry in schema))
    names = [text(entry["name"]) for entry in schema]
    require(len(names) == len(set(names)))
    virtual_seen = False
    bad = []
    for entry in schema:
        if entry["virtual"]:
            virtual_seen = True
        elif virtual_seen:
            bad.append(entry["name"])
    return compared(bad, [], physical_after_virtual=bad)


@guarded
def typed_primary_key(data):
    require(data["complete"] is True and data["key_types"] == ["string","integer"])
    rows = data["rows"]
    require(isinstance(rows, list))
    seen = {}
    clashes = []
    for index, row in enumerate(rows, 1):
        # Rows include nonkey payload; keys are the first two fields.
        require(isinstance(row,list) and len(row) == 3)
        key = (text(row[0]),integer_cell(row[1]))
        if key in seen:
            clashes.append([seen[key],index])
        else:
            seen[key] = index
    return compared(clashes, [], duplicate_key_rows=clashes)


@guarded
def composite_foreign_key(data):
    require(data["reference_complete"] is True and data["key_types"] == ["string","string"])
    parents = data["reference_keys"]
    children = data["referencing_keys"]
    require(isinstance(parents,list) and isinstance(children,list))
    def key(pair):
        require(isinstance(pair,list) and len(pair)==2)
        return tuple(strings(pair))
    counts = Counter(key(pair) for pair in parents)
    hits = [counts[key(pair)] for pair in children]
    bad = [index+1 for index,count in enumerate(hits) if count != 1]
    return compared(bad, [], matches_per_row=hits, failing_rows=bad)


@guarded
def boolean_format(data):
    mapping = text(data["format"]).split("|")
    require(len(mapping)==2 and mapping[0] != mapping[1] and all(mapping))
    decoded = []
    errors = []
    for i, raw in enumerate(strings(data["raw_cells"]), 1):
        if raw == mapping[0]:
            decoded.append(True)
        elif raw == mapping[1]:
            decoded.append(False)
        else:
            decoded.append(raw)
            errors.append(i)
    claim = data["reported_values"]
    require(isinstance(claim,list))
    return compared(decoded, claim, values=decoded, error_rows=errors)


@guarded
def number_dialect(data):
    decimal_char = text(data["decimalChar"])
    group_char = text(data["groupChar"])
    require(len(decimal_char)==len(group_char)==1 and decimal_char != group_char)
    require(data["base"] == "decimal")
    decoded = []
    for raw in strings(data["raw_cells"]):
        require(group_char*2 not in raw)
        # This fixture covers signed decimal values, with no exponent or percent.
        require(raw.count(decimal_char) <= 1)
        whole, *tail = raw.split(decimal_char)
        require(not tail or group_char not in tail[0])
        literal = whole.replace(group_char, "") + ("."+tail[0] if tail else "")
        require(re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?",literal) is not None)
        decoded.append(format(Decimal(literal), "f"))
    require(isinstance(data["reported_decimal_strings"],list))
    actual = [Decimal(v) for v in decoded]
    claim = [Decimal(text(v)) for v in data["reported_decimal_strings"]]
    require(all(v.is_finite() for v in claim))
    # These values are validated Decimals parsed from strings, rather than JSON numbers.
    return {"status": "match" if actual == claim else "review", "decimal_strings": decoded}


@guarded
def decimal_bounds(data):
    lower = Decimal(text(data["minInclusive"]))
    upper = Decimal(text(data["maxExclusive"]))
    require(lower.is_finite() and upper.is_finite() and lower < upper)
    failed = []
    for i, lexical in enumerate(strings(data["canonical_decimals"]),1):
        v=Decimal(lexical)
        require(v.is_finite())
        if not lower <= v < upper:
            failed.append(i)
    return compared(failed, [], failed_rows=failed)


@guarded
def date_format(data):
    fmt = data["format"]
    require(fmt in ("dd/MM/yyyy","MM/dd/yyyy"))
    out = []
    for raw in strings(data["raw_dates"]):
        require(re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", raw) is not None)
        first,second,year = map(int,raw.split("/"))
        month,day = (second,first) if fmt == "dd/MM/yyyy" else (first,second)
        out.append(date(year,month,day).isoformat())
    return compared(out, strings(data["reported_dates"]), iso_dates=out)


@guarded
def date_facet_lexical(data):
    require(data["format"] == "dd/MM/yyyy")
    bound = text(data["minimum"])
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", bound) is not None)
    minimum = date.fromisoformat(bound)
    out = []
    for i,raw in enumerate(strings(data["raw_dates"]),1):
        require(re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}",raw) is not None)
        day,month,year = map(int,raw.split("/"))
        if date(year,month,day)<minimum:
            out.append(i)
    return compared(out, data["reported_below_minimum"], below_minimum=out)


@guarded
def schema_position(data):
    require(data["manifest_complete"] is True)
    first = strings(data["expected_names"])
    second = strings(data["observed_names"])
    require(len(first)==len(second) and len(first)==len(set(first)) and len(second)==len(set(second)))
    bad = [i+1 for i,(left,right) in enumerate(zip(first,second)) if left!=right]
    return compared(bad, [], mismatched_positions=bad)


@guarded
def canonical_name(data):
    require(data["manifest_complete"] is True)
    columns=data["columns"]
    require(isinstance(columns,list) and columns)
    names=[text(column["name"]) for column in columns]
    require(len(names)==len(set(names)))
    ref=text(data["column_reference"])
    require(ref in names)
    index=names.index(ref)+1
    return compared(index, integer(data["reported_column_position"]), column_position=index)


@guarded
def codepoint_length(data):
    require(data["datatype"]=="string")
    target=integer(data["length"])
    require(target>=0)
    decoded=strings(data["decoded_values"])
    lengths=[len(value) for value in decoded]
    bad=[i+1 for i,length in enumerate(lengths) if length!=target]
    return compared(bad, [], lengths=lengths, failed_rows=bad)


@guarded
def list_element_length(data):
    require(data["datatype"]=="string" and data["separator"]=="|")
    bound=integer(data["maxLength"])
    require(bound>=0)
    members=[text(value).split("|") for value in strings(data["raw_cells"])]
    bad=[[i+1,j+1] for i,items in enumerate(members) for j,value in enumerate(items) if len(value)>bound]
    return compared(bad, data["reported_bad_members"], failing_members=bad)


CHECKS = {
    "table-dialect-per-resource": dialect_per_resource,
    "table-quoted-multiline-value": quoted_multiline_value,
    "table-source-row-mapping": source_row_mapping,
    "table-header-flag-precedence": header_precedence,
    "table-trim-precedence": trim_scope,
    "table-default-null-order": scalar_default,
    "table-required-null": required_scalar,
    "table-list-empty-null": list_null_empty,
    "table-inherited-null-policy": inherited_null,
    "table-virtual-column-position": virtual_position,
    "table-typed-composite-primary-key": typed_primary_key,
    "table-composite-foreign-key": composite_foreign_key,
    "table-boolean-format": boolean_format,
    "table-numeric-dialect": number_dialect,
    "table-decimal-value-facets": decimal_bounds,
    "table-date-format": date_format,
    "table-date-facet-lexical": date_facet_lexical,
    "table-schema-positional-compatibility": schema_position,
    "table-column-canonical-reference": canonical_name,
    "table-unicode-codepoint-length": codepoint_length,
    "table-list-member-length": list_element_length,
}
