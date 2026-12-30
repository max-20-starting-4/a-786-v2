import importlib.machinery, importlib.util, os, tempfile, unittest
from pathlib import Path

root = Path(__file__).resolve().parent.parent
loader = importlib.machinery.SourceFileLoader("t", str(root / "bin/a-786-theme"))
t = importlib.util.module_from_spec(importlib.util.spec_from_loader("t", loader))
loader.exec_module(t)


class Themes(unittest.TestCase):
    def theme(self, **files):
        d = Path(tempfile.mkdtemp())
        for name, text in files.items():
            (d / name.replace("_toml", ".toml")).write_text(text)
        return d

    def check(self, d):
        out = Path(tempfile.mkdtemp())
        t.render(t.palette(d), out)
        for f in out.iterdir():
            self.assertNotIn("{{", f.read_text())
        return t.palette(d)

    def test_built_in(self):
        for d in (root / "themes").iterdir():
            with self.subTest(d.name):
                self.check(d)

    def test_comments_blank_lines_and_named_colours(self):
        c = self.check(self.theme(colors_toml='# hi\n\nbackground="#000000" # x\nforeground = "#ffffff"\n\nred="#ff0000"\n'))
        self.assertEqual(c["color1"], "#ff0000")

    def test_numbered_colours(self):
        c = self.check(self.theme(colors_toml='background="#000000"\nforeground="#eeeeee"\ncolor4="#0000ff"\n'))
        self.assertEqual(c["blue"], "#0000ff")

    def test_alacritty_only(self):
        c = self.check(self.theme(alacritty_toml='[colors.primary]\nbackground="0x101010"\nforeground="#eee"\n'
                                  '[colors.normal]\nred="#aa0000"\n[colors.bright]\nred="#ff0000"\n'))
        self.assertEqual((c["color1"], c["color9"]), ("#aa0000", "#ff0000"))

    def test_hostile_values_never_reach_templates(self):
        c = self.check(self.theme(colors_toml='background="#000000"\nforeground="#ffffff"\naccent="$(rm -rf ~)"\n'))
        self.assertRegex(c["accent"], r"^#[0-9a-f]{6}$")

    def test_broken_theme_is_refused(self):
        with self.assertRaises(t.Fail):
            t.palette(self.theme(colors_toml='accent="#000000"\n'))

    def test_unsafe_names(self):
        for bad in ("..", ".", "", "a/b", "-x", "x y", "$(id)"):
            with self.subTest(bad), self.assertRaises(t.Fail):
                t.valid_name(bad)

    def test_only_colours_and_pictures_are_copied(self):
        src, dst = self.theme(colors_toml="x", run_sh="x", alacritty_toml="x"), Path(tempfile.mkdtemp())
        (src / "backgrounds").mkdir()
        (src / "backgrounds/a.png").write_text("x")
        (src / "backgrounds/b.sh").write_text("x")
        os.symlink("/etc/passwd", src / "backgrounds/c.png")
        os.symlink("/etc/passwd", src / "light.mode")
        t.safe_copy(src, dst)
        got = sorted(str(p.relative_to(dst)) for p in dst.rglob("*") if p.is_file())
        self.assertEqual(got, ["alacritty.toml", "backgrounds/a.png", "colors.toml"])


    def test_palette_json_and_preview_card(self):
        import json, sys
        sys.path.insert(0, str(root / "bin"))
        import a786_preview, a786_ui
        d = root / "themes" / "tokyo-night"
        out = Path(tempfile.mkdtemp())
        t.render(t.palette(d), out)
        pj = out / "palette.json"
        self.assertTrue(pj.is_file())
        data = json.loads(pj.read_text())
        self.assertEqual(data["background"], "#1a1b26")
        css = a786_ui.build_gtk_css(data)
        self.assertIn("a786-popup", css)
        img = a786_preview.render_theme_preview(data)
        self.assertEqual(img.size, (1280, 720))

if __name__ == "__main__":
    unittest.main()
