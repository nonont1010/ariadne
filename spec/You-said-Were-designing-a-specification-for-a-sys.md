# You said We're designing a specification for a sys

*Exported from Gemini on 11/30/2026, 8:10:25 PM*

---

## 👤 You

You said We're designing a specification for a systems analysis, debugging, troubleshooting, mapping and desi… We're designing a specification for a systems analysis, debugging, troubleshooting, mapping and design, and security monitoring system.  It can optionally use an llm. It analyzes source code, application and system graphs, IaC, AWS CI/CD pipeline definitions,

---

## 🤖 Gemini

It looks like your prompt got cut off right after _"AWS CI/CD pipeline definitions,"_—feel free to paste the rest of your thoughts whenever you're ready!

In the meantime, based on what you've shared so far, you are building a **Unified Software Architecture, Observability, and Security Intelligence Platform** (combining static analysis, infrastructure-as-code, runtime topology, and optional LLM-assisted reasoning).

To help you structure a complete engineering specification once you send the rest, here is a foundational blueprint for how these inputs and capabilities connect:

### 1\. Core Architectural Layers

| Layer | Inputs Ingested | Primary Processing Engine |
| --- | --- | --- |
| **Static & Supply Chain** | Source code, ASTs, dependency manifests, AWS CI/CD definitions (CodePipeline, CodeBuild, GitHub Actions) | Deterministic parsers (Tree-sitter?, Semgrep rules, IAM policy simulators) |
| **Infrastructure & Topology** | IaC (Terraform, CloudFormation, CDK), live AWS APIs, service meshes, OpenTelemetry traces | Graph builder constructing a unified **Property Graph** (nodes = services/resources; edges = calls, IAM permissions, data flows) |
| **Runtime & Telemetry** | Logs, metrics, distributed traces, AWS CloudTrail, VPC Flow Logs | Time-series anomaly detection, trace-to-code correlation, blast-radius traversal |
| **Reasoning & Synthesis (Optional LLM)** | Subgraphs, diff contexts, stack traces, compliance policies | Retrieval-Augmented Generation (RAG) / GraphRAG over the deterministic graph—**never** raw unindexed repos |

### 2\. Designing the "Optional LLM" Boundary

Making the LLM optional is a strong architectural choice for enterprise adoption (air-gapped environments, deterministic CI gates, cost control). Structure the system so **deterministic engines remain the source of truth**:

-   **Deterministic Core (LLM-Off Mode):**
    
    -   **Mapping & Design:** Generates C4/architecture diagrams, dependency matrices, and drift reports (IaC vs. live AWS state) purely from graph queries.
        
    -   **Security Monitoring:** Evaluates least-privilege IAM paths, public exposure, and CI/CD privilege escalation vectors using graph reachability algorithms.
        
    -   **Troubleshooting:** Correlates error spikes in traces directly to recent commits and pipeline deployments via commit-SHA tagging.
        
-   **Augmented Intelligence (LLM-On Mode):**
    
    -   **Root-Cause Synthesis:** Feeds the deterministic blast-radius subgraph + relevant code snippets + error logs into the LLM to generate human-readable incident hypotheses.
        
    -   **Natural-Language Graph Querying:** Translates user questions (_"Which internet-facing services can transitively write to the prod-billing RDS instance?"_) into formal graph queries (Cypher/Gremlin).
        
    -   **Automated Remediation:** Proposes IaC patches or pipeline hardening diffs validated against the deterministic policy engine before surfacing to engineers.
        

### What else should we include?

Send over the rest of your prompt (the remaining inputs, specific functional/non-functional requirements, target users, or compliance constraints), and we can flesh this out into a full System Requirements Specification (SRS) with data schemas, ingestion pipelines, and API contracts.

---

## 👤 You

You said The goal of this system is to track configuration and help people diagnose and plan and do security …

The goal of this system is to track configuration and help people diagnose and plan and do security work. It's used for multiple purposes for security operations, for systems planning, for compliance and documentation, for reuse in terms of overall system patterns and general ITIL or other IT infrastructure uses. The data about the systems should be persisted into data storage, including graph databases. Ultimately, this will be connected with an ontology system but can operate independently of the larger ontologies.

---

## 🤖 Gemini

This clarifies the scope significantly. You are specifying an **Enterprise Configuration, Architecture & Security Knowledge Platform (ECASKP)**—essentially a next-generation, graph-backed CMDB (Configuration Management Database) combined with static/IaC/CI-CD analysis, ITIL service management, and optional LLM reasoning, designed to federate cleanly into a broader enterprise ontology.

Below is a comprehensive **System Requirements & Architecture Specification (SRS)** tailored to these exact goals.

## 1\. System Vision & Design Principles

1.  **Deterministic Foundation, Optional AI:** All graph ingestion, configuration tracking, drift detection, compliance rule evaluation, and ITIL impact analysis must execute deterministically without an LLM. The LLM acts strictly as an optional semantic translation, summarization, and hypothesis-generation layer over verified graph subgraphs.
    
2.  **Standalone Core with Federated Ontology Readiness:** The platform operates independently using a self-contained **Core Domain Schema** (covering Code, Infrastructure, Pipelines, Configuration Items, and Controls), while exposing standardized semantic identifiers (URIs/IRIs) and mapping adapters to plug into an external enterprise ontology (e.g., OWL/RDF, Palantir-style ontologies, or internal enterprise knowledge graphs).
    
3.  **Bitemporal & Versioned State:** Because the system serves troubleshooting, compliance, and ITIL change management, it must track both _valid time_ (when a configuration existed in the real world) and _transaction time_ (when the system recorded it), enabling point-in-time historical reconstruction.
    

## 2\. Functional Requirements by Domain

| Domain / Persona | Core Capabilities | Key Graph & Analysis Operations |
| --- | --- | --- |
| **Configuration Management & ITIL** | • Automated Configuration Item (CI) discovery & lifecycle tracking    • Change Impact Analysis (CIA) prior to deployments    • Problem & Incident correlation to recent CI mutations | • `N`\-hop upstream/downstream dependency traversal    • Diffing graph snapshots between `t1` and `t2`    • Mapping CIs to ITIL Business Services, SLAs, and Owners |
| **Security Operations (SecOps)** | • Blast-radius & lateral movement path calculation    • IAM effective-permission and CI/CD privilege escalation analysis    • Vulnerability prioritization (CVE-to-internet-exposure pathing) | • Shortest-path / reachability queries from untrusted entry points to crown-jewel data stores    • Correlating runtime anomalies (CloudTrail/telemetry) with static code/IaC definitions |
| **Systems Planning & Reuse** | • Automated architecture mapping (C4 / topology views)    • Reference pattern detection & cataloguing    • Anti-pattern and single-point-of-failure (SPOF) detection | • Subgraph isomorphism / structural motif matching to identify reusable system patterns    • Cross-repo/cross-account component similarity indexing |
| **Compliance & Documentation** | • Continuous control verification (SOC 2, ISO 27001, NIST 800-53)    • Auto-generated System Security Plans (SSPs) & architecture docs    • Immutable audit trails for configuration changes | • Policy-as-Code (OPA/Rego or Cypher/SHACL) assertions evaluated continuously on graph commits    • Automated evidence linking (Control → Resource → Pipeline Run → Commit) |

## 3\. Data Architecture & Persistence Layer

To support high-speed graph traversals, time-series configuration history, full-text/AST code search, and semantic ontology alignment, use a **polyglot persistence architecture**:

### A. Primary Graph Store (Labeled Property Graph)

-   **Purpose:** Real-time dependency mapping, blast-radius traversal, ITIL impact analysis, and pattern matching.
    
-   **Core Node Labels (Internal Core Schema):**
    
    -   _Code & Build:_ `Repository`, `Commit`, `ASTNode` (Service, APIEndpoint, DataModel), `Artifact`, `Pipeline` (AWS CodePipeline/CodeBuild), `PipelineStage`
        
    -   _Infrastructure & Config:_ `IaCModule` (Terraform/CDK/CloudFormation), `CloudResource` (EC2, Lambda, RDS, S3, IAMRole, SecurityGroup), `ConfigurationState` (versioned key-value snapshots)
        
    -   _ITIL & Governance:_ `BusinessService`, `ConfigurationItem`, `ChangeRequest`, `Incident`, `ComplianceControl`, `SystemPattern`
        
-   **Core Edge Types:** `DEFINES`, `DEPLOYS_TO`, `DEPENDS_ON`, `ASSUMES_ROLE`, `ALLOWS_NETWORK_FLOW`, `READS_FROM`, `WRITES_TO`, `IMPLEMENTS_PATTERN`, `SATISFIES_CONTROL`, `IMPACTED_BY`.
    

### B. Supporting Storage Engines

-   **Temporal / Document Store:** Stores full raw configuration snapshots, IaC state files, AST JSON payloads, and compliance evidence logs indexed by `(ci_id, valid_from, valid_to)`.
    
-   **Vector & Lexical Search Index:** Indexes code chunks, documentation, runbooks, and pattern descriptions to support hybrid retrieval when LLM mode is enabled.
    

## 4\. Ontology Integration Architecture

To operate independently while remaining seamlessly connectable to a larger enterprise ontology:

```
┌─────────────────────────────────────────────────────────────────┐
│                External Enterprise Ontology (Optional)          │
│         (Corporate Entities, Business Units, Data Domains,      │
│          Enterprise Risk Taxonomy, Master Asset Catalog)        │
└───────────────────────────────┬─────────────────────────────────┘
                                │ Semantic Bridge (URI / JSON-LD / RDF Mapping)
┌───────────────────────────────▼─────────────────────────────────┐
│             System Core Graph (Self-Contained Schema)           │
│                                                                 │
│  [Code/AST] ──► [AWS CI/CD] ──► [IaC / Cloud] ──► [ITIL / Sec]  │
└─────────────────────────────────────────────────────────────────┘

```

1.  **Canonical URI Minting:** Every internal node is assigned an immutable, deterministic URI (e.g., `urn:sysgraph:aws:123456789012:rds:prod-orders`) alongside local graph IDs.
    
2.  **External Reference Slots (`sameAs` / `mapsTo`):** Every core entity includes an extensible `external_uris[]` and `ontology_bindings{}` property block. When disconnected, these remain empty or self-referential; when connected, an **Ontology Adapter Service** synchronizes entity mappings via OWL `owl:sameAs` or SKOS mapping predicates without altering the internal schema.
    
3.  **Decoupled Schema Evolution:** Internal parsers only write to the Core Schema. An asynchronous **Semantic Projector** translates internal subgraphs into RDF triples or ontology-compliant payloads when external synchronization is enabled.
    

## 5\. System Processing Pipeline & LLM Boundary

### Stage 1: Deterministic Ingestion & Normalization

-   **Source Code & ASTs:** Language-agnostic parsing (e.g., Tree-sitter / LSIF) extracts service boundaries, outbound HTTP/RPC clients, database queries, and secret references.
    
-   **AWS CI/CD & IaC:** Parses CloudFormation/Terraform/CDK plans and AWS CodePipeline/CodeBuild definitions to link source repositories directly to target AWS accounts, IAM execution roles, and deployed resources.
    
-   **Runtime & Drift Reconciliation:** Ingests AWS Config, CloudTrail, and OpenTelemetry service graphs to reconcile _declared state_ (IaC) against _actual state_ (live environment), flagging configuration drift as explicit graph edges (`DRIFTED_FROM`).
    

### Stage 2: Deterministic Analytics Engine (Always Active)

-   **ITIL Change Risk Scoring:** Calculates blast radius, downstream tier-1 service count, and active incident overlap before a pipeline executes.
    
-   **Security Pathfinding:** Evaluates transitive IAM permissions (`iam:PassRole`, trust policies) and network reachability (Security Groups + NACLs + Route Tables).
    
-   **Pattern Extraction:** Identifies recurring multi-resource topologies (e.g., _API Gateway → Lambda → DynamoDB with DLQ_) and tags them against an internal **Pattern Library** for reuse.
    

### Stage 3: Optional LLM Reasoning Layer (Pluggable / Air-Gap Safe)

Controlled via feature flags and strict data-egress policies (`LOCAL_LLM`, `ENTERPRISE_API`, or `DISABLED`):

-   **GraphRAG Context Assembler:** Extracts a bounded, token-budgeted subgraph + exact configuration diffs around a target node before invoking the LLM—preventing hallucination.
    
-   **Capabilities Enabled When Active:**
    
    -   _Natural Language to Graph Query (NL2Cypher/Gremlin)_ with read-only execution sandboxing.
        
    -   _Automated Audit & Architecture Narrative Generation_ (e.g., drafting compliance control narratives or onboarding docs directly from verified graph edges).
        
    -   _Root-Cause Triage Assistant_ correlating recent IaC/code commits with incident symptoms.
        
    -   _Pattern Recommendation_ during system design (_"Based on your throughput and compliance tags, reuse Pattern #14"_).
        

## 6\. Non-Functional Requirements (NFRs)

-   **Deployment Flexibility:** Must support fully air-gapped on-premises / VPC-isolated deployment (with LLM disabled or running local open-weights models) as well as cloud-native deployment.
    
-   **Provenance & Explainability:** Every node, edge, and compliance status must carry `source_artifact`, `parser_version`, `ingested_at`, and `confidence_score` metadata. LLM-generated insights must be tagged `is_synthetic: true` and cite exact graph node IDs.
    
-   **RBAC & Multi-Tenancy:** Graph-level access controls ensuring teams only query repositories, AWS accounts, and security findings within their authorized scope.
    
-   **Performance Targets:** Single-node 4-hop impact/blast-radius traversal under `< 250ms`; incremental CI/CD commit ingestion and policy evaluation under `< 30s` to function as a synchronous deployment gate.

---

## 👤 You

You said It should be able to work with leanix as a system of record amongst others

It should be able to work with leanix as a system of record amongst others

---

## 🤖 Gemini

Integrating with **SAP LeanIX** (and other Enterprise Architecture / CMDB systems of record like ServiceNow, Backstage, or Ardoq) fits directly into the federated architecture. Rather than treating LeanIX as just another passive data source, the specification should define a **Bidirectional System-of-Record (SoR) Federation Layer** with explicit authority boundaries.

In an enterprise stack, LeanIX excels at **business capability mapping, application lifecycle governance (TIME/PACE), and organizational ownership**, whereas your system excels at **deep technical ground truth** (ASTs, IaC, CI/CD pipelines, IAM permissions, and runtime drift).

Here is how to specify the **External System-of-Record (SoR) Integration Architecture** for LeanIX and peer platforms.

### 1\. Authority & Source-of-Truth Matrix (Split-Brain Prevention)

To prevent synchronization loops and conflicting overwrites, every entity attribute must have a designated **Authoritative Source**:

| Domain / Entity | Authoritative System of Record | Sync Direction | Purpose in Platform |
| --- | --- | --- | --- |
| **Business Capabilities, Value Streams, Organizations, Cost Centers** | **LeanIX** (Primary EA SoR) | `LeanIX ──► Core Graph` | Grounds technical blast-radius and security findings in business criticality (e.g., _"Tier-1 Revenue Capability"_). |
| **Application Fact Sheets, Lifecycle Phase (Plan/Phase-In/Active/Phase-Out), Business Owners** | **LeanIX** (or ServiceNow APM) | `LeanIX ◄──► Core Graph` (Split fields) | LeanIX owns governance metadata; Core Graph enriches Fact Sheets with discovered technical components. |
| **Source Repos, CI/CD Pipelines, IaC Modules, Cloud Resources, Dependencies** | **Core Graph** (Technical Ground Truth) | `Core Graph ──► LeanIX / CMDB` | Eliminates stale manual architecture diagrams in LeanIX by pushing verified technical topologies and interface dependencies. |
| **Incidents, Change Requests, Operational SLAs** | **ITSM** (e.g., ServiceNow / Jira SM) | `ITSM ◄──► Core Graph` | Links live incidents/changes to exact code/IaC diffs and LeanIX Application Fact Sheets. |

### 2\. LeanIX Fact Sheet Mapping Model

The integration layer translates between your internal Core Graph schema and the **LeanIX Meta Model v4** (via LeanIX Integration API / GraphQL API / Webhooks):

-   **`BusinessCapability` / `Organization` (LeanIX) ──► `DomainContext` (Core Graph):** Imported as read-only governance nodes linked via `SUPPORTS_CAPABILITY` and `OWNED_BY_TEAM`.
    
-   **`Application` Fact Sheet (LeanIX) ◄──► `LogicalService` / `ApplicationBoundary` (Core Graph):**
    
    -   Matched using deterministic correlation keys (`leanix_fact_sheet_id`, repo tags, AWS resource tags, or `catalog-info.yaml` annotations).
        
    -   **Inbound to Core Graph:** Imports `Lifecycle` status (flagging active infrastructure running an application marked _End-of-Life_ in LeanIX as a high-severity compliance/security violation).
        
    -   **Outbound to LeanIX:** Publishes discovered `Interface` Fact Sheets (API endpoints, event topics, DB connections) and `ITComponent` Fact Sheets (AWS RDS, EKS, Lambda, third-party libraries) derived directly from AST and IaC analysis.
        
-   **`TechCategory` / `ITComponent` (LeanIX) ◄──► `SystemPattern` & `Artifact` (Core Graph):** Synchronizes approved technology standards. If a developer introduces an unapproved database or IaC pattern in a PR, the system flags a **Technology Standards Drift** violation before deployment.
    

### 3\. Connector & Federation Architecture

To support LeanIX alongside ServiceNow CMDB, Backstage, or custom enterprise ontologies without coupling core logic to vendor APIs, introduce a **Pluggable SoR Adapter Bus**:

```
┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐
│    SAP LeanIX    │   │  ServiceNow CMDB │   │ Enterprise OWL / │
│  (GraphQL / iAPI)│   │   (Table / IRE)  │   │  Custom Ontology │
└────────┬─────────┘   └────────┬─────────┘   └────────┬─────────┘
         │                      │                      │
┌────────▼──────────────────────▼──────────────────────▼─────────┐
│             System-of-Record (SoR) Adapter Bus                 │
│  • Identity Resolution & Reconciliation Engine (ID Mapping)    │
│  • Field-Level Ownership & Conflict Policy Enforcement         │
│  • Rate-Limiting, Change-Data-Capture (CDC) & Outbox Queue     │
└───────────────────────────────┬────────────────────────────────┘
                                │ Canonical Internal Events
┌───────────────────────────────▼────────────────────────────────┐
│                    Core Graph & Temporal Store                 │
└────────────────────────────────────────────────────────────────┘

```

#### Key Adapter Mechanisms

1.  **Identity Resolution & Entity Reconciliation:**
    
    -   Maintains an `ExternalIdentityMap` table linking internal canonical URIs (`urn:sysgraph:...`) to external IDs (`leanix:uuid`, `snow:sys_id`, `backstage:entity_ref`).
        
    -   Supports multi-signal matching rules: explicit annotations (e.g., `leanix-id` in Terraform tags or repo metadata), deterministic naming heuristics, and manual steward overrides.
        
2.  **Webhook + Polling Hybrid Ingestion:**
    
    -   Subscribes to LeanIX real-time webhooks (`FACT_SHEET_UPDATED`, `RELATION_CREATED`) for immediate governance updates, paired with scheduled full-state reconciliation sweeps to guarantee eventual consistency.
        
3.  **Human-in-the-Loop Outbound Staging (Optional Gate):**
    
    -   Enterprise Architects often guard LeanIX data hygiene strictly. Outbound updates discovered by code/IaC scanning can either auto-commit (for verified technical `ITComponents`) or land in a **Pending Architecture Discovery Queue** for EA review before mutating LeanIX Fact Sheets.
        

### 4\. High-Value Cross-System Use Cases Unlocked

-   **Shadow IT & Zombie Infrastructure Detection:** Detects AWS stacks and CI/CD pipelines running in production with no corresponding `Application` Fact Sheet in LeanIX—or infrastructure still active past a LeanIX `End-of-Life` date.
    
-   **Business-Weighted Security Prioritization:** Combines a critical IAM/network exposure path from the Core Graph with LeanIX `BusinessCriticality = Mission Critical` and `DataClassification = PCI/PII` to auto-escalate SecOps triage.
    
-   **Pattern Reuse & Governance:** When a team plans a new service, the system queries LeanIX for existing applications serving similar `BusinessCapabilities` and surfaces their verified Core Graph `SystemPatterns` and Terraform modules for reuse.

---

## 👤 You

You said Compile all components discussed so far into a structured, end-to-end System Requirements Specificat…

Compile all components discussed so far into a structured, end-to-end System Requirements Specification (SRS) document.

---

## 🤖 Gemini

# System Requirements Specification (SRS)

## Enterprise Configuration, Architecture & Security Knowledge Platform (ECASKP)

**Document Version:** 1.0

**Status:** Baseline Architecture Specification

**Target Domain:** Systems Analysis, Security Operations (SecOps), Enterprise Architecture (EA), ITIL Configuration Management, and Compliance Governance

## 1\. Introduction

### 1.1 Purpose

This document defines the functional, architectural, data, integration, and non-functional requirements for the **Enterprise Configuration, Architecture & Security Knowledge Platform (ECASKP)**. The system provides a deterministic, graph-backed engine for analyzing source code, application topologies, Infrastructure-as-Code (IaC), and AWS CI/CD pipelines, unified with ITIL configuration management, security monitoring, and bidirectional System-of-Record (SoR) federation (including SAP LeanIX and external enterprise ontologies).

### 1.2 Scope & Core Capabilities

ECASKP bridges the gap between static engineering artifacts, live cloud runtime state, and enterprise governance:

-   **Configuration & ITIL Management:** Automated Configuration Item (CI) discovery, bitemporal state tracking, change impact analysis (CIA), and incident-to-commit root-cause correlation.
    
-   **Security Operations & Compliance:** Transitive IAM and network reachability analysis, CI/CD supply-chain privilege escalation detection, configuration drift alerting, and continuous policy-as-code compliance verification.
    
-   **Systems Planning & Pattern Reuse:** Automated C4/topology mapping, structural motif detection for reusable architecture patterns, and technology standards enforcement.
    
-   **Federated Governance:** Bidirectional synchronization with SAP LeanIX, ITSM platforms (e.g., ServiceNow), and standalone or federated enterprise ontologies.
    
-   **Optional LLM Augmentation:** Pluggable AI reasoning layer capable of operating in strict offline/disabled mode or augmented mode over verified graph subgraphs.
    

### 1.3 Architectural Tenets

1.  **Deterministic Core, Optional LLM:** All graph construction, pathfinding, drift detection, and policy gates execute deterministically without an LLM. The LLM is strictly a non-authoritative semantic translation and synthesis layer.
    
2.  **Standalone Schema with Semantic Federation:** The platform operates autonomously using an internal Core Domain Schema while minting canonical URIs and maintaining mapping adapters for external enterprise ontologies.
    
3.  **Bitemporal Provenance:** Every configuration state records both _valid time_ (real-world existence) and _transaction time_ (system ingestion) alongside immutable artifact provenance.
    

## 2\. System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                   External Governance & Ontology Layer                      │
│  ┌──────────────┐   ┌──────────────────┐   ┌─────────────────────────────┐  │
│  │  SAP LeanIX  │   │ ServiceNow / ITSM│   │ Enterprise OWL/RDF Ontology │  │
│  └──────┬───────┘   └────────┬─────────┘   └──────────────┬──────────────┘  │
└─────────┼────────────────────┼────────────────────────────┼─────────────────┘
          │                    │                            │
┌─────────▼────────────────────▼────────────────────────────▼─────────────────┐
│                 System-of-Record (SoR) & Semantic Bridge                    │
│  • Identity Resolution & Reconciliation   • Field-Level Authority Matrix    │
│  • LeanIX Meta Model v4 Adapter           • OWL/JSON-LD Semantic Projector  │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
┌─────────────────────────────────────▼───────────────────────────────────────┐
│                      Core Intelligence & Persistence                        │
│  ┌──────────────────────────┐  ┌─────────────────────────────────────────┐  │
│  │  Deterministic Analytics │  │      Polyglot Persistence Layer         │  │
│  │  • Blast-Radius & IAM    │  │  • Labeled Property Graph (Topology)    │  │
│  │  • Drift & Policy Engine │  │  • Bitemporal Document Store (Snapshots)│  │
│  │  • Pattern Matcher       │  │  • Lexical & Vector Index (Code/Docs)   │  │
│  └────────────┬─────────────┘  └────────────────────┬────────────────────┘  │
│               └──────────────────┬──────────────────┘                       │
│  ┌───────────────────────────────▼───────────────────────────────────────┐  │
│  │           Optional LLM Reasoning Layer (Feature-Flagged)              │  │
│  │  • GraphRAG Context Assembler   • NL2Cypher/Gremlin Query Translator  │  │
│  │  • Incident Triage Synthesizer  • Automated SSP/Doc Narrative Writer  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
┌─────────────────────────────────────▼───────────────────────────────────────┐
│                    Deterministic Ingestion & Parsers                        │
│  • Source Code & ASTs (Tree-sitter/LSIF)   • IaC (Terraform, CDK, CFN)      │
│  • AWS CI/CD (CodePipeline, CodeBuild)     • Runtime (AWS Config, OTel)     │
└─────────────────────────────────────────────────────────────────────────────┘

```

## 3\. Functional Requirements

### 3.1 Ingestion & Static/Dynamic Analysis (`FR-ING`)

-   **`FR-ING-01` Source Code & AST Analysis:** Parse repositories across supported languages to extract service boundaries, API endpoints, outbound RPC/HTTP clients, database read/write operations, and secret/credential references.
    
-   **`FR-ING-02` IaC Parsing:** Parse Terraform, AWS CloudFormation, and AWS CDK definitions (including pre-deployment plan artifacts) to model declared cloud resources, network rules, and IAM policies before provisioning.
    
-   **`FR-ING-03` AWS CI/CD Pipeline Analysis:** Ingest AWS CodePipeline, CodeBuild, CodeDeploy, and Git-based workflow definitions to map build triggers, artifact promotions, deployment targets, and pipeline execution IAM roles.
    
-   **`FR-ING-04` Runtime & Configuration State Ingestion:** Ingest live AWS resource configurations (AWS Config, Describe APIs), audit events (CloudTrail), and service telemetry (OpenTelemetry traces, VPC Flow Logs) to establish actual runtime topology.
    
-   **`FR-ING-05` Drift Reconciliation:** Continuously compare declared state (IaC) against actual state (live AWS) and materialize discrepancies as explicit `DRIFTED_FROM` graph relationships with attribute-level diffs.
    

### 3.2 Configuration Management & ITIL Operations (`FR-ITIL`)

-   **`FR-ITIL-01` Automated CMDB Population:** Instantiate and maintain Configuration Items (CIs) with lifecycle states (`Planned`, `Active`, `Deprecated`, `Retired`) linked to owning teams and business services.
    
-   **`FR-ITIL-02` Pre-Deployment Change Impact Analysis (CIA):** Given a proposed pull request, IaC plan, or CI/CD pipeline execution, traverse upstream and downstream dependencies to calculate blast radius, affected Tier-1 services, and active incident collisions.
    
-   **`FR-ITIL-03` Incident & Problem Troubleshooting:** Correlate runtime error spikes or security alerts with recent graph mutations (commits, pipeline runs, IAM/network changes) within a configurable lookback window.
    
-   **`FR-ITIL-04` Point-in-Time Reconstruction:** Query and visualize the exact system topology and configuration state as it existed at any historical timestamp `T`.
    

### 3.3 Security Operations & Compliance (`FR-SEC`)

-   **`FR-SEC-01` Transitive Attack & Blast-Radius Pathfinding:** Compute shortest and all-reachable paths from internet-exposed ingress points or compromised principals to sensitive data stores (e.g., RDS, S3, Secrets Manager), evaluating Security Groups, NACLs, Route Tables, and resource policies together.
    
-   **`FR-SEC-02` IAM & CI/CD Privilege Escalation Analysis:** Evaluate effective IAM permissions across cross-account role assumptions (`sts:AssumeRole`), `iam:PassRole` chains, and CI/CD build roles to detect over-privileged pipelines and least-privilege violations.
    
-   **`FR-SEC-03` Context-Aware Vulnerability Prioritization:** Enrich SBOM/CVE findings with graph reachability and LeanIX business criticality so internet-reachable vulnerabilities on mission-critical services rank above isolated internal components.
    
-   **`FR-SEC-04` Continuous Policy-as-Code & Compliance:** Evaluate declarative rules (OPA/Rego or graph constraint queries) mapped to frameworks (NIST 800-53, SOC 2, ISO 27001) on every graph commit, linking each control to immutable configuration evidence.
    

### 3.4 Systems Planning & Pattern Reuse (`FR-PLAN`)

-   **`FR-PLAN-01` Automated Architecture Views:** Generate multi-level architecture diagrams (System Context, Container, Component, and Deployment views) directly from live graph data.
    
-   **`FR-PLAN-02` Pattern Detection & Catalogue:** Identify recurring topological motifs (e.g., _EventBridge → SQS with DLQ → Lambda → DynamoDB_) using subgraph matching and index them in a searchable **Pattern Library** with reliability and security posture scores.
    
-   **`FR-PLAN-03` Anti-Pattern & SPOF Detection:** Automatically flag architectural risks such as circular service dependencies, single-AZ critical databases, shared mutable state across service boundaries, and unencrypted data flows.
    

### 3.5 Optional LLM Reasoning Layer (`FR-LLM`)

-   **`FR-LLM-01` Operating Modes:** Support three runtime modes configurable per deployment or tenant: `DISABLED` (air-gapped deterministic only), `LOCAL_MODEL` (self-hosted inference), and `EXTERNAL_API` (enterprise LLM endpoint with PII/secret redaction).
    
-   **`FR-LLM-02` GraphRAG Subgraph Grounding:** Assemble bounded, schema-validated subgraphs and exact config diffs prior to LLM invocation; prohibit ungrounded speculation outside retrieved graph facts.
    
-   **`FR-LLM-03` Natural-Language Graph Querying:** Translate natural-language engineering, security, or audit questions into read-only graph queries (`NL2Cypher`/`NL2Gremlin`) with syntax validation and user confirmation before execution.
    
-   **`FR-LLM-04` Narrative & Remediation Synthesis:** Generate human-readable incident hypotheses, System Security Plan (SSP) control narratives, and candidate IaC remediation diffs (validated by the deterministic policy engine before presentation).
    

## 4\. Data Model & Persistence Specification

### 4.1 Polyglot Storage Architecture

1.  **Labeled Property Graph (Primary Topology Store):** Stores entities, relationships, security policies, and semantic links for sub-second multi-hop traversals.
    
2.  **Bitemporal Document Store:** Stores raw configuration JSONs, IaC state snapshots, AST payloads, and compliance evidence artifacts keyed by `(canonical_uri, valid_from, valid_to, tx_time)`.
    
3.  **Hybrid Search Index (Lexical + Vector):** Indexes code snippets, commit messages, runbooks, and pattern documentation for keyword search and optional GraphRAG retrieval.
    

### 4.2 Core Graph Schema

#### Node Labels

| Category | Node Labels | Required Core Properties |
| --- | --- | --- |
| **Code & Supply Chain** | `Repository`, `Commit`, `ASTComponent`, `Artifact`, `Pipeline`, `PipelineStage` | `canonical_uri`, `name`, `source_system`, `commit_sha`, `valid_from`, `valid_to` |
| **Infrastructure & Config** | `IaCModule`, `CloudResource`, `NetworkBoundary`, `IAMPrincipal`, `IAMPolicy`, `ConfigSnapshot` | `canonical_uri`, `resource_type`, `account_id`, `region`, `declared_hash`, `actual_hash` |
| **ITIL & Governance** | `LogicalService`, `BusinessCapability`, `Team`, `ChangeRequest`, `Incident`, `ComplianceControl`, `SystemPattern` | `canonical_uri`, `criticality_tier`, `lifecycle_phase`, `external_uris[]`, `ontology_bindings{}` |

#### Relationship Types

-   **Build & Deployment:** `(Repository)-[:CONTAINS]->(ASTComponent)`, `(Commit)-[:TRIGGERS]->(Pipeline)`, `(Pipeline)-[:DEPLOYS]->(CloudResource)`, `(IaCModule)-[:PROVISIONS]->(CloudResource)`
    
-   **Runtime & Data Flow:** `(ASTComponent)-[:CALLS]->(ASTComponent)`, `(CloudResource)-[:ROUTES_TO]->(CloudResource)`, `(CloudResource)-[:READS_FROM | WRITES_TO]->(CloudResource)`
    
-   **Security & Identity:** `(IAMPrincipal)-[:ASSUMES_ROLE]->(IAMPrincipal)`, `(IAMPrincipal)-[:BOUND_TO]->(IAMPolicy)`, `(NetworkBoundary)-[:ALLOWS_INGRESS | ALLOWS_EGRESS]->(CloudResource)`
    
-   **Governance & Drift:** `(CloudResource)-[:DRIFTED_FROM]->(IaCModule)`, `(LogicalService)-[:SUPPORTS]->(BusinessCapability)`, `(CloudResource)-[:SATISFIES | VIOLATES]->(ComplianceControl)`, `(LogicalService)-[:IMPLEMENTS_PATTERN]->(SystemPattern)`
    

## 5\. External System-of-Record & Ontology Integration

### 5.1 System-of-Record (SoR) Authority Matrix

To prevent split-brain conflicts across enterprise tools, field-level write authority is strictly enforced:

| Entity / Attribute Group | Authoritative SoR | Sync Direction | Conflict Resolution Rule |
| --- | --- | --- | --- |
| Business Capabilities, Org Hierarchy, Cost Centers | **SAP LeanIX** | `LeanIX ──► ECASKP` | LeanIX always overwrites ECASKP governance metadata. |
| Application Lifecycle Phase, Business Criticality, Owners | **SAP LeanIX** | `LeanIX ──► ECASKP` | LeanIX authoritative; ECASKP triggers alerts if runtime state violates lifecycle (e.g., active prod infra on _End-of-Life_ app). |
| Technical Components, Interfaces, Cloud Dependencies, IaC | **ECASKP Core Graph** | `ECASKP ──► LeanIX / CMDB` | ECASKP authoritative; outbound updates pushed via API or staged in an EA Review Queue. |
| Change Tickets, Incidents, Operational SLAs | **ITSM (ServiceNow)** | `ITSM ◄──► ECASKP` | ITSM owns ticket state; ECASKP attaches automated blast-radius reports and root-cause subgraphs. |

### 5.2 SAP LeanIX Meta Model v4 Mapping

-   **`BusinessCapability` / `Organization` (LeanIX)** $\leftrightarrow$ `BusinessCapability` / `Team` nodes in Core Graph.
    
-   **`Application` Fact Sheet (LeanIX)** $\leftrightarrow$ `LogicalService` node, correlated via explicit tags (`leanix_id`), repository metadata (`catalog-info.yaml`), or deterministic reconciliation rules.
    
-   **`ITComponent` & `Interface` Fact Sheets (LeanIX)** $\leftarrow$ Automatically synthesized from verified `CloudResource` and `ASTComponent` API edges in ECASKP.
    
-   **`TechCategory` Standards (LeanIX)** $\rightarrow$ Compiled into ECASKP policy rules to flag unapproved technologies during PR/CI checks.
    

### 5.3 Standalone & Federated Ontology Support

-   **Canonical URI Minting:** Every node receives a deterministic, globally unique identifier (e.g., `urn:ecaskp:aws:123456789012:rds:prod-core-db`).
    
-   **Decoupled Operation:** When no external ontology is configured, `external_uris[]` and `ontology_bindings{}` remain dormant and all graph operations execute against the Core Schema.
    
-   **Semantic Projector Adapter:** When connected to an enterprise ontology (OWL/RDF, JSON-LD, or enterprise knowledge graph), an asynchronous projector maps internal nodes and edges to external classes/predicates (`owl:sameAs`, `skos:exactMatch`) without requiring schema migrations inside ECASKP.
    

## 6\. Non-Functional Requirements (NFRs)

| Category | Requirement ID | Specification |
| --- | --- | --- |
| **Performance** | `NFR-PERF-01` | 4-hop blast-radius and IAM/network reachability queries must complete in **< 250 ms** (p95) on graphs up to 5M nodes / 25M edges. |
| **CI/CD Gate Latency** | `NFR-PERF-02` | Incremental PR/IaC diff ingestion and deterministic policy/impact evaluation must complete in **< 30 seconds** to serve as a synchronous CI/CD gate. |
| **Air-Gap & Privacy** | `NFR-SEC-01` | Full deterministic functionality must operate in network-isolated environments with zero external LLM calls; when LLM mode is enabled, secrets and PII must be stripped prior to prompt assembly. |
| **Auditability** | `NFR-AUD-01` | Every graph mutation, policy verdict, and outbound SoR sync must be logged in an immutable audit trail with `source_artifact`, `parser_version`, and `timestamp`. Synthetic LLM outputs must carry `is_synthetic: true` and cite exact source node URIs. |
| **Access Control** | `NFR-AUTH-01` | Enforce fine-grained RBAC/ABAC aligned with corporate IdP groups, restricting graph traversals and query results to authorized AWS accounts, repositories, and LeanIX business domains. |
| **Extensibility** | `NFR-EXT-01` | Parsers (language ASTs, IaC providers, CI/CD engines) and SoR connectors must implement a versioned plugin interface (gRPC/Event Bus) so new tools can be added without modifying core graph storage. |

## 7\. Phased Implementation Roadmap

1.  **Phase 1 — Deterministic Core & AWS/IaC Graph:** Deploy polyglot storage, AST/Terraform/CloudFormation/AWS CodePipeline parsers, drift detection, and deterministic IAM/network pathfinding.
    
2.  **Phase 2 — ITIL Workflows & LeanIX Federation:** Implement bitemporal snapshots, pre-deployment Change Impact Analysis, Identity Resolution Engine, and bidirectional SAP LeanIX Meta Model v4 synchronization.
    
3.  **Phase 3 — Pattern Library & Compliance Engine:** Roll out structural motif detection for architecture reuse, continuous Policy-as-Code compliance mapping, and automated SSP/architecture documentation generation.
    
4.  **Phase 4 — Optional LLM & Ontology Bridge:** Enable feature-flagged GraphRAG (`NL2Cypher`, incident triage assistant) and activate the Semantic Projector for external enterprise ontology federation.

---
