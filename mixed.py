"""Detect table boundaries while tabs and spacing still carry information."""

import csv
import re


def columns(line, separator):
    if separator == "spaces":
        return re.split(r"[ \u00a0]{2,}", line.strip())
    if separator == "|":
        return [
            v.strip().replace(r"\|", "|")
            for v in re.split(r"(?<!\\)\|", line.strip().strip("|"))
        ]
    try:
        return next(
            csv.reader([line], delimiter=separator, strict=True, skipinitialspace=True),
            [],
        )
    except csv.Error:
        return []


def spans(lines, tokens, broad):
    """Yield start, end and rows. Leave existing Markdown structures intact."""
    protected = set()
    markdown_tables = {}
    for token in tokens:
        if token.map and token.type == "table_open":
            first, end = token.map
            # A Markdown parser can absorb unrelated prose up to the next blank line.
            stop = first + 2
            while stop < end and "|" in lines[stop]:
                stop += 1
            markdown_tables[first] = stop
            protected.update(range(first, stop))
        if token.map and token.type in {"fence", "code_block", "html_block"}:
            protected.update(range(*token.map))

    separators = ["\t", "|", ";", ",", "spaces"] if broad else ["\t"]
    i = 0
    while i < len(lines):
        line = lines[i]
        if i in markdown_tables:
            yield i, markdown_tables[i], None
            i = markdown_tables[i]
            continue
        if i in protected or not line.strip():
            i += 1
            continue
        for sep in separators:
            if sep != "spaces" and sep not in line:
                continue
            header = columns(line, sep)
            if len(header) < 2 or not header[0].strip():
                continue
            if sep != "\t" and (
                any(not h.strip() or len(h.split()) > 8 for h in header)
                or not any(c.isalpha() for c in line)
                or line.rstrip().endswith((".", "!", "?"))
            ):
                continue
            rows = [header]
            j = i + 1
            while j < len(lines) and j not in protected and lines[j].strip():
                candidate = lines[j].rstrip()
                if (
                    sep in {",", ";", "spaces"}
                    and candidate.endswith((".", "!", "?"))
                    and (sep == "spaces" or sep + " " in candidate)
                ):
                    break
                values = columns(candidate if sep == "spaces" else lines[j], sep)
                if len(values) != len(header):
                    break
                rows.append(values)
                j += 1
            if len(rows) < 2:
                continue
            # Prose also contains commas and double spaces. Require more evidence.
            if sep in {",", ";", "spaces"}:
                if len(rows) < 3:
                    continue
                if (
                    sep == ","
                    and ", " in line
                    and not any(
                        any(c.isdigit() for c in value)
                        for row in rows[1:]
                        for value in row
                    )
                ):
                    i = j
                    break
            yield i, j, rows
            i = j
            break
        else:
            i += 1
