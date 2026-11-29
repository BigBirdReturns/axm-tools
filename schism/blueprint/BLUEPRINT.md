# SCHISM: the supplier-exit inquiry

Six ownership questions, the common data layer, and the evidence that would settle them.

As of 2026-11-29.

SCHISM asks whether the customer can retain useful work, lawful maintenance, and accepted records when a supplier leaves. The June inquiry spans six areas of system dependence. The application stack demonstrates a bounded part of that inquiry; the wider substitution claims remain open.

## What the inquiry covers

The June 26 dossier examined control over a heterogeneous system and the contracts that sustain it. Its five named control surfaces were compute, boot, communications, update, and evidence. Its final control test named six substitution areas. Those are different organizing views, and a working deployment tool does not satisfy either view by itself.

This reconstruction preserves the ownership and procurement questions. It connects them to the current Anduril/Lattice common-data-layer position and states the evidence available at each boundary. The historic public edition remains a separate, unchanged publication.

The present SCHISM Stack packages, signs, runs, updates, restores, and transfers applications. Its application-level trust decisions do not control a device's platform trust, and its file handoffs do not establish a replacement for a vendor's live data layer. No inspected SCHISM result establishes data leaving an authorized Lattice deployment or a successor operating that deployment.

The commercial thesis concerns the price of dependence: a supplier's value comes partly from integration and support, and may also come from the customer's cost of leaving. Customer-controlled continuity can make that second component contestable. Its financial effect requires actual adoption, lawful substitution, and measured transition costs.

## Terms and boundaries

| Term | Meaning | Boundary |
| --- | --- | --- |
| Application lifecycle | Packaging, publisher authorization, deployment, updates, rollback, backup, restoration, and operating history for a defined program. | This is the scope of the current SCHISM Stack. A program may still depend on a proprietary service or unavailable maintenance rights. |
| Common data layer | The shared meanings, identities, relationships, interfaces, registries, and exchanges that let separate applications use common information. | Lattice, Palantir Foundry, and Raft occupy parts of the Army's documented baseline. Moving a program does not establish that its data relationships and dependencies survive elsewhere. |
| Data portability | An authorized recipient can receive records together with their documented meaning, provenance, relationships, and applicable use restrictions. | An export file alone establishes neither completeness at the source nor a successor's right and ability to operate the surrounding service. |
| Supplier substitution | A successor assumes a defined obligation under the customer's authority, with the work and necessary records continuing within agreed acceptance limits. | A new supplier's signature establishes publisher identity. Maintenance also requires suitable source, documentation, dependencies, skills, and rights. |
| Evidence and acceptance | Observed behavior supports a claim under its recorded conditions; the responsible customer determines whether the scope and commitments meet its need. | In-house demonstrations, supplier descriptions, negotiated agreements, and customer acceptance are separate evidence classes. |

## Six areas of supplier dependence

### 1. Compute and execution environment

**Original headings:** 02. Five Sovereignty Surfaces; 03. The Lock-In Map; 04. The Three-Lane Architecture; 06. The Hard Rehost Test; 10. The Final Control Test.

**Ownership question:** Which documented dependencies and support obligations determine whether the customer can move a program to another supported environment?

**Current evidence: partial application evidence.** Retained SCHISM evidence covers application operation and handoff on supported Windows and Linux environments. That establishes an application-level continuity example with stated runtime prerequisites.

**Vendor evidence:** Lattice's public principles describe local-first processing. The Army's common baseline establishes integration responsibilities; neither source is evidence that SCHISM replaces the underlying execution environment.

**Missing evidence:** No evaluated result here establishes substitution of a production compute platform, its proprietary runtime dependencies, or its support obligations.

**Acceptance question:** Can the purchaser identify every dependency retained after the move, who may maintain it, and which previously accepted properties require a new acceptance decision?

Sources: [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [STACK](https://bigbirdreturns.github.io/axm-tools/schism/guide.html) · [LATTICE-PRINCIPLES](https://developer.anduril.com/guides/concepts/principles) · [ARMY-JUNE](https://www.army.mil/article-amp/293409/army_and_industry_align_on_common_data_baseline_as_next_generation_command_and_control_moves_from_prototyping_to_delivery).

### 2. Acceptance and signing authority

**Original headings:** 02. Five Sovereignty Surfaces; 03. The Lock-In Map; 05. Root Of Trust; 09. The Contract Package; 10. The Final Control Test.

**Ownership question:** Who may authorize a supplier, accept a change, withdraw that authority, and appoint a successor, and which authority survives termination?

**Current evidence: partial application evidence.** The retained successor sequence records explicit customer authorization of a second application publisher and refusal of unauthorized or revoked-publisher releases. It contains 38 commands: 33 successes and five expected authorization refusals. One person controlled the four logical roles on one Linux machine.

**Vendor evidence:** The public Lattice SDK agreement reserves compatibility decisions to Anduril and defines the developer license. It does not disclose the negotiated authority or platform trust arrangements of a government customer.

**Missing evidence:** Application publisher checks do not establish control of platform trust, a production approval process, or a customer's separate negotiated rights.

**Acceptance question:** Do the signed agreement and responsibility record name the actual customer decision owner, the permitted scope, successor authority, and the consequences of revocation?

Sources: [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json) · [LATTICE-LICENSE](https://developer.anduril.com/license).

### 3. Communications and interface dependence

**Original headings:** 02. Five Sovereignty Surfaces; 03. The Lock-In Map; 07. RF Sovereignty; 09. The Contract Package; 10. The Final Control Test.

**Ownership question:** Which interface, documentation, licensing, and support dependencies determine whether the customer can choose another communications service?

**Current evidence: untested at the original scope.** SCHISM's portable application and record handoffs establish file-based continuity at their declared boundary. They provide no evaluated communications-system substitution result.

**Vendor evidence:** Lattice documents open data exchange and intermittent network operation. Those are relevant supplier capabilities; they leave supplier-exit rights and accepted replacement behavior to separate evidence.

**Missing evidence:** The reviewed record contains no authorized production communications transition, corresponding acceptance, or contract demonstrating successor support rights.

**Acceptance question:** Are interface meanings, compatibility limits, data-use rights, service obligations, and transition responsibilities explicit enough for a qualified successor to price the obligation?

Sources: [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [STACK](https://bigbirdreturns.github.io/axm-tools/schism/guide.html) · [LATTICE-PRINCIPLES](https://developer.anduril.com/guides/concepts/principles) · [LATTICE-OVERVIEW](https://developer.anduril.com/guides/concepts/overview).

### 4. Update and maintenance provider

**Original headings:** 02. Five Sovereignty Surfaces; 03. The Lock-In Map; 06. The Hard Rehost Test; 09. The Contract Package; 10. The Final Control Test.

**Ownership question:** Can the customer lawfully appoint another maintainer while preserving the program's data, history, and approval responsibility?

**Current evidence: partial application evidence.** The retained command record shows a successor building from supplied application source, customer-authorized deployment, continued use of existing data, and subsequent updates and rollback within the successor's releases.

**Vendor evidence:** Lattice's API documentation describes SDK versioning and support. The public SDK license permits development within its terms and separately recognizes open-source component licenses.

**Missing evidence:** The observed successor already possessed the small application's source. The result establishes no right to maintain an unavailable proprietary program, and no production device-maintenance outcome.

**Acceptance question:** Does the customer receive both the agreed maintenance materials and the matching permissions, with third-party restrictions and the support term stated?

Sources: [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json) · [LATTICE-API](https://developer.anduril.com/reference/overview/overview) · [LATTICE-LICENSE](https://developer.anduril.com/license) · [AFARS](https://www.acquisition.gov/afars/e-2.1-conduct-acquisition-planning).

### 5. Existing-asset support transition

**Original headings:** 03. The Lock-In Map; 08. Zombie Hardware; 09. The Contract Package; 10. The Final Control Test.

**Ownership question:** Which records, remaining support commitments, rights, and acceptance responsibilities determine whether an existing asset retains useful value after a supplier change?

**Current evidence: untested at the original scope.** Application installation on another machine establishes software continuity under the tested prerequisites. It supplies no condition assessment or support transition for an existing physical asset.

**Vendor evidence:** The Army describes a multivendor NGC2 ecosystem with distinct integration leads and common components. This establishes an organizational architecture, not a completed SCHISM transition of an existing asset.

**Missing evidence:** No evaluated existing-asset transition, lifecycle cost result, independent condition assessment, or accepted replacement obligation exists in this record.

**Acceptance question:** Can the owner identify the asset, retained utility, remaining dependencies, necessary rights, transition costs, and the accountable acceptance authority before choosing reuse or retirement?

Sources: [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [PUBLIC-EDITION](https://bigbirdreturns.github.io/axm-tools/schism/SCHISM.md) · [ARMY-JUNE](https://www.army.mil/article-amp/293409/army_and_industry_align_on_common_data_baseline_as_next_generation_command_and_control_moves_from_prototyping_to_delivery).

### 6. Recovery and successor support

**Original headings:** 03. The Lock-In Map; 05. Root Of Trust; 09. The Contract Package; 10. The Final Control Test.

**Ownership question:** What documented authority, records, and support commitments remain available when the original supplier can no longer perform?

**Current evidence: partial application evidence.** The retained sequence records application backup and restoration into a fresh operator state, preservation of five existing ledger entries, a sixth entry after continuation, and verification of exported evidence. Revocation of the original publisher prevented rollback to its release.

**Vendor evidence:** A local-first architecture can support interrupted connectivity. It does not, by itself, establish recovery under a successor's authority after supplier withdrawal.

**Missing evidence:** The result covers application state and publisher policy. It supplies no production-system recovery, successor service agreement, or independent organization assuming that obligation.

**Acceptance question:** Are the interruption triggers, authorized recipient, retained materials, support term, approval responsibility, and fallback consequences documented and accepted?

Sources: [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json) · [LATTICE-PRINCIPLES](https://developer.anduril.com/guides/concepts/principles).

## The dependency and lock-in map

The original lock-in map traced dependence beneath the application. This public reconstruction expresses those dependencies as ownership and support obligations. The common-data-layer row adds the present Anduril question without treating it as an implemented SCHISM component.

| Dependency | Customer commitment to examine | Evidence status |
| --- | --- | --- |
| **Applications and customer records.** Programs can retain useful records while depending on external meanings, services, or permissions. | Defined possession, use, retention, and successor access to the agreed materials. | Application continuity demonstrated in-house. [STACK](https://bigbirdreturns.github.io/axm-tools/schism/guide.html) · [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json) |
| **Data meanings, interfaces, and registries.** Shared identifiers, relationships, registries, and service behavior can bind many applications to a baseline. | A specified delivery and lawful reuse scope that preserves the meaning of the customer's records. | Lattice-origin transfer untested. [ARMY-JUNE](https://www.army.mil/article-amp/293409/army_and_industry_align_on_common_data_baseline_as_next_generation_command_and_control_moves_from_prototyping_to_delivery) · [ARMY-OCTOBER](https://www.army.mil/article/295991) · [LATTICE-OVERVIEW](https://developer.anduril.com/guides/concepts/overview) |
| **Runtime and operating-environment support.** An application inherits prerequisites and maintenance dependencies from the environment supporting it. | Documented prerequisites, support scope, and responsibility for changes. | Supported application environments only. [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [STACK](https://bigbirdreturns.github.io/axm-tools/schism/guide.html) |
| **Platform and component support.** Vendor-owned support material and component lifecycles can constrain otherwise portable software. | Priced lifecycle support, relevant delivery rights, and a declared third-party dependency inventory. | System-level substitution untested. [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [PUBLIC-EDITION](https://bigbirdreturns.github.io/axm-tools/schism/SCHISM.md) |
| **Institutional acceptance authority.** An organization must be entitled and able to accept a change or appoint a successor. | Named decision ownership, authorized purposes, and a documented transition of responsibility. | Application publisher policy demonstrated in-house. [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json) |
| **Maintenance, recovery, and evidence custody.** The party holding the necessary records and support capability may determine the practical cost of leaving. | Continued access to the agreed records, support obligations, and lawful successor use. | Application-level evidence; wider obligations open. [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json) |

The relationships are explicit: applications depend on shared data meaning and supported execution; runtime support inherits platform dependencies; the institution governs acceptance and succession; data context and platform support constrain continuity.

### Trace to the original dependency categories

| Original category, expressed at ownership level | Public review question |
| --- | --- |
| Application and model ownership | Which work and records can the customer lawfully retain? |
| Execution runtime | Which runtime dependencies remain necessary? |
| Operating environment and middleware | Who supports the environment and its changes? |
| Vendor platform support | Which support materials remain vendor-controlled? |
| Platform trust authority | Who is entitled to approve changes at that boundary? |
| Hardware compatibility | Which support and compatibility commitments limit choice? |
| Update and recovery responsibility | Who can assume the obligation when the original supplier leaves? |

## Where Anduril and Lattice sit

**Government announcement.** The Army selected Anduril to lead the NGC2 common data baseline in June 2026, with Lattice and Palantir Foundry for the data mesh and Raft for associated data functions. The baseline identifies supplier roles. It supplies no customer-specific license package and no SCHISM replacement result. [ARMY-JUNE](https://www.army.mil/article-amp/293409/army_and_industry_align_on_common_data_baseline_as_next_generation_command_and_control_moves_from_prototyping_to_delivery).

**Government announcement.** The Army's October announcement describes a modular application ecosystem and approximately $93.6 million in collective initial one-year application awards to other vendors above the existing data and AI capabilities. Competition among applications can coexist with dependence on common infrastructure. [ARMY-OCTOBER](https://www.army.mil/article/295991).

**Company award announcement.** Anduril's October 5 announcement values its NGC2 initial base period at $162.8 million, with options that could increase the total to $1.8 billion over five years. The option ceiling is conditional. Neither figure establishes realized revenue, software margins, or economic damage from SCHISM. [ANDURIL-AWARD](https://www.anduril.com/news/anduril-continues-to-scale-next-generation-command-and-control-across-the-army).

**Published developer agreement.** The public SDK terms define a revocable license for compatible Lattice implementations, reserve compatibility decisions to Anduril, and preserve the separate licenses of open-source components. These are SDK terms. Negotiated government production and data-rights agreements were not inspected. [LATTICE-LICENSE](https://developer.anduril.com/license).

**Author inference.** A supplier can welcome complementary applications while retaining an advantageous position in their shared infrastructure. A credible exit option can reduce the customer's dependence on that position. Measured bargaining leverage, adoption, customer savings, and any change in Anduril valuation remain unestablished. [ARMY-JUNE](https://www.army.mil/article-amp/293409/army_and_industry_align_on_common_data_baseline_as_next_generation_command_and_control_moves_from_prototyping_to_delivery) · [ARMY-OCTOBER](https://www.army.mil/article/295991) · [ANDURIL-AWARD](https://www.anduril.com/news/anduril-continues-to-scale-next-generation-command-and-control-across-the-army).

## Proposed buyer acceptance schedule

This schedule identifies review questions, records, and decision owners for a defined procurement. Every row is a proposed review item; no negotiated right, supplier commitment, or completed acceptance is asserted. The applicable agreement and responsible contracting authority determine the result.

| Review stage | Topic and question | Requested record and acceptance boundary | Decision owner | Source basis |
| --- | --- | --- | --- | --- |
| Before solicitation; verify at delivery | **Delivery and completeness.** Which materials must arrive, in what documented form, by what date, and against which completeness criteria? | A delivery schedule linked to the named customer need and acceptance owner. Possession of a file does not establish that all promised material arrived. | Customer program and contracting owners | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [AFARS](https://www.acquisition.gov/afars/e-2.1-conduct-acquisition-planning) |
| Before award; revisit when scope changes | **Rights matching the delivered materials.** Which parties may use, retain, maintain, modify, or share each category of material with an authorized successor? | A rights schedule that identifies restrictions and the permitted purpose for each material category. Delivery and licensing are separate commitments. Applicable terms require the actual instrument. | Contracting authority with counsel | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [AFARS](https://www.acquisition.gov/afars/e-2.1-conduct-acquisition-planning) |
| At proposal; refresh when dependencies change | **Third-party obligations.** Which suppliers own or control dependencies, and do the promised permissions extend through those relationships? | A supplier and restriction inventory, including the relevant subcontractor commitments. A prime supplier's promise cannot establish an absent third party's permission. | Supplier declaration and customer review | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [AFARS](https://www.acquisition.gov/afars/e-2.1-conduct-acquisition-planning) |
| Before award; revisit on baseline changes | **Interface and data meaning.** Which meanings, interfaces, and configuration records must remain understandable to the customer and a lawful successor? | An identified interface and information baseline with corresponding rights and responsibility for changes. Published terminology and an export format do not establish complete service substitution. | Customer architecture and contracting owners | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [USC-4402](https://uscode.house.gov/us/usc/t10/s4402/) |
| Before acceptance; each material change | **Authority and configuration responsibility.** Who owns the decision to accept a change, and which records identify the accepted configuration and remaining obligations? | Named decision ownership and a traceable acceptance record. Technical success does not create procurement, safety, or other institutional approval. | Designated customer acceptance authority | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [USC-4402](https://uscode.house.gov/us/usc/t10/s4402/) |
| Before award; at support withdrawal | **Withdrawal and succession.** What becomes available to an authorized successor when support ends, and which responsibilities persist? | Defined triggering conditions, eligible recipients, support commitments, and transition responsibilities. These are subjects for negotiation, not a claim to unrestricted supplier intellectual property. | Customer contracting and support owners | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) |
| Before award; recurring support review | **Support lifetime and economics.** How are support duration, end-of-life changes, transition assistance, and unresolved dependencies priced? | A dated support and cost schedule with decision ownership for renewal or accepted dependence. No savings or payback follows until costs and outcomes are measured for a real engagement. | Customer support and financial owners | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [PUBLIC-EDITION](https://bigbirdreturns.github.io/axm-tools/schism/SCHISM.md) |
| At delivery and each handover | **Evidence retention and usable continuity.** Who retains decision records, correction history, provenance, and the context needed for later review? | A records schedule with completeness criteria, access rights, retention period, and receiving-party acknowledgement. Cryptographic integrity verifies received bytes; source completeness and the truth of declarations require separate evidence. | Customer records custodian and receiving organization | [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [STACK](https://bigbirdreturns.github.io/axm-tools/schism/guide.html) |

## Evidence ledger

**The June inquiry covers system dependence and sustainment rights. Status: Retained author source.** High-level reconstruction linked to original section headings and the retained artifact digest. The original private artifact is not republished. Its provenance establishes prior existence, not predictive success. [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [PUBLIC-EDITION](https://bigbirdreturns.github.io/axm-tools/schism/SCHISM.md).

**SCHISM supports operator-owned application lifecycle and handoff. Status: Observed in-house, bounded.** Supported application runtime, source, publisher policy, data, and operating history. Runtime prerequisites remain; the result does not extend to a proprietary data service or physical system. [STACK](https://bigbirdreturns.github.io/axm-tools/schism/guide.html) · [STACK-EVIDENCE](https://bigbirdreturns.github.io/axm-tools/schism/evidence.html).

**A successor can build and update an application when it has the necessary source and the customer authorizes it. Status: Retained in-house execution, publicly projected.** 38 retained commands: 33 successes and five expected authorization refusals, across one person, one Linux machine, four signing identities and operator states, and a small application. The 38 commands are distinct from the release's 38 automated source tests. Source availability was required; a second organization did not take over. Revocation removed rollback to the original publisher. [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json).

**SCHISM carries a customer's existing work out of Lattice. Status: Untested.** No inspected authorized Lattice export, verified semantic transfer, or customer-accepted successor service. Public Lattice documentation describes the vendor proposition; it is not execution evidence for this claim. [LATTICE-OVERVIEW](https://developer.anduril.com/guides/concepts/overview).

**All six original substitution areas are satisfied. Status: Untested at the original scope.** The map identifies partial application evidence and remaining system-level questions area by area. Counts of software checks do not change the tested boundary. [JUNE](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json) · [STACK](https://bigbirdreturns.github.io/axm-tools/schism/guide.html) · [SUCCESSOR-REVIEW](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json).

**SCHISM has reduced an incumbent's revenue, pricing power, or valuation. Status: Unestablished.** No measured customer migration, negotiated savings, contract displacement, or valuation effect in the inspected record. The structural thesis remains an inference until a real economic outcome supplies evidence. [ANDURIL-AWARD](https://www.anduril.com/news/anduril-continues-to-scale-next-generation-command-and-control-across-the-army) · [ARMY-JUNE](https://www.army.mil/article-amp/293409/army_and_industry_align_on_common_data_baseline_as_next_generation_command_and_control_moves_from_prototyping_to_delivery).

## Conditions for closing a claim

**A customer-specific continuity commitment is inspectable. Current state: Open.** Identified system scope, applicable delivered materials and rights, third-party restrictions, decision owner, and agreed transition obligations.

**Data continuity is shown at the actual source boundary. Current state: Open for Lattice-origin work.** Authorized, source-identified records; documented meanings and limitations; an independently usable receiving record; and retained discrepancies. A synthetic example supports its own contract only.

**A separate organization accepts a defined support obligation. Current state: Open.** A lawful successor with the required materials, authority, and capacity, plus the customer's acceptance within a named scope.

**Each original area receives an evidence-specific conclusion. Current state: Open at system scope.** Documented acceptance from the responsible authority for the claimed area, retaining unresolved dependencies and any partial outcome.

**The economic proposition is measured. Current state: Open.** Actual transition cost, retained service scope, continuing support cost, and customer outcome. Revenue or valuation effects require their own evidence.

Each area retains its own boundary and outcome. Evidence that closes an application-level question does not close a different system-level question.

## Sources

### JUNE: SCHISM original, June 26, 2026: retained provenance

Jonathan Sandhu · 2026-06-26 · Private author artifact, identified by public provenance.

[Open source](https://bigbirdreturns.github.io/axm-tools/schism/provenance.json)

**Supports:** Original five-surface taxonomy, six final areas, dependency map, and contract inquiry. **Boundary:** Original content was inspected in private custody. The public provenance identifies its bytes and reported date; it does not publish the original or independently timestamp it.

### PUBLIC-EDITION: SCHISM public edition 1.2

Jonathan Sandhu · 2026-11-26 · Public author analysis.

[Open source](https://bigbirdreturns.github.io/axm-tools/schism/SCHISM.md)

**Supports:** Published ownership, sourcing, procurement, and support-continuity argument. **Boundary:** Historical public edition remains unchanged. It is distinct from both the original and this reconstruction.

### STACK: SCHISM operator guide

SCHISM · Undated; reviewed for this edition · Public software documentation.

[Open source](https://bigbirdreturns.github.io/axm-tools/schism/guide.html)

**Supports:** Application lifecycle, trust, prerequisites, and supported operating boundaries. **Boundary:** Documentation and application evidence do not prove a vendor-specific infrastructure replacement.

### STACK-EVIDENCE: SCHISM evidence and source

SCHISM · Undated; reviewed for this edition · Public in-house execution records.

[Open source](https://bigbirdreturns.github.io/axm-tools/schism/evidence.html)

**Supports:** Release-scoped application qualification and reproducible source. **Boundary:** The tests retain their original conditions; this page does not broaden them.

### SUCCESSOR-REVIEW: Successor publisher: public projection of retained execution

In-house reviewer · 2026-11-29 · Public projection of retained in-house execution.

[Open source](https://bigbirdreturns.github.io/axm-tools/schism/blueprint/evidence/successor-publisher-20261129/successor-publisher-evidence.json)

**Supports:** 38 retained command outcomes: 33 successes and five expected authorization refusals; customer-authorized succession, continued records, revocation, maintenance, restoration, and evidence verification. **Boundary:** One person, one Linux machine, four signing identities and operator states, and a small application. Projection of retained files, not a new run; the 38 commands are separate from the release's 38 automated source tests.

The successor projection identifies its retained inputs by digest: `STEPS.json` (`a03a645d8af7c59ffd8bf0e119dfed44b508c048fa8728c2fba38a8556662c0f`), `successor_test.py` (`e2b88b7f048c51c2eb0068297d646d31332e89f833e303644b5fbd50f4d30aed`), and the dated review (`8b301a07a0b5178bd75a7829f7b13fa45ccecf96ceea71b4a5f39cdab4002c28`). The projection adds no new experiment run.

### LATTICE-LICENSE: Anduril Lattice SDK License Agreement

Anduril · 2026-07-31 · Published SDK agreement.

[Open source](https://developer.anduril.com/license)

**Supports:** Developer licensing scope, compatibility discretion, restrictions, and separate open-source component licenses. **Boundary:** Does not establish the terms of a separately negotiated government deployment agreement.

### LATTICE-PRINCIPLES: Lattice development principles

Anduril · Undated; reviewed for this edition · Current supplier documentation.

[Open source](https://developer.anduril.com/guides/concepts/principles)

**Supports:** Local-first processing, open data exchange, and standardized data models. **Boundary:** Supplier description; reviewed here at architecture level.

### LATTICE-OVERVIEW: Building with Lattice

Anduril · Undated; reviewed for this edition · Current supplier documentation.

[Open source](https://developer.anduril.com/guides/concepts/overview)

**Supports:** Applications, integrations, and data services around Lattice. **Boundary:** Does not establish third-party platform independence.

### LATTICE-API: Lattice API overview and versioning

Anduril · Undated; reviewed for this edition · Current supplier documentation.

[Open source](https://developer.anduril.com/reference/overview/overview)

**Supports:** Public API categories and SDK version support. **Boundary:** Versioning policy is distinct from customer production support rights.

### ARMY-JUNE: Army and industry align on common data baseline

U.S. Army Public Affairs · 2026-06-22 · Government announcement.

[Open source](https://www.army.mil/article-amp/293409/army_and_industry_align_on_common_data_baseline_as_next_generation_command_and_control_moves_from_prototyping_to_delivery)

**Supports:** Anduril-led baseline, Lattice/Foundry mesh, Raft roles, and division implementation leads. **Boundary:** Architecture and program responsibility; no inspected contract-rights schedule.

### ARMY-OCTOBER: New contract awards support Army NGC2 software delivery to I Corps

U.S. Army Public Affairs · 2026-10-07 · Government announcement.

[Open source](https://www.army.mil/article/295991)

**Supports:** Multivendor applications and approximately $93.6 million collective initial one-year application awards. **Boundary:** Application ecosystem evidence does not establish substitutability of the common baseline.

### ANDURIL-AWARD: Anduril continues to scale next-generation command and control across the Army

Anduril · 2026-10-05 · Company award announcement.

[Open source](https://www.anduril.com/news/anduril-continues-to-scale-next-generation-command-and-control-across-the-army)

**Supports:** $162.8 million base period and options up to $1.8 billion over five years. **Boundary:** Conditional total, not realized revenue. No inference of an inspected full contract.

### AFARS: AFARS E-2.1 Conduct Acquisition Planning

Acquisition.gov · Undated; reviewed for this edition · Acquisition guidance.

[Open source](https://www.acquisition.gov/afars/e-2.1-conduct-acquisition-planning)

**Supports:** Separate attention to data delivery, corresponding license rights, third-party restrictions, and acceptance. **Boundary:** General planning guidance. The actual instrument and responsible contracting authority determine a customer's rights.

### USC-4402: 10 U.S.C. 4402: modular open system approach

Office of the Law Revision Counsel · 2026-11-23 · Statutory text current through stated date.

[Open source](https://uscode.house.gov/us/usc/t10/s4402/)

**Supports:** For programs within its scope, IP/data deliverables, interfaces, integration, and configuration responsibility form part of the acquisition strategy. **Boundary:** Applies within the statute's specified program scope; it supplies no automatic right to a particular supplier's material.

## Edition and provenance

New high-level analytical edition covering ownership, data portability, procurement, and evidence boundaries. It paraphrases the original inquiry, preserves section traceability, and adds current public sources. Private relationship history, correspondence, contacts, and operational implementation material remain outside this edition.

The retained original is dated 2026-06-26. SHA-256: `9031a44f97fa877850010f994aabd93af17feb8ae47e47e26816054c2792c40e`.

The [historical public edition](https://bigbirdreturns.github.io/axm-tools/schism/SCHISM.md) remains unchanged. The original's five surfaces are Compute, Boot, Communications, Update, Evidence. Its six final areas are Compute substitution; Boot and signing authority; Communications substitution; Update path; Existing-asset rehost; Recovery without the original supplier.

Author: Jonathan Sandhu.
