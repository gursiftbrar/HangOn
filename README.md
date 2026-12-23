<p align="center">
  <img width="250" height="250" alt="HangOn-Logo" src="https://github.com/user-attachments/assets/8e286ea1-947b-4652-8d83-61e6960e9806" />
</p>

<h1 align="center">HangOn</h1>

<p align="center">
  <strong>A smarter way to use your MacBook notch.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/macOS-000000?style=flat-square&logo=apple&logoColor=white" />
  <img src="https://img.shields.io/badge/Apple_Silicon-555555?style=flat-square" />
  <img src="https://img.shields.io/badge/Public_Beta-FF9500?style=flat-square" />
</p>

<p align="center">
  <a href="https://github.com/gursiftbrar/HangOn/releases">Download</a> •
  <a href="#features">Features</a> •
  <a href="#installation">Installation</a> •
  <a href="https://github.com/gursiftbrar/HangOn/issues">Feedback</a>
</p>

---

HangOn is a lightweight macOS productivity application that transforms
your MacBook notch into an interactive file shelf. Quickly store, access,
and transfer files without interrupting your workflow or cluttering
your desktop.

## Preview

<p align="center">
  <img src="./assets/HangOn.gif" width="750" alt="HangOn Demo" />
</p>

## Features

- **Interactive Notch** — Hover over your MacBook notch to reveal your shelf.
- **Drag & Drop** — Drag files onto the shelf and retrieve them when needed.
- **Screenshot Detection** — Automatically collect screenshots from a configured folder.
- **Persistent Storage** — Retain saved files between application sessions.
- **Dynamic Animations** — Smooth transitions between collapsed and expanded states.
- **Minimal Interface** — Keep your workspace organized without additional desktop windows.

## Installation

### Download the Beta

1. Visit the [Releases](https://github.com/gursiftbrar/HangOn/releases) page.
2. Download the latest HangOn ZIP file.
3. Extract the downloaded ZIP file.
4. Move `HangOn.app` into your `Applications` folder.
5. Launch HangOn.

### System Requirements

- macOS
- Apple Silicon (M-series)
- MacBook with a display notch recommended

## How to Use

| Action | Result |
| :--- | :--- |
| Hover over the notch | Expand the shelf |
| Drag a file onto the notch | Add the file to your shelf |
| Drag a file out of the shelf | Transfer it to another application |
| Move your cursor away | Collapse the shelf |
| Save a screenshot to the configured folder | Automatically add it to the shelf |

## Built With

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Qt-41CD52?style=flat-square&logo=qt&logoColor=white" />
  <img src="https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" />
  <img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white" />
</p>

| Technology | Purpose |
| :--- | :--- |
| Python | Application logic and file management |
| Qt (PySide6) | Desktop interface and window management |
| React | Frontend components |
| TypeScript | Frontend application logic |
| Vite | Frontend development and bundling |
| PyInstaller | macOS application packaging |

## Architecture

HangOn combines a Python desktop backend with a React and TypeScript
frontend using a custom communication bridge.

- **Python Backend** — Manages file storage, screenshot detection,
  and application state.
- **Qt Window Management** — Handles transparent windows, notch
  positioning, hover interactions, and geometry animations.
- **React Frontend** — Renders interactive shelf components and
  manages user interactions.
- **Communication Bridge** — Enables communication between the
  Python backend and React interface.
- **Persistent Storage** — Maintains shelf contents across
  application restarts.


## Feedback

HangOn is currently in public beta. Bug reports, feature requests,
and feedback are always welcome.

[Report a Bug](https://github.com/gursiftbrar/HangOn/issues/new) ·
[Request a Feature](https://github.com/gursiftbrar/HangOn/issues/new)

## License

Copyright © 2026 Gursift Brar. All rights reserved.

The source code is publicly available for viewing and educational
reference. Redistribution, modification, and commercial use require
prior written permission from the author, except where otherwise
permitted by law or applicable third-party licenses.

---

<p align="center">
  Designed and developed by
  <a href="https://github.com/gursiftbrar">Gursift Brar</a>
</p>
