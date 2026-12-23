"""Check a USB Bluetooth adapter, Windows driver and QEMU before editing a VM."""
import argparse
from pathlib import Path
import re
import subprocess
import winreg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qemu", type=Path, required=True)
    parser.add_argument("--usb-id", default="0A12:0001", help="External Bluetooth VID:PID (default: 0A12:0001)")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{4}", args.usb_id):
        parser.error("Use four hexadecimal digits per ID, e.g. 0A12:0001")
    vid, pid = args.usb_id.lower().split(":")
    devices = subprocess.check_output(
        ["pnputil.exe", "/enum-devices", "/connected", "/bus", "USB"], timeout=30
    ).decode("ascii", errors="replace")
    matches = re.findall(rf"USB\\VID_{vid}&PID_{pid}\\[A-Za-z0-9&_-]+", devices, re.I)
    if len(matches) != 1:
        parser.error(f"Expected one connected {args.usb_id} adapter, found {len(matches)}")
    key = "SYSTEM\\CurrentControlSet\\Enum\\" + matches[0]
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as device:
        compatible = winreg.QueryValueEx(device, "CompatibleIDs")[0]
        if not any(item.upper().endswith("CLASS_E0&SUBCLASS_01&PROT_01") for item in compatible):
            parser.error("Expected a standard USB Bluetooth controller. Check the selected device.")
        ids = winreg.QueryValueEx(device, "HardwareID")[0]
        try:
            service = winreg.QueryValueEx(device, "Service")[0]
        except FileNotFoundError:
            service = "unbound"
    print(f"{ids[0]}  Driver: {service}")
    if r"USB\VID_0A12&PID_0001&REV_8891" not in ids:
        print("Untested adapter or revision. macOS support is unknown.")
    if service.lower() != "winusb":
        parser.error("Install WinUSB only for the external Bluetooth adapter, then retry.")
    probe = subprocess.run([args.qemu, "-device", "usb-host,help"], timeout=15,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if probe.returncode or not all(key in probe.stdout for key in (b"vendorid", b"productid")):
        parser.error("This QEMU build lacks the required usb-host options")
    print("For a VM with xhci.0, append once to Extra QEMU arguments:")
    print(f"-device usb-host,id=csrbt,bus=xhci.0,vendorid=0x{vid},productid=0x{pid}")


if __name__ == "__main__":
    main()
