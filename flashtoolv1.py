import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import subprocess
import threading
import os
import requests
import serial.tools.list_ports

# ==== CONFIG ====
ESPTOOL = "esptool.py"
DEFAULT_BAUD = "460800"
REGISTER_URL = "https://dev.api.limitless-lighting.co.uk/admin/register_device"  # Replace with your real API
FIRMWARE_DIR = "./firmwares"  # Folder containing .bin files


class ESPToolGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("ESP32 Flasher & Register")
        self.root.geometry("620x460")

        # === SERIAL PORT SELECTION ===
        tk.Label(root, text="Serial Port:").grid(row=0, column=0, padx=5, pady=5, sticky="e")

        self.port_var = tk.StringVar()
        self.port_menu = tk.OptionMenu(root, self.port_var, [])
        self.port_menu.config(width=25)
        self.port_menu.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        tk.Button(root, text="🔄 Refresh Ports", command=self.refresh_ports).grid(row=0, column=2, padx=5, pady=5)

        # === FIRMWARE SELECTION ===
        tk.Label(root, text="Firmware:").grid(row=1, column=0, padx=5, pady=5, sticky="e")

        self.fw_var = tk.StringVar()
        self.fw_menu = tk.OptionMenu(root, self.fw_var, [])
        self.fw_menu.config(width=25)
        self.fw_menu.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        tk.Button(root, text="📁 Browse", command=self.select_firmware).grid(row=1, column=2, padx=5, pady=5)
        tk.Button(root, text="🔄 Refresh FW", command=self.refresh_firmwares).grid(row=1, column=3, padx=5, pady=5)

        # === ACTION BUTTON ===
        self.start_btn = tk.Button(root, text="🚀 Flash & Register", command=self.run_task)
        self.start_btn.grid(row=2, column=1, pady=10)

        # === LOG OUTPUT ===
        tk.Label(root, text="Logs:").grid(row=3, column=0, sticky="ne", padx=5)
        self.log_box = scrolledtext.ScrolledText(root, width=75, height=18)
        self.log_box.grid(row=3, column=1, columnspan=3, padx=5, pady=5)

        # Initial load
        self.refresh_ports()
        self.refresh_firmwares()

    # === Utility ===
    def log(self, text):
        self.log_box.insert(tk.END, text + "\n")
        self.log_box.see(tk.END)
        self.root.update()

    # === PORT & FIRMWARE HANDLERS ===
    def refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if not ports:
            ports = ["No ports found"]
        self._update_dropdown(self.port_menu, self.port_var, ports)
        self.log("🔌 Ports refreshed: " + ", ".join(ports))

    def refresh_firmwares(self):
        if not os.path.exists(FIRMWARE_DIR):
            os.makedirs(FIRMWARE_DIR)
        firmwares = [f for f in os.listdir(FIRMWARE_DIR) if f.endswith(".bin")]
        if not firmwares:
            firmwares = ["No firmware found"]
        self._update_dropdown(self.fw_menu, self.fw_var, firmwares)
        self.log("📦 Firmwares found: " + ", ".join(firmwares))

    def select_firmware(self):
        fw_path = filedialog.askopenfilename(filetypes=[("Binary Files", "*.bin")])
        if fw_path:
            fw_name = os.path.basename(fw_path)
            # Copy to firmware folder for consistency
            dest_path = os.path.join(FIRMWARE_DIR, fw_name)
            if fw_path != dest_path:
                os.makedirs(FIRMWARE_DIR, exist_ok=True)
                try:
                    import shutil
                    shutil.copy(fw_path, dest_path)
                    self.log(f"Copied firmware to {dest_path}")
                except Exception as e:
                    self.log(f"⚠️ Copy failed: {e}")
            self.refresh_firmwares()
            self.fw_var.set(fw_name)

    def _update_dropdown(self, menu, var, items):
        menu["menu"].delete(0, "end")
        for item in items:
            menu["menu"].add_command(label=item, command=lambda v=item: var.set(v))
        var.set(items[0])

    # === Flashing Logic ===
    def run_task(self):
        port = self.port_var.get().strip()
        fw_name = self.fw_var.get().strip()

        if "No ports" in port:
            messagebox.showwarning("No Port", "No serial port detected.")
            return
        if "No firmware" in fw_name:
            messagebox.showwarning("No Firmware", "No firmware selected or found.")
            return

        fw_path = os.path.join(FIRMWARE_DIR, fw_name)
        if not os.path.exists(fw_path):
            messagebox.showerror("Missing File", f"Firmware not found: {fw_path}")
            return

        threading.Thread(target=self.flash_and_register, args=(port, fw_name, fw_path), daemon=True).start()

    def flash_and_register(self, port, fw_name, fw_path):
        self.start_btn.config(state="disabled")
        try:
            mac = self.get_mac(port)
            if not mac:
                raise Exception("MAC not found")

            self.flash_firmware(port, fw_path)
            self.register_device(mac, fw_name)

            self.log("✅ Process completed successfully!")
            messagebox.showinfo("Done", "Firmware uploaded and device registered!")
        except Exception as e:
            self.log(f"❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            self.start_btn.config(state="normal")

    def get_mac(self, port):
        self.log(f"🔍 Reading MAC address from {port}...")
        result = subprocess.run(
            [ESPTOOL, "--port", port, "read_mac"],
            capture_output=True, text=True
        )
        if result.returncode != 0:
            self.log(result.stderr)
            raise Exception("Failed to read MAC address")
        for line in result.stdout.splitlines():
            if "MAC:" in line:
                mac = line.split("MAC:")[-1].strip()
                self.log(f"✅ MAC: {mac}")
                return mac
        return None

    def flash_firmware(self, port, fw):
        self.log(f"⚙️ Flashing firmware {fw} with bootloader and partitions...")

        # Define the files (must exist in current directory)
        bootloader = os.path.join(os.getcwd(), "bootloader.bin")
        partitions = os.path.join(os.getcwd(), "partitions.bin")

        # Verify existence
        for f in [bootloader, partitions, fw]:
            if not os.path.exists(f):
                raise Exception(f"Missing required file: {f}")

        # Typical ESP32 flash map
        flash_cmd = [
            ESPTOOL, "--port", port, "--baud", DEFAULT_BAUD, "write_flash", "-z",
            "0x1000", bootloader,        # Bootloader
            "0x8000", partitions,        # Partition table
            "0x10000", fw                # Application firmware
        ]

        # Execute the command
        process = subprocess.Popen(flash_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        while True:
            line = process.stdout.readline()
            if not line:
                break
            self.log(line.strip())
        process.wait()

       

        self.log("✅ Firmware, bootloader, and partitions flashed successfully!")

    def register_device(self, mac, fw_name):
        print("🌐 Registering device...")
        deviceID = mac
        deviceID = deviceID.lower()
        deviceID = deviceID.replace(":", "")
        payload = {
            "macAddress": mac,
            "deviceId": deviceID,
            "lists": { "firmware": fw_name } 
        }
        

        try:
            response = requests.post(REGISTER_URL, json=payload, timeout=10)
            response.raise_for_status()
            print("✅ Device registered successfully:", response.text)
        except Exception as e:
            print("❌ Registration failed:", e)
            


if __name__ == "__main__":
    root = tk.Tk()
    app = ESPToolGUI(root)
    root.mainloop()
