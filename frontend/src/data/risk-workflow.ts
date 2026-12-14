// Content and flowchart geometry adapted from the supplied Risk Assessment Explorer.
// Source: prEN 40000-1-2, October 2025 draft; guidance is not an automated verdict.
export type RiskWorkflowVisual =
  | { kind: 'chain'; items: string[] }
  | { kind: 'matrix'; mode: 'estimation' | 'evaluation' }
  | { kind: 'ladder' };

export interface RiskWorkflowStep {
  key: string; title: string; clause: string;
  tool: 'annex' | 'review' | 'diagram' | 'details' | 'register' | 'documentation' | 'monitoring';
  graph: { x: number; y: number; width: number; height: number; labels: string[]; color: string };
  summary: string; deliverable: string;
  description: string; inputs: string[]; requirements: string[]; outputs: string[];
  assessment: string; example: string; mistakes: string[]; visual: RiskWorkflowVisual;
}

export const riskWorkflowSteps: RiskWorkflowStep[] = [
  {
    "key": "cra",
    "title": "CRA essential requirements",
    "clause": "Fig. 1 · Annex C",
    "tool": "annex",
    "graph": {
      "x": 70,
      "y": 8,
      "width": 300,
      "height": 48,
      "labels": [
        "CRA requirements",
        "Essential cybersecurity requirements"
      ],
      "color": "#64748b"
    },
    "description": "Everything starts from the legal need. The CRA sets what a product must achieve; EN 40000-1-2 is generic and supplies the process and activities, not product-specific controls.",
    "inputs": [
      "Regulation (EU) 2024/2847"
    ],
    "requirements": [
      "The standard does not by itself give a presumption of conformity (Annex C.2)",
      "Manufacturer must take further action: vertical standards or the Annex A route"
    ],
    "outputs": [
      "Risk-based process and activities (Clauses 6 and 7)"
    ],
    "assessment": "Context node: not assessed on its own",
    "example": "Smart door lock: Part I (2)(b) secure by default drives clauses 5.4 and 7.4. Part II (1) SBOM drives 7.5.",
    "mistakes": [
      "Believing this standard alone proves CRA conformity",
      "Expecting product-specific controls from a horizontal standard"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "CRA essential requirements",
        "Risk management (cl. 6)",
        "Cybersecurity activities (cl. 7)",
        "Evidence and documentation"
      ]
    },
    "summary": "Start with the CRA’s essential cybersecurity requirements.",
    "deliverable": "Risk-based compliance approach"
  },
  {
    "key": "requirements",
    "title": "Essential requirements: Part I and Part II",
    "clause": "Annex C, Table C.1",
    "tool": "annex",
    "graph": {
      "x": 70,
      "y": 78,
      "width": 300,
      "height": 46,
      "labels": [
        "Essential requirements",
        "Part I · Part II"
      ],
      "color": "#64748b"
    },
    "description": "Part I (1): an appropriate level of cybersecurity based on the risks. Part I (2): product properties (a) to (m), applied on the basis of the risk assessment and where applicable. Part II: vulnerability handling duties.",
    "inputs": [
      "CRA Annex I"
    ],
    "requirements": [
      "Which Part I (2) properties apply is decided by the risk assessment",
      "Part II (SBOM, CVD policy, updates, disclosure) is not tailored by risk"
    ],
    "outputs": [
      "List of applicable properties with risk-based justification"
    ],
    "assessment": "Context node: not assessed on its own",
    "example": "A lock with a BLE link: (2)(e) confidentiality in transit applies. No cloud, so remote-API properties are recorded as not applicable, with the reason.",
    "mistakes": [
      "Dropping a Part I (2) property with no recorded justification",
      "Forgetting Part II because it feels like ‘process, not product’"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "Part I (1): appropriate level, risk-based",
        "Part I (2) (a)–(m): if applicable",
        "Part II: vulnerability handling"
      ]
    },
    "summary": "Record applicable product requirements and vulnerability-handling duties.",
    "deliverable": "Applicability decisions and rationale"
  },
  {
    "key": "elements",
    "title": "Risk management elements",
    "clause": "6.1",
    "tool": "review",
    "graph": {
      "x": 70,
      "y": 148,
      "width": 300,
      "height": 40,
      "labels": [
        "Risk management elements"
      ],
      "color": "#64748b"
    },
    "description": "Six elements, usable at any lifecycle phase: context, acceptance criteria, assessment, treatment, communication, review. Changes in circumstances can trigger repeating them.",
    "inputs": [
      "Design and lifecycle information"
    ],
    "requirements": [
      "Apply risk management in all phases: design, development, production, maintenance",
      "Treat it as iterative, not a one-off"
    ],
    "outputs": [
      "Documented risk management per 6.2 to 6.7"
    ],
    "assessment": "Each sub-clause 6.2–6.7 gets its own PASS verdict",
    "example": "Lock firmware v2 adds Wi-Fi. The product context changes, so the elements are run again.",
    "mistakes": [
      "Assessing risk once before launch",
      "Not documenting dependencies between activities (7.1)"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "Context",
        "Acceptance criteria",
        "Assessment",
        "Treatment",
        "Communication",
        "Review"
      ]
    },
    "summary": "Repeat the process throughout the product lifecycle.",
    "deliverable": "Lifecycle risk management record"
  },
  {
    "key": "context",
    "title": "The product context",
    "clause": "6.2",
    "tool": "diagram",
    "graph": {
      "x": 70,
      "y": 214,
      "width": 300,
      "height": 56,
      "labels": [
        "Product context"
      ],
      "color": "#3b82f6"
    },
    "description": "The starting point of all assessment: intended purpose and reasonably foreseeable use (IPRFU), functions, operational environment, architecture overview and user description. A remote data processing solution (RDPS) is part of the product.",
    "inputs": [
      "Functional use cases (user stories)",
      "User types",
      "Market segments / related products (state of the art)",
      "Existing architecture and functions"
    ],
    "requirements": [
      "Identify and record IPRFU, functions, environment, architecture overview, user descriptions",
      "Record RDPS dependencies: operator, data exchanged, trust/authentication, degraded modes",
      "Treat the product and its RDPS (third-party or not) as ONE system"
    ],
    "outputs": [
      "Product context",
      "Evidence (due diligence) in the technical documentation"
    ],
    "assessment": "A context description exists AND there is evidence that it meets 6.2.3",
    "example": "Smart lock. Intended: open doors via phone app. Foreseeable: credentials shared informally; tenant links it to home automation; used in harsher weather than planned. Users: tenants, elderly people.",
    "mistakes": [
      "Describing only the intended use, not foreseeable use",
      "Leaving the cloud out of scope because a third party runs it",
      "Forgetting vulnerable users and accessibility needs"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "IPRFU",
        "Functions",
        "Operational environment",
        "Architecture overview",
        "User description"
      ]
    },
    "summary": "Define product use, users, environment and dependencies.",
    "deliverable": "Product context and scope"
  },
  {
    "key": "criteria",
    "title": "Risk acceptance criteria and methodology",
    "clause": "6.3",
    "tool": "details",
    "graph": {
      "x": 70,
      "y": 298,
      "width": 300,
      "height": 44,
      "labels": [
        "Acceptance criteria",
        "Methodology and thresholds"
      ],
      "color": "#8b5cf6"
    },
    "description": "Decide what counts as acceptable BEFORE you assess, and how risk will be defined and measured. Criteria can be adjusted later when the state of the art or threat landscape changes.",
    "inputs": [
      "Product context (6.2.4)",
      "Legal requirements",
      "Contracts, stakeholder expectations, business practice (if any)"
    ],
    "requirements": [
      "Define a methodology: applied consistently over the lifecycle, justified, aligned with the state of the art, applied to individual AND aggregate risks",
      "Define and document criteria considering regulatory, contractual, nature of risks, users, nature of product, state of the art"
    ],
    "outputs": [
      "Product’s risk acceptance criteria",
      "Applied risk assessment and treatment methodology"
    ],
    "assessment": "Both exist AND evidence shows they meet 6.3.3",
    "example": "Lock: any threat enabling unauthorised entry is unacceptable above ‘Medium’. Health and safety (fire exit must open) weighs more. Children in the home: stricter.",
    "mistakes": [
      "Setting criteria after seeing the results",
      "One threshold for a toy and an industrial gateway",
      "Ignoring aggregate risk: many ‘low’ risks together"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "Regulation",
        "Contracts",
        "Nature of the risk",
        "Product and users",
        "State of the art",
        "Acceptance threshold"
      ]
    },
    "summary": "Set the method and acceptance criteria before scoring.",
    "deliverable": "Methodology and acceptance criteria"
  },
  {
    "key": "assets",
    "title": "Asset and objective identification",
    "clause": "6.4.2",
    "tool": "diagram",
    "graph": {
      "x": 78,
      "y": 392,
      "width": 284,
      "height": 34,
      "labels": [
        "Assets & objectives"
      ],
      "color": "#14b8a6"
    },
    "description": "List what needs protecting and the cybersecurity objective for each (confidentiality, integrity, availability, authenticity…). Assets: data, functions, hardware/software and interfaces, user assets, third-party and public-interest assets, the network.",
    "inputs": [
      "Product context (6.2.4)"
    ],
    "requirements": [
      "Identify assets",
      "Identify the cybersecurity objectives related to each asset"
    ],
    "outputs": [
      "List of assets and related objectives"
    ],
    "assessment": "The asset list exists AND there is evidence the assets and objectives are complete",
    "example": "Digital key → confidentiality. Unlock command → integrity and authenticity. Lock mechanism → availability (must open after power loss).",
    "mistakes": [
      "Listing data only; forgetting functions such as ‘configure the product’",
      "Assets without an objective",
      "Missing assets users care about, such as physical safety"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "Asset: digital key",
        "Objective: confidentiality",
        "Asset: unlock command",
        "Objective: integrity"
      ]
    },
    "summary": "Identify what needs protection and the objective for each asset.",
    "deliverable": "Assets and security objectives"
  },
  {
    "key": "threats",
    "title": "Threat identification",
    "clause": "6.4.3",
    "tool": "register",
    "graph": {
      "x": 78,
      "y": 438,
      "width": 284,
      "height": 34,
      "labels": [
        "Threat identification"
      ],
      "color": "#14b8a6"
    },
    "description": "Use structured threat modelling (STRIDE, attack trees, PASTA, TVRA, catalogues such as JT013097 or MITRE) to find how objectives can be compromised and by whom: external attackers, insiders, unintended users.",
    "inputs": [
      "Assets (6.4.2)",
      "Product context",
      "Common threats / catalogues",
      "Relevant known exploitable vulnerabilities"
    ],
    "requirements": [
      "Each threat shall state: the targeted asset(s), the compromised objective(s), and the cause of compromise"
    ],
    "outputs": [
      "List of threats per asset"
    ],
    "assessment": "A threat list per asset exists AND is shown to be sufficient",
    "example": "Replay of a captured BLE unlock message. Asset: unlock command. Objective: authenticity. Cause: no nonce or challenge.",
    "mistakes": [
      "Vague threats such as ‘hackers’ with no asset, objective or cause",
      "Ignoring insiders and unintentional users",
      "Not feeding known vulnerabilities of reused components into the model"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "Targeted asset",
        "Compromised objective",
        "Cause",
        "= one threat"
      ]
    },
    "summary": "Link each threat to an asset, objective and cause.",
    "deliverable": "Threat scenarios per asset"
  },
  {
    "key": "estimation",
    "title": "Risk estimation",
    "clause": "6.4.4",
    "tool": "register",
    "graph": {
      "x": 78,
      "y": 484,
      "width": 284,
      "height": 34,
      "labels": [
        "Risk estimation"
      ],
      "color": "#14b8a6"
    },
    "description": "For each threat, estimate the likelihood of occurrence and the magnitude of loss or disruption, then derive the risk. Qualitative (matrix) or quantitative (scores) are both allowed, provided you follow the methodology of 6.3.",
    "inputs": [
      "Threats (6.4.3)",
      "Applied methodology (6.3)"
    ],
    "requirements": [
      "Estimate likelihood of occurrence for each threat",
      "Estimate magnitude of potential loss or disruption",
      "Estimate the risk for each threat"
    ],
    "outputs": [
      "List of all risks: likelihood, magnitude, risk"
    ],
    "assessment": "Output exists AND aligns with the 6.3 methodology",
    "example": "Replay attack: likelihood Likely (cheap radio tools), impact Major (burglary) → score 9, High. Tap the matrix to explore.",
    "mistakes": [
      "Scoring likelihood but not impact",
      "Using a different scale than defined in 6.3",
      "Ignoring mitigating effects of the operational environment"
    ],
    "visual": {
      "kind": "matrix",
      "mode": "estimation"
    },
    "summary": "Estimate likelihood and impact using the agreed method.",
    "deliverable": "Risk ratings and reasoning"
  },
  {
    "key": "evaluation",
    "title": "Risk evaluation",
    "clause": "6.4.5",
    "tool": "register",
    "graph": {
      "x": 78,
      "y": 530,
      "width": 284,
      "height": 34,
      "labels": [
        "Risk evaluation"
      ],
      "color": "#14b8a6"
    },
    "description": "Compare each estimated risk with the acceptance criteria. Non-acceptable risks need treatment; acceptable ones need a written justification.",
    "inputs": [
      "Risk acceptance criteria (6.3)",
      "Estimated risks (6.4.4)"
    ],
    "requirements": [
      "Compare each risk with the acceptance criteria",
      "Justify risk acceptance"
    ],
    "outputs": [
      "List of evaluated risks",
      "Justification for residual risk acceptance"
    ],
    "assessment": "Output exists AND justification aligns with the 6.3 criteria",
    "example": "Threshold = Medium. Replay attack (High) → treat. Water ingress (Low) → accept, note that the IP rating covers it.",
    "mistakes": [
      "Accepting a risk because treatment is expensive, when that is not in the criteria",
      "Accepting risks with no written justification"
    ],
    "visual": {
      "kind": "matrix",
      "mode": "evaluation"
    },
    "summary": "Compare each risk with the acceptance criteria.",
    "deliverable": "Treatment needs and acceptance rationale"
  },
  {
    "key": "treatment",
    "title": "Risk treatment",
    "clause": "6.5",
    "tool": "review",
    "graph": {
      "x": 70,
      "y": 608,
      "width": 300,
      "height": 44,
      "labels": [
        "Risk treatment"
      ],
      "color": "#f97316"
    },
    "description": "Reduce risk until the residual risk is acceptable. Options must be chosen in strict order of preference. Mitigation changes the risk picture, so reassess afterwards.",
    "inputs": [
      "Risk acceptance criteria and treatment methodology (6.3)",
      "Evaluated risks (6.4.5)"
    ],
    "requirements": [
      "Apply in order: avoid, mitigate, accept, transfer. A lower option shall not be chosen if a higher one is available",
      "Re-evaluate risks after mitigation",
      "Accept/transfer only if acceptable per 6.4.5, documented and justified",
      "Inherent risk: disclose it and recommend mitigations for onboarding, integration and operation"
    ],
    "outputs": [
      "Risk treatment decision with justification per risk"
    ],
    "assessment": "Output exists AND justification aligns with the 6.3 methodology",
    "example": "Replay attack: mitigate with challenge-response, then re-evaluate → Low. A component with no access control by design: accept, and tell integrators to deploy it behind authentication.",
    "mistakes": [
      "Choosing ‘accept’ or ‘transfer’ when mitigation is feasible",
      "Not reassessing after mitigation, which may add new risks",
      "Transferring risk to users without telling them"
    ],
    "visual": {
      "kind": "ladder"
    },
    "summary": "Choose treatment, verify controls and reassess residual risk.",
    "deliverable": "Verified treatment and residual risk"
  },
  {
    "key": "communication",
    "title": "Risk communication",
    "clause": "6.6",
    "tool": "documentation",
    "graph": {
      "x": 70,
      "y": 684,
      "width": 300,
      "height": 44,
      "labels": [
        "Risk communication"
      ],
      "color": "#ec4899"
    },
    "description": "Tell stakeholders about the residual risks and what they must do about them, in a form that suits each stakeholder, including accessibility.",
    "inputs": [
      "Threats (6.4.3.4)",
      "Risks (6.4.4.4)",
      "Treatment decisions (6.5.4)"
    ],
    "requirements": [
      "Use a method and terminology that meet each stakeholder’s needs; consider accessibility",
      "Include: residual risks, recommended mitigations, product-context assumptions, expectations on users and integrators"
    ],
    "outputs": [
      "Risk treatment information for the stakeholder",
      "What is expected from the user, added to the information and instructions to the user"
    ],
    "assessment": "Output exists AND contains enough information to mitigate the risk",
    "example": "User manual: ‘Never share the digital key; re-pair after losing your phone’ as text, pictogram and audio. Integrator note: ‘Needs an authenticated network.’",
    "mistakes": [
      "Putting risks only in a website PDF that blind users cannot reach",
      "Jargon for consumers, too little detail for integrators",
      "Not adding user expectations to the CRA Annex II instructions"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "Residual risks",
        "Recommended mitigations",
        "Context assumptions",
        "User and integrator expectations"
      ]
    },
    "summary": "Share residual risks and mitigations with users and integrators.",
    "deliverable": "Stakeholder guidance and instructions"
  },
  {
    "key": "monitoring",
    "title": "Risk monitoring and review",
    "clause": "6.7",
    "tool": "monitoring",
    "graph": {
      "x": 70,
      "y": 760,
      "width": 300,
      "height": 44,
      "labels": [
        "Monitoring & review"
      ],
      "color": "#22c55e"
    },
    "description": "Review the risk management regularly and whenever something changes. Updates may flow back to any earlier element (the loop in Figure 1).",
    "inputs": [
      "Context, criteria, evaluated risks, treatment decisions, stakeholder information"
    ],
    "requirements": [
      "Determine and justify the review frequency based on risk",
      "Review regularly, when exposure or threat landscape changes, and when issues occur (incident, exploited vulnerability, obsolete component)",
      "Review covers at least the relevant parts of Clause 6"
    ],
    "outputs": [
      "Review regularity and its justification",
      "Updated Clause 6 documentation if a review was triggered"
    ],
    "assessment": "Regularity determined AND reasonable; updates cover the trigger",
    "example": "A new BLE vulnerability is published: threat model updated, replay risk re-rated, patch and advisory issued.",
    "mistakes": [
      "‘Annual review’ with no justification",
      "Not reviewing after an incident",
      "Fixing the code but not the risk documentation"
    ],
    "visual": {
      "kind": "chain",
      "items": [
        "Trigger",
        "Review Clause 6",
        "Update documents",
        "Re-communicate"
      ]
    },
    "summary": "Schedule reviews and reassess when conditions change.",
    "deliverable": "Review schedule and updated assessment"
  }
];

export const riskTreatmentOptions = [
  {
    "title": "1 · Avoid",
    "color": "#86efac",
    "description": "Choose not to include a component, or change the context. Example: use a memory-safe language; remove an unneeded interface. Changing the context requires reassessment."
  },
  {
    "title": "2 · Mitigate",
    "color": "#fde047",
    "description": "Reduce likelihood or impact. Example: challenge-response for unlock. Reassess afterwards: mitigation can add new risks."
  },
  {
    "title": "3 · Accept",
    "color": "#fdba74",
    "description": "Only if within the acceptance criteria. Inherent risks must be disclosed to the user with mitigation advice."
  },
  {
    "title": "4 · Transfer",
    "color": "#fca5a5",
    "description": "Residual risk passes to the user. Only when acceptable, documented and justified, and clearly communicated."
  }
];
