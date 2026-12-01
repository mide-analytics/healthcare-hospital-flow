"""Validate the generated Tableau workbooks against Tableau's published TWB XSD (github.com/tableau/tableau-document-schemas).
Usage: python3 scripts/bi/validate_tableau.py <path/to/twb_2026.1.0.xsd>"""
import os
import sys
import zipfile
from lxml import etree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import config as CFG  # noqa: E402
STEM = CFG.P["file_stem"]


USER_STUB = b"""<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="http://www.tableausoftware.com/xml/user">
  <xs:attributeGroup name="UserAttributes-AG"><xs:anyAttribute namespace="##targetNamespace" processContents="lax"/></xs:attributeGroup>
</xs:schema>"""
XML_STUB = b"""<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="http://www.w3.org/XML/1998/namespace">
  <xs:attribute name="space" type="xs:string"/><xs:attribute name="lang" type="xs:string"/>
  <xs:attribute name="base" type="xs:string"/><xs:attribute name="id" type="xs:string"/>
</xs:schema>"""


class StubResolver(etree.Resolver):
    def resolve(self, url, pubid, context):
        if url.endswith("user-stub.xsd"):
            return self.resolve_string(USER_STUB, context)
        if url.endswith("xml-stub.xsd"):
            return self.resolve_string(XML_STUB, context)
        return None


def load_schema(xsd_path):
    """The published XSD imports the 'user' and 'xml' namespaces without schemaLocation; point them at small stubs."""
    raw = open(xsd_path, "rb").read()
    raw = raw.replace(b'<xs:import namespace="http://www.tableausoftware.com/xml/user"/>',
                      b'<xs:import namespace="http://www.tableausoftware.com/xml/user" schemaLocation="user-stub.xsd"/>')
    raw = raw.replace(b'<xs:import namespace="http://www.w3.org/XML/1998/namespace"/>',
                      b'<xs:import namespace="http://www.w3.org/XML/1998/namespace" schemaLocation="xml-stub.xsd"/>')
    parser = etree.XMLParser()
    parser.resolvers.add(StubResolver())
    return etree.XMLSchema(etree.fromstring(raw, parser, base_url=xsd_path))


# Elements that the published 2026.x XSD declares but that a workbook stamped with an older document version (the 2024.2-era
# version 18.1 we write) does NOT declare: Tableau validates against the schema of the DECLARED version and refuses to load the
# file (error D2E8DA72: "no declaration found for element 'button'"). The XSD alone cannot catch these, so they are listed here.
LEGACY_FORBIDDEN = {"button": "navigation/button object (needs a newer declared version)",
                    "add-in": "extension / add-in zone", "computed-sort": "2026 name of <sort class='computed'>",
                    "explain-data": "2026-only element", "ManifestByVersion": "2026-only manifest"}


def version_report(doc, xsd_path):
    """Compare the version declared in the workbook with the XSD used; return (is_exact, text, legacy_problems)."""
    declared = doc.get("version")
    base = os.path.basename(xsd_path)           # twb_2026.3.0.xsd  <-> workbook version 26.3
    parts = base.replace("twb_", "").replace(".xsd", "").split(".")
    xsd_ver = f"{int(parts[0]) - 2000}.{parts[1]}" if len(parts) >= 2 and parts[0].isdigit() else "?"
    exact = declared == xsd_ver
    problems = []
    if not exact:
        for el in doc.iter():
            if el.tag in LEGACY_FORBIDDEN:
                problems.append(f"line {el.sourceline}: <{el.tag}> ({LEGACY_FORBIDDEN[el.tag]}) is not declared for workbook version {declared}")
    text = (f"declared workbook version {declared}; schema {base} is version {xsd_ver} -> "
            + ("exact match" if exact else "NO official XSD exists for the declared version, so the check validates a 26.x-stamped copy "
               "and additionally applies the legacy-version denylist"))
    return exact, text, problems


def main(xsd_path):
    schema = load_schema(xsd_path)
    docs = {STEM + ".twb": open(os.path.join(ROOT, "tableau", STEM + ".twb"), "rb").read()}
    with zipfile.ZipFile(os.path.join(ROOT, "tableau", STEM + ".twbx")) as z:
        docs[STEM + ".twbx!/" + STEM + ".twb"] = z.read(STEM + ".twb")
        names = z.namelist()
    bad = 0
    for name, data in docs.items():
        doc = etree.fromstring(data, etree.XMLParser(remove_blank_text=False))
        exact, vtext, vprob = version_report(doc, xsd_path)
        print(f"{name}: {vtext}")
        for pr in vprob[:20]:
            print("  VERSION PROBLEM", pr)
        # The XSD describes the current manifest-based format; validate a copy with the version stamped to the schema's.
        # The workbook is written in the 2024.2-era format (version 18.1), which stores computed sorts as
        # <sort class='computed' .../>; the 2026 schema renamed that element to <computed-sort>. Map it for validation only.
        for el in doc.iter("sort"):
            if el.get("class") == "computed":
                el.tag = "computed-sort"
                del el.attrib["class"]
        doc.set("version", "26.1")
        doc.set("original-version", "26.1")
        for el in doc.findall("document-format-change-manifest"):
            doc.remove(el)
        # <explain-data> is mandatory only in the 2026.x schema; the workbook is written as v18.1 for older Desktop builds.
        if doc.find("explain-data") is None:
            ed = etree.SubElement(doc, "explain-data", {"enabled-for-viewer": "true", "extreme-values-enabled-for-all": "true"})
            etree.SubElement(ed, "explanation-types")
        ok = schema.validate(doc)
        errs = [e for e in schema.error_log]
        print(f"{name}: {'VALID' if ok else 'INVALID'} ({len(errs)} errors)")
        for e in errs[:40]:
            print(f"  line {e.line}: {e.message}")
        bad += 0 if (ok and not vprob) else 1
        if vprob:
            print(f"{name}: INVALID for declared version ({len(vprob)} elements)")
    print("twbx entries:", len(names))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
