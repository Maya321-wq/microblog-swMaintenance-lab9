"""Build the Lab 9 Word report from the Markdown report and screenshots."""

from pathlib import Path
import re

from docx import Document
from docx.shared import Inches, RGBColor


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'reports' / 'lab9-final-report.md'
SCREENSHOT_DIR = ROOT / 'evidence' / 'screenshots'
OUTPUT = ROOT / 'reports' / 'lab9-final-report.docx'

PART_SCREENSHOTS = {
    'Part 1': ['p1-radon-cc.png', 'p1-radon-mi.png'],
    'Part 2': ['p2-flake8.png', 'p2-pylint.png'],
    'Part 3': ['p3-before.png', 'p3-after.png', 'p3-radon-after.png'],
    'Part 4': ['p4-sonar-before-11.png', 'p4-sonar-after-4.png'],
    'Part 5': ['p5-connected.png', 'p5-synced.png'],
    'Part 6': ['p2-pylint.png', 'p3-radon-after.png'],
    'Part 7': ['p7-bug-panel.png', 'p7-vuln-panel.png', 'p7-smell-panel.png'],
    'Part 8': ['p8-settings.png'],
    'Part 9': ['p9-nosonar.png', 'p9-false-positive.png'],
    'Part 10': ['p10-hotspot-s4790.png'],
    'Part 11': ['p11-profile.png', 'p11-rule-change.png'],
    'Part 12': ['p12-sonarlint.png', 'p12-sonarqube.png',
                'p12-jenkins-fail.png', 'p12-jenkins-pass.png'],
}

PART2_TABLE = [
    ['Metric', 'Baseline', 'Current'],
    ['Flake8 findings', '14', '12'],
    ['Pylint', '7.67/10', '7.76/10'],
    ['Tests', '4 passed', '13 passed'],
]

PART4_TABLE = [
    ['State', 'Issue count'],
    ['Initial SonarQube scan', '11'],
    ['After repository fixes', '4'],
    ['After S4502 false-positive triage', '0'],
]

PART7_TABLE = [
    ['Type', 'File', 'Line', 'Description', 'Why it matters', 'Fix proposal'],
    ['Bug', 'app/errors/handlers.py', '8', 'S6663 MIMEAccept indexing',
     'Less idiomatic content negotiation', 'Use best_match with tie fallback'],
    ['Bug', 'app/errors/handlers.py', '9', 'Same S6663 expression',
     'Analyzer-triggering indexing pattern', 'Use the same safe refactoring'],
    ['Bug', 'app/templates/_post.html', '1', 'S5256 missing table headers',
     'Screen readers lack column context', 'Add scoped hidden th elements'],
    ['Bug', 'app/templates/user.html', '4', 'S5256 missing table headers',
     'Profile table lacks semantic headings', 'Add scoped hidden th elements'],
    ['Bug', 'app/templates/email/reset_password.html', '2',
     'PageWithoutTitleCheck missing title', 'Document has no meaningful title',
     'Add translated title'],
    ['Bug', 'app/templates/email/reset_password.html', '2',
     'S5254 missing language metadata', 'Assistive tools cannot infer language',
     'Add lang and charset'],
    ['Vulnerability', 'Dockerfile', '1', 'S6471 root container',
     'Compromise could grant root privileges', 'Create and use microblog user'],
    ['Vulnerability', 'app/api/tokens.py', '7,16', 'S4502 CSRF exemptions',
     'Broad exemptions risk browser-session CSRF', 'Keep stateless boundaries; triage'],
    ['Vulnerability', 'app/api/users.py', '46,66', 'S4502 CSRF exemptions',
     'API mutations must not trust session cookies', 'Keep stateless boundaries; triage'],
    ['Code Smell', 'app/auth/routes.py (original)', '17',
     'S1192 duplicate main.index', 'Endpoint drift risk', 'Use MAIN_INDEX_ENDPOINT'],
    ['Code Smell', 'app/auth/routes.py (original)', '24',
     'S1192 duplicate auth.login', 'Login endpoint consistency risk', 'Use AUTH_LOGIN_ENDPOINT'],
    ['Code Smell', 'app/main/routes.py (original)', '40',
     'S1192 duplicate main.index', 'Multiple edits for route changes', 'Use MAIN_INDEX_ENDPOINT'],
]


def clean_line(line):
    line = re.sub(r'\[([^]]+)\]\([^)]*\)', r'\1', line)
    return line.replace('**', '').replace('`', '').strip()


def add_table(document, rows):
    table = document.add_table(rows=0, cols=len(rows[0]))
    table.style = 'Table Grid'
    for row_index, values in enumerate(rows):
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = value
            if row_index == 0:
                for run in cell.paragraphs[0].runs:
                    run.bold = True


def add_screenshot(document, filename):
    path = SCREENSHOT_DIR / filename
    if path.exists():
        document.add_picture(str(path), width=Inches(6))
        paragraph = document.add_paragraph(f'Figure: {filename}')
        paragraph.alignment = 1
    else:
        paragraph = document.add_paragraph()
        run = paragraph.add_run(f'SCREENSHOT MISSING: {filename}')
        run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)


def build():
    document = Document()
    document.add_heading('SWAPD 451 Lab 9 — Final Report', level=0)
    lines = REPORT.read_text(encoding='utf-8').splitlines()
    current_part = None
    skip_table = False
    for line in lines:
        if line.startswith('## Part '):
            current_part = line[3:].split(' —', 1)[0]
            document.add_heading(clean_line(line[3:]), level=1)
            if current_part == 'Part 7':
                add_table(document, PART7_TABLE)
            for filename in PART_SCREENSHOTS.get(current_part, []):
                add_screenshot(document, filename)
            skip_table = False
            continue
        if current_part is None or line.startswith('#'):
            continue
        if line.startswith('|'):
            skip_table = True
            continue
        if skip_table and not line.strip():
            skip_table = False
            continue
        if line.startswith('```') or not line.strip():
            continue
        if line.startswith('S6663 was'):
            document.add_paragraph(clean_line(line))
            continue
        document.add_paragraph(clean_line(line))
        if line.startswith('No extra Connected Mode'):
            document.add_paragraph(clean_line(
                'Part 11 profile: Sonar way core; active Python rules: 235. '
                'S4502: CSRF protections should not be disabled.'))
        if line.startswith('The detailed table is'):
            add_table(document, PART7_TABLE)
        if line.startswith('The live Problems query analyzed'):
            add_table(document, PART4_TABLE)
        if line.startswith('The baseline had'):
            add_table(document, PART2_TABLE)
    document.save(OUTPUT)


if __name__ == '__main__':
    build()
