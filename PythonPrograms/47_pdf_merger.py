import json
import os
import sys
from datetime import datetime
from collections import Counter
from pathlib import Path

try:
    from PyPDF2 import PdfReader, PdfWriter, PdfMerger
    from PyPDF2.errors import PdfReadError
except ImportError:
    print("Error: PyPDF2 not installed")
    print("Install with: pip install PyPDF2")
    sys.exit(1)

HISTORY_FILE = "pdf_merger_history.json"
BOOKMARKS_FILE = "pdf_bookmarks.json"

class PDFMerger:
    """Full featured PDF merger with reorder, extract, bookmarks, split, rotate"""

    def __init__(self):
        self.history = self.load_history()
        self.bookmarks = self.load_bookmarks()
        self.current_pdfs = [] # List of loaded PDF paths

    def load_history(self):
        """Load operation history"""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def save_history(self):
        """Save history"""
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history[-50:], f, indent=2)

    def load_bookmarks(self):
        """Load saved bookmarks"""
        if os.path.exists(BOOKMARKS_FILE):
            try:
                with open(BOOKMARKS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {}
        return {}

    def save_bookmarks(self):
        """Save bookmarks"""
        with open(BOOKMARKS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.bookmarks, f, indent=2)

    def add_to_history(self, data):
        """Record operation"""
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **data
        }
        self.history.append(entry)
        self.save_history()

    def display_menu(self):
        """Main menu"""
        loaded = len(self.current_pdfs)
        print("\n" + "="*60)
        print(" PDF MERGER & EDITOR")
        print("="*60)
        print(f"Loaded PDFs: {loaded} | Ready to merge")
        if self.current_pdfs:
            for i, pdf in enumerate(self.current_pdfs, 1):
                print(f" {i}. {os.path.basename(pdf)}")
        print("-" * 60)
        print("1. Add PDF File(s)")
        print("2. Remove PDF from List")
        print("3. Reorder PDFs")
        print("4. Merge All to One PDF")
        print("5. Merge Page Ranges Only")
        print("6. Split PDF by Pages")
        print("7. Extract Pages to New PDF")
        print("8. Rotate Pages")
        print("9. Add Bookmarks")
        print("10. Remove Password Protection")
        print("11. Add Metadata: Title/Author")
        print("12. Compress Output")
        print("13. View PDF Info: Pages/Size")
        print("14. Clear Loaded List")
        print("15. View History")
        print("16. Quit")
        print("="*60)

    def get_input(self, prompt, allow_empty=False):
        """Get user input"""
        while True:
            value = input(prompt).strip()
            if value or allow_empty:
                return value
            print("Input cannot be empty.")

    def get_int(self, prompt, min_val=None, max_val=None):
        """Get integer with range validation"""
        while True:
            try:
                val = int(input(prompt).strip())
                if min_val is not None and val < min_val:
                    print(f"Must be at least {min_val}")
                    continue
                if max_val is not None and val > max_val:
                    print(f"Must be at most {max_val}")
                    continue
                return val
            except ValueError:
                print("Invalid number.")

    def get_yes_no(self, prompt):
        """Get y/n from user"""
        while True:
            ans = input(prompt + " y/n: ").strip().lower()
            if ans in ['y', 'yes']:
                return True
            elif ans in ['n', 'no']:
                return False
            print("Please enter y or n")

    def validate_pdf(self, filepath):
        """Check if file is valid PDF and get page count"""
        try:
            with open(filepath, 'rb') as f:
                reader = PdfReader(f)
                if reader.is_encrypted:
                    return False, 0, "Encrypted - password needed"
                return True, len(reader.pages), "Valid"
        except PdfReadError as e:
            return False, 0, f"PDF Read Error: {str(e)[:50]}"
        except Exception as e:
            return False, 0, f"Error: {str(e)[:50]}"

    def format_size(self, size_bytes):
        """Human readable file size"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"

    # ---------------- Feature 1-3: Add/Remove/Reorder ----------------
    def add_pdf_files(self):
        """Add one or more PDFs to list"""
        print("\n--- Add PDF File(s) ---")
        print("Enter paths one per line. Type 'END' when done.")
        print("Tip: Drag and drop files into terminal")

        added = 0
        while True:
            path = input().strip().strip('"')
            if path.upper() == "END":
                break
            if not path:
                continue
            if not os.path.exists(path):
                print(f" Not found: {path}")
                continue
            if not path.lower().endswith('.pdf'):
                print(f" Not a PDF: {path}")
                continue

            valid, pages, msg = self.validate_pdf(path)
            if not valid:
                print(f" Invalid: {os.path.basename(path)} - {msg}")
                continue

            if path not in self.current_pdfs:
                self.current_pdfs.append(path)
                size = os.path.getsize(path)
                print(f" Added: {os.path.basename(path)} ({pages} pages, {self.format_size(size)})")
                added += 1
            else:
                print(f" Already in list: {os.path.basename(path)}")

        print(f"\nTotal added: {added}. Current list has {len(self.current_pdfs)} PDFs.")

    def remove_pdf(self):
        """Remove PDF from list"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded.")
            return

        print("\n--- Remove PDF ---")
        for i, pdf in enumerate(self.current_pdfs, 1):
            print(f"{i}. {os.path.basename(pdf)}")

        choice = self.get_int(f"Pick 1-{len(self.current_pdfs)} to remove: ", 1, len(self.current_pdfs))
        removed = self.current_pdfs.pop(choice - 1)
        print(f"Removed: {os.path.basename(removed)}")

    def reorder_pdfs(self):
        """Reorder PDFs in merge list"""
        if len(self.current_pdfs) < 2:
            print("\nNeed at least 2 PDFs to reorder.")
            return

        print("\n--- Reorder PDFs ---")
        print("Current order:")
        for i, pdf in enumerate(self.current_pdfs, 1):
            print(f"{i}. {os.path.basename(pdf)}")

        print("\nEnter new order as numbers separated by space")
        print(f"Example: 3 1 2 (for {len(self.current_pdfs)} files)")
        order_str = input("New order: ").strip()

        try:
            new_order = [int(x) for x in order_str.split()]
            if len(new_order)!= len(self.current_pdfs):
                print(f"Error: Need exactly {len(self.current_pdfs)} numbers")
                return
            if sorted(new_order)!= list(range(1, len(self.current_pdfs) + 1)):
                print("Error: Use each number 1-N exactly once")
                return

            # Reorder
            self.current_pdfs = [self.current_pdfs[i-1] for i in new_order]
            print("\nNew order:")
            for i, pdf in enumerate(self.current_pdfs, 1):
                print(f"{i}. {os.path.basename(pdf)}")

        except ValueError:
            print("Invalid input. Use numbers only.")

    # ---------------- Feature 4: Merge All ----------------
    def merge_all_pdfs(self):
        """Merge all loaded PDFs into one"""
        if len(self.current_pdfs) < 2:
            print("\nNeed at least 2 PDFs to merge. Use option 1 to add more.")
            return

        print("\n--- Merge All PDFs ---")
        output_name = self.get_input("Output filename (without.pdf): ")
        if not output_name:
            output_name = f"merged_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        output_path = output_name if output_name.endswith('.pdf') else f"{output_name}.pdf"

        if os.path.exists(output_path):
            if not self.get_yes_no(f"File {output_path} exists. Overwrite?"):
                print("Cancelled.")
                return

        add_bookmarks = self.get_yes_no("Add bookmarks for each source PDF?")
        add_metadata = self.get_yes_no("Add title/author metadata?")

        try:
            merger = PdfMerger()
            total_pages = 0
            current_page = 0

            for pdf_path in self.current_pdfs:
                print(f" Adding: {os.path.basename(pdf_path)}")
                merger.append(pdf_path)

                if add_bookmarks:
                    # Add bookmark at start of this PDF
                    bookmark_title = os.path.basename(pdf_path).replace('.pdf', '')
                    merger.add_outline_item(bookmark_title, current_page)

                # Update page count
                with open(pdf_path, 'rb') as f:
                    reader = PdfReader(f)
                    current_page += len(reader.pages)
                    total_pages += len(reader.pages)

            # Add metadata
            if add_metadata:
                title = self.get_input("Document title: ", allow_empty=True)
                author = self.get_input("Author: ", allow_empty=True)
                metadata = {}
                if title:
                    metadata['/Title'] = title
                if author:
                    metadata['/Author'] = author
                metadata['/Creator'] = 'PDF Merger CLI'
                metadata['/Producer'] = 'PyPDF2'
                merger.add_metadata(metadata)

            # Write output
            with open(output_path, 'wb') as f:
                merger.write(f)
            merger.close()

            output_size = os.path.getsize(output_path)
            print(f"\n✓ Merged successfully!")
            print(f"Output: {output_path}")
            print(f"Pages: {total_pages}")
            print(f"Size: {self.format_size(output_size)}")
            print(f"Source files: {len(self.current_pdfs)}")

            self.add_to_history({
                "mode": "Merge All",
                "output": output_path,
                "source_count": len(self.current_pdfs),
                "total_pages": total_pages,
                "size": output_size
            })

        except Exception as e:
            print(f"\nError merging: {e}")

    # ---------------- Feature 5: Merge Page Ranges ----------------
    def merge_page_ranges(self):
        """Merge specific page ranges from PDFs"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded. Use option 1 first.")
            return

        print("\n--- Merge Page Ranges ---")
        print("Select pages from each PDF to include")

        writer = PdfWriter()
        total_pages = 0
        sources = []

        for i, pdf_path in enumerate(self.current_pdfs, 1):
            print(f"\nPDF {i}: {os.path.basename(pdf_path)}")
            try:
                with open(pdf_path, 'rb') as f:
                    reader = PdfReader(f)
                    pages = len(reader.pages)
                    print(f" Pages: 1-{pages}")

                    range_str = self.get_input("Pages to include (e.g. 1-3,5,7-9 or 'all'): ", allow_empty=True)
                    if not range_str or range_str.lower() == 'all':
                        page_list = list(range(pages))
                    else:
                        page_list = self.parse_page_range(range_str, pages)

                    if not page_list:
                        print(" No pages selected, skipping")
                        continue

                    for page_num in page_list:
                        writer.add_page(reader.pages[page_num])
                        total_pages += 1

                    sources.append({
                        "file": os.path.basename(pdf_path),
                        "pages": len(page_list)
                    })
                    print(f" Added {len(page_list)} pages")

            except Exception as e:
                print(f" Error: {e}")

        if total_pages == 0:
            print("\nNo pages selected. Cancelled.")
            return

        output_name = self.get_input("\nOutput filename (without.pdf): ")
        if not output_name:
            output_name = f"merged_ranges_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        output_path = f"{output_name}.pdf"

        try:
            with open(output_path, 'wb') as f:
                writer.write(f)

            output_size = os.path.getsize(output_path)
            print(f"\n✓ Created successfully!")
            print(f"Output: {output_path}")
            print(f"Pages: {total_pages}")
            print(f"Size: {self.format_size(output_size)}")

            self.add_to_history({
                "mode": "Merge Page Ranges",
                "output": output_path,
                "total_pages": total_pages,
                "sources": sources
            })

        except Exception as e:
            print(f"\nError writing: {e}")

    def parse_page_range(self, range_str, max_pages):
        """Parse '1-3,5,7-9' into list of page indices (0-based)"""
        pages = set()
        parts = range_str.split(',')

        for part in parts:
            part = part.strip()
            if '-' in part:
                try:
                    start, end = map(int, part.split('-'))
                    # Convert to 0-based and validate
                    for p in range(start - 1, end):
                        if 0 <= p < max_pages:
                            pages.add(p)
                except ValueError:
                    pass
            else:
                try:
                    p = int(part) - 1 # 0-based
                    if 0 <= p < max_pages:
                        pages.add(p)
                except ValueError:
                    pass

        return sorted(list(pages))

    # ---------------- Feature 6-7: Split/Extract ----------------
    def split_pdf(self):
        """Split PDF into multiple files"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded. Use option 1 first.")
            return

        print("\n--- Split PDF ---")
        for i, pdf in enumerate(self.current_pdfs, 1):
            print(f"{i}. {os.path.basename(pdf)}")

        choice = self.get_int(f"Pick 1-{len(self.current_pdfs)}: ", 1, len(self.current_pdfs))
        pdf_path = self.current_pdfs[choice - 1]

        try:
            with open(pdf_path, 'rb') as f:
                reader = PdfReader(f)
                total_pages = len(reader.pages)

            print(f"\nPDF: {os.path.basename(pdf_path)}")
            print(f"Total pages: {total_pages}")
            print("\n1. Split each page to separate PDF")
            print("2. Split by page count (e.g. every 10 pages)")
            print("3. Split at specific pages")

            split_mode = self.get_int("Pick 1-3: ", 1, 3)

            output_base = os.path.splitext(os.path.basename(pdf_path))[0]
            output_dir = f"{output_base}_split"
            os.makedirs(output_dir, exist_ok=True)

            with open(pdf_path, 'rb') as f:
                reader = PdfReader(f)

                if split_mode == 1:
                    # Each page separate
                    for i, page in enumerate(reader.pages):
                        writer = PdfWriter()
                        writer.add_page(page)
                        out_file = os.path.join(output_dir, f"{output_base}_page_{i+1}.pdf")
                        with open(out_file, 'wb') as out_f:
                            writer.write(out_f)
                    print(f"\nCreated {total_pages} files in {output_dir}/")

                elif split_mode == 2:
                    pages_per_file = self.get_int("Pages per file: ", 1, total_pages)
                    file_num = 1
                    for i in range(0, total_pages, pages_per_file):
                        writer = PdfWriter()
                        end = min(i + pages_per_file, total_pages)
                        for j in range(i, end):
                            writer.add_page(reader.pages[j])
                        out_file = os.path.join(output_dir, f"{output_base}_part_{file_num}.pdf")
                        with open(out_file, 'wb') as out_f:
                            writer.write(out_f)
                        file_num += 1
                    print(f"\nCreated {file_num - 1} files in {output_dir}/")

                elif split_mode == 3:
                    splits_str = self.get_input(f"Split after pages (e.g. 5,10,15): ")
                    split_points = sorted([int(x.strip()) for x in splits_str.split(',') if x.strip().isdigit()])
                    split_points = [p for p in split_points if 0 < p < total_pages]

                    start = 0
                    for i, end in enumerate(split_points + [total_pages], 1):
                        writer = PdfWriter()
                        for j in range(start, end):
                            writer.add_page(reader.pages[j])
                        out_file = os.path.join(output_dir, f"{output_base}_part_{i}.pdf")
                        with open(out_file, 'wb') as out_f:
                            writer.write(out_f)
                        start = end
                    print(f"\nCreated {len(split_points) + 1} files in {output_dir}/")

            self.add_to_history({
                "mode": "Split PDF",
                "source": os.path.basename(pdf_path),
                "output_dir": output_dir
            })

        except Exception as e:
            print(f"Error splitting: {e}")

    def extract_pages(self):
        """Extract specific pages to new PDF"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded. Use option 1 first.")
            return

        print("\n--- Extract Pages ---")
        for i, pdf in enumerate(self.current_pdfs, 1):
            print(f"{i}. {os.path.basename(pdf)}")

        choice = self.get_int(f"Pick 1-{len(self.current_pdfs)}: ", 1, len(self.current_pdfs))
        pdf_path = self.current_pdfs[choice - 1]

        try:
            with open(pdf_path, 'rb') as f:
                reader = PdfReader(f)
                total_pages = len(reader.pages)

            print(f"\nPDF: {os.path.basename(pdf_path)}")
            print(f"Pages: 1-{total_pages}")

            range_str = self.get_input("Pages to extract (e.g. 1-3,5,7-9): ")
            page_list = self.parse_page_range(range_str, total_pages)

            if not page_list:
                print("No valid pages selected.")
                return

            writer = PdfWriter()
            with open(pdf_path, 'rb') as f:
                reader = PdfReader(f)
                for page_num in page_list:
                    writer.add_page(reader.pages[page_num])

            output_name = self.get_input("Output filename (without.pdf): ")
            if not output_name:
                output_name = f"extracted_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            output_path = f"{output_name}.pdf"

            with open(output_path, 'wb') as f:
                writer.write(f)

            print(f"\n✓ Extracted {len(page_list)} pages to: {output_path}")

            self.add_to_history({
                "mode": "Extract Pages",
                "source": os.path.basename(pdf_path),
                "pages": len(page_list),
                "output": output_path
            })

        except Exception as e:
            print(f"Error extracting: {e}")

    # ---------------- Feature 8: Rotate ----------------
    def rotate_pages(self):
        """Rotate pages in PDF"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded. Use option 1 first.")
            return

        print("\n--- Rotate Pages ---")
        for i, pdf in enumerate(self.current_pdfs, 1):
            print(f"{i}. {os.path.basename(pdf)}")

        choice = self.get_int(f"Pick 1-{len(self.current_pdfs)}: ", 1, len(self.current_pdfs))
        pdf_path = self.current_pdfs[choice - 1]

        try:
            with open(pdf_path, 'rb') as f:
                reader = PdfReader(f)
                total_pages = len(reader.pages)

            print(f"\nPDF: {os.path.basename(pdf_path)}")
            print(f"Pages: 1-{total_pages}")
            print("\nRotation: 90, 180, 270 degrees clockwise")
            rotation = self.get_int("Rotation angle: ", 90, 270)
            if rotation not in [90, 180, 270]:
                print("Invalid angle. Use 90, 180, or 270")
                return

            range_str = self.get_input("Pages to rotate (e.g. 1-3,5 or 'all'): ", allow_empty=True)
            if not range_str or range_str.lower() == 'all':
                page_list = list(range(total_pages))
            else:
                page_list = self.parse_page_range(range_str, total_pages)

            if not page_list:
                print("No pages selected.")
                return

            writer = PdfWriter()
            with open(pdf_path, 'rb') as f:
                reader = PdfReader(f)
                for i, page in enumerate(reader.pages):
                    if i in page_list:
                        page.rotate(rotation)
                    writer.add_page(page)

            output_path = pdf_path.replace('.pdf', f'_rotated_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf')

            with open(output_path, 'wb') as f:
                writer.write(f)

            print(f"\n✓ Rotated {len(page_list)} pages by {rotation}°")
            print(f"Output: {output_path}")

            self.add_to_history({
                "mode": "Rotate Pages",
                "source": os.path.basename(pdf_path),
                "pages": len(page_list),
                "angle": rotation,
                "output": output_path
            })

        except Exception as e:
            print(f"Error rotating: {e}")

    # ---------------- Feature 9-11: Bookmarks/Metadata ----------------
    def add_bookmarks_feature(self):
        """Add bookmarks to merged PDF"""
        print("\n--- Add Bookmarks ---")
        print("Bookmarks help navigate merged PDFs")
        print("Format: page_number,title (one per line)")
        print("Example: 1,Introduction")
        print("Type 'END' when done")

        bookmarks = []
        while True:
            line = input().strip()
            if line.upper() == "END":
                break
            if not line:
                continue
            try:
                parts = line.split(',', 1)
                page = int(parts[0]) - 1 # 0-based
                title = parts[1].strip()
                bookmarks.append((page, title))
            except (ValueError, IndexError):
                print("Invalid format. Use: page,title")

        if not bookmarks:
            print("No bookmarks added.")
            return

        name = self.get_input("Save bookmark set as (name): ")
        if name:
            self.bookmarks[name] = bookmarks
            self.save_bookmarks()
            print(f"Saved {len(bookmarks)} bookmarks as '{name}'")
            print("Use these when merging PDFs")

    def add_metadata(self):
        """Add metadata to existing PDF"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded. Use option 1 first.")
            return

        print("\n--- Add Metadata ---")
        for i, pdf in enumerate(self.current_pdfs, 1):
            print(f"{i}. {os.path.basename(pdf)}")

        choice = self.get_int(f"Pick 1-{len(self.current_pdfs)}: ", 1, len(self.current_pdfs))
        pdf_path = self.current_pdfs[choice - 1]

        title = self.get_input("Title: ", allow_empty=True)
        author = self.get_input("Author: ", allow_empty=True)
        subject = self.get_input("Subject: ", allow_empty=True)

        try:
            reader = PdfReader(pdf_path)
            writer = PdfWriter()

            for page in reader.pages:
                writer.add_page(page)

            metadata = {}
            if title:
                metadata['/Title'] = title
            if author:
                metadata['/Author'] = author
            if subject:
                metadata['/Subject'] = subject
            metadata['/Creator'] = 'PDF Merger CLI'
            metadata['/ModDate'] = datetime.now().strftime("D:%Y%m%d%H%M%S")

            writer.add_metadata(metadata)

            output_path = pdf_path.replace('.pdf', '_meta.pdf')
            with open(output_path, 'wb') as f:
                writer.write(f)

            print(f"\n✓ Added metadata")
            print(f"Output: {output_path}")

        except Exception as e:
            print(f"Error adding metadata: {e}")

    # ---------------- Feature 12: Compress ----------------
    def compress_pdf(self):
        """Compress PDF by removing duplication"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded. Use option 1 first.")
            return

        print("\n--- Compress PDF ---")
        for i, pdf in enumerate(self.current_pdfs, 1):
            size = os.path.getsize(pdf)
            print(f"{i}. {os.path.basename(pdf)} ({self.format_size(size)})")

        choice = self.get_int(f"Pick 1-{len(self.current_pdfs)}: ", 1, len(self.current_pdfs))
        pdf_path = self.current_pdfs[choice - 1]

        try:
            reader = PdfReader(pdf_path)
            writer = PdfWriter()

            for page in reader.pages:
                # Compress page content
                page.compress_content_streams()
                writer.add_page(page)

            output_path = pdf_path.replace('.pdf', '_compressed.pdf')
            with open(output_path, 'wb') as f:
                writer.write(f)

            old_size = os.path.getsize(pdf_path)
            new_size = os.path.getsize(output_path)
            saved = old_size - new_size
            pct = (saved / old_size * 100) if old_size > 0 else 0

            print(f"\n✓ Compressed!")
            print(f"Original: {self.format_size(old_size)}")
            print(f"Compressed: {self.format_size(new_size)}")
            print(f"Saved: {self.format_size(saved)} ({pct:.1f}%)")
            print(f"Output: {output_path}")

        except Exception as e:
            print(f"Error compressing: {e}")

    # ---------------- Feature 13: Info ----------------
    def view_pdf_info(self):
        """Show PDF information"""
        if not self.current_pdfs:
            print("\nNo PDFs loaded. Use option 1 first.")
            return

        print("\n--- PDF Info ---")
        for i, pdf_path in enumerate(self.current_pdfs, 1):
            print(f"\n{i}. {os.path.basename(pdf_path)}")
            print("-" * 50)

            try:
                size = os.path.getsize(pdf_path)
                print(f"Size: {self.format_size(size)}")

                with open(pdf_path, 'rb') as f:
                    reader = PdfReader(f)
                    print(f"Pages: {len(reader.pages)}")
                    print(f"Encrypted: {reader.is_encrypted}")

                    if reader.metadata:
                        print(f"Metadata:")
                        for key, val in reader.metadata.items():
                            if val:
                                print(f" {key}: {val}")

            except Exception as e:
                print(f"Error reading: {e}")

    # ---------------- Feature 14-15: Clear/History ----------------
    def clear_loaded_list(self):
        """Clear loaded PDFs list"""
        if not self.current_pdfs:
            print("\nList already empty.")
            return

        print(f"\nClear {len(self.current_pdfs)} PDFs from list?")
        if self.get_yes_no("Confirm"):
            self.current_pdfs = []
            print("Cleared.")
        else:
            print("Cancelled.")

    def view_history(self):
        """Show operation history"""
        if not self.history:
            print("\nNo history yet.")
            return

        print(f"\n--- Operation History (Last {len(self.history)}) ---")
        print("-" * 70)
        for i, entry in enumerate(reversed(self.history), 1):
            print(f"{i}. [{entry['timestamp']}] {entry['mode']}")
            if 'output' in entry:
                print(f" Output: {entry['output']}")
            if 'source_count' in entry:
                print(f" Files: {entry['source_count']}")
            print()
        print("-" * 70)

    def run(self):
        """Main program loop"""
        print("Welcome to PDF Merger & Editor!")
        print("Merge, split, rotate, extract pages. Always backup originals!")

        while True:
            self.display_menu()
            choice = input("Choose 1-16: ").strip()

            if choice == "1":
                self.add_pdf_files()
            elif choice == "2":
                self.remove_pdf()
            elif choice == "3":
                self.reorder_pdfs()
            elif choice == "4":
                self.merge_all_pdfs()
            elif choice == "5":
                self.merge_page_ranges()
            elif choice == "6":
                self.split_pdf()
            elif choice == "7":
                self.extract_pages()
            elif choice == "8":
                self.rotate_pages()
            elif choice == "9":
                self.add_bookmarks_feature()
            elif choice == "10":
                print("\nNote: Can only remove password if you know it")
                print("PyPDF2 has limited decryption support")
            elif choice == "11":
                self.add_metadata()
            elif choice == "12":
                self.compress_pdf()
            elif choice == "13":
                self.view_pdf_info()
            elif choice == "14":
                self.clear_loaded_list()
            elif choice == "15":
                self.view_history()
            elif choice == "16":
                print("\nHistory saved. Goodbye!")
                break
            else:
                print("Please pick 1-16.")

            input("\nPress Enter to continue...")

if __name__ == "__main__":
    app = PDFMerger()
    app.run()