# Product backlog

I ordered the work so each part could be tested before connecting the next one.

| Priority | Story | What counts as a pass |
| --- | --- | --- |
| 1 | US-01. As a developer, I want the car ready so I can check the power and connections. | Photograph the assembled car and power the board. |
| 2 | US-02. As an operator, I want to check the LED display on its own. | Press Button A and watch the board cycle through 1, 2 and 3. |
| 3 | US-03. As an operator, I want to add two faces so I can try each one again. | Use K1 to enrol each person separately and check for a match. |
| 4 | US-04. As an observer, I want a number I can see when the camera finds a match. | Check that the K210 face ID gives the expected micro:bit digit. |
| 5 | US-05. As an operator, I want to hash a sample from a face the robot recognised. | Press K1 after a match and check the LCD status. Run the fixed-byte test separately. |

The result goes to the LED display for the supervised demo. The car stays stationary while I show what the boards do. The K210 enrolments are kept for the current session.

## Checks for the next demo

- **US-02** Start at 1. Press A three times. The display should show 2, 3, then 1 again.
- **US-03 and US-04** Enrol two volunteers with K1. Ask them to swap places twice. Keep both displays in view so the video shows ID 1 with digit 1 and ID 2 with digit 2.
- **US-04** Try an unfamiliar face. A rejected match should show a question mark. With no new result, the display should clear after two seconds.
- **US-05** Press K1 after a match. Compare the 16 characters on the LCD with the start of the serial digest. Use fixed bytes for the repeat test because each camera frame can change the input.
