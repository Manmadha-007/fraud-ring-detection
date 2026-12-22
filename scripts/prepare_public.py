"""Verify IBM public synthetic inputs, then separate observations from targets."""

import csv
import gzip
import io
import json
import tarfile
from pathlib import Path

from scripts.audit_ibm import FILES, HEADER, ROOT, audit, bank_key
from scripts.pack import DATA, build, digest, dump

REVISION = "7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca"
SAMPLES = {
    "20K_cycle200": "da85ffd26f2c0a082f69b038a9bb5ebd2b6e9c0df15707381aeddcfcb572ae20",
    "20K_fanin200": "e2479ab7a1ecfcd369a7738c855364825561bf9d888d2ad53174e0ed10fd1f1b",
    "20K_fanin200cycle200": "f187bc5784223cdee137ac603164f7183fd58f114090f39e2a12543b6bf48319",
}


def ibm(subset: str, dest: Path) -> dict[str, object]:
    report = audit(ROOT, subset)
    if report["transfers_with_missing_endpoint"] or report["unmatched_pattern_rows"]:
        raise ValueError(f"Unresolved IBM source records in {subset}")
    dest.mkdir()
    # Transfer bank fields remain verbatim. Join with bank_key and the account string.
    with (
        (ROOT / f"{subset}_accounts.csv").open(encoding="utf-8", newline="") as src,
        (dest / "accounts.csv").open("w", encoding="utf-8", newline="") as out,
    ):
        writer = csv.writer(out)
        writer.writerow(["bank_join_key", "account"])
        reader = csv.reader(src)
        next(reader)
        writer.writerows((bank_key(row[1]), row[2]) for row in reader)
    # The digest-pinned releases contain one CSV record per line with a final binary label.
    columns = HEADER[:-1].copy()
    columns[2], columns[4] = "From Account", "To Account"
    with (
        (ROOT / f"{subset}_Trans.csv").open("rb") as src,
        gzip.GzipFile(str(dest / "transfers.csv.gz"), "wb", compresslevel=1, mtime=0) as out,
        (dest.parent.parent / "truth" / f"{subset}.csv").open("wb") as labels,
    ):
        next(src)
        out.write(("event_row," + ",".join(columns) + "\n").encode())
        labels.write(b"positive_event_row\n")
        count = positives = 0
        for count, line in enumerate(src, 1):
            fields, label = line.rstrip(b"\r\n").rsplit(b",", 1)
            if label not in (b"1", b"0"):
                raise ValueError("Invalid row boundary")
            key = str(count).encode("ascii")
            out.write(key + b"," + fields + b"\n")
            if label == b"1":
                positives += 1
                labels.write(key + b"\n")
        if count != report["transactions"] or positives != report["labelled_positive"]:
            raise ValueError("Unexpected IBM counts")
    return report


def amlsim(sample: str, dest: Path) -> dict[str, object]:
    path = DATA / "amlsim-7338a4b" / (sample + ".tgz")
    if digest(path) != SAMPLES[sample]:
        raise ValueError(f"Wrong AMLSim archive: {sample}")
    dest.mkdir()
    nodes: set[str] = set()
    positives = 0
    with tarfile.open(path, "r:gz") as src:
        raw_nodes = src.extractfile(sample + "/nodes.csv")
        raw_tx = src.extractfile(sample + "/transactions.csv")
        if raw_nodes is None or raw_tx is None:
            raise ValueError("Missing AMLSim member")
        with (
            io.TextIOWrapper(raw_nodes, encoding="utf-8", newline="") as accounts,
            (dest / "accounts.csv").open("w", encoding="utf-8", newline="") as features,
            (dest.parent.parent / "truth" / (sample + ".csv")).open(
                "w", encoding="utf-8", newline=""
            ) as targets,
        ):
            reader = csv.reader(accounts)
            if next(reader) != ["nodeid", "isFraud", "init_balance", "fraudStep"]:
                raise ValueError("Unexpected AMLSim node schema")
            writer, truth = csv.writer(features), csv.writer(targets)
            writer.writerow(["nodeid", "init_balance"])
            truth.writerow(["nodeid", "isFraud", "fraudStep"])
            for node, label, balance, step in reader:
                if node in nodes or label not in ("0", "1"):
                    raise ValueError("Invalid node")
                nodes.add(node)
                positives += int(label)
                writer.writerow([node, balance])
                truth.writerow([node, label, step])
        with (
            io.TextIOWrapper(raw_tx, encoding="utf-8", newline="") as transfers,
            (dest / "transfers.csv").open("w", encoding="utf-8", newline="") as out,
        ):
            reader = csv.reader(transfers)
            header = next(reader)
            if header != ["sourceNodeId", "targetNodeId", "value", "time"]:
                raise ValueError("Unexpected AMLSim transfer schema")
            writer = csv.writer(out)
            writer.writerow(["event_row", *header])
            count = 0
            for count, row in enumerate(reader, 1):
                if len(row) != 4 or row[0] not in nodes or row[1] not in nodes:
                    raise ValueError("Unknown AMLSim endpoint")
                writer.writerow([count, *row])
    return {"accounts": len(nodes), "positive_accounts": positives, "transactions": count}


def main() -> None:
    reports: dict[str, object] = {}
    with build(DATA / "public-v1") as stage:
        observed = stage / "observed"
        observed.mkdir()
        (stage / "truth").mkdir()
        for sample in SAMPLES:
            reports[sample] = amlsim(sample, observed / sample)
            print(sample, reports[sample], flush=True)
        for subset in ("HI-Small", "LI-Small"):
            reports[subset] = ibm(subset, observed / subset)
            print(subset, reports[subset], flush=True)
        dump(
            stage / "manifest.json",
            {
                "synthetic": True,
                "usage": "external benchmarks only",
                "ibm_aml_version": 8,
                "ibm_files": FILES,
                "amlsim_revision": REVISION,
                "amlsim_sha256": SAMPLES,
                "counts": reports,
            },
        )
    print(json.dumps({"verified": list(reports)}))


if __name__ == "__main__":
    main()
