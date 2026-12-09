# ProjectRobot2_2026

Individual coursework for a vision-enabled micro:bit robot. The planned work covers LED number display, face recognition with number mapping, and hashing the face data selected for the course exercise. Coordinate the hardware booking and handoff with the other student using the kit.

## Sprint 1

The [original Sprint 1 plan](Sprint%201%20Plan.xlsx) covers robot assembly and the LED test. See the [product backlog](Product%20Backlog.md) for the user stories and the [sprint workbook](Sprint%20Backlog%20and%20Burndown.xlsx) for the burndown, evening estimate and test evidence. The [project video](https://www.bilibili.com/video/BV16PCBzKEZ5/) shows the car running.

## Onboard vision on the Yahboom Tiny:bit Pro

1. Follow Yahboom's [facial recognition lesson](https://www.yahboom.net/study/Tinybit-Pro/7724/) to load `2.8_face_recog.py` as `main.py` on the K210 module's TF card. Keep a copy of the existing `main.py` before replacing it.
2. Flash `microbit_k210.py` using the [micro:bit Python Editor](https://python.microbit.org/). Use the kit's K210 cable and the [Yahboom UART configuration](https://www.yahboom.net/study/Tinybit-Pro/7715/) of P1 TX, P2 RX and 115200 baud.
3. Power the assembled car and wait for the K210 camera preview. Point the onboard camera at one consenting participant at a time and use K1 on the K210 module to enroll them. The micro:bit maps K210 slots 0, 1 and 2 to LED digits 1, 2 and 3. Film the K210 display and the micro:bit LED matrix during the demonstration.

The vendor face-recognition packet reports a match result and face slot. A K210 SHA-256 demonstration needs sample bytes or feature data from the K210 recognition program.

For the hashing demo, use the unmodified vendor Python source from the [official code folder](https://drive.google.com/drive/folders/1LVLe54lxrrIvmN2e1SIAhVfe_7kQz20b) to prepare a customized `main.py`. This example assumes the TF card is `E:`.

```powershell
py -3 .\prepare_k210.py E:\k210\2.8_face_recog.py .\data\k210\main.py
```

Back up the current TF card `main.py`, then copy the prepared file to the card root and leave the vendor `KPU` model folder in place. Restart the K210. Use K1 to enroll two people, one at a time. When the screen shows `K1: hash a matched face`, press K1 with one enrolled face in the green box. The module hashes its current normalized KPU feature as little-endian float32 data. Its screen shows the face ID and digest prefix, and its Python serial console prints the full digest. With an unfamiliar or unstable face, the screen prompts you to retry. The two enrollments are kept in RAM for the current session.

## PC webcam lab procedure

This setup uses a Windows PC with a built-in or USB webcam. The PC detects and recognizes faces. The micro:bit receives the resulting symbol through its USB serial port and shows it on the LED matrix. Assemble the car using the course kit instructions and keep it stationary for the USB-connected demo. A USB webcam mounted on the car can provide its viewpoint. Confirm the supplied camera model before following any instructions for a dedicated vision module.

### 1. Check the LED matrix

1. Connect the micro:bit to the PC with a USB data cable.
2. Open `microbit_display.py` in the [micro:bit Python Editor](https://python.microbit.org/) and choose **Send to micro:bit**. The editor can also save a HEX file for copying to the **MICROBIT** drive.
3. Verify that the board shows `1`. Press button A three times and verify that it shows `2`, `3` and `1`.

### 2. Train the model and display recognized IDs

1. In PowerShell, open this repository folder and set up a local environment with Python 3.11 or later.

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Open `microbit_receiver.py` in the micro:bit Python Editor and send it to the board. Close any open serial console. List serial ports and replace `COM5` in the other commands with your board's port.

   ```powershell
   .\.venv\Scripts\python.exe -m serial.tools.list_ports -v
   .\.venv\Scripts\python.exe .\face_recognition.py serial-check --port COM5
   ```

   The board should show `1`, `2`, `3`, `?` and then a blank display. The terminal confirms each display command after the micro:bit executes it. If several ports are listed, compare the list before and after connecting the board.

3. Enroll two people who agree to participate. Assign them IDs `1` and `2`. Have the first person face the camera, click the preview and press **Space**. Turn slightly during sampling. After 20 samples, swap to the second person and press **Space** again. Use `--ids 1 2 3` for three participants. Add `--replace-model` when starting a fresh enrollment over an existing model.

   ```powershell
   .\.venv\Scripts\python.exe .\face_recognition.py enroll --ids 1 2
   ```

4. Run recognition. Test each enrolled person individually, then test an empty frame and an unfamiliar face from a consenting participant. Record the observed result for each case. The expected output is `1` or `2` for the matching person, blank for an empty frame, and `?` for a rejected match or multiple detected faces. Press **Q** in the preview to exit.

   ```powershell
   .\.venv\Scripts\python.exe .\face_recognition.py run --port COM5
   ```

   Use `--camera 1` in both commands to select another camera. Omit `--port COM5` from `run` to check recognition on the PC before connecting the board. A number appears after three matches in the last five frames. The display holds a confirmed number for up to 1.2 seconds through brief tracking loss. Check the terminal for `micro:bit confirmed` messages when the display changes. The preview shows the LBPH distance, where a smaller number is a closer match. If the model accepts an unfamiliar face, try a lower `--threshold` and retest both familiar and unfamiliar faces. Improve lighting and sample variety if the enrolled participants are frequently rejected.

### 3. Hash a recognized face sample

1. Run the SHA-256 demonstration with fixed sample bytes. Verify that identical bytes give equal digests and that changing one byte changes the digest.

   ```powershell
   .\.venv\Scripts\python.exe .\face_hash.py
   ```

2. Run recognition with hashing enabled. Once an enrolled ID appears, click the preview and press **H**. Show the digest in the terminal, then open the log. Press **Q** in the preview when finished.

   ```powershell
   .\.venv\Scripts\python.exe .\face_recognition.py run --port COM5 --hash-log
   Get-Content .\data\face_hashes.jsonl
   ```

   The digest covers the bytes of the current normalized grayscale face crop. A new camera frame can produce a different digest for the same person. Enrollment keeps samples in memory and stores the fitted LBPH model locally. Keep the model and hash log in the ignored `data/` folder.

## Git history

This is an individual submission. The final code, backlog and sprint workbook are in main. The role branches from the original setup are kept in the repository.
