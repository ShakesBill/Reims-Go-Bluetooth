# Reims-Go Bluetooth

Pass a USB Bluetooth adapter through to macOS in Reims-Go and pair a **Magic Trackpad 2** directly with the VM.

[Download ZIP](https://github.com/ShakesBill/Reims-Go-Bluetooth/archive/refs/heads/main.zip) · [中文](README.md) · [Report an issue](https://github.com/ShakesBill/Reims-Go-Bluetooth/issues)

```mermaid
flowchart LR
    A["Magic Trackpad 2"] <-->|Bluetooth| B["USB Bluetooth adapter"]
    B <-->|USB| C["Reims-Go · macOS"]
```

## My test setup

| Device | Tested setup |
| --- | --- |
| USB Bluetooth adapter | CSR8510 A10 (`0A12:0001`, `REV_8891`) |
| Trackpad | Apple Magic Trackpad 2 |
| System | Windows 11 23H2 + macOS Sequoia 15 (Intel) |

I paired a Magic Trackpad 2 successfully in this setup. Other macOS versions and adapter models are untested. **Try your existing USB Bluetooth adapter first.**

## Before you start

Set up a macOS VM in [Reims-Go](https://github.com/Nwflower/Reims-Go). Extract the ZIP linked above. The repository root is the folder containing both Python scripts.

## 1. Check the adapter

This step lets the VM take control of your USB Bluetooth adapter. Shut down the VM and leave only one adapter of the same model connected.

1. Unplug and reconnect the adapter to identify it in Windows Device Manager. Open Properties → Details → Hardware IDs.
2. Take the four digits after each of VID and PID. For example, `USB\VID_0A12&PID_0001&REV_8891` gives `0A12:0001`.
3. Run [Zadig](https://zadig.akeo.ie/) as administrator, choose **Options → List All Devices** and match your external adapter by USB ID. Record its current driver and install WinUSB if needed. Choosing another device can disable your keyboard, mouse or built-in Bluetooth.

Install [Python](https://www.python.org/downloads/windows/) 3.11 or 3.12. Open PowerShell in the extracted folder. Set your paths on the first four lines and your USB ID on the fifth. Use the same window throughout.

```powershell
$root = 'D:\Data\reims-go'
$vm = Join-Path $root 'data\reims-ctl\vms\macos-sequoia'
$bin = Join-Path $root 'runtimes\c3f4008\qemu\bin'
$zip = 'D:\Downloads'
$usbId = '0A12:0001'
python check-device.py --usb-id $usbId --qemu "$bin\qemu-system-x86_64.exe"
```

The script checks WinUSB and QEMU and prints a line starting with `-device usb-host`. Save that line for step 3. Pairing still needs to be verified in macOS.

## 2. Add Bluetooth support to the boot image

The new image loads Bluetooth support at startup. The script currently enables the two extensions on macOS 15 (Darwin 24.x) only. On other versions, check driver compatibility before replacing your boot image.

Download the three RELEASE ZIPs to `$zip`. Keep their original names and leave them zipped.

[OpenCore 1.0.8](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.8) · [Lilu 1.7.2](https://github.com/acidanthera/Lilu/releases/tag/1.7.2) · [BrcmPatchRAM 2.7.2](https://github.com/acidanthera/BrcmPatchRAM/releases/tag/2.7.2)

```powershell
python -m pip install -r requirements.txt
python build-image.py `
  --image "$vm\opencore.qcow2" `
  --output "$vm\opencore-csr.qcow2" `
  --qemu-img "$bin\qemu-img.exe" `
  --opencore-zip "$zip\OpenCore-1.0.8-RELEASE.zip" `
  --lilu-zip "$zip\Lilu-1.7.2-RELEASE.zip" `
  --brcm-zip "$zip\BrcmPatchRAM-2.7.2-RELEASE.zip"
```

Check that the command prints the new path ending in `opencore-csr.qcow2`.

## 3. Enable passthrough

With the VM still off, back up the original and switch to the new image.

```powershell
$backup = "$vm\opencore-before-csr.qcow2"
if (Test-Path $backup) { throw 'Backup exists' }
[IO.File]::Replace("$vm\opencore-csr.qcow2", "$vm\opencore.qcow2", $backup)
```

In Reims-Go → VM Settings → Advanced → Extra QEMU arguments, append **the full line generated for your adapter in step 1** after a space. Skip this if already present. Save and start the VM.

## 4. Pair the trackpad

Disconnect the trackpad from Windows. In macOS, open System Settings → Bluetooth and turn it on. Switch the trackpad off for five seconds, then back on. Choose it under Nearby Devices and click Connect.

## Troubleshooting

- **Untested adapter** — The script can generate arguments for standard USB Bluetooth controllers. Compatibility depends on the chipset and firmware.

- **Device check failed** — Check the hardware ID, WinUSB and adapter count. QEMU needs `usb-host` and the VM log should show `qemu-xhci,id=xhci`.
- **Bluetooth turns itself off** — Check the active boot image. Rebuilding OpenCore in the app can replace the patched copy.
- **Other devices appear** — Check whether Windows reconnected to the trackpad and repeat step 4.

<details>
<summary>Versions and diagnostic commands</summary>

In macOS Terminal, check the USB device, loaded drivers, NVRAM and controller address.

```sh
ioreg -p IOUSB
kmutil showloaded | grep -i -e Lilu -e BlueToolFixup
nvram -p | grep -i bluetooth
system_profiler SPBluetoothDataType
```

Tested on Reims-Go v0.2.17-dev-4bc20ec, runtime c3f4008, QEMU 11.1.90 and firmware v8891 c8891. The installer was 15.8.3 (24H241). The exact build at pairing time is unverified.

The builder checks the ZIPs, adds Lilu 1.7.2 and BlueToolFixup 2.7.2 for Darwin 24.x, then runs ocvalidate and qemu-img. It expects a standalone 128 MiB Reims OpenCore 1.0.8 x64 image with its EFI partition at 1 MiB.

The address stayed NULL with the drivers alone. OpenCore now resets `bluetoothExternalDongleFailed` to one zero byte and `bluetoothInternalControllerInfo` to 14 zero bytes via NVRAM Delete/Add at boot. In this test the address became valid and state changed to On. [Reported LE pairing issue on the same revision](https://github.com/acidanthera/bugtracker/issues/2561)

</details>

<details>
<summary>Restore the original setup</summary>

Shut down, remove the arguments added in step 3 and check that `$vm` points to the right VM.

```powershell
$backup = "$vm\opencore-before-csr.qcow2"
$failed = "$vm\opencore-csr-disabled.qcow2"
if (Test-Path $failed) { throw 'Choose a fresh backup name' }
[IO.File]::Replace($backup, "$vm\opencore.qcow2", $failed)
```

EFI variables can persist. To use the adapter in Windows again, restore its previous driver in Device Manager. Keep boot images private.

</details>

## Credits and license

Adapted from [ShakesBill’s Reims-Go contribution](https://github.com/Nwflower/Reims-Go/pull/403) under [Apache-2.0](LICENSE). Thanks to the following projects:

[Reims-Go](https://github.com/Nwflower/Reims-Go) · [QEMU](https://www.qemu.org/) · [OpenCore](https://github.com/acidanthera/OpenCorePkg) · [Lilu](https://github.com/acidanthera/Lilu) · [BlueToolFixup](https://github.com/acidanthera/BrcmPatchRAM) · [Zadig](https://zadig.akeo.ie/) · [PyFatFS](https://github.com/nathanhi/pyfatfs)
