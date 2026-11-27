from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "premium-web-design" / "scripts" / "slop_check.py"
SPEC = importlib.util.spec_from_file_location("slop_check", SCRIPT)
slop_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(slop_check)

SLOPPY_PAGE = """<!doctype html>
<html>
<head>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap" rel="stylesheet">
</head>
<body>
<section class="bg-gradient-to-r from-purple-600 via-fuchsia-500 to-pink-500">
  <div class="absolute -top-20 left-10 h-72 w-72 rounded-full bg-purple-500/30 blur-3xl"></div>
  <h1 class="bg-clip-text text-transparent">Unlock the power of seamless collaboration</h1>
  <p>🚀 Take your workflow to the next level with our cutting-edge, all-in-one platform.</p>
  <a class="bg-indigo-600 hover:scale-105">Get Started</a>
  <a class="text-indigo-600">Learn More</a>
  <p>Trusted by 500+ companies. 10,000+ happy customers. ★★★★★</p>
  <img src="https://via.placeholder.com/600x400" alt="">
  <p>Lorem ipsum dolor sit amet.</p>
</section>
<h2>Features</h2>
<h2>How it works</h2>
<h2>Testimonials</h2>
<h2>Pricing</h2>
<h2>FAQ</h2>
<div class="animate-bounce">↓</div>
</body>
</html>
"""

CLEAN_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="description" content="Packaging design for small coffee roasters in Izmir.">
<meta property="og:image" content="https://example.org/og.png">
<link rel="icon" href="/favicon.svg">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600&family=Geist:wght@400&display=swap" rel="stylesheet">
<style>
:root { --bg: #0a0a0b; --text: #ededeb; }
body { font-family: "Geist", sans-serif; background: var(--bg); color: var(--text); }
.glow { background: radial-gradient(600px circle at 50% 30%, rgb(255 255 255 / .06), transparent 60%); }
h1 { font-family: "Bricolage Grotesque", sans-serif; letter-spacing: -.04em; text-wrap: balance; }
::selection { background: #c8ff3d; }
:focus-visible { outline: 2px solid #c8ff3d; }
.reveal { transition: opacity .7s ease; }
@media (prefers-reduced-motion: reduce) { .reveal { transition: none; } }
</style>
</head>
<body>
<h1>We design packaging for coffee roasters</h1>
<img src="/work/tin-04.jpg" alt="Coffee tin for Kahve Durağı" width="1200" height="800">
<p>Since 2019, 38 roasters in Izmir and Ankara. Arrows → and ticks ✓ are fine.</p>
<a href="/work">See the work</a>
</body>
</html>
"""


def remove_tree(path: Path) -> None:
    def retry(function, target, _info):
        os.chmod(target, stat.S_IWRITE)
        function(target)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry)
    else:
        shutil.rmtree(path, onerror=retry)


class SlopCheckTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="slop-check-test-")).resolve()

    def tearDown(self):
        remove_tree(self.temp)

    def write(self, name: str, content: str) -> Path:
        path = self.temp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
        return path

    def scan(self, *paths: Path) -> dict:
        return slop_check.scan(list(paths) or [self.temp])

    def rules(self, report: dict) -> set[str]:
        return {finding["rule"] for finding in report["findings"]}

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=str(self.temp),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )


class DetectionTests(SlopCheckTestCase):
    def test_sloppy_page_hits_the_usual_tells(self):
        self.write("index.html", SLOPPY_PAGE)
        report = self.scan()
        expected = {
            "ai-gradient", "gradient-text", "blur-blob", "emoji", "cliche", "fake-proof", "placeholder",
            "template-sections", "cta-pair", "default-fonts", "decor-animation",
        }
        self.assertTrue(expected <= self.rules(report), self.rules(report))
        self.assertGreaterEqual(report["score"], 60)

    def test_clean_page_scores_zero_with_full_craft(self):
        self.write("index.html", CLEAN_PAGE)
        report = self.scan()
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["score"], 0)
        self.assertTrue(all(item["ok"] for item in report["craft"]), report["craft"])
        self.assertEqual(len(report["craft"]), len(slop_check.CRAFT_CHECKS))

    def test_gradient_colors_are_judged_by_hue(self):
        self.write("blue.css", ".hero { background: linear-gradient(90deg, #0ea5e9, #22d3ee); }\n")
        self.assertNotIn("ai-gradient", self.rules(self.scan()))
        self.write("purple.css", ".hero { background: linear-gradient(135deg, #8b5cf6, #0a0a0a); }\n")
        self.write("named.css", ".cta { background: radial-gradient(circle, violet, transparent); }\n")
        self.write("rgb.css", ".glow { background: radial-gradient(rgba(124, 58, 237, .3), transparent); }\n")
        self.write("arbitrary.html", '<div class="bg-gradient-to-r from-[#7c3aed] to-black"></div>\n')
        hits = next(item for item in self.scan()["findings"] if item["rule"] == "ai-gradient")["hits"]
        self.assertEqual(
            sorted(Path(hit["path"]).name for hit in hits),
            ["arbitrary.html", "named.css", "purple.css", "rgb.css"],
        )

    def test_turkish_cliches_are_detected(self):
        self.write("tr.html", "<p>Geleceği şekillendiren yenilikçi çözümler.</p>\n<p>İşinizi bir üst seviyeye taşıyın.</p>\n")
        hits = next(item for item in self.scan()["findings"] if item["rule"] == "cliche")["hits"]
        phrases = [hit["excerpt"].lower() for hit in hits]
        self.assertIn("geleceği şekillendiren", phrases)
        self.assertIn("yenilikçi çözümler", phrases)
        self.assertIn("bir üst seviyeye", phrases)

    def test_cliches_need_word_boundaries(self):
        self.write("ok.html", "<p>Whether you're a designer or not. Our seamlessly synced notes.</p>\n<p>The leveling system.</p>\n")
        phrases = [hit["excerpt"].lower() for item in self.scan()["findings"] if item["rule"] == "cliche" for hit in item["hits"]]
        self.assertEqual(sorted(phrases), ["seamlessly", "whether you're a"])

    def test_template_sections_need_three_headings(self):
        self.write("two.html", "<h2>Features</h2><h2>Pricing</h2>\n")
        self.assertNotIn("template-sections", self.rules(self.scan()))
        self.write("three.jsx", 'export const A = () => <h2 className="title">Sıkça Sorulan Sorular</h2>;\n')
        finding = next(item for item in self.scan()["findings"] if item["rule"] == "template-sections")
        self.assertIn("sıkça sorulan sorular", finding["hits"][0]["excerpt"])

    def test_aggregate_rules_use_thresholds(self):
        cards = "\n".join('<div class="rounded-2xl shadow-xl backdrop-blur-md text-center hover:scale-105"></div>' for _ in range(8))
        self.write("cards.html", cards)
        found = self.rules(self.scan())
        self.assertTrue({"soft-cards", "glass-overload", "hover-lift"} <= found, found)
        self.assertNotIn("centered-everything", found)
        self.write("more.html", "\n".join('<p class="text-center">x</p>' for _ in range(4)))
        self.assertIn("centered-everything", self.rules(self.scan()))

    def test_default_accent_threshold(self):
        self.write("a.html", "\n".join('<a class="bg-indigo-600 text-blue-500">x</a>' for _ in range(3)))
        self.assertNotIn("default-accent", self.rules(self.scan()))
        self.write("b.html", "\n".join('<a class="ring-violet-600">x</a>' for _ in range(2)))
        self.assertIn("default-accent", self.rules(self.scan()))

    def test_emoji_rules_skip_stylesheets_and_ui_symbols(self):
        self.write("style.css", '.a::before { content: "✨"; }\n')
        self.write("ui.html", "<p>Next → close ✕ done ✓ © 2026 · menu</p>\n")
        self.assertNotIn("emoji", self.rules(self.scan()))
        self.write("data.ts", 'export const items = [{ icon: "⚡", title: "Fast" }, { icon: "✨", title: "Magic" }];\n')
        hits = next(item for item in self.scan()["findings"] if item["rule"] == "emoji")["hits"]
        self.assertEqual(hits[0]["excerpt"], "⚡✨")

    def test_blur_blobs_ignore_backdrop_filters(self):
        self.write("nav.css", ".nav { backdrop-filter: blur(80px); }\n.soft { filter: blur(8px); }\n")
        self.assertNotIn("blur-blob", self.rules(self.scan()))
        self.write("blob.css", ".blob { filter: blur(120px); }\n.big { filter: blur(5rem); }\n")
        hits = next(item for item in self.scan()["findings"] if item["rule"] == "blur-blob")["hits"]
        self.assertEqual(len(hits), 2)

    def test_tinted_glows_are_flagged(self):
        self.write("neutral.css", ".a { background: radial-gradient(circle at 50% 0, rgb(255 255 255 / .06), transparent); }\n"
                   ".b { box-shadow: 0 0 0 3px rgb(255 181 71 / .4); }\n.c { box-shadow: 0 12px 40px rgba(0, 0, 0, .5); }\n")
        self.assertNotIn("glow", self.rules(self.scan()))
        self.write("tinted.css", ".hero { background: radial-gradient(900px 600px at 80% -10%, rgb(255 181 71 / .08), transparent 62%); }\n"
                   ".card { box-shadow: 0 0 24px rgba(16, 185, 129, .45); }\n"
                   ".halo { background: radial-gradient(circle, color-mix(in oklab, var(--accent) 30%, transparent), transparent); }\n")
        self.write("purple.css", ".p { background: radial-gradient(circle, #8b5cf6, transparent); }\n")
        report = self.scan()
        hits = next(item for item in report["findings"] if item["rule"] == "glow")["hits"]
        self.assertEqual([Path(hit["path"]).name for hit in hits], ["tinted.css"] * 3)
        self.assertIn("ai-gradient", self.rules(report))

    def test_dot_logos_are_flagged(self):
        self.write("ok.css", ".avatar { width: 48px; height: 48px; border-radius: 50%; box-shadow: 0 0 0 2px #fff; }\n")
        self.write("ok.html", '<a class="logo" href="/"><svg viewBox="0 0 120 32" width="120"></svg></a>\n')
        self.assertNotIn("glow-dot", self.rules(self.scan()))
        self.write("dot.css", ".mark i {\n  width: 8px;\n  height: 8px;\n  border-radius: 50%;\n  box-shadow: 0 0 0 4px rgb(255 181 71 / .14);\n}\n")
        self.write("logo.html", '<a class="mark" href="#"><i></i>liman</a>\n')
        self.write("live.jsx", 'export const Live = () => <span className="size-2 rounded-full bg-emerald-400 animate-pulse" />;\n')
        hits = next(item for item in self.scan()["findings"] if item["rule"] == "glow-dot")["hits"]
        self.assertEqual(sorted(Path(hit["path"]).name for hit in hits), ["dot.css", "live.jsx", "logo.html"])

    def test_particle_dust_is_flagged(self):
        self.write("scene.js", 'const gl = canvas.getContext("webgl2");\nrequestAnimationFrame(draw);\n')
        self.assertNotIn("particles", self.rules(self.scan()))
        self.write("dust.js", 'const context = canvas.getContext("2d");\n'
                   "const points = Array.from({ length: 140 }, () => ({ x: Math.random() * width }));\n"
                   "const frame = () => { points.forEach((p) => context.fillRect(p.x, p.y, 1, 1)); requestAnimationFrame(frame); };\n")
        self.write("lib.ts", 'import { loadFull } from "tsparticles";\n')
        hits = next(item for item in self.scan()["findings"] if item["rule"] == "particles")["hits"]
        self.assertEqual(sorted((Path(hit["path"]).name, hit["line"]) for hit in hits), [("dust.js", 1), ("lib.ts", 1)])

    def test_pages_need_a_visual_subject(self):
        grain = "<style>body::after { background-image: url(\"data:image/svg+xml,%3Csvg filter='url(%23n)'%3E\"); }</style>\n"
        icon = '<svg viewBox="0 0 24 24" width="16" height="16"><path d="M5 12h14"/></svg>\n'
        cases = {
            "text": ("<body><h1>Hello</h1></body>\n", True),
            "grain": (f"<body>{grain}<h1>Hello</h1></body>\n", True),
            "icon": (f"<body><h1>Hello</h1>{icon}</body>\n", True),
            "photo": ('<body><h1>Hello</h1><img src="harbor.jpg" alt="Harbor"></body>\n', False),
            "artwork": ('<body><svg viewBox="0 0 1200 800"><path d="M0 0L10 10"/></svg></body>\n', False),
            "cover": ("<body><section class=\"hero\"></section><style>.hero { background: url('/img/kordon.jpg') center / cover; }</style></body>\n", False),
            "sketch": ("<body><canvas></canvas></body>\n", False),
        }
        for name, (content, flagged) in cases.items():
            page = self.write(f"{name}/index.html", content)
            with self.subTest(name):
                self.assertEqual("no-visual" in self.rules(self.scan(page)), flagged)
        component = self.write("component/Button.jsx", "export const Button = () => <button>Send</button>;\n")
        self.assertNotIn("no-visual", self.rules(self.scan(component)))

    def test_slop_ignore_skips_a_line(self):
        self.write("index.html", '<p>Lorem ipsum dolor sit amet</p> <span hidden>slop-ignore</span>\n<h1 class="bg-clip-text">x</h1>\n')
        found = self.rules(self.scan())
        self.assertNotIn("placeholder", found)
        self.assertIn("gradient-text", found)


class FontTests(SlopCheckTestCase):
    def test_only_default_fonts_are_flagged(self):
        self.write("layout.tsx", 'import { Inter } from "next/font/google";\nexport const font = Inter({ subsets: ["latin"] });\n')
        self.write("site.css", "body { font-family: var(--font-inter), sans-serif; }\n")
        finding = next(item for item in self.scan()["findings"] if item["rule"] == "default-fonts")
        self.assertEqual(finding["hits"][0]["excerpt"], "fonts: inter")

    def test_display_face_passes(self):
        self.write("layout.tsx", 'import { Inter, Instrument_Serif } from "next/font/google";\n')
        self.assertNotIn("default-fonts", self.rules(self.scan()))

    def test_font_variables_and_inline_styles_count(self):
        self.write("site.css", ':root { --font-size: 16px; --font-weight: 600; --font-display: "Clash Display", sans-serif; }\nbody { font-family: var(--font-display); }\n')
        self.assertNotIn("default-fonts", self.rules(self.scan()))
        other = self.temp / "other"
        self.write("other/site.css", ":root { --font-size: 16px; }\nbody { font-family: Roboto, Arial, sans-serif; }\n")
        self.assertIn("default-fonts", self.rules(slop_check.scan([other])))
        inline = self.temp / "inline"
        self.write("inline/App.jsx", 'const style = { fontFamily: "Satoshi, sans-serif" };\n')
        self.write("inline/index.html", "<div></div>\n")
        self.assertNotIn("default-fonts", self.rules(slop_check.scan([inline])))

    def test_missing_font_only_flagged_for_style_sources(self):
        script = self.write("logic/app.js", "export const add = (a, b) => a + b;\n")
        self.assertNotIn("default-fonts", self.rules(self.scan(script)))
        page = self.write("page/index.html", "<p>hello</p>\n")
        finding = next(item for item in self.scan(page)["findings"] if item["rule"] == "default-fonts")
        self.assertEqual(finding["hits"][0]["excerpt"], "no font-family declared")


class CraftAndFilesTests(SlopCheckTestCase):
    def test_reduced_motion_is_required_only_with_motion(self):
        self.write("still.css", "body { color: #eee; }\n")
        craft = {item["check"]: item["ok"] for item in self.scan()["craft"]}
        self.assertTrue(craft["reduced-motion"])
        self.write("moving.css", ".a { transition: opacity .3s; }\n")
        craft = {item["check"]: item["ok"] for item in self.scan()["craft"]}
        self.assertFalse(craft["reduced-motion"])

    def test_head_checks_only_apply_to_pages_with_a_head(self):
        self.write("component.jsx", "export default () => <main>hi</main>;\n")
        checks = {item["check"] for item in self.scan()["craft"]}
        self.assertFalse({"lang", "meta-description", "og-image", "favicon"} & checks)
        self.write("index.html", "<html><head><title>x</title></head><body></body></html>\n")
        craft = {item["check"]: item["ok"] for item in self.scan()["craft"]}
        self.assertFalse(craft["lang"])
        self.assertFalse(craft["og-image"])

    def test_skips_dependencies_hidden_folders_and_minified_files(self):
        self.write("node_modules/lib/index.html", SLOPPY_PAGE)
        self.write(".next/static/page.html", SLOPPY_PAGE)
        self.write("dist/app.min.js", "lorem ipsum")
        self.write("assets/vendor.min.css", ".a{background:linear-gradient(#8b5cf6,#ec4899)}")
        self.write("assets/bundle.js", "var a=1;" * 5000)
        self.write("src/index.html", CLEAN_PAGE)
        report = self.scan()
        self.assertEqual(report["files"], 1)
        self.assertEqual(report["score"], 0)

    def test_score_is_capped(self):
        lines = "\n".join(f"<p>Lorem ipsum {index} 🚀 unlock the power ★★★★★</p>" for index in range(40))
        self.write("index.html", lines)
        report = self.scan()
        self.assertLessEqual(report["score"], 100)
        placeholder = next(item for item in report["findings"] if item["rule"] == "placeholder")
        self.assertEqual(placeholder["points"], slop_check.RULES["placeholder"][1])


class CommandLineTests(SlopCheckTestCase):
    def test_exit_codes_and_text_output(self):
        self.write("clean/index.html", CLEAN_PAGE)
        self.write("sloppy/index.html", SLOPPY_PAGE)
        clean = self.run_cli("clean")
        self.assertEqual(clean.returncode, 0, clean.stderr)
        self.assertIn("slop score: 0/100 (limit 20) - clean", clean.stdout)
        self.assertIn("no slop patterns found", clean.stdout)
        sloppy = self.run_cli("sloppy")
        self.assertEqual(sloppy.returncode, 1)
        self.assertIn("needs work", sloppy.stdout)
        self.assertIn("ai-gradient", sloppy.stdout)
        self.assertIn(os.path.join("sloppy", "index.html") + ":", sloppy.stdout)
        self.assertEqual(self.run_cli("sloppy", "--limit", "100").returncode, 0)

    def test_json_output(self):
        self.write("index.html", SLOPPY_PAGE)
        result = self.run_cli("--json")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertFalse(report["passed"])
        self.assertEqual(report["limit"], 20)
        self.assertTrue(all({"rule", "points", "hits", "advice"} <= set(item) for item in report["findings"]))

    def test_show_limits_hits(self):
        self.write("index.html", "\n".join(f"<p>Lorem ipsum {index}</p>" for index in range(4)))
        output = self.run_cli("--show", "1").stdout
        self.assertIn("... 3 more", output)

    def test_errors(self):
        missing = self.run_cli("does-not-exist")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("path not found", missing.stderr)
        self.write("notes.txt", "hello")
        empty = self.run_cli(".")
        self.assertEqual(empty.returncode, 2)
        self.assertIn("no files to scan", empty.stderr)


if __name__ == "__main__":
    unittest.main()
