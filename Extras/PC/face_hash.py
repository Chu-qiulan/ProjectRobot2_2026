import hashlib
import json
from datetime import datetime, timezone


def face_digest(pixels):
    return hashlib.sha256(pixels).hexdigest()


def append_face_digest(path, face_id, pixels):
    digest = face_digest(pixels)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "face_id": int(face_id),
        "sha256": digest,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(record) + "\n")
    return digest


if __name__ == "__main__":
    sample = bytes(range(64))
    modified = bytes([255]) + sample[1:]
    first = face_digest(sample)
    second = face_digest(sample)
    changed = face_digest(modified)
    print("Sample:       ", first)
    print("Same sample:  ", second)
    print("Changed byte: ", changed)
    print("Same sample gives the same digest:", first == second)
    print("Changed sample gives a different digest:", first != changed)
