import argparse
import math
import tempfile
from collections import deque
from contextlib import chdir, contextmanager, nullcontext
from pathlib import Path
from time import monotonic, sleep

import cv2
import numpy as np
import serial

from face_hash import append_face_digest


DATA_DIR = Path(__file__).resolve().parent / "data"
MODEL_PATH = DATA_DIR / "face_model.yml"
HASH_LOG = DATA_DIR / "face_hashes.jsonl"
BAUD_RATE = 115200
FACE_IDS = (1, 2, 3)
FACE_SYMBOLS = tuple(str(face_id) for face_id in FACE_IDS)
FACE_SIZE = (120, 120)
SAMPLES_PER_ID = 20
SAMPLE_INTERVAL = 0.20
MATCH_WINDOW = 5
MATCH_VOTES = 3
DISPLAY_HOLD = 1.2
SERIAL_REFRESH = 0.50
WINDOW = "Project Robot 2"


@contextmanager
def camera_session(index):
    camera = cv2.VideoCapture(index)
    try:
        if not camera.isOpened():
            raise RuntimeError(f"Camera {index} is unavailable. Check its index and Windows camera access.")
        yield camera
    finally:
        camera.release()
        cv2.destroyAllWindows()


def read_frame(camera):
    ok, frame = camera.read()
    if not ok:
        raise RuntimeError("Camera stopped providing frames.")
    return frame


def load_detector():
    path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    storage = cv2.FileStorage(path.read_text(encoding="utf-8"),
                              cv2.FILE_STORAGE_READ | cv2.FILE_STORAGE_MEMORY)
    try:
        detector = cv2.CascadeClassifier()
        if not detector.read(storage.getFirstTopLevelNode()):
            raise RuntimeError("Could not load OpenCV's face detector.")
        return detector
    finally:
        storage.release()


def find_face(frame, detector):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = detector.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(70, 70))
    for x, y, width, height in faces:
        cv2.rectangle(frame, (x, y), (x + width, y + height), (70, 210, 90), 2)
    if len(faces) != 1:
        return len(faces), None
    x, y, width, height = faces[0]
    crop = cv2.resize(gray[y:y + height, x:x + width], FACE_SIZE, interpolation=cv2.INTER_AREA)
    return 1, cv2.equalizeHist(crop)


def new_recognizer():
    if not hasattr(cv2, "face"):
        raise RuntimeError("Install opencv-contrib-python in a fresh environment to use LBPH.")
    return cv2.face.LBPHFaceRecognizer_create()


def save_model(model, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".yml", delete=False) as file:
        staged = Path(file.name)
    try:
        with chdir(staged.parent):
            model.write(staged.name)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def load_model(path):
    if not path.is_file():
        raise RuntimeError("Enroll at least two face IDs before starting recognition.")
    model = new_recognizer()
    with chdir(path.parent):
        model.read(path.name)
    if model.empty():
        raise RuntimeError("The saved model is empty. Run enrollment again.")
    return model


def show_frame(frame, status, controls):
    cv2.putText(frame, status, (12, 30), cv2.FONT_HERSHEY_SIMPLEX,
                0.65, (70, 210, 90), 2, cv2.LINE_AA)
    cv2.putText(frame, controls, (12, 58), cv2.FONT_HERSHEY_SIMPLEX,
                0.55, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imshow(WINDOW, frame)
    return cv2.waitKey(1) & 0xFF


def collect_samples(camera, detector, face_id):
    print(f"Face ID {face_id}. When ready, click the camera window and press Space.", flush=True)
    samples = []
    collecting = False
    next_sample = 0.0
    while len(samples) < SAMPLES_PER_ID:
        frame = read_frame(camera)
        count, crop = find_face(frame, detector)
        now = monotonic()
        if collecting and crop is not None and now >= next_sample:
            samples.append(crop)
            next_sample = now + SAMPLE_INTERVAL

        status = f"ID {face_id}   Samples {len(samples)}/{SAMPLES_PER_ID}   Faces {count}"
        controls = "Keep one face in view and turn slightly" if collecting else "Space to start, Q to quit"
        key = show_frame(frame, status, controls)
        if key in (27, ord("q"), ord("Q")):
            return None
        if key == ord(" "):
            collecting = True
    return samples


def enroll(index, face_ids, replace_model):
    if MODEL_PATH.exists() and not replace_model:
        raise RuntimeError("A model already exists. Use --replace-model for a fresh enrollment.")
    detector = load_detector()
    model = new_recognizer()
    samples = []
    labels = []
    with camera_session(index) as camera:
        for face_id in face_ids:
            captured = collect_samples(camera, detector, face_id)
            if captured is None:
                print("Enrollment cancelled.")
                return
            samples.extend(captured)
            labels.extend([face_id] * len(captured))
    model.train(samples, np.array(labels, dtype=np.int32))
    save_model(model, MODEL_PATH)
    print(f"Saved model for face IDs {face_ids} to {MODEL_PATH.name}.")


def classify(model, face_count, crop, threshold):
    if face_count == 0:
        return "-", "No face"
    if crop is None:
        return "?", "Show one face at a time"
    label, distance = model.predict(crop)
    if label not in FACE_IDS or distance > threshold:
        return "?", f"Unknown   LBPH distance {distance:.1f}"
    return str(label), f"Face ID {label}   LBPH distance {distance:.1f}"


class LedOutput:
    def __init__(self):
        self.recent = deque(maxlen=MATCH_WINDOW)
        self.symbol = "-"
        self.last_confirmed = 0.0

    def update(self, match, now):
        self.recent.append(match)
        if match in FACE_SYMBOLS and self.recent.count(match) >= MATCH_VOTES:
            self.symbol = match
            self.last_confirmed = now
        elif self.symbol not in FACE_SYMBOLS or now - self.last_confirmed >= DISPLAY_HOLD:
            self.symbol = "-" if match == "-" else "?"
        return self.symbol


def serial_check(port):
    with serial.Serial(port, BAUD_RATE, timeout=2, write_timeout=1) as connection:
        sleep(2.1)
        connection.reset_input_buffer()
        for symbol in "123?-":
            connection.write(symbol.encode("ascii"))
            expected = f"LED {symbol}".encode("ascii")
            if connection.readline().strip() != expected:
                raise RuntimeError(f"micro:bit did not acknowledge {symbol!r}. Check the receiver program.")
            print(f"micro:bit confirmed {symbol!r}", flush=True)
            sleep(0.8)


def recognize(index, port, threshold, hash_log):
    model = load_model(MODEL_PATH)
    detector = load_detector()
    connection = serial.Serial(port, BAUD_RATE, timeout=0, write_timeout=1) if port else nullcontext(None)
    led = LedOutput()
    last_output = None
    last_write = 0.0
    pending_reply = b""
    display_label = "LED" if port else "Preview"
    controls = "H to save a face digest, Q to quit" if hash_log else "Q to quit"
    with connection as board, camera_session(index) as camera:
        while True:
            frame = read_frame(camera)
            face_count, crop = find_face(frame, detector)
            symbol, status = classify(model, face_count, crop, threshold)
            now = monotonic()
            output = led.update(symbol, now)
            if output != last_output:
                print(f"Output {output}   {status}", flush=True)
            if board is not None:
                if output != last_output or now - last_write >= SERIAL_REFRESH:
                    board.write(output.encode("ascii"))
                    last_write = now
                incoming = board.read_all()
                if incoming:
                    replies = (pending_reply + incoming).split(b"\n")
                    pending_reply = replies.pop()
                    for reply in replies:
                        label, _, value = reply.strip().partition(b" ")
                        if label == b"LED" and value in (b"1", b"2", b"3", b"?", b"-"):
                            print(f"micro:bit confirmed {value.decode('ascii')!r}", flush=True)
            last_output = output

            key = show_frame(frame, f"{display_label} {output}   {status}", controls)
            if key in (27, ord("q"), ord("Q")):
                break
            if hash_log and key in (ord("h"), ord("H")):
                if output in FACE_SYMBOLS and symbol == output and crop is not None:
                    digest = append_face_digest(HASH_LOG, output, crop.tobytes())
                    print(f"SHA-256 for face ID {output}: {digest}", flush=True)
                else:
                    print("Present one recognized face before saving a digest.", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Project Robot 2 face recognition and LED control")
    commands = parser.add_subparsers(dest="command", required=True)

    setup = commands.add_parser("enroll", help="Collect samples and train a local model.")
    setup.add_argument("--camera", type=int, default=0, help="OpenCV camera index.")
    setup.add_argument("--ids", type=int, nargs="+", choices=FACE_IDS, default=[1, 2])
    setup.add_argument("--replace-model", action="store_true")

    run = commands.add_parser("run", help="Show face IDs and optionally send them to micro:bit.")
    run.add_argument("--camera", type=int, default=0, help="OpenCV camera index.")
    run.add_argument("--port", help="USB serial port, for example COM5.")
    run.add_argument("--threshold", type=float, default=65.0, help="Maximum accepted LBPH distance.")
    run.add_argument("--hash-log", action="store_true", help="Enable H to log a SHA-256 digest.")

    check = commands.add_parser("serial-check", help="Send test symbols without using the camera.")
    check.add_argument("--port", required=True, help="USB serial port, for example COM5.")

    args = parser.parse_args()
    try:
        if args.command == "enroll":
            if len(args.ids) < 2 or len(set(args.ids)) != len(args.ids):
                parser.error("--ids requires two or three distinct IDs.")
            enroll(args.camera, args.ids, args.replace_model)
        elif args.command == "run":
            if not math.isfinite(args.threshold) or args.threshold <= 0:
                parser.error("--threshold must be a positive, finite distance.")
            recognize(args.camera, args.port, args.threshold, args.hash_log)
        else:
            serial_check(args.port)
    except (RuntimeError, OSError, cv2.error) as error:
        parser.exit(1, f"Error: {error}\n")
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
