"""Keep the course registry ID on the controller side of a single analysis."""
from dataclasses import dataclass
import json
from pathlib import Path

from .demo_samples import CLEAN, MALWARE, SOURCE_CONTROL
from .vm_inputs import KIND


@dataclass(frozen=True)
class SampleBinding:
    sample: str

    @property
    def alias(self):
        alias = "case.py" if self.sample.lower().endswith(".py") else "case.bin"
        return "item" + Path(alias).suffix if self.sample.casefold() == alias else alias

    @property
    def filename_markers(self):
        # Built-in IDs contain descriptive prefixes. A general VM filename can be as short as a.exe.
        stem = Path(self.sample).stem
        if stem.lower().startswith(("clean_", "public_", "ref_", "rich_")):
            return (self.sample, stem)
        return (self.sample,)

    def contains_registry_data(self, value):
        text = json.dumps(value, ensure_ascii=False).casefold()
        return any(term.casefold() in text for term in (*self.filename_markers, CLEAN, MALWARE, SOURCE_CONTROL, KIND))

    def check_request(self, fields):
        for key, value in fields.items():
            if self.contains_registry_data(value):
                raise RuntimeError(f"Registry identifier in {key}; stopped before inference")

    def vm_arguments(self, arguments):
        if arguments.get("sample") != self.alias:
            raise ValueError("Model attempted to change the authorized sample ID")
        return {**arguments, "sample": self.sample}
