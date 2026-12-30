import unittest
from io import BytesIO
from importlib.util import find_spec
from pypdf import PdfWriter
from fastapi import HTTPException
from app.documents import extract, LIMIT


class Files(unittest.TestCase):
    def test_txt(self):
        self.assertEqual(extract("a.TXT", b" hello\n world ").sections[0].text, "hello world")

    def test_invalid(self):
        for name, data in [("a.pdf", b"hi"), ("a.txt", b"\0"), ("a.docx", b"x"),
                           ("a.txt", b" "), ("a.exe", b"text"), ("a.txt", b"x"*(LIMIT+1))]:
            with self.assertRaises(HTTPException):
                extract(name, data)

    def test_pages(self):
        writer = PdfWriter()
        for _ in range(51):
            writer.add_blank_page(100, 100)
        buf = BytesIO()
        writer.write(buf)
        with self.assertRaisesRegex(HTTPException, "50 pages"):
            extract("many.pdf", buf.getvalue())

    @unittest.skipUnless(find_spec("docx"), "python-docx unavailable")
    def test_word(self):
        import docx
        doc = docx.Document()
        doc.add_table(1, 1).cell(0, 0).text = "Willow"
        buf = BytesIO()
        doc.save(buf)
        self.assertEqual(extract("a.docx", buf.getvalue()).sections[0].text, "Willow")
