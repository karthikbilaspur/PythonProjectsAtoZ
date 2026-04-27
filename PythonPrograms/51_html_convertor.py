#!/usr/bin/env python3
import re
import argparse
from pathlib import Path

class MarkdownConverter:
    def __init__(self):
        self.list_stack = [] # tracks open ul/ol tags for nesting

    def escape_html(self, text):
        """Escape HTML in code blocks"""
        return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    def convert_inline(self, text):
        """Handle inline elements: bold, italic, code, links, images"""
        # Images must go before links:![alt](src)
        text = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<img src="\2" alt="\1">', text)

        # Links: [text](url)
        text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)

        # Inline code: `code` - do this before bold/italic to avoid conflicts
        text = re.sub(r'`([^`]+)`', lambda m: f'<code>{self.escape_html(m.group(1))}</code>', text)

        # Bold: **text** or __text__
        text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
        text = re.sub(r'__([^_]+)__', r'<strong>\1</strong>', text)

        # Italic: *text* or _text_
        text = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', text)
        text = re.sub(r'_([^_]+)_', r'<em>\1</em>', text)

        # Strikethrough: ~~text~~
        text = re.sub(r'~~([^~]+)~~', r'<del>\1</del>', text)

        return text

    def convert_table(self, lines, start_idx):
        """Convert GitHub-style table starting at start_idx"""
        if start_idx + 1 >= len(lines) or not re.match(r'^\|[\s-:|]+\|$', lines[start_idx + 1]):
            return None, start_idx

        table_lines = []
        i = start_idx
        while i < len(lines) and lines[i].strip().startswith('|'):
            if not re.match(r'^\|[\s-:|]+\|$', lines[i]): # skip separator row
                table_lines.append(lines[i])
            i += 1

        if len(table_lines) < 2: # need header + at least 1 row
            return None, start_idx

        html = ['<table>']
        # Header
        headers = [h.strip() for h in table_lines[0].strip('|').split('|')]
        html.append('<thead><tr>')
        for h in headers:
            html.append(f'<th>{self.convert_inline(h)}</th>')
        html.append('</tr></thead>')

        # Body
        html.append('<tbody>')
        for row in table_lines[1:]:
            cells = [c.strip() for c in row.strip('|').split('|')]
            html.append('<tr>')
            for cell in cells:
                html.append(f'<td>{self.convert_inline(cell)}</td>')
            html.append('</tr>')
        html.append('</tbody></table>')

        return '\n'.join(html), i - 1

    def convert_list_item(self, line, indent_level):
        """Handle ul/ol items with nesting"""
        # Close deeper lists
        while len(self.list_stack) > indent_level + 1:
            self.list_stack.pop()
            return '</ul>' if self.list_stack[-1] == 'ul' else '</ol>'

        # Determine list type
        ol_match = re.match(r'^(\s*)\d+\.\s+(.*)', line)
        ul_match = re.match(r'^(\s*)[-*+]\s+(.*)', line)

        if ol_match:
            list_type, content = 'ol', ol_match.group(2)
        elif ul_match:
            list_type, content = 'ul', ul_match.group(2)
        else:
            return None

        # Open new list if needed
        if len(self.list_stack) <= indent_level:
            self.list_stack.append(list_type)
            return f'<{list_type}>\n<li>{self.convert_inline(content)}</li>'
        elif self.list_stack[indent_level]!= list_type:
            # Close and switch list type
            close_tag = f'</{self.list_stack[indent_level]}>'
            self.list_stack[indent_level] = list_type
            return f'{close_tag}<{list_type}>\n<li>{self.convert_inline(content)}</li>'
        else:
            return f'<li>{self.convert_inline(content)}</li>'

    def close_lists(self):
        """Close any remaining open lists"""
        html = ''
        while self.list_stack:
            html += f'</{self.list_stack.pop()}>\n'
        return html

    def convert(self, md_text):
        lines = md_text.split('\n')
        html_lines = []
        in_code_block = False
        code_lang = ''
        code_content = []

        i = 0
        while i < len(lines):
            line = lines[i]

            # Fenced code blocks
            code_match = re.match(r'^```(\w*)', line)
            if code_match:
                if not in_code_block:
                    in_code_block = True
                    code_lang = code_match.group(1)
                    code_content = []
                    html_lines.append(self.close_lists())
                else:
                    in_code_block = False
                    lang_class = f' class="language-{code_lang}"' if code_lang else ''
                    code_html = self.escape_html('\n'.join(code_content))
                    html_lines.append(f'<pre><code{lang_class}>{code_html}</code></pre>')
                i += 1
                continue

            if in_code_block:
                code_content.append(line)
                i += 1
                continue

            # Horizontal rule
            if re.match(r'^(\*{3,}|-{3,}|_{3,})$', line.strip()):
                html_lines.append(self.close_lists())
                html_lines.append('<hr>')
                i += 1
                continue

            # Headers h1-h6
            header_match = re.match(r'^(#{1,6})\s+(.*)', line)
            if header_match:
                level = len(header_match.group(1))
                text = header_match.group(2)
                html_lines.append(self.close_lists())
                html_lines.append(f'<h{level}>{self.convert_inline(text)}</h{level}>')
                i += 1
                continue

            # Blockquote
            if line.startswith('> '):
                html_lines.append(self.close_lists())
                content = self.convert_inline(line[2:])
                html_lines.append(f'<blockquote><p>{content}</p></blockquote>')
                i += 1
                continue

            # Table
            if line.strip().startswith('|'):
                table_html, new_i = self.convert_table(lines, i)
                if table_html:
                    html_lines.append(self.close_lists())
                    html_lines.append(table_html)
                    i = new_i + 1
                    continue

            # Lists - check indent level by 2 spaces
            list_indent = len(line) - len(line.lstrip(' '))
            list_level = list_indent // 2
            list_html = self.convert_list_item(line, list_level)
            if list_html:
                html_lines.append(list_html)
                i += 1
                continue
            else:
                html_lines.append(self.close_lists())

            # Empty line
            if not line.strip():
                html_lines.append('')
                i += 1
                continue

            # Paragraph
            html_lines.append(f'<p>{self.convert_inline(line)}</p>')
            i += 1

        # Close any open lists and wrap code blocks
        html_lines.append(self.close_lists())

        # Join and clean up multiple empty lines
        html = '\n'.join(html_lines)
        html = re.sub(r'\n{3,}', '\n\n', html)
        return html

    def convert_file(self, input_path, output_path, title=None, css=None):
        md_text = Path(input_path).read_text(encoding='utf-8')
        body = self.convert(md_text)

        # Basic HTML wrapper
        title = title or Path(input_path).stem
        css_link = f'<link rel="stylesheet" href="{css}">' if css else ''
        full_html = f'''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{title}</title>
{css_link}
<style>body{{font-family:system-ui;max-width:800px;margin:40px auto;padding:0 20px;line-height:1.6}}pre{{background:#f4f4f4;padding:12px;overflow:auto}}code{{background:#f4f4f4;padding:2px 4px}}table{{border-collapse:collapse}}td,th{{border:1px solid #ddd;padding:8px}}</style>
</head>
<body>
{body}
</body>
</html>'''

        Path(output_path).write_text(full_html, encoding='utf-8')
        print(f"Converted {input_path} -> {output_path}")

def main():
    parser = argparse.ArgumentParser(description='Convert Markdown to HTML')
    parser.add_argument('input', help='Input.md file')
    parser.add_argument('-o', '--output', help='Output.html file')
    parser.add_argument('--title', help='HTML page title')
    parser.add_argument('--css', help='External CSS file link')

    args = parser.parse_args()
    output = args.output or Path(args.input).with_suffix('.html')

    converter = MarkdownConverter()
    converter.convert_file(args.input, output, args.title, args.css)

if __name__ == '__main__':
    main()