import tempfile
import unittest
from pathlib import Path

from motion_audit import LIMIT, audit


class MotionAuditTest(unittest.TestCase):
    def run_audit(self, files, offset=0):
        with tempfile.TemporaryDirectory() as root:
            for name, text in files.items():
                path = Path(root, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            return audit(root, offset)

    def rules(self, files):
        return sorted({f[1] for f in self.run_audit(files)[0]})

    def test_violations(self):
        for rule, name, text in [
            (1, "a.css", ".a { transform: scale(0); }"),
            (1, "a.tsx", "<motion.div initial={{ scale: 0 }} />"),
            (1, "a.html", '<div class="scale-0"></div>'),
            (2, "a.tsx", "<button>Save</button>"),
            (3, "a.tsx", '<input type="password" />'),
            (4, "a.tsx", "const [currentStep, go] = useState(0)"),
            (5, "a.css", ".a { transition: max-height .3s; }"),
            (6, "a.css", ".a { transition: left .3s; }"),
            (6, "a.css", "@keyframes m { from { top: 0 } to { top: 9px } }"),
            (7, "a.js", "root.classList.toggle('dark')"),
            (8, "a.tsx", "<Tooltip>hi</Tooltip>"),
            (9, "a.tsx", "<div onDragEnd={end} />"),
            (10, "a.tsx", "<Carousel />"),
        ]:
            with self.subTest(rule=rule, text=text):
                self.assertIn(rule, self.rules({name: text}))

    def test_fixed_code_is_clean(self):
        self.assertEqual(self.rules({
            "g.css": ":root { interpolate-size: allow-keywords; }\nbutton:active { transform: scale(.97); }\n"
                     ".a { transition: height .2s, border-left-color .2s; transform: scale(0.97); }\n"
                     ".b { left: 0; }\n@keyframes k { from { opacity: 0 } }\n.c { top: 0; }",
            "p.tsx": '<button><input type="password" className="shake" /></button>',
        }), [])

    def test_batches_are_capped_and_dependencies_skipped(self):
        files = {f"c/{i:03}.css": ".a{transform:scale(0)}" for i in range(LIMIT + 5)}
        files["node_modules/x.css"] = ".a{transform:scale(0)}"
        findings, scanned, total = self.run_audit(files)
        self.assertEqual((len(findings), scanned, total), (LIMIT, LIMIT, LIMIT + 5))
        self.assertEqual(self.run_audit(files, offset=LIMIT)[1], 5)


if __name__ == "__main__":
    unittest.main()
