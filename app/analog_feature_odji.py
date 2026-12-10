#!/usr/bin/env python3
"""
analog_feature_odji.py — Analog FPV + ODJI menu install feature for the GUI.

This is a port of OpenGoggles' analog_feature.py, retargeted from the
OpenGoggles bundle to a freshly built OpenDJI artifact set:

  - hook binary is s2_ap_hook_g3.bin (OpenDJI build for G3 fw 01.00.1400)
  - menu mod is OpenDJI's mod_analog_menu.so (not mod_opengoggles.so)
  - extra mods shipped: mod_menu_inject.so, mod_sounds.so, mod_background.so
  - themes come from OpenDJI's analog-menu/themes (six palettes)
  - on-device ODJI_MODS_DIR layout identical (/data/local/tmp/odji/mods)

Root/persistence layer (DUML enable, SELinux flip, upgrade_test payload,
persist.sh) is unchanged from the OpenGoggles implementation — it is
independent original work and works the same regardless of which analog
bundle rides on top.

Firmware gate: the OpenDJI hook is built/verified against G3 fw 01.00.1400
(build 32055). Change FW_BUILD/FW_LABEL if you rebuild for another target.
"""
import os
import subprocess
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(BASE)

ON_DEVICE_DIR = "/data/local/tmp/odji"
BUNDLE = os.path.join(PARENT, "analog_bundle")

ARMED_CMD = "/system/bin/sh /cache/upgrade_test/persist.sh # upgrade_test"

FW_BUILD = "32055"
FW_LABEL = "v01.00.1400"

# key, on-device destination, chmod, candidate relative paths (bundle first).
ARTIFACTS = [
    ("die_probe",   "/data/local/tmp/die_probe",        "755",
     ["analog_bundle/die_probe"]),
    ("usb3ctl",     "/data/local/tmp/s2_usb3_ctl",      "755",
     ["analog_bundle/s2_usb3_ctl"]),
    ("hook",        "/data/local/tmp/s2_ap_hook_g3.bin", "644",
     ["analog_bundle/s2_ap_hook_g3.bin"]),
    ("daemon",      "/data/local/tmp/s2_sdr_daemon",    "755",
     ["analog_bundle/s2_sdr_daemon"]),
    ("bringup",     ON_DEVICE_DIR + "/bringup_on.sh",   "755",
     ["analog_bundle/bringup_on.sh"]),
    ("loader",      ON_DEVICE_DIR + "/libodji_loader.so", "644",
     ["analog_bundle/mods/libodji_loader.so"]),
    ("display_hook", ON_DEVICE_DIR + "/mods/mod_display_hook.so", "644",
     ["analog_bundle/mods/mod_display_hook.so"]),
    ("input_guard", ON_DEVICE_DIR + "/mods/mod_input_guard.so", "644",
     ["analog_bundle/mods/mod_input_guard.so"]),
    ("menu_inject", ON_DEVICE_DIR + "/mods/mod_menu_inject.so", "644",
     ["analog_bundle/mods/mod_menu_inject.so"]),
    ("analog_menu", ON_DEVICE_DIR + "/mods/mod_analog_menu.so", "644",
     ["analog_bundle/mods/mod_analog_menu.so"]),
    ("sdr_view",    ON_DEVICE_DIR + "/mods/mod_sdr_view.so", "644",
     ["analog_bundle/mods/mod_sdr_view.so"]),
    ("sounds",      ON_DEVICE_DIR + "/mods/mod_sounds.so", "644",
     ["analog_bundle/mods/mod_sounds.so"]),
    ("background",  ON_DEVICE_DIR + "/mods/mod_background.so", "644",
     ["analog_bundle/mods/mod_background.so"]),
]

THEMES = ["dji-dark", "ember", "ice", "kestrel", "mono", "violet"]
THEME_SRC = [os.path.join(BUNDLE, "themes")]

STEP_TITLES = [
    "Check goggles + firmware",
    "Unlock SELinux",
    "Push analog runtime",
    "Bring up Sparrow2 hook",
    "Install ODJI menu + UI",
    "Arm boot persistence",
    "Verify analog stack",
]

UNROOT_STEP_TITLES = [
    "Check connection",
    "Stop analog + restore stock agent",
    "Stop modded UI",
    "Remove analog files",
    "Restore stock UI",
    "Remove boot persistence",
    "Verify stock state",
]


def firmware_info(adb):
    inc = _sh(adb, "getprop ro.build.version.incremental")
    return {"build": inc, "ok": inc == FW_BUILD, "label": FW_LABEL}


def _resolve(cands):
    for rel in cands:
        p = os.path.join(PARENT, rel)
        if os.path.exists(p):
            return p
    return None


def resolve(key):
    for k, _dst, _mode, cands in ARTIFACTS:
        if k == key:
            return _resolve(cands)
    return None


def theme_src_dir():
    return THEME_SRC[0] if os.path.isdir(THEME_SRC[0]) else None


def pieces():
    out = {k: (_resolve(c) is not None) for k, _d, _m, c in ARTIFACTS}
    out["themes"] = theme_src_dir() is not None
    return out


def ready():
    return all(pieces().values())


def missing():
    return [k for k, v in pieces().items() if not v]


def _sh(adb, cmd, timeout=30):
    try:
        r = subprocess.run([adb, "shell", cmd],
                           capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip()
    except Exception:
        return ""


def device_state(adb):
    d = ON_DEVICE_DIR
    out = _sh(adb,
              "echo D:$(pidof s2_sdr_daemon); "
              "echo O:$([ -f %s/analog-on ] && echo 1); "
              "echo A:$([ -f %s/hook-autostart ] && echo 1); "
              "echo M:$([ -f %s/mods/mod_analog_menu.so ] && echo 1); "
              "echo U:$(pidof dji_glasses)" % (d, d, d))
    st = {"daemon": "", "analog_on": False, "autostart": False,
          "mods": False, "ui": ""}
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("D:"):
            st["daemon"] = line[2:].strip()
        elif line.startswith("O:"):
            st["analog_on"] = line[2:].strip() == "1"
        elif line.startswith("A:"):
            st["autostart"] = line[2:].strip() == "1"
        elif line.startswith("M:"):
            st["mods"] = line[2:].strip() == "1"
        elif line.startswith("U:"):
            st["ui"] = line[2:].strip()
    return st


def _push(adb, src, dst, log):
    r = subprocess.run([adb, "push", src, dst],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        log("push failed %s: %s" % (src, (r.stderr or r.stdout).strip()[:160]))
        return False
    return True


def _arm_trigger(adb, log):
    cmd_bytes = ARMED_CMD.encode()
    tag = "upgrade_tag:client_saved_cmd_size\nvalue:0x%x\n" % len(cmd_bytes)
    tmp = os.path.join(tempfile.gettempdir(), "g3_odji_arm")
    os.makedirs(tmp, exist_ok=True)
    p_tag = os.path.join(tmp, "upgrade_info")
    p_blk = os.path.join(tmp, "UP_INFO_BLK_UP_TEST_SAVED_CMD")
    with open(p_tag, "w", newline="\n") as f:
        f.write(tag)
    with open(p_blk, "wb") as f:
        f.write(cmd_bytes)
    ok = True
    for src, dst in ((p_tag, "/cache/upgrade_test/upgrade_info"),
                     (p_blk, "/cache/upgrade_test/UP_INFO_BLK_UP_TEST_SAVED_CMD")):
        if not _push(adb, src, dst, log):
            ok = False
    return ok


def install(adb, log, step, done, force=False, persist_sh=None):
    import time
    try:
        step(0, "run", "Looking for the goggles on adb...")
        if not _wait_adb(adb, log):
            step(0, "fail", "No adb connection")
            done(False, "Goggles not reachable on adb. Plug them in, power them "
                       "on, and make sure root is installed first.")
            return
        step(0, "ok", "Goggles reachable")
        log("Goggles reachable on adb.")

        fw = firmware_info(adb)
        if not fw["ok"]:
            step(0, "fail", "Firmware %s" % (fw["build"] or "unknown"))
            done(False, "FIRMWARE: goggles are on build %s; the OpenDJI hook is "
                       "built for %s (build %s). Update or downgrade the "
                       "firmware with DJI Assistant 2 first, then reinstall."
                       % (fw["build"] or "unknown", FW_LABEL, FW_BUILD))
            return
        log("Firmware %s (build %s) - OK for the OpenDJI hook."
            % (FW_LABEL, FW_BUILD))

        if not ready():
            miss = ", ".join(missing())
            step(0, "fail", "Missing artifacts: " + miss)
            done(False, "Analog artifacts are missing from the bundle: "
                       + miss + ". Re-download the package.")
            return

        step(1, "run", "Unlocking SELinux if needed...")
        v = _sh(adb, "busybox devmem 0x17B6648 32")
        if v == "0x01000100":
            _sh(adb, "busybox devmem 0x17B6649 8 0x00")
        enforce = _sh(adb, "getenforce")
        if enforce not in ("Permissive", "0"):
            step(1, "fail", "SELinux still enforcing")
            done(False, "Could not unlock SELinux (state: %s)." % enforce)
            return
        step(1, "ok", "Permissive")
        log("SELinux: %s." % enforce)

        step(2, "run", "Pushing analog runtime to the goggles...")
        _sh(adb, "mkdir -p %s/mods %s/themes /data/local/tmp"
             % (ON_DEVICE_DIR, ON_DEVICE_DIR))
        for key, dst, mode, _c in ARTIFACTS:
            src = resolve(key)
            log("push %s -> %s" % (os.path.basename(src), dst))
            if not _push(adb, src, dst, log):
                step(2, "fail", "Push failed: " + key)
                done(False, "Failed to push %s to the goggles." % key)
                return
        _sh(adb, "chmod 755 /data/local/tmp/die_probe /data/local/tmp/"
                 "s2_usb3_ctl /data/local/tmp/s2_sdr_daemon "
                 + ON_DEVICE_DIR + "/bringup_on.sh; chmod 644 "
                 + ON_DEVICE_DIR + "/s2_ap_hook_g3.bin "
                 + ON_DEVICE_DIR + "/libodji_loader.so "
                 + ON_DEVICE_DIR + "/mods/*.so")
        tdir = theme_src_dir()
        for th in THEMES:
            src = os.path.join(tdir, th)
            if os.path.isdir(src):
                _push(adb, src, "%s/themes/%s" % (ON_DEVICE_DIR, th), log)
        step(2, "ok", "Runtime installed")
        log("Analog runtime + mods pushed.")

        step(3, "run", "Bringing up the Sparrow2 hook (~1 min)...")
        st = device_state(adb)
        if st["daemon"] and not force:
            step(3, "ok", "Hook already up (daemon running)")
            log("Sparrow2 hook already up (daemon pid %s) - skipping bring-up."
                % st["daemon"])
        else:
            log("Running on-device bring-up (gpio reset + modem re-flash)...")
            try:
                r = subprocess.run(
                    [adb, "shell",
                     "/system/bin/sh %s/bringup_on.sh" % ON_DEVICE_DIR],
                    capture_output=True, text=True, timeout=420)
            except Exception as e:
                r = None
                log("bringup exception: %s" % e)
            tail = _sh(adb, "tail -n 8 %s/bringup-on.log" % ON_DEVICE_DIR)
            for line in tail.splitlines():
                if line.strip():
                    log("  bringup: " + line.strip())
            ok = r is not None and r.returncode == 0 and "bring-up OK" in tail
            if not ok:
                step(3, "fail", "Bring-up failed")
                done(False, "Modem bring-up failed. The goggles are safe: a "
                            "power cycle restores stock. See the log above.")
                return
            step(3, "ok", "Hook up")
            log("Bring-up OK; daemon + tune queued by bringup_on.sh.")

        step(4, "run", "Installing ODJI UI + restarting...")
        log("Restarting the stock UI under the mod loader...")
        # A deliberate reinstall is user consent: clear the loader crash
        # guard so repeated test reboots cannot leave mods silently disabled.
        _sh(adb, "rm -f %s/DISABLED %s/state %s/main.lock %s/bringup-skip"
                 % (ON_DEVICE_DIR, ON_DEVICE_DIR, ON_DEVICE_DIR, ON_DEVICE_DIR))
        _sh(adb, "pid=$(pidof dji_glasses); setprop dji.glasses_service 0; "
                 "[ -n \"$pid\" ] && kill $pid; "
                 "i=0; while pidof dji_glasses >/dev/null && [ $i -lt 50 ]; "
                 "do sleep 0.1; i=$((i+1)); done; "
                 "pidof dji_glasses >/dev/null && { kill -9 "
                 "$(pidof dji_glasses); sleep 1; }; true")
        _sh(adb, "ODJI_MODS_DIR=%s/mods "
                 "LD_PRELOAD=%s/libodji_loader.so:%s/mods/"
                 "mod_display_hook.so:%s/mods/mod_input_guard.so "
                 "setsid /system/bin/dji_glasses -g -f "
                 ">>%s/odji-ui.log 2>&1 </dev/null &"
                 % (ON_DEVICE_DIR, ON_DEVICE_DIR, ON_DEVICE_DIR,
                    ON_DEVICE_DIR, ON_DEVICE_DIR))
        time.sleep(6)
        if not _sh(adb, "pidof dji_glasses"):
            step(4, "fail", "Mod UI failed to start")
            done(False, "The mod UI failed to start (see odji-ui.log on the "
                       "goggles). Stock digital may need a power cycle.")
            return
        step(4, "ok", "ODJI menu live")
        log("ODJI UI running.")

        # VIDEO RE-INIT (G3, 2026-12-10): killing a UI that was actively
        # streaming digital video leaves the media service streaming to the
        # dead instance's channel -- the relaunched UI renders OSD but the
        # video area stays black until a reboot (live observation right after
        # a reinstall). Re-init the modem the same way the bring-up rollback
        # does: gpio0 pulse to BootROM, stock agent re-init. The RF link
        # re-establishes against the NEW UI, so digital video returns
        # immediately. Cost: the modem is unhooked, so analog capability
        # returns on the next boot when bring-up runs again -- acceptable,
        # because a reboot is what the old flow required anyway.
        step(4, "run", "Re-initializing the video path (~15 s)...")
        _sh(adb,
            "pkill -x s2_sdr_daemon 2>/dev/null; sleep 0.5; "
            "echo 0 > /sys/class/gpio/gpio0/value 2>/dev/null; "
            "usleep 20000; echo 1 > /sys/class/gpio/gpio0/value 2>/dev/null; "
            "setprop dji.sdrs_agent_service 0 2>/dev/null; sleep 1; "
            "setprop dji.sdrs_agent_service 1 2>/dev/null; sleep 12; true")
        step(4, "ok", "Video path re-initialized (digital live; analog returns "
                      "after the next power cycle)")

        step(5, "run", "Arming boot persistence...")
        _sh(adb, "mkdir -p /cache/upgrade_test")
        armed = (_sh(adb, "[ -f /cache/upgrade_test/UP_INFO_BLK_UP_TEST_SAVED_"
                          "CMD ] && echo Y") == "Y" and
                 _sh(adb, "[ -s /cache/upgrade_test/upgrade_info ] && echo Y")
                 == "Y")
        if persist_sh:
            tmp = os.path.join(tempfile.gettempdir(), "g3_odji_persist.sh")
            with open(tmp, "w", newline="\n") as f:
                f.write(persist_sh)
            if not _push(adb, tmp, "/cache/upgrade_test/persist.sh", log):
                step(5, "fail", "persist.sh push failed")
                done(False, "Failed to deploy persist.sh.")
                return
            _sh(adb, "chmod 755 /cache/upgrade_test/persist.sh")
        if not armed:
            log("Root trigger files missing - re-arming the boot trigger.")
            if not _arm_trigger(adb, log):
                step(5, "fail", "Trigger re-arm failed")
                done(False, "Boot trigger files were missing and the re-arm "
                           "failed. Click Root Goggles again.")
                return
        _sh(adb, "touch %s/hook-autostart" % ON_DEVICE_DIR)
        # RF spectrum/waterfall overlay is AVAILABLE by default: it only draws
        # while the daemon is in ANALOG/SCAN mode with the menu closed, so it
        # never covers live digital video. Clear any stale sdr-view-off flag
        # left by older installs. (Manual override: to force the overlay off,
        # recreate the flag with: touch /data/local/tmp/odji/sdr-view-off.)
        _sh(adb, "rm -f %s/sdr-view-off" % ON_DEVICE_DIR)
        _sh(adb, "sync")
        step(5, "ok", "Boot hook armed")
        log("Boot persistence: persist.sh + hook-autostart marker in place.")

        step(6, "run", "Verifying...")
        time.sleep(3)
        st = device_state(adb)
        # Post-install the daemon is intentionally NOT running: step 4's video
        # re-init kills it and unhooks the modem so digital runs on a cleanly
        # re-initialized stock agent (v1.0.8+). The boot hook restarts the hook
        # + daemon on the next power cycle. Verify the install artifacts and
        # the running UI instead of demanding a daemon that by design is dead.
        if not st["ui"] or not st["mods"] or not st["autostart"]:
            step(6, "fail", "Verify failed")
            done(False, "Analog installed but verification failed "
                       "(ui=%s mods=%s autostart=%s). Check the log."
                       % (st["ui"] or "none", "yes" if st["mods"] else "no",
                          "yes" if st["autostart"] else "no"))
            return
        step(6, "ok", "Analog stack verified")
        done(True, "Analog FPV + ODJI menu installed. Digital video is live "
                   "now; the analog hook + daemon come online after ONE "
                   "power cycle (boot hook re-arms itself every power cycle "
                   "- no PC needed after this click).")
    except Exception as e:
        log("ERROR: %s" % e)
        done(False, "Unexpected error: %s" % e)


def _unroot_paths():
    return [ON_DEVICE_DIR,
            "/data/local/tmp/die_probe",
            "/data/local/tmp/s2_usb3_ctl",
            "/data/local/tmp/s2_ap_hook_g3.bin",
            "/data/local/tmp/s2_sdr_daemon"]


def _unroot_cache_paths():
    return ["/cache/upgrade_test/persist.sh",
            "/cache/upgrade_test/upgrade_info",
            "/cache/upgrade_test/UP_INFO_BLK_UP_TEST_SAVED_CMD",
            "/cache/upgrade_test/persist_proof_ok",
            "/cache/upgrade_test/upgrade_info_temp",
            "/cache/upgrade_test/persist.log",
            "/cache/upgrade_test/stock-ui.log"]


def unroot(adb, log, step, done):
    import time
    try:
        step(0, "run", "Looking for the goggles on adb...")
        if not _wait_adb(adb, log):
            step(0, "fail", "No adb connection")
            done(False, "Goggles not reachable on adb. Plug them in and power "
                       "them on.")
            return
        step(0, "ok", "Goggles reachable")
        log("Goggles reachable on adb.")

        step(1, "run", "Stopping the analog daemon...")
        _sh(adb, "pkill -x s2_sdr_daemon 2>/dev/null; "
                 "rm -f %s/analog-on %s/sdr-canvas.bin %s/analog.cmd "
                 "%s/analog.keycmd %s/analog-shot" % ((ON_DEVICE_DIR,) * 5))
        _sh(adb, "setprop dji.sdrs_agent_service 1")
        step(1, "ok", "Analog stopped")
        log("Daemon stopped; stock SDR agent service restored.")

        step(2, "run", "Stopping the modded UI...")
        _sh(adb, "pid=$(pidof dji_glasses); setprop dji.glasses_service 0; "
                 "[ -n \"$pid\" ] && kill $pid; "
                 "i=0; while pidof dji_glasses >/dev/null && [ $i -lt 50 ]; "
                 "do sleep 0.1; i=$((i+1)); done; "
                 "pidof dji_glasses >/dev/null && { kill -9 "
                 "$(pidof dji_glasses); sleep 1; }; true")
        step(2, "ok", "UI stopped")
        log("UI stopped so the mods cannot rewrite the analog files.")

        step(3, "run", "Removing analog files...")
        _sh(adb, "rm -rf %s" % " ".join(_unroot_paths()))
        step(3, "ok", "Files removed")
        log("Analog runtime, mods, themes and flags deleted.")

        step(4, "run", "Restoring the stock UI...")
        _sh(adb, "setsid /system/bin/dji_glasses -g -f "
                 ">/dev/null 2>&1 </dev/null &")
        time.sleep(5)
        if not _sh(adb, "pidof dji_glasses"):
            step(4, "fail", "Stock UI failed to start")
            done(False, "Could not restart the stock UI. Power-cycle the "
                       "goggles to get it back.")
            return
        step(4, "ok", "Stock UI running")
        log("Stock UI relaunched without the mod loader.")

        step(5, "run", "Removing boot persistence...")
        _sh(adb, "rm -f %s" % " ".join(_unroot_cache_paths()))
        _sh(adb, "sync")
        step(5, "ok", "Boot trigger disarmed")
        log("persist.sh, trigger files and logs deleted from /cache.")

        step(6, "run", "Verifying...")
        odji_left = _sh(adb, "ls %s 2>/dev/null" % ON_DEVICE_DIR)
        cache_left = _sh(
            adb, "[ -f /cache/upgrade_test/persist.sh ] && echo persist.sh; "
                 "[ -f /cache/upgrade_test/UP_INFO_BLK_UP_TEST_SAVED_CMD ] "
                 "&& echo trigger_blk; "
                 "[ -s /cache/upgrade_test/upgrade_info ] && echo upgrade_info; "
                 "[ -f /cache/upgrade_test/persist.log ] && echo persist.log; "
                 "[ -f /cache/upgrade_test/persist_proof_ok ] && echo proof; "
                 "[ -f /cache/upgrade_test/stock-ui.log ] && echo stock-ui.log")
        daemon = _sh(adb, "pidof s2_sdr_daemon")
        ui = _sh(adb, "pidof dji_glasses")
        if odji_left.strip() or cache_left.strip() or daemon or not ui:
            step(6, "fail", "Verify failed")
            done(False, "Something survived the cleanup (odji=[%s] cache=[%s] "
                       "daemon=%s ui=%s). Re-run unroot or power-cycle."
                       % (odji_left.replace("\n", " ").strip() or "-",
                          cache_left.replace("\n", " ").strip() or "-",
                          daemon or "none", ui or "none"))
            return
        step(6, "ok", "Stock state verified")
        done(True, "Unrooted: root payload, analog stack and boot trigger "
                   "removed; stock UI restored. The modem hook is RAM-only - "
                   "power-cycle the goggles once for a fully clean stock "
                   "state.")
    except Exception as e:
        log("ERROR: %s" % e)
        done(False, "Unexpected error: %s" % e)


def _wait_adb(adb, log, timeout=90):
    import time
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            lst = subprocess.run([adb, "devices"],
                                 capture_output=True, text=True,
                                 timeout=10).stdout
        except Exception:
            lst = ""
        if any(l.strip().endswith("device") for l in lst.splitlines()[1:]):
            return True
        time.sleep(2)
    return False
