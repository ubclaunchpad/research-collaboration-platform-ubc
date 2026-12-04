# Changelog

## 0.2.0 - 2026-12-03 (demo)

Prototype build for the Dec 5 demo.

- Add demo screens: UBC email sign-in, profile setup, ranked matches with "why this matched", professor detail and email draft review (`src/screens/`).
- Draft review opens the draft in Outlook or the email app, or copies it. We never send emails.
- Add fake API mode (`VITE_USE_FAKE_API=true`) that runs on the 10 sample researchers, so the screens work without the backend.
- Restyle all screens to match the Figma designs: Inter, design tokens, pill buttons, chips, cards, top navigation and footer.
- Results cards follow the Figma ranked matches screen more closely: shared topics and related paper counts next to the rank, a "Shared topics" line, the newest related paper, a "Why this match?" toggle for more evidence, and a "Sort by" label. No search box, matches still load from the profile.

## 0.1.0 - 2026-10-03

- Initial project setup.
