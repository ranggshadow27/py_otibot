# ui/app.py
import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import pandas as pd
import time
from core.automation import fill_and_submit_ticket  # asumsi fungsi ini ada di core/automation.py
from core.driver_handler import DriverHandler      # class DriverHandler yang kita buat
import requests
from datetime import datetime
import queue
from core.utils import APP_TOKEN, API_URL   # <-- tambah ini


class OtibotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("OTIBOT App")
        self.root.geometry("340x440")
        self.root.minsize(340, 440)
        self.root.maxsize(340, 440)
        self.root.iconbitmap("mhg-otibot-app.ico")  # Kalau ada icon
        # self.root.iconbitmap("mhg-otibot.ico")  # uncomment kalau ada icon

        self.skip_confirm_var = ctk.BooleanVar(value=False)
        self.skip_queue = queue.Queue()  # queue buat kirim status ke thread lain
        
        # Trace: setiap checkbox berubah, masukin status ke queue
        self.skip_confirm_var.trace_add("write", self._push_skip_to_queue)
        
        self._build_ui()
        self.root.update()  # force UI render dulu
        self.start_button.configure(state="disabled")   

    def _build_ui(self):
        # hampir sama persis dengan kode asli, cuma dipindah ke method
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        # title & subtitle
        ctk.CTkLabel(self.root, text="◀ OTIBOT ▶", font=("Inter", 14, "bold")).grid(row=0, column=0, columnspan=2, pady=(15,0))
        ctk.CTkLabel(self.root, text=" NOC | Mahaga's Spearhead ", font=("Inter", 12)).grid(row=1, column=0, columnspan=2, pady=(0,10))

        # username & password
        ctk.CTkLabel(self.root, text="Username:", font=("Inter", 12, 'bold')).grid(row=2, column=0, padx=(10,3), sticky="w")
        self.username_entry = ctk.CTkEntry(self.root, width=155)
        self.username_entry.grid(row=3, column=0, columnspan=1, padx=(10,3), sticky="ew")
        self.username_entry.bind("<KeyRelease>", lambda e: self.validate())

        ctk.CTkLabel(self.root, text="Password:", font=("Inter", 12, 'bold')).grid(row=2, column=1, padx=(3,10), sticky="w")
        self.password_entry = ctk.CTkEntry(self.root, show="*", width=155)
        self.password_entry.grid(row=3, column=1, columnspan=1, padx=(3,10), sticky="ew")
        self.password_entry.bind("<KeyRelease>", lambda e: self.validate())

        # excel & folder
        ctk.CTkLabel(self.root, text="Insert Excel File :", font=("Inter", 12, 'bold')).grid(row=6, column=0, padx=10, pady=(2,0), sticky="w")
        self.excel_entry = ctk.CTkEntry(self.root, width=220)
        self.excel_entry.grid(row=7, column=0, columnspan=2, padx=(10,3), sticky="w")
        ctk.CTkButton(self.root, width=90, text="Choose", font=("Inter", 12, 'bold'), command=self.select_excel).grid(row=7, column=1, padx=(3,10), sticky="e")

        ctk.CTkLabel(self.root, text="Select Image Folder:", font=("Inter", 12, 'bold')).grid(row=8, column=0, padx=10, pady=(2,0), sticky="w")
        self.folder_entry = ctk.CTkEntry(self.root, width=220)
        self.folder_entry.grid(row=9, column=0, columnspan=2, padx=(10, 3), sticky="w")
        ctk.CTkButton(self.root, width=90, text="Choose", font=("Inter", 12, 'bold'), command=self.select_folder).grid(row=9, column=1, padx=(3,10), sticky="e")

        # Checkbox Skip Submit Confirmation (letak di bawah folder, atas watermark)
        self.skip_check = ctk.CTkCheckBox(
            self.root,
            text="Skip Submit Confirmation",
            variable=self.skip_confirm_var,
            font=("Inter", 12, "bold"),
            checkbox_height = 16,
            checkbox_width = 16,
            corner_radius = 6,
            border_width = 2
        )
        self.skip_check.grid(row=10, column=0, columnspan=2, padx=10, pady=(10,0), sticky="w")
        
        self.label_copyright = ctk.CTkLabel(self.root, text="·········     ©ratipray     ·········", font=("Inter", 10, 'bold'), text_color="#505050")
        self.label_copyright.grid(row=11, column=0, columnspan=2, pady=10)
        
        self.start_button = ctk.CTkButton(
            self.root, text="Start Automation", font=("Inter", 12, 'bold'), height=35, command=self.start_thread, state="disabled"
        )
        self.start_button.grid(row=12, column=0, columnspan=2, padx=10, pady=(0,10), sticky="ew")

        self.log_label = ctk.CTkLabel(self.root, text="Harap isi semua kolom", font=("Inter", 10, "bold"), wraplength=320)
        self.log_label.grid(row=13, column=0, columnspan=2, padx=10, pady=(10,0))
    
    def _on_skip_change(self, *args):
        self._current_skip_status = self.skip_confirm_var.get()
        print(f"[UI Thread] Skip status berubah jadi: {self._current_skip_status}")  # debug
    
    def _push_skip_to_queue(self, *args):
        status = self.skip_confirm_var.get()
        self.skip_queue.put(status)  # kirim status terbaru ke queue
        print(f"[UI Trace] Masukin ke queue: {status}")
        
    def get_skip_confirm_status(self):
        try:
            # Coba ambil nilai terbaru dari queue (non-blocking)
            status = self.skip_queue.get_nowait()
            print(f"[Automation] Ambil dari queue: {status}")
            return status
        except queue.Empty:
            # Kalau queue kosong, ambil langsung dari var (fallback)
            status = self.skip_confirm_var.get()
            print(f"[Automation] Queue kosong, fallback: {status}")
            return status
        
    def select_excel(self):
        path = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xls")])
        if path:
            self.excel_entry.delete(0, ctk.END)
            self.excel_entry.insert(0, path)
        self.validate()

    def select_folder(self):
        path = filedialog.askdirectory()
        if path:
            self.folder_entry.delete(0, ctk.END)
            self.folder_entry.insert(0, path)
        self.validate()

    def validate(self):
        if all([
            self.username_entry.get(),
            self.password_entry.get(),
            self.excel_entry.get(),
            self.folder_entry.get()
        ]):
            self.start_button.configure(state="normal")
            self.log_label.configure(text="Siap untuk memulai")
        else:
            self.start_button.configure(state="disabled")
            self.log_label.configure(text="Harap isi semua kolom")

    def update_log(self, msg):
        self.root.after(0, lambda: self.log_label.configure(text=msg))

    def start_thread(self):
        self.start_button.configure(state="disabled")
        threading.Thread(target=self._run_automation, daemon=True).start()

    def _run_automation(self):
        excel_path = self.excel_entry.get()
        folder_path = self.folder_entry.get()
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        # ────────────────────────────────────────────────
        # VALIDASI TOKEN DULUAN
        # ────────────────────────────────────────────────
        self.update_log("Memvalidasi data...")
        try:
            response = requests.get(API_URL, timeout=10)
            response.raise_for_status()
            data = response.json()

            api_token = data.get("token")
            expired_str = data.get("expired")  # asumsi format YYYY-MM-DD

            if api_token != APP_TOKEN:
                raise ValueError("Data tidak cocok")

            if not expired_str:
                raise ValueError("Data tidak ditemukan")

            expired_date_str = expired_str.split('T')[0]  # ambil "2026-09-01"
            expired_date = datetime.strptime(expired_date_str, "%Y-%m-%d").date()
            
            today = datetime.now().date()

            if today > expired_date:
                raise ValueError("Sinkronisasi data gagal")

            self.update_log("Data valid ✓")

        except Exception as e:
            error_msg = f"Invalid Data: {str(e)}"
            self.root.after(0, lambda: messagebox.showerror(
                title="Automation Abort",
                message="Data is currently unrecognize/invalid, Process Halted"
            ))
            self.update_log(error_msg)
            self.root.after(0, lambda: self.start_button.configure(state="normal"))
            return  # HALT TOTAL - ga lanjut ke bawah

        driver = None
        try:
            self.update_log("Sedang ambil/menghubungkan browser...")
            driver = DriverHandler.get_driver()

            # Paksa ke halaman ticket supaya konsisten
            target_url = "https://cboss.mahaga-pratama.co.id/BB_TICKETING/ticket/index"
            driver.get(target_url)
            time.sleep(1.8)

            self.update_log("Baca file Excel...")
            df = pd.read_excel(excel_path)

            required_cols = ['site_id', 'indication', 'trouble', 'remark', 'action', 'problem_map', 'trouble_category']
            missing = [c for c in required_cols if c not in df.columns]
            if missing:
                raise ValueError(f"Kolom hilang di Excel: {', '.join(missing)}")

            # Tambah kolom output kalau belum ada
            if 'output_process' not in df.columns:
                df['output_process'] = ""

            total = len(df)
            for idx, row in df.iterrows():
                site = str(row.get('site_id', ''))
                self.update_log(f"Proses {idx+1}/{total} - site_id: {site}")
                initial_skip = self.get_skip_confirm_status()
                self.update_log(f"Status Skip Confirmation awal: {'Aktif' if initial_skip else 'Nonaktif'}")

                try:
                    success, msg = fill_and_submit_ticket(driver, row, folder_path, username, password, update_log_callback=self.update_log, skip_confirm_callback=self.get_skip_confirm_status)
                    if success:
                        df.at[idx, 'output_process'] = "SUKSES"
                    else:
                        df.at[idx, 'output_process'] = msg or "Gagal (lihat log)"
                except Exception as inner_e:
                    df.at[idx, 'output_process'] = f"ERROR: {str(inner_e)}"
                    self.update_log(f"Error di site {site}: {str(inner_e)}")

                # Simpan progress tiap ticket (biar aman kalau crash)
                df.to_excel(excel_path, index=False)

            self.update_log("SELESAI SEMUA! Browser tetap terbuka buat cek manual.")
            messagebox.showinfo("Selesai", "Proses autofill ticket selesai bro!\nCek Excel buat output_process.")

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error Fatal", f"Ada masalah besar:\n{str(e)}"))
            self.update_log(f"ERROR BESAR: {str(e)}")
        finally:
            self.root.after(0, lambda: self.start_button.configure(state="normal"))

    def close_browser(self):
        DriverHandler.cleanup()
        self.update_log("Browser ditutup manual. Run lagi nanti akan buka baru.")
        excel = self.excel_entry.get()
        folder = self.folder_entry.get()
        user = self.username_entry.get()
        pwd = self.password_entry.get()

        try:
            driver = DriverHandler.get_driver()   # ← ini yang penting

            # Paksa ke halaman awal (biar konsisten)
            target_url = "https://cboss.mahaga-pratama.co.id/BB_TICKETING/ticket/index"
            driver.get(target_url)
            # time.sleep(1.5)
        
            df = pd.read_excel(excel)
            required = ['site_id', 'indication', 'trouble', 'remark', 'action', 'problem_map', 'trouble_category']
            missing = [c for c in required if c not in df.columns]
            if missing:
                raise ValueError(f"Kolom hilang: {', '.join(missing)}")
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Gagal baca Excel:\n{e}"))
            self.root.after(0, lambda: self.start_button.configure(state="normal"))
            return

        try:
            for idx, row in df.iterrows():
                self.update_log(f"Memproses site_id: {row['site_id']} (baris {idx+1})")
                site_id = fill_and_submit_ticket(driver, row, folder, user, pwd)
                self.update_log(f"Selesai: {site_id}")

                # Konfirmasi manual submit
                self.root.after(0, lambda: messagebox.showinfo(
                    "Konfirmasi",
                    f"Auto-fill selesai untuk {site_id}\nKlik OK untuk SUBMIT ticket"
                ))
        except Exception as e:
            self.root.after(0, lambda err=e: messagebox.showerror("Error", str(err)))
        finally:
            driver.quit()
            self.update_log("Selesai semua / Browser ditutup")
            self.root.after(0, lambda: self.start_button.configure(state="normal"))