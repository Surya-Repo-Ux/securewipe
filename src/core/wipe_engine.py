import time
import subprocess
import os

# --- THIS IS THE MISSING FUNCTION ---
def log_message(message):
    """Prints a message with a timestamp."""
    print(f"[{time.strftime('%H:%M:%S')}] {message}")
# ------------------------------------

def execute_wipe(device_name, method, is_simulation=True):
    """Executes the wipe method, either simulated or real, for Linux or Windows."""
    log_message(f"Starting wipe for '{device_name}' using '{method}'")

    command_to_run = ""
    
    # --- OS-Specific Commands ---
    if os.name == 'posix':  # This means Linux or macOS
        commands = {
            "NVMe Sanitize (Firmware)": f"sudo nvme sanitize /dev/{device_name}",
            "ATA Secure Erase (SSD)": f"sudo hdparm --user-master u --security-erase NULL /dev/{device_name}",
            "Multi-Pass Overwrite (HDD)": f"sudo shred -n 3 -v /dev/{device_name}"
        }
        command_to_run = commands.get(method, "echo Unknown method")

    elif os.name == 'nt':  # This means Windows
        if method == "Full Destructive Wipe (Diskpart)":
            try:
                # Step 1: Find the disk number for the given drive letter
                drive_letter = device_name.split('\\')[0]
                ps_command = f"(Get-Partition -DriveLetter {drive_letter[0]}).DiskNumber"
                result = subprocess.run(["powershell", "-Command", ps_command], capture_output=True, text=True, check=True)
                disk_number = result.stdout.strip()
                log_message(f"Found disk number '{disk_number}' for drive '{device_name}'")

                # Step 2: Create a diskpart script
                script_content = f"""
select disk {disk_number}
clean
create partition primary
format fs=ntfs quick
assign
"""
                script_path = "diskpart_wipe_script.txt"
                with open(script_path, "w") as f:
                    f.write(script_content)
                
                command_to_run = f"diskpart /s {script_path}"

            except Exception as e:
                return False, f"Failed to prepare diskpart command. Error: {e}"
        else:
            command_to_run = f"echo Method '{method}' is not a destructive wipe command for Windows."
        
    else: # Unsupported OS
        return False, f"Unsupported operating system: {os.name}"

    # --- Execution Logic ---
    if is_simulation:
        log_message("--- SIMULATION MODE ACTIVE ---")
        log_message(f"WOULD EXECUTE: '{command_to_run}'")
        time.sleep(5)
        log_message(f"--- SIMULATION COMPLETE for {device_name} ---")
        return True, "Simulated wipe completed successfully."
    else:
        log_message(f"--- EXPERT MODE: REAL WIPE EXECUTING on {os.name} ---")
        log_message(f"EXECUTING: {command_to_run}")
        try:
            use_shell = True if os.name == 'nt' else False
            process = subprocess.run(
                command_to_run,
                shell=use_shell,
                capture_output=True,
                text=True,
                check=True
            )
            log_message(f"STDOUT: {process.stdout}")
            log_message(f"STDERR: {process.stderr}")
            log_message(f"--- REAL WIPE COMPLETE for {device_name} ---")
            if os.name == 'nt' and os.path.exists("diskpart_wipe_script.txt"):
                os.remove("diskpart_wipe_script.txt")
            return True, f"Real wipe completed successfully for {device_name}."
        except Exception as e:
            err_msg = f"An error occurred during wipe: {e}"
            log_message(err_msg)
            # Clean up script file even if there's an error
            if os.name == 'nt' and os.path.exists("diskpart_wipe_script.txt"):
                os.remove("diskpart_wipe_script.txt")
            return False, err_msg