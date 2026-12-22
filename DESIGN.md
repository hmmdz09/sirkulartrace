# SirkularTrace Design System & Rationale

Dial: ENERGY 2 / RHYTHM 2 / MOTION 1

Reading this as: Clean industrial circular-economy operational ledger and traceability console for factory supervisors, recycling processors, and environmental auditors in Indonesia, dial ENERGY 2 / RHYTHM 2 / MOTION 1.

## 1. Visual Identity & Architectural Rationale (R-05, R-20, R-31)

- **Flat daylight operational ledger (`#F4F7FA` canvas, `#FFFFFF` panels, `1px solid #DCE4EE`)**: Eliminates heavy ambient shadows and generic template gradients in favor of crisp hairline borders and high-density tabular scanability (`tabular-nums`). Shadows are reserved strictly for modal dialogs (`R-12`).
- **Explicit 3-POV Chain Strip (`ThreePovStrip`) & Workflow Bridge (`WorkflowBridgeBar`)**: Connects `POV 1 (Penghasil Limbah) -> POV 2 (Mitra Pengolah & DPP) -> POV 3 (Auditor ESG/Pertek)` directly on `/` and every operational route so judges and operators see how one batch flows across all three roles at a single glance.
- **Role-scoped simplicity (`C-3`, `R-24`)**: Replaces 4 repetitive floating icon-box KPI cards with a single typographic metric strip per screen, paired with varied functional visualizations (`BarChart` material comparisons, segmented mass-balance bar, Confusion Matrix 3x3).
- **Simulation transparency (`R-38`)**: Seeded East Java records carry the compact `Data Simulasi Laboratorium (TKT 3-4)` status chip in the top bar and on seeded DPP records.

## 2. Color Palette & WCAG AA Verification (R-01, R-25, R-29)

Active palette stays strictly within **2 core colors (Deep Slate + Circular Emerald) + 1 warning accent (Industrial Amber)**:

1. **Neutral Ground & Surfaces**:
   - Background canvas: `#F4F7FA` (`16.60:1` with `#0F172A`, `7.05:1` with `#475569`)
   - Panel surface: `#FFFFFF` (`17.85:1` with `#0F172A`, `10.35:1` with `#334155`, `7.58:1` with `#475569`)
   - Inset surface: `#F8FAFC`, Hairline border: `#DCE4EE`
   - Interactive control border: `#7B8CA3` (`3.43:1` non-text contrast against `#FFFFFF`, exceeding WCAG 1.4.11 `3:1`)
2. **Primary Action Accent (Circular Emerald)**:
   - Action fill: `#065F46` (`7.68:1` with `#FFFFFF` text)
   - Hover fill: `#064E3B`
   - Active tint: `#ECFDF5` with `#065F46` ink (`7.29:1`)
3. **B3 Guardrail & Simulation Warning Accent (Industrial Amber)**:
   - Warning surface: `#FEF3C7` with `#92400E` ink (`6.37:1`) and `#D97706` border (`3.19:1` non-text boundary)
4. **Validation Error & Contamination Reject State**:
   - Error surface: `#FEF2F2` with `#991B1B` ink (`7.60:1`) and `#B91C1C` border

## 3. Typography, Radius & Motion (R-06, R-11, R-19, R-32, R-39)

- **Typography**: Local `@fontsource-variable/inter` for clean industrial legibility without network-blocking external font fetches, `.num` (`tabular-nums`) for mass/IDR/CO2e alignment, and `Consolas`/`ui-monospace` reserved strictly for batch codes, DPP codes, and SHA-256 digests.
- **Border radius hierarchy (R-11)**: `12px` (`.card-surface`) for outer structural containers, `8px` (`rounded-lg`) for buttons, inputs, and interactive POV tiles, and `4px` (`rounded`) for status tags — avoiding pill-shaped overuse everywhere.
- **Accessibility & Motion (`MOTION 1`)**: Native `<button>` / `<a href>`, explicit `<label for>`, global `cursor: pointer` / `cursor: not-allowed`, `:focus-visible` `2px solid #065F46` ring, and `prefers-reduced-motion: reduce` support without looping pulses.
