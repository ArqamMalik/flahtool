# import tkinter as tk
# from tkinter import filedialog, messagebox, scrolledtext
# import subprocess
# import threading
# import os
# import sys
# import re
# import shutil
# import requests
# import serial.tools.list_ports
# import platform
# from datetime import datetime
# import io
# import contextlib

# # ==== CONFIG ====
# DEFAULT_BAUD = "460800"
# REGISTER_URL = "https://dev.api.limitless-lighting.co.uk/admin/register_device"  # Replace with your real API

# # If you still want to read MAC with esptool directly
# # ESPTOOL = "esptool.py"  # should be in PATH (ESP-IDF sets it)
# ESPTOOL = [sys.executable, "-m", "esptool"]
# IDF_EXPORT_SH = "export.sh"
# IDF_EXPORT_BAT = "export.bat"


# class ESPToolGUI:
#     def __init__(self, root):
#         self.root = root
#         self.root.title("ESP32-S3 Builder • Flasher • Register")
#         self.root.geometry("780x600")

#         # === State ===
#         self.idf_dir = tk.StringVar()         # ESP-IDF root directory (contains export.sh/export.bat)
#         self.project_dir = tk.StringVar()     # ESP-IDF project directory
#         self.channel_var = tk.StringVar(value="1")  # "1" or "4"
#         self.port_var = tk.StringVar()
#         self.baud_var = tk.StringVar(value=DEFAULT_BAUD)

#         # === Row 0: Serial ===
#         tk.Label(root, text="Serial Port:").grid(row=0, column=0, padx=6, pady=6, sticky="e")
#         self.port_menu = tk.OptionMenu(root, self.port_var, [])
#         self.port_menu.config(width=28)
#         self.port_menu.grid(row=0, column=1, padx=6, pady=6, sticky="w")
#         tk.Button(root, text="🔄 Refresh Ports", command=self.refresh_ports).grid(row=0, column=2, padx=6, pady=6)

#         tk.Label(root, text="Baud:").grid(row=0, column=3, padx=6, pady=6, sticky="e")
#         tk.Entry(root, textvariable=self.baud_var, width=10).grid(row=0, column=4, padx=6, pady=6, sticky="w")

#         # === Row 1: ESP-IDF dir ===
#         tk.Label(root, text="ESP-IDF Dir:").grid(row=1, column=0, padx=6, pady=6, sticky="e")
#         tk.Entry(root, textvariable=self.idf_dir, width=52).grid(row=1, column=1, columnspan=3, padx=6, pady=6, sticky="we")
#         tk.Button(root, text="📁 Browse", command=self.select_idf_dir).grid(row=1, column=4, padx=6, pady=6)

#         # === Row 2: Project dir ===
#         tk.Label(root, text="Project Dir:").grid(row=2, column=0, padx=6, pady=6, sticky="e")
#         tk.Entry(root, textvariable=self.project_dir, width=52).grid(row=2, column=1, columnspan=3, padx=6, pady=6, sticky="we")
#         tk.Button(root, text="📁 Browse", command=self.select_project_dir).grid(row=2, column=4, padx=6, pady=6)

#         # === Row 3: Channel selection ===
#         tk.Label(root, text="Channel Variant:").grid(row=3, column=0, padx=6, pady=6, sticky="e")
#         ch_frame = tk.Frame(root)
#         ch_frame.grid(row=3, column=1, columnspan=2, sticky="w")
#         tk.Radiobutton(ch_frame, text="1 channel", variable=self.channel_var, value="1").pack(side="left")
#         tk.Radiobutton(ch_frame, text="4 channels", variable=self.channel_var, value="4").pack(side="left")

#         # === Row 4: Actions ===
#         self.build_btn = tk.Button(root, text="🛠️ Build Only", command=self.build_only)
#         self.build_btn.grid(row=4, column=1, pady=8, sticky="e")

#         self.flash_btn = tk.Button(root, text="🚀 Build, Flash & Register", command=self.build_flash_register)
#         self.flash_btn.grid(row=4, column=2, pady=8, sticky="w")

#         # === Row 5: Logs ===
#         tk.Label(root, text="Logs:").grid(row=5, column=0, sticky="ne", padx=6)
#         self.log_box = scrolledtext.ScrolledText(root, width=95, height=26)
#         self.log_box.grid(row=5, column=1, columnspan=4, padx=6, pady=6)

#         # Init
#         self.refresh_ports()

#     # ========= UI helpers =========
#     def log(self, text):
#         stamp = datetime.now().strftime("%H:%M:%S")
#         self.log_box.insert(tk.END, f"[{stamp}] {text}\n")
#         self.log_box.see(tk.END)
#         self.root.update()

#     def _update_dropdown(self, menu, var, items):
#         menu["menu"].delete(0, "end")
#         for item in items:
#             menu["menu"].add_command(label=item, command=lambda v=item: var.set(v))
#         if items:
#             var.set(items[0])

#     def refresh_ports(self):
#         ports = [p.device for p in serial.tools.list_ports.comports()]
#         if not ports:
#             ports = ["No ports found"]
#         self._update_dropdown(self.port_menu, self.port_var, ports)
#         self.log("🔌 Ports: " + ", ".join(ports))

#     def select_idf_dir(self):
#         path = filedialog.askdirectory(title="Select ESP-IDF root (contains export.sh / export.bat)")
#         if path:
#             self.idf_dir.set(path)

#     def select_project_dir(self):
#         path = filedialog.askdirectory(title="Select ESP-IDF Project directory")
#         if path:
#             self.project_dir.set(path)

#     # ========= Core workflow =========
#     def build_only(self):
#         threading.Thread(target=self._do_build_only, daemon=True).start()

#     def build_flash_register(self):
#         threading.Thread(target=self._do_build_flash_register, daemon=True).start()

#     def _disable_actions(self, disabled=True):
#         state = "disabled" if disabled else "normal"
#         self.build_btn.config(state=state)
#         self.flash_btn.config(state=state)

#     def _validate_basic(self, need_port=False):
#         if not os.path.isdir(self.idf_dir.get().strip()):
#             messagebox.showwarning("ESP-IDF missing", "Please select a valid ESP-IDF directory.")
#             return False
#         if not os.path.isdir(self.project_dir.get().strip()):
#             messagebox.showwarning("Project missing", "Please select a valid ESP-IDF project directory.")
#             return False
#         if need_port:
#             port = self.port_var.get().strip()
#             if "No ports" in port or not port:
#                 messagebox.showwarning("No Port", "No serial port selected/detected.")
#                 return False
#         return True

#     def _do_build_only(self):
#         if not self._validate_basic(need_port=False):
#             return
#         self._disable_actions(True)
#         try:
#             gh = self._find_or_inject_channel_define()
#             self.log(f"✅ Channel set to {self.channel_var.get()} in: {gh}")

#             self._idf_build()
#             self.log("✅ Build finished.")
#             messagebox.showinfo("Build", "Build completed successfully.")
#         except Exception as e:
#             self.log(f"❌ Error: {e}")
#             messagebox.showerror("Error", str(e))
#         finally:
#             self._disable_actions(False)

#     def _do_build_flash_register(self):
#         if not self._validate_basic(need_port=True):
#             return
#         self._disable_actions(True)
#         try:
#             port = self.port_var.get().strip()
#             baud = self.baud_var.get().strip()

#             gh = self._find_or_inject_channel_define()
#             self.log(f"✅ Channel set to {self.channel_var.get()} in: {gh}")

#             self._idf_flash(port, baud)

#             mac = self.get_mac(port)
#             if not mac:
#                 raise Exception("MAC not found")
#             self.register_device(mac, f"channel_{self.channel_var.get()}_build")
#             self.log("✅ All done!")
#             messagebox.showinfo("Done", "Build, flash and registration completed.")
#         except Exception as e:
#             self.log(f"❌ Error: {e}")
#             messagebox.showerror("Error", str(e))
#         finally:
#             self._disable_actions(False)

#     # ========= Channel define editing =========
#     def _find_or_inject_channel_define(self):
#         """
#         Find globals.h in the project dir, ensure exactly one of CHANNEL_1 or CHANNEL_4 is defined.
#         If neither is present, insert under 'Product selection' section.
#         """
#         proj = self.project_dir.get().strip()
#         gh_path = None
#         for root, _, files in os.walk(proj):
#             for f in files:
#                 if f.lower() == "globals.h":
#                     gh_path = os.path.join(root, f)
#                     break
#             if gh_path:
#                 break
#         if not gh_path:
#             raise FileNotFoundError("globals.h not found anywhere under the selected project directory.")

#         # Backup once per session
#         backup_path = gh_path + ".bak"
#         try:
#             if not os.path.exists(backup_path):
#                 shutil.copyfile(gh_path, backup_path)
#         except Exception as e:
#             self.log(f"⚠️ Could not create backup of globals.h: {e}")

#         desired = self.channel_var.get().strip()
#         desired_define = f"#define CHANNEL_{desired}"

#         with open(gh_path, "r", encoding="utf-8") as f:
#             content = f.read()

#         # Remove existing CHANNEL_1 / CHANNEL_4 defines and inject the desired one
#         # Strategy: replace any line starting with '#define CHANNEL_1' or '#define CHANNEL_4'
#         lines = content.splitlines()
#         found_line_idx = None
#         insert_after_idx = None

#         prod_sel_re = re.compile(r"^\s*//\s*=====.*Product\s+selection.*=====\s*$", re.IGNORECASE)

#         for i, line in enumerate(lines):
#             if re.match(r"^\s*#\s*define\s+CHANNEL_(1|4)\b", line):
#                 lines[i] = ""  # clear; we'll reinsert exactly one
#             if insert_after_idx is None and prod_sel_re.match(line):
#                 insert_after_idx = i

#         # Remove extra blank lines
#         lines = [ln for ln in lines if ln.strip() != ""]

#         # Compute insertion index
#         if insert_after_idx is not None and insert_after_idx < len(lines) - 1:
#             idx = insert_after_idx + 1
#         else:
#             idx = 0  # top of file fallback

#         # Ensure the desired define exists exactly once at (roughly) the product section
#         # If there is already a correct define elsewhere (unlikely after purge), we still insert one cleanly
#         lines.insert(idx, desired_define + "   // set by flashtool")

#         new_content = "\n".join(lines) + "\n"

#         with open(gh_path, "w", encoding="utf-8") as f:
#             f.write(new_content)

#         return gh_path

#     # ========= Build / Flash via ESP-IDF =========
#     def _idf_env_cmd(self):
#         """
#         Return a shell command prefix that activates ESP-IDF (export script)
#         and leaves the shell ready to run idf.py (we will append commands with '&&').
#         """
#         idf = self.idf_dir.get().strip()
#         system = platform.system().lower()
#         if system == "windows":
#             export = os.path.join(idf, IDF_EXPORT_BAT)
#             if not os.path.isfile(export):
#                 raise FileNotFoundError(f"ESP-IDF export file not found: {export}")
#             # Use cmd.exe with 'call' so environment persists in the same shell
#             return f'cmd.exe /c "call \"{export}\" && '
#         else:
#             export = os.path.join(idf, IDF_EXPORT_SH)
#             if not os.path.isfile(export):
#                 raise FileNotFoundError(f"ESP-IDF export file not found: {export}")
#             # Use bash -lc to source and run in one login shell
#             # We will close the trailing quote after appending the actual command.
#             return f'bash -lc "source \\"{export}\\" && '

#     def _idf_build(self):
#         proj = self.project_dir.get().strip()
#         prefix = self._idf_env_cmd()
#         cmd = prefix + f'idf.py -C "{proj}" build"'
#         self.log(f"🏗️ Building: {cmd}")
#         self._run_streamed(cmd)

#     def _idf_flash(self, port, baud):
#         proj = self.project_dir.get().strip()
#         prefix = self._idf_env_cmd()
#         cmd = prefix + f'idf.py -C "{proj}" -p "{port}" -b {baud} flash"'
#         self.log(f"⚡ Flashing: {cmd}")
#         self._run_streamed(cmd)

#     def _run_streamed(self, cmd):
#         """
#         Run a shell command and stream combined stdout/stderr into the log.
#         """
#         # shell=True is required because we built a full shell command line above
#         process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, shell=True)
#         for line in iter(process.stdout.readline, ''):
#             if line:
#                 self.log(line.rstrip("\n"))
#         process.stdout.close()
#         ret = process.wait()
#         if ret != 0:
#             raise RuntimeError(f"Command failed with exit code {ret}")

#     # ========= MAC + Registration =========


#     def get_mac(self, port):
#         """
#         Run esptool in-process so it works from a single-file PyInstaller build.
#         We call esptool.main([...]) and capture stdout to parse the MAC line.
#         """
#         self.log(f"🔍 Reading MAC address from {port}...")
#         try:
#             import esptool
#         except Exception as e:
#             self.log(f"❌ esptool import failed: {e}")
#             raise

#         # esptool.main([...]) will call sys.exit(); catch it.
#         buf = io.StringIO()
#         args = ["--port", port, "read_mac"]

#         try:
#             with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
#                 try:
#                     esptool.main(args)  # may call sys.exit()
#                 except SystemExit as se:
#                     # esptool uses sys.exit(status). 0 means success.
#                     if getattr(se, "code", 0) not in (0, None):
#                         raise
#         except Exception as e:
#             # Show everything esptool printed for easier debugging
#             output = buf.getvalue()
#             if output:
#                 self.log(output.rstrip())
#             raise Exception(f"Failed to read MAC address: {e}")

#         output = buf.getvalue()
#         # Log the last few lines to help diagnose connection issues
#         for line in output.strip().splitlines()[-10:]:
#             self.log(line)

#         # Typical line: "MAC: aa:bb:cc:dd:ee:ff"
#         for line in output.splitlines():
#             if "MAC:" in line:
#                 mac = line.split("MAC:")[-1].strip()
#                 # Normalize to lowercase, colon-separated
#                 mac = mac.replace("-", ":").lower()
#                 self.log(f"✅ MAC: {mac}")
#                 return mac

#         raise Exception("MAC not found in esptool output")


#     def register_device(self, mac, fw_name):
#         self.log("🌐 Registering device...")
#         deviceID = mac.lower().replace(":", "")
#         payload = {
#             "macAddress": mac,
#             "deviceId": deviceID,
#             "lists": {"firmware": fw_name}
#         }
#         try:
#             response = requests.post(REGISTER_URL, json=payload, timeout=15)
#             response.raise_for_status()
#             self.log(f"✅ Device registered: {response.text[:300]}...")
#         except Exception as e:
#             self.log(f"❌ Registration failed: {e}")


# if __name__ == "__main__":
#     root = tk.Tk()
#     app = ESPToolGUI(root)
#     root.mainloop()


import os
import sys
import io
import re
import shutil
import queue
import platform
import threading
import subprocess
import contextlib
from datetime import datetime

import tkinter as tk
from tkinter import filedialog, messagebox

import requests
import serial.tools.list_ports

# --- Prefer ttkbootstrap for modern UI; fall back to ttk ---
try:
    import ttkbootstrap as tb
    from ttkbootstrap.widgets.scrolled import ScrolledText as TBScrolledText
    BOOTSTRAP = True
except Exception:
    BOOTSTRAP = False
    tb = None
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText

# =========================
# CONFIG
# =========================
APP_NAME = "ESP32-S3-Builder"
DEFAULT_BAUD = "460800"
REGISTER_URL = "https://dev.api.limitless-lighting.co.uk/admin/register_device"

# If esp-idf is missing, do we attempt to clone? (recommended: False for production)
ALLOW_FALLBACK_CLONE = False
ESP_IDF_REPO = "https://github.com/espressif/esp-idf.git"
ESP_IDF_CHECKOUT = ""  # e.g. "v5.2.2" or "" (only used if cloning enabled)

# If user machine is missing python3 and we need to run install.sh (only when idf-tools not bundled)
PREFERRED_PY_MAC = "python@3.12"
PREFERRED_PY_WIN_ID = "Python.Python.3.12"


# =========================
# PATH HELPERS (portable + onefile-safe)
# =========================
def get_app_data_dir(app_name: str = APP_NAME) -> str:
    system = platform.system().lower()
    if system == "windows":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
        return os.path.join(base, app_name)
    if system == "darwin":
        return os.path.join(os.path.expanduser("~/Library/Application Support"), app_name)
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, app_name)


def get_exe_dir() -> str:
    # Works for PyInstaller --onefile (sys.executable points to the launcher)
    return os.path.dirname(os.path.abspath(sys.executable))


def is_macos_app_bundle_exe(exe_dir: str) -> bool:
    # Detect .../MyApp.app/Contents/MacOS
    parts = exe_dir.replace("\\", "/").split("/")
    if len(parts) < 3:
        return False
    return parts[-2] == "MacOS" and parts[-3] == "Contents" and ".app" in "/".join(parts)


def macos_bundle_parent_dir(exe_dir: str) -> str:
    # exe_dir = .../MyApp.app/Contents/MacOS
    # return folder containing MyApp.app
    bundle_dir = os.path.dirname(os.path.dirname(os.path.dirname(exe_dir)))  # .../MyApp.app
    return os.path.dirname(bundle_dir)


APP_DATA_DIR = get_app_data_dir()
CACHED_TOOLS_DIR = os.path.join(APP_DATA_DIR, "build_tools")
CACHED_IDF_DIR = os.path.join(CACHED_TOOLS_DIR, "esp-idf")

# Default fallback tools path if idf-tools/ isn't shipped
DEFAULT_IDF_TOOLS_PATH = os.path.join(APP_DATA_DIR, "espressif-tools")


# =========================
# GUI
# =========================
class ESPToolGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("980x700")
        self.root.minsize(920, 620)

        self.log_queue = queue.Queue()

        # State
        self.project_dir = tk.StringVar()
        self.port_var = tk.StringVar()
        self.baud_var = tk.StringVar(value=DEFAULT_BAUD)
        self.status_var = tk.StringVar(value="Ready.")
        self.idf_source_var = tk.StringVar(value="Detecting…")
        self.tools_source_var = tk.StringVar(value="Detecting…")

        self._build_ui()
        self._apply_style()

        self.refresh_ports()
        self._update_sources_labels()
        self.root.after(60, self._drain_log_queue)

    # -------------------------
    # UI building
    # -------------------------
    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        # Header bar
        if BOOTSTRAP:
            header = tb.Frame(self.root, padding=(18, 14, 18, 12), bootstyle="primary")
            header.grid(row=0, column=0, sticky="ew")
            header.columnconfigure(0, weight=1)
            tb.Label(header, text=APP_NAME, bootstyle="inverse-primary",
                     font=("Segoe UI", 18, "bold")).grid(row=0, column=0, sticky="w")
            tb.Label(
                header,
                text="Build • Flash • Read MAC • Register  —  Portable: esp-idf + idf-tools beside app",
                bootstyle="inverse-primary",
                font=("Segoe UI", 10),
            ).grid(row=1, column=0, sticky="w", pady=(6, 0))
        else:
            header = tk.Frame(self.root, bg="#1f2937")
            header.grid(row=0, column=0, sticky="ew")
            header.columnconfigure(0, weight=1)
            tk.Label(header, text=APP_NAME, bg="#1f2937", fg="white",
                     font=("Helvetica", 18, "bold")).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 0))
            tk.Label(header, text="Build • Flash • Read MAC • Register  —  Portable: esp-idf + idf-tools beside app",
                     bg="#1f2937", fg="#d1d5db", font=("Helvetica", 10)).grid(row=1, column=0, sticky="w", padx=18, pady=(6, 14))

        main = (tb.Frame(self.root, padding=(18, 14, 18, 14)) if BOOTSTRAP else ttk.Frame(self.root, padding=(18, 14, 18, 14)))
        main.grid(row=1, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)

        # Config card
        card = (tb.Labelframe(main, text="Configuration", padding=(14, 12), bootstyle="secondary")
                if BOOTSTRAP else ttk.LabelFrame(main, text="Configuration", padding=(14, 12)))
        card.grid(row=0, column=0, sticky="ew")
        card.columnconfigure(1, weight=1)

        # Project dir row
        self._label(card, "Project directory:", 0, 0, pady=(0, 10))
        self._entry(card, self.project_dir, 0, 1, sticky="ew", padx=(10, 10), pady=(0, 10))
        self._button(card, "Browse…", self.select_project_dir, 0, 2, pady=(0, 10))

        # Port row
        self._label(card, "Serial port:", 1, 0, pady=(0, 10))
        port_row = (tb.Frame(card) if BOOTSTRAP else ttk.Frame(card))
        port_row.grid(row=1, column=1, sticky="ew", padx=(10, 10), pady=(0, 10))
        port_row.columnconfigure(0, weight=1)

        if BOOTSTRAP:
            self.port_combo = tb.Combobox(port_row, textvariable=self.port_var, state="readonly", bootstyle="secondary")
        else:
            self.port_combo = ttk.Combobox(port_row, textvariable=self.port_var, state="readonly")
        self.port_combo.grid(row=0, column=0, sticky="ew")
        self._button(port_row, "Refresh", self.refresh_ports, 0, 1, padx=(10, 0), sticky="w")

        # Baud row
        self._label(card, "Baud:", 1, 2, sticky="e", pady=(0, 10))
        self._entry(card, self.baud_var, 1, 3, width=12, sticky="e", pady=(0, 10))

        # ESP-IDF source row
        self._label(card, "esp-idf:", 2, 0, pady=(0, 4))
        if BOOTSTRAP:
            tb.Label(card, textvariable=self.idf_source_var, bootstyle="secondary", font=("Menlo", 10)).grid(
                row=2, column=1, sticky="w", padx=(10, 0), pady=(0, 4)
            )
        else:
            ttk.Label(card, textvariable=self.idf_source_var).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        self._button(card, "Open App Folder", self.open_app_folder, 2, 2, pady=(0, 4), sticky="e")

        # Tools source row
        self._label(card, "idf-tools:", 3, 0, pady=(0, 4))
        if BOOTSTRAP:
            tb.Label(card, textvariable=self.tools_source_var, bootstyle="secondary", font=("Menlo", 10)).grid(
                row=3, column=1, sticky="w", padx=(10, 0), pady=(0, 4)
            )
        else:
            ttk.Label(card, textvariable=self.tools_source_var).grid(row=3, column=1, sticky="w", padx=(10, 0), pady=(0, 4))

        # Buttons row
        actions = (tb.Frame(card) if BOOTSTRAP else ttk.Frame(card))
        actions.grid(row=4, column=0, columnspan=4, sticky="ew", pady=(12, 0))
        actions.columnconfigure(0, weight=1)

        self.build_btn = self._button(actions, "Build", self.build_only, 0, 1, padx=(8, 8))
        self.flash_btn = self._button(actions, "Build + Flash + Register", self.build_flash_register, 0, 2)

        # Status row
        status_bar = (tb.Frame(main, padding=(0, 10, 0, 0)) if BOOTSTRAP else ttk.Frame(main, padding=(0, 10, 0, 0)))
        status_bar.grid(row=1, column=0, sticky="ew")
        status_bar.columnconfigure(1, weight=1)

        if BOOTSTRAP:
            self.progress = tb.Progressbar(status_bar, mode="indeterminate", bootstyle="striped")
            tb.Label(status_bar, textvariable=self.status_var, bootstyle="secondary").grid(row=0, column=1, sticky="w", padx=(10, 0))
        else:
            self.progress = ttk.Progressbar(status_bar, mode="indeterminate")
            ttk.Label(status_bar, textvariable=self.status_var).grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.progress.grid(row=0, column=0, sticky="w")

        # Logs card
        logs = (tb.Labelframe(main, text="Logs", padding=(12, 10), bootstyle="secondary")
                if BOOTSTRAP else ttk.LabelFrame(main, text="Logs", padding=(12, 10)))
        logs.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        logs.columnconfigure(0, weight=1)
        logs.rowconfigure(0, weight=1)

        if BOOTSTRAP:
            self.log_box = TBScrolledText(logs, autohide=True, height=18)
        else:
            self.log_box = ScrolledText(logs, wrap="word", height=18)
        self.log_box.grid(row=0, column=0, sticky="nsew")
        self._set_log_font()

        hint = "Portable bundle expected layout: (app) + esp-idf/ + idf-tools/"
        if BOOTSTRAP:
            tb.Label(main, text=hint, bootstyle="secondary", font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=(8, 0))
        else:
            ttk.Label(main, text=hint).grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _apply_style(self):
        if BOOTSTRAP:
            if platform.system().lower() == "darwin":
                self.root.option_add("*Font", "Helvetica 12")
            else:
                self.root.option_add("*Font", "Segoe UI 10")
            return

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TButton", padding=(10, 6))
        style.configure("TEntry", padding=(6, 4))

    def _set_log_font(self):
        preferred = [("Menlo", 11), ("SF Mono", 11), ("Monaco", 11), ("Consolas", 10)]
        target = None
        for attr in ("text", "textbox", "_text", "_textbox"):
            if hasattr(self.log_box, attr):
                target = getattr(self.log_box, attr)
                break
        if target is None and isinstance(self.log_box, tk.Text):
            target = self.log_box
        if target is None:
            return
        for f in preferred:
            try:
                target.configure(font=f)
                return
            except Exception:
                continue

    # Unified widget helpers
    def _label(self, parent, text, r, c, **kw):
        sticky = kw.pop("sticky", "w")
        padx = kw.pop("padx", (0, 0))
        pady = kw.pop("pady", (0, 0))
        if BOOTSTRAP:
            w = tb.Label(parent, text=text, bootstyle="secondary")
        else:
            w = ttk.Label(parent, text=text)
        w.grid(row=r, column=c, sticky=sticky, padx=padx, pady=pady)
        return w

    def _entry(self, parent, var, r, c, **kw):
        sticky = kw.pop("sticky", "w")
        padx = kw.pop("padx", (0, 0))
        pady = kw.pop("pady", (0, 0))
        width = kw.pop("width", None)
        if BOOTSTRAP:
            e = tb.Entry(parent, textvariable=var, bootstyle="secondary")
        else:
            e = ttk.Entry(parent, textvariable=var)
        if width:
            e.configure(width=width)
        e.grid(row=r, column=c, sticky=sticky, padx=padx, pady=pady)
        return e

    def _button(self, parent, text, cmd, r, c, **kw):
        padx = kw.pop("padx", (0, 0))
        pady = kw.pop("pady", (0, 0))
        sticky = kw.pop("sticky", "e")
        if BOOTSTRAP:
            b = tb.Button(parent, text=text, command=cmd, bootstyle="primary")
        else:
            b = ttk.Button(parent, text=text, command=cmd)
        b.grid(row=r, column=c, padx=padx, pady=pady, sticky=sticky)
        return b

    # -------------------------
    # Thread-safe logging / status
    # -------------------------
    def log(self, text: str):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put(f"[{stamp}] {text}")

    def set_status(self, text: str):
        self.root.after(0, lambda: self.status_var.set(text))

    def _drain_log_queue(self):
        try:
            while True:
                line = self.log_queue.get_nowait()
                self.log_box.insert(tk.END, line + "\n")
                self.log_box.see(tk.END)
        except queue.Empty:
            pass
        self.root.after(60, self._drain_log_queue)

    def _set_busy(self, busy: bool):
        def apply():
            state = "disabled" if busy else "normal"
            self.build_btn.config(state=state)
            self.flash_btn.config(state=state)
            self.port_combo.config(state="disabled" if busy else "readonly")
            if busy:
                self.progress.start(10)
            else:
                self.progress.stop()
        self.root.after(0, apply)

    # -------------------------
    # UI actions
    # -------------------------
    def refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if not ports:
            ports = ["(no ports found)"]
        self.port_combo["values"] = ports
        self.port_var.set(ports[0])
        self.log("Ports: " + ", ".join(ports))

    def select_project_dir(self):
        path = filedialog.askdirectory(title="Select ESP-IDF project directory")
        if path:
            self.project_dir.set(path)

    def open_app_folder(self):
        self._open_folder(get_exe_dir())

    def _open_folder(self, path: str):
        system = platform.system().lower()
        try:
            if system == "windows":
                os.startfile(path)  # type: ignore[attr-defined]
            elif system == "darwin":
                subprocess.run(["open", path], check=False)
            else:
                subprocess.run(["xdg-open", path], check=False)
        except Exception as e:
            messagebox.showerror("Open Folder", f"Could not open folder:\n{e}")

    # -------------------------
    # Workflow buttons
    # -------------------------
    def build_only(self):
        threading.Thread(target=self._do_build_only, daemon=True).start()

    def build_flash_register(self):
        threading.Thread(target=self._do_build_flash_register, daemon=True).start()

    def _validate_basic(self, need_port: bool) -> bool:
        proj = self.project_dir.get().strip()
        if not proj or not os.path.isdir(proj):
            messagebox.showwarning("Missing project", "Please select a valid ESP-IDF project directory.")
            return False
        if need_port:
            port = self.port_var.get().strip()
            if not port or port.startswith("(no ports"):
                messagebox.showwarning("Missing port", "Please select a serial port.")
                return False
        return True

    # =========================
    # Python auto-install (ONLY used if we must run install.sh on user machine)
    # =========================
    def _parse_py_version(self, s: str):
        m = re.search(r"Python\s+(\d+)\.(\d+)\.(\d+)", s)
        if not m:
            return None
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))

    def _python_ok(self, min_ver=(3, 10, 0)) -> bool:
        try:
            p = subprocess.run(["python3", "--version"], capture_output=True, text=True, check=False)
            out = (p.stdout or p.stderr or "").strip()
            ver = self._parse_py_version(out)
            if not ver:
                return False
            return ver >= min_ver
        except Exception:
            return False

    def _try_install_python(self) -> bool:
        system = platform.system().lower()
        self.log("🐍 python3 (>=3.10) not found. Attempting automatic install…")

        if system == "darwin":
            if shutil.which("brew"):
                self.log(f"Using Homebrew to install Python ({PREFERRED_PY_MAC})…")
                self._run_streamed(["brew", "install", PREFERRED_PY_MAC])
                self.log(f"Linking {PREFERRED_PY_MAC}…")
                self._run_streamed(["brew", "link", "--overwrite", PREFERRED_PY_MAC])
            else:
                self.log("Homebrew not found. Cannot auto-install Python on macOS.")
                return False

        elif system == "windows":
            if shutil.which("winget"):
                self.log("Using winget to install Python 3.12…")
                self._run_streamed(["winget", "install", "-e", "--id", PREFERRED_PY_WIN_ID])
            else:
                self.log("winget not found. Cannot auto-install Python on Windows.")
                return False

        else:
            if shutil.which("apt-get"):
                self.log("Using apt-get to install python3 + venv… (may prompt for sudo password)")
                if shutil.which("sudo"):
                    self._run_streamed(["sudo", "apt-get", "update"])
                    self._run_streamed(["sudo", "apt-get", "install", "-y", "python3", "python3-venv", "python3-pip"])
                else:
                    self._run_streamed(["apt-get", "update"])
                    self._run_streamed(["apt-get", "install", "-y", "python3", "python3-venv", "python3-pip"])
            else:
                self.log("Unsupported Linux package manager (no apt-get). Cannot auto-install Python.")
                return False

        ok = self._python_ok()
        self.log("🐍 python3 check after install: " + ("OK" if ok else "FAILED"))
        return ok

    def ensure_python3(self):
        if self._python_ok():
            return
        if self._try_install_python() and self._python_ok():
            return
        system = platform.system().lower()
        if system == "darwin":
            raise RuntimeError(
                "Python 3.10+ is required for ESP-IDF tools install, but was not found.\n\n"
                f"  brew install {PREFERRED_PY_MAC}\n"
                f"  brew link --overwrite {PREFERRED_PY_MAC}\n"
            )
        if system == "windows":
            raise RuntimeError(
                "Python 3.10+ is required for ESP-IDF tools install, but was not found.\n\n"
                f"  winget install -e --id {PREFERRED_PY_WIN_ID}\n"
            )
        raise RuntimeError(
            "Python 3.10+ is required for ESP-IDF tools install, but was not found.\n\n"
            "On Debian/Ubuntu:\n"
            "  sudo apt-get update\n"
            "  sudo apt-get install -y python3 python3-venv python3-pip\n"
        )

    # =========================
    # esp-idf + tools discovery (portable bundle first)
    # =========================
    def _idf_candidates(self):
        exe_dir = get_exe_dir()

        # 1) beside executable (Windows: dist/; mac: may be Contents/MacOS)
        yield os.path.join(exe_dir, "esp-idf")

        # 2) macOS: beside .app (same folder as .app)
        if platform.system().lower() == "darwin" and is_macos_app_bundle_exe(exe_dir):
            yield os.path.join(macos_bundle_parent_dir(exe_dir), "esp-idf")

        # 3) running from source: ./dist/esp-idf
        yield os.path.join(os.getcwd(), "dist", "esp-idf")

        # 4) cached fallback
        yield CACHED_IDF_DIR

    def _tools_candidates(self):
        exe_dir = get_exe_dir()

        # 1) beside executable
        yield os.path.join(exe_dir, "idf-tools")

        # 2) macOS: beside .app
        if platform.system().lower() == "darwin" and is_macos_app_bundle_exe(exe_dir):
            yield os.path.join(macos_bundle_parent_dir(exe_dir), "idf-tools")

        # 3) running from source: ./dist/idf-tools
        yield os.path.join(os.getcwd(), "dist", "idf-tools")

        # 4) default AppData fallback (installed-on-user only)
        yield DEFAULT_IDF_TOOLS_PATH

    def _find_idf_dir(self) -> str:
        for cand in self._idf_candidates():
            if os.path.isfile(os.path.join(cand, "tools", "idf.py")):
                return cand
        return ""

    def _find_tools_dir(self) -> str:
        for cand in self._tools_candidates():
            if os.path.isdir(cand):
                # "ready" if non-empty (shipped bundle) OR if it contains 'tools' (typical IDF_TOOLS_PATH structure)
                try:
                    if any(os.scandir(cand)):
                        return cand
                except Exception:
                    continue
        return ""

    def _update_sources_labels(self):
        idf = self._find_idf_dir()
        tools = self._find_tools_dir()

        self.idf_source_var.set(idf if idf else "NOT FOUND (ship esp-idf/ beside app)")
        self.tools_source_var.set(tools if tools else "NOT FOUND (ship idf-tools/ beside app)")

    # =========================
    # ESP-IDF readiness
    # =========================
    def ensure_esp_idf_ready(self):
        idf_dir = self._find_idf_dir()
        tools_dir = self._find_tools_dir()
        self._update_sources_labels()

        if not idf_dir:
            if ALLOW_FALLBACK_CLONE:
                self.log("esp-idf not found in bundle paths. Cloning fallback enabled…")
                self._clone_esp_idf_to_cache()
                idf_dir = self._find_idf_dir()
            else:
                raise FileNotFoundError(
                    "esp-idf not found.\n\n"
                    "Expected portable layout:\n"
                    "  (app) + esp-idf/ + idf-tools/\n"
                )

        if not idf_dir:
            raise FileNotFoundError("esp-idf not found (even after fallback).")

        # Determine tools path
        if not tools_dir:
            # If tools not shipped, we'll install into DEFAULT_IDF_TOOLS_PATH on this machine
            tools_dir = DEFAULT_IDF_TOOLS_PATH

        # If tools_dir is shipped & ready, do NOT run install
        tools_shipped_ready = self._is_shipped_tools_ready(tools_dir)

        self.log(f"Using esp-idf at: {idf_dir}")
        self.log(f"Using idf-tools at: {tools_dir}")
        self._update_sources_labels()

        system = platform.system().lower()
        export_path = os.path.join(idf_dir, "export.bat" if system == "windows" else "export.sh")
        install_path = os.path.join(idf_dir, "install.bat" if system == "windows" else "install.sh")

        if not os.path.isfile(export_path):
            raise FileNotFoundError(f"ESP-IDF export script not found: {export_path}")
        if not os.path.isfile(install_path):
            raise FileNotFoundError(f"ESP-IDF install script not found: {install_path}")

        if tools_shipped_ready:
            self.log("✅ idf-tools appears bundled; skipping install step.")
            return idf_dir, tools_dir

        # Not shipped -> install tools locally (first run)
        marker = self._install_marker_for(idf_dir, tools_dir)
        if not os.path.exists(marker):
            self.set_status("Installing ESP-IDF tools (local)…")
            self.log("Running ESP-IDF install script (first-time local setup).")

            self.ensure_python3()
            self._run_install(idf_dir, tools_dir, install_path)

            os.makedirs(os.path.dirname(marker), exist_ok=True)
            with open(marker, "w", encoding="utf-8") as f:
                f.write(f"installed_at={datetime.now().isoformat()}\n")
                f.write(f"idf_dir={idf_dir}\n")
                f.write(f"tools_dir={tools_dir}\n")

            self.log("✅ ESP-IDF tools install complete.")
        else:
            self.log("ESP-IDF tools already installed (marker present).")

        return idf_dir, tools_dir

    def _is_shipped_tools_ready(self, tools_dir: str) -> bool:
        """
        Heuristic: if tools_dir is in the same bundle folder, treat it as shipped and ready.
        We'll detect readiness by being non-empty and not equal to DEFAULT_IDF_TOOLS_PATH.
        """
        if not tools_dir or not os.path.isdir(tools_dir):
            return False
        if os.path.abspath(tools_dir) == os.path.abspath(DEFAULT_IDF_TOOLS_PATH):
            return False
        try:
            return any(os.scandir(tools_dir))
        except Exception:
            return False

    def _install_marker_for(self, idf_dir: str, tools_dir: str) -> str:
        safe_a = idf_dir.replace(":", "").replace("\\", "_").replace("/", "_")
        safe_b = tools_dir.replace(":", "").replace("\\", "_").replace("/", "_")
        return os.path.join(APP_DATA_DIR, "markers", f"installed_{safe_a}__{safe_b}.txt")

    def _clone_esp_idf_to_cache(self):
        if os.path.isfile(os.path.join(CACHED_IDF_DIR, "tools", "idf.py")):
            return
        self._require_git()
        os.makedirs(CACHED_TOOLS_DIR, exist_ok=True)
        self.set_status("Cloning ESP-IDF (fallback)…")
        self.log(f"Cloning ESP-IDF into cache: {CACHED_IDF_DIR}")
        self._run_streamed(["git", "clone", "--recursive", ESP_IDF_REPO, CACHED_IDF_DIR], cwd=CACHED_TOOLS_DIR)
        if ESP_IDF_CHECKOUT:
            self.log(f"Checking out: {ESP_IDF_CHECKOUT}")
            self._run_streamed(["git", "checkout", ESP_IDF_CHECKOUT], cwd=CACHED_IDF_DIR)
            self._run_streamed(["git", "submodule", "update", "--init", "--recursive"], cwd=CACHED_IDF_DIR)

    def _require_git(self):
        try:
            subprocess.run(["git", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        except Exception:
            raise RuntimeError("git is required for fallback cloning. Install git or ship esp-idf/ with the app.")

    def _run_install(self, idf_dir: str, tools_dir: str, install_path: str):
        system = platform.system().lower()
        env = os.environ.copy()
        env["IDF_TOOLS_PATH"] = tools_dir
        env["ESP_PYTHON"] = "python3"

        if system == "windows":
            self._run_streamed(["cmd.exe", "/c", install_path], cwd=idf_dir, env=env)
        else:
            try:
                os.chmod(install_path, os.stat(install_path).st_mode | 0o111)
            except Exception:
                pass
            self._run_streamed(["bash", install_path], cwd=idf_dir, env=env)

    # =========================
    # Build / Flash
    # =========================
    def _idf_env_prefix(self, idf_dir: str, tools_dir: str) -> str:
        system = platform.system().lower()
        if system == "windows":
            export = os.path.join(idf_dir, "export.bat")
            return (
                'cmd.exe /c "'
                f'set "IDF_TOOLS_PATH={tools_dir}" && '
                'set "ESP_PYTHON=python3" && '
                f'call "{export}" && '
            )
        else:
            export = os.path.join(idf_dir, "export.sh")
            tools = tools_dir.replace('"', '\\"')
            return (
                'bash -lc "'
                f'export IDF_TOOLS_PATH=\\"{tools}\\"; '
                'export ESP_PYTHON=\\"python3\\"; '
                f'source \\"{export}\\" && '
            )

    def _idf_build(self, idf_dir: str, tools_dir: str):
        proj = self.project_dir.get().strip()
        prefix = self._idf_env_prefix(idf_dir, tools_dir)
        cmd = prefix + f'idf.py -C \\"{proj}\\" build"'
        self.log(f"Build: {cmd}")
        self._run_shell_streamed(cmd)

    def _idf_flash(self, idf_dir: str, tools_dir: str, port: str, baud: str):
        proj = self.project_dir.get().strip()
        prefix = self._idf_env_prefix(idf_dir, tools_dir)
        cmd = prefix + f'idf.py -C \\"{proj}\\" -p \\"{port}\\" -b {baud} flash"'
        self.log(f"Flash: {cmd}")
        self._run_shell_streamed(cmd)

    # =========================
    # Worker flows
    # =========================
    def _do_build_only(self):
        if not self._validate_basic(need_port=False):
            return
        self._set_busy(True)
        try:
            self.set_status("Preparing ESP-IDF…")
            idf_dir, tools_dir = self.ensure_esp_idf_ready()

            self.set_status("Building…")
            self._idf_build(idf_dir, tools_dir)

            self.set_status("Build finished.")
            self.log("✅ Build finished.")
            self.root.after(0, lambda: messagebox.showinfo("Build", "Build completed successfully."))
        except Exception as e:
            self.set_status("Error.")
            self.log(f"❌ Error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self._set_busy(False)

    def _do_build_flash_register(self):
        if not self._validate_basic(need_port=True):
            return
        self._set_busy(True)
        try:
            port = self.port_var.get().strip()
            baud = (self.baud_var.get().strip() or DEFAULT_BAUD).strip()

            self.set_status("Preparing ESP-IDF…")
            idf_dir, tools_dir = self.ensure_esp_idf_ready()

            self.set_status("Building…")
            self._idf_build(idf_dir, tools_dir)

            self.set_status("Flashing…")
            self._idf_flash(idf_dir, tools_dir, port, baud)

            self.set_status("Reading MAC…")
            mac = self.get_mac(port)

            self.set_status("Registering…")
            self.register_device(mac, "esp-idf_build")

            self.set_status("All done.")
            self.log("✅ All done!")
            self.root.after(0, lambda: messagebox.showinfo("Done", "Build, flash and registration completed."))
        except Exception as e:
            self.set_status("Error.")
            self.log(f"❌ Error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self._set_busy(False)

    # =========================
    # Process runners
    # =========================
    def _run_shell_streamed(self, cmd: str):
        self.log("—" * 72)
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            shell=True
        )
        assert process.stdout is not None
        for line in iter(process.stdout.readline, ""):
            if not line:
                break
            self.log(line.rstrip("\n"))
        process.stdout.close()
        ret = process.wait()
        self.log("—" * 72)
        if ret != 0:
            raise RuntimeError(f"Command failed with exit code {ret}")

    def _run_streamed(self, args, cwd=None, env=None):
        self.log("—" * 72)
        self.log("Running: " + " ".join(args))
        process = subprocess.Popen(
            args,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )
        assert process.stdout is not None
        for line in iter(process.stdout.readline, ""):
            if not line:
                break
            self.log(line.rstrip("\n"))
        process.stdout.close()
        ret = process.wait()
        self.log("—" * 72)
        if ret != 0:
            raise RuntimeError(f"Command failed with exit code {ret}")

    # =========================
    # MAC + Registration
    # =========================
    def get_mac(self, port: str) -> str:
        self.log(f"🔍 Reading MAC address from {port}...")
        try:
            import esptool
        except Exception as e:
            raise RuntimeError(f"esptool import failed. Ensure esptool is bundled/installed.\n\n{e}")

        buf = io.StringIO()
        args = ["--port", port, "read_mac"]

        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                try:
                    esptool.main(args)
                except SystemExit as se:
                    if getattr(se, "code", 0) not in (0, None):
                        raise
        except Exception as e:
            out = buf.getvalue()
            if out.strip():
                self.log(out.rstrip())
            raise RuntimeError(f"Failed to read MAC address: {e}")

        output = buf.getvalue()
        tail = output.strip().splitlines()[-8:]
        for ln in tail:
            self.log(ln)

        for line in output.splitlines():
            if "MAC:" in line:
                mac = line.split("MAC:")[-1].strip().replace("-", ":").lower()
                self.log(f"✅ MAC: {mac}")
                return mac

        raise RuntimeError("MAC not found in esptool output")

    def register_device(self, mac: str, fw_name: str):
        self.log("🌐 Registering device…")
        device_id = mac.lower().replace(":", "")
        payload = {
            "macAddress": mac,
            "deviceId": device_id,
            "lists": {"firmware": fw_name},
        }
        resp = requests.post(REGISTER_URL, json=payload, timeout=20)
        resp.raise_for_status()
        self.log(f"✅ Device registered: {resp.text[:300]}{'…' if len(resp.text) > 300 else ''}")


def main():
    if BOOTSTRAP:
        root = tb.Window(themename="flatly")  # try: minty, cosmo, darkly, superhero
    else:
        root = tk.Tk()
    app = ESPToolGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
