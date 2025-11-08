import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import subprocess
import threading
import os
import sys
import re
import shutil
import requests
import serial.tools.list_ports
import platform
from datetime import datetime
import io
import contextlib

# ==== CONFIG ====
DEFAULT_BAUD = "460800"
REGISTER_URL = "https://dev.api.limitless-lighting.co.uk/admin/register_device"  # Replace with your real API

# If you still want to read MAC with esptool directly
# ESPTOOL = "esptool.py"  # should be in PATH (ESP-IDF sets it)
ESPTOOL = [sys.executable, "-m", "esptool"]
IDF_EXPORT_SH = "export.sh"
IDF_EXPORT_BAT = "export.bat"


class ESPToolGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("ESP32-S3 Builder • Flasher • Register")
        self.root.geometry("780x600")

        # === State ===
        self.idf_dir = tk.StringVar()         # ESP-IDF root directory (contains export.sh/export.bat)
        self.project_dir = tk.StringVar()     # ESP-IDF project directory
        self.channel_var = tk.StringVar(value="1")  # "1" or "4"
        self.port_var = tk.StringVar()
        self.baud_var = tk.StringVar(value=DEFAULT_BAUD)

        # === Row 0: Serial ===
        tk.Label(root, text="Serial Port:").grid(row=0, column=0, padx=6, pady=6, sticky="e")
        self.port_menu = tk.OptionMenu(root, self.port_var, [])
        self.port_menu.config(width=28)
        self.port_menu.grid(row=0, column=1, padx=6, pady=6, sticky="w")
        tk.Button(root, text="🔄 Refresh Ports", command=self.refresh_ports).grid(row=0, column=2, padx=6, pady=6)

        tk.Label(root, text="Baud:").grid(row=0, column=3, padx=6, pady=6, sticky="e")
        tk.Entry(root, textvariable=self.baud_var, width=10).grid(row=0, column=4, padx=6, pady=6, sticky="w")

        # === Row 1: ESP-IDF dir ===
        tk.Label(root, text="ESP-IDF Dir:").grid(row=1, column=0, padx=6, pady=6, sticky="e")
        tk.Entry(root, textvariable=self.idf_dir, width=52).grid(row=1, column=1, columnspan=3, padx=6, pady=6, sticky="we")
        tk.Button(root, text="📁 Browse", command=self.select_idf_dir).grid(row=1, column=4, padx=6, pady=6)

        # === Row 2: Project dir ===
        tk.Label(root, text="Project Dir:").grid(row=2, column=0, padx=6, pady=6, sticky="e")
        tk.Entry(root, textvariable=self.project_dir, width=52).grid(row=2, column=1, columnspan=3, padx=6, pady=6, sticky="we")
        tk.Button(root, text="📁 Browse", command=self.select_project_dir).grid(row=2, column=4, padx=6, pady=6)

        # === Row 3: Channel selection ===
        tk.Label(root, text="Channel Variant:").grid(row=3, column=0, padx=6, pady=6, sticky="e")
        ch_frame = tk.Frame(root)
        ch_frame.grid(row=3, column=1, columnspan=2, sticky="w")
        tk.Radiobutton(ch_frame, text="1 channel", variable=self.channel_var, value="1").pack(side="left")
        tk.Radiobutton(ch_frame, text="4 channels", variable=self.channel_var, value="4").pack(side="left")

        # === Row 4: Actions ===
        self.build_btn = tk.Button(root, text="🛠️ Build Only", command=self.build_only)
        self.build_btn.grid(row=4, column=1, pady=8, sticky="e")

        self.flash_btn = tk.Button(root, text="🚀 Build, Flash & Register", command=self.build_flash_register)
        self.flash_btn.grid(row=4, column=2, pady=8, sticky="w")

        # === Row 5: Logs ===
        tk.Label(root, text="Logs:").grid(row=5, column=0, sticky="ne", padx=6)
        self.log_box = scrolledtext.ScrolledText(root, width=95, height=26)
        self.log_box.grid(row=5, column=1, columnspan=4, padx=6, pady=6)

        # Init
        self.refresh_ports()

    # ========= UI helpers =========
    def log(self, text):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_box.insert(tk.END, f"[{stamp}] {text}\n")
        self.log_box.see(tk.END)
        self.root.update()

    def _update_dropdown(self, menu, var, items):
        menu["menu"].delete(0, "end")
        for item in items:
            menu["menu"].add_command(label=item, command=lambda v=item: var.set(v))
        if items:
            var.set(items[0])

    def refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if not ports:
            ports = ["No ports found"]
        self._update_dropdown(self.port_menu, self.port_var, ports)
        self.log("🔌 Ports: " + ", ".join(ports))

    def select_idf_dir(self):
        path = filedialog.askdirectory(title="Select ESP-IDF root (contains export.sh / export.bat)")
        if path:
            self.idf_dir.set(path)

    def select_project_dir(self):
        path = filedialog.askdirectory(title="Select ESP-IDF Project directory")
        if path:
            self.project_dir.set(path)

    # ========= Core workflow =========
    def build_only(self):
        threading.Thread(target=self._do_build_only, daemon=True).start()

    def build_flash_register(self):
        threading.Thread(target=self._do_build_flash_register, daemon=True).start()

    def _disable_actions(self, disabled=True):
        state = "disabled" if disabled else "normal"
        self.build_btn.config(state=state)
        self.flash_btn.config(state=state)

    def _validate_basic(self, need_port=False):
        if not os.path.isdir(self.idf_dir.get().strip()):
            messagebox.showwarning("ESP-IDF missing", "Please select a valid ESP-IDF directory.")
            return False
        if not os.path.isdir(self.project_dir.get().strip()):
            messagebox.showwarning("Project missing", "Please select a valid ESP-IDF project directory.")
            return False
        if need_port:
            port = self.port_var.get().strip()
            if "No ports" in port or not port:
                messagebox.showwarning("No Port", "No serial port selected/detected.")
                return False
        return True

    def _do_build_only(self):
        if not self._validate_basic(need_port=False):
            return
        self._disable_actions(True)
        try:
            gh = self._find_or_inject_channel_define()
            self.log(f"✅ Channel set to {self.channel_var.get()} in: {gh}")

            self._idf_build()
            self.log("✅ Build finished.")
            messagebox.showinfo("Build", "Build completed successfully.")
        except Exception as e:
            self.log(f"❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            self._disable_actions(False)

    def _do_build_flash_register(self):
        if not self._validate_basic(need_port=True):
            return
        self._disable_actions(True)
        try:
            port = self.port_var.get().strip()
            baud = self.baud_var.get().strip()

            gh = self._find_or_inject_channel_define()
            self.log(f"✅ Channel set to {self.channel_var.get()} in: {gh}")

            self._idf_flash(port, baud)

            mac = self.get_mac(port)
            if not mac:
                raise Exception("MAC not found")
            self.register_device(mac, f"channel_{self.channel_var.get()}_build")
            self.log("✅ All done!")
            messagebox.showinfo("Done", "Build, flash and registration completed.")
        except Exception as e:
            self.log(f"❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            self._disable_actions(False)

    # ========= Channel define editing =========
    def _find_or_inject_channel_define(self):
        """
        Find globals.h in the project dir, ensure exactly one of CHANNEL_1 or CHANNEL_4 is defined.
        If neither is present, insert under 'Product selection' section.
        """
        proj = self.project_dir.get().strip()
        gh_path = None
        for root, _, files in os.walk(proj):
            for f in files:
                if f.lower() == "globals.h":
                    gh_path = os.path.join(root, f)
                    break
            if gh_path:
                break
        if not gh_path:
            raise FileNotFoundError("globals.h not found anywhere under the selected project directory.")

        # Backup once per session
        backup_path = gh_path + ".bak"
        try:
            if not os.path.exists(backup_path):
                shutil.copyfile(gh_path, backup_path)
        except Exception as e:
            self.log(f"⚠️ Could not create backup of globals.h: {e}")

        desired = self.channel_var.get().strip()
        desired_define = f"#define CHANNEL_{desired}"

        with open(gh_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Remove existing CHANNEL_1 / CHANNEL_4 defines and inject the desired one
        # Strategy: replace any line starting with '#define CHANNEL_1' or '#define CHANNEL_4'
        lines = content.splitlines()
        found_line_idx = None
        insert_after_idx = None

        prod_sel_re = re.compile(r"^\s*//\s*=====.*Product\s+selection.*=====\s*$", re.IGNORECASE)

        for i, line in enumerate(lines):
            if re.match(r"^\s*#\s*define\s+CHANNEL_(1|4)\b", line):
                lines[i] = ""  # clear; we'll reinsert exactly one
            if insert_after_idx is None and prod_sel_re.match(line):
                insert_after_idx = i

        # Remove extra blank lines
        lines = [ln for ln in lines if ln.strip() != ""]

        # Compute insertion index
        if insert_after_idx is not None and insert_after_idx < len(lines) - 1:
            idx = insert_after_idx + 1
        else:
            idx = 0  # top of file fallback

        # Ensure the desired define exists exactly once at (roughly) the product section
        # If there is already a correct define elsewhere (unlikely after purge), we still insert one cleanly
        lines.insert(idx, desired_define + "   // set by flashtool")

        new_content = "\n".join(lines) + "\n"

        with open(gh_path, "w", encoding="utf-8") as f:
            f.write(new_content)

        return gh_path

    # ========= Build / Flash via ESP-IDF =========
    def _idf_env_cmd(self):
        """
        Return a shell command prefix that activates ESP-IDF (export script)
        and leaves the shell ready to run idf.py (we will append commands with '&&').
        """
        idf = self.idf_dir.get().strip()
        system = platform.system().lower()
        if system == "windows":
            export = os.path.join(idf, IDF_EXPORT_BAT)
            if not os.path.isfile(export):
                raise FileNotFoundError(f"ESP-IDF export file not found: {export}")
            # Use cmd.exe with 'call' so environment persists in the same shell
            return f'cmd.exe /c "call \"{export}\" && '
        else:
            export = os.path.join(idf, IDF_EXPORT_SH)
            if not os.path.isfile(export):
                raise FileNotFoundError(f"ESP-IDF export file not found: {export}")
            # Use bash -lc to source and run in one login shell
            # We will close the trailing quote after appending the actual command.
            return f'bash -lc "source \\"{export}\\" && '

    def _idf_build(self):
        proj = self.project_dir.get().strip()
        prefix = self._idf_env_cmd()
        cmd = prefix + f'idf.py -C "{proj}" build"'
        self.log(f"🏗️ Building: {cmd}")
        self._run_streamed(cmd)

    def _idf_flash(self, port, baud):
        proj = self.project_dir.get().strip()
        prefix = self._idf_env_cmd()
        cmd = prefix + f'idf.py -C "{proj}" -p "{port}" -b {baud} flash"'
        self.log(f"⚡ Flashing: {cmd}")
        self._run_streamed(cmd)

    def _run_streamed(self, cmd):
        """
        Run a shell command and stream combined stdout/stderr into the log.
        """
        # shell=True is required because we built a full shell command line above
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, shell=True)
        for line in iter(process.stdout.readline, ''):
            if line:
                self.log(line.rstrip("\n"))
        process.stdout.close()
        ret = process.wait()
        if ret != 0:
            raise RuntimeError(f"Command failed with exit code {ret}")

    # ========= MAC + Registration =========


    def get_mac(self, port):
        """
        Run esptool in-process so it works from a single-file PyInstaller build.
        We call esptool.main([...]) and capture stdout to parse the MAC line.
        """
        self.log(f"🔍 Reading MAC address from {port}...")
        try:
            import esptool
        except Exception as e:
            self.log(f"❌ esptool import failed: {e}")
            raise

        # esptool.main([...]) will call sys.exit(); catch it.
        buf = io.StringIO()
        args = ["--port", port, "read_mac"]

        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                try:
                    esptool.main(args)  # may call sys.exit()
                except SystemExit as se:
                    # esptool uses sys.exit(status). 0 means success.
                    if getattr(se, "code", 0) not in (0, None):
                        raise
        except Exception as e:
            # Show everything esptool printed for easier debugging
            output = buf.getvalue()
            if output:
                self.log(output.rstrip())
            raise Exception(f"Failed to read MAC address: {e}")

        output = buf.getvalue()
        # Log the last few lines to help diagnose connection issues
        for line in output.strip().splitlines()[-10:]:
            self.log(line)

        # Typical line: "MAC: aa:bb:cc:dd:ee:ff"
        for line in output.splitlines():
            if "MAC:" in line:
                mac = line.split("MAC:")[-1].strip()
                # Normalize to lowercase, colon-separated
                mac = mac.replace("-", ":").lower()
                self.log(f"✅ MAC: {mac}")
                return mac

        raise Exception("MAC not found in esptool output")


    def register_device(self, mac, fw_name):
        self.log("🌐 Registering device...")
        deviceID = mac.lower().replace(":", "")
        payload = {
            "macAddress": mac,
            "deviceId": deviceID,
            "lists": {"firmware": fw_name}
        }
        try:
            response = requests.post(REGISTER_URL, json=payload, timeout=15)
            response.raise_for_status()
            self.log(f"✅ Device registered: {response.text[:300]}...")
        except Exception as e:
            self.log(f"❌ Registration failed: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = ESPToolGUI(root)
    root.mainloop()
