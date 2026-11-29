"""Read CIL from the specific signed Windows control inside the lab guest."""
from hashlib import sha256
from pathlib import Path
import json
import re

import dnfile
import pefile
from dncil.cil.body.reader import read_method_body_from_bytes
from dncil.clr.token import StringToken, Token


FILE = Path("/opt/stealer-lab/samples/clean_ms_aspnet_regbrowsers.bin")
DIGEST = "a40dbc0d0d134a0095142008ad8d28d77b6491a14a737ed4d1baa856db4fdae8"
METHODS = {"Main", "SetThreadUICulture", "ParseArguments", "DumpError",
           "DisplayWordWrappedString", "get_Brand_text", "get_Header_text"}


def qualified_type(row):
    return ".".join(filter(None, (str(row.TypeNamespace), str(row.TypeName))))


def operand(pe, value, owners):
    if isinstance(value, StringToken):
        return str(pe.net.user_strings.get(value.rid).value)
    if isinstance(value, Token):
        row = pe.net.mdtables.tables[value.table].rows[value.rid - 1]
        if hasattr(row, "TypeName"):
            return qualified_type(row)
        if hasattr(row, "Class"):
            owner = qualified_type(row.Class.row)
        else:
            owner = owners.get(id(row), "")
        return owner + "::" + str(row.Name)
    if value is None or isinstance(value, (int, str, list)):
        return value
    return value.index


def collect():
    routes = Path("/proc/net/route").read_text().splitlines()[1:]
    if any(row.split()[1] == "00000000" for row in routes):
        raise ValueError("The guest has a default route")
    data = FILE.read_bytes()
    digest = sha256(data).hexdigest()
    if FILE.is_symlink() or len(data) != 38968 or digest != DIGEST:
        raise ValueError("Windows control differs from its registered reference")
    pe = dnfile.dnPE(data=data)
    owners = {}
    for typ in pe.net.mdtables.TypeDef.rows:
        for entry in [*typ.MethodList, *typ.FieldList]:
            owners[id(entry.row)] = qualified_type(typ)
    result = []
    for rid, method in enumerate(pe.net.mdtables.MethodDef.rows, 1):
        if str(method.Name) not in METHODS or not method.Rva:
            continue
        body = read_method_body_from_bytes(pe.get_data(method.Rva))
        code = []
        for ins in body.instructions:
            value = operand(pe, ins.operand, owners)
            if ins.mnemonic.startswith(("br", "bne.", "beq", "leave", "blt", "bge", "bgt", "ble")) and isinstance(value, int):
                value -= body.header_size
            item = {"offset": ins.offset - body.header_size, "op": ins.mnemonic, "arg": value}
            if isinstance(ins.operand, Token) and not isinstance(ins.operand, StringToken):
                target = pe.net.mdtables.tables[ins.operand.table].rows[ins.operand.rid - 1]
                if hasattr(target, "Signature"):
                    item["signature"] = target.Signature.value.hex()
            code.append(item)
        result.append({"method": str(method.Name), "owner": owners[id(method)], "token": 0x06000000 + rid,
                       "rva": method.Rva, "header_size": body.header_size, "code": code})
    resources = []
    for resource in pe.net.resources:
        entries = getattr(resource.data, "entries", ())
        brand = [e.value for e in entries if e.name == "Brand_text"]
        resources.append({"name": str(resource.name), "entries": len(entries),
                          "brand": [{"value_sha256": sha256(v.encode("utf-8")).hexdigest(),
                                     "format_slots": re.findall(r"(?<!\{)\{(\d+)\}(?!\})", v)} for v in brand]})
    return {"sha256": digest, "size_bytes": len(data), "default_routes": 0,
            "pefile": pefile.__version__, "methods": result, "resources": resources}


if __name__ == "__main__":
    print(json.dumps(collect()))
