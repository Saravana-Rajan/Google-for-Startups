# HireJays — Frontend

Next.js 15 + App Router frontend skeleton for **HireJays**, a 15-agent autonomous AI hiring & onboarding platform built for the Google for Startups AI Agents Challenge (Track 1, deadline 2026-06-05).

This is a **frontend-only skeleton** — every screen is wired to mock data in `lib/mock-data.ts`. No backend yet.

## Stack

| Layer            | Choice                                  |
| ---------------- | --------------------------------------- |
| Framework        | Next.js 15 (App Router) + React 19      |
| Language         | TypeScript (strict)                     |
| Styling          | Tailwind CSS v4                         |
| Components       | shadcn/ui primitives (hand-scaffolded)  |
| Icons            | lucide-react                            |
| Theming          | next-themes (light + dark + system)     |
| Data fetching    | @tanstack/react-query (provider only)   |
| Editor           | @monaco-editor/react (coding round)     |
| Toasts           | sonner                                  |

Primary brand color: **deep indigo `#4F46E5`** — exposed as `hsl(var(--primary))`.

## Getting started

```bash
npm install
npm run dev
# open http://localhost:3000
```

Other scripts:

```bash
npm run build    # production build
npm run start    # serve the production build
npm run lint     # eslint
```

## Where things live

```
frontend/
├── app/
│   ├── layout.tsx              # root: <Providers/> + globals.css
│   ├── page.tsx                # landing page
│   ├── globals.css             # Tailwind v4 + CSS variables for theming
│   ├── dashboard/              # recruiter surface
│   │   ├── layout.tsx          # sidebar + topbar shell
│   │   ├── page.tsx            # overview (metrics, funnel, activity)
│   │   ├── jobs/
│   │   │   ├── page.tsx        # jobs list
│   │   │   └── [id]/page.tsx   # job detail (JD + Kanban pipeline)
│   │   ├── candidates/
│   │   │   ├── page.tsx        # candidate table
│   │   │   └── [id]/page.tsx   # candidate profile (rounds, resume, decisions)
│   │   └── assets/page.tsx     # asset inventory
│   └── portal/                 # candidate surface
│       ├── layout.tsx
│       ├── page.tsx            # application status, action items, events
│       ├── round/
│       │   ├── mcq/page.tsx    # MCQ test (timer, navigator, radio Qs)
│       │   └── coding/page.tsx # 2-pane Monaco editor + test cases
│       └── documents/page.tsx  # KYC document upload (drag-and-drop)
├── components/
│   ├── ui/                     # shadcn primitives
│   ├── app-sidebar.tsx         # nav for dashboard + portal
│   ├── app-topbar.tsx          # search + theme toggle + notifications
│   ├── theme-toggle.tsx        # light/dark switcher
│   ├── pipeline-funnel.tsx     # reusable funnel chart
│   ├── score-badge.tsx         # green/amber/red score chip
│   ├── agent-avatar.tsx        # colored badge per agent
│   └── providers.tsx           # next-themes + react-query + tooltip + sonner
└── lib/
    ├── utils.ts                # cn(), formatINR(), formatDateDDMMYYYY(), initials()
    └── mock-data.ts            # all India-flavored sample data
```

## shadcn primitives included

`button`, `card`, `badge`, `input`, `table`, `tabs`, `dialog`, `dropdown-menu`,
`sheet`, `sonner`, `avatar`, `tooltip`, `progress`, `separator`, `radio-group`, `label`.

All written by hand — no `npx shadcn add` needed.

## India-flavored UX defaults

- Currency in **₹** with **LPA** suffix for salaries (`formatINR()`)
- Dates as **dd/mm/yyyy** (`formatDateDDMMYYYY()`)
- Phone numbers as `+91 NNNNN NNNNN`
- Mock candidates: Priya Sharma, Vikram Kumar, Anjali Reddy, Rahul Mehta, Kavya Iyer, etc.
- Mock companies: Acme Tech Bangalore, Wipro, Flipkart, Razorpay, Swiggy, Zerodha
- Locations: Bengaluru, Hyderabad, Pune, Chennai, Mysuru, Kochi

## Accessibility

- Semantic landmarks (`<header>`, `<aside>`, `<main>`, `<nav>`)
- `aria-current`, `aria-label`, `aria-live` on interactive controls
- Keyboard navigation throughout — radio groups, tabs, dialogs all use Radix primitives
- Color is never the sole signal (icons + text accompany every status)
- Focus-visible rings on all interactive elements

## What's mocked vs real

- All data is static (in `lib/mock-data.ts`)
- React Query provider is wired up but no `useQuery` calls yet — drop in real fetchers later
- Monaco editor is real (loads via dynamic import, SSR-disabled)
- Drag-and-drop in `/portal/documents` is real but the file is not actually persisted

## Next steps

- Wire dashboard pages to `useQuery({ queryFn: fetchFromHireJaysAPI })`
- Add auth (Clerk / NextAuth) and split `/dashboard` vs `/portal` audiences
- Replace mock pipeline counts with WebSocket subscription for live updates
- Add server actions for document upload + integrate Doc Verifier agent
