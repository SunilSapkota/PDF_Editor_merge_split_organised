# PDF Editor - Windows Desktop Application

A comprehensive PDF editor built with Python and Tkinter that provides merge, split, and visual page organization functionality for PDF files.

## Features

### 🔄 Merge PDFs
- Select multiple PDF files to merge
- Reorder files before merging
- Choose custom output filename
- User-friendly drag-and-drop style interface

### ✂️ Split PDFs
- Split PDF into individual pages
- Split PDF by single page range
- **NEW:** Split PDF by multiple page ranges with auto-increment
- Choose output directory for split files
- Automatic file naming with page numbers

### 🎨 Visual Page Editor (Enhanced Organizer)
- **Visual thumbnail preview** of all PDF pages
- **Drag-and-drop reordering** of pages
- **Page rotation** (90°, 180°, 270°) with visual feedback
- **Add multiple PDFs** and organize all pages together
- **Right-click context menu** for quick operations
- **Real-time preview** of page arrangements
- Generate final organized PDF with custom page order and rotations

## Requirements

- Python 3.7 or higher
- PyPDF2 library
- Tkinter (usually comes with Python)
- Pillow (for image processing and thumbnails)

## Installation

1. Clone or download this repository
2. Install required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Run the application:

```bash
python pdf_editor.py
```

### Using the Merge Feature
1. Click the "Merge PDFs" tab
2. Click "Add Files" to select PDF files
3. Use "Move Up" and "Move Down" to reorder files
4. Specify output filename
5. Click "Merge PDFs"

### Using the Enhanced Split Feature
1. Click the "Split PDF" tab
2. Select a PDF file to split
3. Choose split option:
   - **Individual pages**: Creates separate files for each page
   - **Single page range**: Extract one specific page range
   - **Multiple page ranges**: Extract multiple ranges (NEW!)
4. For multiple ranges:
   - Add ranges one by one (e.g., 1-5, 6-10, 15-20)
   - Use "Auto Fill Next" to automatically set the next range start
   - Overlap detection prevents invalid ranges
5. Select output directory
6. Click "Split PDF"

### Using the Visual Page Editor
1. Click the "Visual Page Editor" tab
2. Click "Browse PDFs" to add PDF files
3. View thumbnail previews of all pages
4. **Organize pages**:
   - **Drag and drop** to reorder pages
   - **Click arrow buttons** (← →) to move pages left/right
   - **Click rotate button** (↻) to rotate pages 90°
   - **Right-click** for more rotation options (90°, 180°, 270°)
   - **Click ✕** to remove pages
5. Set output filename
6. Click "Generate PDF" to create the organized document

## New Visual Features

### Thumbnail View
- High-quality page previews
- Shows page number and source file
- Visual rotation indicators
- Scrollable interface for many pages

### Interactive Controls
- **Rotation**: Visual rotation with degree indicators
- **Reordering**: Multiple ways to reorder pages
- **Context Menu**: Right-click for advanced options
- **Bulk Operations**: Clear all, add multiple PDFs

### Smart Organization
- Automatic page numbering
- Source file tracking
- Rotation state preservation
- Real-time visual feedback

## File Structure

```
pdf-editor/
├── pdf_editor.py          # Main application file
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── .github/
    └── copilot-instructions.md
```

## Technical Details

- **GUI Framework**: Tkinter with ttk styling and custom scrollable interface
- **PDF Processing**: PyPDF2 library for reading/writing PDFs
- **Image Processing**: PIL/Pillow for thumbnail generation and display
- **Visual Interface**: Custom canvas-based thumbnail viewer with drag-and-drop
- **Cross-platform**: Works on Windows, macOS, and Linux

## Error Handling

The application includes comprehensive error handling for:
- Invalid file selections
- Missing output paths
- PDF processing errors
- File permission issues
- Invalid page ranges
- Thumbnail generation errors
- Page rotation issues

## Performance Notes

- Thumbnail generation is optimized for quick loading
- Large PDFs are handled efficiently with pagination
- Memory usage is optimized for multiple PDF handling

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is open source and available under the MIT License.
