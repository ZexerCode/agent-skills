from __future__ import annotations

import argparse
import colorsys
import json
import os
import re
import sys
from pathlib import Path

SCAN_EXTENSIONS = {
    ".html", ".htm", ".css", ".scss", ".sass", ".less", ".js", ".jsx", ".mjs", ".cjs",
    ".ts", ".tsx", ".vue", ".svelte", ".astro", ".mdx",
}
STYLE_EXTENSIONS = {".css", ".scss", ".sass", ".less"}
FONT_SOURCE_EXTENSIONS = STYLE_EXTENSIONS | {".html", ".htm", ".vue", ".svelte", ".astro"}
SKIP_DIRS = {"node_modules", "dist", "build", "out", "coverage", "vendor", "__pycache__", "bower_components"}
MAX_BYTES = 1_000_000
IGNORE_MARK = "slop-ignore"
DEFAULT_LIMIT = 20
DEFAULT_SHOWN = 5

RULES = {
    "ai-gradient": (8, 24, "Purple or pink gradient",
                    "Purple, violet and pink gradients are the default AI look. Commit to one brand hue, "
                    "a flat surface, or light and texture instead."),
    "gradient-text": (5, 10, "Gradient-filled text",
                      "Gradient text reads as template work. Let size, weight and tracking create emphasis."),
    "emoji": (2, 10, "Emoji as decoration",
              "Emoji used as icons or bullets cheapen the page. Use one icon set, numerals, or nothing."),
    "cliche": (3, 15, "Cliché copy",
               "Say what the product or person actually does, with specifics. Stock phrases are the clearest AI tell."),
    "fake-proof": (4, 12, "Filler social proof",
                   "Round invented numbers and star rows erode trust. Show real figures with context or leave them out."),
    "placeholder": (6, 12, "Placeholder content",
                    "Replace lorem ipsum, placeholder images and John Doe with real content."),
    "blur-blob": (4, 8, "Blurred color blobs",
                  "Floating blurred blobs are the stock AI background. Use grain, a real photo, render or shader."),
    "glow": (5, 10, "Tinted glow",
             "Accent-colored radial glows and neon shadows are the dark-mode AI default. Keep the base flat "
             "and let light come from a photo, a render or a shader."),
    "glow-dot": (6, 6, "Dot logo or glowing dot",
                 "A colored dot with a halo next to the brand name is the stock AI logo. Use a wordmark with "
                 "character: a distinctive face, custom lettering or a drawn mark."),
    "particles": (6, 6, "Particle dust",
                  "Random drifting dots or stars are filler, not atmosphere. Show a real visual subject, or a "
                  "shader or scene with a specific form."),
    "no-visual": (8, 8, "No visual subject",
                  "The page has no image, video, SVG artwork or 3D scene. Premium sites show one real thing: "
                  "a photo, a render, the product, a crafted wordmark or live data."),
    "decor-animation": (2, 6, "Bounce, ping or pulse decoration",
                        "Looping attention animations feel cheap. Animate on entry or interaction, once, with intent."),
    "template-sections": (6, 6, "Template section stack",
                          "Features, How it works, Testimonials, Pricing and FAQ in a row is the default landing page. "
                          "Order the page by the story of this product or person."),
    "soft-cards": (4, 4, "Same soft card everywhere",
                   "Every surface as a large-radius card with a big shadow flattens hierarchy. "
                   "Use one radius language, hairlines and spacing."),
    "hover-lift": (3, 3, "Hover scale or lift on everything",
                   "Scaling or lifting every card on hover is noise. Keep motion for what matters."),
    "glass-overload": (3, 3, "Glass everywhere",
                       "Backdrop blur on most surfaces turns into mush. Keep glass for one floating layer."),
    "centered-everything": (2, 2, "Everything centered",
                            "Centering every block removes tension. Use a grid, left alignment and asymmetry."),
    "default-accent": (3, 3, "Default indigo or blue accent",
                       "Indigo, blue or violet 500 to 700 as the main accent is the SaaS default. "
                       "Pick a color that belongs to the brand."),
    "cta-pair": (3, 3, "Get Started next to Learn More",
                 "This button pair is boilerplate. Name the real next action."),
    "default-fonts": (3, 3, "No deliberate typeface",
                      "Only default fonts, or none chosen at all. Pick a display face and tune its tracking and scale."),
}

CRAFT_CHECKS = {
    "reduced-motion": ("reduced motion", "Add a prefers-reduced-motion fallback for animations and transitions."),
    "focus-visible": ("focus styles", "Style :focus-visible so keyboard users can see where they are."),
    "selection": ("selection color", "Set ::selection to match the palette."),
    "text-wrap": ("balanced headings", "Use text-wrap: balance on headings and pretty on paragraphs."),
    "tracking": ("display tracking", "Tighten letter-spacing on large display type, around -0.02em to -0.05em."),
    "lang": ("html lang", "Set the lang attribute on <html>."),
    "meta-description": ("meta description", "Add a meta description."),
    "og-image": ("share image", "Add an og:image so shared links look designed."),
    "favicon": ("favicon", "Add a favicon."),
}
HEAD_CHECKS = ("lang", "meta-description", "og-image", "favicon")

TW_PURPLE = re.compile(r"\b(?:from|via|to)-(?:purple|violet|indigo|fuchsia|pink)-\d{2,3}\b")
TW_ARBITRARY_STOP = re.compile(r"\b(?:from|via|to)-\[(#[0-9a-fA-F]{3,8})\]")
CSS_GRADIENT = re.compile(r"(?:linear|radial|conic)-gradient\(([^;{}]*)", re.I)
HEX_COLOR = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
RGB_COLOR = re.compile(r"rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})")
NAMED_PURPLE = re.compile(
    r"\b(?:purple|violet|indigo|fuchsia|magenta|orchid|plum|mediumpurple|blueviolet|darkviolet|hotpink|deeppink)\b",
    re.I,
)
GRADIENT_TEXT = re.compile(r"\bbg-clip-text\b|background-clip\s*:\s*text", re.I)
EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF⭐⭕☀-☄☇-⛿✀-✒✙-➓]"
)
CLICHES = [
    r"unlock(?:ing)? (?:the |your )?(?:full )?(?:power|potential)",
    r"unleash(?:es|ing)?",
    r"elevate your",
    r"supercharg(?:e|es|ed|ing)",
    r"revolutioni[sz](?:e|es|ing)",
    r"seamless(?:ly)?",
    r"cutting[- ]edge",
    r"game[- ]chang(?:er|ing)",
    r"(?:to )?the next level",
    r"in today'?s (?:fast[- ]paced|digital|modern) (?:world|landscape|age)",
    r"harness(?:ing)? the power",
    r"empower(?:s|ing)? (?:you|your|teams|businesses|creators|developers)",
    r"transform(?:s|ing)? (?:the way|your)",
    r"all[- ]in[- ]one (?:platform|solution|tool)",
    r"(?:built|designed) for the future",
    r"the future of [\w-]+ is here",
    r"say goodbye to",
    r"effortless(?:ly)?",
    r"world[- ]class",
    r"state[- ]of[- ]the[- ]art",
    r"reimagin(?:e|ed|ing)",
    r"(?:innovative|scalable|robust|tailored) solutions?",
    r"like never before",
    r"at your fingertips",
    r"streamline your",
    r"boost your productivity",
    r"look no further",
    r"whether you'?re an?",
    r"geleceği (?:şekillendir|inşa)\w*",
    r"yenilikçi çözüm\w*",
    r"sınırları zorla\w*",
    r"dijital dönüşüm\w*",
    r"bir (?:üst|sonraki) seviyeye",
    r"kusursuz (?:bir )?deneyim\w*",
    r"hayalinizdeki",
    r"işinizi büyüt\w*",
    r"potansiyel\w* ortaya çıkar\w*",
    r"uçtan uca çözüm\w*",
    r"son teknoloji",
    r"fark yaratan",
    r"sektörün lideri",
]
CLICHE = re.compile(r"(?<![\w-])(?:" + "|".join(CLICHES) + r")(?![\w-])", re.I)
FAKE_PROOF = re.compile(
    r"\b\d{1,3}(?:[.,]\d{3})*\s*k?\+?\s*(?:happy|satisfied|active|loyal)\s+(?:customers|clients|users)\b"
    r"|\b(?:trusted|loved|used)\s+by\s+(?:over\s+|more\s+than\s+)?\d[\d,.]*\s*k?\+?\s*"
    r"(?:companies|teams|businesses|developers|users|customers|brands)\b"
    r"|\b99[.,]9+\s*%"
    r"|★{4,}|⭐{3,}"
    r"|\b(?:mutlu|memnun)\s+müşteri",
    re.I,
)
PLACEHOLDER = re.compile(
    r"lorem ipsum|dolor sit amet|via\.placeholder\.com|placehold\.(?:co|it)\b|picsum\.photos"
    r"|source\.unsplash\.com|placekitten\.com|\b(?:john|jane) doe\b|example@example\.com",
    re.I,
)
TW_BLOB = re.compile(r"\bblur-(?:2xl|3xl|\[\d{2,3}px\])")
CSS_BLUR = re.compile(r"(?<![\w-])filter\s*:\s*blur\(\s*(\d+(?:\.\d+)?)(px|rem)", re.I)
RADIAL_GRADIENT = re.compile(r"radial-gradient\(([^;{}]*)", re.I)
ACCENT_VARIABLE = re.compile(r"var\(\s*--(?:accent|brand|primary|glow|highlight)[\w-]*", re.I)
GLOW_SHADOW = re.compile(
    r"(?:box-shadow|text-shadow)\s*:\s*(?:inset\s+)?0(?:px)?\s+0(?:px)?\s+(\d+(?:\.\d+)?)px\s*(?:\d+(?:\.\d+)?px\s*)?"
    r"((?:\([^()]*\)|[^,;{}()])*)"
    r"|drop-shadow\(\s*0(?:px)?\s+0(?:px)?\s+(\d+(?:\.\d+)?)px\s*([^)]*)\)"
    r"|\bshadow-\[0_0_(\d+)px_([^\]\s]+)\]",
    re.I,
)
CSS_BLOCK = re.compile(r"\{([^{}]*)\}")
ROUND = re.compile(r"border-radius\s*:\s*(?:50%|100%|9{3,4}px)", re.I)
SMALL_SIZE = re.compile(r"(?<![\w-])(?:width|inline-size|height|block-size)\s*:\s*(?:[1-9]|1[0-4])px", re.I)
HALO = re.compile(r"box-shadow\s*:\s*0(?:px)?\s+0(?:px)?\s", re.I)
TW_DOT = re.compile(
    r"(?=[^\"'`]*\brounded-full\b)(?=[^\"'`]*\b(?:size|w|h)-(?:1|1\.5|2|2\.5|3)\b)"
    r"(?=[^\"'`]*(?:\bshadow-\[0_0|\banimate-(?:ping|pulse)\b))"
)
LOGO_DOT = re.compile(
    r"<(?:a|div|span|header)\b[^>]*class(?:Name)?\s*=\s*[\"'][^\"']*\b(?:logo|brand|mark|wordmark)\b[^\"']*[\"'][^>]*>"
    r"\s*<(i|span|b|em|div)\b(?:[^>]*\bclass(?:Name)?\s*=\s*[\"'][^\"']*\b(?:dot|pulse|orb|blip)\b[^\"']*[\"'])?[^>]*>\s*</\1>",
    re.I,
)
PARTICLE_LIBRARY = re.compile(
    r"tsparticles|particles\.js|particlesJS|react-particles"
    r"|class(?:Name)?\s*=\s*[\"'][^\"']*\b(?:particles|particle-field|starfield)\b",
    re.I,
)
CANVAS_2D = re.compile(r"getContext\(\s*[\"'`]2d[\"'`]", re.I)
CANVAS_DRAW = re.compile(r"\.(?:arc|fillRect)\(")
VISUAL_EVIDENCE = re.compile(
    r"<(?:img|picture|video|model-viewer|iframe|Image|Canvas|Spline)\b"
    r"|background(?:-image)?\s*:[^;{}]*url\((?!\s*[\"']?data:)"
    r"|bg-\[url\((?!\s*[\"']?data:)"
    r"|getContext\(\s*[\"'`](?:webgl2?|experimental-webgl)"
    r"|from\s+[\"'](?:three|@react-three/fiber|@splinetool/[\w-]+|ogl|pixi\.js)[\"']"
    r"|\bTHREE\.|lottie",
)
SVG_TAG = re.compile(r"<svg\b[^>]*>", re.I)
SVG_ICON = re.compile(
    r"viewBox\s*=\s*[\"']\s*0[\s,]+0[\s,]+(?:\d|[12]\d|3[0-2])[\s,]"
    r"|\b(?:width|height)\s*=\s*[\"'{]?(?:\d|[12]\d|3[0-2])(?:px)?[\"'}]?(?![\d%.])"
    r"|class(?:Name)?\s*=\s*[\"'][^\"']*\bicon",
    re.I,
)
DATA_URI = re.compile(r"\"data:[^\"]*\"|'data:[^']*'|data:[\w/+.-]+(?:;[\w=-]+)*,[^\"')\s]*", re.I)
PAGE_MARKUP = re.compile(r"<body[\s>]|<(?:main|section|header)\b", re.I)
MARKUP_EXTENSIONS = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".mdx"}
DECOR_ANIMATION = re.compile(
    r"\banimate-(?:bounce|ping|pulse)\b|animation(?:-name)?\s*:[^;{}]*\b(?:bounce|ping|pulse)\b", re.I
)
HEADING = re.compile(r"<h[1-6][^>]*>\s*([^<{]{2,80}?)\s*</h[1-6]>", re.I | re.S)
TEMPLATE_HEADINGS = re.compile(
    r"(?:key )?features|why choose us|why us|how it works|testimonials"
    r"|what (?:our )?(?:customers|clients|users) (?:say|are saying)|trusted by(?: .*)?"
    r"|(?:simple |transparent |flexible )?pricing(?: plans)?|frequently asked questions|faqs?"
    r"|(?:ready to )?get started|our services|meet (?:the|our) team"
    r"|özellikler|neden biz|neden bizi seçmelisiniz|nasıl çalışır|müşteri yorumları"
    r"|müşterilerimiz ne diyor|fiyatlandırma|fiyatlar|sıkça sorulan sorular|sss|hizmetlerimiz"
    r"|ekibimiz|hemen başlayın",
    re.I,
)
COUNTERS = {
    "soft_radius": re.compile(r"\brounded-(?:2xl|3xl)\b|border-radius\s*:\s*(?:1[6-9]|[23]\d)px", re.I),
    "big_shadow": re.compile(
        r"\bshadow-(?:lg|xl|2xl)\b|box-shadow\s*:[^;{}]*?\b(?:[2-9]\d|\d{3})px", re.I
    ),
    "hover_lift": re.compile(
        r"\bhover:(?:scale-1\d\d|-translate-y-\S+)|:hover[^{]*\{[^}]*(?:scale\(1\.\d|translateY\(-)", re.I
    ),
    "glass": re.compile(r"\bbackdrop-blur(?:-[\w\[\]]+)?\b|backdrop-filter\s*:", re.I),
    "centered": re.compile(r"\btext-center\b|text-align\s*:\s*center", re.I),
    "default_accent": re.compile(
        r"\b(?:bg|text|border|ring|from|to|via|fill|stroke)-(?:indigo|blue|violet|purple)-(?:500|600|700)\b"
    ),
}
COUNTER_RULES = (
    ("hover-lift", "hover_lift", 4),
    ("glass-overload", "glass", 6),
    ("centered-everything", "centered", 12),
    ("default-accent", "default_accent", 8),
)
CTA_PAIRS = (
    (re.compile(r"\bget started\b", re.I), re.compile(r"\blearn more\b", re.I)),
    (re.compile(r"\bhemen başla", re.I), re.compile(r"\b(?:daha fazla|detaylı) bilgi", re.I)),
)
FONT_FAMILY = re.compile(r"font-family\s*:\s*([^;{}]+)", re.I)
FONT_VARIABLE = re.compile(
    r"--font(?!-(?:size|weight|feature|variation|style|stretch|smoothing|synthesis|kerning|optical|variant))"
    r"[\w-]*\s*:\s*([^;{}]+)",
    re.I,
)
INLINE_FONT = re.compile(r"fontFamily\s*:\s*[\"'`]([^\"'`]+)[\"'`]")
GOOGLE_FONTS = re.compile(r"fonts\.googleapis\.com/css2?\?([^\"'\s)>]+)", re.I)
NEXT_FONT = re.compile(r"import\s*\{([^}]+)\}\s*from\s*[\"']next/font/google[\"']")
FONTSOURCE = re.compile(r"@fontsource(?:-variable)?/([a-z0-9-]+)", re.I)
TAILWIND_FONTS = re.compile(r"fontFamily\s*:\s*\{(.*?)\}\s*[,}]", re.S)
QUOTED = re.compile(r"[\"']([^\"']+)[\"']")
GENERIC_FONTS = {
    "sans-serif", "serif", "monospace", "cursive", "fantasy", "system-ui", "ui-sans-serif", "ui-serif",
    "ui-monospace", "ui-rounded", "-apple-system", "blinkmacsystemfont", "inherit", "initial", "unset",
    "emoji", "math", "fangsong", "apple color emoji", "segoe ui emoji", "segoe ui symbol", "noto color emoji",
    "sans", "mono",
}
DEFAULT_FONTS = {
    "inter", "roboto", "open sans", "poppins", "montserrat", "lato", "arial", "helvetica", "helvetica neue",
    "segoe ui", "noto sans", "nunito", "source sans pro", "source sans 3", "raleway", "ubuntu", "oxygen",
    "cantarell", "fira sans", "droid sans", "tahoma", "verdana",
}
CRAFT_PATTERNS = {
    "motion": re.compile(
        r"@keyframes|\banimation\s*:|\btransition\s*:|\banimate-[a-z]|\btransition(?:-[a-z]+)?(?=[\s\"'`])"
        r"|IntersectionObserver|\bgsap\b|framer-motion|requestAnimationFrame",
        re.I,
    ),
    "reduced-motion": re.compile(r"prefers-reduced-motion|\bmotion-(?:reduce|safe):|useReducedMotion", re.I),
    "focus-visible": re.compile(r":focus-visible|\bfocus-visible:", re.I),
    "selection": re.compile(r"::selection|\bselection:", re.I),
    "text-wrap": re.compile(r"text-wrap\s*:\s*(?:balance|pretty)|\btext-(?:balance|pretty)\b", re.I),
    "tracking": re.compile(r"letter-spacing\s*:\s*-|\btracking-(?:tight|tighter|\[-)", re.I),
    "head": re.compile(r"<head[\s>]", re.I),
    "lang": re.compile(r"<html[^>]*\blang\s*=", re.I),
    "meta-description": re.compile(r"<meta[^>]+name\s*=\s*[\"']description[\"']", re.I),
    "og-image": re.compile(r"og:image", re.I),
    "favicon": re.compile(r"rel\s*=\s*[\"'](?:icon|shortcut icon|apple-touch-icon)[\"']", re.I),
}


def clip(text: str, limit: int = 90) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def parse_hex(value: str) -> tuple[int, int, int]:
    digits = value.lstrip("#")
    if len(digits) in (3, 4):
        digits = "".join(character * 2 for character in digits[:3])
    return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)


def is_purple(red: int, green: int, blue: int) -> bool:
    if max(red, green, blue) > 255:
        return False
    hue, lightness, saturation = colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)
    return 235 <= hue * 360 <= 335 and saturation >= 0.35 and 0.2 <= lightness <= 0.85


def is_tinted(red: int, green: int, blue: int) -> bool:
    if max(red, green, blue) > 255:
        return False
    _, lightness, saturation = colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)
    return saturation >= 0.3 and 0.15 <= lightness <= 0.9


def colors_in(text: str) -> list[tuple[int, int, int]]:
    colors = [parse_hex(value) for value in HEX_COLOR.findall(text)]
    colors += [(int(r), int(g), int(b)) for r, g, b in RGB_COLOR.findall(text)]
    return colors


def gradient_hits(line: str) -> list[str]:
    hits = [match.group(0) for match in TW_PURPLE.finditer(line)]
    hits += [match.group(0) for match in TW_ARBITRARY_STOP.finditer(line) if is_purple(*parse_hex(match.group(1)))]
    for match in CSS_GRADIENT.finditer(line):
        body = match.group(1)
        if NAMED_PURPLE.search(body) or any(is_purple(*color) for color in colors_in(body)):
            hits.append(clip(match.group(0), 70))
    return hits


def glow_hits(line: str) -> list[str]:
    hits = []
    for match in RADIAL_GRADIENT.finditer(line):
        body = match.group(1)
        colors = colors_in(body)
        if NAMED_PURPLE.search(body) or any(is_purple(*color) for color in colors):
            continue
        if ACCENT_VARIABLE.search(body) or any(is_tinted(*color) for color in colors):
            hits.append(clip(match.group(0), 70))
    for match in GLOW_SHADOW.finditer(line):
        blur = match.group(1) or match.group(3) or match.group(5)
        tail = (match.group(2) or match.group(4) or match.group(6) or "").replace("_", " ")
        if float(blur) >= 8 and (ACCENT_VARIABLE.search(tail) or any(is_tinted(*color) for color in colors_in(tail))):
            hits.append(clip(match.group(0), 70))
    return hits


def tailwind_dot_hits(line: str) -> list[str]:
    return ["small rounded-full dot with glow or pulse"] if TW_DOT.search(line) else []


def has_visual_subject(text: str) -> bool:
    text = DATA_URI.sub("data:", text)
    if VISUAL_EVIDENCE.search(text):
        return True
    return any(not SVG_ICON.search(tag) for tag in SVG_TAG.findall(text))


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def blob_hits(line: str) -> list[str]:
    hits = []
    if TW_BLOB.search(line) and "rounded-full" in line:
        hits.append(TW_BLOB.search(line).group(0) + " rounded-full")
    for match in CSS_BLUR.finditer(line):
        amount = float(match.group(1)) * (16 if match.group(2).lower() == "rem" else 1)
        if amount >= 60:
            hits.append(match.group(0))
    return hits


def emoji_hits(line: str) -> list[str]:
    found = "".join(dict.fromkeys(EMOJI.findall(line)))
    return [found] if found else []


LINE_RULES = (
    ("ai-gradient", gradient_hits, False),
    ("gradient-text", lambda line: [match.group(0) for match in GRADIENT_TEXT.finditer(line)], False),
    ("emoji", emoji_hits, True),
    ("cliche", lambda line: [match.group(0) for match in CLICHE.finditer(line.replace("İ", "i"))], True),
    ("fake-proof", lambda line: [match.group(0) for match in FAKE_PROOF.finditer(line)], True),
    ("placeholder", lambda line: [match.group(0) for match in PLACEHOLDER.finditer(line)], False),
    ("blur-blob", blob_hits, False),
    ("glow", glow_hits, False),
    ("glow-dot", tailwind_dot_hits, True),
    ("decor-animation", lambda line: [match.group(0) for match in DECOR_ANIMATION.finditer(line)], False),
)


def collect_files(targets: list[Path]) -> list[Path]:
    files = []
    seen = set()
    for target in targets:
        if target.is_file():
            candidates = [target]
        elif target.is_dir():
            candidates = []
            for root, directories, names in os.walk(target):
                directories[:] = sorted(
                    name for name in directories if name not in SKIP_DIRS and not name.startswith(".")
                )
                for name in sorted(names):
                    path = Path(root) / name
                    if path.suffix.lower() in SCAN_EXTENSIONS and ".min." not in name:
                        candidates.append(path)
        else:
            raise FileNotFoundError(str(target))
        for path in candidates:
            key = path.resolve()
            if key not in seen:
                seen.add(key)
                files.append(path)
    return files


def read_source(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    text = data.decode("utf-8", errors="replace")
    if len(text) > 20000 and text.count("\n") < len(text) / 2000:
        return None
    return text


def display_path(path: Path) -> str:
    try:
        return os.path.relpath(path)
    except ValueError:
        return str(path)


def font_families(text: str) -> tuple[set[str], bool]:
    raw = []
    uses_variable = False
    for pattern in (FONT_FAMILY, FONT_VARIABLE, INLINE_FONT):
        for match in pattern.finditer(text):
            value = match.group(1)
            if "var(" in value:
                uses_variable = True
            raw += value.split(",")
    for match in GOOGLE_FONTS.finditer(text):
        for family in re.findall(r"family=([^&:]+)", match.group(1)):
            raw += family.replace("+", " ").split("|")
    for match in NEXT_FONT.finditer(text):
        raw += [name.replace("_", " ") for name in match.group(1).split(",")]
    raw += [name.replace("-", " ") for name in FONTSOURCE.findall(text)]
    for match in TAILWIND_FONTS.finditer(text):
        raw += QUOTED.findall(match.group(1))
    families = set()
    for item in raw:
        name = item.strip().strip("\"'`").strip().lower()
        name = re.sub(r"\s+", " ", name)
        if (
            not name
            or "(" in name
            or name in GENERIC_FONTS
            or name.startswith("--")
            or name[0].isdigit()
            or name in {"normal", "bold", "italic", "none", "auto"}
        ):
            continue
        families.add(name)
    return families, uses_variable


def scan(targets: list[Path]) -> dict:
    files = collect_files(targets)
    hits = {rule: [] for rule in RULES}
    counters = {name: 0 for name in COUNTERS}
    headings = {}
    corpus = []
    font_sources = False
    has_markup = False
    has_visual = False
    has_canvas = False
    for path in files:
        text = read_source(path)
        if text is None:
            continue
        shown = display_path(path)
        is_style = path.suffix.lower() in STYLE_EXTENSIONS
        font_sources = font_sources or path.suffix.lower() in FONT_SOURCE_EXTENSIONS or "tailwind" in path.name
        lines = text.splitlines()
        active = []
        for number, line in enumerate(lines, start=1):
            if IGNORE_MARK in line:
                continue
            active.append(line)
            for rule, detector, markup_only in LINE_RULES:
                if markup_only and is_style:
                    continue
                for excerpt in detector(line):
                    hits[rule].append({"path": shown, "line": number, "excerpt": clip(excerpt)})
        kept = "\n".join(active)
        corpus.append(kept)
        for name, pattern in COUNTERS.items():
            counters[name] += len(pattern.findall(kept))
        for match in CSS_BLOCK.finditer(text):
            body = match.group(1)
            if ROUND.search(body) and SMALL_SIZE.search(body) and HALO.search(body):
                number = line_of(text, match.start())
                if IGNORE_MARK not in lines[number - 1]:
                    selector = text[text.rfind("\n", 0, match.start()) + 1:match.start()].strip()
                    hits["glow-dot"].append({"path": shown, "line": number, "excerpt": clip(selector or "round dot with a halo")})
        if not is_style:
            for match in LOGO_DOT.finditer(text):
                number = line_of(text, match.start())
                if IGNORE_MARK not in lines[number - 1]:
                    hits["glow-dot"].append({"path": shown, "line": number, "excerpt": clip(match.group(0))})
            particle = PARTICLE_LIBRARY.search(text)
            if not particle and "Math.random" in text and "requestAnimationFrame" in text and CANVAS_DRAW.search(text):
                particle = CANVAS_2D.search(text)
            if particle:
                number = line_of(text, particle.start())
                if IGNORE_MARK not in lines[number - 1]:
                    hits["particles"].append({"path": shown, "line": number, "excerpt": clip(lines[number - 1])})
        has_visual = has_visual or has_visual_subject(kept)
        has_canvas = has_canvas or "<canvas" in kept.lower()
        has_markup = has_markup or (path.suffix.lower() in MARKUP_EXTENSIONS and bool(PAGE_MARKUP.search(kept)))
        for match in HEADING.finditer(text):
            line_number = text.count("\n", 0, match.start()) + 1
            if IGNORE_MARK in lines[line_number - 1]:
                continue
            title = " ".join(match.group(1).split()).strip(" ?!.:").replace("İ", "i")
            if TEMPLATE_HEADINGS.fullmatch(title):
                headings.setdefault(title.lower(), {"path": shown, "line": line_number})
        for first, second in CTA_PAIRS:
            first_match = first.search(kept)
            if first_match and second.search(kept) and not hits["cta-pair"]:
                line_number = kept.count("\n", 0, first_match.start()) + 1
                hits["cta-pair"].append({"path": shown, "line": line_number, "excerpt": "Get Started + Learn More"})

    if has_markup and not has_visual and not (has_canvas and not hits["particles"]):
        hits["no-visual"].append({"path": "", "line": 0, "excerpt": "no img, picture, video, svg artwork or 3D scene found"})
    if len(headings) >= 3:
        first = min(headings.values(), key=lambda item: (item["path"], item["line"]))
        hits["template-sections"].append({**first, "excerpt": ", ".join(sorted(headings))})
    if counters["soft_radius"] >= 8 and counters["big_shadow"] >= 4:
        hits["soft-cards"].append({
            "path": "", "line": 0,
            "excerpt": f"{counters['soft_radius']} large radii, {counters['big_shadow']} large shadows",
        })
    for rule, counter, threshold in COUNTER_RULES:
        if counters[counter] >= threshold:
            hits[rule].append({"path": "", "line": 0, "excerpt": f"{counters[counter]} occurrences"})

    text = "\n".join(corpus)
    families, uses_variable = font_families(text)
    if families and families <= DEFAULT_FONTS:
        hits["default-fonts"].append({"path": "", "line": 0, "excerpt": "fonts: " + ", ".join(sorted(families))})
    elif not families and not uses_variable and font_sources:
        hits["default-fonts"].append({"path": "", "line": 0, "excerpt": "no font-family declared"})

    findings = []
    for rule, rule_hits in hits.items():
        if not rule_hits:
            continue
        weight, cap, title, advice = RULES[rule]
        findings.append({
            "rule": rule,
            "title": title,
            "points": min(cap, weight * len(rule_hits)),
            "advice": advice,
            "hits": rule_hits,
        })
    findings.sort(key=lambda item: (-item["points"], item["rule"]))
    score = min(100, sum(item["points"] for item in findings))

    has_head = bool(CRAFT_PATTERNS["head"].search(text))
    has_motion = bool(CRAFT_PATTERNS["motion"].search(text))
    craft = []
    for check, (label, advice) in CRAFT_CHECKS.items():
        if check in HEAD_CHECKS and not has_head:
            continue
        if check == "reduced-motion" and not has_motion:
            ok = True
        else:
            ok = bool(CRAFT_PATTERNS[check].search(text))
        craft.append({"check": check, "label": label, "ok": ok, "advice": advice})

    return {"score": score, "files": len(corpus), "findings": findings, "craft": craft}


def render(report: dict, limit: int, shown: int) -> str:
    verdict = "clean" if report["score"] <= limit else "needs work"
    lines = [f"slop score: {report['score']}/100 (limit {limit}) - {verdict}", f"files scanned: {report['files']}", ""]
    for finding in report["findings"]:
        lines.append(f"{finding['rule']}  +{finding['points']}  {finding['title']}")
        for hit in finding["hits"][:shown]:
            location = f"{hit['path']}:{hit['line']}  " if hit["path"] else ""
            lines.append(f"  {location}{hit['excerpt']}")
        hidden = len(finding["hits"]) - shown
        if hidden > 0:
            lines.append(f"  ... {hidden} more")
        lines.append(f"  {finding['advice']}")
        lines.append("")
    if not report["findings"]:
        lines.append("no slop patterns found")
        lines.append("")
    lines.append("craft")
    for item in report["craft"]:
        status = "ok     " if item["ok"] else "missing"
        detail = "" if item["ok"] else f"  {item['advice']}"
        lines.append(f"  {status}  {item['label']}{detail}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        prog="slop_check",
        description="Find the patterns that make a website look AI-generated.",
    )
    parser.add_argument("paths", nargs="*", default=["."], help="files or folders to scan (default: .)")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help=f"highest passing score (default: {DEFAULT_LIMIT})")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--show", type=int, default=DEFAULT_SHOWN, help=f"hits shown per rule (default: {DEFAULT_SHOWN})")
    args = parser.parse_args(argv)
    try:
        report = scan([Path(value) for value in args.paths])
    except FileNotFoundError as exc:
        print(f"error: path not found: {exc}", file=sys.stderr)
        return 2
    if report["files"] == 0:
        print("error: no files to scan", file=sys.stderr)
        return 2
    report["limit"] = args.limit
    report["passed"] = report["score"] <= args.limit
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render(report, args.limit, max(args.show, 1)))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
