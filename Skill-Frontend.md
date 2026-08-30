# Skill: Untitled Minimalist Web Interface Engineering

## Description
Provides systematic instructions, design rules, architectural patterns, and production-ready HTML5/CSS3 templates to replicate the editorial, minimalist, and tactile aesthetic seen in interfaces like Untitled (Refero Design reference 5c86d4f4-3789-4eaf-8667-a3b799b7fdc1).

---

## 1. Visual Identity & Design Principles

* **Aesthetic Tone:** Editorial minimalism combined with tactile skeuomorphic accents (iridescent CDs/vinyls, hardware audio controls, soft glass surfaces, subtle shadows).
* **Whitespace & Rhythm:** Generous vertical padding (`4rem` to `7rem` per section), uncluttered layouts, and strict visual hierarchy.
* **Geometry:** 
  - Interactive badges, pills, and primary action buttons: `border-radius: 9999px` (fully rounded/pill).
  - Feature & showcase cards: `border-radius: 16px` to `24px`.
  - Inner media/screenshot containers: `border-radius: 10px` to `12px`.
* **Color System:**
  - Base Background: Pure White (`#ffffff`) with subtle contrast breaks.
  - Surface Cards: Soft Gray / Light Wash (`#f4f4f6` or `#f6f6f8`).
  - Text: High contrast Primary (`#0f0f11`), Medium Secondary (`#686873`), Subtle Tertiary (`#9b9ba4`).
  - Borders: Refined hairline borders (`1px solid #e7e7eb` or `rgba(0,0,0,0.06)`).
* **Typography:**
  - Modern Swiss-style grotesque sans-serif stack (`Inter`, `-apple-system`, `BlinkMacSystemFont`, `Segoe UI`, `Roboto`, `sans-serif`).
  - Tight letter-spacing for headlines (`letter-spacing: -0.025em`).
  - Monospace or bracketed accents for brand dividers (e.g., `[untitled]`, `Made in Brooklyn, NY`).

---

## 2. Design Tokens Architecture (`tokens.css`)

Always define and reuse strict CSS Custom Properties:

```css
:root {
  /* Color Palette */
  --color-bg-base: #ffffff;
  --color-bg-surface: #f5f5f7;
  --color-bg-surface-elevated: #ffffff;
  --color-bg-surface-hover: #ebebee;
  
  --color-text-primary: #111113;
  --color-text-secondary: #6e6e77;
  --color-text-muted: #8e8e96;
  --color-text-inverse: #ffffff;

  --color-border-subtle: #e5e5ea;
  --color-border-light: rgba(0, 0, 0, 0.05);

  /* Typography */
  --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
  
  --font-size-xs: 0.75rem;    /* 12px */
  --font-size-sm: 0.84375rem; /* 13.5px */
  --font-size-base: 0.9375rem;/* 15px */
  --font-size-md: 1.125rem;   /* 18px */
  --font-size-lg: 1.375rem;   /* 22px */
  --font-size-xl: 1.75rem;    /* 28px */

  --tracking-tight: -0.02em;
  --tracking-tighter: -0.03em;

  /* Radii */
  --radius-xs: 6px;
  --radius-sm: 10px;
  --radius-md: 18px;
  --radius-lg: 24px;
  --radius-pill: 9999px;

  /* Shadows */
  --shadow-disc: 0 16px 36px rgba(0, 0, 0, 0.09), 0 2px 6px rgba(0, 0, 0, 0.04);
  --shadow-card: 0 4px 14px rgba(0, 0, 0, 0.03);
  --shadow-device: 0 20px 48px -12px rgba(0, 0, 0, 0.12), 0 1px 3px rgba(0, 0, 0, 0.04);

  /* Layout Spacing */
  --container-width: 1200px;
  --space-unit: 0.5rem;
  --space-xs: calc(var(--space-unit) * 1);  /* 8px */
  --space-sm: calc(var(--space-unit) * 2);  /* 16px */
  --space-md: calc(var(--space-unit) * 3);  /* 24px */
  --space-lg: calc(var(--space-unit) * 6);  /* 48px */
  --space-xl: calc(var(--space-unit) * 10); /* 80px */
}
```

---

## 3. Structural Components & Implementation Rules

### Component 1: Sticky / Minimalist Navigation Header
- Semantic structure: `<header class="site-header">`
- Left: Short statement / brand message in medium weight.
- Right: Dual-action buttons (ghost button + pill-filled dark CTA).

```html
<header class="site-header">
  <div class="site-container header-inner">
    <span class="header-tagline">A sacred place for your work-in-progress music</span>
    <nav class="header-actions" aria-label="Acciones principales">
      <a href="#early-access" class="btn btn-ghost">Get early access</a>
      <a href="#signin" class="btn btn-dark">Sign in</a>
    </nav>
  </div>
</header>
```

```css
.site-header {
  padding-block: var(--space-md);
  background-color: var(--color-bg-base);
}

.header-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-sm);
}

.header-tagline {
  font-size: var(--font-size-md);
  font-weight: 500;
  letter-spacing: var(--tracking-tight);
  color: var(--color-text-primary);
  max-width: 28ch;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: var(--font-size-sm);
  font-weight: 500;
  text-decoration: none;
  padding: 0.5rem 1.15rem;
  border-radius: var(--radius-pill);
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.btn-dark {
  background-color: var(--color-text-primary);
  color: var(--color-text-inverse);
}

.btn-ghost {
  background-color: transparent;
  color: var(--color-text-primary);
}

.btn:hover {
  opacity: 0.85;
}
```

---

### Component 2: Hero Media Carousel / Tactile CD Discs
- Emulates iridescent physical CDs/vinyl records aligned horizontally.
- Pure CSS holographic gradient simulation using conic gradients.

```html
<section class="hero-strip" aria-label="Galería visual de discos">
  <div class="disc-track">
    <div class="cd-item cd-blue" role="img" aria-label="Disco con gradiente azul"></div>
    <div class="cd-item cd-silver" role="img" aria-label="Disco con gradiente holográfico"></div>
    <div class="cd-item cd-amber" role="img" aria-label="Disco con gradiente ámbar"></div>
    <div class="cd-item cd-magenta" role="img" aria-label="Disco con gradiente magenta"></div>
  </div>
</section>
```

```css
.hero-strip {
  width: 100%;
  overflow: hidden;
  padding-block: var(--space-lg);
}

.disc-track {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: clamp(1rem, 3vw, 2.5rem);
  padding-inline: var(--space-sm);
}

.cd-item {
  width: clamp(140px, 18vw, 220px);
  aspect-ratio: 1 / 1;
  border-radius: 50%;
  position: relative;
  box-shadow: var(--shadow-disc);
  flex-shrink: 0;
  cursor: pointer;
  transition: transform 0.6s cubic-bezier(0.16, 1, 0.3, 1);
}

.cd-item::before {
  content: "";
  position: absolute;
  inset: 38%;
  border-radius: 50%;
  background: radial-gradient(circle, #ffffff 30%, #111111 32%, #111111 50%, #ffffff 52%);
  box-shadow: inset 0 0 4px rgba(0, 0, 0, 0.3);
}

.cd-silver {
  background: conic-gradient(
    from 140deg,
    #cfd6df 0deg,
    #f2f5f8 60deg,
    #9cb3c9 120deg,
    #e9eef2 180deg,
    #cfd6df 240deg,
    #8ca0b4 300deg,
    #cfd6df 360deg
  );
}

.cd-blue {
  background: conic-gradient(
    from 90deg,
    #3b5998 0deg,
    #6d84b4 90deg,
    #1d2d5b 180deg,
    #4e71ba 270deg,
    #3b5998 360deg
  );
}

.cd-amber {
  background: conic-gradient(
    from 45deg,
    #4a3f16 0deg,
    #8b772b 80deg,
    #2a5235 150deg,
    #c4a838 230deg,
    #4a3f16 360deg
  );
}

.cd-magenta {
  background: conic-gradient(
    from 0deg,
    #b8336a 0deg,
    #e85d9e 100deg,
    #5f1d3c 200deg,
    #d1498b 290deg,
    #b8336a 360deg
  );
}

.cd-item:hover {
  transform: rotate(45deg) scale(1.03);
}
```

---

### Component 3: Pill Filter Navigation Bar
- A grouped bar of rounded status pills displaying active/inactive states.

```html
<nav class="filter-strip" aria-label="Filtros de vista">
  <div class="site-container filter-inner">
    <div class="pill-group">
      <button class="pill-btn" type="button">Track list view</button>
      <button class="pill-btn" type="button">12</button>
      <button class="pill-btn" type="button">Stems</button>
      <button class="pill-btn pill-btn--active" type="button">Vocal library</button>
    </div>
    <div class="pill-group">
      <span class="badge-appstore">Download on App Store</span>
    </div>
  </div>
</nav>
```

```css
.filter-strip {
  padding-block: var(--space-sm) var(--space-md);
}

.filter-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-sm);
}

.pill-group {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background-color: transparent;
}

.pill-btn {
  font-family: var(--font-sans);
  font-size: var(--font-size-xs);
  font-weight: 500;
  border: 1px solid var(--color-border-subtle);
  background: var(--color-bg-base);
  color: var(--color-text-secondary);
  padding: 0.38rem 0.85rem;
  border-radius: var(--radius-pill);
  cursor: pointer;
  transition: all 0.2s ease;
}

.pill-btn:hover {
  border-color: var(--color-text-primary);
  color: var(--color-text-primary);
}

.pill-btn--active {
  background: var(--color-text-primary);
  color: var(--color-text-inverse);
  border-color: var(--color-text-primary);
}

.badge-appstore {
  font-size: var(--font-size-xs);
  font-weight: 500;
  padding: 0.38rem 0.85rem;
  border-radius: var(--radius-pill);
  background: var(--color-text-primary);
  color: var(--color-text-inverse);
}
```

---

### Component 4: Dual Showcase (Tablet + Phone Layout)
- Asymmetrical layout showcasing an iPad/Desktop screen on the left and an iPhone mockup on the right.

```html
<section class="device-showcase-section">
  <div class="site-container">
    <div class="device-grid">
      <div class="device-window">
        <div class="device-screen device-screen--landscape">
          <!-- Mockup landscape content -->
          <div class="ui-mockup-placeholder">Landscape Workspace</div>
        </div>
      </div>
      <div class="device-window">
        <div class="device-screen device-screen--portrait">
          <!-- Mockup mobile app content -->
          <div class="ui-mockup-placeholder">Mobile Track Detail</div>
        </div>
      </div>
    </div>
  </div>
</section>
```

```css
.device-showcase-section {
  padding-block: var(--space-lg);
}

.device-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: var(--space-md);
  align-items: center;
}

.device-screen {
  background: var(--color-bg-surface);
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-device);
  overflow: hidden;
  position: relative;
}

.device-screen--landscape {
  aspect-ratio: 16 / 10;
}

.device-screen--portrait {
  aspect-ratio: 9 / 16;
  max-width: 340px;
  margin-inline: auto;
}

.ui-mockup-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--font-size-sm);
  color: var(--color-text-muted);
}

@media (max-width: 768px) {
  .device-grid {
    grid-template-columns: 1fr;
  }
}
```

---

### Component 5: Feature Cards 4-Column Grid
- Structured cards with a soft-gray outer shell, white inset viewport, bold title, and secondary caption text.

```html
<section class="features-block">
  <div class="site-container">
    <div class="features-matrix">
      
      <article class="feature-tile">
        <div class="feature-inset">
          <div class="inset-preview">Visual / Waveform Mockup</div>
        </div>
        <div class="feature-meta">
          <h3 class="feature-name">Organized stems</h3>
          <p class="feature-caption">Visual multipack track breakdown for rapid stem listening.</p>
        </div>
      </article>

      <article class="feature-tile">
        <div class="feature-inset">
          <div class="inset-preview">Waveform Preview</div>
        </div>
        <div class="feature-meta">
          <h3 class="feature-name">Pinpoint feedback</h3>
          <p class="feature-caption">Leave contextual comments synced to specific track timestamps.</p>
        </div>
      </article>

      <article class="feature-tile">
        <div class="feature-inset">
          <div class="inset-preview">Shared Playlists</div>
        </div>
        <div class="feature-meta">
          <h3 class="feature-name">Sync across artists</h3>
          <p class="feature-caption">Share rough drafts privately before committing to production.</p>
        </div>
      </article>

      <article class="feature-tile">
        <div class="feature-inset">
          <div class="inset-preview">Lossless Audio</div>
        </div>
        <div class="feature-meta">
          <h3 class="feature-name">Lossless playback</h3>
          <p class="feature-caption">Uncompressed playback engine tailored for producers.</p>
        </div>
      </article>

    </div>
  </div>
</section>
```

```css
.features-block {
  padding-block: var(--space-lg);
}

.features-matrix {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-sm);
}

@media (max-width: 992px) {
  .features-matrix {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 540px) {
  .features-matrix {
    grid-template-columns: 1fr;
  }
}

.feature-tile {
  background-color: var(--color-bg-surface);
  border-radius: var(--radius-md);
  padding: 0.75rem;
  display: flex;
  flex-direction: column;
}

.feature-inset {
  background-color: var(--color-bg-surface-elevated);
  border-radius: var(--radius-sm);
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border: 1px solid var(--color-border-light);
  display: flex;
  align-items: center;
  justify-content: center;
}

.inset-preview {
  font-size: var(--font-size-xs);
  color: var(--color-text-muted);
}

.feature-meta {
  padding-top: 0.85rem;
  padding-inline: 0.25rem;
}

.feature-name {
  font-size: var(--font-size-sm);
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 0.2rem;
  letter-spacing: var(--tracking-tight);
}

.feature-caption {
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
  line-height: 1.4;
}
```

---

### Component 6: Editorial Separator & Footnote
- Monospaced / bracketed brand identity dividers.

```html
<div class="editorial-divider">
  <span class="divider-text">[untitled]</span>
</div>

<footer class="site-footer">
  <div class="site-container footer-inner">
    <span class="footer-origin">Made in Brooklyn, NY</span>
    <div class="footer-links">
      <a href="#terms">Terms</a>
      <a href="#privacy">Privacy</a>
      <a href="#contact">Contact</a>
    </div>
  </div>
</footer>
```

```css
.editorial-divider {
  text-align: center;
  padding-block: var(--space-xl);
}

.divider-text {
  font-family: var(--font-mono);
  font-size: var(--font-size-sm);
  letter-spacing: 0.05em;
  color: var(--color-text-primary);
}

.site-footer {
  border-top: 1px solid var(--color-border-subtle);
  padding-block: var(--space-md);
}

.footer-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: var(--font-size-xs);
  color: var(--color-text-secondary);
}

.footer-origin {
  font-weight: 500;
  color: var(--color-text-primary);
}

.footer-links {
  display: flex;
  gap: var(--space-sm);
}

.footer-links a {
  color: var(--color-text-secondary);
  text-decoration: none;
}

.footer-links a:hover {
  color: var(--color-text-primary);
}
```

---

## 4. Master Prompt Instructions for the Agent

When instructed to generate interfaces following this skill:

1. **Strict Zero-Framework Requirement:** Provide pure, self-contained HTML5 and CSS3 (unless the user explicitly requests Tailwind or React).
2. **Token Compliance:** Always begin the CSS declaration with the exact `:root` design token block shown in Section 2.
3. **Responsive Grid Sizing:** Use the 4-column breakdown pattern (`repeat(4, 1fr)` $ightarrow$ `repeat(2, 1fr)` $ightarrow$ `1fr`) for card matrices.
4. **Interactive States:** Add smooth transitions (`0.2s` to `0.4s`) for hover states on discs, buttons, and card surfaces.
5. **No Cluttered Graphics:** Keep visual accents strictly faithful to the editorial audio-hardware theme (conic discs, waveform representations, clean iOS-style insets).