# Craft recipes

Small, framework-free building blocks. Adapt values to the chosen direction instead of pasting them unchanged; the same snippet on every site is just a new kind of template.

## Tokens

```css
:root {
  --bg: #0a0a0b;
  --surface: #121214;
  --text: #ededeb;
  --muted: rgb(237 237 235 / .64);
  --line: rgb(255 255 255 / .08);
  --accent: #c8ff3d;
  --font-display: "Bricolage Grotesque", ui-sans-serif, system-ui, sans-serif;
  --font-text: "Geist", ui-sans-serif, system-ui, sans-serif;
  --font-mono: "Geist Mono", ui-monospace, monospace;
  --step--1: clamp(.78rem, .76rem + .1vw, .84rem);
  --step-0: clamp(.94rem, .9rem + .2vw, 1.05rem);
  --step-2: clamp(1.6rem, 1.3rem + 1.4vw, 2.4rem);
  --step-5: clamp(3.2rem, 1.6rem + 7vw, 8.5rem);
  --space-section: clamp(6rem, 4rem + 8vw, 12rem);
  --radius: 6px;
  --ease-out: cubic-bezier(.2, .8, .2, 1);
  --dur: 700ms;
}
```

## Base typography

```css
html {
  color-scheme: dark;
  -webkit-text-size-adjust: 100%;
  scrollbar-color: rgb(255 255 255 / .2) transparent;
  scrollbar-width: thin;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font: 400 var(--step-0) / 1.6 var(--font-text);
  -webkit-font-smoothing: antialiased;
}

h1, h2, h3 {
  margin: 0;
  font-family: var(--font-display);
  font-weight: 600;
  line-height: .95;
  letter-spacing: -.04em;
  text-wrap: balance;
}

p {
  max-width: 62ch;
  text-wrap: pretty;
}

.label {
  font: 500 .72rem / 1 var(--font-mono);
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--muted);
}

::selection {
  background: var(--accent);
  color: var(--bg);
}

:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
  border-radius: 4px;
}
```

## Grain

A fixed noise layer removes the flat digital look of dark backgrounds.

```css
body::after {
  content: "";
  position: fixed;
  inset: 0;
  z-index: 100;
  pointer-events: none;
  opacity: .07;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}
```

## Scanlines

A quieter alternative to grain for terminal and telemetry pages.

```css
body::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: 99;
  pointer-events: none;
  background: repeating-linear-gradient(0deg, rgb(255 255 255 / .025) 0 1px, transparent 1px 3px);
}
```

## Cursor spotlight

A supporting detail over a page that already has a subject. Keep it neutral; a tinted glow is one of the clearest AI tells.

```css
.spotlight {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background: radial-gradient(600px circle at var(--x, 50%) var(--y, 30%), rgb(255 255 255 / .05), transparent 60%);
}
```

```js
const spot = document.querySelector(".spotlight");
if (spot && matchMedia("(pointer: fine)").matches) {
  addEventListener("pointermove", (event) => {
    spot.style.setProperty("--x", `${event.clientX}px`);
    spot.style.setProperty("--y", `${event.clientY}px`);
  }, { passive: true });
}
```

## Hairline surface

```css
.panel {
  background: linear-gradient(180deg, rgb(255 255 255 / .035), rgb(255 255 255 / .01));
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / .04);
}
```

## Floating pill navigation

Use it when a photo, video or scene scrolls behind the nav. Over a flat page, plain text links look better.

```css
.nav {
  position: fixed;
  top: 16px;
  left: 50%;
  translate: -50% 0;
  z-index: 50;
  display: flex;
  gap: 4px;
  padding: 6px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgb(12 12 14 / .6);
  backdrop-filter: blur(14px) saturate(140%);
  -webkit-backdrop-filter: blur(14px) saturate(140%);
}

.nav a {
  padding: 8px 14px;
  border-radius: 999px;
  color: var(--muted);
  font-size: .86rem;
  text-decoration: none;
  transition: color .3s var(--ease-out), background-color .3s var(--ease-out);
}

.nav a:hover,
.nav a[aria-current="page"] {
  color: var(--text);
  background: rgb(255 255 255 / .06);
}
```

## Reveal on scroll

Content stays visible without JavaScript: the hidden state only applies once the script has added the `js` class.

```html
<script>document.documentElement.classList.add("js")</script>
```

```css
.js .reveal {
  opacity: 0;
  filter: blur(10px);
  translate: 0 14px;
  transition: opacity var(--dur) var(--ease-out), filter var(--dur) var(--ease-out), translate var(--dur) var(--ease-out);
  transition-delay: calc(var(--i, 0) * 60ms);
}

.js .reveal.is-in {
  opacity: 1;
  filter: none;
  translate: 0 0;
}

@media (prefers-reduced-motion: reduce) {
  .js .reveal {
    opacity: 1;
    filter: none;
    translate: none;
    transition: none;
  }
}
```

```js
const observer = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      entry.target.classList.add("is-in");
      observer.unobserve(entry.target);
    }
  }
}, { rootMargin: "0px 0px -10% 0px" });
document.querySelectorAll(".reveal").forEach((element) => observer.observe(element));
```

## Per-letter entrance

```js
document.querySelectorAll("[data-split]").forEach((element) => {
  const text = element.textContent.trim();
  element.setAttribute("aria-label", text);
  element.textContent = "";
  [...text].forEach((character, index) => {
    const span = document.createElement("span");
    span.textContent = character === " " ? " " : character;
    span.style.setProperty("--i", index);
    span.setAttribute("aria-hidden", "true");
    element.append(span);
  });
});
```

```css
[data-split] span {
  display: inline-block;
  opacity: 0;
  translate: 0 .4em;
  animation: rise .9s var(--ease-out) forwards;
  animation-delay: calc(var(--i) * 45ms);
}

@keyframes rise {
  to {
    opacity: 1;
    translate: 0 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  [data-split] span {
    animation: none;
    opacity: 1;
    translate: none;
  }
}
```

## Marquee with faded edges

Put the items in the track twice. Spacing comes from padding on each item so the loop is seamless.

```css
.marquee {
  overflow: hidden;
  mask-image: linear-gradient(90deg, transparent, #000 12%, #000 88%, transparent);
}

.marquee-track {
  display: flex;
  width: max-content;
  animation: marquee 40s linear infinite;
}

.marquee-track > * {
  padding-right: 48px;
}

.marquee:hover .marquee-track {
  animation-play-state: paused;
}

@keyframes marquee {
  to {
    translate: -50% 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .marquee-track {
    animation: none;
  }
}
```

## Local time widget

`<span data-clock="Europe/Istanbul"></span>` shows the owner's time and how far it is from the visitor's.

```js
const clock = document.querySelector("[data-clock]");
if (clock) {
  const zone = clock.dataset.clock;
  const format = new Intl.DateTimeFormat("en-GB", { timeZone: zone, hour: "2-digit", minute: "2-digit" });
  const offsetHours = () => {
    const now = new Date();
    const there = new Date(now.toLocaleString("en-US", { timeZone: zone }));
    const here = new Date(now.toLocaleString("en-US"));
    return Math.round((there - here) / 1800000) / 2;
  };
  const render = () => {
    const diff = offsetHours();
    const relation = diff === 0 ? "same time as you" : `${Math.abs(diff)}h ${diff > 0 ? "ahead of" : "behind"} you`;
    clock.textContent = `${format.format(new Date())} · ${relation}`;
  };
  render();
  setInterval(render, 30000);
}
```

## Entry gate

A full-screen intro the visitor dismisses. It is skipped for returning visitors in the same session and for reduced motion.

```html
<div class="gate">
  <button class="gate-button" type="button">click to enter</button>
  <p class="label">or press enter</p>
</div>
```

```css
.gate {
  position: fixed;
  inset: 0;
  z-index: 90;
  display: grid;
  place-content: center;
  gap: 12px;
  text-align: center;
  background: var(--bg);
  transition: opacity .8s var(--ease-out), visibility .8s;
}

.gate.is-open {
  opacity: 0;
  visibility: hidden;
}
```

```js
const gate = document.querySelector(".gate");
if (gate) {
  const seen = () => {
    try {
      return sessionStorage.getItem("entered") === "1";
    } catch {
      return false;
    }
  };
  const open = () => {
    gate.classList.add("is-open");
    try {
      sessionStorage.setItem("entered", "1");
    } catch {}
  };
  if (seen() || matchMedia("(prefers-reduced-motion: reduce)").matches) {
    open();
  }
  gate.addEventListener("click", open);
  addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      open();
    }
  });
}
```

## Photo hero

The fastest way out of the AI look is one strong, specific photograph. Crop it hard, grade it toward the palette, and put the type where the image leaves room.

```html
<header class="hero">
  <img class="hero-image" src="/img/pier-dusk.jpg" alt="Ferry leaving the pier at dusk" width="2400" height="1600" fetchpriority="high">
  <div class="hero-copy">
    <h1>Short, specific headline.</h1>
  </div>
  <p class="hero-credit label">Photo: Name Surname</p>
</header>
```

```css
.hero {
  position: relative;
  isolation: isolate;
  display: grid;
  align-content: end;
  min-height: 100svh;
  padding: clamp(20px, 4vw, 48px);
  overflow: hidden;
}

.hero-image {
  position: absolute;
  inset: 0;
  z-index: -2;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 50% 60%;
  filter: grayscale(.3) contrast(1.08) brightness(.8);
}

.hero::before {
  content: "";
  position: absolute;
  inset: 0;
  z-index: -1;
  background: linear-gradient(180deg, rgb(0 0 0 / .5), transparent 28%, transparent 50%, rgb(0 0 0 / .8));
}

@media (prefers-reduced-motion: no-preference) {
  .hero-image {
    animation: settle 18s var(--ease-out) both;
  }
}

@keyframes settle {
  from {
    scale: 1.08;
  }
}
```

Use the same filter on every photo on the page so they read as one set. Without the client's own photos, a free licensed one (Unsplash, Pexels) picked for this exact place or product works; credit it.

## Wordmark

The logo is set, not decorated. One characterful face, tuned spacing, maybe a small registered mark or a superscript.

```html
<a class="wordmark" href="/" aria-label="Liman, home">Liman<sup>İZM</sup></a>
```

```css
.wordmark {
  color: var(--text);
  font: italic 400 1.75rem / 1 "Instrument Serif", serif;
  letter-spacing: -.01em;
  text-decoration: none;
}

.wordmark sup {
  margin-left: .3em;
  font: 500 .55rem / 1 var(--font-mono);
  font-style: normal;
  letter-spacing: .12em;
  vertical-align: super;
}
```

For a hero-sized logo with a material look (chrome, glass, stone, blackletter), render it as an image or a 3D model. Gradients clipped to text look cheap.

## Head essentials

```html
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Name — what it is</title>
  <meta name="description" content="One specific sentence.">
  <meta name="theme-color" content="#0a0a0b">
  <meta property="og:title" content="Name">
  <meta property="og:description" content="One specific sentence.">
  <meta property="og:image" content="https://example.com/og.png">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
</head>
```

Load only the weights you use, with `display=swap`, and include the `latin-ext` subset for Turkish.
