#!/usr/bin/env python3
import json
import argparse
import webbrowser
import re
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
from urllib.request import urlopen, Request
from urllib.error import URLError

BOOKMARKS_FILE = 'bookmarks.json'

class BookmarkManager:
    def __init__(self, file_path=BOOKMARKS_FILE):
        self.file_path = Path(file_path)
        self.bookmarks = self.load()

    def load(self):
        if self.file_path.exists():
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Warning: bookmarks file corrupted, starting fresh")
                return []
        return []

    def save(self):
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(self.bookmarks, f, indent=2, ensure_ascii=False)

    def fetch_title(self, url, timeout=3):
        """Try to fetch page title from URL"""
        try:
            req = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urlopen(req, timeout=timeout) as response:
                html = response.read(8192).decode('utf-8', errors='ignore')
                match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.I)
                if match:
                    return match.group(1).strip()
        except (URLError, Exception):
            pass
        return None

    def find_by_url(self, url):
        for i, bm in enumerate(self.bookmarks):
            if bm['url'] == url:
                return i, bm
        return None, None

    def add(self, url, title=None, tags=None, notes=None, fetch=True):
        # Check for duplicate
        idx, existing = self.find_by_url(url)
        if existing:
            print(f"URL already exists: {existing['title']}")
            print(f"Use 'edit {existing['id']}' to modify")
            return existing['id']

        # Auto-fetch title if not provided
        if not title and fetch:
            print("Fetching page title...")
            title = self.fetch_title(url)

        if not title:
            domain = urlparse(url).netloc
            title = domain or url

        bookmark = {
            'id': max([b['id'] for b in self.bookmarks], default=0) + 1,
            'url': url,
            'title': title,
            'tags': tags or [],
            'notes': notes or '',
            'created': datetime.now().isoformat(),
            'visits': 0,
            'last_visited': None
        }

        self.bookmarks.append(bookmark)
        self.save()
        print(f"Added [{bookmark['id']}] {title}")
        return bookmark['id']

    def list(self, tag=None, sort='created'):
        bookmarks = self.bookmarks

        if tag:
            bookmarks = [b for b in bookmarks if tag.lower() in [t.lower() for t in b['tags']]]

        if sort == 'title':
            bookmarks = sorted(bookmarks, key=lambda x: x['title'].lower())
        elif sort == 'visits':
            bookmarks = sorted(bookmarks, key=lambda x: x['visits'], reverse=True)
        else: # created
            bookmarks = sorted(bookmarks, key=lambda x: x['created'], reverse=True)

        if not bookmarks:
            print("No bookmarks found")
            return

        print(f"\n{'ID':<4} {'Title':<40} {'Tags':<20} {'Visits'}")
        print("-" * 80)
        for bm in bookmarks:
            tags_str = ', '.join(bm['tags'])[:18]
            title = bm['title'][:38]
            print(f"{bm['id']:<4} {title:<40} {tags_str:<20} {bm['visits']}")

    def search(self, query):
        query = query.lower()
        results = []
        for bm in self.bookmarks:
            if (query in bm['title'].lower() or
                query in bm['url'].lower() or
                query in bm['notes'].lower() or
                any(query in tag.lower() for tag in bm['tags'])):
                results.append(bm)

        if not results:
            print(f"No results for '{query}'")
            return

        print(f"\nFound {len(results)} results:")
        for bm in results:
            print(f"[{bm['id']}] **{bm['title']}**")
            print(f" {bm['url']}")
            if bm['tags']:
                print(f" Tags: {', '.join(bm['tags'])}")
            print()

    def delete(self, bm_id):
        for i, bm in enumerate(self.bookmarks):
            if bm['id'] == bm_id:
                del self.bookmarks[i]
                self.save()
                print(f"Deleted: {bm['title']}")
                return
        print(f"No bookmark with ID {bm_id}")

    def edit(self, bm_id, title=None, url=None, tags=None, notes=None):
        for bm in self.bookmarks:
            if bm['id'] == bm_id:
                if title: bm['title'] = title
                if url: bm['url'] = url
                if tags is not None: bm['tags'] = tags
                if notes is not None: bm['notes'] = notes
                self.save()
                print(f"Updated [{bm_id}] {bm['title']}")
                return
        print(f"No bookmark with ID {bm_id}")

    def open_url(self, bm_id):
        for bm in self.bookmarks:
            if bm['id'] == bm_id:
                bm['visits'] += 1
                bm['last_visited'] = datetime.now().isoformat()
                self.save()
                webbrowser.open(bm['url'])
                print(f"Opening: {bm['title']}")
                return
        print(f"No bookmark with ID {bm_id}")

    def export_html(self, output_file):
        """Export to Netscape HTML bookmark format"""
        html = ['<!DOCTYPE NETSCAPE-Bookmark-file-1>',
                '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
                '<TITLE>Bookmarks</TITLE>',
                '<H1>Bookmarks</H1>',
                '<DL><p>']

        for bm in sorted(self.bookmarks, key=lambda x: x['title']):
            tags = ','.join(bm['tags'])
            add_date = int(datetime.fromisoformat(bm['created']).timestamp())
            html.append(f' <DT><A HREF="{bm["url"]}" ADD_DATE="{add_date}" TAGS="{tags}">{bm["title"]}</A>')

        html.append('</DL><p>')

        Path(output_file).write_text('\n'.join(html), encoding='utf-8')
        print(f"Exported {len(self.bookmarks)} bookmarks to {output_file}")

    def import_html(self, input_file):
        """Import from Netscape HTML bookmarks"""
        content = Path(input_file).read_text(encoding='utf-8', errors='ignore')
        links = re.findall(r'<A HREF="([^"]+)"[^>]*>([^<]+)</A>', content, re.I)
        imported = 0
        for url, title in links:
            if not self.find_by_url(url)[0]:
                self.add(url, title, fetch=False)
                imported += 1
        print(f"Imported {imported} new bookmarks")

    def export_csv(self, output_file):
        import csv
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'title', 'url', 'tags', 'notes', 'created', 'visits'])
            for bm in self.bookmarks:
                writer.writerow([
                    bm['id'], bm['title'], bm['url'],
                    ';'.join(bm['tags']), bm['notes'],
                    bm['created'], bm['visits']
                ])
        print(f"Exported to {output_file}")

def main():
    parser = argparse.ArgumentParser(description='Bookmark Manager')
    subparsers = parser.add_subparsers(dest='command', required=True)

    # Add
    add_p = subparsers.add_parser('add', help='Add bookmark')
    add_p.add_argument('url')
    add_p.add_argument('--title')
    add_p.add_argument('--tags', nargs='*', help='Tags: work python tutorial')
    add_p.add_argument('--notes')
    add_p.add_argument('--no-fetch', action='store_true', help='Skip auto-fetching title')

    # List
    list_p = subparsers.add_parser('list', help='List bookmarks')
    list_p.add_argument('--tag', help='Filter by tag')
    list_p.add_argument('--sort', choices=['created', 'title', 'visits'], default='created')

    # Search
    search_p = subparsers.add_parser('search', help='Search bookmarks')
    search_p.add_argument('query')

    # Delete
    del_p = subparsers.add_parser('delete', help='Delete bookmark')
    del_p.add_argument('id', type=int)

    # Edit
    edit_p = subparsers.add_parser('edit', help='Edit bookmark')
    edit_p.add_argument('id', type=int)
    edit_p.add_argument('--title')
    edit_p.add_argument('--url')
    edit_p.add_argument('--tags', nargs='*')
    edit_p.add_argument('--notes')

    # Open
    open_p = subparsers.add_parser('open', help='Open bookmark in browser')
    open_p.add_argument('id', type=int)

    # Export/Import
    exp_p = subparsers.add_parser('export', help='Export bookmarks')
    exp_p.add_argument('file')
    exp_p.add_argument('--format', choices=['html', 'csv'], default='html')

    imp_p = subparsers.add_parser('import', help='Import HTML bookmarks')
    imp_p.add_argument('file')

    args = parser.parse_args()
    bm = BookmarkManager()

    if args.command == 'add':
        bm.add(args.url, args.title, args.tags, args.notes, fetch=not args.no_fetch)
    elif args.command == 'list':
        bm.list(args.tag, args.sort)
    elif args.command == 'search':
        bm.search(args.query)
    elif args.command == 'delete':
        bm.delete(args.id)
    elif args.command == 'edit':
        bm.edit(args.id, args.title, args.url, args.tags, args.notes)
    elif args.command == 'open':
        bm.open_url(args.id)
    elif args.command == 'export':
        if args.format == 'html':
            bm.export_html(args.file)
        else:
            bm.export_csv(args.file)
    elif args.command == 'import':
        bm.import_html(args.file)

if __name__ == '__main__':
    main()