import unittest
from io import BytesIO

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.documents import extract


class Pdf(unittest.TestCase):
    def test_original_page_after_blank(self):
        writer = PdfWriter()
        writer.add_blank_page(300, 300)
        page = writer.add_blank_page(300, 300)
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
        })
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 12 Tf 50 100 Td (Synthetic pilot) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(content)
        buf = BytesIO()
        writer.write(buf)
        doc = extract("brief.pdf", buf.getvalue())
        self.assertEqual(doc.sections[0].text, "Synthetic pilot")
        self.assertEqual(doc.sections[0].page, 2)
