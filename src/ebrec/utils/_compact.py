"""Write the optional EB-NeRD v2 compact submission. Only Python's standard library is needed."""
import argparse
from itertools import zip_longest
from operator import index
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

RANKING_ROWS = 13_336_710
BEYOND_ROWS = 200_000
MAGIC = b"EBNRDB01"
_HEADER = struct.Struct("<8sII" + "IQ" * 4)


def _encode(rows, out, ranking=RANKING_ROWS, beyond=BEYOND_ROWS):
    """Write three equal-row ranking blocks, then one block of ordered top tens."""
    rows = iter(rows)
    out.write(bytes(_HEADER.size))
    blocks = []
    line = 0
    for block, stop in enumerate((ranking // 3, 2 * ranking // 3, ranking, ranking + beyond)):
        start = out.tell()
        layout = 14695981039346656037
        while line < stop:
            line += 1
            pair = next(rows, None)
            if pair is None:
                raise ValueError(f"Missing prediction at row {line}")
            impression, values = pair
            try:
                impression = index(impression)
                # Iteration also handles NumPy arrays whose byte buffers use wider integers.
                ranks = bytes(iter(values))
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(f"Invalid ID or integer rank at row {line}") from exc
            n = len(ranks)
            if not 0 <= impression <= 0xffffffff or not 1 <= n <= 255:
                raise ValueError(f"Invalid ID or candidate count at row {line}")
            if 0 in ranks or max(ranks) > n or len(set(ranks)) != n:
                raise ValueError(f"Expected a permutation of 1 through {n} at row {line}")
            # Detect accidental changes to ID order or row lengths without storing all IDs.
            layout = ((layout ^ ((impression << 8) | n)) * 1099511628211) & 0xffffffffffffffff
            if block == 3:
                if n < 10:
                    raise ValueError(f"Expected at least ten candidates at row {line}")
                out.write(bytes(ranks.index(k) for k in range(1, 11)))
            else:
                out.write(ranks)
        blocks.extend((out.tell() - start, layout))
    if next(rows, None) is not None:
        raise ValueError(f"Unexpected predictions after row {line}")
    out.seek(0)
    out.write(_HEADER.pack(MAGIC, ranking, beyond, *blocks))


def _archive(rows, destination, keep=None):
    destination = Path(destination)
    if destination.suffix != ".zip":
        raise ValueError("The compact archive must have a .zip extension")
    with TemporaryDirectory(dir=destination.parent) as tmp:
        binary = Path(tmp) / "predictions.bin"
        with binary.open("wb") as stream:
            _encode(rows, stream)
        packed = Path(tmp) / "submission.zip"
        with ZipFile(packed, "w", ZIP_DEFLATED, compresslevel=6) as archive:
            archive.write(binary, "predictions.bin")
        if keep is not None:
            binary.replace(keep)
        packed.replace(destination)
    return destination


def write_compact_submission(impression_ids, prediction_scores, path=Path("predictions.txt"),
                             rm_file=True, filename_zip=None):
    """Accept the same full ranked rows as write_submission_file, including all 250 tail ranks."""
    path = Path(path)
    filename = filename_zip or path.stem + "-compact.zip"
    return _archive(zip_longest(impression_ids, prediction_scores), path.parent / filename,
                    None if rm_file else path.with_suffix(".bin"))


def _text_rows(stream):
    for line, raw in enumerate(stream, 1):
        try:
            key, ranks = raw.split()
            if not key.isdigit() or ranks[:1] != b"[" or ranks[-1:] != b"]":
                raise ValueError
            yield int(key), map(int, ranks[1:-1].split(b","))
        except ValueError as exc:
            raise ValueError(f"Invalid predictions.txt at row {line}") from exc


def convert(source, destination):
    """Convert an existing predictions.txt or a ZIP containing it, one row at a time."""
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        raise ValueError("Use a separate output filename")
    if source.suffix.lower() == ".zip":
        with ZipFile(source) as archive:
            if archive.namelist().count("predictions.txt") != 1:
                raise ValueError("Expected one predictions.txt at the ZIP root")
            with archive.open("predictions.txt") as stream:
                return _archive(_text_rows(stream), destination)
    with source.open("rb") as stream:
        return _archive(_text_rows(stream), destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="predictions.txt or existing text submission ZIP")
    parser.add_argument("destination", type=Path, help="new compact ZIP")
    args = parser.parse_args()
    print(convert(args.source, args.destination))
