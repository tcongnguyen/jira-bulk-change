import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import requests
import json
import os
import pandas as pd
import pprint
import threading
import time
import logging

CONFIG_FILE = "config.json"

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class MainClass:
    def __init__(self, root):
        self.root = root
        self.root.title("Jira Bulk Change")
        self.root.geometry("1280x720")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)

        self.main_frame = ttk.Frame(self.notebook, padding=10)
        self.config_frame = ttk.Frame(self.notebook, padding=10)
        self.about_frame = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.main_frame, text="Main")
        self.notebook.add(self.config_frame, text="Configuration")
        self.notebook.add(self.about_frame, text="About")
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

        self.api_request_count = 0
        self.session = requests.Session()
        self.send_button = None

        self.create_main_page()
        self.create_config_page()
        self.create_about_page()
        self.load_config()

    def on_closing(self):
        self.session.close()
        self.root.destroy()

    def on_tab_change(self, event):
        selected_tab = event.widget.select()
        selected_text = event.widget.tab(selected_tab, "text")
        if selected_text in ["Configuration", "About"]:
            self.root.geometry("320x480")
        else:
            self.root.geometry("1280x720")

    def create_about_page(self):
        about_container = ttk.Frame(self.about_frame, padding=20)
        about_container.pack(expand=True)

        ttk.Label(
            about_container,
            text="Jira Bulk Change Utility",
            font=("Segoe UI", 16, "bold"),
            foreground="#0052CC"
        ).pack(pady=(0, 10))

        ttk.Label(
            about_container,
            text="Version: 1.5.0",
            font=("Segoe UI", 11),
            foreground="#555555"
        ).pack(pady=(0, 5))

        ttk.Label(
            about_container,
            text="Crafted by Tony",
            font=("Segoe UI", 9, "italic"),
            foreground="#888888"
        ).pack(pady=(0, 10))

        ttk.Separator(about_container, orient="horizontal").pack(fill="x", pady=10)

        ttk.Label(
            about_container,
            text="Thanks for using this tool! \nHope it makes your workflow easier.",
            wraplength=320,
            justify="center",
            font=("Segoe UI", 8),
            foreground="#333333"
        ).pack(pady=10)

    def create_config_page(self):
        ttk.Label(self.config_frame, text="Email:").grid(
            row=0, column=0, sticky="w", pady=2
        )
        self.email_entry = ttk.Entry(self.config_frame, width=30)
        self.email_entry.grid(row=0, column=1, pady=2)

        ttk.Label(self.config_frame, text="Password:").grid(
            row=1, column=0, sticky="w", pady=2
        )
        self.password_entry = ttk.Entry(self.config_frame, width=30, show="*")
        self.password_entry.grid(row=1, column=1, pady=2)

        ttk.Label(self.config_frame, text="Base URL:").grid(
            row=2, column=0, sticky="w", pady=2
        )
        self.base_url_entry = ttk.Entry(self.config_frame, width=30)
        self.base_url_entry.grid(row=2, column=1, pady=2)

        save_button = ttk.Button(
            self.config_frame, text="Save", command=self.save_config
        )
        save_button.grid(row=3, columnspan=2, pady=10)

        self.config_status_label = ttk.Label(self.config_frame, text="")
        self.config_status_label.grid(row=4, column=0, columnspan=2, pady=5)

    def create_main_page(self):
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=3)
        self.main_frame.rowconfigure(6, weight=1)

        ttk.Label(self.main_frame, text="Select Change Request:").grid(
            row=0, column=0, sticky="w", padx=10, pady=5
        )
        self.request_type_var = tk.StringVar()
        self.request_type_dropdown = ttk.Combobox(
            self.main_frame,
            textvariable=self.request_type_var,
            values=[
                "Change Resolution",
                "Put comment to ticket",
                "Get information",
                "Custom",
            ],
            state="readonly",
        )
        self.request_type_dropdown.grid(row=0, column=1, sticky="ew", pady=5)
        self.request_type_dropdown.bind(
            "<<ComboboxSelected>>", self.update_request_type
        )

        ttk.Label(self.main_frame, text="API Method:").grid(
            row=1, column=0, sticky="w", padx=10, pady=5
        )
        self.method_var = tk.StringVar()
        self.method_dropdown = ttk.Combobox(
            self.main_frame,
            textvariable=self.method_var,
            values=["GET", "POST", "PUT"],
            state="readonly",
        )
        self.method_dropdown.grid(row=1, column=1, sticky="ew", pady=5)
        self.method_dropdown.current(0)

        ttk.Label(self.main_frame, text="Ticket ID(s):").grid(
            row=2, column=0, sticky="w", padx=10, pady=5
        )
        self.issue_key_entry = tk.Text(self.main_frame, height=5, width=50)
        self.issue_key_entry.grid(row=2, column=1, sticky="ew", pady=5)

        upload_button = ttk.Button(
            self.main_frame, text="Upload File", command=self.load_issue_keys_from_file
        )
        upload_button.grid(row=2, column=2, padx=10, pady=5)

        ttk.Label(self.main_frame, text="Request Body:").grid(
            row=3, column=0, sticky="w", padx=10, pady=5
        )
        self.body_text = tk.Text(self.main_frame, height=10, width=80)
        self.body_text.grid(row=3, column=1, sticky="ew", pady=5)

        self.send_button = ttk.Button(
            self.main_frame, text="Send Request", command=self.start_request_thread
        )
        self.send_button.grid(row=4, column=0, columnspan=2, pady=10)

        ttk.Label(self.main_frame, text="Response:").grid(
            row=5, column=0, sticky="w", padx=10, pady=5
        )
        self.response_text = tk.Text(self.main_frame, height=10, width=80)
        self.response_text.grid(row=6, column=0, columnspan=2, sticky="nsew", pady=5)
        self.response_text.config(state=tk.NORMAL)

        self.progress_label = ttk.Label(self.main_frame, text="")
        self.progress_label.grid(row=7, column=0, columnspan=2, pady=5)

    def update_request_type(self, event=None):
        selected_request = self.request_type_var.get()
        self.body_text.config(state="normal")
        self.body_text.delete("1.0", tk.END)

        if selected_request == "Put comment to ticket":
            self.method_var.set("POST")
            self.method_dropdown.config(state="disabled")
            self.body_text.insert(
                tk.END,
                json.dumps(
                    {"body": "Put your comment here..."}, indent=2
                ),
            )
        elif selected_request == "Get information":
            self.method_var.set("GET")
            self.method_dropdown.config(state="disabled")
            self.body_text.config(state="disabled")
        elif selected_request == "Change Resolution":
            self.method_var.set("PUT")
            self.method_dropdown.config(state="disabled")
            self.body_text.insert(
                tk.END,
                json.dumps(
                    {"fields": {"resolution": {"name": "Deployed to Q"}}}, indent=2
                ),
            )
        else:
            self.method_dropdown.config(state="readonly")
            if self.method_var.get() == "GET":
                self.body_text.config(state="disabled")

    def load_issue_keys_from_file(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Excel/CSV files", "*.xlsx;*.xls;*.csv")]
        )
        if file_path:
            try:
                start_time = time.time()
                if file_path.endswith(".csv"):
                    df = pd.read_csv(file_path)
                else:
                    df = pd.read_excel(file_path)

                df.columns = df.columns.str.strip().str.lower()
                if "issue key" not in df.columns:
                    raise ValueError("Column 'Issue Key' not found in the file")

                issue_keys = " ".join(df["issue key"].dropna().astype(str).tolist())
                self.issue_key_entry.delete("1.0", tk.END)
                self.issue_key_entry.insert(tk.END, issue_keys)
                logging.info(
                    f"File loading took {time.time() - start_time:.2f} seconds"
                )
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {str(e)}")

    def parse_issue_keys(self):
        start_time = time.time()
        issue_keys_text = self.issue_key_entry.get("1.0", tk.END).strip()
        if not issue_keys_text:
            return []
        issue_keys = [
            key.strip()
            for key in issue_keys_text.replace(";", " ").replace(",", " ").split()
            if key
        ]
        logging.info(f"Parsing issue keys took {time.time() - start_time:.2f} seconds")
        return issue_keys

    def validate_json(self, json_str):
        start_time = time.time()
        if not json_str.strip():
            return False
        try:
            json.loads(json_str)
            logging.info(f"JSON validation took {time.time() - start_time:.2f} seconds")
            return True
        except ValueError:
            return False

    def construct_url(self, issue_key=None):
        base_url = self.base_url_entry.get().strip("/")
        request_type = self.request_type_var.get()

        if request_type == "Put comment to ticket":
            return f"{base_url}/rest/api/2/issue/{issue_key}/comment"
        elif request_type == "Change Resolution":
            return f"{base_url}/rest/api/3/issue/{issue_key}"
        elif request_type == "Get information":
            return f"{base_url}/rest/api/3/search"
        else:
            return f"{base_url}/rest/api/3/issue/{issue_key or ''}"

    def warm_up_connection(self):
        email = self.email_entry.get()
        password = self.password_entry.get()
        base_url = self.base_url_entry.get().strip("/")

        if not base_url or not email or not password:
            self.update_config_status("Warm-up skipped: Missing credentials or base URL")
            return

        self.session.auth = (email, password)
        url = f"{base_url}/rest/api/3/myself"
        headers = {"Content-Type": "application/json"}

        try:
            start_time = time.time()
            response = self.session.get(url, headers=headers, timeout=5)
            logging.info(f"Warm-up request took {time.time() - start_time:.2f} seconds")
            if response.status_code == 200:
                self.update_config_status("Warm-up successful")
            else:
                self.update_config_status(f"Warm-up failed: {response.status_code}")
        except Exception as e:
            logging.error(f"Warm-up request failed: {str(e)}")
            self.update_config_status(f"Warm-up failed: {str(e)}")

    def update_config_status(self, message):
        self.root.after(0, lambda: self.config_status_label.config(text=message))

    def update_response_text(self, message):
        self.root.after(0, lambda: self.response_text.insert(tk.END, message))

    def update_progress_label(self, message):
        self.root.after(0, lambda: self.progress_label.config(text=message))

    def enable_send_button(self):
        self.root.after(0, lambda: self.send_button.config(state="normal"))

    def start_request_thread(self):
        self.response_text.delete("1.0", tk.END)
        self.update_progress_label("Processing...")
        self.send_button.config(state="disabled")

        thread = threading.Thread(target=self.send_request)
        thread.start()

    def send_request(self):
        start_time = time.time()
        email = self.email_entry.get()
        password = self.password_entry.get()
        base_url = self.base_url_entry.get()
        method = self.method_var.get()

        if not base_url or not email or not password:
            self.update_response_text("Missing credentials or base URL!\n")
            self.update_progress_label("")
            self.enable_send_button()
            return

        headers = {"Content-Type": "application/json"}
        self.session.auth = (email, password)
        issue_keys = self.parse_issue_keys()

        if not issue_keys and self.request_type_var.get() != "Get information":
            self.update_response_text("No issue keys provided!\n")
            self.update_progress_label("")
            self.enable_send_button()
            return

        if method == "GET" and self.request_type_var.get() == "Get information":
            url = self.construct_url()
            try:
                response_start = time.time()
                response = self.session.request(
                    method, url, headers=headers, timeout=10
                )
                logging.info(
                    f"GET request took {time.time() - response_start:.2f} seconds"
                )
                if response.status_code == 200:
                    try:
                        formatted_response = pprint.pformat(response.json(), indent=2)
                        self.update_response_text(f"Response:\n{formatted_response}\n\n")
                    except ValueError:
                        self.update_response_text(f"Response (non-JSON):\n{response.text}\n\n")
                else:
                    self.update_response_text(f"Error: {response.status_code} - {response.text}\n")
            except Exception as e:
                self.update_response_text(f"Error: {str(e)}\n")
        elif method in ["POST", "PUT"]:
            if self.request_type_var.get() in [
                "Put comment to ticket",
                "Change Resolution",
            ]:
                data = None
                if self.request_type_var.get() == "Change Resolution":
                    data = {"fields": {"resolution": {"name": "Deployed to Q"}}}
                else:
                    if not self.validate_json(
                        self.body_text.get("1.0", tk.END).strip()
                    ):
                        self.update_response_text("Invalid JSON in request body!\n")
                        self.update_progress_label("")
                        self.enable_send_button()
                        return
                    data = json.loads(self.body_text.get("1.0", tk.END).strip())

                total_keys = len(issue_keys)
                for i, issue_key in enumerate(issue_keys, 1):
                    url = self.construct_url(issue_key)
                    try:
                        response_start = time.time()
                        response = self.session.request(
                            method, url, headers=headers, json=data, timeout=10
                        )
                        logging.info(
                            f"Request for {issue_key} took {time.time() - response_start:.2f} seconds"
                        )
                        if response.status_code in [200, 201, 204]:
                            self.update_response_text(
                                f"{issue_key}: Request was successful (Status Code: {response.status_code})\n"
                            )
                        else:
                            self.update_response_text(
                                f"Error for {issue_key}: {response.status_code} - {response.text}\n"
                            )
                        self.update_response_text("-" * 80 + "\n\n")
                        self.update_progress_label(f"Processing {i}/{total_keys} tickets...")
                    except Exception as e:
                        self.update_response_text(f"Error for {issue_key}: {str(e)}\n")
            else:
                if not self.validate_json(self.body_text.get("1.0", tk.END).strip()):
                    self.update_response_text("Invalid JSON in request body!\n")
                    self.update_progress_label("")
                    self.enable_send_button()
                    return

                data = json.loads(self.body_text.get("1.0", tk.END).strip())
                total_keys = len(issue_keys)
                for i, issue_key in enumerate(issue_keys, 1):
                    url = self.construct_url(issue_key)
                    try:
                        response_start = time.time()
                        response = self.session.request(
                            method, url, headers=headers, json=data, timeout=10
                        )
                        logging.info(
                            f"Request for {issue_key} took {time.time() - response_start:.2f} seconds"
                        )
                        if response.status_code in [200, 201, 204]:
                            self.update_response_text(
                                f"{issue_key}: Request was successful (Status Code: {response.status_code})\n"
                            )
                        else:
                            self.update_response_text(
                                f"Error for {issue_key}: {response.status_code} - {response.text}\n"
                            )
                        self.update_response_text("-" * 80 + "\n\n")
                        self.update_progress_label(f"Processing {i}/{total_keys} tickets...")
                    except Exception as e:
                        self.update_response_text(f"Error for {issue_key}: {str(e)}\n")
        else:
            self.update_response_text("Invalid request type or method combination!\n")

        logging.info(
            f"Total request processing took {time.time() - start_time:.2f} seconds"
        )
        self.update_progress_label("Completed")
        self.enable_send_button()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as file:
                    config = json.load(file)
                    self.email_entry.delete(0, tk.END)
                    self.email_entry.insert(0, config.get("email", ""))
                    self.password_entry.delete(0, tk.END)
                    self.password_entry.insert(0, config.get("password", ""))
                    self.base_url_entry.delete(0, tk.END)
                    self.base_url_entry.insert(0, config.get("base_url", ""))
                threading.Thread(target=self.warm_up_connection, daemon=True).start()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load config: {str(e)}")

    def save_config(self):
        config = {
            "email": self.email_entry.get(),
            "password": self.password_entry.get(),
            "base_url": self.base_url_entry.get(),
        }
        try:
            with open(CONFIG_FILE, "w") as file:
                json.dump(config, file, indent=4)
            messagebox.showinfo("Success", "Configuration saved successfully!")
            threading.Thread(target=self.warm_up_connection, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save config: {str(e)}")


if __name__ == "__main__":
    root = tk.Tk()
    app = MainClass(root)
    root.mainloop()