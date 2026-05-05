# Official Rules — Google for Startups AI Agents Challenge

> **Source PDF:** https://s3.amazonaws.com/devpost-public/Google/DfT/Google%20for%20Startups%20AI%20Agents%20Challenge%20Rules.pdf
> **Fetched:** 2026-05-05
> **Pages:** 15
> **Title in PDF metadata:** *Google for Startups AI Agents Challenge Rules FINAL*

> ⚠️ This is a **legal document**. The text below has been transcribed verbatim from the official PDF for our reference. **Always re-check the original PDF before relying on these terms in any submission decision.** The PDF lives at the URL above and is also saved locally as a binary copy.

---

> NO PURCHASE NECESSARY TO ENTER OR WIN. VOID WHERE PROHIBITED. CONTEST IS OPEN TO EVERYONE EXCEPT FOR RESIDENTS OF ITALY, QUEBEC, CRIMEA, CUBA, IRAN, SYRIA, NORTH KOREA, SUDAN, BELARUS, RUSSIA, AND OR AS LISTED AS INELIGIBLE IN THE ELIGIBILITY SECTION BELOW.
>
> ENTRY IN THIS CONTEST CONSTITUTES YOUR ACCEPTANCE OF THESE OFFICIAL RULES.

> Google for Startups AI Agents Challenge (the "Contest") is a skill contest where Google will share specific challenges set forth in these Rules as well as in the Devpost page for this Contest, and participants must develop solutions to one of the challenges. The solution that you develop and submit will be evaluated by judges, who will choose the winner(s) in accordance with these Official Rules.

## 1. BINDING AGREEMENT

In order to enter the Contest, you must agree to these Official Rules ("Rules"). Submission of an entry constitutes agreement. The Rules form a binding legal agreement between you and Google with respect to the Contest.

## 2. SPONSOR & ADMINISTRATOR

- **Sponsor:** Google LLC ("Google" or "Sponsor"), a Delaware corporation, 1600 Amphitheater Parkway, Mountain View, CA 94043, USA.
- **Administrator:** Devpost, Inc. ("Devpost" or "Administrator"), 250 Broadway, 24 Floor, New York, NY 10007.

## 3. ELIGIBILITY

To be eligible you must:
1. Be above the age of majority in your country, state, province or jurisdiction of residence (or at least **20 years old in Taiwan**) at time of entry.
2. **Not** be a resident of Italy, Quebec, Crimea, Cuba, Iran, Syria, North Korea, Sudan, Belarus, Russia, or any country designated by the U.S. Treasury Office of Foreign Assets Control.
3. Not be a person/entity under U.S. export controls or sanctions.
4. Have access to the Internet as of **April 20, 2026**.

**Ineligible parties:**
- Google / Devpost employees, Google Developer Experts (GDEs), interns, contractors, official office-holders.
- Web Developer Experience Community Group (WebDX CG) members.
- Anyone involved in design/production/promotion/execution of the Contest, plus their parent companies, subsidiaries, affiliates, immediate family, household members.
- Government employees whose participation creates a real or apparent conflict of interest.

If entering as part of a company / on behalf of an employer, the rules bind both you and your employer. If acting within scope of employment, you warrant the employer has full knowledge and has consented.

## 4. CONTEST PERIOD

- **Contest begins:** 9:00 A.M. PT, **April 22, 2026**
- **Contest ends:** 5:00 P.M. PT, **June 5, 2026**

> Entrants are responsible for determining the corresponding time zone in their respective jurisdictions.

### Dates and Timing
| Phase | Window |
|---|---|
| Submission Period | April 22, 2026 (9:00 A.M. PT) – **June 5, 2026 (5:00 P.M. PT)** *(rules PDF says "April 22, 2025" but this is a typo — period began 4/22/2026)* |
| Judging Period | June 11, 2026 (9:00 A.M. PT) – June 18, 2026 (5:00 P.M. PT) |
| Winners Announced | On or around **June 22, 2026 (10:00 A.M. PT)** |

## 5. HOW TO ENTER

NO PURCHASE NECESSARY. Visit the Contest Site: `https://devpost.team/google-cloud-for-startups/hackathons/3197`.

To access and submit:
- Get a **Devpost for Teams** account (free).
- Get access to **Google Cloud developer tools** — either:
  - Sign up for a no-cost trial at https://cloud.google.com/free, **or**
  - Use an existing Google Cloud account; one member of your organization may request **$500 in Google Cloud credits**.
- Credits should be approved within **72 business hours** of confirmation. Provision of credits is at Google's discretion. **You are responsible for any fees beyond the $500 credit.**
- Entry constitutes consent for Sponsor and Devpost to collect/maintain personal info for operating and publicizing the Contest.
- Create a project in line with the Project Requirements (Section 6).
- Submit your project to the Contest Site during the Contest Period.

## 6. SUBMISSION REQUIREMENTS

### What to Create

> Entrants must build an autonomous system that actually moves the needle for your startup.

### Challenge Tracks

#### Track 1: Build (Net-New Agents)
> Start with a blank canvas and a complex business problem. In this track, you will leverage the Agent Development Kit (ADK)—or your preferred open-source framework like LangChain or CrewAI—to architect a net-new autonomous agent. Your goal is to move from static code to declarative intent. Show us how your agent uses the **Model Context Protocol (MCP)** to securely connect to external tools, gather context, and execute tasks autonomously.

#### Track 2: Optimize (Existing Agents)
> Got an agent that works in a sandbox but struggles with the edge cases of the real world? This track is about treating AI quality as a rigorous engineering discipline. Bring your existing experimental agent and use our new optimization tools. You will stress-test multi-step reasoning, debug stalled logic, and programmatically refine your system instructions to achieve production-grade reliability and enterprise scale.

#### Track 3: Refactor for Google Cloud Marketplace & Gemini Enterprise
> Got an existing agent that is ready for prime time? This track is dedicated to taking your current, functional agents and refactoring their architecture to meet the requirements of the Google Cloud ecosystem. This is your opportunity to transform an MVP into a scalable, monetizable asset prepped for listing on the Google Cloud Marketplace and within Gemini Enterprise.

To successfully refactor for Track 3, your final build must meet:
- **B2B Focus:** Agent's core function must solve a clear B2B challenge.
- **Cloud-Native Runtime:** Migrate the agent's runtime natively to Google Cloud (e.g., **Agent Engine, GKE, or Cloud Run**).
- **Vertex-Powered Intelligence:** Reasoning engine must be on **Gemini, or a third-party LLM deployed exclusively through Vertex AI**.
- **A2A Interoperability:** Communication layer must use the **Agent-to-Agent (A2A) protocol** for discovery and coordination with other enterprise agents.

### Key Considerations for Participants

- **NOTE: Gemini on Google AI Studio is *not* available for credit usage.** *(use Vertex/Cloud, not AI Studio for credit-funded work)*
- Focus on the design and orchestration of interactions between multiple agents using the ADK.
- Focus on the deployment of your multi-agent system on Agent Engine.
- Clearly articulate a compelling business use case.
- Strategically employ **Grounding** (Vertex AI Search, Google Search, Google Maps, private data) and **RAG** (Vertex AI Search or custom).
- Demonstrate how agent collaboration leads to a more powerful solution than a single agent.

### Mandatory Technologies

Your project must be built using Google's agent platform, specifically incorporating:
- **Intelligence:** The Gemini API or a third-party LLM deployed exclusively through **Vertex AI**.
- **Orchestration:** The newly launched Agent Development Kit (ADK), or a supported open-source framework (e.g., LangChain, CrewAI) managed on the platform.
- **Infrastructure:** Google Cloud deployment (e.g., **Agent Engine Runtime, Cloud Run, or GKE**).

> ⚠️ **Wording difference vs Devpost site:** The official rules say "deployed exclusively through Vertex AI" while the Devpost page says "Agent Platform". Treat **Vertex AI** as the authoritative term — the rules govern.

### Project rules

- **Project Team:** May submit as individual, team, or on behalf of an organization. All team members must be Eligible Individuals. One person is appointed Representative.
- **Functionality:** Must install/run consistently on its target platform; must function as depicted in video/text.
- **NEW PROJECTS ONLY:** Project must be **newly created during the Contest Period**. Must be your original creation, not a modification of pre-existing work.
- **Third-Party Integrations:** Must be authorized; must be disclosed in submission description.
- **Testing:** Must provide a working Project link (website, demo, or test build). If private, include login credentials. Must be free of charge for judges until Judging Period ends.
- **Hardware:** If running on proprietary/non-public hardware, sponsor may require physical access.
- **Language:** Must support English at minimum; non-English submissions need English translation of video, description, testing instructions, and all materials.
- **Multiple Submissions:** Allowed if substantially different (sole discretion of Sponsor + Devpost).
- **Submission Ownership:** Must be original work, solely owned by Entrant, must not violate IP rights of others.

### Intellectual Property

- Submission must be **(a)** your or your team/org's original work product, **(b)** solely owned by you/team/org with no other person/entity having rights, **(c)** not violating IP rights of others.
- Entrant may contract a third party for technical assistance provided the components are solely the Entrant's work product and the Entrant owns all rights.
- Entrant may submit using open source software/hardware, provided OSS licenses are complied with **and** the submission **enhances and builds upon** the OSS — must add value, not just use.

### Financial or Preferential Support

- Project **must not** have been developed (or derived from a project developed) with financial or preferential support from Sponsor or Administrator.
- Includes: prior funding, projects under contract, prior commercial license. Sponsor may disqualify projects creating real or apparent conflict of interest.

### Submission Requirements

Entries must include:
- Project built with required developer tools meeting Submission Requirements above.
- **Select one challenge track** representing the project. Sponsor reserves right to reassign.
- A **text description** that includes: features and functionality summary, technologies used, info about other data sources, **architecture diagram** showing tech interactions, findings/learnings.
- A **URL to your code repository** (must be public for judging access). Code remains private from other startups, only viewed during judging.
- A **1–2 minute demonstration video** of the Project, that:
  - Shows the Project functioning on the platform(s) it was built for.
  - Should not exceed 2 minutes (only first 2 min evaluated if longer).
  - Conforms to Contest site technical requirements.
  - In English or includes English subtitles.

Disallowed content:
- Derogatory, offensive, threatening, defamatory, libelous, sexual, profane, indecent, slanderous, discriminatory.
- Anything unlawful or violating local/state/federal regulations.
- Third-party advertising, slogans, logos, trademarks, sponsorship implication.
- Anything violating third-party publicity, privacy, or IP rights.

## 7. SUBMISSION MODIFICATIONS

- **Drafts:** Save draft versions on Devpost portfolio before submission deadline.
- After submission deadline ends — no changes to Submission, but you may continue updating the Project in your Devpost portfolio.
- Sponsor may permit modifications post-deadline only for IP or PII removal.

## 8. JUDGING

- Judging period: on or about **June 4, 2026 through June 11, 2026**. *(Note: this slightly overlaps the dates given in Section 4, which is June 11 – June 18. Section 4 dates appear authoritative.)*
- Judges: panel selected by Sponsor. May be employees of Sponsor or third parties; may not be listed individually; may change.
- Judging may have multiple rounds.

### Judging Criteria
| Weight | Criterion | What it asks |
|---:|---|---|
| **30%** | Technical Implementation | How well is the solution technically executed? Is the code clean, efficient, well-documented? How effectively does the project utilize the **core concepts of Agent Development Kit**? |
| **30%** | Business Case | How compelling is the solution? What is the impact on your startup or your customer base? |
| **20%** | Innovation and Creativity | How novel and original is the idea? Does it address a significant problem or create a unique solution? |
| **20%** | Demo and Presentation | Is the problem clearly defined, and is the solution effectively presented through demo and documentation? Have they explained how they used ADK and relevant tools? Have they included an **architectural diagram**? |

- **Tie-breaking:** Compare scores on each criterion in the order listed. If still tied, judges vote.
- A **maximum of one prize per Submission**.
- If no entries are received for a region, no prize is awarded.

### Winner verification

- **Potential winners selected on or around June 15, 2026.** May be notified by email.
- Must respond to notification attempt within **2 days** of first attempt.
- Must sign and return Declaration of Eligibility, Liability and Publicity Release within **2 days** of notification or forfeit prize.

## 9. PRIZES

| Winner | Prize | Quantity | Eligible |
|---|---|---:|---|
| **Overall Grand Prize** | $15,000 USD + $10,000 in Google Cloud Credits (with Cloud Billing Account) + Virtual Coffee with **Addy Osmani** and Google Cloud Experts + VIP Tickets to Google event in Bay Area + Social Promo on Google social channels | 1 | Top scoring project |
| **Best of Each Theme** | $10,000 USD + $7,500 in Google Cloud Credits + Virtual Coffee with Addy Osmani and Google Cloud Experts + VIP Tickets to Google event Bay Area + Social Promo | 3 | Top scoring project in each theme (Build, Optimize, Refactor) |
| **Regional Winners** | $5,000 USD + $2,500 in Google Cloud Credits + Virtual Coffee with Addy Osmani and Google Cloud Experts + Social Promo | 2 | Top scoring project in each region (APAC & EMEA) |

> Each Project is eligible for up to **one (1) Prize**.

### Terms applicable to all prizes

- Cash Prizes payable to winner if individual; to Representative if team; to organization if organization.
- Required Forms must be returned within **10 business days**.
- Prizes delivered within **60 days** of completed Required Forms.
- Non-cash prizes are not redeemable for cash.
- Sponsor may substitute prize of equal/greater monetary value if a prize cannot be awarded.

## 10. FEES & TAXES

- Winners responsible for fees and taxes (federal, state/provincial, local).
- US residents may need W-9; other countries may need W-8BEN.
- Sponsor/Devpost/Prize provider reserves right to withhold portion to comply with tax laws.

## 11. GENERAL CONDITIONS

All federal, state, provincial and local laws apply. Google reserves right to disqualify any entrant for cheating, deception, unfair playing practices, or harassment.

## 12. INTELLECTUAL PROPERTY RIGHTS

- **As between Google and the entrant, all Submissions remain the IP of the individuals or organizations that developed them.**
- Entrant retains ownership of all IP and industrial property rights (including moral rights) in any project materials/videos.
- **As a condition of entry, entrant grants Google a perpetual, irrevocable, worldwide, royalty-free, and non-exclusive license** to use, reproduce, adapt, modify, publish, distribute, publicly perform, create derivative works from, and publicly display such Project(s):
  1. To allow Google and Judges to evaluate the Project, **and**
  2. In connection with **advertising and promotion** via communication to the public — including making screenshots, animations, and video clips available for promotional purposes.

## 13. PRIVACY

Google may collect/store/share/use PII provided during registration and contest, including name, mailing address, phone number, email address. Used per Google Privacy Policy (`http://www.google.com/policies/privacy/`).

- Information may be transferred outside country of residence (including USA).
- Failure to provide mandatory data may result in disqualification.

## 14. PUBLICITY

Entrant consents to promotion/display of Submission, plus use of personal info (name, likeness, photograph, voice, opinions, comments, hometown, country of residence) for promotional purposes — worldwide, no further payment, in any existing or new media.

## 15. WARRANTY, INDEMNITY AND RELEASE

- Entrants warrant Submissions are their own original work and they have right to submit and grant licenses.
- Entrants agree NOT to submit material infringing third-party rights or violating laws.
- Entrant indemnifies Contest Entities against all liability/claims/damages from the Submission.
- Entrant releases Google from liability for: malfunction of Contest Site, error in collection/processing/retention, typographical/printing errors.

## 16. ELIMINATION

False information about identity/address/phone/email/ownership/non-compliance may result in immediate elimination.

## 17. INTERNET

Contest Entities not responsible for malfunction, lost/damaged/incomplete submissions due to system errors, network connections, equipment, traffic congestion, etc.

## 18. RIGHT TO CANCEL, MODIFY OR DISQUALIFY

Google reserves right to cancel, terminate, modify, suspend Contest if it cannot run as planned (virus, bugs, tampering, fraud, technical failures). Reserves right to disqualify tampering entrants.

## 19. NOT AN OFFER OR CONTRACT OF EMPLOYMENT

Submitting/winning does **not** create employment, agency, fiduciary, or implied-in-fact contract relationship with Google or Contest Entities.

## 20. FORUM AND RECOURSE TO JUDICIAL PROCEDURES

- Governed by **State of California, USA** laws (excluding conflict of law rules).
- Severability clause for invalid provisions.
- Right to litigate, seek injunctive relief, or recourse to judicial procedures is **waived** to the extent permitted by law.

## 21. ARBITRATION

- Exclusive jurisdiction is **binding arbitration** under **JAMS** rules in San Jose, California.
- Single arbitrator mutually agreed by both parties.
- Parties share arbitration costs equally.

## 22. ADDITIONAL TERMS

Devpost Terms of Service at `https://info.devpost.com/terms` are incorporated by reference. If conflict, Official Rules control for this Contest.

## 23. ENTRANT'S PERSONAL INFORMATION

Information collected from entrants is subject to Devpost's Privacy Policy at `https://info.devpost.com/privacy`.

For questions: **support@devpost.com**

---

## Operational call-outs for our Track 1 build

Things you should NOT miss buried in the 23 sections above:

1. ⚠️ **NEW PROJECTS ONLY** (Section 6) — must be created **during** the Contest Period (Apr 22 – Jun 5, 2026). We can't refactor a pre-existing repo.
2. ⚠️ **Mandatory:** repo must be **public** for judging (then remains private from other startups).
3. ⚠️ **Demo video must be 1–2 minutes**, in English (or with English subtitles), showing the agent functioning on its target platform.
4. ⚠️ **Architecture diagram** is explicitly called out as judging input under "Demo and Presentation (20%)". Don't ship without one.
5. ⚠️ **Gemini on AI Studio is NOT available for credit usage** — use Vertex AI / Gemini API for credit-funded work.
6. ⚠️ **Open source use is allowed only if** our submission "enhances and builds upon" — cannot just be a thin wrapper around existing OSS.
7. ⚠️ **Google gets a perpetual, royalty-free, non-exclusive license** to use, modify, distribute, publicly display, and create derivative works from our Submission for promotional purposes. We retain ownership but Google can use it however they want forever.
8. ⚠️ **Conflict of interest:** if you've gotten Google funding/contracts/preferential support, your project may be disqualified.
9. ⚠️ **Submission Period start says "April 22, 2025"** in the rules PDF — this appears to be a typo (should be 2026). Section 4 timing references confirm 2026.
10. ✅ **One submission per project, one prize per project.** A team can submit multiple distinct projects.
