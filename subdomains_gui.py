#!/usr/bin/env python3

import subprocess
import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
from datetime import datetime
import json
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class SubdomainEnumeratorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Subdomain Enumeration Tool")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Variables
        self.domain_var = tk.StringVar()
        self.output_dir_var = tk.StringVar(value="subdomain_results")
        self.threads_var = tk.IntVar(value=10)
        self.is_running = False
        self.all_subdomains = set()
        self.results_summary = {}
        
        # Setup UI
        self.setup_ui()
        
    def setup_ui(self):
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Header Frame
        header_frame = tk.Frame(self.root, bg="#2c3e50", height=80)
        header_frame.pack(fill=tk.X, padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame, 
            text="🔍 Subdomain Enumeration Tool",
            font=("Arial", 20, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        title_label.pack(pady=20)
        
        # Main Container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Input Frame
        input_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Domain Input
        ttk.Label(input_frame, text="Target Domain:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)
        domain_entry = ttk.Entry(input_frame, textvariable=self.domain_var, width=50, font=("Arial", 10))
        domain_entry.grid(row=0, column=1, columnspan=2, sticky=tk.EW, pady=5, padx=5)
        
        # Output Directory
        ttk.Label(input_frame, text="Output Directory:", font=("Arial", 10, "bold")).grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(input_frame, textvariable=self.output_dir_var, width=40, font=("Arial", 10)).grid(row=1, column=1, sticky=tk.EW, pady=5, padx=5)
        ttk.Button(input_frame, text="Browse", command=self.browse_directory, width=10).grid(row=1, column=2, pady=5, padx=5)
        
        # Threads
        ttk.Label(input_frame, text="Parallel Threads:", font=("Arial", 10, "bold")).grid(row=2, column=0, sticky=tk.W, pady=5)
        threads_spinbox = ttk.Spinbox(input_frame, from_=1, to=20, textvariable=self.threads_var, width=10, font=("Arial", 10))
        threads_spinbox.grid(row=2, column=1, sticky=tk.W, pady=5, padx=5)
        
        input_frame.columnconfigure(1, weight=1)
        
        # Control Buttons Frame
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.start_button = tk.Button(
            control_frame,
            text="▶ START SCAN",
            command=self.start_scan,
            bg="#27ae60",
            fg="white",
            font=("Arial", 12, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2"
        )
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = tk.Button(
            control_frame,
            text="⏹ STOP",
            command=self.stop_scan,
            bg="#e74c3c",
            fg="white",
            font=("Arial", 12, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        self.clear_button = tk.Button(
            control_frame,
            text="🗑 CLEAR",
            command=self.clear_output,
            bg="#95a5a6",
            fg="white",
            font=("Arial", 12, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2"
        )
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        self.save_button = tk.Button(
            control_frame,
            text="💾 SAVE RESULTS",
            command=self.save_results,
            bg="#3498db",
            fg="white",
            font=("Arial", 12, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.save_button.pack(side=tk.LEFT, padx=5)
        
        # Progress Frame
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.progress_label = ttk.Label(progress_frame, text="Ready to scan", font=("Arial", 9))
        self.progress_label.pack(side=tk.LEFT, padx=5)
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate', length=300)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # Output Notebook (Tabs)
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # Console Tab
        console_frame = ttk.Frame(notebook)
        notebook.add(console_frame, text="📋 Console Output")
        
        self.console_text = scrolledtext.ScrolledText(
            console_frame,
            wrap=tk.WORD,
            width=80,
            height=20,
            font=("Courier", 9),
            bg="#1e1e1e",
            fg="#00ff00",
            insertbackground="white"
        )
        self.console_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Results Tab
        results_frame = ttk.Frame(notebook)
        notebook.add(results_frame, text="📊 Results")
        
        self.results_text = scrolledtext.ScrolledText(
            results_frame,
            wrap=tk.WORD,
            width=80,
            height=20,
            font=("Courier", 9),
            bg="#f8f9fa",
            fg="#2c3e50"
        )
        self.results_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Statistics Tab
        stats_frame = ttk.Frame(notebook)
        notebook.add(stats_frame, text="📈 Statistics")
        
        self.stats_text = scrolledtext.ScrolledText(
            stats_frame,
            wrap=tk.WORD,
            width=80,
            height=20,
            font=("Courier", 10),
            bg="#ecf0f1",
            fg="#2c3e50"
        )
        self.stats_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Status Bar
        status_frame = tk.Frame(self.root, bg="#34495e", height=30)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(
            status_frame,
            text="Status: Ready",
            bg="#34495e",
            fg="white",
            font=("Arial", 9),
            anchor=tk.W
        )
        self.status_label.pack(side=tk.LEFT, padx=10)
        
    def browse_directory(self):
        directory = filedialog.askdirectory()
        if directory:
            self.output_dir_var.set(directory)
    
    def log_console(self, message):
        self.console_text.insert(tk.END, message + "\n")
        self.console_text.see(tk.END)
        self.root.update_idletasks()
    
    def clean_domain(self, domain):
        domain = domain.replace('https://', '').replace('http://', '')
        domain = domain.replace('www.', '')
        domain = domain.split('/')[0]
        domain = domain.split(':')[0]
        return domain.strip()
    
    def check_tool_installed(self, tool_name, command=None):
        if command is None:
            command = tool_name
        return shutil.which(command) is not None
    
    def run_tool(self, cmd, tool_name):
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=60
            )
            return result.stdout if result.stdout else result.stderr
        except:
            return None
    
    def process_tool(self, tool_func, tool_name):
        if not self.is_running:
            return
        
        self.log_console(f"[*] Running {tool_name}...")
        output = tool_func()
        
        if output and output.strip():
            lines = [line.strip() for line in output.split('\n') if line.strip()]
            found = 0
            
            for line in lines:
                subdomain = line.split()[0] if line else ''
                if subdomain and '.' in subdomain and self.domain in subdomain:
                    self.all_subdomains.add(subdomain)
                    found += 1
            
            if found > 0:
                self.log_console(f"[✓] {tool_name}: found {found} subdomains")
                self.results_summary[tool_name] = {'status': 'success', 'results': found}
            else:
                self.log_console(f"[!] {tool_name}: no valid subdomains")
                self.results_summary[tool_name] = {'status': 'no_results'}
        else:
            self.results_summary[tool_name] = {'status': 'no_results'}
    
    def run_subfinder(self):
        if not self.check_tool_installed('subfinder'):
            return None
        return self.run_tool(f"subfinder -d {self.domain} -silent", "subfinder")
    
    def run_assetfinder(self):
        if not self.check_tool_installed('assetfinder'):
            return None
        return self.run_tool(f"assetfinder --subs-only {self.domain}", "assetfinder")
    
    def run_amass(self):
        if not self.check_tool_installed('amass'):
            return None
        return self.run_tool(f"amass enum -passive -d {self.domain} -nocolor", "amass")
    
    def run_crtsh(self):
        if not self.check_tool_installed('curl') or not self.check_tool_installed('jq'):
            return None
        return self.run_tool(f"curl -s 'https://crt.sh/?q=%.{self.domain}&output=json' | jq -r '.[].name_value' 2>/dev/null | sed 's/\\*\\.//g' | sort -u", "crtsh")
    
    def run_hackertarget(self):
        if not self.check_tool_installed('curl'):
            return None
        return self.run_tool(f"curl -s 'https://api.hackertarget.com/hostsearch/?q={self.domain}' | cut -d',' -f1", "hackertarget")
    
    def run_threatcrowd(self):
        if not self.check_tool_installed('curl'):
            return None
        return self.run_tool(f"curl -s 'https://www.threatcrowd.org/searchApi/v2/domain/report/?domain={self.domain}' | jq -r '.subdomains[]?' 2>/dev/null", "threatcrowd")
    
    def scan_worker(self):
        self.domain = self.clean_domain(self.domain_var.get())
        
        if not self.domain:
            messagebox.showerror("Error", "Please enter a domain!")
            self.stop_scan()
            return
        
        self.log_console(f"{'='*60}")
        self.log_console(f"SUBDOMAIN ENUMERATION: {self.domain}")
        self.log_console(f"{'='*60}\n")
        
        # List of tools
        tools = [
            (self.run_subfinder, "subfinder"),
            (self.run_assetfinder, "assetfinder"),
            (self.run_amass, "amass"),
            (self.run_crtsh, "crtsh"),
            (self.run_hackertarget, "hackertarget"),
            (self.run_threatcrowd, "threatcrowd"),
        ]
        
        # Run tools in parallel
        with ThreadPoolExecutor(max_workers=self.threads_var.get()) as executor:
            futures = {executor.submit(self.process_tool, func, name): name for func, name in tools}
            
            for future in as_completed(futures):
                if not self.is_running:
                    break
                try:
                    future.result()
                except Exception as e:
                    self.log_console(f"[!] Error: {str(e)}")
        
        if self.is_running:
            self.display_results()
            self.status_label.config(text=f"Status: Completed - Found {len(self.all_subdomains)} subdomains")
            self.save_button.config(state=tk.NORMAL)
        
        self.stop_scan()
    
    def display_results(self):
        # Display in Results tab
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, f"{'='*60}\n")
        self.results_text.insert(tk.END, f"FOUND {len(self.all_subdomains)} UNIQUE SUBDOMAINS\n")
        self.results_text.insert(tk.END, f"{'='*60}\n\n")
        
        for subdomain in sorted(self.all_subdomains):
            self.results_text.insert(tk.END, f"{subdomain}\n")
        
        # Display statistics
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(tk.END, f"{'='*60}\n")
        self.stats_text.insert(tk.END, f"ENUMERATION STATISTICS\n")
        self.stats_text.insert(tk.END, f"{'='*60}\n\n")
        self.stats_text.insert(tk.END, f"Target Domain: {self.domain}\n")
        self.stats_text.insert(tk.END, f"Total Subdomains: {len(self.all_subdomains)}\n\n")
        self.stats_text.insert(tk.END, f"Results by Tool:\n")
        self.stats_text.insert(tk.END, f"{'-'*60}\n")
        
        for tool, info in sorted(self.results_summary.items(), key=lambda x: x[1].get('results', 0), reverse=True):
            status = info.get('status')
            if status == 'success':
                results = info.get('results', 0)
                self.stats_text.insert(tk.END, f"  • {tool:15s} : {results:4d} subdomains\n")
        
        self.log_console(f"\n{'='*60}")
        self.log_console(f"[✓] SCAN COMPLETED - Found {len(self.all_subdomains)} unique subdomains")
        self.log_console(f"{'='*60}\n")
    
    def start_scan(self):
        self.is_running = True
        self.all_subdomains.clear()
        self.results_summary.clear()
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.save_button.config(state=tk.DISABLED)
        self.progress_bar.start(10)
        self.status_label.config(text="Status: Scanning...")
        self.progress_label.config(text="Scanning in progress...")
        
        # Run in separate thread
        scan_thread = threading.Thread(target=self.scan_worker, daemon=True)
        scan_thread.start()
    
    def stop_scan(self):
        self.is_running = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.progress_bar.stop()
        self.progress_label.config(text="Ready to scan")
    
    def clear_output(self):
        self.console_text.delete(1.0, tk.END)
        self.results_text.delete(1.0, tk.END)
        self.stats_text.delete(1.0, tk.END)
        self.all_subdomains.clear()
        self.results_summary.clear()
        self.status_label.config(text="Status: Ready")
        self.save_button.config(state=tk.DISABLED)
    
    def save_results(self):
        if not self.all_subdomains:
            messagebox.showwarning("Warning", "No results to save!")
            return
        
        output_dir = self.output_dir_var.get()
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_domain = self.domain.replace('/', '_').replace(':', '_')
        output_file = f"{output_dir}/subdomains_{safe_domain}_{timestamp}.txt"
        summary_file = f"{output_dir}/summary_{safe_domain}_{timestamp}.json"
        
        # Save subdomains
        with open(output_file, 'w') as f:
            for subdomain in sorted(self.all_subdomains):
                f.write(f"{subdomain}\n")
        
        # Save summary
        summary = {
            'domain': self.domain,
            'timestamp': timestamp,
            'total_subdomains': len(self.all_subdomains),
            'tools_run': self.results_summary
        }
        
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        messagebox.showinfo(
            "Success", 
            f"Results saved!\n\n📄 Subdomains: {output_file}\n📊 Summary: {summary_file}"
        )
        self.log_console(f"\n[✓] Results saved to: {output_file}")

def main():
    root = tk.Tk()
    app = SubdomainEnumeratorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
