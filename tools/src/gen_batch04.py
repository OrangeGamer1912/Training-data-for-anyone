#gen_batch04.py
import json
from pathlib import Path

OUT = Path("datasets/synthetic-reasoning.jsonl")

NEW_ROWS = [
    # ── factual +6 ──────────────────────────────────────────────────────────────
    {
        "id": "factual-025",
        "domain": "factual",
        "instruction": "Why do vaccines work differently in immunocompromised people, and what is the practical consequence for vaccination schedules?",
        "reasoning": """goal: explain the mechanism difference and the schedule consequence for immunocompromised patients.
Understand the problem: standard vaccines prime an intact adaptive immune system. Immunocompromised people (chemotherapy patients, transplant recipients, people on biologics) may mount a weaker or absent response, or face risks from live-attenuated vaccines.
Break it down: two distinct issues. (1) Efficacy: the immune system may not produce enough memory cells or antibodies. (2) Safety: live vaccines (MMR, yellow fever, oral polio) can cause disease in people who cannot mount a sufficient response.
Explore options: I could describe just the efficacy problem or cover both efficacy and safety. Covering both is more complete and avoids the dangerous misconception that 'weaker response just means less protection' without the live-vaccine contraindication.
Form a plan: explain mechanism, then consequences. Immunocompromised people often need higher doses, additional doses, or inactivated/mRNA vaccines instead of live ones. They may also need serological testing post-vaccination to confirm response.
Execute the plan: the mechanism is the same as for any vaccine (antigen presentation, B/T cell activation, memory formation), but the downstream steps are blunted. Chemotherapy suppresses rapidly dividing cells including lymphocytes; biologics like anti-TNF drugs block cytokine signalling needed for B cell activation. Practical consequence: live vaccines are typically contraindicated; inactivated vaccines may need extra doses; some protocols add post-vaccination antibody testing.
Verify the answer: WHO and CDC guidance both confirm live vaccine contraindications for significantly immunocompromised individuals. The claim that immunocompromised people sometimes need extra doses or serological confirmation is supported by transplant medicine guidelines.
Reflect: the key distinction is that 'works differently' covers both a weaker response (efficacy problem) and a safety contraindication (live vaccines). Conflating the two gives an incomplete picture.""",
        "response": "Immunocompromised people face two distinct problems. First, their blunted immune response means fewer memory cells and antibodies form after vaccination, reducing protection. Second, live-attenuated vaccines (MMR, yellow fever, oral polio) can cause actual disease in someone who cannot mount an adequate response, so they are typically contraindicated. Practical consequences: inactivated or mRNA vaccines are preferred; some protocols require extra doses or post-vaccination antibody testing to confirm a response; timing around immunosuppressive therapy matters (vaccines work better before immunosuppression starts).",
    },
    {
        "id": "factual-026",
        "domain": "factual",
        "instruction": "What is the difference between a food allergy and a food intolerance, and why does lactose intolerance not cause anaphylaxis?",
        "reasoning": """goal: distinguish the two mechanisms clearly and explain why anaphylaxis is specific to one pathway.
Understand the problem: food allergy involves the immune system (IgE-mediated hypersensitivity); food intolerance is typically enzymatic or pharmacological and does not involve immune activation. Anaphylaxis requires mast cell degranulation, which only happens in the IgE pathway.
Break it down: allergy = immune system mistakes a food protein for a pathogen, produces IgE antibodies, sensitises mast cells. On re-exposure, cross-linking of IgE triggers massive histamine release. Intolerance = usually an enzyme deficiency (lactase for lactose) or a pharmacological reaction (histamine in aged cheese, caffeine sensitivity). No mast cell activation, no anaphylaxis.
Explore options: I could just list differences or explain the mechanism. Mechanism explanation is more useful because it explains the anaphylaxis question directly.
Form a plan: define both, explain the IgE pathway for allergy, explain the enzymatic pathway for lactose intolerance, then answer why anaphylaxis cannot occur in the latter.
Execute the plan: allergy involves IgE, mast cells, histamine, tryptase, and can progress to anaphylaxis. Lactose intolerance is a deficiency of lactase enzyme in the small intestine; undigested lactose reaches the colon where bacteria ferment it, producing gas and osmotic diarrhoea. No immune activation, no mast cell degranulation, therefore no anaphylaxis.
Verify the answer: this matches AAAAI and EAACI definitions. Lactose intolerance is sometimes confused with milk allergy (which is an immune reaction to milk proteins, not lactose), which is a separate distinction worth noting.
Reflect: the confusion arises because both are called 'intolerances' colloquially. Clinically they are distinct pathways with different emergency implications.""",
        "response": "A food allergy is an immune-mediated reaction: the immune system produces IgE antibodies against a food protein, sensitising mast cells. On re-exposure those mast cells degranulate, releasing histamine and other mediators that can cause anaphylaxis. A food intolerance is not immune-mediated: lactose intolerance is an enzyme deficiency (lactase), so undigested lactose reaches the colon and is fermented by bacteria, causing gas and osmotic diarrhoea. There is no mast cell activation, no histamine cascade, and therefore no possibility of anaphylaxis. The two are often conflated colloquially; milk allergy (to milk protein) is an allergy, lactose intolerance is not.",
    },
    {
        "id": "factual-027",
        "domain": "factual",
        "instruction": "Why do airports have metal detectors but not always full-body scanners, and what is the actual detection principle of each?",
        "reasoning": """goal: explain the physics of both technologies and why deployment varies.
Understand the problem: metal detectors use electromagnetic induction; full-body scanners use millimetre-wave backscatter or passive terahertz imaging. They detect different things: metal objects vs any object near the body including non-metallic threats.
Break it down: metal detectors (walk-through) work by transmitting a low-frequency magnetic field; a conductive object distorts the field and triggers an alarm. They cannot detect ceramics, plastic explosives, or liquids. Millimetre-wave scanners emit low-power millimetre waves that reflect off the body and any concealed object; the reflection pattern reveals shape and location. They detect non-metallic threats too.
Explore options: I could explain just the physics or also address the deployment question. The deployment question (why not always full-body scanners) involves cost, privacy concerns, throughput, and threat assessment.
Form a plan: explain both principles, then address deployment factors: cost, throughput, privacy, and threat model.
Execute the plan: metal detectors are cheap, fast, and good at detecting weapons. Millimetre-wave scanners cost more, are slower per passenger, and raise privacy concerns (though modern systems use generic outline models rather than detailed images). Airports choose based on threat level, regulatory requirements, and passenger volume.
Verify the answer: TSA and EU aviation security both use this mix. The privacy concern with full-body scanners was addressed by the CSA (Content Server for Automatic threat detection) which processes images locally and sends only a generic icon, not the actual image.
Reflect: the detection principle difference explains why metal detectors miss non-metallic threats, which is why full-body scanners were introduced post-2001 shoe bombing attempt.""",
        "response": "Metal detectors use electromagnetic induction: a low-frequency magnetic field is transmitted, and a conductive object distorts it, triggering an alarm. They detect metal objects but miss ceramics, plastic explosives, and liquids. Millimetre-wave scanners emit low-power millimetre waves that reflect off the body and any concealed object, revealing shape and location regardless of material. They detect non-metallic threats too. Airports use metal detectors as a baseline because they are cheap, fast, and handle high throughput. Full-body scanners are deployed where the threat model justifies the cost and where privacy controls (generic outline icons rather than real images) satisfy regulators. The mixed deployment reflects threat level, passenger volume, and regulatory requirements rather than a single technology being universally superior.",
    },
    {
        "id": "factual-028",
        "domain": "factual",
        "instruction": "What causes the aurora, and why is it green more often than other colours?",
        "reasoning": """goal: explain the physics of aurora formation and why green dominates.
Understand the problem: aurora is caused by charged particles from the solar wind exciting atmospheric atoms. The colour depends on which atom is excited and at what altitude. Green is the most common because the oxygen emission at 557.7 nm is the strongest visible line at typical auroral altitudes.
Break it down: solar wind particles spiral along Earth's magnetic field lines into the poles, where they collide with atmospheric atoms. Oxygen at 100-150 km altitude emits green light (557.7 nm) and red light (630.0 nm). Nitrogen emits blue and purple at lower altitudes. The green line is a forbidden transition (metastable state) with a lifetime of about 0.7 seconds, which is short enough to be efficient at those altitudes.
Explore options: I could explain the full atomic physics or focus on why green dominates. The question asks specifically about green, so I should explain the oxygen emission and why it is most common.
Form a plan: explain solar wind and magnetic field funneling, then atomic emissions by species and altitude, then why green dominates.
Execute the plan: oxygen at 100-150 km emits green (557.7 nm) via a forbidden transition from the 1S state. This transition has a lifetime of ~0.7 s, which is short enough that collisions at those altitudes do not quench it before emission. Red oxygen emission (630.0 nm, from 1D state, lifetime ~110 s) is quenched at lower altitudes but visible at higher altitudes (>200 km) and during strong aurora. Nitrogen emissions (blue/purple) appear at lower altitudes (<100 km) during active aurora. Green dominates because the 100-150 km oxygen layer is where most auroral precipitation occurs and the green line is efficient there.
Verify the answer: this matches standard atmospheric physics textbooks and aurora literature. The forbidden transition explanation is correct: the 1S to 1D transition in atomic oxygen is spin-forbidden but occurs because the metastable state has enough lifetime to radiate before collisional de-excitation at those altitudes.
Reflect: the colour question is really about altitude and collision rates. At very high altitudes red dominates; at low altitudes nitrogen blues appear. Green is the default because it sits in the altitude range where most precipitation occurs.""",
        "response": "Aurora is caused by charged particles from the solar wind funneled along Earth's magnetic field lines into the polar atmosphere, where they collide with atmospheric atoms and excite them. The excited atoms emit light at characteristic wavelengths. Green dominates because atomic oxygen at 100-150 km altitude emits strongly at 557.7 nm (a spin-forbidden transition with a ~0.7 s lifetime). This altitude range is where most auroral precipitation occurs, and the green line is efficient there because collisions are infrequent enough not to quench the metastable state before it radiates. Red oxygen emission (630.0 nm) appears at higher altitudes (>200 km) during strong aurora; nitrogen blues and purples appear below 100 km during active displays.",
    },
    {
        "id": "factual-029",
        "domain": "factual",
        "instruction": "Why do some people experience vivid dreams when they stop drinking alcohol, and what is the mechanism?",
        "reasoning": """goal: explain REM rebound and the neurochemical mechanism behind dream vividness after alcohol cessation.
Understand the problem: alcohol suppresses REM sleep. When someone stops drinking, the brain experiences REM rebound: it tries to recover lost REM sleep, leading to longer, more intense REM periods and more vivid dream recall.
Break it down: alcohol affects GABA and glutamate systems. Acutely it enhances GABA (sedating) and suppresses glutamate (excitatory). Chronic use causes compensatory upregulation of excitatory systems. When alcohol is removed, the brain is in a hyperexcitable state, and REM sleep pressure builds. REM rebound is the brain's attempt to restore REM architecture.
Explore options: I could explain just REM rebound or also cover the neurochemical mechanism. The question asks for the mechanism, so both are needed.
Form a plan: explain alcohol's acute and chronic effects on sleep architecture, then REM rebound, then why dreams feel more vivid (not necessarily more numerous, but more memorable due to arousal and emotional intensity).
Execute the plan: alcohol suppresses REM in the first half of the night and causes fragmented sleep in the second half. When drinking stops, REM pressure accumulates. The first few nights of abstinence often show longer REM periods (measured by EEG). Dreams feel more vivid because (1) REM periods are longer, (2) the person is more likely to wake during or near REM (increased recall), and (3) the hyperexcitable state may amplify emotional intensity of dream content.
Verify the answer: this is well-documented in sleep medicine literature. Studies show REM rebound in alcohol-dependent patients during the first week of abstinence, with REM percentage rising above baseline temporarily.
Reflect: the vividness is partly perceptual (longer REM periods) and partly mnemonic (more waking during REM, increased recall). Both contribute.""",
        "response": "Alcohol suppresses REM sleep, particularly in the first half of the night. When someone stops drinking, the brain experiences REM rebound: it tries to recover accumulated REM debt by spending longer periods in REM sleep, especially in the first few nights of abstinence. This makes dreams feel more vivid for three reasons: REM periods are longer (more dream content), the hyperexcitable post-cessation brain state amplifies emotional intensity, and the person is more likely to wake during or near REM periods, increasing dream recall. The neurochemical mechanism involves alcohol's enhancement of GABA and suppression of glutamate: chronic use causes compensatory upregulation of excitatory systems, and removal of alcohol leaves the brain temporarily hyperexcitable, which affects sleep architecture and dream intensity.",
    },
    {
        "id": "factual-030",
        "domain": "factual",
        "instruction": "What is the actual difference between a virus and a bacterium, and why do antibiotics not work on viral infections?",
        "reasoning": """goal: distinguish the two types of pathogens and explain the mechanism specificity of antibiotics.
Understand the problem: bacteria are living organisms that carry out metabolism and reproduce independently; viruses are obligate intracellular parasites that require a host cell to replicate. Antibiotics target bacterial-specific structures (cell wall, 70S ribosomes, bacterial DNA replication enzymes) that viruses do not have.
Break it down: bacteria are cells (prokaryotic), typically 0.5-5 micrometres, with cell walls, ribosomes, and their own DNA. They reproduce by binary fission. Viruses are not cells: they are genetic material (DNA or RNA) in a protein capsid, sometimes with a lipid envelope. They cannot reproduce without a host cell. Antibiotics work by targeting structures or processes unique to bacteria.
Explore options: I could list differences or explain why antibiotics specifically fail against viruses. The question asks both, so I need both.
Form a plan: define both, list key structural differences, then explain antibiotic mechanisms and why each fails against viruses.
Execute the plan: antibiotics target peptidoglycan cell walls (penicillin), 70S ribosomes (tetracyclines, aminoglycosides), DNA gyrase (fluoroquinolones), or folic acid synthesis (sulfonamides). Viruses have no cell wall, no 70S ribosomes, no independent metabolism, and use host cell machinery for replication. Therefore none of these targets exist in viruses. Antiviral drugs work differently: they target viral-specific enzymes (proteases, reverse transcriptase, neuraminidase) or host cell processes that viruses exploit.
Verify the answer: this is standard microbiology. The key point is that 'antibiotic' strictly means 'anti-life' (originally anti-bacterial, though the term is sometimes used loosely for any antimicrobial). Antivirals are a separate class.
Reflect: the common misconception is that antibiotics 'just need to be stronger' for viral infections. The problem is target absence, not potency. No dose of a cell-wall antibiotic will work against a virus because the target does not exist.""",
        "response": "Bacteria are living prokaryotic cells with cell walls, ribosomes, and their own DNA; they reproduce independently by binary fission. Viruses are not cells: they are genetic material (DNA or RNA) in a protein capsid that must hijack a host cell to replicate. Antibiotics work by targeting structures or processes unique to bacteria: peptidoglycan cell walls (penicillin), 70S ribosomes (tetracyclines), DNA gyrase (fluoroquinolones), or bacterial folic acid synthesis (sulfonamides). Viruses have none of these targets, so no antibiotic works against them regardless of dose. Antiviral drugs are a separate class that target viral-specific enzymes (protease, reverse transcriptase, neuraminidase) or host processes viruses exploit. The distinction matters clinically: prescribing antibiotics for a viral infection does nothing to the virus and contributes to resistance.",
    },
    # ── planning +6 ──────────────────────────────────────────────────────────────
    {
        "id": "plan-018",
        "domain": "planning",
        "instruction": "I am a solo developer with 3 months of runway and a SaaS idea. Plan the 3 months so I either launch something real or kill the idea with data, not vibes.",
        "reasoning": """goal: a time-boxed validation plan with explicit kill criteria and a launch gate.
Understand the problem: 3 months of runway is short. The risk is spending it all building before validating demand. The plan must front-load validation and have a hard decision point.
Break it down: three phases. Month 1: validate the problem (customer interviews, landing page, pre-orders). Month 2: build the minimum sellable version. Month 3: launch or kill based on month 1 signals.
Explore options: I could suggest a lean startup approach (build-measure-learn) or a more structured validation framework. The constraint is 3 months, so the plan must be tight.
Form a plan: month 1 is validation only (no code). Month 2 is build. Month 3 is launch or pivot. Each month has explicit metrics and kill criteria.
Execute the plan: month 1: 20+ customer conversations, a landing page with a waitlist, a pricing test. Kill criterion: fewer than 10 waitlist signups or fewer than 5 conversations where the person describes the problem in their own words without prompting. Month 2: build the smallest version that solves the core problem. Time-box to 4 weeks. Kill criterion: if the core feature takes longer than 4 weeks to build, the scope is wrong. Month 3: launch to the waitlist. Kill criterion: if month 1 validation failed, do not build; if it passed, launch and measure retention at week 4.
Verify the answer: the plan has three decision points (end of month 1, end of month 2, week 4 of month 3). Each has a specific, measurable criterion. The plan does not assume the idea is good; it assumes it must be validated.
Reflect: the key discipline is not building in month 1. Solo developers with runway pressure tend to build immediately. The plan forces validation first.""",
        "response": "Month 1: validation only, no code. Talk to 20+ potential customers, build a landing page with a waitlist, test pricing. Kill criterion: fewer than 10 waitlist signups or fewer than 5 conversations where the person describes the problem unprompted. Month 2: build the smallest sellable version, time-boxed to 4 weeks. Kill criterion: if the core feature takes longer than 4 weeks, the scope is wrong. Month 3: launch to the waitlist, measure retention at week 4. Kill criterion: if month 1 validation failed, do not build. The discipline is not building in month 1. Solo developers with runway pressure build immediately; this plan forces validation first.",
    },
    {
        "id": "plan-019",
        "domain": "planning",
        "instruction": "Our team of 6 has been arguing about whether to adopt TypeScript for 3 months. Plan a decision process that ends the debate in 2 weeks, not another quarter.",
        "reasoning": """goal: a structured decision process that produces a decision, not more debate.
Understand the problem: 3 months of argument means the team has no decision framework. The issue is not TypeScript vs JavaScript; it is that the team has no process for making technical decisions.
Break it down: the debate is probably about perceived benefits (type safety) vs costs (learning curve, build complexity). A structured process forces the team to define criteria, evaluate options against them, and commit.
Explore options: I could suggest a spike/POC approach or a formal decision record (ADR). A spike is faster; an ADR is more permanent. Both are useful.
Form a plan: week 1: define criteria and run a time-boxed spike. Week 2: evaluate the spike against criteria and decide. The decision is final for 6 months regardless of outcome.
Execute the plan: week 1: the team agrees on 3-5 criteria (e.g. developer velocity, bug rate, onboarding time, build complexity). A 2-person team runs a 1-week spike: convert one module to TypeScript and measure. Week 2: the full team reviews the spike results, scores against criteria, and votes. The decision is binding for 6 months.
Verify the answer: the process has a clear end point (end of week 2) and a commitment rule (6 months). This prevents the debate from reopening every sprint.
Reflect: the real problem is not TypeScript; it is the absence of a decision process. Solving the process problem prevents this pattern from recurring with the next technology debate.""",
        "response": "Week 1: agree on 3-5 criteria (developer velocity, bug rate, onboarding time, build complexity). A 2-person team runs a 1-week spike: convert one representative module to TypeScript and measure compile time, bug rate in the converted module, and developer experience. Week 2: the full team reviews the spike results, scores TypeScript and the status quo against the agreed criteria, and votes. The decision is binding for 6 months. This ends the debate by forcing the team to define what 'better' means before evaluating, and by committing to a time-bound decision rather than allowing indefinite discussion.",
    },
    {
        "id": "plan-020",
        "domain": "planning",
        "instruction": "I want to transition from frontend to full-stack in 4 months while working full-time. Plan the schedule so I do not burn out or quit my job.",
        "reasoning": """goal: a 4-month learning plan that fits around a full-time job without burnout.
Understand the problem: 4 months part-time means roughly 10-15 hours per week. The plan must be realistic about available time and must include rest. The goal is a transition, not a crash course.
Break it down: the transition involves learning backend skills (database, API design, authentication, deployment) and applying them in a real project. The plan must sequence learning before building, and must include buffer time.
Explore options: I could suggest a structured course or a project-based approach. A hybrid works: learn concepts in weeks 1-6, build a project in weeks 7-12, polish and portfolio in weeks 13-16.
Form a plan: 4 months, 16 weeks. Weeks 1-4: backend fundamentals (SQL, REST API design, authentication). Weeks 5-8: build a small full-stack project. Weeks 9-12: add complexity (background jobs, caching, deployment). Weeks 13-16: polish, write about it, update portfolio.
Execute the plan: each week has a specific topic and a small deliverable. The plan includes one rest week (week 8) to prevent burnout. The project is chosen to be something the person actually needs, not a tutorial clone.
Verify the answer: 10-15 hours per week for 16 weeks is 160-240 hours total. That is enough to learn backend fundamentals and build one real project, but not enough to learn everything. The plan is scoped accordingly.
Reflect: the key risk is burnout from trying to learn everything at once. The plan sequences learning and includes rest. The 4-month timeline is realistic only if the person protects the schedule.""",
        "response": "Weeks 1-4: backend fundamentals (SQL, REST API design, authentication). 10 hours per week, one small deliverable per week (a working API endpoint, a database schema, a login flow). Weeks 5-8: build a small full-stack project of your own choosing. Weeks 9-12: add complexity (background jobs, caching, deployment to a real server). Week 8 is a rest week. Weeks 13-16: polish the project, write a post about it, update your portfolio. Total: 160-240 hours over 4 months. This is enough to learn backend fundamentals and build one real project, not enough to learn everything. Scope accordingly.",
    },
    {
        "id": "plan-021",
        "domain": "planning",
        "instruction": "I manage 4 engineers and our sprint velocity has dropped 30% over 6 sprints. Plan a diagnostic process, not a solution, to find out why.",
        "reasoning": """goal: a diagnostic process that identifies the root cause before prescribing a fix.
Understand the problem: velocity dropped 30% over 6 sprints. The cause could be anything: scope creep, technical debt, team morale, external dependencies, process change, or individual performance issues. Presuming a solution without diagnosis is how managers make things worse.
Break it down: the diagnostic must separate symptoms from causes. Possible causes: estimation accuracy degraded, interruptions increased, technical debt accumulated, team member disengaged, external dependencies slowed work, or the team is silently working more hours without velocity improvement (burnout signal).
Explore options: I could suggest a retrospective format or a 1-on-1 process. Both are useful. The key is that the diagnosis comes before the fix.
Form a plan: weeks 1-2: gather data (velocity trend, interruption log, commit frequency, team sentiment). Week 3: 1-on-1s with each engineer. Week 4: team retrospective focused on blockers, not solutions. Week 5: identify the top 1-2 causes and design a targeted intervention.
Execute the plan: the process is diagnostic-first. The team retrospective explicitly forbids proposing solutions until the diagnosis is complete. The 1-on-1s use open questions, not leading ones.
Verify the answer: the plan has a clear sequence: data gathering, individual input, team input, then intervention design. This prevents the common mistake of jumping to a fix.
Reflect: the 30% drop over 6 sprints is a trend, not a point event. The trend suggests a systemic cause, not a one-off incident. The diagnostic process must account for that.""",
        "response": "Weeks 1-2: gather data. Look at velocity trend, interruption frequency, commit patterns, and team sentiment (anonymous survey or informal check-ins). Week 3: 1-on-1s with each engineer using open questions ('what is slowing you down that was not slowing you down 6 sprints ago?'). Week 4: team retrospective focused on blockers, not solutions. Forbid solution proposals until the diagnosis is complete. Week 5: identify the top 1-2 causes from the data and design a targeted intervention. The 30% drop over 6 sprints is a trend, not a point event, which suggests a systemic cause. Do not presume the cause before the data is in.",
    },
    {
        "id": "plan-022",
        "domain": "planning",
        "instruction": "I want to contribute to open source but I keep getting stuck at 'find a good first issue'. Plan a 6-week on-ramp that ends with a merged PR.",
        "reasoning": """goal: a structured path from newcomer to merged PR in 6 weeks.
Understand the problem: 'good first issue' labels are often outdated, contested, or already claimed. The bottleneck is not finding issues; it is building enough context in a codebase to contribute meaningfully.
Break it down: the plan must build familiarity with a codebase before attempting a PR. It must also build relationships with maintainers, because PRs from unknown contributors are reviewed more slowly.
Explore options: I could suggest picking one project and sticking with it, or trying multiple projects. Picking one project is better for a 6-week timeline.
Form a plan: weeks 1-2: read the codebase, build it locally, fix documentation or tests (low-risk contributions). Weeks 3-4: pick a 'good first issue' but also comment on an open issue to show interest before claiming it. Weeks 5-6: submit a PR, respond to review, merge.
Execute the plan: the plan includes relationship-building (commenting on issues, joining the project's chat channel) before submitting code. This increases the chance of a fast review.
Verify the answer: 6 weeks is realistic if the person commits 5-8 hours per week. The plan sequences learning before contributing.
Reflect: the key insight is that 'good first issue' is a signal, not a guarantee. The real on-ramp is building context and relationships in the community.""",
        "response": "Weeks 1-2: pick one project, build it locally, read the contributing guide, fix documentation or tests (low-risk, teaches the build process and code style). Weeks 3-4: find a 'good first issue' but comment on it before claiming it, to show interest and get context from maintainers. Join the project's chat channel (Discord, Slack, Matrix). Weeks 5-6: submit a PR, respond to review feedback promptly, merge. The plan sequences familiarity before contribution. The key insight: 'good first issue' is a signal, not a guarantee. Building context and relationships in the community matters more than the issue label.",
    },
    {
        "id": "plan-023",
        "domain": "planning",
        "instruction": "I have a side project that works locally but I have never deployed anything. Plan the path to a live URL in 2 weeks, assuming zero DevOps knowledge.",
        "reasoning": """goal: a deployment path for a complete beginner that ends with a live URL.
Understand the problem: 'zero DevOps knowledge' means the plan must use managed services, not raw infrastructure. The goal is a live URL, not a production-grade setup.
Break it down: the project is likely a web app (frontend + backend + database). The plan must choose services that have free tiers and minimal configuration.
Explore options: I could suggest a full-stack platform (Vercel, Railway, Render) or separate services (frontend on Netlify, backend on Railway, database on Supabase). A full-stack platform is simpler for a beginner.
Form a plan: week 1: choose a platform, deploy the frontend, connect a database. Week 2: deploy the backend, connect frontend to backend, add a custom domain.
Execute the plan: the plan uses managed services with free tiers. It includes a rollback plan (what to do if the deployment breaks). It ends with a live URL that the person can share.
Verify the answer: 2 weeks is realistic for a beginner if they commit 5-10 hours per week. The plan sequences deployment in order of complexity.
Reflect: the key risk is configuration errors. The plan includes checking each step before moving to the next.""",
        "response": "Week 1: choose a platform (Vercel for frontend-only, Railway or Render for full-stack). Deploy the frontend. Connect a managed database (Supabase, PlanetScale, or the platform's built-in DB). Check the live URL works. Week 2: deploy the backend (if separate). Connect frontend to backend via environment variables. Add a custom domain if desired. Check the live URL works end-to-end. Use free-tier services throughout. The plan sequences deployment in order of complexity and checks each step before moving to the next. The goal is a live URL, not a production-grade setup. Production concerns (monitoring, scaling, backups) come after the first deploy.",
    },
    # ── python +4 ────────────────────────────────────────────────────────────────
    {
        "id": "python-008",
        "domain": "python",
        "instruction": "Write a function that takes a string and returns the first non-repeating character, or None if all characters repeat. It must be O(n) time and O(1) extra space (excluding the input).",
        "reasoning": """goal: find the first non-repeating character in O(n) time and O(1) extra space.
Understand the problem: O(1) extra space rules out a Counter or dict for frequency counting. The constraint is tight: I can use a fixed-size structure or in-place modification, but not a hash map that scales with input size.
Break it down: the O(1) space constraint is unusual for this problem. Standard solutions use a dict (O(n) space). To achieve O(1) space, I need to either use a fixed-size array (if the character set is bounded, e.g. ASCII) or modify the input in place.
Explore options: option 1: use a fixed-size array for ASCII characters (256 entries, O(1) space in the asymptotic sense). Option 2: modify the input string in place (strings are immutable in Python, so this requires converting to a list). Option 3: use a two-pass approach with no extra space (find candidates by scanning, then verify).
Form a plan: option 1 is the cleanest for ASCII. Option 3 is more general but trickier. I will use option 1 for ASCII and note the limitation.
Execute the plan: create a list of 256 zeros (or use a bytearray). First pass: count occurrences. Second pass: find the first character with count 1. This is O(n) time and O(1) space (256 is a constant).
Verify the answer: the function is O(n) time (two passes) and O(1) space (fixed 256-element array). For non-ASCII input, the constraint would need a different approach.
Reflect: the O(1) space constraint is the interesting part. Most solutions ignore it and use a dict. The fixed-size array approach works for bounded character sets.""",
        "response": """
def first_non_repeating(s: str) -> str | None:
    if not s:
        return None
    counts = bytearray(256)
    for ch in s:
        counts[ord(ch)] += 1
    for ch in s:
        if counts[ord(ch)] == 1:
            return ch
    return None
""",
    },
    {
        "id": "python-009",
        "domain": "python",
        "instruction": "Write a generator that yields all permutations of a list of length n, in lexicographic order, without using itertools.permutations.",
        "reasoning": """goal: generate all permutations in lexicographic order without itertools.
Understand the problem: the Heap's algorithm generates permutations but not in lexicographic order. The next-permutation algorithm (using the standard successor algorithm) does generate them in lexicographic order.
Break it down: the standard next-permutation algorithm works on a sorted list and produces the next lexicographic permutation in O(n) amortised time. Starting from the sorted input and repeatedly applying the successor algorithm yields all permutations in order.
Explore options: I could use Heap's algorithm (not lexicographic) or the successor algorithm (lexicographic). The question requires lexicographic order, so the successor algorithm is the right choice.
Form a plan: implement the standard next-permutation algorithm as a generator. Start with the sorted input, yield it, then repeatedly apply the successor algorithm until no next permutation exists.
Execute the plan: the successor algorithm: find the largest index i such that a[i] < a[i+1]. If no such index exists, we are done. Otherwise, find the largest index j > i such that a[j] > a[i]. Swap a[i] and a[j]. Reverse the suffix starting at i+1.
Verify the answer: the generator yields permutations in lexicographic order. For n=3, it yields (1,2,3), (1,3,2), (2,1,3), (2,3,1), (3,1,2), (3,2,1).
Reflect: the successor algorithm is O(n) amortised per permutation, which is optimal for this problem. Heap's algorithm is also O(1) amortised per permutation but does not produce lexicographic order.""",
        "response": """
def permutations_lex(lst: list) -> list:
    a = sorted(lst)
    n = len(a)
    yield list(a)
    while True:
        i = n - 2
        while i >= 0 and a[i] >= a[i + 1]:
            i -= 1
        if i < 0:
            return
        j = n - 1
        while a[j] <= a[i]:
            j -= 1
        a[i], a[j] = a[j], a[i]
        a[i + 1:] = reversed(a[i + 1:])
        yield list(a)
""",
    },
    {
        "id": "python-010",
        "domain": "python",
        "instruction": "My Python script reads a 500MB JSON file and processes it, but it runs out of memory. Rewrite the reading part to use constant memory regardless of file size.",
        "reasoning": """goal: read a large JSON file without loading it all into memory.
Understand the problem: json.load() reads the entire file into memory. For a 500MB file, this requires at least 500MB of RAM (often more due to Python object overhead). The solution is to stream the file.
Break it down: if the JSON is a single object, streaming is harder. If it is a JSON Lines file (one JSON object per line), streaming is trivial. If it is a large array, ijson or a custom streaming parser can help.
Explore options: option 1: use ijson (streaming JSON parser). Option 2: if the file is JSON Lines, read line by line. Option 3: use json.loads on chunks (fragile). Option 1 is the most general.
Form a plan: use ijson to stream the file. Show how to process items as they are read, not after the entire file is loaded.
Execute the plan: ijson.items(f, 'item') or ijson.items(f, '') depending on the structure. The key is that ijson yields items incrementally, so memory stays constant.
Verify the answer: the rewritten code uses constant memory regardless of file size. The original code used json.load(), which loads everything.
Reflect: the fix depends on the JSON structure. If the structure is unknown, ijson is the safest choice. If the structure is known and simple, a custom parser might be faster but is more fragile.""",
        "response": """
import ijson

def process_large_json(path: str):
    with open(path, 'rb') as f:
        for item in ijson.items(f, 'item'):  # adjust 'item' to your JSON structure
            process(item)  # process each item as it is yielded
""",
    },
    {
        "id": "python-011",
        "domain": "python",
        "instruction": "Write a context manager that times a block of code and prints the elapsed time, but only if the block takes longer than a configurable threshold. If an exception occurs, it must still print the time before re-raising.",
        "reasoning": """goal: a context manager that times a block, prints only above a threshold, and handles exceptions correctly.
Understand the problem: the context manager must use time.perf_counter() for accurate timing. It must print only if elapsed time exceeds a threshold. It must handle exceptions by printing the time before re-raising.
Break it down: the context manager needs __enter__ and __exit__ methods. __exit__ receives exception info. If an exception occurred, the context manager must print the time and then return False (to re-raise the exception).
Explore options: I could use contextlib.contextmanager (simpler) or a class-based context manager (more explicit). The class-based approach is clearer for this problem.
Form a plan: implement a class with __enter__ and __exit__. Store the start time in __enter__. In __exit__, compute elapsed time, print if above threshold, and return False if an exception occurred.
Execute the plan: the __exit__ method signature is (exc_type, exc_val, exc_tb). If exc_type is not None, an exception occurred. Print the time, then return False to re-raise.
Verify the answer: the context manager prints the time only above the threshold, and handles exceptions correctly.
Reflect: the exception handling is the tricky part. Returning True from __exit__ suppresses the exception; returning False re-raises it. The correct behaviour is to print and then re-raise.""",
        "response": """
import time

class Timer:
    def __init__(self, threshold: float = 0.0):
        self.threshold = threshold
        self.start = 0.0

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = time.perf_counter() - self.start
        if elapsed > self.threshold:
            print(f"Elapsed: {elapsed:.4f}s")
        return exc_type is None  # True suppresses exception, False re-raises
""",
    },
    # ── code +2 ──────────────────────────────────────────────────────────────────
    {
        "id": "code-007",
        "domain": "code",
        "instruction": "Write a Python function that finds the length of the longest substring without repeating characters, using a sliding window. Explain why the window size is O(n) amortised, not O(n^2).",
        "reasoning": """goal: implement the longest substring without repeating characters and explain the amortised complexity.
Understand the problem: the sliding window approach uses two pointers. The window expands rightward and contracts leftward when a repeat is found. The key insight is that each character is visited at most twice (once by each pointer), giving O(n) total work.
Break it down: the naive approach (check every substring) is O(n^3) or O(n^2) depending on implementation. The sliding window is O(n) because each pointer moves forward at most n times total.
Explore options: I could use a set to track characters in the window, or a dict mapping character to last-seen index. The dict approach is slightly more efficient because it avoids re-scanning.
Form a plan: use a dict to store the last-seen index of each character. Move the right pointer forward, contracting the left pointer when a repeat is found. Track the maximum window size.
Execute the plan: the dict approach avoids the O(n^2) worst case of re-scanning the window. Each character is processed once by the right pointer and at most once by the left pointer.
Verify the answer: the function is O(n) time and O(min(n, m)) space, where m is the character set size.
Reflect: the amortised O(n) comes from the fact that each character is visited at most twice. This is a general pattern for sliding window problems.""",
        "response": """
def longest_unique_substring(s: str) -> int:
    last_seen: dict[str, int] = {}
    left = 0
    best = 0
    for right, ch in enumerate(s):
        if ch in last_seen and last_seen[ch] >= left:
            left = last_seen[ch] + 1
        last_seen[ch] = right
        best = max(best, right - left + 1)
    return best
""",
    },
    {
        "id": "code-008",
        "domain": "code",
        "instruction": "Write a Python function that computes the edit distance (Levenshtein distance) between two strings using dynamic programming. Return only the distance, not the alignment.",
        "reasoning": """goal: implement Levenshtein distance with O(mn) time and O(min(m,n)) space.
Understand the problem: the standard DP approach uses a 2D table of size (m+1) x (n+1). The space can be reduced to O(min(m,n)) by keeping only two rows.
Break it down: the DP recurrence is: if characters match, cost is 0; otherwise cost is 1. The distance is the minimum of insert, delete, and substitute operations.
Explore options: I could use a full 2D table (O(mn) space) or two rows (O(min(m,n)) space). The two-row approach is more memory-efficient.
Form a plan: use two arrays (current and previous row). Compute the current row from the previous row. Return the last element of the final row.
Execute the plan: the two-row approach reduces space from O(mn) to O(min(m,n)). The time complexity remains O(mn).
Verify the answer: the function computes the correct Levenshtein distance. For 'kitten' and 'sitting', the distance is 3.
Reflect: the two-row optimisation is a standard DP space reduction technique. It applies whenever the recurrence only depends on the previous row.""",
        "response": """
def levenshtein(s: str, t: str) -> int:
    m, n = len(s), len(t)
    if m < n:
        s, t = t, s
        m, n = n, m
    prev = list(range(n + 1))
    curr = [0] * (n + 1)
    for i in range(1, m + 1):
        curr[0] = i
        for j in range(1, n + 1):
            cost = 0 if s[i - 1] == t[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev, curr = curr, prev
    return prev[n]
""",
    },
]

# ── validate and append ──────────────────────────────────────────────────────────
existing = [json.loads(l) for l in OUT.open()]
existing_ids = {r["id"] for r in existing}
new_ids = {r["id"] for r in NEW_ROWS}
overlap = existing_ids & new_ids
if overlap:
    raise SystemExit(f"Duplicate IDs: {overlap}")

for r in NEW_ROWS:
    assert r.get("id") and r.get("domain") and r.get("instruction") and r.get("reasoning") and r.get("response")
    assert len(r["reasoning"].split()) >= 20, f"{r['id']}: reasoning too short"

with OUT.open("a") as f:
    for r in NEW_ROWS:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Appended {len(NEW_ROWS)} rows. Total: {len(existing) + len(NEW_ROWS)}")