# Motion recipes

Plain CSS/JS for the 10 mandatory rules in `SKILL.md`. Adapt to the project's framework, tokens and animation library; if the library already provides a behaviour (tooltip delay group, spring, drag elastic), use it.

## 1. Entrance from 0.97

```css
.enter { transition: opacity .2s ease-out, transform .2s ease-out; }
@starting-style { .enter { opacity: 0; transform: scale(.97); } }
```

## 2. Press feedback

```css
button, [role="button"] { transition: transform .12s ease-out; }
button:active:not(:disabled), [role="button"]:active:not([aria-disabled="true"]) { transform: scale(.97); }
```

## 3. Shake on rejection

```css
@keyframes shake { 20%, 60% { transform: translateX(-6px); } 40%, 80% { transform: translateX(6px); } }
[aria-invalid="true"].shake { animation: shake .4s ease-in-out; }
```

```js
// Restart on every failed attempt, not only the first.
input.classList.remove('shake'); void input.offsetWidth; input.classList.add('shake');
input.setAttribute('aria-invalid', 'true'); // and show the message with role="alert"
```

## 4. Directional stepper

```js
const dir = next > current ? 1 : -1; // mirror for RTL layouts
incoming.animate([{ transform: `translateX(${dir * 100}%)` }, { transform: 'none' }], { duration: 250, easing: 'ease-out' });
outgoing.animate([{ transform: 'none' }, { transform: `translateX(${dir * -100}%)` }], { duration: 250, easing: 'ease-out' });
```

Clip the container (`overflow: hidden`), stack both steps in one grid cell, remove the outgoing one when its animation finishes.

## 5. Accordion to auto height

```css
:root { interpolate-size: allow-keywords; }
.panel { height: 0; overflow: hidden; visibility: hidden; transition: height .25s ease, visibility .25s; }
.panel.open { height: auto; visibility: visible; }
```

`interpolate-size` is not supported in every browser. Where the project's browser targets lack it, use the grid fallback (the inner element needs `min-height: 0; overflow: hidden`):

```css
.panel { display: grid; grid-template-rows: 0fr; transition: grid-template-rows .25s ease; }
.panel.open { grid-template-rows: 1fr; }
```

## 6. Transform, not position

`left: 0 → 200px` becomes `transform: translateX(200px)`. Keep `top` / `left` for static placement only.

## 7. Theme switch without transitions

```js
function setTheme(theme) {
  const off = document.createElement('style');
  off.textContent = '*,*::before,*::after{transition:none!important}';
  document.head.append(off);
  document.documentElement.dataset.theme = theme;
  getComputedStyle(document.body).opacity; // force styles to apply while off
  requestAnimationFrame(() => requestAnimationFrame(() => off.remove()));
}
```

With `next-themes`: `<ThemeProvider disableTransitionOnChange>`.

## 8. Tooltip delay group

```js
let warm = false, cool, pending;
const openTip = (show) => { clearTimeout(cool); pending = setTimeout(() => { warm = true; show(); }, warm ? 0 : 500); };
const closeTip = (hide) => { clearTimeout(pending); hide(); cool = setTimeout(() => (warm = false), 300); };
```

Skip the entrance animation while warm. Keyboard focus must open tooltips too, and Escape must close them. Radix: one shared `Tooltip.Provider` with `delayDuration` and `skipDelayDuration`.

## 9. Spring release with velocity

```js
// x: current offset, v: release velocity in px/s, to: snap target
function spring(x, v, to, apply, k = 300, c = 30) {
  let last = performance.now(), id;
  const step = (now) => {
    const dt = Math.min((now - last) / 1000, 1 / 30); last = now;
    v += (-k * (x - to) - c * v) * dt; x += v * dt;
    if (Math.abs(x - to) < 0.5 && Math.abs(v) < 5) return apply(to);
    apply(x); id = requestAnimationFrame(step);
  };
  id = requestAnimationFrame(step);
  return () => cancelAnimationFrame(id); // cancel when the user grabs again
}
```

Take velocity from the last few pointer samples (about 100 ms), not the whole drag. With reduced motion, jump to the target.

## 10. Rubber band past the end

```js
const rubber = (over, size, c = 0.55) => Math.sign(over) * (1 - 1 / ((Math.abs(over) * c) / size + 1)) * size;
const shown = x > max ? max + rubber(x - max, width) : x < min ? min + rubber(x - min, width) : x;
```

On release, spring back to the nearest bound (recipe 9).
