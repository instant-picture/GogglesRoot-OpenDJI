# GogglesRoot-OpenDJI

**One-click persistent root + internal analog 5.8 GHz FPV for DJI Goggles 3 — built from current OpenDJI, packaged with the OpenGoggles one-click installer.**

Same double-click experience as [OpenGoggles](https://github.com/morrob955/OpenGoggles), but the analog stack is **freshly compiled from the [OpenDJI](https://github.com/lap87/OpenDJI) repository** (as of 2026-12-10), including improvements that the OpenGoggles bundle predates: CPU fast path, manual PAL/NTSC, sticky video, 23-mode antenna diversity/combine routing, and the full mod control plane.

> **For use on hardware you own. No warranty — you are responsible for your own goggles.**

## What it does

| Button | Effect |
|---|---|
| **Root Goggles** | Session ADB root over DJI's DUML diagnostic protocol, SELinux permissive (guarded devmem), deploys a boot payload into the stock `upgrade_test` saved-command path, arms the self-rearming boot trigger, reboots and verifies. |
| **Install Analog FPV + ODJI Menu** | Pushes the OpenDJI analog runtime (M7 hook, SDR daemon, tools), installs the ODJI menu mods, restarts the UI under the mod loader, arms boot autostart, then reboots the goggles once. The installer does NOT touch the modem — after the reboot, analog hooks itself the first time you pick ANALOG (on demand; nothing hooks at boot). |
| **Unroot / Restore Stock** | Stops analog, deletes every file the installers wrote, restores stock UI, disarms the boot trigger, verifies stock state. Power-cycle once afterwards. |

After installing, no PC is needed: every power cycle restores the menu automatically, and the analog hook arms itself the first time you pick ANALOG.

## Requirements

- Windows PC (the GUI uses pywebview; Linux/macOS work too but the launcher is a .bat)
- **Python 3.9+** — from [python.org](https://www.python.org/downloads/), tick **"Add python.exe to PATH"** during install
- **DJI Assistant 2** (Consumer Drones Series) — from [DJI](https://www.dji.com/downloads/softwares/dji-assistant-2-consumer-drones-series); provides the USB drivers. Install it, then close it completely before using this tool
- **adb** (Android platform-tools) — `winget install Google.PlatformTools`, or from [Google](https://developer.android.com/tools/releases/platform-tools)
- Python packages: `pip install pyusb pywebview`
- **DJI Goggles 3 on firmware v01.00.1400 (build 32055)** — the analog hook is built and verified against this build only. The GUI checks and refuses any other build.

## Step-by-step install

### One-time setup

1. Install Python 3.9+ (tick **Add python.exe to PATH**).
2. Install DJI Assistant 2 for its USB drivers; close it fully afterwards.
3. Install adb: `winget install Google.PlatformTools` (or download platform-tools and add to PATH).
4. Open a **new** Command Prompt and verify: `adb version` prints a version. If "not recognized" — adb is not on PATH; fix before continuing (see Troubleshooting).
5. `pip install pyusb pywebview`

### Firmware

6. Update the goggles to **v01.00.1400 (build 32055)** with DJI Assistant 2. Coming from an older release (e.g. 01.00.07xx), flashing the target version twice is recommended for a clean state. If Assistant 2 only offers a newer version, stop — see Firmware notes below.

### Root (about 2 minutes)

7. Extract this ZIP anywhere, e.g. `C:\GogglesRoot-OpenDJI\`.
8. Double-click **`Start GogglesRoot-OpenDJI.bat`** — the GUI opens.
9. Plug the goggles in via USB (data cable, direct port — no hub) and power them on at the home screen. The status dot turns green **"Ready to root"**.
10. Click **Root Goggles**. The goggles reboot once; the installer verifies the payload ran and re-armed. Wait for **"Persistent root installed and verified"**.

### Analog FPV (install ~1 minute + reboot)

11. Goggles still plugged in, click **Install Analog FPV + ODJI Menu**. This pushes the runtime, swaps the UI under the mod loader, arms boot autostart and reboots the goggles once. The modem is NOT touched during install — the reboot activates the on-demand analog system (nothing hooks at boot).
12. Wait for **"Analog FPV + ODJI menu installed"**. The **ODJI** row now appears in the goggles' sidebar menu — channel grid (11 bands × 8 channels + free-frequency editor), radio/antenna routes, picture, DVR, live stats and themes.
13. After the goggles restart, **digital video appears after about 10 s**. Around 30–40 s the screen **goes black for a few seconds while the ODJI UI loads** — that is normal, so for a clean start connect the drone after ~40 s. **Analog is on demand:** after each power cycle, the first time you set MODE to ANALOG (ODJI menu → ANALOG → CHANNEL → MODE: **press OK, change, OK** — a MODE change does nothing until you press OK again) the goggles hook the modem. That takes **~20–30 s**; the menu already shows ANALOG and the digital image stays on screen until the analog side takes over — **don’t press anything** — and a connected drone drops. Switching back to DIGITAL is **almost instant** — the digital video returns within seconds (if your drone was powered down, most of that time is the drone’s own startup). After the hook is up, the daemon handles mode switches until the next power cycle. To restore the old hook-at-every-boot behaviour, `adb shell touch /data/local/tmp/odji/hook-on-boot`. Do not power-cycle within ~8 seconds of boot (the re-arm writes its trigger in that window).

### Uninstall

Run the GUI, click **Unroot / Restore Stock** (two-click confirm), then power-cycle once for a fully clean stock state. The uninstaller deletes every file the installers wrote and verifies nothing survived.

## Troubleshooting

**"Handshake not connecting" / no reply at the connection step**
- DJI Assistant 2 must be **completely closed** — it fights this tool for the same USB interface. Check the system tray.
- Use a data cable (the box cable), plugged directly into the PC.
- Goggles awake at the home screen.
- If Assistant 2 was installed after the goggles were first plugged in, open Assistant 2 once with the goggles connected (it repairs drivers), close it, replug.

**"Connection failed to come up. Make sure DJI Assistant 2 is installed." after "Waiting for connection to settle…"**
The goggles accepted the enable command and switched modes, but adb wasn't visible. Almost always **adb is not on PATH**:
1. Open a fresh Command Prompt, run `adb version`.
2. If "not recognized": install platform-tools and **add its folder to PATH** (System → Advanced → Environment Variables → Path → add e.g. `C:\platform-tools`), or `winget install Google.PlatformTools` which handles it.
3. Fully close the installer GUI and start it again — it locates adb at startup.
4. Also check Device Manager for a yellow-triangle "ADB Interface" entry; if present, update the driver (point it at DJI Assistant's `DJIEngine` folder or install Google's USB driver).
5. Power-cycle the goggles (the session root is RAM-only anyway) and run Root Goggles again. Nothing was written by the failed attempt.

**"FIRMWARE: goggles are on build …"**
Wrong build for this package. This bundle's hook targets build 32055 (fw v01.00.1400). Update or downgrade with DJI Assistant 2 — or if you are on 1600 and want to stay, use the [OpenGoggles](https://github.com/morrob955/OpenGoggles) package instead, whose hook targets 38460.

**Analog hook fails (first ANALOG pick)**
Safe by design: the modem staging is RAM-volatile — a power cycle returns to stock. In on-demand mode a failed hook rolls back to stock digital, the menu shows DIGITAL, and there is NO retry until the next power cycle (a broken hook cannot cycle the modem). The legacy `hook-on-boot` path keeps its self-heal instead: the failure sets a self-consuming skip flag — the next boot runs clean stock (digital video guaranteed), and the boot after that retries automatically. No PC needed either way.

**Mod UI fails to start / black screen after UI swap**
`persist.sh` automatically falls back to the stock UI 10 seconds after boot. Power-cycle, then re-run the install, or Unroot.

**Power-cycle within ~8 s of boot broke autostart**
The self-rearm writes its trigger 8 s into boot. If interrupted, just re-run Root Goggles (the GUI's "Reinstall / Repair").

## Firmware notes

- The OpenDJI G3 hook here is built for **v01.00.1400 (build 32055)**.
- [OpenGoggles](https://github.com/morrob955/OpenGoggles) ships a hook built for **v01.00.1600 (build 38460)** — the hooks are not interchangeable; each is compiled against its firmware's modem memory layout.
- A DJI firmware update or factory reset wipes the root cleanly (it lives in `/cache`); re-run the installer afterwards. This also means an OTA update cannot brick the install — it removes it.
- Upstream OpenDJI has open PRs adding a native 1600 target; once merged, this package can be rebuilt for 1600.

## Provenance and attribution

This is a **repackaging**, not original reverse-engineering. All credit to the people who did the actual work:

- **[OpenDJI](https://github.com/lap87/OpenDJI)** by LAP87 (MIT) — the entire analog stack: Sparrow2 M7 hook (`s2_ap_hook_g3.bin`), SDR daemon (`s2_sdr_daemon`), USB control (`s2_usb3_ctl`), die probe, the mod framework (loader, display-hook, input-guard, menu-inject, analog-menu, sdr-view, sounds, background) and themes. Compiled from source 2026-12-10 with Google NDK r31-beta1 (linux-arm64) + xPack arm-none-eabi-gcc 15.2.1; all host test suites passing (fm_cvbs_demod, analog_routes 23 modes, video_state, FM-S8, mod host tests). The installer's analog feature module is a retarget of OpenGoggles' to OpenDJI artifact names (`app/analog_feature_odji.py`).
- **[OpenGoggles](https://github.com/morrob955/OpenGoggles)** by Sluggy (MIT) — the one-click installer layout: GUI (`goggles_gui.py`), DUML session-root (`enable_adb.py`), boot-persistence design (`persist.sh`, `upgrade_test` saved-command payload, self-rearming trigger, unroot pipeline) and the on-device bring-up script (`bringup_on.sh`, retargeted here to build 32055 and the `s2_ap_hook_g3.bin` hook name).
- OpenDJI's own attribution acknowledges toolya/grom-labs (AGPL; DUML root command findings) and the natartos public LD_PRELOAD mod-loader pattern, among others — see their repo for the full chain.

Both upstream projects are MIT; this repository is MIT (see LICENSE) and preserves their notices. The bundled `app/libusb0.dll` is libusb-win32 (LGPL-2.1), md5 `1d8215f7f8cd02a553499b534ccfb4d5`.

Not affiliated with DJI. "DJI" and "Goggles" are trademarks of SZ DJI Technology Co., Ltd.

## Safety and brick-risk summary

- Writes go to `/cache` (wiped by factory reset / firmware update) and `/data/local/tmp` (plain files). The modem hook and staged modem images are **RAM-only** — power off restores stock radio firmware.
- The goggles' AP bootloader partitions and `env` are never written by this flow.
- A failed modem bring-up parks the modem in a recoverable RAM state: power-cycle clears it.
- If the modded UI crashes, `persist.sh` falls back to the stock UI automatically.
- DJI's dm-verity protects `/system`; nothing in this flow modifies it.
- Residual risk: this is community reverse-engineered code running on your radio. No hard-brick incidents recorded across the upstream projects to date, but the sample is small. Consider taking OpenDJI's verified read-only partition backup (`tools/safe-restore/safe_restore.py backup` in their repo) before your first install.

## Repository layout

```
Start GogglesRoot-OpenDJI.bat   double-click launcher
app/                            GUI, DUML root, analog install module, libusb0.dll
analog_bundle/                  compiled OpenDJI artifacts (hook, daemon, tools, mods, themes)
LICENSE                         MIT (with upstream copyright notices)
```

## Rebuilding from source

Everything in `analog_bundle/` is reproducible from the OpenDJI repo:

```bash
git clone https://github.com/lap87/OpenDJI
cd OpenDJI/sdr && ./build.sh          # needs arm-none-eabi-gcc + clang
cd ../mods && make CC=aarch64-linux-android28-clang all   # needs Android NDK
```

On an aarch64 Linux host, use the official NDK r31-beta1 (`android-ndk-r31-beta1-linux-arm64.zip`) — Google's older NDKs have no ARM64 Linux host builds.
