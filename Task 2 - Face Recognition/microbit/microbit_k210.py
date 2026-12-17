from microbit import display, pin1, pin2, running_time, sleep, uart


DIGITS = "123"
DISPLAY_TIMEOUT_MS = 2000


def face_symbol(packet):
    if len(packet) < 3 or packet[:2] != b"08":
        return None
    if packet[2] != ord("Y"):
        return "?"

    slot_digits = bytearray()
    for value in packet[3:5]:
        if not ord("0") <= value <= ord("9"):
            break
        slot_digits.append(value)
    if not slot_digits:
        return None
    slot = int(bytes(slot_digits))
    if slot >= len(DIGITS):
        return "?"
    return DIGITS[slot]


def main():
    uart.init(baudrate=115200, tx=pin1, rx=pin2)
    display.clear()
    packet = None
    shown = None
    received_at = running_time()

    while True:
        message = uart.read()
        if message:
            for value in message:
                if value == ord("$"):
                    packet = bytearray()
                elif packet is not None:
                    if value == ord("#"):
                        symbol = face_symbol(packet)
                        packet = None
                        if symbol is not None:
                            received_at = running_time()
                            if symbol != shown:
                                display.show(symbol)
                                shown = symbol
                    elif len(packet) < 5:
                        packet.append(value)

        if shown is not None and running_time() - received_at >= DISPLAY_TIMEOUT_MS:
            display.clear()
            shown = None
        sleep(10)


if __name__ == "__main__":
    main()
