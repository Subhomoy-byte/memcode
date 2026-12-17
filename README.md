<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">Project SM1</h1>

<p align="center">One line: what you built and who it is for.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--0X-f26a1b?style=flat-square" alt="Problem statement" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#the-problem">Problem</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#team">Team</a>
</p>

---

## Demo

| | |
| --- | --- |
| Video (3 minutes) | <link> |
| Live app | <link> |
| Slides (PDF) | [docs/slides.pdf](docs/slides.pdf) |
| Problem statement | PS-0X · <title> ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

## The problem

Who has this problem, what is broken today, and why it matters. Two or three sentences.

## What we built

What the product does, in plain words, and the two or three things a user can do with it.

## How Geniffy is used

| Step | What happens | Code |
| --- | --- | --- |
| Save | What we store in Geniffy, and when | [src/memory/](src/memory/) |
| Return | The later session, or the other tool, that comes back | [file](path/to/file) |
| Retrieve | How memory comes back: briefing(), context() or search() | [file](path/to/file) |
| Continue | What the product does better because it remembers | [file](path/to/file) |

- **Spaces:** one per user, or one shared project space
- **Data:** test or consented data only, each user's memory kept separate, and "Forget me" supported

## Impact

What changes for the user because of this project. Use a number if you can: time saved, steps removed, repeats avoided.

## How it works

![Architecture](docs/architecture.png)

A short note on the flow: frontend, backend, the model and Geniffy.

## Project structure

```
.
├── README.md            # this file
├── .env.example         # every key the app needs, no values
├── .gitignore           # includes .env
├── docs/
│   ├── slides.pdf       # the Buildathon presentation template, filled in
│   └── architecture.png # one diagram of how it works
└── src/
    ├── memory/          # the only code that talks to Geniffy
    ├── app/             # UI, pages or bot handlers
    └── server/          # API routes, agent logic, model calls
```

## Run it locally

```bash
git clone <repo-url>
cd project-sm1
cp .env.example .env    # add GENIFFY_API_KEY and any other keys
npm install && npm run dev   # or your stack's install and start commands
```

Never commit `.env`. Keep `GENIFFY_API_KEY` in server code only.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | |
| Backend | |
| AI model | |
| Memory | Geniffy |

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| | | |
| | | |

## Submission checklist

- [ ] The demo shows save, return, retrieve and continue
- [ ] Geniffy is used in the core flow, with links to the files above
- [ ] The 3-minute video and the slides (PDF) are linked
- [ ] `.env.example` is included and no keys are committed
- [ ] The developer feedback form is submitted

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
