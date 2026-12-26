# ORION Visual Asset Manifest

All generated assets are stored locally in `src/assets/images/` and bundled by Vite for optimal caching and zero external dependencies.

## Generated Assets (Included)

| Asset | File | Aspect Ratio | Usage |
|---|---|---|---|
| Celestial Data-Network Hero | `src/assets/images/hero-celestial.jpg` | 16:9 | Landing page hero section |
| AI Assistant Orbital Sphere | `src/assets/images/copilot-orb.jpg` | 1:1 | ORION Copilot avatar & landing preview |
| Layered Analytical Surfaces | `src/assets/images/dataset-surfaces.jpg` | 4:3 | Dataset exploration & workspace previews |
| Predictive Trajectories | `src/assets/images/predictive-trajectories.jpg` | 4:3 | Predictive Intelligence & forecasting showcase |
| Celestial Auth Illustration | `src/assets/images/auth-celestial.jpg` | 3:4 | Login & Registration split-screen panel |
| Custom Vector Logo & Favicon | `public/favicon.svg`, `src/components/ui/OrionLogo.tsx` | Vector SVG | Brand mark across app shell, auth, landing, and browser tab |

## Pending Assets (Image Generation Quota Exhausted)

The following additional bespoke illustrations could not be generated during this session because the image-generation model reached its quota limit (`HTTP 429 RESOURCE_EXHAUSTED`). In the UI, these slots use cohesive vector/Three.js visualizations or reuse the matching generated assets above so there are zero broken images.

1. **`orion-constellation-3d.jpg` (16:9)** — Abstract 3D visualization of scattered luminous data points converging into the Orion constellation hourglass shape on a cloud-white (`#F8FAFC`) studio backdrop with cosmic indigo (`#4338CA`), lavender (`#A78BFA`), and emerald (`#10B981`) threads. *(Currently rendered interactively via live Three.js/Canvas starfield in `ConstellationCanvas.tsx`.)*
2. **`storytelling-editorial.jpg` (4:3)** — Floating cream-white glass editorial cards intertwining with indigo, electric blue, and lavender ribbon waveforms and abstract chart silhouettes on `#F8FAFC`.
3. **`empty-workspace.jpg` (4:3)** — Three floating frosted glass plates over `#F8FAFC` with pale periwinkle star dots and a central cosmic indigo diamond node.
4. **`report-generation.jpg` (4:3)** — Stacked translucent white document folios with indigo abstract chart lines, lavender light beams, and an emerald verification prism on `#F8FAFC`.
