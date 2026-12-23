# HangOn Frontend

The React and TypeScript frontend for HangOn, a macOS productivity
application that transforms the MacBook notch into an interactive
file shelf.

## Overview

The frontend provides the interactive shelf interface and communicates
with the Python backend through a custom communication bridge.

## Features

- Interactive file shelf
- Drag-and-drop interactions
- Dynamic file rendering
- Responsive interface components
- Animated UI transitions
- Python backend integration

## Technology Stack

| Technology | Purpose |
| :--- | :--- |
| React | Component-based user interface |
| TypeScript | Type-safe application logic |
| Vite | Development server and production bundling |
| CSS | Styling, layouts, and animations |
| Oxlint | Code quality and static analysis |

## Getting Started

### Prerequisites

- Node.js
- npm

### Install Dependencies

```bash
cd frontend
npm install
```

### Run Development Server

```bash
npm run dev
```

### Build for Production

```bash
npm run build
```

### Run Linter

```bash
npm run lint
```

## Backend Integration

The frontend communicates with the Python and Qt (PySide6)
backend through a custom bridge.

The backend handles:

- File storage and persistence
- Screenshot detection
- Native window management
- Notch positioning and resizing
- macOS filesystem interactions

The frontend handles:

- Rendering shelf contents
- User interactions
- Visual feedback
- Component styling and layout

Full desktop functionality requires the Python backend.

## Main Project

For application installation, demonstrations, and release downloads,
visit the [HangOn repository](../README.md).

---

Developed by [Gursift Brar](https://github.com/gursiftbrar).
