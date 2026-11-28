"""Recheck bounded constructor excerpts from an archived observation, without opening a sample."""
import json
import sys

from tree_sitter import Language, Parser
import tree_sitter_c_sharp

from .syntax_context import walk
from .table_access import literal_origin


def check(excerpts):
    if not isinstance(excerpts, list) or len(excerpts) > 100:
        raise ValueError("Invalid constructor count")
    result = []
    parser = Parser(Language(tree_sitter_c_sharp.language()))
    for excerpt in excerpts:
        if not isinstance(excerpt, str) or len(excerpt) > 4800:
            raise ValueError("Invalid constructor excerpt")
        root = parser.parse(excerpt.encode()).root_node
        nodes = [n for n in walk(root) if n.type == "object_creation_expression"]
        origin = None
        if not root.has_error and len(nodes) == 1:
            typename = nodes[0].child_by_field_name("type")
            if typename and typename.text.lower() in {b"sqlite", b"sqlitehandler"}:
                origin = literal_origin(nodes[0])
        result.append(origin)
    return result


if __name__ == "__main__":
    print(json.dumps(check(json.loads(sys.stdin.buffer.read(512001)))))
