import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import PyPDF2
import os
from pathlib import Path
import shutil
from PIL import Image, ImageTk, ImageDraw
import io

# Try to import pdf2image for better thumbnails
try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False
    print("pdf2image not available - using alternative methods")

# Try to import PyMuPDF for real PDF rendering
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
    print("PyMuPDF available - will generate real PDF thumbnails")
except ImportError:
    PYMUPDF_AVAILABLE = False
    print("PyMuPDF not available - using simulated thumbnails")


class PDFEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF Editor - Merge, Split & Organize")
        self.root.geometry("800x600")
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        self.setup_ui()
        
        # Bind window resize event for responsive layout
        self.root.bind("<Configure>", self.on_window_configure)
        
        # Track last window size to avoid unnecessary refreshes
        self.last_window_size = (self.root.winfo_width(), self.root.winfo_height())
        
    def on_window_configure(self, event):
        """Handle window resize events"""
        # Only respond to main window resize events
        if event.widget == self.root:
            current_size = (self.root.winfo_width(), self.root.winfo_height())
            # Only refresh if size actually changed significantly
            if (abs(current_size[0] - self.last_window_size[0]) > 50 or 
                abs(current_size[1] - self.last_window_size[1]) > 50):
                self.last_window_size = current_size
                # Delay refresh to avoid too many updates during resizing
                self.root.after(100, self.delayed_refresh)
    
    def delayed_refresh(self):
        """Delayed refresh to avoid excessive updates during window resize"""
        if hasattr(self, 'pdf_pages') and hasattr(self, 'thumbnail_canvas'):
            self.refresh_thumbnail_display()
        
    def setup_ui(self):
        # Create main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="PDF Editor", font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Create notebook for tabs
        notebook = ttk.Notebook(main_frame)
        notebook.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Merge Tab
        merge_frame = ttk.Frame(notebook, padding="10")
        notebook.add(merge_frame, text="Merge PDFs")
        self.setup_merge_tab(merge_frame)
        
        # Split Tab
        split_frame = ttk.Frame(notebook, padding="10")
        notebook.add(split_frame, text="Split PDF")
        self.setup_split_tab(split_frame)
        
        # Organize Tab
        organize_frame = ttk.Frame(notebook, padding="10")
        notebook.add(organize_frame, text="Visual Page Editor")
        self.setup_organize_tab(organize_frame)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
    def setup_merge_tab(self, parent):
        # File selection
        ttk.Label(parent, text="Select PDF files to merge:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        # Listbox for selected files
        self.merge_listbox = tk.Listbox(parent, height=8)
        self.merge_listbox.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Scrollbar for listbox
        merge_scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.merge_listbox.yview)
        merge_scrollbar.grid(row=1, column=2, sticky=(tk.N, tk.S))
        self.merge_listbox.configure(yscrollcommand=merge_scrollbar.set)
        
        # Buttons frame
        merge_buttons_frame = ttk.Frame(parent)
        merge_buttons_frame.grid(row=2, column=0, columnspan=3, pady=(0, 10))
        
        ttk.Button(merge_buttons_frame, text="Add Files", command=self.add_files_to_merge).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(merge_buttons_frame, text="Remove Selected", command=self.remove_selected_merge).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(merge_buttons_frame, text="Move Up", command=self.move_up_merge).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(merge_buttons_frame, text="Move Down", command=self.move_down_merge).pack(side=tk.LEFT, padx=(0, 5))
        
        # Output settings
        ttk.Label(parent, text="Output file:").grid(row=3, column=0, sticky=tk.W, pady=(10, 5))
        self.merge_output_var = tk.StringVar(value="merged_output.pdf")
        ttk.Entry(parent, textvariable=self.merge_output_var, width=40).grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        ttk.Button(parent, text="Browse", command=self.browse_merge_output).grid(row=4, column=1, padx=(5, 0), pady=(0, 10))
        
        # Merge button
        ttk.Button(parent, text="Merge PDFs", command=self.merge_pdfs, style="Accent.TButton").grid(row=5, column=0, pady=(10, 0))
        
        # Configure grid weights
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)
        
        # Initialize file list
        self.merge_files = []
        
    def setup_split_tab(self, parent):
        # File selection
        ttk.Label(parent, text="Select PDF file to split:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        self.split_file_var = tk.StringVar()
        ttk.Entry(parent, textvariable=self.split_file_var, width=50).grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        ttk.Button(parent, text="Browse", command=self.browse_split_file).grid(row=1, column=1, padx=(5, 0), pady=(0, 5))
        
        # Split options
        split_options_frame = ttk.LabelFrame(parent, text="Split Options", padding="10")
        split_options_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        
        self.split_option = tk.StringVar(value="pages")
        ttk.Radiobutton(split_options_frame, text="Split by single page range", variable=self.split_option, value="pages").grid(row=0, column=0, sticky=tk.W)
        ttk.Radiobutton(split_options_frame, text="Split by multiple page ranges", variable=self.split_option, value="ranges").grid(row=1, column=0, sticky=tk.W)
        ttk.Radiobutton(split_options_frame, text="Split into individual pages", variable=self.split_option, value="individual").grid(row=2, column=0, sticky=tk.W)
        
        # # Single page range inputs
        # single_range_frame = ttk.Frame(split_options_frame)
        # single_range_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # ttk.Label(single_range_frame, text="From page:").grid(row=0, column=0, padx=(0, 5))
        # self.split_from_var = tk.StringVar(value="1")
        # ttk.Entry(single_range_frame, textvariable=self.split_from_var, width=10).grid(row=0, column=1, padx=(0, 10))
        
        # ttk.Label(single_range_frame, text="To page:").grid(row=0, column=2, padx=(0, 5))
        # self.split_to_var = tk.StringVar()
        # ttk.Entry(single_range_frame, textvariable=self.split_to_var, width=10).grid(row=0, column=3)
        
        # Multiple page ranges
        ranges_frame = ttk.LabelFrame(split_options_frame, text="Page Ranges", padding="5")
        ranges_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Listbox for ranges
        self.ranges_listbox = tk.Listbox(ranges_frame, height=4)
        self.ranges_listbox.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Range input controls
        range_input_frame = ttk.Frame(ranges_frame)
        range_input_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E))
        
        ttk.Label(range_input_frame, text="From:").grid(row=0, column=0, padx=(0, 2))
        self.range_from_var = tk.StringVar(value="1")
        ttk.Entry(range_input_frame, textvariable=self.range_from_var, width=8).grid(row=0, column=1, padx=(0, 5))
        
        ttk.Label(range_input_frame, text="To:").grid(row=0, column=2, padx=(0, 2))
        self.range_to_var = tk.StringVar()
        ttk.Entry(range_input_frame, textvariable=self.range_to_var, width=8).grid(row=0, column=3, padx=(0, 5))
        
        ttk.Button(range_input_frame, text="Add Range", command=self.add_page_range).grid(row=0, column=4, padx=(5, 0))
        
        # Range control buttons
        range_buttons_frame = ttk.Frame(ranges_frame)
        range_buttons_frame.grid(row=2, column=0, columnspan=3, pady=(5, 0))
        
        ttk.Button(range_buttons_frame, text="Remove Selected", command=self.remove_selected_range).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(range_buttons_frame, text="Clear All", command=self.clear_all_ranges).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(range_buttons_frame, text="Auto Fill Next", command=self.auto_fill_next_range).pack(side=tk.LEFT)
        
        # Initialize ranges list
        self.page_ranges = []
        
        # Output directory
        ttk.Label(parent, text="Output directory:").grid(row=3, column=0, sticky=tk.W, pady=(20, 5))
        self.split_output_var = tk.StringVar()
        ttk.Entry(parent, textvariable=self.split_output_var, width=50).grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        ttk.Button(parent, text="Browse", command=self.browse_split_output).grid(row=4, column=1, padx=(5, 0), pady=(0, 10))
        
        # Split button
        ttk.Button(parent, text="Split PDF", command=self.split_pdf, style="Accent.TButton").grid(row=5, column=0, pady=(10, 0))
        
        # Configure grid weights
        parent.columnconfigure(0, weight=1)
        
    def setup_organize_tab(self, parent):
        # Create main container with scrollable canvas
        main_container = ttk.Frame(parent)
        main_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        
        # Top control panel
        control_panel = ttk.Frame(main_container)
        control_panel.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # PDF file selection
        ttk.Label(control_panel, text="Add PDF files:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        ttk.Button(control_panel, text="Browse PDFs", command=self.add_pdfs_to_organizer).grid(row=0, column=1, padx=(0, 10))
        ttk.Button(control_panel, text="Clear All", command=self.clear_organizer).grid(row=0, column=2, padx=(0, 10))
        
        # Output settings
        ttk.Label(control_panel, text="Output file:").grid(row=0, column=3, sticky=tk.W, padx=(20, 5))
        self.organize_output_var = tk.StringVar(value="organized_output.pdf")
        ttk.Entry(control_panel, textvariable=self.organize_output_var, width=30).grid(row=0, column=4, padx=(0, 5))
        ttk.Button(control_panel, text="Browse", command=self.browse_organize_output).grid(row=0, column=5, padx=(0, 10))
        ttk.Button(control_panel, text="Generate PDF", command=self.generate_organized_pdf, style="Accent.TButton").grid(row=0, column=6, padx=(10, 0))
        
        # Instructions
        instructions = ttk.Label(control_panel, text="📋 Instructions: Add PDFs → Drag pages to reorder → Right-click to rotate → Generate final PDF", 
                               font=("Arial", 9), foreground="gray")
        instructions.grid(row=1, column=0, columnspan=7, sticky=tk.W, pady=(10, 0))
        
        # Create scrollable frame for thumbnails
        self.create_scrollable_thumbnail_area(main_container)
        
        # Initialize page data
        self.pdf_pages = []  # List of {'pdf_path': str, 'page_num': int, 'rotation': int, 'thumbnail': PhotoImage}
        
        # Configure grid weights
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)
        main_container.columnconfigure(0, weight=1)
        main_container.rowconfigure(1, weight=1)
    
    # Merge functionality
    def add_files_to_merge(self):
        files = filedialog.askopenfilenames(
            title="Select PDF files",
            filetypes=[("PDF files", "*.pdf")]
        )
        for file in files:
            if file not in self.merge_files:
                self.merge_files.append(file)
                self.merge_listbox.insert(tk.END, os.path.basename(file))
    
    def remove_selected_merge(self):
        selection = self.merge_listbox.curselection()
        if selection:
            index = selection[0]
            self.merge_listbox.delete(index)
            del self.merge_files[index]
    
    def move_up_merge(self):
        selection = self.merge_listbox.curselection()
        if selection and selection[0] > 0:
            index = selection[0]
            # Swap in list
            self.merge_files[index], self.merge_files[index-1] = self.merge_files[index-1], self.merge_files[index]
            # Update listbox
            item = self.merge_listbox.get(index)
            self.merge_listbox.delete(index)
            self.merge_listbox.insert(index-1, item)
            self.merge_listbox.selection_set(index-1)
    
    def move_down_merge(self):
        selection = self.merge_listbox.curselection()
        if selection and selection[0] < self.merge_listbox.size() - 1:
            index = selection[0]
            # Swap in list
            self.merge_files[index], self.merge_files[index+1] = self.merge_files[index+1], self.merge_files[index]
            # Update listbox
            item = self.merge_listbox.get(index)
            self.merge_listbox.delete(index)
            self.merge_listbox.insert(index+1, item)
            self.merge_listbox.selection_set(index+1)
    
    def browse_merge_output(self):
        filename = filedialog.asksaveasfilename(
            title="Save merged PDF as",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if filename:
            self.merge_output_var.set(filename)
    
    def merge_pdfs(self):
        if not self.merge_files:
            messagebox.showerror("Error", "Please select at least one PDF file to merge.")
            return
        
        output_file = self.merge_output_var.get()
        if not output_file:
            messagebox.showerror("Error", "Please specify an output file.")
            return
        
        try:
            merger = PyPDF2.PdfMerger()
            
            for file_path in self.merge_files:
                merger.append(file_path)
            
            merger.write(output_file)
            merger.close()
            
            messagebox.showinfo("Success", f"PDFs merged successfully!\nSaved as: {output_file}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to merge PDFs: {str(e)}")
    
    # Split functionality
    def browse_split_file(self):
        filename = filedialog.askopenfilename(
            title="Select PDF file to split",
            filetypes=[("PDF files", "*.pdf")]
        )
        if filename:
            self.split_file_var.set(filename)
    
    def browse_split_output(self):
        directory = filedialog.askdirectory(title="Select output directory")
        if directory:
            self.split_output_var.set(directory)
    
    def add_page_range(self):
        try:
            from_page = int(self.range_from_var.get())
            to_page = int(self.range_to_var.get()) if self.range_to_var.get() else None
            
            if to_page and from_page > to_page:
                messagebox.showerror("Error", "From page cannot be greater than To page.")
                return
            
            # Check for overlapping ranges
            for existing_range in self.page_ranges:
                existing_from, existing_to = existing_range
                if from_page <= existing_to and (to_page is None or to_page >= existing_from):
                    messagebox.showerror("Error", "Page range overlaps with existing range.")
                    return
            
            # Add range to list
            range_text = f"{from_page}-{to_page if to_page else 'end'}"
            self.page_ranges.append((from_page, to_page))
            self.ranges_listbox.insert(tk.END, range_text)
            
            # Clear input fields
            self.range_from_var.set("")
            self.range_to_var.set("")
            
        except ValueError:
            messagebox.showerror("Error", "Please enter valid page numbers.")
    
    def remove_selected_range(self):
        selection = self.ranges_listbox.curselection()
        if selection:
            index = selection[0]
            self.ranges_listbox.delete(index)
            del self.page_ranges[index]
    
    def clear_all_ranges(self):
        self.ranges_listbox.delete(0, tk.END)
        self.page_ranges.clear()
        self.range_from_var.set("1")
        self.range_to_var.set("")
    
    def auto_fill_next_range(self):
        if not self.page_ranges:
            self.range_from_var.set("1")
            return
        
        # Find the highest 'to' page from existing ranges
        max_to_page = 0
        for from_page, to_page in self.page_ranges:
            if to_page is not None and to_page > max_to_page:
                max_to_page = to_page
        
        # Set the next range starting from the next page
        next_from = max_to_page + 1
        self.range_from_var.set(str(next_from))
        self.range_to_var.set("")
    
    def split_pdf(self):
        input_file = self.split_file_var.get()
        output_dir = self.split_output_var.get()
        
        if not input_file:
            messagebox.showerror("Error", "Please select a PDF file to split.")
            return
        
        if not output_dir:
            messagebox.showerror("Error", "Please select an output directory.")
            return
        
        try:
            with open(input_file, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                total_pages = len(reader.pages)
                base_name = os.path.splitext(os.path.basename(input_file))[0]
                
                if self.split_option.get() == "individual":
                    # Split into individual pages
                    for i, page in enumerate(reader.pages):
                        writer = PyPDF2.PdfWriter()
                        writer.add_page(page)
                        
                        output_filename = os.path.join(output_dir, f"{base_name}_page_{i+1}.pdf")
                        with open(output_filename, 'wb') as output_file:
                            writer.write(output_file)
                    
                    messagebox.showinfo("Success", f"PDF split into {total_pages} individual pages!")
                    
                elif self.split_option.get() == "pages":
                    # Split by single page range
                    try:
                        from_page = int(self.split_from_var.get()) - 1  # Convert to 0-based index
                        to_page = int(self.split_to_var.get()) if self.split_to_var.get() else total_pages
                        
                        if from_page < 0 or to_page > total_pages or from_page >= to_page:
                            messagebox.showerror("Error", "Invalid page range.")
                            return
                        
                        writer = PyPDF2.PdfWriter()
                        for i in range(from_page, to_page):
                            writer.add_page(reader.pages[i])
                        
                        output_filename = os.path.join(output_dir, f"{base_name}_pages_{from_page+1}_to_{to_page}.pdf")
                        
                        with open(output_filename, 'wb') as output_file:
                            writer.write(output_file)
                        
                        messagebox.showinfo("Success", f"PDF split successfully!\nSaved as: {output_filename}")
                        
                    except ValueError:
                        messagebox.showerror("Error", "Please enter valid page numbers.")
                        return
                
                elif self.split_option.get() == "ranges":
                    # Split by multiple page ranges
                    if not self.page_ranges:
                        messagebox.showerror("Error", "Please add at least one page range.")
                        return
                    
                    files_created = 0
                    for i, (from_page, to_page) in enumerate(self.page_ranges):
                        # Convert to 0-based index and handle None for to_page
                        from_idx = from_page - 1
                        to_idx = to_page if to_page else total_pages
                        
                        if from_idx < 0 or to_idx > total_pages or from_idx >= to_idx:
                            messagebox.showerror("Error", f"Invalid page range: {from_page}-{to_page if to_page else 'end'}")
                            return
                        
                        writer = PyPDF2.PdfWriter()
                        for page_idx in range(from_idx, to_idx):
                            writer.add_page(reader.pages[page_idx])
                        
                        # Create filename for this range
                        range_desc = f"{from_page}_to_{to_page if to_page else total_pages}"
                        output_filename = os.path.join(output_dir, f"{base_name}_pages_{range_desc}.pdf")
                        
                        with open(output_filename, 'wb') as output_file:
                            writer.write(output_file)
                        
                        files_created += 1
                    
                    messagebox.showinfo("Success", f"PDF split into {files_created} files based on specified ranges!")
                        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to split PDF: {str(e)}")
    
    def create_scrollable_thumbnail_area(self, parent):
        # Create canvas and scrollbars for thumbnail area
        canvas_frame = ttk.Frame(parent)
        canvas_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        
        # Create canvas with proper configuration
        self.thumbnail_canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=1, 
                                        highlightbackground="gray", height=400)
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.thumbnail_canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.thumbnail_canvas.xview)
        
        self.thumbnail_canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid layout
        self.thumbnail_canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Create scrollable frame inside canvas
        self.scrollable_frame = tk.Frame(self.thumbnail_canvas, bg="white")
        
        # Configure grid weights
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.rowconfigure(0, weight=1)
        
        # Add scrollable frame to canvas
        self.canvas_window = self.thumbnail_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # Bind events for scrolling and resizing
        self.scrollable_frame.bind("<Configure>", self.on_frame_configure)
        self.thumbnail_canvas.bind("<Configure>", self.on_canvas_configure)
        
        # Enhanced mouse wheel scrolling
        def bind_mousewheel(widget):
            widget.bind("<MouseWheel>", self.on_mousewheel)
            widget.bind("<Button-4>", self.on_mousewheel)
            widget.bind("<Button-5>", self.on_mousewheel)
        
        # Bind mousewheel to canvas and frame
        bind_mousewheel(self.thumbnail_canvas)
        bind_mousewheel(self.scrollable_frame)
        
        # Also bind to the parent for better coverage
        bind_mousewheel(canvas_frame)
        
        # Make canvas focusable for mouse events
        self.thumbnail_canvas.focus_set()
        
        # Bind canvas to handle click events
        self.thumbnail_canvas.bind("<Button-1>", self.on_canvas_click)
        
        # Force initial update
        self.root.after(100, self.force_canvas_update)
    
    def on_mousewheel(self, event):
        """Enhanced mouse wheel scrolling"""
        try:
            # Check if we have content to scroll
            if not hasattr(self, 'thumbnail_canvas'):
                return
            
            # Get scroll region
            scroll_region = self.thumbnail_canvas.cget("scrollregion")
            if not scroll_region:
                return
            
            # Determine scroll direction and amount
            if event.num == 4 or event.delta > 0:
                delta = -1
            elif event.num == 5 or event.delta < 0:
                delta = 1
            else:
                # Windows mouse wheel
                delta = int(-1 * (event.delta / 120))
            
            # Scroll the canvas
            self.thumbnail_canvas.yview_scroll(delta, "units")
            
        except Exception as e:
            print(f"Scroll error: {e}")
    
    def force_canvas_update(self):
        """Force canvas to update its dimensions and scroll region"""
        if hasattr(self, 'thumbnail_canvas') and hasattr(self, 'scrollable_frame'):
            self.scrollable_frame.update_idletasks()
            self.thumbnail_canvas.update_idletasks()
            self.thumbnail_canvas.configure(scrollregion=self.thumbnail_canvas.bbox("all"))
    
    def on_canvas_click(self, event):
        """Handle clicks on the canvas"""
        self.thumbnail_canvas.focus_set()
    
    def on_frame_configure(self, event):
        """Update scroll region when frame size changes"""
        if hasattr(self, 'thumbnail_canvas'):
            # Add a small delay to ensure proper calculation
            self.root.after(10, lambda: self.thumbnail_canvas.configure(scrollregion=self.thumbnail_canvas.bbox("all")))
    
    def on_canvas_configure(self, event):
        """Update canvas window width when canvas is resized"""
        if hasattr(self, 'canvas_window'):
            canvas_width = event.width
            self.thumbnail_canvas.itemconfig(self.canvas_window, width=canvas_width)
            # Refresh thumbnail display to adjust for new width
            if hasattr(self, 'pdf_pages'):
                self.root.after(50, self.refresh_thumbnail_display)
    
    def add_pdfs_to_organizer(self):
        files = filedialog.askopenfilenames(
            title="Select PDF files to organize",
            filetypes=[("PDF files", "*.pdf")]
        )
        
        for file_path in files:
            try:
                self.load_pdf_pages(file_path)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load {os.path.basename(file_path)}: {str(e)}")
        
        self.refresh_thumbnail_display()
    
    def load_pdf_pages(self, pdf_path):
        """Load all pages from a PDF and create thumbnails"""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num in range(len(pdf_reader.pages)):
                    page_data = {
                        'pdf_path': pdf_path,
                        'page_num': page_num,
                        'rotation': 0,
                        'thumbnail': None,
                        'original_size': None
                    }
                    
                    # Generate placeholder thumbnail
                    self.generate_thumbnail(page_data)
                    self.pdf_pages.append(page_data)
            
        except Exception as e:
            raise Exception(f"Error loading PDF: {str(e)}")
    
    def generate_thumbnail(self, page_data):
        """Generate real thumbnail from actual PDF page content"""
        try:
            thumbnail_size = (150, 200)
            
            # Try PyMuPDF first for the best real thumbnails
            if PYMUPDF_AVAILABLE:
                try:
                    # Open PDF with PyMuPDF
                    pdf_doc = fitz.open(page_data['pdf_path'])
                    page = pdf_doc[page_data['page_num']]
                    
                    # Calculate zoom to fit thumbnail size
                    page_rect = page.rect
                    zoom_x = thumbnail_size[0] / page_rect.width
                    zoom_y = thumbnail_size[1] / page_rect.height
                    zoom = min(zoom_x, zoom_y) * 0.9  # Slight padding
                    
                    # Create transformation matrix
                    mat = fitz.Matrix(zoom, zoom)
                    
                    # Render page to pixmap
                    pix = page.get_pixmap(matrix=mat, alpha=False)
                    
                    # Convert to PIL Image
                    img_data = pix.tobytes("ppm")
                    img = Image.open(io.BytesIO(img_data))
                    
                    # Close PDF document
                    pdf_doc.close()
                    
                    # Resize to exact thumbnail size with padding
                    final_img = Image.new('RGB', thumbnail_size, color='white')
                    
                    # Center the image
                    paste_x = (thumbnail_size[0] - img.width) // 2
                    paste_y = (thumbnail_size[1] - img.height) // 2
                    final_img.paste(img, (paste_x, paste_y))
                    
                    # Add border
                    draw = ImageDraw.Draw(final_img)
                    draw.rectangle([0, 0, thumbnail_size[0]-1, thumbnail_size[1]-1], 
                                 outline='#333333', width=1)
                    
                    img = final_img
                    
                    # Add overlay information
                    img = self.add_thumbnail_overlay(img, page_data)
                    
                    # Apply rotation if needed
                    if page_data['rotation'] != 0:
                        img = self.apply_thumbnail_rotation(img, page_data['rotation'])
                    
                    page_data['thumbnail'] = ImageTk.PhotoImage(img)
                    page_data['original_size'] = thumbnail_size
                    
                    print(f"Generated REAL PDF thumbnail for page {page_data['page_num'] + 1} using PyMuPDF")
                    return
                    
                except Exception as pymupdf_error:
                    print(f"PyMuPDF failed: {pymupdf_error}, trying pdf2image...")
            
            # Try pdf2image as fallback
            if PDF2IMAGE_AVAILABLE:
                try:
                    # Convert specific page to image
                    images = convert_from_path(
                        page_data['pdf_path'], 
                        first_page=page_data['page_num'] + 1,
                        last_page=page_data['page_num'] + 1,
                        dpi=100,  # Lower DPI for faster processing
                        size=thumbnail_size
                    )
                    
                    if images:
                        img = images[0]
                        
                        # Resize to exact thumbnail size
                        img.thumbnail(thumbnail_size, Image.Resampling.LANCZOS)
                        
                        # Create final image with exact size and center the thumbnail
                        final_img = Image.new('RGB', thumbnail_size, color='white')
                        paste_x = (thumbnail_size[0] - img.width) // 2
                        paste_y = (thumbnail_size[1] - img.height) // 2
                        final_img.paste(img, (paste_x, paste_y))
                        
                        # Add border
                        draw = ImageDraw.Draw(final_img)
                        draw.rectangle([0, 0, thumbnail_size[0]-1, thumbnail_size[1]-1], 
                                     outline='#333333', width=1)
                        
                        img = final_img
                        
                        # Add overlay information
                        img = self.add_thumbnail_overlay(img, page_data)
                        
                        # Apply rotation if needed
                        if page_data['rotation'] != 0:
                            img = self.apply_thumbnail_rotation(img, page_data['rotation'])
                        
                        page_data['thumbnail'] = ImageTk.PhotoImage(img)
                        page_data['original_size'] = thumbnail_size
                        
                        print(f"Generated REAL PDF thumbnail for page {page_data['page_num'] + 1} using pdf2image")
                        return
                        
                except Exception as pdf2img_error:
                    print(f"pdf2image failed: {pdf2img_error}, falling back to simulation")
            
            # Fallback to enhanced simulation method
            img = self.generate_simulated_thumbnail(page_data)
            
            # Add overlay information
            img = self.add_thumbnail_overlay(img, page_data)
            
            # Apply rotation if needed
            if page_data['rotation'] != 0:
                img = self.apply_thumbnail_rotation(img, page_data['rotation'])
            
            # Convert to PhotoImage
            page_data['thumbnail'] = ImageTk.PhotoImage(img)
            page_data['original_size'] = thumbnail_size
            
            print(f"Generated enhanced simulated thumbnail for page {page_data['page_num'] + 1}")
                
        except Exception as e:
            print(f"Error generating thumbnail: {str(e)}")
            # Create a simple error thumbnail
            img = self.create_error_thumbnail()
            page_data['thumbnail'] = ImageTk.PhotoImage(img)
            page_data['original_size'] = (150, 200)
    
    def generate_simulated_thumbnail(self, page_data):
        """Generate enhanced simulated thumbnail based on PDF content analysis"""
        thumbnail_size = (150, 200)
        
        try:
            with open(page_data['pdf_path'], 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                page = pdf_reader.pages[page_data['page_num']]
                
                # Get page dimensions for aspect ratio
                page_box = page.mediabox
                page_width = float(page_box.width)
                page_height = float(page_box.height)
                aspect_ratio = page_width / page_height
                
                # Adjust thumbnail dimensions
                if aspect_ratio > (thumbnail_size[0] / thumbnail_size[1]):
                    thumb_width = thumbnail_size[0] - 4
                    thumb_height = int((thumbnail_size[0] - 4) / aspect_ratio)
                else:
                    thumb_height = thumbnail_size[1] - 4
                    thumb_width = int((thumbnail_size[1] - 4) * aspect_ratio)
                
                # Create base image
                img = Image.new('RGB', thumbnail_size, color='#f5f5f5')
                page_img = Image.new('RGB', (thumb_width, thumb_height), color='white')
                draw = ImageDraw.Draw(page_img)
                
                # Draw page border
                draw.rectangle([0, 0, thumb_width-1, thumb_height-1], 
                             outline='#333333', width=1)
                
                # Try to extract and analyze text content
                try:
                    text_content = page.extract_text()
                    has_substantial_text = bool(text_content and len(text_content.strip()) > 50)
                    
                    # Count different types of content
                    lines = text_content.split('\n') if text_content else []
                    non_empty_lines = [line.strip() for line in lines if line.strip()]
                    
                except:
                    has_substantial_text = False
                    non_empty_lines = []
                
                margin = max(6, thumb_width // 20)
                content_area = (margin, margin, thumb_width - margin, thumb_height - margin)
                
                if has_substantial_text and non_empty_lines:
                    # Render text-based content
                    self.render_text_content(draw, content_area, non_empty_lines)
                else:
                    # Render graphics/mixed content
                    self.render_graphics_content(draw, content_area)
                
                # Center the page on the thumbnail
                paste_x = (thumbnail_size[0] - thumb_width) // 2
                paste_y = (thumbnail_size[1] - thumb_height) // 2
                img.paste(page_img, (paste_x, paste_y))
                
                return img
                
        except Exception as e:
            print(f"Error in simulated thumbnail: {e}")
            return self.create_basic_page_thumbnail()
    
    def render_text_content(self, draw, content_area, text_lines):
        """Render text-based content simulation"""
        x1, y1, x2, y2 = content_area
        content_width = x2 - x1
        content_height = y2 - y1
        
        # Simulate different text elements
        current_y = y1
        line_height = max(3, content_height // 30)
        
        for i, line in enumerate(text_lines[:min(25, len(text_lines))]):
            if current_y + line_height > y2:
                break
            
            # Determine line type and style
            line_len = len(line.strip())
            
            if i == 0 or (line_len < 50 and line.isupper()):
                # Title or header
                line_width = min(content_width * 0.8, line_len * 2)
                color = '#000000'
                height = line_height + 1
            elif line_len < 30:
                # Short line (possibly subheading)
                line_width = min(content_width * 0.6, line_len * 3)
                color = '#333333'
                height = line_height
            else:
                # Regular text
                line_width = min(content_width * 0.9, content_width * (0.7 + 0.3 * (i % 3)))
                color = '#666666'
                height = max(2, line_height - 1)
            
            draw.rectangle([x1, current_y, x1 + int(line_width), current_y + height], 
                         fill=color)
            
            current_y += line_height + 1
    
    def render_graphics_content(self, draw, content_area):
        """Render graphics/mixed content simulation"""
        x1, y1, x2, y2 = content_area
        content_width = x2 - x1
        content_height = y2 - y1
        
        # Add header area
        header_height = max(15, content_height // 8)
        draw.rectangle([x1, y1, x2, y1 + header_height], 
                     fill='#4a90e2', outline='#2c5aa0')
        
        # Add some geometric elements
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2
        
        # Draw some shapes to represent graphics/charts
        shape_size = min(content_width, content_height) // 4
        
        # Rectangle
        draw.rectangle([center_x - shape_size, center_y - shape_size//2,
                       center_x + shape_size, center_y + shape_size//2],
                     outline='#ff6b6b', width=2)
        
        # Circle
        draw.ellipse([center_x - shape_size//2, center_y - shape_size,
                     center_x + shape_size//2, center_y],
                   fill='#4ecdc4', outline='#45b7aa')
        
        # Add some text lines below
        text_start_y = center_y + shape_size
        line_height = 4
        for i in range(3):
            y = text_start_y + i * (line_height + 2)
            if y + line_height < y2:
                width = content_width * (0.6 + 0.2 * i)
                draw.rectangle([x1, y, x1 + int(width), y + line_height], 
                             fill='#888888')
    
    def create_basic_page_thumbnail(self):
        """Create a basic page thumbnail when other methods fail"""
        thumbnail_size = (150, 200)
        img = Image.new('RGB', thumbnail_size, color='white')
        draw = ImageDraw.Draw(img)
        
        # Draw document icon
        draw.rectangle([20, 20, thumbnail_size[0]-20, thumbnail_size[1]-40], 
                     fill='white', outline='#333333', width=2)
        
        # Add fold corner
        corner_size = 15
        draw.polygon([(thumbnail_size[0]-20-corner_size, 20),
                     (thumbnail_size[0]-20, 20+corner_size),
                     (thumbnail_size[0]-20, 20)], fill='#ddd')
        
        # Add content lines
        for i in range(8):
            y = 40 + i * 12
            width = 80 if i % 2 == 0 else 100
            draw.rectangle([30, y, 30 + width, y + 3], fill='#aaa')
        
        return img
    
    def create_error_thumbnail(self):
        """Create error thumbnail"""
        img = Image.new('RGB', (150, 200), color='lightcoral')
        draw = ImageDraw.Draw(img)
        
        draw.rectangle([10, 10, 140, 190], outline='red', width=3)
        draw.text((50, 90), "Error", fill='white')
        draw.text((40, 110), "Loading", fill='white')
        
        return img
    
    def add_thumbnail_overlay(self, img, page_data):
        """Add information overlay to thumbnail"""
        # Create overlay
        overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        
        # Add filename label
        filename = os.path.basename(page_data['pdf_path'])
        if len(filename) > 15:
            filename = filename[:12] + "..."
        
        # Filename background
        overlay_draw.rectangle([2, img.height-25, img.width-2, img.height-5], 
                             fill=(240, 240, 240, 180))
        
        # Page number badge
        page_text = f"{page_data['page_num'] + 1}"
        badge_width = 25
        overlay_draw.rectangle([img.width-badge_width-2, 2, img.width-2, 18], 
                             fill=(51, 51, 51, 200))
        
        # Rotation indicator
        if page_data['rotation'] != 0:
            rotation_text = f"↻{page_data['rotation']}°"
            overlay_draw.rectangle([2, 2, 35, 18], fill=(255, 68, 68, 200))
            try:
                overlay_draw.text((4, 4), rotation_text, fill=(255, 255, 255, 255))
            except:
                pass
        
        try:
            overlay_draw.text((4, img.height-22), filename, fill=(51, 51, 51, 255))
            overlay_draw.text((img.width-badge_width+2, 4), page_text, fill=(255, 255, 255, 255))
        except:
            pass
        
        # Apply overlay
        img_rgba = img.convert('RGBA')
        img_with_overlay = Image.alpha_composite(img_rgba, overlay)
        return img_with_overlay.convert('RGB')
    
    def apply_thumbnail_rotation(self, img, rotation):
        """Apply rotation to thumbnail"""
        if rotation == 0:
            return img
        
        rotated = img.rotate(-rotation, expand=True, fillcolor='white')
        
        # Resize back to standard size if needed
        if rotated.size != img.size:
            rotated.thumbnail(img.size, Image.Resampling.LANCZOS)
            # Center on white background
            centered = Image.new('RGB', img.size, color='white')
            paste_x = (img.size[0] - rotated.width) // 2
            paste_y = (img.size[1] - rotated.height) // 2
            centered.paste(rotated, (paste_x, paste_y))
            return centered
        
        return rotated
    
    def refresh_thumbnail_display(self):
        """Refresh the thumbnail display with responsive layout"""
        print("Refreshing thumbnail display...")  # Debug
        
        # Clear existing thumbnails
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        if not self.pdf_pages:
            no_pages_label = tk.Label(self.scrollable_frame, 
                                    text="No PDF pages loaded.\nClick 'Browse PDFs' to add files.", 
                                    font=("Arial", 14), fg="gray", bg="white")
            no_pages_label.pack(pady=50)
            self.force_canvas_update()
            return
        
        print(f"Displaying {len(self.pdf_pages)} pages...")  # Debug
        
        # Calculate grid dimensions based on current canvas width
        self.thumbnail_canvas.update_idletasks()
        canvas_width = self.thumbnail_canvas.winfo_width()
        if canvas_width <= 1:
            canvas_width = 800  # Default width
        
        thumbnail_width = 170  # Width including padding
        thumbnails_per_row = max(1, (canvas_width - 40) // thumbnail_width)
        print(f"Canvas width: {canvas_width}, Thumbnails per row: {thumbnails_per_row}")  # Debug
        
        # Create thumbnails in grid layout
        for i, page_data in enumerate(self.pdf_pages):
            row = i // thumbnails_per_row
            col = i % thumbnails_per_row
            
            print(f"Creating thumbnail {i+1} at row {row}, col {col}")  # Debug
            self.create_thumbnail_widget(page_data, row, col, i)
        
        # Configure grid weights for responsive layout
        for col in range(thumbnails_per_row):
            self.scrollable_frame.columnconfigure(col, weight=1, minsize=170)
        
        # Force update and configure scroll region
        self.root.after(100, self.force_canvas_update)
    
    def create_thumbnail_widget(self, page_data, row, col, index):
        """Create an enhanced thumbnail widget for a page"""
        print(f"Creating widget for page {page_data['page_num'] + 1}")  # Debug
        
        # Main frame for thumbnail with better styling - use tk.Frame instead of ttk.Frame
        thumb_frame = tk.Frame(self.scrollable_frame, relief="solid", bd=1, bg="white")
        thumb_frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        # Configure frame to be responsive
        thumb_frame.columnconfigure(0, weight=1)
        
        # Add hover effects and selection highlighting
        def on_enter(event):
            thumb_frame.configure(relief="raised", bd=2, bg="#f0f0f0")
        
        def on_leave(event):
            thumb_frame.configure(relief="solid", bd=1, bg="white")
        
        thumb_frame.bind("<Enter>", on_enter)
        thumb_frame.bind("<Leave>", on_leave)
        
        # Thumbnail image with click handling
        if page_data['thumbnail']:
            print(f"Adding thumbnail image for page {page_data['page_num'] + 1}")  # Debug
            img_label = tk.Label(thumb_frame, image=page_data['thumbnail'], 
                               cursor="hand2", bg="white")
            img_label.pack(pady=5)
            
            # Bind drag and drop events to image
            img_label.bind("<Button-1>", lambda e, idx=index: self.start_drag(e, idx))
            img_label.bind("<B1-Motion>", lambda e, idx=index: self.on_drag(e, idx))
            img_label.bind("<ButtonRelease-1>", lambda e, idx=index: self.end_drag(e, idx))
        else:
            print(f"No thumbnail available for page {page_data['page_num'] + 1}")  # Debug
            # Create a placeholder if no thumbnail
            placeholder = tk.Label(thumb_frame, text="No\nPreview", 
                                 width=20, height=10, bg="lightgray")
            placeholder.pack(pady=5)
        
        # Page info with better formatting
        filename = os.path.basename(page_data['pdf_path'])
        if len(filename) > 15:
            filename = filename[:12] + "..."
        
        info_text = f"Page {page_data['page_num'] + 1}\n{filename}"
        if page_data['rotation'] != 0:
            info_text += f"\n🔄 {page_data['rotation']}°"
        
        info_label = tk.Label(thumb_frame, text=info_text, font=("Arial", 9), 
                            fg="navy", bg="white", justify=tk.CENTER)
        info_label.pack(pady=(0, 5))
        
        # Control buttons with better layout
        button_frame = tk.Frame(thumb_frame, bg="white")
        button_frame.pack(pady=(5, 0))
        
        # Create styled buttons
        btn_config = {"width": 4, "height": 1, "font": ("Arial", 8)}
        
        rotate_btn = tk.Button(button_frame, text="↻", 
                             command=lambda idx=index: self.rotate_page_animated(idx),
                             **btn_config)
        rotate_btn.pack(side=tk.LEFT, padx=1)
        
        left_btn = tk.Button(button_frame, text="←", 
                           command=lambda idx=index: self.move_page_animated(idx, -1),
                           **btn_config)
        left_btn.pack(side=tk.LEFT, padx=1)
        
        right_btn = tk.Button(button_frame, text="→", 
                            command=lambda idx=index: self.move_page_animated(idx, 1),
                            **btn_config)
        right_btn.pack(side=tk.LEFT, padx=1)
        
        remove_btn = tk.Button(button_frame, text="✕", fg="red",
                             command=lambda idx=index: self.remove_page(idx),
                             **btn_config)
        remove_btn.pack(side=tk.LEFT, padx=1)
        
        # Right-click context menu
        thumb_frame.bind("<Button-3>", lambda e, idx=index: self.show_context_menu(e, idx))
        
        # Make entire frame draggable
        for widget in [thumb_frame, info_label]:
            widget.bind("<Button-1>", lambda e, idx=index: self.start_drag(e, idx))
            widget.bind("<B1-Motion>", lambda e, idx=index: self.on_drag(e, idx))
            widget.bind("<ButtonRelease-1>", lambda e, idx=index: self.end_drag(e, idx))
    
    def rotate_page(self, index):
        """Rotate a page by 90 degrees (non-animated version)"""
        self.rotate_page_animated(index)
    
    def move_page(self, index, direction):
        """Move page left (-1) or right (+1) (non-animated version)"""
        self.move_page_animated(index, direction)
    
    def remove_page(self, index):
        """Remove a page from the organizer with confirmation"""
        if 0 <= index < len(self.pdf_pages):
            page_data = self.pdf_pages[index]
            filename = os.path.basename(page_data['pdf_path'])
            page_num = page_data['page_num'] + 1
            
            if messagebox.askyesno("Confirm Removal", 
                                 f"Remove Page {page_num} from '{filename}'?"):
                del self.pdf_pages[index]
                self.refresh_thumbnail_display()
    
    def rotate_page_animated(self, index):
        """Rotate a page by 90 degrees with animation effect"""
        if 0 <= index < len(self.pdf_pages):
            page_data = self.pdf_pages[index]
            page_data['rotation'] = (page_data['rotation'] + 90) % 360
            
            # Show rotation animation
            self.show_animation_feedback(f"Rotating page {page_data['page_num'] + 1} to {page_data['rotation']}°")
            
            # Regenerate thumbnail with new rotation
            self.generate_thumbnail(page_data)
            self.refresh_thumbnail_display()
    
    def move_page_animated(self, index, direction):
        """Move page left (-1) or right (+1) with animation feedback"""
        if 0 <= index < len(self.pdf_pages):
            new_index = index + direction
            if 0 <= new_index < len(self.pdf_pages):
                # Show move animation
                page_data = self.pdf_pages[index]
                direction_text = "left" if direction < 0 else "right"
                self.show_animation_feedback(f"Moving page {page_data['page_num'] + 1} {direction_text}")
                
                # Swap pages with animation delay
                self.animate_page_swap(index, new_index)
            else:
                # Show feedback when can't move further
                if direction < 0:
                    self.show_animation_feedback("Cannot move further left", error=True)
                else:
                    self.show_animation_feedback("Cannot move further right", error=True)
    
    def animate_page_swap(self, index1, index2):
        """Animate the swapping of two pages"""
        # Perform the swap
        self.pdf_pages[index1], self.pdf_pages[index2] = self.pdf_pages[index2], self.pdf_pages[index1]
        
        # Refresh display with a slight delay for visual effect
        self.root.after(100, self.refresh_thumbnail_display)
    
    def show_animation_feedback(self, message, error=False):
        """Show animated feedback message"""
        # Create a temporary feedback label
        feedback_color = "#ff4444" if error else "#44aa44"
        feedback_label = tk.Label(self.scrollable_frame, text=message, 
                                bg=feedback_color, fg="white", 
                                font=("Arial", 10, "bold"),
                                relief="raised", bd=2)
        feedback_label.place(x=10, y=10)
        
        # Animate the feedback (fade out after delay)
        def fade_out():
            try:
                feedback_label.destroy()
            except:
                pass
        
        self.root.after(1500, fade_out)
    
    def start_drag(self, event, index):
        """Start dragging a thumbnail with enhanced visual feedback"""
        self.drag_data = {
            "index": index, 
            "start_x": event.x_root, 
            "start_y": event.y_root,
            "dragging": False,
            "original_widget": event.widget
        }
        
        # Visual feedback - highlight the dragged item
        try:
            if hasattr(event.widget, 'master'):
                parent = event.widget.master
                while parent and not isinstance(parent, tk.Frame):
                    parent = parent.master
                if parent:
                    parent.configure(bg="#ffeeee", relief="raised", bd=3)
                    self.drag_data["highlighted_widget"] = parent
        except:
            pass
        
        # Change cursor to indicate dragging
        self.thumbnail_canvas.configure(cursor="hand2")
        
        # Show drag start feedback
        page_data = self.pdf_pages[index]
        self.show_animation_feedback(f"Dragging page {page_data['page_num'] + 1}")
    
    def on_drag(self, event, index):
        """Handle dragging motion with enhanced visual feedback"""
        if hasattr(self, 'drag_data'):
            dx = abs(event.x_root - self.drag_data["start_x"])
            dy = abs(event.y_root - self.drag_data["start_y"])
            
            # Start dragging if moved more than 5 pixels
            if dx > 5 or dy > 5:
                self.drag_data["dragging"] = True
                self.thumbnail_canvas.configure(cursor="fleur")  # Move cursor
                
                # Update visual feedback based on movement direction
                move_dx = event.x_root - self.drag_data["start_x"]
                move_dy = event.y_root - self.drag_data["start_y"]
                
                if abs(move_dx) > abs(move_dy):
                    direction = "→" if move_dx > 0 else "←"
                else:
                    direction = "↓" if move_dy > 0 else "↑"
                
                # Update cursor based on direction
                if direction in ["←", "→"]:
                    self.thumbnail_canvas.configure(cursor="sb_h_double_arrow")
                else:
                    self.thumbnail_canvas.configure(cursor="sb_v_double_arrow")
    
    def end_drag(self, event, index):
        """End dragging with animated reordering"""
        if hasattr(self, 'drag_data'):
            # Reset visual feedback
            try:
                if "highlighted_widget" in self.drag_data:
                    self.drag_data["highlighted_widget"].configure(bg="white", relief="solid", bd=1)
            except:
                pass
            
            if self.drag_data["dragging"]:
                # Calculate movement direction and distance
                dx = event.x_root - self.drag_data["start_x"]
                dy = event.y_root - self.drag_data["start_y"]
                
                page_data = self.pdf_pages[index]
                moved = False
                
                # Determine reordering based on movement
                if abs(dx) > 50:  # Horizontal movement threshold
                    direction = 1 if dx > 0 else -1
                    steps = max(1, abs(dx) // 100)  # Move multiple positions for large drags
                    
                    original_index = index
                    for step in range(steps):
                        new_index = index + direction
                        if 0 <= new_index < len(self.pdf_pages):
                            # Animate each swap
                            self.pdf_pages[index], self.pdf_pages[new_index] = self.pdf_pages[new_index], self.pdf_pages[index]
                            index = new_index
                            moved = True
                        else:
                            break
                    
                    if moved:
                        direction_text = "right" if direction > 0 else "left"
                        positions = abs(index - original_index)
                        self.show_animation_feedback(f"Moved page {page_data['page_num'] + 1} {positions} position(s) {direction_text}")
                
                elif abs(dy) > 50:  # Vertical movement for row changes
                    # Calculate thumbnails per row
                    canvas_width = self.thumbnail_canvas.winfo_width()
                    thumbnails_per_row = max(1, (canvas_width - 40) // 170)
                    
                    if dy > 0:  # Move down
                        new_index = min(len(self.pdf_pages) - 1, index + thumbnails_per_row)
                    else:  # Move up
                        new_index = max(0, index - thumbnails_per_row)
                    
                    if new_index != index:
                        # Move to new position
                        page = self.pdf_pages.pop(index)
                        self.pdf_pages.insert(new_index, page)
                        moved = True
                        
                        direction_text = "down" if dy > 0 else "up"
                        self.show_animation_feedback(f"Moved page {page_data['page_num'] + 1} {direction_text}")
                
                # Refresh display if moved
                if moved:
                    self.root.after(100, self.refresh_thumbnail_display)
                else:
                    self.show_animation_feedback("Move distance too small", error=True)
            
            # Reset cursor
            self.thumbnail_canvas.configure(cursor="")
            del self.drag_data
    
    def show_context_menu(self, event, index):
        """Show context menu for page operations"""
        context_menu = tk.Menu(self.root, tearoff=0)
        context_menu.add_command(label="Rotate 90°", command=lambda: self.rotate_page(index))
        context_menu.add_command(label="Rotate 180°", command=lambda: [self.rotate_page(index), self.rotate_page(index)])
        context_menu.add_command(label="Rotate 270°", command=lambda: [self.rotate_page(index) for _ in range(3)])
        context_menu.add_separator()
        context_menu.add_command(label="Remove", command=lambda: self.remove_page(index))
        
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
    
    def clear_organizer(self):
        """Clear all pages from organizer"""
        if self.pdf_pages and messagebox.askyesno("Confirm", "Clear all pages from organizer?"):
            self.pdf_pages.clear()
            self.refresh_thumbnail_display()
    
    def browse_organize_output(self):
        """Browse for output file location"""
        filename = filedialog.asksaveasfilename(
            title="Save organized PDF as",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if filename:
            self.organize_output_var.set(filename)
    
    def generate_organized_pdf(self):
        """Generate the final organized PDF"""
        if not self.pdf_pages:
            messagebox.showerror("Error", "No pages to organize. Please add PDF files first.")
            return
        
        output_file = self.organize_output_var.get()
        if not output_file:
            messagebox.showerror("Error", "Please specify an output file.")
            return
        
        try:
            # Create new PDF writer
            output_writer = PyPDF2.PdfWriter()
            
            for page_data in self.pdf_pages:
                # Open source PDF and get the page
                with open(page_data['pdf_path'], 'rb') as file:
                    source_reader = PyPDF2.PdfReader(file)
                    source_page = source_reader.pages[page_data['page_num']]
                    
                    # Apply rotation if needed
                    if page_data['rotation'] != 0:
                        source_page = source_page.rotate(page_data['rotation'])
                    
                    # Add page to output
                    output_writer.add_page(source_page)
            
            # Save the organized PDF
            with open(output_file, 'wb') as output_file_handle:
                output_writer.write(output_file_handle)
            
            messagebox.showinfo("Success", f"Organized PDF created successfully!\nSaved as: {output_file}\nTotal pages: {len(self.pdf_pages)}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create organized PDF: {str(e)}")


def main():
    root = tk.Tk()
    app = PDFEditor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
