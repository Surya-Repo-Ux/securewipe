import psutil
import os
import subprocess
import json

def get_device_model_linux(name):
    """On Linux, gets more details using lsblk for a specific device."""
    try:
        result = subprocess.run(
            ["lsblk", "-J", "-o", "NAME,MODEL,TRAN", f"/dev/{name}"],
            capture_output=True, text=True, check=True
        )
        data = json.loads(result.stdout)
        # We need to find the device in the output list
        for device in data.get("blockdevices", []):
            if device.get("name") == name:
                return device.get("model", "N/A"), (device.get("tran") or "").lower()
    except (FileNotFoundError, subprocess.CalledProcessError, json.JSONDecodeError):
        return "N/A", "unknown"
    return "N/A", "unknown"

def detect_storage_devices():
    """Detects storage devices in a cross-platform way using psutil."""
    devices = []
    # Use a set to avoid processing the same physical drive multiple times
    seen_devices = set()

    for p in psutil.disk_partitions(all=True):
        # On Windows, p.device is 'C:\\', 'D:\\', etc.
        # On Linux, p.device is '/dev/sda1', '/dev/sdb1', etc.
        if p.device in seen_devices:
            continue
        
        try:
            usage = psutil.disk_usage(p.mountpoint)
            base_device_info = {
                "name": p.device,
                "size": f"{(usage.total / (1024**3)):.1f}G",
                "model": "Generic Drive",
                "type": "disk",
                "tran": "unknown",
                "rota": False
            }

            # On Linux, get more accurate details using lsblk
            if os.name == "posix" and p.device.startswith('/dev/'):
                base_name = ''.join(filter(str.isalpha, p.device.split('/')[-1]))
                if base_name in seen_devices:
                    continue
                
                model, transport = get_device_model_linux(base_name)
                base_device_info["name"] = base_name
                base_device_info["model"] = model
                base_device_info["tran"] = transport
                seen_devices.add(base_name)
            
            devices.append(base_device_info)
            seen_devices.add(p.device)

        except (PermissionError, FileNotFoundError):
            # Ignore devices we can't access, like CD-ROMs with no disc
            continue

    # Add a simulated device for testing on systems with no detectable drives
    if not devices:
        devices.append({
            "name": "Simulated Drive C:", "size": "100G", "model": "Virtual Disk",
            "type": "disk", "rota": False, "tran": "sata"
        })
    return devices

def recommend_method(device):
    """Recommends the best wipe method based on drive type and OS."""
    # --- For Windows, recommend the powerful diskpart method ---
    if os.name == 'nt':
        return "Full Destructive Wipe (Diskpart)"

    # --- For Linux, keep the original logic ---
    transport = (device.get("tran") or "").lower()
    is_rotational = device.get("rota", False) 

    if "nvme" in transport:
        return "NVMe Sanitize (Firmware)"
    elif is_rotational:
        return "Multi-Pass Overwrite (HDD)"
    else:
        # Default for modern drives (SATA SSDs, SAS, etc.)
        return "ATA Secure Erase (SSD)"