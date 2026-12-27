import asyncio, struct, time
import vgamepad as vg
from bleak import BleakClient, BleakScanner

SERVICE = "7a1e0001-4b2c-4f6e-9c1d-2a5b8e3f9d10"
STATE = "7a1e0002-4b2c-4f6e-9c1d-2a5b8e3f9d10"
# bit order must match the app; LT and RT are triggers, the PS touchpad acts as BACK
NAMES = ["A", "B", "X", "Y", "LEFT_SHOULDER", "RIGHT_SHOULDER", None, None, "BACK", "START",
         "DPAD_UP", "DPAD_DOWN", "DPAD_LEFT", "DPAD_RIGHT", "GUIDE", "BACK"]
pad = vg.VX360Gamepad()
last = 0.0

def release():
    pad.reset()
    pad.update()

def on_data(_, data):
    global last
    last = time.monotonic()
    mask, lx, ly, rx, ry = struct.unpack("<Hbbbb", bytes(data[:6]))
    pad.reset()
    for i, name in enumerate(NAMES):
        if name and mask & (1 << i):
            pad.press_button(getattr(vg.XUSB_BUTTON, "XUSB_GAMEPAD_" + name))
    pad.left_trigger_float(1.0 if mask & 64 else 0.0)
    pad.right_trigger_float(1.0 if mask & 128 else 0.0)
    pad.left_joystick_float(lx / 127, ly / 127)
    pad.right_joystick_float(rx / 127, ry / 127)
    pad.update()

async def main():
    global last
    while True:
        print("Searching for GamePadHUD...")
        try:
            dev = await BleakScanner.find_device_by_filter(
                lambda d, ad: SERVICE in ad.service_uuids, timeout=10)
            if not dev:
                continue
            async with BleakClient(dev) as client:
                await client.start_notify(STATE, on_data)
                print("Connected")
                last = time.monotonic()
                while client.is_connected and time.monotonic() - last < 3:
                    await asyncio.sleep(0.5)
        except Exception as e:
            print("Error:", e)
            await asyncio.sleep(2)
        release()

asyncio.run(main())
