"""Exercise the public CLI with temporary copies of the example."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from sdf_drive_check import main


EXAMPLE = Path(__file__).parent / "examples" / "rover.sdf"


class DriveTests(unittest.TestCase):
    def setUp(self):
        self.model = ET.parse(EXAMPLE).getroot().find("model")
        self.drive = self.model.find("plugin")

    def check(self, xml=None):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "model.sdf"
            if xml is None:
                xml = ET.tostring(self.model, encoding="unicode")
            path.write_text(xml, encoding="utf-8")
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main([str(path)])
            return code, out.getvalue() + err.getvalue()

    def test_world_default_and_explicit_topics(self):
        world = ET.Element("world", name="demo")
        world.append(self.model)
        second = ET.parse(EXAMPLE).getroot().find("model")
        second.set("name", "cart")
        ET.SubElement(second.find("plugin"), "topic").text = " /cart/drive "
        world.append(second)
        self.assertEqual(self.check(ET.tostring(world, encoding="unicode")),
                         (0, "[rover] /model/rover/cmd_vel\n[cart] /cart/drive\n"))

    def test_spelling_hint(self):
        self.drive.find("left_joint").text = "left_axel"
        code, message = self.check()
        self.assertEqual(code, 1)
        self.assertIn("did you mean 'left_axle'?", message)

    def test_missing_and_empty(self):
        self.drive.remove(self.drive.find("right_joint"))
        self.drive.find("left_joint").text = " "
        ET.SubElement(self.drive, "topic")
        code, message = self.check()
        self.assertEqual(code, 1)
        for text in ("Missing <right_joint>", "Empty <left_joint>", "Empty <topic>"):
            self.assertIn(text, message)

    def test_multiple_wheels_per_side(self):
        ET.SubElement(self.model, "joint", name="extra")
        ET.SubElement(self.drive, "left_joint").text = "extra"
        self.assertEqual(self.check()[0], 0)
        ET.SubElement(self.drive, "right_joint").text = "extra"
        self.assertIn("used more than once", self.check()[1])

    def test_bad_dimensions(self):
        for field in ("wheel_radius", "wheel_separation"):
            for value in ("0", "-1", "inf", "nan", "ten", ""):
                with self.subTest(field=field, value=value):
                    self.drive.find(field).text = value
                    code, message = self.check()
                    self.assertEqual(code, 1)
                    self.assertIn(f"<{field}> must be", message)
            self.drive.find(field).text = "1.0"

    def test_nested_model_does_not_borrow_parent_joints(self):
        self.model.remove(self.drive)
        child = ET.SubElement(self.model, "model", name="nested")
        child.append(self.drive)
        code, message = self.check()
        self.assertEqual(code, 1)
        self.assertIn("[nested]", message)
        self.assertEqual(message.count("not found"), 2)

    def test_include_is_not_followed(self):
        code, message = self.check("<sdf><world><include/></world></sdf>")
        self.assertEqual(code, 1)
        self.assertIn("not expanded", message)
        self.assertIn("No inline", message)

    def test_invalid_input(self):
        for xml in ("<sdf>", "<robot/>"):
            self.assertEqual(self.check(xml)[0], 2)


if __name__ == "__main__":
    unittest.main()
