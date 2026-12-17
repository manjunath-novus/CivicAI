# CivicAI Frontend

The CivicAI frontend is a React and TypeScript application built with Vite.

It provides the web interface for citizens, administrators and municipal officers to interact with CivicAI.

## Prerequisites

- Node.js compatible with the project dependencies.
- npm.

## Installation

From the repository root:

```bash
cd frontend
```

Install dependencies using the committed lockfile:

```bash
npm ci
```

`npm ci` performs a clean dependency installation based on `package-lock.json`.

## Development Server

Start the Vite development server:

```bash
npm run dev
```

Vite prints the local development URL in the terminal.

Open that URL in your browser to access the frontend.

## Running Tests

Execute the frontend test suite:

```bash
npm test
```

The frontend tests use the project's configured testing tools.

## Linting

Run frontend lint checks:

```bash
npm run lint
```

Resolve lint errors before submitting changes.

## Production Build

Generate the production frontend build:

```bash
npm run build
```

The generated production assets are written to the configured Vite build output directory.

## Development Workflow

Before submitting frontend changes, run:

```bash
npm ci
npm test
npm run lint
npm run build
```

Ensure the frontend tests pass, lint checks report no errors and the production build completes successfully.