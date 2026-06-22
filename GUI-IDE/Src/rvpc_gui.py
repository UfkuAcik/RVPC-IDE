import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import subprocess
import threading
import sys
import os
import re

class RVPCApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RVPC Full-Featured IDE (Workspace & Multi-Tab)")
        window_width = 1280
        window_height = 800
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width/2 - window_width / 2)
        center_y = int(screen_height/2 - window_height / 2)
        self.geometry(f"{window_width}x{window_height}+{center_x}+{center_y}")
        self.configure(bg="#1e1e1e")
        
        self.repo_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Set default workspace directory
        default_workspace = os.path.join(os.path.dirname(self.repo_dir), "Workspace")
        self.workspace_dir = default_workspace if os.path.exists(default_workspace) else self.repo_dir

        # Add minichlink tool path to system PATH so PlatformIO can find it
        minichlink_path = os.path.join(self.repo_dir, "tools", "minichlink")
        if os.path.exists(minichlink_path):
            os.environ["PATH"] = minichlink_path + os.pathsep + os.environ.get("PATH", "")
        
        # Multi-tab data structures
        self.open_tabs = {}      # Maps file_path -> (frame, text_widget)
        self.tab_paths = {}      # Maps frame str(ID) -> file_path
        
        self.setup_syntax_config()
        self.create_widgets()
        
        self.load_workspace_tree() # Load the treeview on startup
        
        # Shortcuts
        self.bind("<Control-s>", self.save_code)
        self.bind("<Control-w>", self.close_current_tab)
        
    def setup_syntax_config(self):
        # Basic Syntax Regex Rules for C/C++
        keywords = r'\b(int|void|if|else|while|for|return|char|struct|typedef|uint8_t|uint16_t|uint32_t|float|double|switch|case|break|continue|default)\b'
        self.syntax_patterns = {
            "keyword": keywords,
            "macro": r'(^\s*#\s*\w+)',
            "macro_include": r'(<[^>]+>|"[^"]+\.h")', # e.g. #include <stdio.h>
            "string": r'("[^"]*")',
            "number": r'\b(\d+)\b',
            "comment": r'(//.*|/\*[\s\S]*?\*/)'
        }
        
    def configure_tags(self, text_widget):
        # VSCode Dark theme style configuration
        text_widget.tag_config("keyword", foreground="#c586c0") # Pink
        text_widget.tag_config("macro", foreground="#c586c0")
        text_widget.tag_config("macro_include", foreground="#ce9178") # Orange
        text_widget.tag_config("string", foreground="#ce9178") # Orange
        text_widget.tag_config("number", foreground="#b5cea8") # Light Green
        text_widget.tag_config("comment", foreground="#6a9955", font=("Consolas", 11, "italic")) # Green, Italic

    def create_widgets(self):
        # 1. TOP PANEL (Project Selection and Device Status)
        top_frame = tk.Frame(self, bg="#2d2d2d")
        top_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
        
        self.lbl_proj = tk.Label(top_frame, text=f"📂 Workspace: {os.path.basename(self.workspace_dir)}", bg="#2d2d2d", fg="#4caf50", font=("Segoe UI", 11, "bold"))
        self.lbl_proj.pack(side=tk.LEFT, padx=10, pady=10)
        
        btn_select = tk.Button(top_frame, text="Select Workspace", command=self.select_workspace, bg="#444444", fg="white", font=("Segoe UI", 9), cursor="hand2", relief=tk.FLAT)
        btn_select.pack(side=tk.LEFT, padx=5, pady=10)

        # Device Connection Status Area
        status_frame = tk.Frame(top_frame, bg="#2d2d2d")
        status_frame.pack(side=tk.RIGHT, padx=10)
        
        self.lbl_status = tk.Label(status_frame, text="Status: 🟡 Unknown", bg="#2d2d2d", fg="#ffcc00", font=("Segoe UI", 10, "bold"))
        self.lbl_status.pack(side=tk.LEFT, padx=10)
        
        btn_check = tk.Button(status_frame, text="🔗 Check Connection", command=self.check_connection, bg="#444444", fg="white", font=("Segoe UI", 9), cursor="hand2", relief=tk.FLAT)
        btn_check.pack(side=tk.LEFT, padx=5)

        # 2. MAIN BODY (3-Part Split View)
        paned_window = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg="#1e1e1e", sashwidth=6, sashrelief=tk.RAISED)
        paned_window.pack(expand=True, fill=tk.BOTH, padx=10, pady=5)
        
        # ---------------- FAR LEFT PANEL: FILE EXPLORER ----------------
        tree_frame = tk.Frame(paned_window, bg="#252526")
        paned_window.add(tree_frame, minsize=200, width=250)
        
        tree_lbl = tk.Label(tree_frame, text="WORKSPACE EXPLORER", bg="#252526", fg="#cccccc", font=("Segoe UI", 9, "bold"))
        tree_lbl.pack(fill=tk.X, pady=(5, 5))
        
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#1e1e1e", foreground="#d4d4d4", fieldbackground="#1e1e1e", borderwidth=0, font=("Segoe UI", 10))
        style.map('Treeview', background=[('selected', '#094771')])
        
        self.tree = ttk.Treeview(tree_frame, show="tree")
        self.tree.pack(expand=True, fill=tk.BOTH, padx=5, pady=5)
        self.tree.bind("<Double-1>", self.on_tree_double_click)
        
        # ---------------- MIDDLE PANEL: MULTI-TAB EDITOR ----------------
        editor_frame = tk.Frame(paned_window, bg="#1e1e1e")
        paned_window.add(editor_frame, minsize=400, width=600)
        
        editor_top = tk.Frame(editor_frame, bg="#333333")
        editor_top.pack(fill=tk.X, pady=(0, 0))
        
        # Tab closing and saving buttons
        btn_close = tk.Button(editor_top, text="❌ Close This Tab (Ctrl+W)", command=self.close_current_tab, bg="#d32f2f", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=tk.FLAT)
        btn_close.pack(side=tk.RIGHT, padx=5, pady=5)
        
        btn_save = tk.Button(editor_top, text="💾 Save (Ctrl+S)", command=self.save_code, bg="#005a9e", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=tk.FLAT)
        btn_save.pack(side=tk.RIGHT, padx=5, pady=5)
        
        wd_frame = tk.Frame(editor_top, bg="#333333")
        wd_frame.pack(side=tk.RIGHT, padx=10, pady=5, fill=tk.X, expand=True)
        
        lbl_wd_prefix = tk.Label(wd_frame, text="WD:", bg="#333333", fg="#cccccc", font=("Segoe UI", 9))
        lbl_wd_prefix.pack(side=tk.LEFT, padx=(0, 5))
        
        entry_frame = tk.Frame(wd_frame, bg="#333333")
        entry_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.wd_entry_var = tk.StringVar()
        self.wd_entry = tk.Entry(entry_frame, textvariable=self.wd_entry_var, bg="#1e1e1e", fg="#cccccc", font=("Segoe UI", 9), readonlybackground="#1e1e1e", relief=tk.FLAT, state="readonly")
        self.wd_entry.pack(side=tk.TOP, fill=tk.X, expand=True)
        
        style.configure("Horizontal.TScrollbar", background="#333333", troughcolor="#1e1e1e", bordercolor="#1e1e1e", arrowcolor="#cccccc", lightcolor="#333333", darkcolor="#333333")
        wd_scroll = ttk.Scrollbar(entry_frame, orient=tk.HORIZONTAL, command=self.wd_entry.xview, style="Horizontal.TScrollbar")
        wd_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.wd_entry.config(xscrollcommand=wd_scroll.set)
        
        # Notebook for Tabs
        style.configure("TNotebook", background="#1e1e1e", borderwidth=0)
        style.configure("TNotebook.Tab", background="#2d2d2d", foreground="#d4d4d4", padding=[10, 2], font=("Segoe UI", 9))
        style.map("TNotebook.Tab", background=[("selected", "#1e1e1e")], foreground=[("selected", "#ffffff")])
        
        self.notebook = ttk.Notebook(editor_frame)
        self.notebook.pack(expand=True, fill=tk.BOTH)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        
        # ---------------- RIGHT PANEL: TERMINAL AND BUTTONS ----------------
        right_frame = tk.Frame(paned_window, bg="#1e1e1e")
        paned_window.add(right_frame, minsize=300, width=400)
        
        btn_frame = tk.Frame(right_frame, bg="#1e1e1e")
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        btn_style = {"font": ("Segoe UI", 10, "bold"), "bg": "#333333", "fg": "white", "activebackground": "#555555", "relief": tk.FLAT, "cursor": "hand2"}
        
        self.btn_setup = tk.Button(btn_frame, text="⚙️ Setup", command=lambda: self.run_command("setup"), **btn_style)
        self.btn_setup.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        
        self.btn_build = tk.Button(btn_frame, text="🛠️ Build", command=lambda: self.run_command("build"), **btn_style)
        self.btn_build.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        
        self.btn_clean = tk.Button(btn_frame, text="🗑️ Clean Build", command=lambda: self.run_command("clean"), **btn_style)
        self.btn_clean.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        
        flash_style = btn_style.copy()
        flash_style["bg"] = "#2e7d32"
        flash_style["activebackground"] = "#4caf50"
        self.btn_flash = tk.Button(btn_frame, text="🚀 Flash", command=lambda: self.check_connection(auto_flash=True), **flash_style)
        self.btn_flash.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        
        self.btn_clean_logs = tk.Button(right_frame, text="🧹 Clean Logs", command=self.clean_logs, **btn_style)
        self.btn_clean_logs.pack(fill=tk.X, padx=2, pady=(0, 10))
        
        self.log_area = scrolledtext.ScrolledText(right_frame, bg="#000000", fg="#00ff00", font=("Consolas", 10), state=tk.DISABLED, relief=tk.FLAT)
        self.log_area.pack(expand=True, fill=tk.BOTH)
        
        self.log("RVPC IDE: Workspace and Multi-Tab support activated.")
        self.log("Flash command will compile the project of the currently active tab.")
        self.log("-" * 50)

    # --- CONNECTION CHECK OPERATIONS ---
    def check_connection(self, auto_flash=False):
        self.lbl_status.config(text="Status: ⏳ Checking...", fg="#ffcc00")
        if auto_flash:
            self.log("\n>>> Checking hardware connection before flashing...")
        else:
            self.log("\n>>> Manually checking hardware connection...")
            
        self.update_idletasks()
        
        def run_check():
            try:
                creation_flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                process = subprocess.run(["minichlink"], capture_output=True, text=True, creationflags=creation_flags)
                output = process.stdout + process.stderr
                
                if "Could not" in output or "Error" in output or "No WCH-Link" in output or "failed" in output.lower():
                    success = False
                else:
                    success = True
                    
                self.after(0, self.update_status_ui, success, auto_flash)
            except FileNotFoundError:
                self.after(0, self.update_status_ui, False, auto_flash, "minichlink.exe tool not found. Please complete the setup.")
            except Exception as e:
                self.after(0, self.update_status_ui, False, auto_flash, str(e))
                
        threading.Thread(target=run_check, daemon=True).start()

    def update_status_ui(self, success, auto_flash, err_msg=""):
        if success:
            self.lbl_status.config(text="Status: 🟢 WCH-LinkE Connected", fg="#4caf50")
            self.log("[SUCCESS] Device connection detected!")
            if auto_flash:
                self.run_command("flash")
        else:
            self.lbl_status.config(text="Status: 🔴 Device Not Found", fg="#f44336")
            self.log(f"[ERROR] Could not communicate with device. {err_msg}")
            if auto_flash:
                self.log("[CANCELLED] Flash process aborted because the device was not found.")

    # --- FILE TREE OPERATIONS ---
    def load_workspace_tree(self):
        self.tree.delete(*self.tree.get_children())
        root_node = self.tree.insert("", "end", text=os.path.basename(self.workspace_dir), open=True, values=(self.workspace_dir, "dir"))
        self.populate_tree(root_node, self.workspace_dir)

    def populate_tree(self, parent, path):
        try:
            items = os.listdir(path)
            items = [i for i in items if not i.startswith('.')]
            folders = sorted([i for i in items if os.path.isdir(os.path.join(path, i))])
            files = sorted([i for i in items if not os.path.isdir(os.path.join(path, i))])
            
            for folder in folders:
                folder_path = os.path.join(path, folder)
                node = self.tree.insert(parent, "end", text="📁 " + folder, values=(folder_path, "dir"), open=False)
                self.populate_tree(node, folder_path)
                
            for file in files:
                file_path = os.path.join(path, file)
                self.tree.insert(parent, "end", text="📄 " + file, values=(file_path, "file"))
        except Exception:
            pass

    def on_tree_double_click(self, event):
        item_id = self.tree.selection()
        if not item_id: return
        item = self.tree.item(item_id[0])
        path, item_type = item["values"][0], item["values"][1]
        if item_type == "file":
            self.load_file(path)

    def select_workspace(self):
        selected = filedialog.askdirectory(initialdir=os.path.dirname(self.repo_dir), title="Select Workspace Folder")
        if selected:
            self.workspace_dir = selected
            self.lbl_proj.config(text=f"📂 Workspace: {os.path.basename(self.workspace_dir)}")
            self.log(f"\n[INFO] Workspace changed to: {self.workspace_dir}")
            self.load_workspace_tree()

    # --- MULTI-TAB EDITOR OPERATIONS ---
    def get_active_filepath(self):
        try:
            current_tab_id = self.notebook.select()
            return self.tab_paths.get(current_tab_id, None)
        except tk.TclError:
            return None # No tabs open

    def get_active_text_widget(self):
        filepath = self.get_active_filepath()
        if filepath and filepath in self.open_tabs:
            return self.open_tabs[filepath][1]
        return None

    def on_tab_changed(self, event):
        filepath = self.get_active_filepath()
        if filepath:
            self.wd_entry_var.set(filepath)
            self.wd_entry.xview_moveto(1.0)
        else:
            self.wd_entry_var.set("")

    def load_file(self, filepath):
        # If already open, select that tab
        if filepath in self.open_tabs:
            frame, _ = self.open_tabs[filepath]
            self.notebook.select(frame)
            return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
                
            # Create new tab
            frame = tk.Frame(self.notebook, bg="#1e1e1e")
            
            line_numbers = tk.Text(frame, width=4, padx=3, takefocus=0, border=0, background="#1e1e1e", foreground="#858585", font=("Consolas", 11), state="disabled")
            line_numbers.pack(side=tk.LEFT, fill=tk.Y)
            
            text_widget = scrolledtext.ScrolledText(frame, bg="#1e1e1e", fg="#d4d4d4", insertbackground="white", font=("Consolas", 11), undo=True, relief=tk.FLAT, bd=1, highlightthickness=1, highlightbackground="#333")
            text_widget.pack(expand=True, fill=tk.BOTH)
            text_widget.insert(tk.END, content)
            
            def update_line_numbers(*args):
                line_numbers.config(state="normal")
                line_numbers.delete("1.0", tk.END)
                lines = int(text_widget.index('end-1c').split('.')[0])
                line_number_string = "\n".join(str(i) for i in range(1, lines + 1))
                line_numbers.insert("1.0", line_number_string)
                line_numbers.config(state="disabled")
                line_numbers.yview_moveto(text_widget.yview()[0])
            
            # Setup syntax rules
            self.configure_tags(text_widget)
            text_widget.bind("<KeyRelease>", lambda e, tw=text_widget: [self.on_key_release(e, tw), update_line_numbers()])
            text_widget.bind("<MouseWheel>", lambda e: text_widget.after(10, update_line_numbers))
            text_widget.bind("<Configure>", lambda e: update_line_numbers())
            if hasattr(text_widget, 'vbar'):
                text_widget.vbar.configure(command=lambda *args: [text_widget.yview(*args), update_line_numbers()])
            
            # Update once initially
            update_line_numbers()
            
            # Add to notebook and dictionaries
            tab_name = os.path.basename(filepath)
            self.notebook.add(frame, text="📝 " + tab_name)
            self.notebook.select(frame)
            
            self.open_tabs[filepath] = (frame, text_widget)
            self.tab_paths[str(frame)] = filepath
            
            # Apply initial syntax highlighting
            self.apply_syntax_highlighting(text_widget)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open file:\n{str(e)}")

    def close_current_tab(self, event=None):
        try:
            current_tab_id = self.notebook.select()
            filepath = self.tab_paths.get(current_tab_id)
            if filepath:
                # Remove from tracking
                del self.open_tabs[filepath]
                del self.tab_paths[current_tab_id]
                self.notebook.forget(current_tab_id)
        except tk.TclError:
            pass # No tabs open

    def save_code(self, event=None):
        filepath = self.get_active_filepath()
        text_widget = self.get_active_text_widget()
        
        if not filepath or not text_widget:
            return
            
        content = text_widget.get("1.0", tk.END).rstrip("\n")
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            self.log(f"[SUCCESS] File saved: {os.path.basename(filepath)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file:\n{str(e)}")

    # --- SYNTAX HIGHLIGHTING ---
    def on_key_release(self, event, text_widget):
        if event.keysym in ("Return", "space", "BackSpace", "Delete", "bracketright", "parenright", "slash", "asterisk", "v"):
            self.apply_syntax_highlighting(text_widget)

    def apply_syntax_highlighting(self, text_widget):
        content = text_widget.get("1.0", tk.END)
        for tag in self.syntax_patterns.keys():
            text_widget.tag_remove(tag, "1.0", tk.END)
            
        for tag, pattern in self.syntax_patterns.items():
            for match in re.finditer(pattern, content, re.MULTILINE):
                start_idx = f"1.0 + {match.start()} chars"
                end_idx = f"1.0 + {match.end()} chars"
                text_widget.tag_add(tag, start_idx, end_idx)

    # --- DYNAMIC PROJECT CONTEXT ---
    def get_project_root_for_active_file(self):
        filepath = self.get_active_filepath()
        if not filepath:
            return None
            
        # Walk up the directory tree looking for platformio.ini
        current_dir = os.path.dirname(filepath)
        while current_dir and current_dir != os.path.dirname(current_dir): # Until root
            if os.path.exists(os.path.join(current_dir, "platformio.ini")):
                return current_dir
            current_dir = os.path.dirname(current_dir)
            
        return None # Not found

    # --- TERMINAL OPERATIONS ---
    def log(self, message):
        self.log_area.configure(state=tk.NORMAL)
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.see(tk.END)
        self.log_area.configure(state=tk.DISABLED)

    def clean_logs(self):
        self.log_area.configure(state=tk.NORMAL)
        self.log_area.delete("1.0", tk.END)
        self.log_area.configure(state=tk.DISABLED)

    def set_buttons_state(self, state):
        self.btn_setup.config(state=state)
        self.btn_build.config(state=state)
        self.btn_flash.config(state=state)
        self.btn_clean.config(state=state)
        self.btn_clean_logs.config(state=state)

    def run_command(self, action):
        if action == "setup":
            # Setup can run anywhere
            target_dir = self.workspace_dir
        else:
            # Build, Flash, Clean requires a project context
            target_dir = self.get_project_root_for_active_file()
            if not target_dir:
                self.log("[ERROR] Cannot execute command. Please open a file from a valid PlatformIO project (must contain platformio.ini).")
                return
            
            # Save the active file before building/flashing
            if action in ["build", "flash"]:
                self.save_code()
                
        self.set_buttons_state(tk.DISABLED)
        self.log(f"\n[{action.upper()}] PROCESS STARTED...")
        self.log(f"Target Project: {os.path.basename(target_dir)}")
        
        if action == "setup":
            cmd = [sys.executable, "-m", "pip", "install", "-U", "platformio"]
        elif action == "build":
            cmd = ["pio", "run"]
        elif action == "flash":
            cmd = ["pio", "run", "--target", "upload"]
        elif action == "clean":
            cmd = ["pio", "run", "--target", "clean"]
        
        def run_thread():
            try:
                creation_flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                process = subprocess.Popen(cmd, cwd=target_dir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, creationflags=creation_flags)
                for line in iter(process.stdout.readline, ''):
                    self.after(0, self.log, line.strip('\r\n'))
                process.stdout.close()
                process.wait()
                
                if process.returncode == 0:
                    self.after(0, self.log, ">>> PROCESS COMPLETED SUCCESSFULLY.")
                else:
                    self.after(0, self.log, f">>> PROCESS FAILED (Exit Code: {process.returncode}).")
            except Exception as e:
                self.after(0, self.log, f">>> EXECUTION ERROR: {str(e)}")
            finally:
                self.after(0, self.set_buttons_state, tk.NORMAL)
                
        threading.Thread(target=run_thread, daemon=True).start()

if __name__ == "__main__":
    app = RVPCApp()
    app.mainloop()
