# agents/

Home for all 15 Google ADK agents that make up HireJays. Each subfolder is one agent
package (coordinator, jd_refiner, sourcer, resume_scorer, mcq_test, cheat_detector,
coding_test, auto_notifier, scheduler, tech_interviewer_1, tech_interviewer_2,
hr_negotiator, offer_generator, asset_assigner, doc_verifier_day1) and exposes its
agent definition, tools, and prompts. The coordinator agent is responsible for
routing work between the others; specialist agents may also be invoked directly by
the FastAPI backend. Implementation of each agent lives behind its own `__init__.py`
and is owned by a dedicated build agent (A2-A15) per the project plan in
`PROJECT_SPEC.md`.
