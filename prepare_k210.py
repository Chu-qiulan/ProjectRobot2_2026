import argparse
from hashlib import sha256
from pathlib import Path


VENDOR_SHA256 = "5bb5da003af60097624e33401cb8c94793de76ead49f943bb6a13cc571eb2284"

HASH_FUNCTION = '''
ENROLLMENT_LIMIT = 2
key_status = ""


def digest_face_feature(feature):
    import ubinascii
    import uhashlib
    import ustruct

    hasher = uhashlib.sha256()
    for start in range(0, len(feature), 16):
        block = feature[start:start + 16]
        hasher.update(ustruct.pack("<%df" % len(block), *block))
    return ubinascii.hexlify(hasher.digest()).decode("ascii")


'''

BOOT_KEY_ACTION = '''            if start_processing:
                if len(record_ftrs) < ENROLLMENT_LIMIT:
                    if recog_flag:
                        key_status = "Already enrolled. Show another face."
                    else:
                        record_ftrs.append(feature)
                        key_status = "Enrolled face ID %d" % len(record_ftrs)
                    print(key_status)
                elif recog_flag:
                    try:
                        digest = digest_face_feature(feature)
                        print("SHA-256 for face ID %d: %s" % (index + 1, digest))
                        key_status = "ID %d SHA-256 %s" % (index + 1, digest[:16])
                    except (ImportError, AttributeError) as error:
                        print("SHA-256 unavailable in this K210 firmware:", error)
                        key_status = "SHA-256 unavailable"
                else:
                    key_status = "No match. Try again in the green box."
                    print(key_status)
                start_processing = False
'''


def prepare(source):
    if sha256(source).hexdigest() != VENDOR_SHA256:
        raise ValueError("Use the unmodified 2.8_face_recog.py from Yahboom's Tiny:bit Pro code package.")

    program = source.decode("utf-8-sig").replace("\r\n", "\n")
    program = program.replace("serial = ybserial()\n", "serial = ybserial()\n" + HASH_FUNCTION, 1)
    program = program.replace("if len(dect) > 0:", "if len(dect) == 1:")
    enrollment = '''            if start_processing:
                record_ftrs.append(feature)
                print("record_ftrs:%d" % len(record_ftrs))
                start_processing = False
'''
    program = program.replace(enrollment, BOOT_KEY_ACTION, 1)
    program = program.replace(
        '    else :\n        serial.send("#")',
        '''    else :
        serial.send("#")
        if start_processing:
            start_processing = False
            key_status = "Show one face and press K1."''',
        1,
    )
    program = program.replace(
        '"persion:%d,score:%2.1f" %(index, max_score)',
        '"Face ID %d, score %2.1f" % (index + 1, max_score)',
        1,
    )
    program = program.replace(
        '    img.draw_string(0, 215, "press boot key to regist face", color=(255, 100, 0), scale=2.0)',
        '''    if key_status:
        img.draw_string(0, 172, key_status, color=(255, 255, 0), scale=1)
    if len(record_ftrs) < ENROLLMENT_LIMIT:
        key_tip = "K1: enroll face %d of %d" % (len(record_ftrs) + 1, ENROLLMENT_LIMIT)
    else:
        key_tip = "K1: hash a matched face"
    img.draw_string(0, 219, key_tip, color=(255, 100, 0), scale=1)''',
        1,
    )
    compile(program, "main.py", "exec")
    return program


def main():
    parser = argparse.ArgumentParser(description="Prepare the Yahboom K210 recognition and hash demo.")
    parser.add_argument("vendor_script", type=Path, help="Unmodified Yahboom 2.8_face_recog.py")
    parser.add_argument("output", type=Path, help="A new main.py output path")
    args = parser.parse_args()
    try:
        program = prepare(args.vendor_script.read_bytes())
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            output.write(program)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Prepared {args.output}. Copy it to the K210 TF card after backing up its existing main.py.")


if __name__ == "__main__":
    main()
