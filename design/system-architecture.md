# System Architecture

## MSIT 5910 Capstone Project

Evaluating an AI-Assisted Knowledge Management and Decision Support System for Healthcare IT Project Management.

Design baseline approved: December 9, 2026.

## 1. Logical System Architecture

```mermaid
flowchart TD
    U["Healthcare IT Project Personnel"]
    UI["Conversational User Interface"]
    M3["M3 - AI-Assisted Processing"]
    M4["M4 - Decision Support and Validation"]
    M2["M2 - Identity and Access Management"]

    subgraph M1["M1 - Knowledge Management"]
        S["Source Information and Evidence"]
        K["Authoritative Knowledge Repository"]
        O["Generated Outputs"]
    end

    U <--> UI
    UI <--> M3
    M3 <--> M4
    M4 -->|Human-approved employee-assisted save| K
    K -->|Current validated knowledge| M3
    S -->|Supporting evidence| M3
    M4 -->|Reviewed deliverables| O

    M2 -.-> UI
    M2 -.-> M3
    M2 -.-> M4
    M2 -.-> M1
```

## 2. Module Specifications

### M1 - Knowledge Management

Purpose: Preserve organizational knowledge independently of individual employees and AI conversations.

Inputs:
- Project documents and communications.
- Employee-AI collaboration outcomes.
- Human-approved knowledge changes.

Methodology:
- Maintain persistent, structured knowledge records.
- Assign identifiers, metadata, relationships and source references.
- Preserve validated knowledge and revision history.
- Support employee-assisted saving of approved updates.

Outputs:
- Authoritative knowledge records.
- Historical knowledge and revision history.
- Source references and relationships.
- Persistent knowledge available for authorized retrieval.

### M2 - Identity and Access Management

Purpose: Protect organizational knowledge and enforce authorized access.

Inputs:
- User identity and authentication.
- Assigned roles and permissions.
- Information classification and governance policies.

Methodology:
- Leverage Microsoft platform authentication and authorization.
- Apply least privilege and role-based access where supported.
- Enforce security through underlying platform controls.
- Apply governance across all system modules.

Outputs:
- Authenticated and authorized access.
- Controlled retrieval and modification.
- Access restrictions and traceability.

### M3 - AI-Assisted Processing

Purpose: Transform fragmented information into actionable organizational knowledge.

Inputs:
- Project information and supporting evidence.
- Employee questions and contributions.
- Current authoritative repository.

Methodology:
- Open and verify the current repository version.
- Extract, classify and consolidate knowledge.
- Identify relationships, changes and contradictions.
- Analyze risks, decisions and dependencies.
- Distinguish facts, assumptions and recommendations.
- Propose updates for human validation.

Outputs:
- Candidate knowledge changes.
- Analytical findings and draft answers.
- Relationships, conflicts and unresolved questions.
- Supporting knowledge identifiers and source references.

### M4 - Decision Support and Validation

Purpose: Support informed decisions while maintaining human oversight.

Inputs:
- Proposed knowledge changes.
- Authoritative knowledge records.
- AI-generated analysis.
- Employee feedback and approvals.
- Management reporting requests.

Methodology:
- Validate proposed changes against supporting evidence.
- Allow authorized employees to approve, correct or reject changes.
- Return approved changes for persistent storage.
- Generate and validate management deliverables.
- Maintain human accountability for consequential decisions.

Outputs:
- Approved knowledge changes.
- Reviewed reports and executive summaries.
- Handoff and transition plans.
- Decision-support recommendations.
- Documented approvals and outstanding questions.

## 3. Technology Architecture

| Component | Personal Prototype | Enterprise Reference |
|---|---|---|
| Knowledge storage | OneDrive and structured DOCX | SharePoint |
| AI interface | Copilot Notebooks | Microsoft 365 Copilot |
| Collaboration | Synthetic project information | Teams and Exchange |
| Identity | Microsoft account | Microsoft Entra ID |
| Information protection | Supported OneDrive controls | Microsoft Purview |
| Persistence | Employee-assisted saving | Governed update workflows |

## 4. Design Constraints

- Use synthetic healthcare IT project information only.
- Exclude protected health information and confidential employer data.
- Maintain knowledge independently of individual AI conversations.
- Require human validation before authoritative updates.
- Verify successful persistence after approved changes.
- Do not assume autonomous repository updates.
- Distinguish prototype capabilities from proposed enterprise capabilities.

The enterprise reference architecture is conceptual and has not been experimentally validated.
