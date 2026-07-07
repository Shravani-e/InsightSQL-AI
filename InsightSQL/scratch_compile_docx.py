import os
import re
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

DOCS_DIR = r"C:\Users\HP PC\Documents\sql\InsightSQL\docs"
OUTPUT_PATH = r"C:\Users\HP PC\Documents\sql\InsightSQL\InsightSQL_AI_Documentation.docx"

docs_order = [
    "README.md",
    "PROJECT_OVERVIEW.md",
    "ARCHITECTURE.md",
    "WORKFLOW.md",
    "TECH_STACK.md",
    "INSTALLATION_GUIDE.md",
    "SETUP_CONFIGURATION.md",
    "MODULES_EXPLANATION.md",
    "API_DOCUMENTATION.md",
    "DATABASE_DESIGN.md",
    "FOLDER_STRUCTURE.md",
    "DEPLOYMENT_GUIDE.md",
    "TROUBLESHOOTING.md",
    "SECURITY_CONSIDERATIONS.md",
    "FUTURE_ENHANCEMENTS.md",
    "REFERENCES.md"
]

def create_element(name):
    return OxmlElement(name)

def set_cell_background(cell, fill_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def format_cell_padding(cell, top=100, bottom=100, left=150, right=150):
    # top, bottom, left, right are in dxa (1/20 of a pt)
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for name, value in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(name)
        node.set(qn('w:w'), str(value))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def add_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E0E0E0"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

def build_document():
    doc = Document()
    
    # ---------------------------------------------------------
    # Styles Configuration
    # ---------------------------------------------------------
    styles = doc.styles
    
    # Default Normal font settings
    normal_style = styles['Normal']
    normal_font = normal_style.font
    normal_font.name = 'Calibri'
    normal_font.size = Pt(11)
    normal_font.color.rgb = RGBColor(0x33, 0x33, 0x33) # Off-black
    
    # ---------------------------------------------------------
    # Title Cover Page
    # ---------------------------------------------------------
    # Space out from top
    for _ in range(5):
        doc.add_paragraph()
        
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("InsightSQL AI")
    title_run.font.name = 'Calibri'
    title_run.font.size = Pt(36)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D) # Navy Deep Blue
    
    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = sub_p.add_run("Comprehensive System & Architecture Documentation")
    sub_run.font.name = 'Calibri'
    sub_run.font.size = Pt(16)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    
    for _ in range(8):
        doc.add_paragraph()
        
    info_p = doc.add_paragraph()
    info_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info_run = info_p.add_run(
        "Created for: Developers, Reviewers & Academic Evaluators\n"
        "Version: 1.0.0\n"
        "Date: June 2026"
    )
    info_run.font.size = Pt(10)
    info_run.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
    
    doc.add_page_break()
    
    # ---------------------------------------------------------
    # Parse & Load Markdown Files
    # ---------------------------------------------------------
    for file_name in docs_order:
        file_path = os.path.join(DOCS_DIR, file_name)
        if not os.path.exists(file_path):
            print(f"Skipping {file_name}: File not found.")
            continue
            
        print(f"Compiling {file_name}...")
        
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        in_code_block = False
        code_lines = []
        
        in_table = False
        table_rows = []
        
        for line in lines:
            stripped = line.strip()
            
            # --- Code Blocks parser ---
            if stripped.startswith("```"):
                if in_code_block:
                    # End of code block
                    code_text = "".join(code_lines)
                    code_p = doc.add_paragraph()
                    code_p.paragraph_format.left_indent = Inches(0.25)
                    code_p.paragraph_format.space_after = Pt(12)
                    code_p.paragraph_format.space_before = Pt(6)
                    # Add border-like indent background
                    pPr = code_p._p.get_or_add_pPr()
                    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F5F5F5"/>')
                    pPr.append(shd)
                    
                    code_run = code_p.add_run(code_text)
                    code_run.font.name = 'Consolas'
                    code_run.font.size = Pt(9.5)
                    code_run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
                    
                    code_lines = []
                    in_code_block = False
                else:
                    # Start of code block
                    in_code_block = True
                continue
                
            if in_code_block:
                code_lines.append(line)
                continue
                
            # --- Table parser ---
            if stripped.startswith("|"):
                in_table = True
                table_rows.append(stripped)
                continue
            elif in_table:
                # Table ended
                # Parse and render table rows
                if len(table_rows) > 0:
                    render_word_table(doc, table_rows)
                table_rows = []
                in_table = False
                
            if not stripped:
                # Empty line
                continue
                
            # --- Headings parser ---
            h_match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
            if h_match:
                level = len(h_match.group(1))
                title = h_match.group(2)
                # Strip markdownbold/italics from headings
                title = re.sub(r"\*\*|__|\*|_", "", title)
                
                heading = doc.add_heading(level=level)
                heading.paragraph_format.space_before = Pt(14)
                heading.paragraph_format.space_after = Pt(6)
                heading.paragraph_format.keep_with_next = True
                
                h_run = heading.add_run(title)
                h_run.font.name = 'Calibri'
                h_run.font.bold = True
                
                if level == 1:
                    h_run.font.size = Pt(20)
                    h_run.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D) # Navy Deep Blue
                elif level == 2:
                    h_run.font.size = Pt(14)
                    h_run.font.color.rgb = RGBColor(0x2E, 0x5B, 0x88) # Muted Teal Blue
                else:
                    h_run.font.size = Pt(11.5)
                    h_run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
                continue
                
            # --- List Items parser ---
            bullet_match = re.match(r"^([-\*\+])\s+(.*)$", stripped)
            if bullet_match:
                content = bullet_match.group(2)
                p = doc.add_paragraph(style='List Bullet')
                p.paragraph_format.space_after = Pt(3)
                parse_and_add_formatting(p, content)
                continue
                
            # --- Numbered List parser ---
            num_match = re.match(r"^(\d+)\.\s+(.*)$", stripped)
            if num_match:
                content = num_match.group(2)
                p = doc.add_paragraph(style='List Number')
                p.paragraph_format.space_after = Pt(3)
                parse_and_add_formatting(p, content)
                continue
                
            # --- Plain Paragraphs parser ---
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(8)
            parse_and_add_formatting(p, stripped)
            
        # Add a page break between sections
        if file_name != docs_order[-1]:
            doc.add_page_break()
            
    doc.save(OUTPUT_PATH)
    print("Done! Document successfully saved at:", OUTPUT_PATH)

def render_word_table(doc, table_rows):
    # Filter separator rows like |---|---|
    rows_data = []
    for r in table_rows:
        if re.match(r"^\|[\s:-|-]*\|$", r) or "---" in r:
            continue
        # Split fields
        cells = [c.strip() for c in r.split("|")[1:-1]]
        rows_data.append(cells)
        
    if not rows_data:
        return
        
    cols_count = max(len(row) for row in rows_data)
    table = doc.add_table(rows=0, cols=cols_count)
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_table_borders(table)
    
    for row_idx, row_cells in enumerate(rows_data):
        row = table.add_row()
        for col_idx, text in enumerate(row_cells):
            if col_idx >= len(row.cells):
                break
            cell = row.cells[col_idx]
            # Strip markdown formatting
            clean_text = re.sub(r"\*\*|__|\*|_", "", text)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            run = p.add_run(clean_text)
            
            # Format header row
            if row_idx == 0:
                run.bold = True
                set_cell_background(cell, "EAEAEA")
                run.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
            else:
                # Zebra striping
                if row_idx % 2 == 0:
                    set_cell_background(cell, "FAFAFA")
            
            format_cell_padding(cell, top=100, bottom=100, left=150, right=150)

def parse_and_add_formatting(paragraph, text):
    """Simple parser to extract markdown bold (**word**) or italic (*word*) and append as runs."""
    # Find all bold/italic matches
    parts = re.split(r"(\*\*.*?\*\*|\*.*?\*|`.*?`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("*") and part.endswith("*"):
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = 'Consolas'
            run.font.size = Pt(9.5)
            # Add a slight shading behind inline code
            run.font.color.rgb = RGBColor(0x9E, 0x2A, 0x2B) # Dark Red/Rust
        else:
            paragraph.add_run(part)

if __name__ == "__main__":
    build_document()
