from microbit import button_a, display, sleep


number = 1
display.show(str(number))

while True:
    if button_a.was_pressed():
        number = number % 3 + 1
        display.show(str(number))
    sleep(30)
