# Slop checklist

Each row: the tell, the fix to aim for, when it is deliberate, and a ripgrep search
(case-insensitive, frontend files). A search finds candidates only. Add a row when the user
names a new tell.

1. **Arrow on every button.** Label alone; arrows only where they mean direction. Deliberate: pagination, next/back.
   `→|&rarr;|ArrowRight|ArrowUpRight|ChevronRight`
2. **Little dots between words.** Layout, spacing or a sentence. Deliberate: one metadata line.
   `·|•|&middot;|&bull;`
3. **Eyebrows over headings.** Delete; let the heading speak. Deliberate: form or table labels.
   `eyebrow|kicker|overline|uppercase.*tracking-(wide|widest)`
4. **Cream background** (*look*). The brand's own surface colour. Deliberate: a brand token.
   `#(faf9f6|f5f1e8|f4f1ea|faf7f2|fdf6e3|f5f0e6)|cream|ivory|beige`
5. **One italic word in the headline.** One style per headline. Deliberate: a quoted title.
   `<h[1-3][^>]*>.*(<em|<i>|italic)`
6. **Sparkle icons.** An icon naming the action, or none.
   `sparkle|✨|wand2?\b|stars?Icon`
7. **Everything in a card** (*look*, count per page). Spacing and rules; cards for separable objects. Deliberate: a grid of comparable items.
   `<Card\b|card`
8. **The word "quiet".** Say the concrete thing. Deliberate: audio or notification settings.
   `\bquiet(ly|er)?\b`
9. **Numbered sections.** Plain headings. Deliberate: a real ordered process.
   `>\s*0[1-9]\b|step-?number|section-?number`
10. **Pulsing green dot.** Static status text; animate only live state. Deliberate: real live status.
    `animate-(ping|pulse)|@keyframes\s+(pulse|ping|blink)`
11. **Blurry glow behind the hero** (*look*). A flat surface or a real image.
    `blur-(2xl|3xl|\[)|filter:\s*blur\(|radial-gradient`
12. **Instrument Serif.** A face chosen for this product. Deliberate: the brand font.
    `instrument.?serif`
13. **Coloured left border.** Background tint, icon or nothing. Deliberate: blockquote, active nav.
    `border-l-(2|4|8|\[)|border-left:\s*\d`
14. **Three icon cards in a row** (open each hit). Show the product; let structure follow content. Deliberate: three real peers, such as plans.
    `grid-cols-3|repeat\(3`
15. **Pill above the headline.** Delete, or move into the copy. Deliberate: a dated announcement.
    `rounded-full.*text-(xs|sm)|\bpill\b|<Badge`
16. **The word "real"** in visible copy. Name what is true and checkable. Deliberate: "real-time".
    `\breal(ly)?\b`
17. **Made-up stats.** Sourced numbers or `{{your number}}`. Deliberate: data from the app.
    `\d+(\.\d+)?\s?(%|x\b|k\+|m\+)|\d[\d,]*\+\s`
18. **Two-word sentences** in visible copy. One full sentence. Deliberate: button or status text.
    `[.>]\s*[A-Z][a-z']+ [a-z']+\.`
19. **Sections fading in on scroll.** Content visible at once. Deliberate: one purposeful reveal.
    `whileInView|IntersectionObserver|data-aos|fade-?(in|up)|animation-timeline`
20. **Dithering** (*look*). A clean surface or real texture. Deliberate: brand artwork.
    `dither|bayer|halftone|feTurbulence|grain|noise`
21. **Gradient defaults and frosted glass.** Solid brand colours and text. Deliberate: a brand gradient.
    `from-(purple|violet|indigo|fuchsia)|linear-gradient|bg-clip-text|text-transparent|backdrop-(blur|filter)`
22. **Fake social proof.** Verified quotes and logos, or remove. Deliberate: verified, with permission.
    `trusted by|testimonial|loved by|avatar-?(stack|group)|logo-?(cloud|wall)`
23. **Emoji icons, tiny mono tags, fake terminals.** One icon set and the body font. Deliberate: code and developer tools.
    `\p{Extended_Pictographic}|font-mono.*(uppercase|text-xs)|terminal|traffic-?light`
24. **Copy tells:** em dashes, "not X, but Y", stock verbs. Plain specific copy (`stop-slop` skill).
    `—|not (just |only )?[^.]{1,40}, but|seamless|elevate|unlock|effortless|supercharge|empower`
