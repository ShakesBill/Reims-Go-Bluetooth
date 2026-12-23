# Reims-Go Bluetooth

在 Reims-Go 的 macOS 虚拟机里直通 USB 蓝牙适配器，直接配对 **Magic Trackpad 2**。

[下载工具 ZIP](https://github.com/ShakesBill/Reims-Go-Bluetooth/archive/refs/heads/main.zip) · [English](README.en.md) · [反馈问题](https://github.com/ShakesBill/Reims-Go-Bluetooth/issues)

```mermaid
flowchart LR
    A["Magic Trackpad 2"] <-->|Bluetooth| B["USB 蓝牙适配器"]
    B <-->|USB| C["Reims-Go · macOS"]
```

## 我的实测环境

| 设备 | 实测型号或版本 |
| --- | --- |
| USB 蓝牙适配器 | CSR8510 A10（`0A12:0001`，`REV_8891`） |
| 触控板 | Apple Magic Trackpad 2 |
| 系统 | Windows 11 23H2 + macOS Sequoia 15（Intel） |

我只在上面这套环境里测试过，Magic Trackpad 2 已成功配对。其他 macOS 版本和适配器型号还没测试。**可以先试手头的 USB 蓝牙适配器，无需特意买同款。**

## 下载与准备

先安装 [Reims-Go](https://github.com/Nwflower/Reims-Go) 并创建好 macOS 虚拟机。下载本页顶部的 ZIP，解压到本地。下文的项目根目录就是能看到两个 Python 脚本的文件夹。

## 第一步　检查蓝牙适配器

这一步是让虚拟机能接管你的 USB 蓝牙适配器。先关掉虚拟机，同款适配器只插一只。

1. 在 Windows 设备管理器里拔插适配器，确认哪一项是它。右键该设备 → 属性 → 详细信息 → 硬件 ID。
2. 记下 `VID_` 和 `PID_` 后的四位字符。例如 `USB\VID_0A12&PID_0001&REV_8891` 对应 `0A12:0001`。
3. 以管理员身份打开 [Zadig](https://zadig.akeo.ie/)，点 **Options → List All Devices**。按自己的 USB ID 选中外置适配器，记下原驱动，再安装 WinUSB。已有 WinUSB 就跳过。选错设备会影响键盘、鼠标或内置蓝牙。

安装 [Python](https://www.python.org/downloads/windows/) 3.11 或 3.12，在解压后的目录打开 PowerShell。把前四行改成自己的路径，把第五行改成自己的 USB ID。后面的命令都在同一个窗口运行。

```powershell
$root = 'D:\Data\reims-go'
$vm = Join-Path $root 'data\reims-ctl\vms\macos-sequoia'
$bin = Join-Path $root 'runtimes\c3f4008\qemu\bin'
$zip = 'D:\Downloads'
$usbId = '0A12:0001'
python check-device.py --usb-id $usbId --qemu "$bin\qemu-system-x86_64.exe"
```

脚本会检查 WinUSB 和 QEMU，再生成一行以 `-device usb-host` 开头的参数。留好这行，第三步要用。检测通过后，还要在 macOS 里确认能否配对。

## 第二步　给 macOS 启动盘加入蓝牙支持

这一步会生成一份新的启动盘，让 macOS 启动时加载蓝牙支持组件。当前脚本只为 macOS 15（Darwin 24.x）启用这两个扩展。其他版本的用户请先核对驱动支持，暂时跳过启动盘替换。

下载下面三个版本的 **RELEASE.zip**，放到上面的 `$zip` 目录，保留原文件名，不用解压。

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

看到输出路径以 `opencore-csr.qcow2` 结尾，说明副本已生成。若提示文件已存在，先检查之前生成的副本，别覆盖原备份。

## 第三步　启用蓝牙直通

确认虚拟机仍处于关机状态。运行下面的命令，备份原启动盘并换上新副本。

```powershell
$backup = "$vm\opencore-before-csr.qcow2"
if (Test-Path $backup) { throw 'Backup exists' }
[IO.File]::Replace("$vm\opencore-csr.qcow2", "$vm\opencore.qcow2", $backup)
```

打开 Reims-Go → 虚拟机设置 → 高级 → 额外 QEMU 参数。在原有内容末尾加一个空格，粘贴**第一步为你的适配器生成的整行参数**。已有相同参数就跳过。保存后启动虚拟机。

## 第四步　配对触控板

1. 如果触控板还连着 Windows，先断开连接。
2. 在 macOS 打开「系统设置 → 蓝牙」，打开蓝牙开关。
3. 把触控板关掉，等 5 秒再打开。在「附近设备」中找到自己的触控板，点「连接」。

## 遇到问题？

- **提示适配器未测试**　脚本可为标准 USB 蓝牙控制器生成参数，实际兼容性还取决于芯片和固件。

- **检测没通过**　检查硬件 ID、WinUSB 和适配器数量。运行时需要支持 `usb-host`，虚拟机的 `logs/qemu.log` 里应有 `qemu-xhci,id=xhci`。
- **蓝牙开关自动关闭**　确认启动盘已替换。若在客户端重建过 OpenCore，需要重新制作副本。
- **能搜到其他设备，搜不到触控板**　检查 Windows 是否自动连回了触控板，再试一次第四步。

<details>
<summary>查看驱动、版本和排查命令</summary>

在 macOS 终端运行以下命令，依次检查 USB 蓝牙适配器、两个驱动、蓝牙启动设置和控制器状态。

```sh
ioreg -p IOUSB
kmutil showloaded | grep -i -e Lilu -e BlueToolFixup
nvram -p | grep -i bluetooth
system_profiler SPBluetoothDataType
```

本次在 Reims-Go v0.2.17-dev-4bc20ec、运行时 c3f4008、QEMU 11.1.90 上测试。适配器报告固件 v8891 c8891。安装镜像为 15.8.3 (24H241)，配对时的系统构建号待验证。

脚本适用于 128 MiB 的独立 Reims OpenCore 1.0.8 x64 启动盘，EFI 分区偏移 1 MiB。它会校验三个压缩包，加入 Lilu 1.7.2 和 BlueToolFixup 2.7.2（Darwin 24.x），再用 ocvalidate 和 qemu-img 检查副本。

本次只加载驱动时蓝牙地址显示 NULL。通过 OpenCore 的 NVRAM Delete/Add 在每次启动时将 `bluetoothExternalDongleFailed` 设为 1 个零字节、`bluetoothInternalControllerInfo` 设为 14 个零字节后，控制器出现有效地址，状态为 On。[同修订号的低功耗蓝牙配对问题记录](https://github.com/acidanthera/bugtracker/issues/2561)

</details>

<details>
<summary>如何恢复原来的设置？</summary>

正常关机，删掉第三步追加的参数。确认 `$vm` 指向目标虚拟机，再运行：

```powershell
$backup = "$vm\opencore-before-csr.qcow2"
$failed = "$vm\opencore-csr-disabled.qcow2"
if (Test-Path $failed) { throw 'Choose a fresh backup name' }
[IO.File]::Replace($backup, "$vm\opencore.qcow2", $failed)
```

恢复后，已写入的 EFI 变量可能仍会保留。要把适配器交回 Windows，可在设备管理器中回退到原来的蓝牙驱动。启动盘含本机信息，请将备份留在本地。

</details>

## 致谢与许可

本工具源自 [ShakesBill 的 Reims-Go 蓝牙直通贡献](https://github.com/Nwflower/Reims-Go/pull/403)，采用 [Apache-2.0](LICENSE) 许可。感谢以下项目：

[Reims-Go](https://github.com/Nwflower/Reims-Go) · [QEMU](https://www.qemu.org/) · [OpenCore](https://github.com/acidanthera/OpenCorePkg) · [Lilu](https://github.com/acidanthera/Lilu) · [BlueToolFixup](https://github.com/acidanthera/BrcmPatchRAM) · [Zadig](https://zadig.akeo.ie/) · [PyFatFS](https://github.com/nathanhi/pyfatfs)
