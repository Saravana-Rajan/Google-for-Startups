# HireJays — Project Spec (LOCKED)

> **Project codename:** HireJays
> **Track:** 1 (Build — Net-New Agents)
> **Submission deadline:** 2026-06-05 5:00 PM PT
> **Locked date:** 2026-05-05

---

## 🎯 One-line pitch

> **HireJays is your fully autonomous AI hiring team — from sourcing on LinkedIn/Naukri to onboarding on Day 1 — powered by 15 collaborating agents on Google Cloud.**

## The problem

Hiring 1 mid-level developer in India today:
- **Time:** 30–45 days
- **Cost:** ₹2,00,000+ (recruiter fees, lost productivity, candidate drop-off)
- **People involved:** 3 HR coordinators + 4–5 interviewers
- **Failure rate:** ~30% of hires don't work out within 6 months

## The product

A multi-agent system that runs the entire hiring funnel **autonomously**:

```
SOURCING → MCQ → CODING → AI INTERVIEW 1 → AI INTERVIEW 2 → HR + SALARY
       → OFFER → ASSET ASSIGN → DOC COLLECT → DAY-1 BRIEFING
```

Result: **4 hours, ₹500, ZERO HR humans** per hire.

## The wow moments (what judges remember)

1. ⭐⭐⭐⭐⭐ **AI Avatar conducts live video interview** (HeyGen + Gemini Live)
2. ⭐⭐⭐⭐⭐ **15-agent architecture** working in parallel
3. ⭐⭐⭐⭐ **Cheat detection during MCQ/coding** (webcam + tab + typing patterns)
4. ⭐⭐⭐⭐ **Document verification by Gemini multimodal** (Aadhar/PAN auto-verified)
5. ⭐⭐⭐⭐ **Asset auto-assignment from live inventory**
6. ⭐⭐⭐⭐ **Voice salary negotiation** with the avatar

---

## 🏗️ The 15 Agents

| # | Agent | Stage | What it does | Tools / MCP |
|---|---|---|---|---|
| 1 | **Coordinator** | All | Tracks each candidate through the funnel, routes work, handles escalations | ADK orchestration |
| 2 | **JD Refiner** | Pre-1 | Takes a brief like "3yr Python dev" → expands to required skills, location, experience, must-haves | Gemini |
| 3 | **Multi-Source Sourcer** | 1 | Hits LinkedIn + Naukri RSS + Email inbox + GitHub in parallel | Apify (LinkedIn), Naukri RSS, Gmail MCP, GitHub MCP |
| 4 | **Resume Scorer** | 1 | Reads each PDF resume, scores 0-100 vs JD with reasoning | Gemini multimodal |
| 5 | **MCQ Test Engine** | 2 | Generates Q's, runs the test UI, grades, scores | Custom UI + Gemini |
| 6 | **Cheat Detector** | 2,3 | Watches webcam (eye gaze), tab switches, typing rhythm during tests; flags risk | Browser API + Gemini multimodal vision |
| 7 | **Coding Test Engine** | 3 | Picks problems, runs candidate code via Judge0, scores by test cases | Judge0 API + Gemini |
| 8 | **Auto-Notifier** | 2,3,4,5,6 | Drafts + sends shortlist/reject emails INSTANTLY after each round | SendGrid + Gemini |
| 9 | **Scheduler** | 4,5,6 | Books interview slot in candidate calendar | Google Calendar MCP |
| 10 | **Tech Interviewer 1 — "Arjun"** | 4 | Video avatar, technical questions (Python, fundamentals) | HeyGen Streaming + Gemini Live |
| 11 | **Tech Interviewer 2 — "Vikram"** | 5 | Different avatar/persona, system design + architecture | HeyGen Streaming + Gemini Live |
| 12 | **HR + Salary Negotiator — "Ananya"** | 6 | Behavioral + voice salary negotiation | HeyGen Streaming + Gemini Live |
| 13 | **Offer Generator** | 7 | Generates personalized offer letter PDF + sends with e-sign link | DocuSign + Gemini |
| 14 | **Asset Assigner** | 8 | Picks from Firestore inventory, decrements stock, notifies candidate | Firestore + custom |
| 15 | **Document Verifier + Day-1 Briefer** | 9,10 | Verifies Aadhar/PAN/bank docs via Gemini multimodal; generates personalized Day-1 welcome email | Gemini multimodal + SendGrid |

---

## 🛠️ Tech stack (LOCKED)

| Layer | Tool | Status |
|---|---|---|
| **Agents** | Google ADK (Python) | ✅ Mandatory |
| **LLM** | Gemini 2.5 Flash (dev) + Pro (demo) via Vertex AI | ✅ Mandatory |
| **Backend** | FastAPI on Cloud Run | ✅ Mandatory infra |
| **Frontend** | Next.js + Tailwind + shadcn/ui on Cloud Run | ✅ Locked |
| **Database** | Firestore | ✅ Locked |
| **File storage** | Cloud Storage | ✅ Locked |
| **AI Avatar** | HeyGen Streaming Avatar API | ✅ Locked (free trial) |
| **Voice (avatar speaking + listening)** | Gemini Live API | ✅ Locked |
| **Code execution (coding test)** | Judge0 (RapidAPI free tier OR self-host on Cloud Run) | ✅ Locked |
| **Email** | SendGrid (100/day free) | ✅ Locked |
| **E-signature** | DocuSign developer free tier OR custom confirm-link | ✅ Locked |
| **Secrets management** | **Cloud Build env vars** (NOT Secret Manager — user directive) | ✅ Locked |
| **LinkedIn scraping** | Apify (free credits) | ✅ Locked |
| **Naukri data** | Public RSS feed | ✅ Locked |

---

## 👤 Avatar personas

| Avatar | Role | Personality | Voice |
|---|---|---|---|
| **Arjun** | Tech Interviewer 1 | Sharp, technical, focused — Python fundamentals & coding deep-dive | Male, Indian English, mid-pitch |
| **Vikram** | Tech Interviewer 2 | Analytical, slightly intense — system design + architecture | Male, Indian English, lower pitch |
| **Ananya** | HR Round + Salary Negotiator | Warm, professional, friendly but firm — closes deals | Female, Indian English, confident |

---

## 📊 Demo storyboard (90 seconds, locked)

```
[0:00] HOOK — "0 HR people. 4 hours. ₹500. Watch."
[0:08] SOURCING — split-screen 4 panels populating: LinkedIn(12) + Naukri(24) + Email(8) + GitHub(5) → 47 unique
[0:18] MCQ TEST — score appears + 🚨 cheat alert: "Tab switched 4x → CHEATING RISK: HIGH"
[0:30] CODING TEST — 2 problems, all test cases pass green
[0:42] ⭐ AVATAR INTERVIEW — Arjun conducts live video, candidate camera ON
[1:02] HR ROUND — Ananya negotiates salary live with voice ("I want 14 LPA" → "Done. 14 LPA.")
[1:15] OFFER → ACCEPT (PDF + e-sign)
[1:25] ASSETS auto-assigned — Laptop L-047, stock decrements visibly
[1:35] DOC UPLOAD — Aadhar verified by Gemini multimodal in 2 seconds
[1:45] DAY-1 EMAIL appears in candidate inbox
[1:55] CTA — "HireJays. Built on Google ADK + Gemini + Cloud Run."
```

---

## 📅 30-day build plan

| Week | Window | Focus | Deliverable |
|---|---|---|---|
| **W1** | May 6 – May 12 | Foundation: ADK setup, Coordinator, Firestore schema, frontend skeleton, sourcing agents (LinkedIn + Naukri), Resume Scorer | Sourcing pipeline working end-to-end; candidates appear in dashboard |
| **W2** | May 13 – May 19 | MCQ Test + Coding Test (Judge0) + **Cheat Detector** + Auto-Notifier + Scheduler | Candidate can take both tests, get auto-emailed shortlist/reject |
| **W3** | May 20 – May 26 | ⭐ All 3 avatar interviewers (Arjun/Vikram/Ananya) — HeyGen Streaming + Gemini Live integration. Voice salary negotiation. | Live video interview works end-to-end with avatar speaking |
| **W4** | May 27 – Jun 2 | Offer + Asset Assigner + Doc Verifier + Day-1 Briefer; UI polish; record demo video; write pitch | Full pipeline working; demo recorded |
| **Buffer** | Jun 3 – Jun 5 | Bug fixes, demo re-record (multiple takes), architecture diagram, GitHub README, submission write-up | **Submit by Jun 5, 5 PM PT** |

---

## 💰 Budget

| Service | Free coverage | Expected spend |
|---|---|---|
| Google Cloud (Gemini + Cloud Run + Firestore + Storage) | $500 hackathon credit | $0 out-of-pocket |
| HeyGen avatar | Free trial | $0 |
| Apify scraping | Free credits | $0 |
| SendGrid email | 100/day free | $0 |
| Judge0 code execution | Free tier or self-host | $0 |
| **TOTAL** | | **~$0–$30** |

---

## 🚀 Submission deliverables (per hackathon rules)

| Deliverable | Status |
|---|---|
| Public GitHub repo URL | ✅ `https://github.com/Saravana-Rajan/Google-for-Startups.git` |
| 1–2 minute demo video | ⏳ to record (Week 4) |
| Project description with **architecture diagram** | ⏳ Week 4 |
| Track 1 selected | ✅ |
| Built between Apr 22 – Jun 5, 2026 | ✅ (starting May 6) |

---

## 🎯 What "winning" looks like

- **Overall Grand Prize:** $15,000 + $10,000 GCP credits + Bay Area trip + virtual coffee with Addy Osmani
- **Best of Theme (Build):** $10,000 + $7,500 GCP credits + Bay Area trip
- **Regional Winner (APAC):** $5,000 + $2,500 GCP credits

We're a strong contender for **Best of Theme (Build)** at minimum, given the architecture depth + business case clarity.
