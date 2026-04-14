```markdown
# Design System Specification: The Architectural Intelligence (AI) Framework

## 1. Overview & Creative North Star

### Creative North Star: "The Digital Curator"
This design system moves beyond the "utility dashboard" aesthetic to embrace the role of an elite digital curator. In the context of AI-driven code review, the UI must feel as precise as a compiler but as sophisticated as a high-end editorial journal. We achieve this through **Intentional Asymmetry** and **Tonal Depth**. 

Instead of a rigid, boxed-in grid, we use expansive breathing room and overlapping surfaces to suggest a fluid, intelligent workspace. By prioritizing content over containers, we ensure that the most critical technical data—the code—remains the protagonist of the experience.

---

## 2. Colors & Surface Philosophy

The palette is rooted in deep, atmospheric slates, punctuated by high-chroma "Electric" accents. 

### The "No-Line" Rule
**Explicit Instruction:** Designers are prohibited from using 1px solid borders for sectioning or layout containment. 
Boundaries must be defined solely through:
- **Background Color Shifts:** Use `surface_container_low` against `surface` to define a sidebar.
- **Tonal Transitions:** Use a 2px vertical gradient "bar" on the left of an active item rather than a full box.
- **Negative Space:** Rely on the `spacing-8` or `spacing-12` tokens to separate logical groups.

### Surface Hierarchy & Nesting
Treat the UI as a series of physical layers—like stacked sheets of obsidian glass.
- **Base Level:** `surface` (#0b1326) – The infinite canvas.
- **Section Level:** `surface_container_low` (#131b2e) – For primary content regions.
- **Component Level:** `surface_container_highest` (#2d3449) – For elevated cards or popovers.
*Example: A code snippet card (`surface_container_highest`) should sit inside a review panel (`surface_container_low`), which sits on the global background (`surface`).*

### The "Glass & Gradient" Rule
To escape the "flat" look, use Glassmorphism for floating elements (modals, tooltips, dropdowns). 
- Use semi-transparent surface colors with a `backdrop-filter: blur(20px)`.
- **Signature Textures:** For primary CTAs, apply a linear gradient from `primary` (#c0c1ff) to `primary_container` (#8083ff) at a 135° angle. This adds a "lithographic" soul to the interface.

---

## 3. Typography

The typography scale balances the structural authority of **Space Grotesk** with the utilitarian precision of **Inter**.

- **Display & Headlines (Space Grotesk):** Used for high-level data points (e.g., "98% Code Quality"). The wide apertures and geometric shapes convey "Modern Intelligence."
- **Titles & UI (Inter):** Used for functional navigation and labels. Its neutrality ensures it doesn't compete with the code.
- **Technical Data (JetBrains Mono/Fira Code):** Every piece of logic, file path, or hash must use the monospace font to signal "Developer First" intent.

**Editorial Tip:** Use `display-lg` for single, impactful metrics. Don't be afraid of massive type—it creates an authoritative hierarchy that a standard 16px bold header cannot achieve.

---

## 4. Elevation & Depth

### The Layering Principle
Depth is achieved by "stacking" the surface-container tiers. For instance, an "AI Suggestion" card should not have a border; it should be `surface_container_lowest` nested inside a `surface_container` area, creating a "recessed" or "carved" look.

### Ambient Shadows
If an element must float (e.g., a context menu):
- **Blur:** 40px - 64px.
- **Opacity:** 4% - 8%.
- **Color:** Use `surface_tint` (#c0c1ff) instead of pure black to create a natural, "glowing" ambient light effect.

### The "Ghost Border" Fallback
If accessibility requires a container edge, use a **Ghost Border**:
- **Token:** `outline_variant` (#464554).
- **Opacity:** 15% Max.
- **Constraint:** Never 100% opaque.

---

## 5. Components

### Primary Actions (Buttons)
- **Primary:** Gradient fill (`primary` to `primary_container`). Border-radius: `md` (0.75rem). Soft glow on hover using `primary` shadow at 10% opacity.
- **Secondary:** Ghost style. No background, `outline_variant` Ghost Border.
- **Tertiary:** Text-only with an `underline` on hover.

### Code Review Cards
- **Rule:** Forbid divider lines. 
- **Execution:** Separate "Current Code" from "Suggested Code" using a background shift from `surface_container` to `surface_container_high`. Use `spacing-4` as the internal gutter.

### AI Insight Chips
- **Success:** `secondary` (#4edea3) text on a 10% opacity `secondary_container` background.
- **Critical:** `tertiary_container` (#ff516a) text on a 10% opacity `tertiary_fixed` background.
- **Radii:** Always `full` (9999px) for chips to contrast against the `md` radius of cards.

### Input Fields
- **Default State:** `surface_container_highest` background, no border.
- **Active State:** 1px "Ghost Border" using `primary`. 
- **Typography:** Placeholder text must be `on_surface_variant` at 50% opacity.

### Specialized Component: The "Review Diff"
Use a split-pane layout where the "Old" code sits on `surface_dim` and the "New" code sits on `surface_container_low`. This subtle shift in darkness is more sophisticated than the traditional red/green block backgrounds.

---

## 6. Do’s and Don’ts

### Do
- **Do** use `spaceGrotesk` for all numerical data and headers to maintain the "Editorial" feel.
- **Do** allow elements to overlap. A floating AI action button can slightly overlap a code block's edge to create depth.
- **Do** use `Emerald` (#10B981) sparingly. It is a reward, not a decoration.

### Don't
- **Don't** use 1px solid dividers (e.g., `<hr>`). Use `spacing-10` of empty space instead.
- **Don't** use pure black (#000000). Always use the `surface` or `surface_container_lowest` tokens to maintain the "Slate" developer vibe.
- **Don't** use sharp 0px corners. This is a high-tech platform, not a 1990s terminal. Stick to the `md` (0.75rem) default.
- **Don't** crowd the interface. If a screen feels "dense," increase the `surface` area between components rather than shrinking the text.