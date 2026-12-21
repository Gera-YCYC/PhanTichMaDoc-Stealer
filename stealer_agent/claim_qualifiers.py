"""Flag concrete qualifiers that the cited snippets cannot substantiate.

These checks may withhold a claim. Passing them never establishes its truth.
"""
import re


NOTES = {
    "unverified_sql_table": "Tên bảng trong nhận định khác tên bảng truy vấn. Kiểm tra riêng tên tệp và tên bảng.",
    "unverified_current_directory": "Đoạn trích chưa xác định đường dẫn xuất phát từ thư mục làm việc hiện tại.",
    "unverified_message_role": "Lời gọi có cả hằng số và chuỗi định dạng. Chưa xác nhận hằng số là nội dung thông báo.",
    "unverified_output_source": "Chưa thấy đoạn mã đưa giá trị được nêu vào lời gọi xuất ra console.",
}

# Match only explicit names. A mention of a database, or of a table without
# a name, does not assert the physical table selected by a query.
TABLE_CLAIM = re.compile(
    r"""\b(?:from|in|on|of|reads?|quer(?:y|ies))\s+(?:the\s+)?"""
    r"""(?:['"\x60]([^'"\x60\r\n]{1,100})['"\x60](?:\s+SQLite)?|"""
    r"""([a-z_]\w*(?: +[a-z_]\w*){0,4}) +SQLite)\s+table\b""", re.I
)
TABLE_SOURCE = re.compile(
    r"""\b(?:FROM|JOIN)\s+(?:\w+\.)?(?:"([^"]+)"|\[([^\]]+)\]|\x60([^\x60]+)\x60|(\w+))""", re.I
)
DIRECTORY_CLAIM = re.compile(
    r"\b(?:from|in|under|relative to|based on)\s+(?:the\s+)?current (?:working )?(?:directory|folder)\b", re.I
)
DIRECTORY_SOURCE = re.compile(
    r"\b(?:GetCurrentDirectory|getcwd|getcwdb|cwd|CurDir)\s*\(|\bEnvironment\.CurrentDirectory\b"
)
MESSAGE_CLAIM = re.compile(r"""\bcalls?\s+([\w.]+)\s+with (?:the )?message ['"](\d+)['"]""", re.I)
OUTPUT_CLAIM = re.compile(
    r"\b(?:writes?|prints?|outputs?)\s+[^.\n]{0,100}\bto (?:the )?console "
    r"(?:using|from)\s+(?:the\s+)?([a-z_]\w*(?:\.[a-z_]\w*)+)", re.I
)


def table_mismatch(text, rows):
    claimed = {(quoted or plain).casefold() for quoted, plain in TABLE_CLAIM.findall(text)}
    if not claimed:
        return False
    tables = set()
    for row in rows:
        if re.search(r"\bselect\b", row, re.I):
            for match in TABLE_SOURCE.finditer(row):
                tables.add(match[match.lastindex].casefold())
        for name in re.findall(r"""\bReadTable\s*\(\s*["']([^"']+)["']""", row):
            tables.add(name.casefold())
    return bool(tables) and not claimed.issubset(tables)


def unsupported_detail(claim):
    """Use only the specific claim and its own citations, never a sample name or grade."""
    if claim["kind"] not in {"behavior", "observation"}:
        return None
    text = claim["text"]
    rows = [line.strip() for ref in claim["evidence"] for line in ref["quote"].splitlines()
            if line.strip() and not line.lstrip().startswith(("#", "//", "/*", "*", "--"))]
    if table_mismatch(text, rows):
        return "unverified_sql_table"
    directory = DIRECTORY_CLAIM.search(text)
    if (directory and not re.search(r"\b(?:not|unclear|unknown|whether)\b", text[:directory.start()], re.I)
            and not any(DIRECTORY_SOURCE.search(row) for row in rows)):
        return "unverified_current_directory"
    message = MESSAGE_CLAIM.search(text)
    if message:
        method, number = message.groups()
        call = rf'\b{re.escape(method)}\s*\(\s*"{number}"\s*,\s*(?:string|String)\.Format\s*\('
        if any(re.search(call, row) for row in rows):
            return "unverified_message_role"
    output = OUTPUT_CLAIM.search(text)
    if output:
        member = re.escape(output[1])
        sink = rf"\bConsole\.Write(?:Line)?\s*\([^;]*\b{member}\b"
        if not any(re.search(sink, row) for row in rows):
            return "unverified_output_source"
    return None
