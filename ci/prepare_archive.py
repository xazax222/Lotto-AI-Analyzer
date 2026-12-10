"""Package public MBNet data, not user data, for offline portable builds."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import core


def write_snapshot(rows, url, dest):
    if url not in (core.URL, core.CSV_URL):
        raise ValueError("Unexpected archive source")
    payload=core.canonical(rows).encode("utf-8")
    parsed=core.parse_archive(payload)
    meta=core.metadata(parsed)
    if (len(parsed)<1000 or parsed[0][:2]!=(1,"1957-01-27")
            or meta["missing_ids"]!=0 or parsed!=rows):
        raise ValueError("Archive is incomplete or failed canonical round-trip")
    digest=hashlib.sha256(payload).hexdigest()
    if digest!=meta["sha256"]:
        raise ValueError("Archive digest mismatch")
    source={"kind":"archive","label":"MBNet – kopia archiwum z GitHub Actions (CC0)",
            "url":url,"license":"CC0","license_url":"https://www.mbnet.com.pl/bazy-losowan",
            "fetched_utc":datetime.now(timezone.utc).isoformat(),"snapshot":True,
            "officially_cross_checked":False}
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=True)
    (dest/"lotto.csv").write_bytes(payload)
    (dest/"source.json").write_text(json.dumps({"source":source,"sha256":digest},
                                              ensure_ascii=False,indent=2),encoding="utf-8")
    (dest/"ARCHIVE-INFO.txt").write_text(
        f"MBNet public archive (CC0)\nSource: {url}\n"
        f"Rows: {meta['count']}\nFrom: {meta['first']}\nThrough: {meta['last']}\n"
        f"Retrieved (UTC): {source['fetched_utc']}\nSHA-256: {digest}\n"
        "Validated numbering, dates, range and six distinct numbers per draw.\n"
        "Not independently cross-checked against the official lottery operator.\n"
        "Import lotto.csv in Lotto AI Analyzer, or use the bundled portable directory.\n",
        encoding="utf-8")
    return meta


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--destination",type=Path,required=True)
    args=parser.parse_args()
    rows,url=core.fetch_archive()
    meta=write_snapshot(rows,url,args.destination)
    print(f"Archive: {meta['count']} draws, {meta['first']} - {meta['last']}, SHA-256 {meta['sha256']}")


if __name__=="__main__":
    main()
