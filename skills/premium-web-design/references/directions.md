# Directions

Pick one direction per site, or blend two at most. Each one is a starting point for decisions, not a template to copy. Change the palette, the fonts and the signature moment to fit the subject.

Font names are free families from Google Fonts, Fontshare or their makers. Check Turkish glyphs (ğ ş ı İ) before using one for Turkish content.

Every direction still needs a visual subject on the first screen. The **Subject** line says what usually plays that role.

---

## 1. Atmos

Dark, quiet and alive. A small amount of content floating in a moving atmosphere.

- **Use for:** personal sites, developers, musicians, studios with one clear message.
- **Palette:** base `#09090b`, surface `rgba(20,20,22,.35)`, text `#f5f5f5`, muted `#a1a1aa`, hairline `rgba(255,255,255,.08)`, one cool accent such as `#6593d1`.
- **Type:** Geist, Mona Sans or Satoshi. Headline 24 to 40 px bold with -0.025em tracking; body 14 to 15 px. The restraint is the point.
- **Layout:** one centered or slightly off-center column, 520 to 640 px wide. A single translucent card with a hairline border, a row of small pill buttons with icons.
- **Subject:** the person: avatar, the cover of what they are playing, their own render or footage.
- **Signature (pick one):** a WebGL shader with a specific form (silk light streaks, smoke, slow ink); full-bleed looping video scene; "now playing" pill at the top. A cursor light only as a supporting detail.
- **Motion:** slow background drift, content fades and rises once on load.
- **Pitfalls:** random dot particles and an accent-colored corner glow, which is the default and not atmosphere; making the background loud; adding more cards.

## 2. Monolith

Black page, enormous type, almost nothing else.

- **Use for:** agencies, collectives, product launches, manifestos.
- **Palette:** `#000000` or `#050506`, text `#ffffff`, secondary `rgba(255,255,255,.72)`, hairline `rgba(255,255,255,.1)`.
- **Type:** Bricolage Grotesque, Clash Display, Cabinet Grotesk or a well-tuned Inter Tight. Headline 64 to 120 px, weight 600 to 700, tracking -0.035em, line-height 1.05. Paragraph 17 px.
- **Layout:** left-aligned hero taking the full viewport, headline over two lines, one line of supporting text, one solid white button with an arrow. Floating pill navigation with blur. Full-screen sections with a dot index on the side. Numbered steps (01, 02, 03) for process.
- **Subject:** a 3D object, the wordmark itself at full width, or a product shot set against the black.
- **Signature (pick one):** intro animation that draws the logo in wireframe; 3D shards or one object drifting past the headline; logo marquee with faded edges.
- **Motion:** section snapping, staggered line reveals, numbers counting only when real.
- **Pitfalls:** centering the hero; using a second accent color; long paragraphs.

## 3. Telemetry

The site is a live readout. Monospace, data rows, nothing decorative.

- **Use for:** hackers, engineers, quantified-self pages, status pages, tools.
- **Palette:** `#030303`, text `#e0e0e0`, dim `#6b6b6b`, rule `#1c1c1c`, one signal color like `#d4ff3a` or `#ff5f1f` used for live dots only.
- **Type:** JetBrains Mono, IBM Plex Mono, Geist Mono or Departure Mono, 12 to 13 px everywhere. Hierarchy through color and spacing, not size.
- **Layout:** narrow column (440 to 560 px), key and value rows (`weather ........ 17°c overcast`), sections in 1 px bordered boxes with tiny lowercase headers, timestamps like `(7h ago)`.
- **Subject:** the data itself, plus an avatar or a dithered photo.
- **Signature (pick one):** real live data (weather, last commit, now playing, uptime); ASCII or dithered avatar; typing cursor on the header; faint scanlines over the page.
- **Motion:** almost none. Values update in place, a blinking cursor, nothing slides.
- **Pitfalls:** fake data; neon green on black like a movie hacker screen.

## 4. Bento

A personal dashboard of small live widgets.

- **Use for:** personal pages, streamers, creators, link-in-bio replacements.
- **Palette:** GitHub-dark style `#0d1117` base, `#161b22` panels, `#c9d1d9` text, `#8b949e` muted, `#30363d` borders, accent from the person's avatar.
- **Type:** Geist, Hubot Sans, or system UI when the concept carries the page. Name 24 to 28 px semibold, panel titles 15 to 18 px.
- **Layout:** asymmetric grid of 4 to 7 panels: profile with local time ("2h behind you"), now playing, recent activity, about, links. One illustration or character that overlaps panel edges and breaks the grid.
- **Subject:** avatar, album covers, a character illustration, screenshots of the work.
- **Signature (pick one):** live widgets (Spotify, Last.fm, Discord presence, GitHub); a character leaning out of a panel; a looping video banner in the profile card.
- **Motion:** panels fade in with a short stagger, live values tick.
- **Pitfalls:** equal-size boxes; ten widgets; widgets with no live content.

## 5. Luxury editorial

Photography leads, type whispers.

- **Use for:** real estate, architecture, fashion, cars, hotels, restaurants.
- **Palette:** warm black `#0e0d0c` or bone `#f3efe8`, text `#f5f1ea` or `#1a1816`, muted `#8c857b`, metallic accent used once such as `#b89b6a`.
- **Type:** Cormorant Garamond, Instrument Serif or Fraunces for display, in uppercase or large italic. Jost or Manrope for small uppercase navigation with 0.18em tracking.
- **Layout:** full-bleed photo or video hero, centered or lower-left headline over it, thin top navigation, a single outline button. Wide margins, alternating image and text bands, a row of partner logos in monochrome.
- **Subject:** photography. Nothing else carries this direction.
- **Signature (pick one):** slow Ken Burns zoom on the hero; image reveal with a clip-path wipe; horizontal scroll gallery.
- **Motion:** slow and long (800 to 1200 ms), no bounce.
- **Pitfalls:** low-quality photos (this direction lives or dies on them); bright buttons; more than one serif.

## 6. Swiss gallery

Light, precise, printed-matter feel.

- **Use for:** exhibitions, museums, design studios, editorial projects, portfolios.
- **Palette:** paper `#ecebe6` or `#f2f1ec`, ink `#111111`, rule `rgba(0,0,0,.15)`, one block of solid black or a single color field.
- **Type:** Switzer, Hanken Grotesk or Archivo for text; a giant numeral or monogram in the display face. Captions 11 px uppercase.
- **Layout:** strict multi-column grid with visible thin rules, giant numerals or letters as background shapes, circular image crops, small "+" markers, black blocks for menus and labels, counters like "60+ artworks".
- **Subject:** a cutout photo or object paired with a giant numeral or monogram.
- **Signature (pick one):** one giant typographic element behind the subject; image cutout breaking out of the grid; hover that swaps images inside a fixed frame.
- **Motion:** crisp, short (250 to 400 ms), linear-ish easing; nothing floats.
- **Pitfalls:** too many weights; rounded corners; centered blocks.

## 7. Dreamscape

An immersive scene with type set on top.

- **Use for:** creative tools, games, music releases, brands that sell a feeling.
- **Palette:** taken from the scene, then text in white with a soft shadow for legibility, glass navigation `rgba(255,255,255,.1)`.
- **Type:** a clean sans (Geist, General Sans) with one word in italic serif (Instrument Serif) for emphasis: "Start building *magic* today."
- **Layout:** full-viewport 3D render, video or illustration; centered headline in the lower third; glass pill navigation; footer links small and quiet.
- **Subject:** the scene.
- **Signature:** the scene itself, ideally with subtle parallax or cursor response.
- **Motion:** slow parallax, gentle floating of one element, nothing else.
- **Pitfalls:** scenes that are generic AI renders; text without enough contrast; heavy pages that load slowly.
