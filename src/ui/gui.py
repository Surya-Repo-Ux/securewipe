import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue  # For thread-safe communication
from src.core import detector, wipe_engine, certificate

class ConfirmationDialog(tk.Toplevel):
    """A custom, enhanced confirmation dialog to prevent accidental wipes."""
    def __init__(self, parent, device_name, method, is_simulation):
        super().__init__(parent)
        self.transient(parent)
        self.title("Confirm Action")
        self.parent = parent
        self.device_name = device_name
        self.result = False

        # --- Content ---
        main_frame = ttk.Frame(self, padding="15")
        main_frame.pack(expand=True, fill="both")

        header_text = "⚠️ DANGER: REAL WIPE ⚠️" if not is_simulation else "Confirm Safe Simulation"
        header_color = "red" if not is_simulation else "black"
        header_label = ttk.Label(main_frame, text=header_text, foreground=header_color, font=("Helvetica", 16, "bold"))
        header_label.pack(pady=(0, 10))

        if not is_simulation:
            warning_text = f"You are about to PERMANENTLY DESTROY ALL DATA on the drive '{self.device_name}'. This action is irreversible."
        else:
            warning_text = f"You are about to run a SAFE SIMULATION on '{self.device_name}'. No data will be harmed."
        
        ttk.Label(main_frame, text=warning_text, wraplength=400).pack(pady=(0, 15))
        ttk.Label(main_frame, text=f"Method: {method}").pack(pady=(0, 10))
        
        ttk.Separator(main_frame, orient='horizontal').pack(fill='x', pady=10)

        # --- Challenge-Response ---
        challenge_frame = ttk.Frame(main_frame)
        challenge_frame.pack(pady=5)
        ttk.Label(challenge_frame, text=f"To proceed, please type the device name ('{self.device_name}') below:").pack()
        
        self.entry_var = tk.StringVar()
        self.entry_var.trace_add("write", self.validate_input)
        self.entry = ttk.Entry(challenge_frame, textvariable=self.entry_var, width=40)
        self.entry.pack(pady=5)

        # --- Buttons ---
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=(15, 0))

        self.confirm_button = ttk.Button(button_frame, text="CONFIRM & WIPE", command=self.on_confirm)
        self.confirm_button.pack(side="left", padx=5)
        self.confirm_button.config(state="disabled")

        cancel_button = ttk.Button(button_frame, text="Cancel", command=self.on_cancel)
        cancel_button.pack(side="left", padx=5)
        
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.grab_set()
        self.wait_window()

    def validate_input(self, *args):
        """Enable the confirm button only if the input matches the device name."""
        if self.entry_var.get() == self.device_name:
            self.confirm_button.config(state="normal")
        else:
            self.confirm_button.config(state="disabled")

    def on_confirm(self):
        self.result = True
        self.destroy()

    def on_cancel(self):
        self.result = False
        self.destroy()

class SecureWipeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SecureWipe Framework")
        self.geometry("700x500")

        self.style = ttk.Style(self)
        self.style.configure("TButton", font=("Helvetica", 12))
        self.style.configure("Header.TLabel", font=("Helvetica", 16, "bold"))
        self.style.configure("Danger.TCheckbutton", foreground="red", font=("Helvetica", 10, "bold"))

        # --- Widgets ---
        self.device_frame = ttk.LabelFrame(self, text="1. Select Device to Wipe")
        self.device_frame.pack(padx=10, pady=10, fill="x")
        self.device_listbox = tk.Listbox(self.device_frame, height=6)
        self.device_listbox.pack(padx=5, pady=5, fill="x", expand=True)
        self.refresh_button = ttk.Button(self.device_frame, text="Refresh Device List", command=self.populate_devices)
        self.refresh_button.pack(pady=5)

        self.info_frame = ttk.LabelFrame(self, text="2. Recommended Action")
        self.info_frame.pack(padx=10, pady=5, fill="x")
        self.info_label = ttk.Label(self.info_frame, text="Select a device from the list.")
        self.info_label.pack(padx=5, pady=10)

        self.expert_mode = tk.BooleanVar(value=False)
        self.expert_check = ttk.Checkbutton(self, text="EXPERT MODE: ENABLE REAL, DESTRUCTIVE WIPING.", variable=self.expert_mode, style="Danger.TCheckbutton")
        self.expert_check.pack(pady=10)

        self.wipe_button = ttk.Button(self, text="START WIPE", command=self.start_wipe_thread)
        self.wipe_button.pack(pady=10, ipady=15, padx=20, fill="x")

        self.status_label = ttk.Label(self, text="Status: Ready. Welcome to SecureWipe.")
        self.status_label.pack(side="bottom", fill="x", padx=10, pady=5)

        # --- State ---
        self.devices = []
        self.selected_device = None
        self.wipe_result_queue = queue.Queue() # Thread-safe queue for results
        
        self.populate_devices()
        self.device_listbox.bind("<<ListboxSelect>>", self.on_device_select)

    def populate_devices(self):
        self.status_label.config(text="Status: Searching for storage devices...")
        self.devices = detector.detect_storage_devices()
        self.device_listbox.delete(0, tk.END)
        for i, dev in enumerate(self.devices):
            display_text = f"DRIVE {i}: {dev.get('name', 'N/A')} - {dev.get('model', 'Unknown')} ({dev.get('size', 'N/A')})"
            self.device_listbox.insert(i, display_text)
        self.status_label.config(text="Status: Ready")

    def on_device_select(self, event):
        indices = self.device_listbox.curselection()
        if not indices: return
        self.selected_device = self.devices[indices[0]]
        method = detector.recommend_method(self.selected_device)
        self.info_label.config(text=f"For this device, the recommended method is: {method}")

    def start_wipe_thread(self):
        if not self.selected_device:
            messagebox.showerror("Error", "Please select a device from the list first.")
            return

        is_simulation = not self.expert_mode.get()
        method = detector.recommend_method(self.selected_device)
        
        dialog = ConfirmationDialog(self, self.selected_device['name'], method, is_simulation)
        if not dialog.result:
            return

        # Start the worker thread
        threading.Thread(target=self.run_wipe_worker, args=(self.selected_device, method, is_simulation), daemon=True).start()

        # Update UI to show work is in progress and start polling for the result
        self.wipe_button.config(state="disabled")
        status_prefix = "Simulating wipe on" if is_simulation else "PERFORMING REAL WIPE ON"
        self.status_label.config(text=f"Status: {status_prefix} {self.selected_device['name']}... This may take a long time.")
        self.check_wipe_status()

    def run_wipe_worker(self, device, method, is_simulation):
        """
        WORKER THREAD: Runs the wipe and certificate generation with robust error handling.
        """
        success = False
        message = "An unknown error occurred in the worker thread."
        cert_id = None
        try:
            # Step 1: Execute the wipe
            success, message = wipe_engine.execute_wipe(device['name'], method, is_simulation)
            
            # Step 2: Generate certificate ONLY if wipe was successful
            if success:
                try:
                    cert_id = certificate.generate_certificate(device, method, is_simulation)
                except Exception as e:
                    # If certificate fails, the overall process has failed.
                    success = False
                    message = f"Wipe was successful, but certificate generation failed: {e}. Check folder permissions."
                    print(f"[ERROR] {message}") # Log error to console
        
        except Exception as e:
            # Catch any other unexpected error during the wipe itself
            success = False
            message = f"A critical error occurred during the wipe process: {e}"
            print(f"[ERROR] {message}") # Log error to console

        finally:
            # IMPORTANT: Always put a result on the queue, no matter what happens.
            self.wipe_result_queue.put((success, message, cert_id, device, is_simulation))

    def check_wipe_status(self):
        """
        UI THREAD: Checks the queue for a result from the worker.
        """
        try:
            result = self.wipe_result_queue.get(block=False)
            self.process_wipe_result(*result)
        except queue.Empty:
            # If no result, check again in 100ms
            self.after(100, self.check_wipe_status)

    def process_wipe_result(self, success, message, cert_id, device, is_simulation):
        """
        UI THREAD: Processes the result and updates all UI elements.
        """
        if success:
            self.status_label.config(text=f"Status: Wipe successful. Certificate '{cert_id}' generated.")
            title = "Simulation Complete" if is_simulation else "Wipe Complete"
            msg = f"The {'simulated' if is_simulation else 'REAL'} wipe of {device['name']} is complete!"
            msg += f"\n\nA verifiable certificate ({cert_id}) has been saved in the 'certs' folder."
            messagebox.showinfo(title, msg)
        else:
            self.status_label.config(text="Status: Wipe failed.")
            messagebox.showerror("Wipe Failed", message)

        # Reset UI
        self.wipe_button.config(state="normal")
        self.status_label.config(text="Status: Ready")


