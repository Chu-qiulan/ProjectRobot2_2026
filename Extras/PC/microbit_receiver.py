from microbit import display, running_time, sleep, uart


uart.init(115200)
display.clear()
shown = "-"
last_received = running_time()

while True:
    message = uart.read()
    if message:
        for byte in message:
            symbol = chr(byte)
            if symbol in "123?-":
                last_received = running_time()
                if symbol != shown:
                    shown = symbol
                    if symbol == "-":
                        display.clear()
                    else:
                        display.show(symbol)
                    uart.write("LED " + symbol + "\n")

    if shown != "-" and running_time() - last_received > 2000:
        display.clear()
        shown = "-"
    sleep(20)
