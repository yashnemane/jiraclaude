import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
import json
from datetime import datetime, timezone, time
from tkcalendar import DateEntry
import threading

class JiraGUI:
    def __init__(self, root):
        self.root = root
        self.backend_url = "http://127.0.0.1:3000"
        self.tickets = []
        
        self.setup_ui()
        self.check_backend_connection()
        
    def setup_ui(self):
        self.root.title("Jira Worklog Assistant")
        self.root.geometry("800x600")
        self.root.minsize(600, 400)
        
        # Create main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Status frame
        status_frame = ttk.Frame(main_frame)
        status_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        status_frame.columnconfigure(1, weight=1)
        
        self.status_label = ttk.Label(status_frame, text="Connecting to backend...", foreground="orange")
        self.status_label.grid(row=0, column=0, sticky=tk.W)
        
        self.refresh_btn = ttk.Button(status_frame, text="Refresh Tickets", command=self.refresh_tickets)
        self.refresh_btn.grid(row=0, column=2, sticky=tk.E)
        
        # Tickets frame
        tickets_frame = ttk.LabelFrame(main_frame, text="Your Tickets", padding="5")
        tickets_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        tickets_frame.columnconfigure(0, weight=1)
        tickets_frame.rowconfigure(0, weight=1)
        
        # Tickets treeview
        columns = ('Key', 'Summary', 'Status')
        self.tickets_tree = ttk.Treeview(tickets_frame, columns=columns, show='headings', height=8)
        
        # Define headings
        self.tickets_tree.heading('Key', text='Issue Key')
        self.tickets_tree.heading('Summary', text='Summary')
        self.tickets_tree.heading('Status', text='Status')
        
        # Configure column widths
        self.tickets_tree.column('Key', width=100, minwidth=80)
        self.tickets_tree.column('Summary', width=400, minwidth=200)
        self.tickets_tree.column('Status', width=100, minwidth=80)
        
        # Scrollbar for treeview
        tickets_scrollbar = ttk.Scrollbar(tickets_frame, orient=tk.VERTICAL, command=self.tickets_tree.yview)
        self.tickets_tree.configure(yscrollcommand=tickets_scrollbar.set)
        
        self.tickets_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        tickets_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Input frame
        input_frame = ttk.LabelFrame(main_frame, text="Log Work", padding="5")
        input_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        input_frame.columnconfigure(0, weight=1)
        input_frame.rowconfigure(1, weight=1)
        
        ttk.Label(input_frame, text="Describe your work (e.g., '2 hours on PROJ-123 fixing bugs'):").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        self.text_input = scrolledtext.ScrolledText(input_frame, width=70, height=4, wrap=tk.WORD)
        self.text_input.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Add date picker in the input frame after the text input
        date_frame = ttk.Frame(input_frame)
        date_frame.grid(row=2, column=0, sticky=tk.W, pady=(0, 10))
        
        # Date picker
        ttk.Label(date_frame, text="Work Date:").grid(row=0, column=0, padx=(0, 5))
        self.date_picker = DateEntry(date_frame, width=12, background='darkblue',
                                   foreground='white', borderwidth=2)
        self.date_picker.grid(row=0, column=1, padx=(0, 10))
        
        # Time picker
        ttk.Label(date_frame, text="Time:").grid(row=0, column=2, padx=(0, 5))
        
        # Hours combo
        self.hours_var = tk.StringVar(value="09")
        hours = [f"{i:02d}" for i in range(24)]
        self.hours_combo = ttk.Combobox(date_frame, values=hours, 
                                   textvariable=self.hours_var, width=3)
        self.hours_combo.grid(row=0, column=3)
        
        ttk.Label(date_frame, text=":").grid(row=0, column=4, padx=2)
        
        # Minutes combo
        self.minutes_var = tk.StringVar(value="00")
        minutes = [f"{i:02d}" for i in range(0, 60, 15)]
        self.minutes_combo = ttk.Combobox(date_frame, values=minutes, 
                                     textvariable=self.minutes_var, width=3)
        self.minutes_combo.grid(row=0, column=5)

        # Button frame
        button_frame = ttk.Frame(input_frame)
        button_frame.grid(row=3, column=0, sticky=tk.E)
        
        self.parse_btn = ttk.Button(button_frame, text="Parse Only", command=self.parse_input)
        self.parse_btn.grid(row=0, column=0, padx=(0, 5))
        
        self.submit_btn = ttk.Button(button_frame, text="Parse & Log Work", command=self.process_and_log, style="Accent.TButton")
        self.submit_btn.grid(row=0, column=1)
        
        # Results frame
        results_frame = ttk.LabelFrame(main_frame, text="Results", padding="5")
        results_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        self.results_text = scrolledtext.ScrolledText(results_frame, width=70, height=8, wrap=tk.WORD, state=tk.DISABLED)
        self.results_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Add status filter dropdown
        filter_frame = ttk.Frame(main_frame)
        filter_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        ttk.Label(filter_frame, text="Status:").grid(row=0, column=0, padx=(0, 5))
        self.status_var = tk.StringVar()
        status_combo = ttk.Combobox(filter_frame, textvariable=self.status_var, 
                               values=["", "To Do", "In Progress", "Done"])
        status_combo.grid(row=0, column=1)
        
        # Bind status change
        status_combo.bind('<<ComboboxSelected>>', lambda e: self.refresh_tickets(self.status_var.get()))
        
        # Configure grid weights for main frame
        main_frame.rowconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
    def log_message(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {level}: {message}\n"
        
        self.results_text.config(state=tk.NORMAL)
        self.results_text.insert(tk.END, formatted_message)
        self.results_text.see(tk.END)
        self.results_text.config(state=tk.DISABLED)
        
    def check_backend_connection(self):
        def check():
            try:
                response = requests.get(f"{self.backend_url}/health", timeout=5)
                if response.status_code == 200:
                    self.status_label.config(text="Connected to backend", foreground="green")
                    self.log_message("Backend connection successful")
                    # Load cached tickets
                    self.load_cached_tickets()
                else:
                    raise requests.exceptions.RequestException("Backend not healthy")
            except requests.exceptions.RequestException:
                self.status_label.config(text="Backend not connected", foreground="red")
                self.log_message("Could not connect to backend at http://127.0.0.1:5000", "ERROR")
                messagebox.showerror("Connection Error", 
                                   "Could not connect to backend server.\n\nMake sure to run: python backend_server.py")
        
        # Run in thread to avoid blocking UI
        threading.Thread(target=check, daemon=True).start()
        
    def load_cached_tickets(self):
        def load():
            try:
                response = requests.get(f"{self.backend_url}/tickets/cached", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data['success']:
                        self.tickets = data['data']
                        self.root.after(0, self.update_tickets_display)
                        self.root.after(0, lambda: self.log_message(f"Loaded {len(self.tickets)} cached tickets"))
            except requests.exceptions.RequestException as e:
                self.root.after(0, lambda: self.log_message(f"Could not load cached tickets: {e}", "ERROR"))
        
        threading.Thread(target=load, daemon=True).start()
        
    def update_tickets_display(self):
        # Clear existing items
        for item in self.tickets_tree.get_children():
            self.tickets_tree.delete(item)
        
        # Add tickets
        for ticket in self.tickets:
            self.tickets_tree.insert('', tk.END, values=(
                ticket['key'], 
                ticket['summary'][:60] + "..." if len(ticket['summary']) > 60 else ticket['summary'],
                ticket['status']
            ))
            
    def refresh_tickets(self, status=None):
        """Refresh tickets with optional status filter"""
        try:
            params = {"status": status} if status else {}
            response = requests.get(f"{self.backend_url}/tickets", params=params)
            response.raise_for_status()
            
            result = response.json()
            if result["success"]:
                self.tickets = result["data"]
                self.update_tickets_display()
                self.log_message(f"Found {len(self.tickets)} tickets" + 
                               (f" with status '{status}'" if status else ""))
            else:
                self.log_message(f"Error: {result.get('error', 'Unknown error')}", "ERROR")
                
        except Exception as e:
            self.log_message(f"Failed to refresh tickets: {str(e)}", "ERROR")

    def parse_input(self):
        user_input = self.text_input.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("Warning", "Please enter a work description")
            return
            
        def parse():
            try:
                self.parse_btn.config(state="disabled", text="Parsing...")
                self.log_message(f"Parsing input: {user_input}")
                
                response = requests.post(f"{self.backend_url}/claude/parse", 
                                       json={"input": user_input}, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    if data['success']:
                        parsed = data['data']
                        message = f"Parsed result:\n"
                        message += f"  Issue: {parsed['issue_key']}\n"
                        message += f"  Time: {parsed['time_spent']}\n"
                        message += f"  Comment: {parsed['comment']}"
                        self.root.after(0, lambda: self.log_message(message))
                    else:
                        self.root.after(0, lambda: self.log_message(f"Parse failed: {data.get('error', 'Unknown error')}", "ERROR"))
                else:
                    self.root.after(0, lambda: self.log_message(f"Server error: {response.status_code}", "ERROR"))
                    
            except requests.exceptions.RequestException as e:
                self.root.after(0, lambda: self.log_message(f"Request failed: {e}", "ERROR"))
            finally:
                self.root.after(0, lambda: self.parse_btn.config(state="normal", text="Parse Only"))
        
        threading.Thread(target=parse, daemon=True).start()
        
    def process_and_log(self):
        user_input = self.text_input.get("1.0", tk.END).strip()
        if not user_input:
            messagebox.showwarning("Input Required", "Please enter work description")
            return
        
        try:
            # Get selected date and time
            work_date = self.date_picker.get_date()
            hours = int(self.hours_var.get())
            minutes = int(self.minutes_var.get())
            
            # Combine date and time
            work_datetime = datetime.combine(
                work_date, 
                time(hour=hours, minute=minutes)
            )
            
            # Convert to UTC
            local_tz = datetime.now().astimezone().tzinfo
            work_datetime = work_datetime.replace(tzinfo=local_tz)
            utc_datetime = work_datetime.astimezone(timezone.utc)
            
            # Format for Jira API
            started_iso = utc_datetime.strftime("%Y-%m-%dT%H:%M:%S.000+0000")
            
            def process():
                try:
                    self.log_message(f"Processing: {user_input}")
                    self.log_message(f"Date/Time: {work_datetime.strftime('%Y-%m-%d %H:%M')} ({started_iso})")
                    
                    response = requests.post(
                        f"{self.backend_url}/claude/process-and-log",
                        json={
                            "input": user_input,
                            "started": started_iso
                        },
                        timeout=30
                    )
                    response.raise_for_status()
                    result = response.json()
                    
                    if result["success"]:
                        self.log_message(f"Success: {result['message']}", "INFO")
                        self.text_input.delete("1.0", tk.END)
                    else:
                        self.log_message(f"Error: {result.get('error', 'Unknown error')}", "ERROR")
                        
                except Exception as e:
                    self.log_message(f"Failed to process work log: {str(e)}", "ERROR")
                    messagebox.showerror("Error", f"Failed to log work: {str(e)}")
        
            threading.Thread(target=process, daemon=True).start()
            
        except ValueError as e:
            messagebox.showerror("Invalid Time", "Please enter valid hours (0-23) and minutes (0-59)")

def main():
    root = tk.Tk()
    app = JiraGUI(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("\nShutting down GUI...")

if __name__ == "__main__":
    main()