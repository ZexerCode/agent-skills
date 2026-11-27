---
name: premium-web-design
description: Design and build websites that look art-directed and expensive instead of AI-generated. Concept first, deliberate typography, restrained color, one signature moment, real copy, plus a checker that flags the usual AI tells. Use when building or redesigning a landing page, portfolio, personal site or marketing page, or when the user says a site looks generic, templated, cheap or "AI-made".
---

# Premium Web Design

Generic AI sites come from defaults: the default font, the default purple gradient, the default section order, the default copy. Each default is a decision nobody made. A site that looks like it cost 10k is one where every visible choice was made on purpose and the rest was taken away.

## Workflow

1. **Get the material.** Who is it for, what should it feel like, and what is the real content: names, numbers, work, photos, renders, logo files. Ask for what is missing. Never fill gaps with invented stats or testimonials.
2. **Choose a direction.** Read [references/directions.md](references/directions.md) and pick one, or blend two at most. Before writing code, write a short art direction note in your reply:
   - concept: one sentence that explains the idea of the site ("a live readout of one person", "a quiet gallery wall")
   - three mood words
   - palette (4 to 6 hex values) and typefaces
   - the visual subject: the one real thing the first screen shows
   - the signature moment
3. **Set tokens first.** CSS custom properties for type scale, colors, spacing, radius, easing and durations. Build everything from them.
4. **Structure around the content**, not around the landing-page template. Fewer sections, each with a reason to exist.
5. **Build the signature moment, then the details.** Recipes are in [references/craft.md](references/craft.md).
6. **Check and iterate.** Run the slop checker, look at the page at 390, 768 and 1440 px wide, walk the checklist below, fix, repeat. Aim for a slop score of 10 or less and no missing craft items.

## The rules that matter most

**Every first screen shows one real thing.** Sites that feel expensive always have a subject: a photograph, a 3D render, a video, the product, a crafted wordmark, a character, live data. A dark gradient with drifting dots and a colored glow is not a subject. It is the dark-mode default and reads as AI at first sight. Find the subject in this order:
1. The client's own material: photos, renders, screenshots, logo files, cover art, data.
2. Ask for it. One good photo does more for the page than any amount of CSS.
3. A free licensed photo or video (Unsplash, Pexels) picked for this exact subject, cropped hard, graded to the palette and credited.
4. Something made for this name: a giant numeral or monogram, lettering drawn in SVG, a map or drawing of the real place, a shader whose form comes from the concept.

**The logo is a wordmark with character.** A distinctive face, custom lettering, a drawn mark, or a chrome, glass or engraved treatment rendered as an image. Never a colored dot, a generic icon or a gradient square in front of a lowercase name.

**Typography carries the design.**
- One display face and one text face, or a single family used with intent. A monospace is allowed as a third voice for labels.
- Big contrast in scale: display type 56 to 160 px next to 13 to 16 px text. Medium sizes everywhere is what makes pages look flat.
- Tight tracking on large type (-0.02em to -0.05em), line-height 0.9 to 1.1. Body line-height 1.5 to 1.65, measure 55 to 75 characters.
- Small uppercase labels get wide tracking (0.08em to 0.2em) and a size of 11 to 12 px.
- `text-wrap: balance` on headings, `pretty` on paragraphs.
- For Turkish content, pick fonts that include ğ Ğ ş Ş ı İ ç Ç ö Ö ü Ü, and set `lang="tr"` so uppercase turns i into İ.

**Color is restraint.**
- Near-black and off-white instead of pure #000 and #fff (for example #0a0a0b and #ededeb). Secondary text through opacity (60 to 72 percent).
- At most one accent, used rarely. No decorative gradients and no tinted glows: light comes from the photo, the render or the shader, never from an accent-colored haze in a corner. A neutral scrim for legibility over images is fine.
- No purple-to-pink, no indigo SaaS blue unless the brand truly owns it.

**Layout has tension.**
- Use a real grid and break it once on purpose: an image overlapping two columns, a giant numeral behind text, a character stepping out of a card.
- Left alignment and asymmetry beat centered stacks. Generous space: 120 to 200 px between sections on desktop.
- Pick one radius language for the whole site: sharp (0 to 2 px), soft (6 to 8 px) or pill (999 px). Prefer hairlines (1 px at 8 to 12 percent opacity) to drop shadows.

**One signature moment.** One thing people remember: a full-bleed photo or 3D scene, a crafted wordmark, an entry gate, a live widget with real data, giant numerals, a WebGL shader with a specific form (silk streaks, smoke, flying shards). Do one or two properly; never all of them.

**Motion is quiet and intentional.** Entrance reveals (blur and rise), smooth scroll, eased hovers. 400 to 900 ms, easing like `cubic-bezier(.2,.8,.2,1)`, 40 to 80 ms stagger. Respect `prefers-reduced-motion`. No looping bounce, ping or pulse.

**Copy sounds like a person.** Specific, short, concrete. Real numbers or none. Lowercase and dry humor are fine for personal sites. Name the actual action on buttons. See the rewrite examples in [references/slop-patterns.md](references/slop-patterns.md).

**Imagery is specific.** The person's own photos, product shots, renders, screenshots, cover art. Grade every image the same way so they read as one set. No handshake stock photos, no isometric 3D people, no tilted dashboard mockups, no random blobs or dust.

**Details finish it.** Custom `::selection`, visible `:focus-visible`, favicon, meta description and share image, styled scrollbar where it fits, hover states on every interactive element, no layout shift on load.

## Never

A first screen with nothing but text on a dark gradient, accent-tinted glows, drifting particle dust, dot logos, purple or pink gradients, gradient-filled headlines, emoji as icons, floating blurred blobs, every card rounded-2xl with a big shadow, glass on every surface, hover-scale on everything, Features / How it works / Testimonials / Pricing / FAQ as the page skeleton, "Get Started" + "Learn More", invented social proof, lorem ipsum, cliché copy. The full list with replacements is in [references/slop-patterns.md](references/slop-patterns.md).

## Slop checker

```
python3 <skill-dir>/scripts/slop_check.py <path> [--limit 20] [--json]
```

Use `python` instead of `python3` on Windows. It scans HTML, CSS, JS/TS, JSX/TSX, Vue, Svelte and Astro files (skipping `node_modules`, build output and minified files) and prints:

- a slop score from 0 to 100 with each finding, its file and line, and how to fix it
- a craft checklist: reduced motion, focus styles, selection color, balanced headings, display tracking, and for HTML pages lang, meta description, share image and favicon

The exit code is 1 when the score is above the limit. Put `slop-ignore` on a line to skip it when a flagged pattern is deliberate. The checker catches patterns, not taste: a clean score is required, not sufficient.

## Visual check

Look at the page at 390, 768 and 1440 px with whatever browser tool is available. Without one, Playwright can take the screenshots:

```
npx playwright screenshot --viewport-size=390,844 --full-page <url> mobile.png
npx playwright screenshot --viewport-size=1440,900 --full-page <url> desktop.png
```

Check: what is the first thing the eye lands on, and is it something real; is the hierarchy readable in one glance, does the signature moment survive on mobile, any overflow or cramped spacing, contrast of secondary text, does anything look like a template.

## Final checklist

- [ ] Art direction note written before code, and the page follows it
- [ ] The first screen shows a real visual subject; the logo is a wordmark with character
- [ ] Two typefaces at most (plus mono), big scale contrast, tight display tracking
- [ ] Palette of 4 to 6 colors, one accent at most, no purple or pink gradient
- [ ] One signature moment, working on mobile and with reduced motion
- [ ] Every section has a reason; no template section stack
- [ ] Copy is specific and true; no invented numbers or testimonials
- [ ] Slop score 10 or less, craft checklist complete
- [ ] Checked at 390, 768 and 1440 px
